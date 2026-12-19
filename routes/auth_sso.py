#!/usr/bin/env python3
"""
Sign in with Google or Microsoft.

Flow: GET /start returns the provider URL -> provider -> GET /callback verifies
the ID token and redirects to the frontend with a one-time code in the URL
fragment -> POST /exchange returns the same payload as /api/auth/login.
Enabled per provider by FIKIRI_SSO_PROVIDERS (for example "google,microsoft").
"""

import logging
import threading
from datetime import datetime, timezone

from flask import Blueprint, redirect, request

from config import Config
from core import sso_auth
from core.api_validation import (
    create_error_response,
    create_success_response,
    handle_api_errors,
)
from core.database_optimization import db_optimizer
from core.enterprise_logging import log_security_event
from core.jwt_auth import get_jwt_manager
from core.privacy_manager import privacy_manager
from core.rate_limiter import rate_limit
from core.sso_auth import SsoError
from core.user_auth import user_auth_manager
from email_automation.jobs import email_job_manager
from routes.auth import _attach_session_cookie, _create_session_best_effort
from services.business_operations import business_analytics

logger = logging.getLogger(__name__)

sso_bp = Blueprint("auth_sso", __name__, url_prefix="/api/auth/sso")


def _frontend_url(path: str) -> str:
    return f"{Config.FRONTEND_URL.rstrip('/')}{path}"


def _query_flag(name: str) -> bool:
    return str(request.args.get(name, "")).strip().lower() in ("1", "true", "yes")


@sso_bp.route("/<provider>/start", methods=["GET"])
@handle_api_errors
@rate_limit("login_attempts", lambda *args, **kwargs: request.remote_addr)
def sso_start(provider):
    if not sso_auth.is_enabled(provider):
        return create_error_response(
            "This sign-in option is not available", 404, "SSO_DISABLED"
        )
    consents = {
        "terms_accepted": _query_flag("terms_accepted"),
        "marketing_consent": _query_flag("marketing_consent"),
    }
    try:
        url = sso_auth.build_authorization_url(
            provider, intent=request.args.get("intent", "login"), consents=consents
        )
    except SsoError as e:
        if e.code == "sso_terms_required":
            return create_error_response(
                "You must agree to the Terms of Service and Privacy Policy",
                400,
                "TERMS_REQUIRED",
            )
        return create_error_response(
            "This sign-in option is not available", 404, "SSO_DISABLED"
        )
    return create_success_response({"url": url}, "Redirecting to sign-in provider")


def _record_sso_signup(user, provider, consents, email_verified):
    """Same consent, audit, and email side effects as password signup."""
    user_id = user["id"]
    ip_address = request.remote_addr
    user_agent = request.headers.get("User-Agent")
    marketing = bool(consents.get("marketing_consent"))
    consent_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    try:
        user_auth_manager.update_user_profile(
            user_id,
            metadata_updates={
                "marketing_consent": marketing,
                "marketing_consent_at": consent_at if marketing else None,
                "marketing_consent_source": "signup",
                "privacy_consent": True,
                "terms_accepted": True,
                "terms_accepted_at": consent_at,
                "signup_method": f"sso_{provider}",
            },
        )
    except Exception as e:
        logger.warning("SSO signup metadata update failed user_id=%s: %s", user_id, e)
    try:
        for consent_type, granted, text in (
            ("privacy_policy", True, "Signup privacy policy acknowledgment"),
            ("terms_of_service", True, "Signup terms of service acknowledgment"),
            (
                "marketing_email",
                marketing,
                "Signup newsletter / marketing email opt-in (unchecked by default)",
            ),
        ):
            privacy_manager.record_privacy_consent(
                user_id,
                consent_type,
                granted,
                text,
                ip_address=ip_address,
                user_agent=user_agent,
            )
    except Exception as e:
        logger.warning(
            "SSO signup privacy consent recording failed user_id=%s: %s", user_id, e
        )

    try:
        log_security_event(
            event_type="user_registration",
            severity="info",
            details={
                "user_id": user_id,
                "email": user["email"],
                "signup_method": f"sso_{provider}",
            },
        )
    except Exception as e:
        logger.warning("Security logging failed: %s", e)
    try:
        business_analytics.track_event(
            "user_signup",
            {
                "user_id": user_id,
                "email": user["email"],
                "signup_method": f"sso_{provider}",
            },
        )
    except Exception as e:
        logger.warning("Analytics tracking failed: %s", e)

    def _enqueue_post_signup_emails() -> None:
        try:
            email_job_manager.queue_welcome_email(
                user_id=user_id,
                email=user["email"],
                name=user["name"],
                company_name="My Company",
            )
        except Exception as e:
            logger.warning("Failed to queue welcome email: %s", e)
        if not email_verified:
            try:
                user_auth_manager.request_email_verification(
                    user_id=user_id, email=user["email"], name=user["name"]
                )
            except Exception as e:
                logger.warning("Failed to queue verification email: %s", e)

    threading.Thread(
        target=_enqueue_post_signup_emails, daemon=True, name="sso-signup-email-queue"
    ).start()


@sso_bp.route("/<provider>/callback", methods=["GET"])
def sso_callback(provider):
    if not sso_auth.is_enabled(provider):
        return redirect(_frontend_url("/login?sso_error=sso_disabled"))

    intent = "login"
    try:
        metadata = sso_auth.consume_state(provider, request.args.get("state"))
        intent = metadata.get("intent") or "login"
        provider_error = request.args.get("error")
        if provider_error:
            raise SsoError(
                "sso_cancelled"
                if provider_error == "access_denied"
                else "sso_provider_error"
            )
        code = request.args.get("code")
        if not code:
            raise SsoError("sso_provider_error")
        id_token = sso_auth.fetch_id_token(provider, code, metadata["code_verifier"])
        identity = sso_auth.verify_id_token(
            provider, id_token, expected_nonce=metadata["nonce"]
        )
        user, created = sso_auth.resolve_user(identity, intent=intent)
        if created:
            _record_sso_signup(
                user, provider, metadata.get("consents") or {}, identity.email_verified
            )
        exchange_code = sso_auth.issue_exchange_code(user["id"], provider)
    except SsoError as e:
        try:
            log_security_event(
                "sso_login_failed",
                "warning",
                {
                    "provider": provider,
                    "reason": e.code,
                    "ip_address": request.remote_addr,
                },
            )
        except Exception:
            pass
        page = "/signup" if intent == "signup" else "/login"
        return redirect(_frontend_url(f"{page}?sso_error={e.code}"))
    except Exception:
        logger.exception("SSO callback failed provider=%s", provider)
        return redirect(_frontend_url("/login?sso_error=sso_failed"))

    # Fragment, not query: the code never reaches server logs or Referer headers.
    return redirect(_frontend_url(f"/auth/sso/callback#code={exchange_code}"))


@sso_bp.route("/exchange", methods=["POST"])
@handle_api_errors
@rate_limit("login_attempts", lambda *args, **kwargs: request.remote_addr)
def sso_exchange():
    data = request.get_json(silent=True) or {}
    try:
        user_id, provider = sso_auth.redeem_exchange_code(str(data.get("code") or ""))
    except SsoError:
        return create_error_response(
            "This sign-in link has expired. Please try again.", 401, "SSO_CODE_INVALID"
        )

    user = sso_auth.load_active_user(user_id)
    if not user:
        return create_error_response(
            "This account is disabled", 401, "ACCOUNT_DISABLED"
        )

    user_data = {
        "id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "role": user.get("role") or "user",
    }
    tokens = get_jwt_manager().generate_tokens(
        user_data["id"],
        user_data,
        device_info=request.headers.get("User-Agent"),
        ip_address=request.remote_addr,
    )
    db_optimizer.execute_query(
        "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?",
        (user_data["id"],),
        fetch=False,
    )
    session_id, cookie_data = _create_session_best_effort(user_data, stage="sso_login")

    login_method = f"sso_{provider}"
    log_security_event(
        "user_login",
        "info",
        {
            "user_id": user_data["id"],
            "email": user_data["email"],
            "ip_address": request.remote_addr,
            "user_agent": request.headers.get("User-Agent"),
            "login_method": login_method,
        },
    )
    try:
        business_analytics.track_event(
            "user_login",
            {
                "user_id": user_data["id"],
                "email": user_data["email"],
                "login_method": login_method,
            },
        )
    except Exception as e:
        logger.warning("Analytics tracking failed: %s", e)

    response_data = {
        "user": {
            **user_data,
            "email_verified": sso_auth.is_truthy(user.get("email_verified")),
            "onboarding_completed": sso_auth.is_truthy(
                user.get("onboarding_completed")
            ),
            "onboarding_step": user.get("onboarding_step", 1),
            "last_login": datetime.now().isoformat(),
        },
        "access_token": tokens["access_token"] if tokens else None,
        "refresh_token": tokens["refresh_token"] if tokens else None,
        "expires_in": tokens["expires_in"] if tokens else None,
        "token_type": "Bearer",
    }
    response, status_code = create_success_response(response_data, "Login successful")
    _attach_session_cookie(response, cookie_data)
    return response, status_code
