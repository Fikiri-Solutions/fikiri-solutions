"""Google / Microsoft sign-in: token verification, account linking rules, one-time codes, routes."""

import json
import sqlite3
import time
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from flask import Flask

from core import sso_auth
from core.sso_auth import SsoError, SsoIdentity

GOOGLE_CLIENT = "google-client-id"
MS_CLIENT = "ms-client-id"
MS_TID = "11111111-2222-3333-4444-555555555555"


class SqliteDb:
    """Minimal stand-in for db_optimizer backed by in-memory SQLite."""

    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE, name TEXT, role TEXT DEFAULT 'user',
                is_active INTEGER DEFAULT 1, email_verified INTEGER DEFAULT 0,
                onboarding_completed INTEGER DEFAULT 0, onboarding_step INTEGER DEFAULT 1,
                metadata TEXT, updated_at TIMESTAMP
            );
            CREATE TABLE oauth_states (
                id INTEGER PRIMARY KEY AUTOINCREMENT, state TEXT UNIQUE NOT NULL, user_id INTEGER,
                provider TEXT NOT NULL, redirect_url TEXT, expires_at INTEGER, metadata TEXT
            );
            """
        )

    def execute_query(self, query, params=None, fetch=True, **_):
        cur = self.conn.execute(query, params or ())
        self.conn.commit()
        if query.strip().upper().startswith("SELECT"):
            return [dict(r) for r in cur.fetchall()]
        return cur.rowcount

    def upsert_oauth_state_row(
        self, state, user_id, provider, redirect_url, expires_at, metadata_json=None
    ):
        self.execute_query(
            "INSERT OR REPLACE INTO oauth_states (state, user_id, provider, redirect_url, expires_at, metadata) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (state, user_id, provider, redirect_url, expires_at, metadata_json),
        )

    def sql_true_literal(self):
        return "1"

    def add_user(self, email, *, email_verified=True, is_active=True):
        cur = self.conn.execute(
            "INSERT INTO users (email, name, email_verified, is_active) VALUES (?, ?, ?, ?)",
            (email, "Test User", int(email_verified), int(is_active)),
        )
        self.conn.commit()
        return cur.lastrowid


@pytest.fixture
def db(monkeypatch):
    fake = SqliteDb()
    monkeypatch.setattr(sso_auth, "db_optimizer", fake)
    monkeypatch.setattr(sso_auth, "_TABLE_READY", False)
    return fake


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("FIKIRI_SSO_PROVIDERS", "google,microsoft")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", GOOGLE_CLIENT)
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "g-secret")
    monkeypatch.setenv("MICROSOFT_CLIENT_ID", MS_CLIENT)
    monkeypatch.setenv("MICROSOFT_CLIENT_SECRET", "m-secret")
    monkeypatch.setenv("MICROSOFT_TENANT_ID", "common")
    monkeypatch.setenv(
        "GOOGLE_REDIRECT_URI", "https://api.example.com/api/oauth/gmail/callback"
    )


@pytest.fixture(scope="module")
def rsa_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def signed(rsa_key, monkeypatch):
    """Route JWKS lookups to the test key and return a token factory."""
    jwks = MagicMock()
    jwks.get_signing_key_from_jwt.return_value = MagicMock(key=rsa_key.public_key())
    monkeypatch.setattr(sso_auth, "_jwks_client", lambda uri: jwks)

    def make(**overrides):
        now = int(time.time())
        claims = {"iat": now, "exp": now + 300, "nonce": "n-1", "sub": "subject-1"}
        claims.update(overrides)
        claims = {k: v for k, v in claims.items() if v is not None}
        return jwt.encode(claims, rsa_key, algorithm="RS256")

    return make


def google_claims(**extra):
    base = {
        "iss": "https://accounts.google.com",
        "aud": GOOGLE_CLIENT,
        "email": "a@x.com",
        "email_verified": True,
    }
    base.update(extra)
    return base


def ms_claims(**extra):
    base = {
        "iss": f"https://login.microsoftonline.com/{MS_TID}/v2.0",
        "aud": MS_CLIENT,
        "tid": MS_TID,
        "oid": "oid-1",
        "email": "a@x.com",
    }
    base.update(extra)
    return base


# --- configuration -----------------------------------------------------------


def test_providers_need_flag_and_credentials(monkeypatch, env):
    assert sso_auth.enabled_providers() == ("google", "microsoft")
    monkeypatch.delenv("MICROSOFT_CLIENT_SECRET")
    assert sso_auth.enabled_providers() == ("google",)
    monkeypatch.setenv("FIKIRI_SSO_PROVIDERS", "")
    assert sso_auth.enabled_providers() == ()


def test_redirect_uri_reuses_registered_backend_origin(env):
    assert (
        sso_auth.redirect_uri("google")
        == "https://api.example.com/api/auth/sso/google/callback"
    )


# --- authorization request / state ---------------------------------------------


def test_signup_requires_terms(env, db):
    with pytest.raises(SsoError) as exc:
        sso_auth.build_authorization_url(
            "google", intent="signup", consents={"terms_accepted": False}
        )
    assert exc.value.code == "sso_terms_required"


def test_authorization_url_uses_pkce_nonce_and_single_use_state(env, db):
    url = sso_auth.build_authorization_url("google", intent="login", consents={})
    params = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    assert params["scope"] == "openid email profile"
    assert params["code_challenge_method"] == "S256"
    assert params["nonce"] and params["state"]

    metadata = sso_auth.consume_state("google", params["state"])
    assert metadata["nonce"] == params["nonce"]
    assert (
        sso_auth._pkce_challenge(metadata["code_verifier"]) == params["code_challenge"]
    )
    with pytest.raises(SsoError):
        sso_auth.consume_state("google", params["state"])


def test_state_is_bound_to_provider(env, db):
    url = sso_auth.build_authorization_url("google", intent="login", consents={})
    state = parse_qs(urlparse(url).query)["state"][0]
    with pytest.raises(SsoError):
        sso_auth.consume_state("microsoft", state)


def test_expired_state_rejected(env, db):
    db.upsert_oauth_state_row(
        "old",
        None,
        "sso_google",
        None,
        int(time.time()) - 1,
        json.dumps({"nonce": "n", "code_verifier": "v"}),
    )
    with pytest.raises(SsoError):
        sso_auth.consume_state("google", "old")


def test_state_metadata_already_decoded_by_driver(monkeypatch):
    meta = {"nonce": "n", "code_verifier": "v", "intent": "login"}
    stub = MagicMock()
    stub.execute_query.side_effect = [
        [{"user_id": None, "expires_at": int(time.time()) + 60, "metadata": meta}],
        1,
    ]
    monkeypatch.setattr(sso_auth, "db_optimizer", stub)
    assert sso_auth.consume_state("google", "s") == meta


# --- ID token verification ---------------------------------------------------


def test_google_token_verified(env, signed):
    identity = sso_auth.verify_id_token(
        "google", signed(**google_claims()), expected_nonce="n-1"
    )
    assert identity == SsoIdentity("google", "subject-1", "a@x.com", True, "")


@pytest.mark.parametrize(
    "overrides",
    [
        {"aud": "someone-else"},
        {"iss": "https://evil.example.com"},
        {"nonce": "other"},
        {"exp": int(time.time()) - 3600},
    ],
)
def test_google_token_rejected(env, signed, overrides):
    with pytest.raises(SsoError) as exc:
        sso_auth.verify_id_token(
            "google", signed(**google_claims(**overrides)), expected_nonce="n-1"
        )
    assert exc.value.code == "sso_token_invalid"


def test_google_unverified_email_flagged(env, signed):
    identity = sso_auth.verify_id_token(
        "google", signed(**google_claims(email_verified=False)), expected_nonce="n-1"
    )
    assert identity.email_verified is False


def test_microsoft_verified_only_with_xms_edov(env, signed):
    plain = sso_auth.verify_id_token(
        "microsoft", signed(**ms_claims()), expected_nonce="n-1"
    )
    assert plain.email_verified is False
    assert plain.subject == f"{MS_TID}:oid-1"
    verified = sso_auth.verify_id_token(
        "microsoft", signed(**ms_claims(xms_edov=True)), expected_nonce="n-1"
    )
    assert verified.email_verified is True


def test_microsoft_issuer_must_match_token_tenant(env, signed):
    token = signed(
        **ms_claims(iss="https://login.microsoftonline.com/other-tenant/v2.0")
    )
    with pytest.raises(SsoError):
        sso_auth.verify_id_token("microsoft", token, expected_nonce="n-1")


def test_microsoft_single_tenant_rejects_other_tenants(env, signed, monkeypatch):
    monkeypatch.setenv("MICROSOFT_TENANT_ID", "aaaaaaaa-0000-0000-0000-000000000000")
    with pytest.raises(SsoError):
        sso_auth.verify_id_token(
            "microsoft", signed(**ms_claims()), expected_nonce="n-1"
        )


# --- account resolution ------------------------------------------------------


def identity(**overrides):
    base = dict(
        provider="google",
        subject="sub-1",
        email="a@x.com",
        email_verified=True,
        name="A",
    )
    base.update(overrides)
    return SsoIdentity(**base)


def test_links_existing_account_when_both_emails_verified(db):
    user_id = db.add_user("a@x.com", email_verified=True)
    with patch.object(sso_auth, "_record_google_sub"):
        user, created = sso_auth.resolve_user(identity(), intent="login")
    assert (user["id"], created) == (user_id, False)
    # Later sign-ins resolve by provider subject even if the provider email changes.
    user, _ = sso_auth.resolve_user(identity(email="new@x.com"), intent="login")
    assert user["id"] == user_id


@pytest.mark.parametrize(
    "provider_verified,fikiri_verified", [(False, True), (True, False)]
)
def test_no_auto_link_unless_both_verified(db, provider_verified, fikiri_verified):
    db.add_user("a@x.com", email_verified=fikiri_verified)
    with pytest.raises(SsoError) as exc:
        sso_auth.resolve_user(
            identity(email_verified=provider_verified), intent="login"
        )
    assert exc.value.code == "sso_link_requires_password"


def test_disabled_account_rejected(db):
    db.add_user("a@x.com", is_active=False)
    with pytest.raises(SsoError) as exc:
        sso_auth.resolve_user(identity(), intent="login")
    assert exc.value.code == "sso_account_disabled"


def test_login_intent_never_creates_account(db):
    with pytest.raises(SsoError) as exc:
        sso_auth.resolve_user(identity(), intent="login")
    assert exc.value.code == "sso_no_account"


def test_signup_creates_verified_account(db):
    def fake_create_user(email, password, name, business_email=None):
        return {
            "success": True,
            "user": {"id": db.add_user(email, email_verified=False)},
        }

    with patch(
        "core.user_auth.user_auth_manager.create_user", side_effect=fake_create_user
    ), patch.object(sso_auth, "_record_google_sub"):
        user, created = sso_auth.resolve_user(identity(), intent="signup")
    assert created is True
    assert sso_auth.is_truthy(user["email_verified"])


# --- one-time exchange code --------------------------------------------------


def test_exchange_code_is_single_use(db):
    user_id = db.add_user("a@x.com")
    code = sso_auth.issue_exchange_code(user_id, "google")
    assert sso_auth.redeem_exchange_code(code) == (user_id, "google")
    with pytest.raises(SsoError):
        sso_auth.redeem_exchange_code(code)


def test_exchange_code_stored_hashed_and_expires(db):
    user_id = db.add_user("a@x.com")
    code = sso_auth.issue_exchange_code(user_id, "google")
    assert not db.execute_query("SELECT 1 FROM oauth_states WHERE state = ?", (code,))
    db.execute_query("UPDATE oauth_states SET expires_at = ?", (int(time.time()) - 1,))
    with pytest.raises(SsoError):
        sso_auth.redeem_exchange_code(code)


# --- routes ------------------------------------------------------------------


@pytest.fixture
def client(env):
    from routes.auth_sso import sso_bp

    app = Flask(__name__)
    app.config["TESTING"] = True
    app.secret_key = "test"
    app.register_blueprint(sso_bp)
    return app.test_client()


def test_start_disabled_provider_404(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_SSO_PROVIDERS", "google")
    resp = client.get("/api/auth/sso/microsoft/start")
    assert resp.status_code == 404


def test_start_signup_without_terms_400(client, db):
    resp = client.get("/api/auth/sso/google/start?intent=signup")
    assert resp.status_code == 400
    assert "TERMS_REQUIRED" in resp.get_data(as_text=True)


def test_callback_failure_redirects_with_error(client):
    with patch(
        "routes.auth_sso.sso_auth.consume_state",
        side_effect=SsoError("sso_state_invalid"),
    ), patch("routes.auth_sso.log_security_event"):
        resp = client.get("/api/auth/sso/google/callback?state=x&code=y")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login?sso_error=sso_state_invalid")


def test_callback_success_puts_code_in_fragment(client):
    with patch(
        "routes.auth_sso.sso_auth.consume_state",
        return_value={"nonce": "n", "code_verifier": "v", "intent": "login"},
    ), patch("routes.auth_sso.sso_auth.fetch_id_token", return_value="tok"), patch(
        "routes.auth_sso.sso_auth.verify_id_token", return_value=identity()
    ), patch(
        "routes.auth_sso.sso_auth.resolve_user", return_value=({"id": 7}, False)
    ), patch(
        "routes.auth_sso.sso_auth.issue_exchange_code", return_value="one-time"
    ):
        resp = client.get("/api/auth/sso/google/callback?state=s&code=c")
    assert resp.status_code == 302
    location = resp.headers["Location"]
    assert location.endswith("/auth/sso/callback#code=one-time")
    assert "?" not in location.split("#")[0].split("/auth/sso/callback")[-1]


def test_exchange_returns_login_shaped_payload(client):
    user = {
        "id": 7,
        "email": "a@x.com",
        "name": "A",
        "role": "user",
        "is_active": 1,
        "email_verified": 1,
        "onboarding_completed": 0,
        "onboarding_step": 2,
    }
    jwt_mgr = MagicMock()
    jwt_mgr.generate_tokens.return_value = {
        "access_token": "at",
        "refresh_token": "rt",
        "expires_in": 1800,
    }
    with patch(
        "routes.auth_sso.sso_auth.redeem_exchange_code", return_value=(7, "google")
    ), patch("routes.auth_sso.sso_auth.load_active_user", return_value=user), patch(
        "routes.auth_sso.get_jwt_manager", return_value=jwt_mgr
    ), patch(
        "routes.auth_sso.db_optimizer"
    ), patch(
        "routes.auth_sso._create_session_best_effort", return_value=(None, None)
    ), patch(
        "routes.auth_sso.log_security_event"
    ), patch(
        "routes.auth_sso.business_analytics"
    ):
        resp = client.post("/api/auth/sso/exchange", json={"code": "c"})
    body = resp.get_json()
    assert resp.status_code == 200 and body["success"] is True
    data = body["data"]
    assert data["access_token"] == "at" and data["refresh_token"] == "rt"
    assert data["user"]["onboarding_step"] == 2
    assert data["user"]["onboarding_completed"] is False


def test_exchange_invalid_code_401(client):
    with patch(
        "routes.auth_sso.sso_auth.redeem_exchange_code",
        side_effect=SsoError("sso_code_invalid"),
    ):
        resp = client.post("/api/auth/sso/exchange", json={"code": "bad"})
    assert resp.status_code == 401
