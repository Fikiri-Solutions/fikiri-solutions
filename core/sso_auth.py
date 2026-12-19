"""
Sign in with Google or Microsoft (OpenID Connect) for Fikiri accounts.

Separate from mailbox-connection OAuth in core/app_oauth.py: requests only
``openid email profile`` and results in the same Fikiri JWTs as password login.

Identities are keyed on the provider's stable subject, never on email alone.
An existing password account is linked only when both the provider and Fikiri
have verified the email address.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import secrets
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlencode, urlparse

import jwt
import requests

from core.database_optimization import db_optimizer

logger = logging.getLogger(__name__)

SUPPORTED_PROVIDERS = ("google", "microsoft")
SSO_SCOPES = "openid email profile"
STATE_TTL_SECONDS = 600
EXCHANGE_TTL_SECONDS = 60
CLOCK_SKEW_SECONDS = 60
EXCHANGE_STATE_PROVIDER = "sso_exchange"
DEFAULT_BACKEND_ORIGIN = "http://localhost:5000"

GOOGLE_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URI = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("https://accounts.google.com", "accounts.google.com")

MICROSOFT_LOGIN_BASE = "https://login.microsoftonline.com"
# Every personal Microsoft account (outlook.com, hotmail.com, live.com) shares this tenant id.
MICROSOFT_CONSUMER_TENANT_ID = "9188040d-6c67-4c5b-b112-36a304b66dad"
MICROSOFT_MULTI_TENANT_AUTHORITIES = ("common", "organizations", "consumers")


class SsoError(Exception):
    """Expected sign-in failure. ``code`` is safe to show in a redirect query string."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class SsoIdentity:
    provider: str
    subject: str
    email: str
    email_verified: bool
    name: str


_TABLE_READY = False
_jwks_clients: Dict[str, jwt.PyJWKClient] = {}


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def _client_credentials(provider: str) -> Tuple[str, str]:
    if provider == "google":
        return (
            os.getenv("GOOGLE_CLIENT_ID", "").strip(),
            os.getenv("GOOGLE_CLIENT_SECRET", "").strip(),
        )
    if provider == "microsoft":
        return (
            os.getenv("MICROSOFT_CLIENT_ID", "").strip(),
            os.getenv("MICROSOFT_CLIENT_SECRET", "").strip(),
        )
    return "", ""


def enabled_providers() -> Tuple[str, ...]:
    """Providers listed in FIKIRI_SSO_PROVIDERS that also have client credentials."""
    requested = {
        p.strip().lower()
        for p in os.getenv("FIKIRI_SSO_PROVIDERS", "").split(",")
        if p.strip()
    }
    return tuple(
        p for p in SUPPORTED_PROVIDERS if p in requested and all(_client_credentials(p))
    )


def is_enabled(provider: str) -> bool:
    return provider in enabled_providers()


def _microsoft_tenant() -> str:
    return (os.getenv("MICROSOFT_TENANT_ID") or "common").strip() or "common"


def redirect_uri(provider: str) -> str:
    """Callback on the same backend origin already registered for the mailbox OAuth client."""
    source = (
        os.getenv("GOOGLE_REDIRECT_URI")
        if provider == "google"
        else os.getenv("OUTLOOK_REDIRECT_URI")
    )
    parsed = urlparse(source or "")
    origin = (
        f"{parsed.scheme}://{parsed.netloc}"
        if parsed.scheme and parsed.netloc
        else DEFAULT_BACKEND_ORIGIN
    )
    return f"{origin}/api/auth/sso/{provider}/callback"


def _authorize_url(provider: str) -> str:
    if provider == "google":
        return GOOGLE_AUTHORIZE_URL
    return f"{MICROSOFT_LOGIN_BASE}/{_microsoft_tenant()}/oauth2/v2.0/authorize"


def _token_url(provider: str) -> str:
    if provider == "google":
        return GOOGLE_TOKEN_URL
    return f"{MICROSOFT_LOGIN_BASE}/{_microsoft_tenant()}/oauth2/v2.0/token"


def _jwks_uri(provider: str) -> str:
    if provider == "google":
        return GOOGLE_JWKS_URI
    return f"{MICROSOFT_LOGIN_BASE}/{_microsoft_tenant()}/discovery/v2.0/keys"


def _jwks_client(uri: str) -> jwt.PyJWKClient:
    client = _jwks_clients.get(uri)
    if client is None:
        client = jwt.PyJWKClient(uri, cache_keys=True, timeout=15)
        _jwks_clients[uri] = client
    return client


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------


def ensure_user_identities_table() -> None:
    """Additive table; Postgres migration is scripts/migrations/012_user_identities.sql."""
    global _TABLE_READY
    if _TABLE_READY:
        return
    db_optimizer.execute_query(
        """
        CREATE TABLE IF NOT EXISTS user_identities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            provider TEXT NOT NULL,
            provider_subject TEXT NOT NULL,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
        """,
        fetch=False,
    )
    for stmt in (
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_user_identities_provider_subject "
        "ON user_identities (provider, provider_subject)",
        "CREATE INDEX IF NOT EXISTS idx_user_identities_user_id ON user_identities (user_id)",
    ):
        db_optimizer.execute_query(stmt, fetch=False)
    _TABLE_READY = True


def _state_provider(provider: str) -> str:
    return f"sso_{provider}"


def _hash_code(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _take_state_row(state_key: str, provider_label: str) -> Dict[str, Any]:
    """Read and delete one oauth_states row. Only the caller whose DELETE succeeds may use it."""
    rows = db_optimizer.execute_query(
        "SELECT user_id, expires_at, metadata FROM oauth_states WHERE state = ? AND provider = ?",
        (state_key, provider_label),
    )
    if not rows:
        raise SsoError("sso_state_invalid")
    deleted = db_optimizer.execute_query(
        "DELETE FROM oauth_states WHERE state = ? AND provider = ?",
        (state_key, provider_label),
        fetch=False,
    )
    if deleted != 1:
        raise SsoError("sso_state_invalid")
    row = dict(rows[0])
    if int(row.get("expires_at") or 0) < int(time.time()):
        raise SsoError("sso_state_invalid")
    raw = row.get("metadata") or "{}"
    try:
        parsed = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError):
        parsed = {}
    row["metadata"] = parsed if isinstance(parsed, dict) else {}
    return row


def _purge_expired_states() -> None:
    try:
        db_optimizer.execute_query(
            "DELETE FROM oauth_states WHERE provider IN (?, ?, ?) AND expires_at < ?",
            (
                _state_provider("google"),
                _state_provider("microsoft"),
                EXCHANGE_STATE_PROVIDER,
                int(time.time()),
            ),
            fetch=False,
        )
    except Exception as exc:
        logger.debug("SSO expired state purge skipped: %s", exc)


# ---------------------------------------------------------------------------
# Authorization request and callback
# ---------------------------------------------------------------------------


def _pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def build_authorization_url(
    provider: str, *, intent: str, consents: Dict[str, bool]
) -> str:
    if not is_enabled(provider):
        raise SsoError("sso_disabled")
    intent = intent if intent in ("login", "signup") else "login"
    if intent == "signup" and not consents.get("terms_accepted"):
        raise SsoError("sso_terms_required")

    _purge_expired_states()
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    metadata = {
        "nonce": nonce,
        "code_verifier": code_verifier,
        "intent": intent,
        "consents": {k: bool(v) for k, v in consents.items()},
    }
    db_optimizer.upsert_oauth_state_row(
        state,
        None,
        _state_provider(provider),
        None,
        int(time.time()) + STATE_TTL_SECONDS,
        metadata_json=json.dumps(metadata),
    )

    client_id, _ = _client_credentials(provider)
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri(provider),
        "response_type": "code",
        "scope": SSO_SCOPES,
        "state": state,
        "nonce": nonce,
        "code_challenge": _pkce_challenge(code_verifier),
        "code_challenge_method": "S256",
        "prompt": "select_account",
    }
    if provider == "microsoft":
        params["response_mode"] = "query"
    return f"{_authorize_url(provider)}?{urlencode(params)}"


def consume_state(provider: str, state: Optional[str]) -> Dict[str, Any]:
    if not state or len(state) > 200:
        raise SsoError("sso_state_invalid")
    metadata = _take_state_row(state, _state_provider(provider))["metadata"]
    if not metadata.get("nonce") or not metadata.get("code_verifier"):
        raise SsoError("sso_state_invalid")
    return metadata


def fetch_id_token(provider: str, code: str, code_verifier: str) -> str:
    client_id, client_secret = _client_credentials(provider)
    data = {
        "client_id": client_id,
        "client_secret": client_secret,
        "code": code,
        "code_verifier": code_verifier,
        "grant_type": "authorization_code",
        "redirect_uri": redirect_uri(provider),
    }
    if provider == "microsoft":
        data["scope"] = SSO_SCOPES
    try:
        resp = requests.post(_token_url(provider), data=data, timeout=15)
    except requests.RequestException as exc:
        logger.warning(
            "SSO token request failed provider=%s error=%s",
            provider,
            type(exc).__name__,
        )
        raise SsoError("sso_provider_error") from exc
    try:
        body = resp.json()
    except ValueError:
        body = {}
    if resp.status_code != 200:
        logger.warning(
            "SSO token exchange rejected provider=%s status=%s error=%s",
            provider,
            resp.status_code,
            body.get("error") if isinstance(body, dict) else None,
        )
        raise SsoError("sso_provider_error")
    id_token = body.get("id_token") if isinstance(body, dict) else None
    if not id_token:
        raise SsoError("sso_token_invalid")
    return id_token


def _normalize_email(value: Any) -> str:
    return str(value or "").strip().lower()


def _claim_true(value: Any) -> bool:
    return value is True or str(value).strip().lower() in ("true", "1")


def _google_identity(claims: Dict[str, Any]) -> SsoIdentity:
    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise SsoError("sso_token_invalid")
    email = _normalize_email(claims.get("email"))
    if not email:
        raise SsoError("sso_email_missing")
    return SsoIdentity(
        provider="google",
        subject=str(claims["sub"]),
        email=email,
        email_verified=_claim_true(claims.get("email_verified")),
        name=str(claims.get("name") or "").strip(),
    )


def _microsoft_identity(claims: Dict[str, Any]) -> SsoIdentity:
    tid = str(claims.get("tid") or "").strip().lower()
    oid = str(claims.get("oid") or "").strip().lower()
    if not tid or not oid:
        raise SsoError("sso_token_invalid")
    # Multi-tenant keys are shared, so the issuer must match the token's own tenant.
    if claims.get("iss") != f"{MICROSOFT_LOGIN_BASE}/{tid}/v2.0":
        raise SsoError("sso_token_invalid")
    authority = _microsoft_tenant().lower()
    if authority == "organizations" and tid == MICROSOFT_CONSUMER_TENANT_ID:
        raise SsoError("sso_token_invalid")
    if authority == "consumers" and tid != MICROSOFT_CONSUMER_TENANT_ID:
        raise SsoError("sso_token_invalid")
    if authority not in MICROSOFT_MULTI_TENANT_AUTHORITIES and tid != authority:
        raise SsoError("sso_token_invalid")
    email = _normalize_email(claims.get("email"))
    if not email:
        raise SsoError("sso_email_missing")
    return SsoIdentity(
        provider="microsoft",
        subject=f"{tid}:{oid}",
        email=email,
        # Microsoft's email claim is not guaranteed verified; xms_edov (optional claim)
        # means the tenant has verified ownership of the email domain.
        email_verified=_claim_true(claims.get("xms_edov")),
        name=str(claims.get("name") or "").strip(),
    )


def verify_id_token(provider: str, token: str, *, expected_nonce: str) -> SsoIdentity:
    client_id, _ = _client_credentials(provider)
    try:
        signing_key = _jwks_client(_jwks_uri(provider)).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=client_id,
            leeway=CLOCK_SKEW_SECONDS,
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
    except jwt.PyJWTError as exc:
        logger.warning(
            "SSO id_token rejected provider=%s error=%s", provider, type(exc).__name__
        )
        raise SsoError("sso_token_invalid") from exc
    if not expected_nonce or not secrets.compare_digest(
        str(claims.get("nonce") or ""), expected_nonce
    ):
        raise SsoError("sso_token_invalid")
    if provider == "google":
        return _google_identity(claims)
    return _microsoft_identity(claims)


# ---------------------------------------------------------------------------
# Account resolution
# ---------------------------------------------------------------------------


def is_truthy(value: Any) -> bool:
    return value is True or str(value).strip().lower() in ("1", "true", "t")


def load_active_user(user_id: int) -> Optional[Dict[str, Any]]:
    rows = db_optimizer.execute_query(
        "SELECT id, email, name, role, is_active, email_verified, onboarding_completed, onboarding_step "
        "FROM users WHERE id = ?",
        (int(user_id),),
    )
    if not rows:
        return None
    user = dict(rows[0])
    return user if is_truthy(user.get("is_active")) else None


def _find_identity_user_id(identity: SsoIdentity) -> Optional[int]:
    rows = db_optimizer.execute_query(
        "SELECT user_id FROM user_identities WHERE provider = ? AND provider_subject = ?",
        (identity.provider, identity.subject),
    )
    return int(dict(rows[0])["user_id"]) if rows else None


def _touch_identity(identity: SsoIdentity) -> None:
    db_optimizer.execute_query(
        "UPDATE user_identities SET last_login_at = CURRENT_TIMESTAMP, email = ? "
        "WHERE provider = ? AND provider_subject = ?",
        (identity.email, identity.provider, identity.subject),
        fetch=False,
    )


def _link_identity(user_id: int, identity: SsoIdentity) -> None:
    try:
        db_optimizer.execute_query(
            "INSERT INTO user_identities (user_id, provider, provider_subject, email, last_login_at) "
            "VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)",
            (int(user_id), identity.provider, identity.subject, identity.email),
            fetch=False,
        )
    except Exception as exc:
        message = str(exc).lower()
        if "unique" not in message and "duplicate" not in message:
            raise
        # A concurrent callback linked it first; only accept if it is the same user.
        if _find_identity_user_id(identity) != int(user_id):
            raise SsoError("sso_failed") from exc


def _create_sso_user(identity: SsoIdentity) -> int:
    from core.user_auth import user_auth_manager

    result = user_auth_manager.create_user(
        email=identity.email,
        # Unknown random password: the account signs in through the provider
        # until the user sets a password via forgot-password.
        password=secrets.token_urlsafe(48),
        name=identity.name or identity.email.split("@", 1)[0],
        business_email=identity.email,
    )
    if not result.get("success"):
        if result.get("error_code") == "USER_EXISTS":
            raise SsoError("sso_link_requires_password")
        raise SsoError("sso_failed")
    user = result["user"]
    user_id = (
        getattr(user, "id", None) if not isinstance(user, dict) else user.get("id")
    )
    if not user_id:
        raise SsoError("sso_failed")
    if identity.email_verified:
        db_optimizer.execute_query(
            f"UPDATE users SET email_verified = {db_optimizer.sql_true_literal()}, "
            "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (int(user_id),),
            fetch=False,
        )
    return int(user_id)


def _record_google_sub(user_id: int, identity: SsoIdentity) -> None:
    if identity.provider != "google":
        return
    try:
        from core.app_oauth import merge_user_google_sub

        merge_user_google_sub(int(user_id), identity.subject)
    except Exception as exc:
        logger.warning(
            "Could not record google_sub for RISC user_id=%s: %s", user_id, exc
        )


def resolve_user(identity: SsoIdentity, *, intent: str) -> Tuple[Dict[str, Any], bool]:
    """Return (active user row, created_now). Raises SsoError for every refusal."""
    ensure_user_identities_table()

    linked_user_id = _find_identity_user_id(identity)
    if linked_user_id is not None:
        user = load_active_user(linked_user_id)
        if not user:
            raise SsoError("sso_account_disabled")
        _touch_identity(identity)
        return user, False

    rows = db_optimizer.execute_query(
        "SELECT id, is_active, email_verified FROM users WHERE LOWER(email) = ?",
        (identity.email,),
    )
    if rows:
        existing = dict(rows[0])
        if not is_truthy(existing.get("is_active")):
            raise SsoError("sso_account_disabled")
        if not (identity.email_verified and is_truthy(existing.get("email_verified"))):
            raise SsoError("sso_link_requires_password")
        _link_identity(existing["id"], identity)
        _record_google_sub(existing["id"], identity)
        user = load_active_user(existing["id"])
        if not user:
            raise SsoError("sso_account_disabled")
        return user, False

    if intent != "signup":
        raise SsoError("sso_no_account")

    user_id = _create_sso_user(identity)
    _link_identity(user_id, identity)
    _record_google_sub(user_id, identity)
    user = load_active_user(user_id)
    if not user:
        raise SsoError("sso_failed")
    return user, True


# ---------------------------------------------------------------------------
# One-time exchange code (callback -> frontend -> POST /exchange)
# ---------------------------------------------------------------------------


def issue_exchange_code(user_id: int, provider: str) -> str:
    code = secrets.token_urlsafe(32)
    db_optimizer.upsert_oauth_state_row(
        _hash_code(code),
        int(user_id),
        EXCHANGE_STATE_PROVIDER,
        None,
        int(time.time()) + EXCHANGE_TTL_SECONDS,
        metadata_json=json.dumps({"provider": provider}),
    )
    return code


def redeem_exchange_code(code: Optional[str]) -> Tuple[int, str]:
    if not code or len(code) > 200:
        raise SsoError("sso_code_invalid")
    try:
        row = _take_state_row(_hash_code(code), EXCHANGE_STATE_PROVIDER)
    except SsoError as exc:
        raise SsoError("sso_code_invalid") from exc
    provider = str(row["metadata"].get("provider") or "")
    if not row.get("user_id") or provider not in SUPPORTED_PROVIDERS:
        raise SsoError("sso_code_invalid")
    return int(row["user_id"]), provider
