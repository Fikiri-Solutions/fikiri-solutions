#!/usr/bin/env python3
"""
Authentication Routes
Extracted from app.py for better maintainability
"""

from flask import Blueprint, request, jsonify, redirect, session
from werkzeug.exceptions import BadRequest
from functools import wraps
import time
import json
import threading
import logging
import os
from datetime import datetime, timezone

# Import our authentication modules
from core.user_auth import user_auth_manager
from core.jwt_auth import get_jwt_manager, jwt_required, get_current_user
from core.secure_sessions import secure_session_manager, get_current_user_id
from core.api_validation import (
    validate_api_request,
    handle_api_errors,
    create_success_response,
    create_error_response,
    validate_email,
)
from core.email_provider_verifier import check_email_domain_has_mx_for_signup
from core.rate_limiter import rate_limit
from core.database_optimization import db_optimizer
from core.enterprise_logging import log_security_event
from services.business_operations import business_analytics
from email_automation.jobs import email_job_manager
from core.privacy_manager import privacy_manager

logger = logging.getLogger(__name__)

# Create auth blueprint
auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _parse_auth_json_body():
    """
    Parse JSON POST body; return 400 for bad JSON instead of letting Werkzeug errors become 500.
    Do not call request.get_data() before get_json — that consumes the body under WSGI.
    """
    try:
        data = request.get_json(force=True, silent=False)
    except BadRequest:
        return None, create_error_response("Invalid JSON body", 400, "INVALID_JSON")
    except Exception as e:
        # UnsupportedMediaType, proxy quirks, or parser edge cases — never bubble to handle_api_errors as 500.
        logger.warning("Auth JSON parse failed: %s: %s", type(e).__name__, e)
        return None, create_error_response("Invalid JSON body", 400, "INVALID_JSON")

    if data is None:
        return None, create_error_response("Request body cannot be empty", 400, "EMPTY_REQUEST_BODY")
    if not isinstance(data, dict):
        return None, create_error_response("JSON body must be an object", 400, "INVALID_BODY")
    if not data:
        return None, create_error_response("Request body cannot be empty", 400, "EMPTY_REQUEST_BODY")
    return data, None


def _create_session_best_effort(user_data, *, stage: str):
    """Persist secure session when available; JWT auth remains usable if this auxiliary write fails."""
    try:
        return secure_session_manager.create_session(
            user_data['id'],
            user_data,
            request.remote_addr,
            request.headers.get('User-Agent'),
        )
    except Exception as e:
        logger.warning(
            "Secure session creation failed during %s; continuing with token auth user_id=%s: %s",
            stage,
            user_data.get('id'),
            e,
        )
        return None, None


def _attach_session_cookie(response, cookie_data) -> None:
    try:
        if cookie_data and isinstance(cookie_data, dict):
            # Extract cookie name and value (Flask set_cookie uses first positional arg for name)
            cookie_name = cookie_data.pop('key', cookie_data.pop('name', 'fikiri_session'))
            cookie_value = cookie_data.pop('value', '')
            # Remove None values to avoid passing them to set_cookie
            cookie_kwargs = {k: v for k, v in cookie_data.items() if v is not None}
            response.set_cookie(cookie_name, cookie_value, **cookie_kwargs)
    except Exception as e:
        logger.warning(f"Failed to set session cookie: {e}")


def _current_jwt_user_id():
    current_user = get_current_user() or {}
    user_id = current_user.get('user_id') or current_user.get('id')
    try:
        return int(user_id)
    except (TypeError, ValueError):
        return None


def _reject_mismatched_query_user_id(authenticated_user_id: int):
    requested_user_id = request.args.get("user_id", type=int)
    if requested_user_id is not None and requested_user_id != authenticated_user_id:
        return create_error_response(
            "Requested user does not match authenticated user",
            403,
            "AUTH_USER_MISMATCH",
        )
    return None

@auth_bp.route('/login', methods=['POST'])
@handle_api_errors
@rate_limit('login_attempts', lambda *args, **kwargs: request.remote_addr)
def api_login():
    """Enhanced login endpoint with security features"""
    data, err = _parse_auth_json_body()
    if err:
        return err

    if 'email' not in data or 'password' not in data:
        return create_error_response("Email and password are required", 400, 'MISSING_FIELDS')

    auth_result = user_auth_manager.authenticate_user(
        email=data['email'],
        password=data['password'],
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent')
    )

    if not auth_result['success']:
        return create_error_response(auth_result['error'], 401, auth_result['error_code'])

    user_obj = auth_result['user']
    jwt_tokens = auth_result.get('tokens')
    user_dict = user_obj.__dict__ if hasattr(user_obj, '__dict__') else user_obj

    user_data = {
        'id': user_dict.get('id'),
        'email': user_dict.get('email'),
        'name': user_dict.get('name'),
        'role': user_dict.get('role', 'user')
    }

    session_id, cookie_data = _create_session_best_effort(user_data, stage="login")

    log_security_event("user_login", "info", {
        "user_id": user_data['id'],
        "email": user_data['email'],
        "ip_address": request.remote_addr,
        "user_agent": request.headers.get('User-Agent')
    })

    business_analytics.track_event('user_login', {
        'user_id': user_data['id'],
        'email': user_data['email'],
        'login_method': 'email_password'
    })

    response_data = {
        'user': {
            'id': user_data['id'],
            'email': user_data['email'],
            'name': user_data['name'],
            'role': user_data['role'],
            'email_verified': bool(user_dict.get('email_verified', False)),
            'onboarding_completed': user_dict.get('onboarding_completed', False),
            'onboarding_step': user_dict.get('onboarding_step', 1),
            'last_login': datetime.now().isoformat()
        },
        'access_token': jwt_tokens['access_token'] if jwt_tokens else None,
        'refresh_token': jwt_tokens['refresh_token'] if jwt_tokens else None,
        'expires_in': jwt_tokens['expires_in'] if jwt_tokens else None,
        'token_type': 'Bearer'
    }

    response, status_code = create_success_response(response_data, "Login successful")
    _attach_session_cookie(response, cookie_data)
    return response, status_code

@auth_bp.route('/signup', methods=['POST'])
@handle_api_errors
@rate_limit('signup_attempts', lambda *args, **kwargs: request.remote_addr)
def api_signup():
    """Simplified signup endpoint without tenant complexity"""
    data, err = _parse_auth_json_body()
    if err:
        return err

    try:
        _sig_start = time.monotonic()
        logger.info("Signup attempt: %s", data.get("email", ""))
        required_fields = ['email', 'password', 'name']
        for field in required_fields:
            if field not in data or not data[field]:
                return create_error_response(f"{field} is required", 400, 'MISSING_FIELD')

        # Soft validation by default: we run helper validators, but do not block signup.
        # Turn on strict mode to enforce these validations by setting:
        #   FIKIRI_SIGNUP_STRICT_VALIDATION=1
        signup_strict = os.getenv("FIKIRI_SIGNUP_STRICT_VALIDATION") == "1"
        # When enabled, invalid email domains that do not publish MX records will block signup.
        signup_strict_email_provider = os.getenv("FIKIRI_SIGNUP_STRICT_EMAIL_PROVIDER") == "1"
        validation_warnings = []

        # Email validation (format only)
        email_raw = str(data.get("email", "")).strip()
        # Typical SaaS onboarding criteria: enforce max length to avoid pathological inputs.
        email_is_valid = len(email_raw) <= 255 and validate_email(email_raw)
        if not email_is_valid:
            validation_warnings.append({
                "code": "INVALID_EMAIL",
                "field": "email",
                "message": "Invalid email format"
            })

        # Email provider legitimacy heuristic (DNS MX lookup).
        # Soft by default: warning only. Strict mode can block signups.
        if email_is_valid and "@" in email_raw:
            domain = email_raw.split("@", 1)[1].strip()
            logger.info("Signup stage=mx_lookup_start email=%s domain=%s", email_raw, domain)
            _mx_t0 = time.monotonic()
            mx_result = check_email_domain_has_mx_for_signup(domain)
            logger.info(
                "Signup stage=mx_lookup_done email=%s domain=%s reason=%s ms=%.0f",
                email_raw,
                domain,
                mx_result.get("reason"),
                (time.monotonic() - _mx_t0) * 1000,
            )
            if mx_result.get("has_mx") is False:
                validation_warnings.append({
                    "code": "SUSPICIOUS_EMAIL_DOMAIN",
                    "field": "email",
                    "message": "Email domain does not appear to receive email (no MX records).",
                })

        if (signup_strict or signup_strict_email_provider) and validation_warnings:
            first = validation_warnings[0]
            return create_error_response(
                first.get("message", "Validation failed"),
                400,
                first.get("code", "VALIDATION_ERROR"),
                field=first.get("field"),
            )

        user_result = user_auth_manager.create_user(
            email=data['email'],
            password=data['password'],
            name=data['name'],
            business_name=data.get('business_name', ''),
            business_email=data.get('business_email', data['email']),
            industry=data.get('industry', ''),
            team_size=data.get('team_size', '')
        )
        logger.info(
            "Signup timing after create_user ms=%.0f email=%s",
            (time.monotonic() - _sig_start) * 1000,
            data.get("email", ""),
        )

        if not user_result['success']:
            return create_error_response(user_result['error'], 400, user_result['error_code'])

        user_obj = user_result['user']
        user_dict = user_obj.__dict__ if hasattr(user_obj, '__dict__') else user_obj

        user_data = {
            'id': user_dict.get('id'),
            'email': user_dict.get('email'),
            'name': user_dict.get('name'),
            'role': user_dict.get('role', 'user')
        }

        # Persist optional account SMS fields via the same profile metadata path as Settings.
        # Account consent is for Fikiri user alerts only — never applies to CRM leads.
        try:
            phone_raw = data.get("phone")
            phone = (str(phone_raw).strip() if phone_raw is not None else "") or None
            sms_consent = bool(data.get("sms_consent"))
            marketing_consent = bool(data.get("marketing_consent"))
            privacy_consent = bool(data.get("privacy_consent"))
            terms_accepted = bool(data.get("terms_accepted"))
            consent_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            meta_updates = {}
            if phone is not None or "sms_consent" in data:
                meta_updates.update({
                    "phone": phone,
                    "sms_consent": sms_consent,
                    "sms_consent_at": consent_at if sms_consent else None,
                    "sms_consent_source": "signup" if sms_consent else None,
                })
            # Always record marketing flag state (default false) with source/timestamp.
            meta_updates.update({
                "marketing_consent": marketing_consent,
                "marketing_consent_at": consent_at if marketing_consent else None,
                "marketing_consent_source": "signup",
                "privacy_consent": privacy_consent,
                "terms_accepted": terms_accepted,
                "terms_accepted_at": consent_at if terms_accepted else None,
            })
            if meta_updates:
                user_auth_manager.update_user_profile(
                    user_data["id"],
                    metadata_updates=meta_updates,
                )
        except Exception as e:
            logger.warning("Signup phone/sms_consent metadata update failed: %s", e)

        # Audit consent rows (service/privacy/terms vs marketing kept as separate types).
        try:
            ip_address = request.remote_addr
            user_agent = request.headers.get("User-Agent")
            privacy_manager.record_privacy_consent(
                user_data["id"],
                "privacy_policy",
                bool(data.get("privacy_consent")),
                "Signup privacy policy acknowledgment",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            privacy_manager.record_privacy_consent(
                user_data["id"],
                "terms_of_service",
                bool(data.get("terms_accepted")),
                "Signup terms of service acknowledgment",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            privacy_manager.record_privacy_consent(
                user_data["id"],
                "marketing_email",
                bool(data.get("marketing_consent")),
                "Signup newsletter / marketing email opt-in (unchecked by default)",
                ip_address=ip_address,
                user_agent=user_agent,
            )
            if "sms_consent" in data or data.get("phone"):
                privacy_manager.record_privacy_consent(
                    user_data["id"],
                    "sms_alerts",
                    bool(data.get("sms_consent")),
                    "Signup SMS / text alerts opt-in (unchecked by default)",
                    ip_address=ip_address,
                    user_agent=user_agent,
                )
        except Exception as e:
            logger.warning("Signup privacy consent recording failed: %s", e)

        _tok_t0 = time.monotonic()
        tokens = get_jwt_manager().generate_tokens(
            user_data['id'],
            user_data,
            device_info=request.headers.get('User-Agent'),
            ip_address=request.remote_addr
        )
        logger.info(
            "Signup timing after generate_tokens ms=%.0f email=%s",
            (time.monotonic() - _tok_t0) * 1000,
            user_data["email"],
        )

        _sess_t0 = time.monotonic()
        session_id, cookie_data = _create_session_best_effort(user_data, stage="signup")
        logger.info(
            "Signup timing after create_session ms=%.0f email=%s",
            (time.monotonic() - _sess_t0) * 1000,
            user_data["email"],
        )

        try:
            log_security_event(
                event_type="user_registration",
                severity="info",
                details={
                    "user_id": user_data['id'],
                    "email": user_data['email']
                }
            )
        except Exception as e:
            logger.warning(f"Security logging failed: {e}")

        try:
            business_analytics.track_event('user_signup', {
                'user_id': user_data['id'],
                'email': user_data['email'],
                'industry': data.get('industry'),
                'team_size': data.get('team_size')
            })
        except Exception as e:
            logger.warning(f"Analytics tracking failed: {e}")

        # Keep signup response fast: queue outbound emails in a background thread.
        def _enqueue_post_signup_emails() -> None:
            try:
                email_job_manager.queue_welcome_email(
                    user_id=user_data['id'],
                    email=user_data['email'],
                    name=user_data['name'],
                    company_name=data.get('business_name', 'My Company')
                )
            except Exception as e:
                logger.warning("Failed to queue welcome email: %s", e)

            try:
                user_auth_manager.request_email_verification(
                    user_id=user_data['id'],
                    email=user_data['email'],
                    name=user_data['name'],
                )
            except Exception as e:
                logger.warning("Failed to queue verification email: %s", e)

        threading.Thread(
            target=_enqueue_post_signup_emails,
            daemon=True,
            name="signup-email-queue",
        ).start()

        response_data = {
            'user': {
                'id': user_data['id'],
                'email': user_data['email'],
                'name': user_data['name'],
                'role': user_data['role'],
                'email_verified': bool(user_dict.get('email_verified', False)),
                'onboarding_completed': False,
                'onboarding_step': 1
            },
            'tokens': tokens,
            'session_id': session_id
        }
        if validation_warnings:
            # Include warnings for easier frontend UX; non-blocking by default.
            response_data['validation_warnings'] = [
                {k: v for k, v in w.items() if k != "errors"} for w in validation_warnings
            ]

        response, status_code = create_success_response(response_data, "Account created successfully")
        
        # Set secure session cookie safely
        _attach_session_cookie(response, cookie_data)
        
        logger.info(
            "✅ User registration successful: %s total_ms=%.0f",
            user_data["email"],
            (time.monotonic() - _sig_start) * 1000,
        )
        return response, status_code

    except Exception as e:
        logger.error(f"Signup error: {e}")
        logger.error(f"Signup error details: {type(e).__name__}: {str(e)}")
        import traceback
        logger.error(f"Signup traceback: {traceback.format_exc()}")
        return create_error_response("Registration failed. Please try again.", 500, "SIGNUP_ERROR")

@auth_bp.route('/verify-email', methods=['GET', 'POST'])
@handle_api_errors
@rate_limit('email_verification_attempts', lambda *args, **kwargs: request.remote_addr)
def api_verify_email():
    """Verify a user's email address using a token sent via email."""
    token = None
    if request.method == 'GET':
        token = request.args.get('token', '')
    else:
        body = request.get_json(silent=True) or {}
        token = body.get('token', '')

    token = str(token).strip() if token else ''
    if not token:
        return create_error_response("Verification token is required", 400, 'MISSING_TOKEN')

    result = user_auth_manager.verify_email_token(token)
    if result.get('success'):
        try:
            log_security_event(
                event_type="email_verification_completed",
                severity="info",
                details={"user_id": (result.get('user') or {}).get('id')}
            )
        except Exception as e:
            logger.warning(f"Security logging failed for email verification: {e}")

        return create_success_response(result.get('user'), "Email verified successfully")

    return create_error_response(
        result.get('error', 'Email verification failed'),
        400,
        result.get('error_code', 'INVALID_TOKEN')
    )

@auth_bp.route('/resend-email-verification', methods=['POST'])
@handle_api_errors
@jwt_required
@rate_limit('email_verification_attempts', lambda *args, **kwargs: request.remote_addr)
def api_resend_email_verification():
    """Resend the email verification message (rate-limited, authenticated)."""
    try:
        current_user = get_current_user()
        if not current_user:
            return create_error_response("Authentication required", 401, 'AUTHENTICATION_REQUIRED')

        user_id = current_user.get('user_id')
        if not user_id:
            return create_error_response("Authentication required", 401, 'AUTHENTICATION_REQUIRED')

        active = db_optimizer.sql_cast_int_eq_one("is_active")
        user_rows = db_optimizer.execute_query(
            f"SELECT id, email, name, email_verified FROM users WHERE id = ? AND {active}",
            (user_id,),
        )
        if not user_rows:
            return create_error_response("User not found", 404, 'USER_NOT_FOUND')

        user_row = user_rows[0]
        user_row_dict = dict(user_row) if not hasattr(user_row, 'get') else user_row
        email_verified = bool(user_row_dict.get('email_verified', False))
        user_email = user_row_dict.get('email')
        user_name = user_row_dict.get('name')

        if email_verified:
            return create_success_response(
                {'message': 'Email already verified'},
                'No verification needed'
            )

        result = user_auth_manager.request_email_verification(
            user_id=int(user_id),
            email=str(user_email or ''),
            name=user_name,
        )

        if result.get('success'):
            return create_success_response(
                {'message': result.get('message', 'Verification email queued')},
                'Verification email queued'
            )

        return create_error_response(
            result.get('error', 'Failed to queue verification email'),
            400,
            result.get('error_code', 'EMAIL_VERIFICATION_ERROR')
        )

    except Exception as e:
        logger.error(f"Resend email verification error: {e}")
        return create_error_response("Failed to resend verification email", 500, 'EMAIL_VERIFICATION_RESEND_ERROR')

@auth_bp.route('/forgot-password', methods=['POST'])
@handle_api_errors  
@rate_limit('forgot_password_attempts', lambda *args, **kwargs: request.remote_addr)
def api_forgot_password():
    """Handle forgot password requests"""
    data = request.get_json()
    if not data or 'email' not in data:
        return create_error_response("Email is required", 400, 'MISSING_EMAIL')

    try:
        # Always return success to prevent email enumeration
        result = user_auth_manager.request_password_reset(data['email'])
        
        log_security_event(
            event_type="password_reset_requested",
            severity="info", 
            details={"email": data['email'], "ip": request.remote_addr}
        )
        
        return create_success_response({"message": "If an account exists, a reset link has been sent"}, "Password reset requested")
        
    except Exception as e:
        logger.error(f"Forgot password error: {e}")
        return create_error_response("Password reset request failed", 500, "PASSWORD_RESET_ERROR")

@auth_bp.route('/reset-password', methods=['POST'])
@handle_api_errors
@rate_limit('reset_password_attempts', lambda *args, **kwargs: request.remote_addr)
def api_reset_password():
    """Handle password reset with token validation"""
    data = request.get_json()
    if not data:
        return create_error_response("Request body cannot be empty", 400, 'EMPTY_REQUEST_BODY')
    
    token = data.get('token')
    new_passphrase = data.get('new_password')
    
    if not token or not new_passphrase:
        return create_error_response("Token and password are required", 400, 'MISSING_FIELDS')
    
    if len(new_passphrase) < 6:
        return create_error_response("Password must be at least 6 characters", 400, 'WEAK_PASSWORD')
    
    # Find user with this reset token
    active_user_pred = db_optimizer.sql_cast_int_eq_one("is_active")
    user_data = db_optimizer.execute_query(
        f"SELECT id, email, metadata FROM users WHERE {db_optimizer.json_field_expr('metadata', '$.reset_token')} = ? AND {active_user_pred}",
        (token,),
    )
    
    if not user_data:
        return create_error_response("Invalid or expired reset token", 400, 'INVALID_TOKEN')

    user_row = user_data[0]
    if hasattr(user_row, 'keys'):
        user_dict = dict(user_row)
    else:
        user_dict = user_row

    from core.user_auth import _parse_metadata_value
    metadata = _parse_metadata_value(user_dict.get('metadata'))
    expires = metadata.get('reset_token_expires')
    try:
        expires_int = int(expires) if expires is not None else None
    except (TypeError, ValueError):
        expires_int = None

    if not expires_int or int(time.time()) >= expires_int:
        stale_metadata = metadata.copy()
        stale_metadata.pop('reset_token', None)
        stale_metadata.pop('reset_token_expires', None)
        db_optimizer.execute_query(
            "UPDATE users SET metadata = ? WHERE id = ?",
            (json.dumps(stale_metadata), user_dict['id']),
            fetch=False,
        )
        return create_error_response("Invalid or expired reset token", 400, 'INVALID_TOKEN')
    
    try:
        # Update user password
        result = user_auth_manager.reset_user_password(user_dict['id'], new_passphrase)
        
        if result['success']:
            log_security_event(
                event_type="password_reset_completed",
                severity="info",
                details={"user_id": user_dict['id'], "email": user_dict['email']}
            )
            return create_success_response({"message": "Password reset successfully"}, "Password updated")
        else:
            return create_error_response(result['error'], 400, result.get('error_code', 'RESET_ERROR'))
            
    except Exception as e:
        logger.error(f"Password reset error: {e}")
        return create_error_response("Password reset failed", 500, "RESET_ERROR")

@auth_bp.route('/change-password', methods=['POST'])
@handle_api_errors
@jwt_required
def api_change_password():
    """Change password for the authenticated user (requires current password)."""
    user_id = get_current_user_id()
    if not user_id:
        return create_error_response("Authentication required", 401, 'AUTHENTICATION_REQUIRED')
    data = request.get_json()
    if not data:
        return create_error_response("Request body cannot be empty", 400, 'EMPTY_REQUEST_BODY')
    current_passphrase = data.get('current_password')
    new_passphrase = data.get('new_password')
    if not current_passphrase or not new_passphrase:
        return create_error_response("Current password and new password are required", 400, 'MISSING_FIELDS')
    if len(new_passphrase) < 8:
        return create_error_response("New password must be at least 8 characters", 400, 'WEAK_PASSWORD')
    result = user_auth_manager.change_password(user_id, current_passphrase, new_passphrase)
    if result['success']:
        log_security_event(
            event_type="password_changed",
            severity="info",
            details={"user_id": user_id}
        )
        return create_success_response({"message": result['message']}, "Password changed successfully")
    return create_error_response(result['error'], 400, result.get('error_code', 'PASSWORD_CHANGE_ERROR'))

@auth_bp.route('/refresh', methods=['POST'])
@handle_api_errors
def refresh_token():
    """Refresh JWT access token.

    Two modes:
    1) JSON body ``{"refresh_token": "..."}`` — use when the access token is expired (SPA).
    2) ``Authorization: Bearer <access>`` — legacy; requires a still-valid access token.
    """
    try:
        jwt_manager = get_jwt_manager()

        data = request.get_json(silent=True) or {}
        body_refresh = data.get("refresh_token") if isinstance(data, dict) else None
        if isinstance(body_refresh, str) and body_refresh.strip():
            new_tokens = jwt_manager.refresh_access_token(body_refresh.strip())
            if not new_tokens:
                return create_error_response(
                    "Invalid or expired refresh token", 401, "INVALID_REFRESH_TOKEN"
                )
            payload = jwt_manager.verify_access_token(new_tokens["access_token"])
            if not payload or payload.get("error"):
                logger.error("Fresh access token failed verification after refresh_access_token")
                return create_error_response(
                    "Token generation error", 500, "TOKEN_VERIFICATION_ERROR"
                )
            user_id = payload["user_id"]
            return create_success_response(
                {"tokens": new_tokens, "user_id": user_id},
                "Token refreshed successfully",
            )

        # Legacy: current (still-valid) access token in Authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return create_error_response(
                "Authorization header missing or invalid", 401, "MISSING_AUTH_HEADER"
            )

        token = auth_header.split(" ")[1]
        payload = jwt_manager.verify_access_token(token)

        if not payload or payload.get("error"):
            return create_error_response("Invalid or expired token", 401, "INVALID_TOKEN")

        user_id = payload["user_id"]
        user_data = None
        try:
            active = db_optimizer.sql_cast_int_eq_one("is_active")
            user_rows = db_optimizer.execute_query(
                f"SELECT id, email, name, role FROM users WHERE id = ? AND {active}",
                (user_id,),
            )
            if user_rows:
                user_row = user_rows[0]
                user_data = dict(user_row) if hasattr(user_row, "keys") else user_row
        except Exception as user_error:
            logger.warning("Failed to load user for token refresh: %s", user_error)

        if not user_data:
            return create_error_response("User not found", 404, "USER_NOT_FOUND")

        new_tokens = jwt_manager.generate_tokens(
            user_id=user_id,
            user_data=user_data,
            device_info=request.headers.get("User-Agent"),
            ip_address=request.remote_addr,
        )

        if new_tokens:
            return create_success_response(
                {"tokens": new_tokens, "user_id": user_id},
                "Token refreshed successfully",
            )
        return create_error_response("Failed to generate new token", 500, "TOKEN_GENERATION_ERROR")

    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        return create_error_response("Failed to refresh token", 500, "REFRESH_ERROR")

@auth_bp.route('/reset-rate-limit', methods=['POST'])
def reset_rate_limit():
    """Reset rate limit for development/testing purposes"""
    from core.rate_limiter import _should_bypass_signup_limit

    # Unauthenticated: anywhere else this would undo the login brute-force limit.
    if not _should_bypass_signup_limit():
        return create_error_response("Not found", 404, "NOT_FOUND")
    try:
        from core.rate_limiter import enhanced_rate_limiter
        
        # Get IP address
        ip_address = request.remote_addr
        
        # Reset login attempts rate limit
        enhanced_rate_limiter.reset_rate_limit('login_attempts', ip_address, ip_address)
        
        logger.info(f"Rate limit reset for IP: {ip_address}")
        
        return create_success_response("Rate limit reset successfully", {
            'ip_address': ip_address,
            'reset_time': datetime.now(timezone.utc).isoformat()
        })
        
    except Exception as e:
        logger.error(f"Rate limit reset error: {e}")
        return create_error_response("Rate limit reset failed", 500, 'RATE_LIMIT_RESET_ERROR')

@auth_bp.route('/gmail/status', methods=['GET'])
@handle_api_errors
@jwt_required
def api_gmail_status():
    """Get Gmail connection status for a user"""
    try:
        user_id = _current_jwt_user_id()
        if not user_id:
            return create_error_response("Authentication required", 401, 'AUTHENTICATION_REQUIRED')
        mismatch = _reject_mismatched_query_user_id(user_id)
        if mismatch:
            return mismatch
        
        # Check Gmail token status - check gmail_tokens table (where tokens are actually stored)
        try:
            # First try to check gmail_tokens table (used by app_oauth.py)
            gmail_token_check = db_optimizer.execute_query("""
                SELECT id, user_id, access_token_enc, refresh_token_enc, 
                       expiry_timestamp, scopes_json, created_at, updated_at
                FROM gmail_tokens 
                WHERE user_id = ? AND is_active = TRUE
                ORDER BY updated_at DESC
                LIMIT 1
            """, (user_id,))
            
            if gmail_token_check and len(gmail_token_check) > 0:
                token_row = gmail_token_check[0]
                
                # Handle both dict and tuple result formats
                if isinstance(token_row, dict):
                    access_token_enc = token_row.get('access_token_enc')
                    access_token = token_row.get('access_token')
                    expiry_timestamp = token_row.get('expiry_timestamp')
                    scopes_json = token_row.get('scopes_json')
                    updated_at = token_row.get('updated_at')
                else:
                    # Tuple format - assume order: id, user_id, access_token_enc, refresh_token_enc, expiry_timestamp, scopes_json, created_at, updated_at
                    access_token_enc = token_row[2] if len(token_row) > 2 else None
                    access_token = token_row[3] if len(token_row) > 3 else None
                    expiry_timestamp = token_row[4] if len(token_row) > 4 else None
                    scopes_json = token_row[5] if len(token_row) > 5 else None
                    updated_at = token_row[7] if len(token_row) > 7 else None
                
                # Check if token exists (even if encrypted)
                has_token = bool(access_token_enc or access_token)
                
                if has_token:
                    # Parse scopes
                    scopes = []
                    if scopes_json:
                        try:
                            import json
                            scopes = json.loads(scopes_json)
                        except Exception as parse_error:
                            logger.debug("Failed to parse Gmail scopes: %s", parse_error)
                    
                    # Check if expired
                    is_expired = False
                    if expiry_timestamp:
                        try:
                            expiry_time = int(expiry_timestamp)
                            is_expired = time.time() >= expiry_time
                        except Exception as parse_error:
                            logger.debug("Failed to parse Gmail expiry timestamp: %s", parse_error)
                    
                    return create_success_response({
                        'connected': True,
                        'status': 'active' if not is_expired else 'expired',
                        'expires_at': expiry_timestamp,
                        'last_refresh_at': updated_at,
                        'scopes': scopes,
                        'is_expired': is_expired
                    }, 'Gmail connection status retrieved')
            
            # If no token in gmail_tokens, check oauth_tokens table as fallback
            from core.oauth_token_manager import oauth_token_manager
            result = oauth_token_manager.get_token_status(user_id, 'gmail')
            
            if result['success']:
                token_data = result.get('data', {})
                return create_success_response({
                    'connected': True,
                    'status': token_data.get('status', 'active'),
                    'expires_at': token_data.get('expires_at'),
                    'last_refresh_at': token_data.get('last_refresh_at'),
                    'scopes': token_data.get('scope', []),
                    'is_expired': token_data.get('is_expired', False)
                }, 'Gmail connection status retrieved')
            else:
                return create_success_response({
                    'connected': False,
                    'status': 'not_connected',
                    'error': result.get('error', 'No active connection')
                }, 'Gmail connection status retrieved')
                
        except Exception as check_error:
            logger.warning(f"Error checking gmail_tokens table: {check_error}")
            # Fallback to oauth_token_manager
            from core.oauth_token_manager import oauth_token_manager
            result = oauth_token_manager.get_token_status(user_id, 'gmail')
            
            if result['success']:
                token_data = result.get('data', {})
                return create_success_response({
                    'connected': True,
                    'status': token_data.get('status', 'active'),
                    'expires_at': token_data.get('expires_at'),
                    'last_refresh_at': token_data.get('last_refresh_at'),
                    'scopes': token_data.get('scope', []),
                    'is_expired': token_data.get('is_expired', False)
                }, 'Gmail connection status retrieved')
            else:
                return create_success_response({
                    'connected': False,
                    'status': 'not_connected',
                    'error': result.get('error', 'No active connection')
                }, 'Gmail connection status retrieved')
            
    except Exception as e:
        logger.error(f"Gmail status error: {e}")
        return create_error_response("Failed to get Gmail status", 500, 'GMAIL_STATUS_ERROR')

@auth_bp.route('/outlook/status', methods=['GET'])
@handle_api_errors  
@jwt_required
def api_outlook_status():
    """Get Outlook connection status for a user"""
    try:
        user_id = _current_jwt_user_id()
        if not user_id:
            return create_error_response("Authentication required", 401, 'AUTHENTICATION_REQUIRED')
        mismatch = _reject_mismatched_query_user_id(user_id)
        if mismatch:
            return mismatch
        
        # Check outlook_tokens table
        try:
            outlook_token_check = db_optimizer.execute_query("""
                SELECT access_token_enc, access_token, is_active, expiry_timestamp, scopes_json, tenant_id, updated_at
                FROM outlook_tokens 
                WHERE user_id = ? AND is_active = TRUE
                ORDER BY updated_at DESC
                LIMIT 1
            """, (user_id,))
            
            if outlook_token_check and len(outlook_token_check) > 0:
                token_row = outlook_token_check[0]
                
                # Handle both dict and tuple result formats
                if isinstance(token_row, dict):
                    access_token_enc = token_row.get('access_token_enc')
                    access_token = token_row.get('access_token')
                    expiry_timestamp = token_row.get('expiry_timestamp')
                    scopes_json = token_row.get('scopes_json')
                    tenant_id = token_row.get('tenant_id')
                else:
                    access_token_enc = token_row[0] if len(token_row) > 0 else None
                    access_token = token_row[1] if len(token_row) > 1 else None
                    expiry_timestamp = token_row[3] if len(token_row) > 3 else None
                    scopes_json = token_row[4] if len(token_row) > 4 else None
                    tenant_id = token_row[5] if len(token_row) > 5 else None
                
                has_token = bool(access_token_enc or access_token)
                
                if has_token:
                    # Parse scopes
                    scopes = []
                    if scopes_json:
                        try:
                            import json
                            scopes = json.loads(scopes_json) if isinstance(scopes_json, str) else scopes_json
                        except Exception as parse_error:
                            logger.debug("Failed to parse Outlook scopes: %s", parse_error)
                    
                    # Check if expired
                    is_expired = False
                    if expiry_timestamp:
                        try:
                            expiry_time = int(expiry_timestamp)
                            is_expired = time.time() >= expiry_time
                        except Exception as parse_error:
                            logger.debug("Failed to parse Outlook expiry timestamp: %s", parse_error)
                    
                    updated_at = token_row.get('updated_at') if isinstance(token_row, dict) else (token_row[6] if len(token_row) > 6 else None)
                    
                    return create_success_response({
                        'connected': True,
                        'status': 'active' if not is_expired else 'expired',
                        'expires_at': expiry_timestamp,
                        'last_refresh_at': updated_at,
                        'scopes': scopes,
                        'tenant_id': tenant_id,
                        'is_expired': is_expired
                    }, 'Outlook connection status retrieved')
        
        except Exception as check_error:
            logger.warning(f"Error checking outlook_tokens table: {check_error}")
        
        # Not connected
        return create_success_response({
            'connected': False,
            'status': 'not_connected',
            'error': 'No active Outlook connection'
        }, 'Outlook connection status retrieved')
            
    except Exception as e:
        logger.error(f"Outlook status error: {e}")
        import traceback
        logger.error(f"Outlook status traceback: {traceback.format_exc()}")
        return create_error_response(f"Failed to get Outlook status: {str(e)}", 500, 'OUTLOOK_STATUS_ERROR')

@auth_bp.route('/gmail/disconnect', methods=['POST'])
@handle_api_errors
def api_gmail_disconnect():
    """Disconnect Gmail account"""
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id')
        
        # Try to get user_id from session/JWT if not provided
        if not user_id:
            from core.secure_sessions import get_current_user_id
            user_id = get_current_user_id()
        
        if not user_id:
            return create_error_response("User ID is required", 400, 'MISSING_USER_ID')
        
        # First, try to revoke tokens from gmail_tokens table (where tokens are actually stored)
        try:
            # Get access token for revocation
            gmail_token_check = db_optimizer.execute_query("""
                SELECT access_token, access_token_enc, refresh_token_enc
                FROM gmail_tokens 
                WHERE user_id = ? AND is_active = TRUE
                ORDER BY updated_at DESC
                LIMIT 1
            """, (user_id,))
            
            if gmail_token_check and len(gmail_token_check) > 0:
                token_row = gmail_token_check[0]
                access_token = token_row.get('access_token')
                
                # If we have an access token, try to revoke it with Google
                if access_token:
                    try:
                        import requests
                        revoke_url = f"https://oauth2.googleapis.com/revoke?token={access_token}"
                        requests.post(revoke_url, timeout=10)
                        logger.info(f"Revoked Gmail token for user {user_id} with Google")
                    except Exception as revoke_error:
                        logger.warning(f"Failed to revoke token with Google (continuing anyway): {revoke_error}")
                
                # Mark tokens as inactive in gmail_tokens table
                db_optimizer.execute_query("""
                    UPDATE gmail_tokens 
                    SET is_active = FALSE, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ? AND is_active = TRUE
                """, (user_id,), fetch=False)
                logger.info(f"Deactivated Gmail tokens for user {user_id} in gmail_tokens table")
        except Exception as gmail_token_error:
            logger.warning(f"Error disconnecting from gmail_tokens table: {gmail_token_error}")
        
        # Also try to revoke from oauth_tokens table (fallback)
        try:
            from core.oauth_token_manager import oauth_token_manager
            oauth_token_manager.revoke_tokens(user_id, 'gmail')
        except Exception as oauth_error:
            logger.warning(f"Error revoking from oauth_tokens table: {oauth_error}")
        
        return create_success_response({
            'disconnected': True,
            'message': 'Gmail account disconnected successfully'
        }, 'Gmail disconnected')
            
    except Exception as e:
        logger.error(f"Gmail disconnect error: {e}")
        import traceback
        logger.error(f"Gmail disconnect traceback: {traceback.format_exc()}")
        return create_error_response("Failed to disconnect Gmail", 500, 'GMAIL_DISCONNECT_ERROR')

@auth_bp.route('/outlook/disconnect', methods=['POST'])
@handle_api_errors
def api_outlook_disconnect():
    """Disconnect Outlook account"""
    try:
        data = request.get_json() or {}
        user_id = data.get('user_id')
        
        # Try to get user_id from session/JWT if not provided
        if not user_id:
            from core.secure_sessions import get_current_user_id
            user_id = get_current_user_id()
        
        if not user_id:
            return create_error_response("User ID is required", 400, 'MISSING_USER_ID')
        
        # Get access token for revocation
        try:
            outlook_token_check = db_optimizer.execute_query("""
                SELECT access_token, access_token_enc, refresh_token_enc, tenant_id
                FROM outlook_tokens 
                WHERE user_id = ? AND is_active = TRUE
                ORDER BY updated_at DESC
                LIMIT 1
            """, (user_id,))
            
            if outlook_token_check and len(outlook_token_check) > 0:
                token_row = outlook_token_check[0]
                access_token = token_row.get('access_token')
                tenant_id = token_row.get('tenant_id')
                
                # If we have an access token, try to revoke it with Microsoft
                if access_token:
                    try:
                        import requests
                        # Microsoft Graph API token revocation endpoint
                        revoke_url = f"https://login.microsoftonline.com/{tenant_id or 'common'}/oauth2/v2.0/logout"
                        # Note: Microsoft doesn't have a direct revoke endpoint like Google
                        # The logout endpoint clears the session, but we still need to mark tokens inactive
                        requests.get(revoke_url, timeout=10)
                        logger.info(f"Attempted to revoke Outlook token for user {user_id} with Microsoft")
                    except Exception as revoke_error:
                        logger.warning(f"Failed to revoke token with Microsoft (continuing anyway): {revoke_error}")
                
                # Mark tokens as inactive in outlook_tokens table
                db_optimizer.execute_query("""
                    UPDATE outlook_tokens 
                    SET is_active = FALSE, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ? AND is_active = TRUE
                """, (user_id,), fetch=False)
                logger.info(f"Deactivated Outlook tokens for user {user_id} in outlook_tokens table")
        except Exception as outlook_token_error:
            logger.warning(f"Error disconnecting from outlook_tokens table: {outlook_token_error}")
        
        # Also try to revoke from oauth_token_manager (fallback)
        try:
            from core.oauth_token_manager import oauth_token_manager
            oauth_token_manager.revoke_tokens(user_id, 'outlook')
        except Exception as oauth_error:
            logger.warning(f"Error revoking from oauth_token_manager: {oauth_error}")
        
        return create_success_response({
            'disconnected': True,
            'message': 'Outlook account disconnected successfully'
        }, 'Outlook disconnected')
            
    except Exception as e:
        logger.error(f"Outlook disconnect error: {e}")
        import traceback
        logger.error(f"Outlook disconnect traceback: {traceback.format_exc()}")
        return create_error_response("Failed to disconnect Outlook", 500, 'OUTLOOK_DISCONNECT_ERROR')

@auth_bp.route('/logout', methods=['POST', 'OPTIONS'])
def api_logout():
    """User logout endpoint - clears session and cookies"""
    # Handle CORS preflight - must return 200 OK for preflight to pass
    if request.method == 'OPTIONS':
        response = jsonify({'success': True})
        origin = request.headers.get('Origin')
        if origin:
            response.headers.add('Access-Control-Allow-Origin', origin)
        else:
            # Preflight without Origin (unusual); use configured SPA URL, not localhost-only
            response.headers.add(
                'Access-Control-Allow-Origin',
                (os.getenv('FRONTEND_URL') or 'https://fikirisolutions.com').rstrip('/'),
            )
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        # Must match flask-cors allow_headers in app.py — apiClient sends Cache-Control, Pragma,
        # expires, x-cache-version, x-deployment-timestamp on every request.
        response.headers.add(
            'Access-Control-Allow-Headers',
            'Content-Type, Authorization, X-Requested-With, X-CSRFToken, Accept, Cache-Control, '
            'Pragma, x-cache-version, x-deployment-timestamp, expires, x-correlation-id',
        )
        response.headers.add('Access-Control-Allow-Credentials', 'true')
        response.headers.add('Access-Control-Max-Age', '3600')
        return response, 200
    
    try:
        # Get session ID from cookie or request
        session_id = session.get('session_id') or request.cookies.get('fikiri_session')
        
        # Revoke session if it exists
        if session_id:
            try:
                secure_session_manager.delete_session(session_id)
            except Exception as e:
                logger.warning(f"Session deletion warning: {e}")

        body = request.get_json(silent=True) or {}
        refresh = body.get('refresh_token') if isinstance(body, dict) else None
        refresh = refresh or request.cookies.get('fikiri_refresh_token')
        if isinstance(refresh, str) and refresh.strip():
            get_jwt_manager().revoke_refresh_token(refresh.strip())

        try:
            from core.admin_security import invalidate_admin_step_up_for_user
            from core.secure_sessions import get_current_user_id as _admin_uid

            uid = _admin_uid()
            if uid:
                invalidate_admin_step_up_for_user(int(uid), reason="logout")
        except Exception as e:
            logger.warning(f"Admin step-up invalidation on logout failed: {e}")
        
        # Clear Flask session
        session.clear()
        
        # Log security event
        try:
            log_security_event(
                event_type="user_logout",
                severity="info",
                details={"session_id": session_id, "ip_address": request.remote_addr}
            )
        except Exception as e:
            logger.warning(f"Security logging failed: {e}")
        
        # Create response
        response_data = {'success': True, 'message': 'Logged out successfully'}
        response, status_code = create_success_response(response_data, "Logout successful")
        
        # Clear cookies by setting them to expire
        response.set_cookie(
            'fikiri_session',
            '',
            expires=0,
            httponly=True,
            secure=os.getenv('FLASK_ENV') == 'production',
            samesite='Lax',
            path='/'
        )
        response.set_cookie(
            'fikiri_refresh_token',
            '',
            expires=0,
            httponly=True,
            secure=os.getenv('FLASK_ENV') == 'production',
            samesite='Lax',
            path='/'
        )
        
        # Add CORS headers
        origin = request.headers.get('Origin')
        if origin:
            response.headers.add('Access-Control-Allow-Origin', origin)
            response.headers.add('Access-Control-Allow-Credentials', 'true')
        
        logger.info(f"✅ User logged out successfully")
        return response, status_code
        
    except Exception as e:
        logger.error(f"Logout error: {e}")
        import traceback
        logger.error(f"Logout traceback: {traceback.format_exc()}")
        # Even if there's an error, try to clear cookies
        response = jsonify({'success': False, 'error': str(e)})
        response.set_cookie('fikiri_session', '', expires=0)
        response.set_cookie('fikiri_refresh_token', '', expires=0)
        # Add CORS headers even on error
        origin = request.headers.get('Origin')
        if origin:
            response.headers.add('Access-Control-Allow-Origin', origin)
            response.headers.add('Access-Control-Allow-Credentials', 'true')
        return response, 500

@auth_bp.route('/whoami', methods=['GET', 'POST'])
@handle_api_errors
def api_whoami():
    """Debug endpoint to check authentication state"""
    try:
        # Check session cookie
        session_id = request.cookies.get('fikiri_session')
        session_data = None
        
        if session_id:
            from core.secure_sessions import secure_session_manager
            session_data = secure_session_manager.get_session(session_id)
        
        # Check Authorization header
        auth_header = request.headers.get('Authorization')
        token_data = None
        
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            from core.jwt_auth import get_jwt_manager
            jwt_manager = get_jwt_manager()
            token_data = jwt_manager.verify_access_token(token)
        
        # Get user data if authenticated (always from database for latest state)
        user_data = None
        user_id = None
        if session_data:
            user_id = session_data.get('user_id')
        elif token_data and 'error' not in token_data:
            user_id = token_data.get('user_id')

        if user_id:
            from core.database_optimization import db_optimizer
            users = db_optimizer.execute_query(
                "SELECT id, email, name, role, email_verified, onboarding_completed, onboarding_step FROM users WHERE id = ?",
                (user_id,)
            )
            if users:
                user_data = users[0]
        
        response_data = {
            'authenticated': bool(user_data),
            'user': user_data,
            'session_exists': bool(session_data),
            'token_valid': bool(token_data and 'error' not in token_data),
            'cookies': {
                'fikiri_session': bool(session_id),
                'fikiri_refresh_token': bool(request.cookies.get('fikiri_refresh_token'))
            },
            'headers': {
                'authorization': bool(auth_header),
                'origin': request.headers.get('Origin'),
                'user_agent': request.headers.get('User-Agent')
            }
        }
        
        return create_success_response(response_data, "Authentication state")
        
    except Exception as e:
        logger.error(f"Whoami error: {e}")
        return create_error_response("Debug check failed", 500, "DEBUG_ERROR")
