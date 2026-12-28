"""Tests for disabled-by-default Flask intake trigger wiring."""

from __future__ import annotations

import http.client
import json
from unittest.mock import patch

import pytest
from flask import Flask

from core.admin_audit import clear_admin_audit_for_tests, ensure_admin_audit_table
from core.automation_event_ingress import (
    apply_automation_event_receipts_migration_for_tests,
    clear_automation_receipts_for_tests,
    receipts_table_ready,
)
from core.automation_intake_store import (
    apply_automation_intake_migration_for_tests,
    clear_automation_intake_for_tests,
    get_lead_contact,
)
from core.database_optimization import db_optimizer
from core.windmill_dev_client import WindmillClientError
from routes.internal_automation_api import internal_automation_bp
from tests.admin_test_util import ensure_operator_user_rows


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "0")
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "0")
    monkeypatch.setenv("FIKIRI_WINDMILL_TRIGGER_ENABLED", "0")
    monkeypatch.setenv("WINDMILL_DEV_TOKEN", "test-token-not-real")
    monkeypatch.setenv("WINDMILL_BASE_URL", "http://127.0.0.1:8000")
    monkeypatch.setenv("WINDMILL_WORKSPACE", "fikiri-dev")
    ensure_operator_user_rows((7, 1))
    ensure_admin_audit_table()
    clear_admin_audit_for_tests()
    apply_automation_event_receipts_migration_for_tests()
    apply_automation_intake_migration_for_tests()
    assert receipts_table_ready()
    clear_automation_receipts_for_tests()
    clear_automation_intake_for_tests()

    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_blueprint(internal_automation_bp)
    yield app.test_client()
    clear_automation_receipts_for_tests()
    clear_automation_intake_for_tests()
    clear_admin_audit_for_tests()


def _mock_key(monkeypatch, *, scopes=("automation:ingress",), tenant_id="fikiri"):
    monkeypatch.setattr(
        "routes.internal_automation_api.api_key_manager.validate_api_key",
        lambda _key: {
            "api_key_id": 42,
            "user_id": 7,
            "key_prefix": "abcd1234",
            "scopes": list(scopes),
            "name": "automation-dev",
            "tenant_id": tenant_id,
        },
    )


def _interactive_body(**extra):
    body = {
        "tenant_id": "fikiri",
        "trigger_id": "trig_intake_1",
        "correlation_id": "corr_intake_1",
        "event": {
            "event_id": "evt-1",
            "profile_id": "generic_lead",
            "channel": "web",
            "contact_key": "web:fikiri-1",
            "fields": {"name": "Jordan Mitchell"},
        },
    }
    body.update(extra)
    return body


def test_interactive_intake_disabled_by_default(client, monkeypatch):
    _mock_key(monkeypatch)
    resp = client.post(
        "/api/internal/automation/jobs/interactive-intake",
        data=json.dumps(_interactive_body()),
        content_type="application/json",
        headers={"X-API-Key": "fik_test"},
    )
    assert resp.status_code == 503
    assert resp.get_json()["error_code"] == "TRIGGER_DISABLED"


def test_interactive_intake_rejects_untrusted_store_path(client, monkeypatch):
    _mock_key(monkeypatch)
    body = _interactive_body()
    body["store_path"] = "/tmp/escape.db"
    resp = client.post(
        "/api/internal/automation/jobs/interactive-intake",
        data=json.dumps(body),
        content_type="application/json",
        headers={"X-API-Key": "fik_test"},
    )
    assert resp.status_code == 400
    assert resp.get_json()["error_code"] in ("UNKNOWN_FIELDS", "UNTRUSTED_PARAMETER")


def test_interactive_intake_overwrites_client_id_and_enqueues(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)

    def fake_run(args, *, flow_path, config=None, wait=False):
        assert flow_path == "f/interactive_intake/interactive_intake"
        assert args["event"]["client_id"] == "fikiri"
        assert "store_path" not in args
        assert "now" not in args
        return {
            "workspace": "fikiri-dev",
            "script_path": flow_path,
            "wait": False,
            "http_status": 201,
            "job_id": "job-intake-1",
        }

    with patch("core.automation_intake_trigger.run_flow", side_effect=fake_run):
        resp = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(_interactive_body()),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
    assert resp.status_code == 202
    assert resp.get_json()["job_id"] == "job-intake-1"


def test_interactive_intake_duplicate_does_not_rerun(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    with patch(
        "core.automation_intake_trigger.run_flow",
        return_value={
            "workspace": "fikiri-dev",
            "script_path": "f/interactive_intake/interactive_intake",
            "wait": False,
            "http_status": 201,
            "job_id": "job-intake-dup",
        },
    ) as run_mock:
        first = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(_interactive_body(trigger_id="trig_intake_dup")),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
        second = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(_interactive_body(trigger_id="trig_intake_dup")),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
    assert first.status_code == 202
    assert second.status_code == 200
    assert second.get_json()["duplicate"] is True
    assert run_mock.call_count == 1


def test_lead_intake_disabled_by_default(client, monkeypatch):
    _mock_key(monkeypatch)
    resp = client.post(
        "/api/internal/automation/jobs/lead-intake",
        data=json.dumps(
            {
                "tenant_id": "fikiri",
                "trigger_id": "trig_lead_off",
                "lead": {"email": "ada@example.com", "name": "Ada"},
            }
        ),
        content_type="application/json",
        headers={"X-API-Key": "fik_test"},
    )
    assert resp.status_code == 503
    assert resp.get_json()["error_code"] == "TRIGGER_DISABLED"


def test_normalize_leads_switch_unchanged(client, monkeypatch):
    _mock_key(monkeypatch)
    resp = client.post(
        "/api/internal/automation/jobs/normalize-leads",
        data=json.dumps({"records": [{"email": "a@b.com", "name": "A"}], "trigger_id": "trig_nl_off"}),
        content_type="application/json",
        headers={"X-API-Key": "fik_test"},
    )
    assert resp.status_code == 503
    assert resp.get_json()["error_code"] == "TRIGGER_DISABLED"


def test_intake_endpoints_reject_unauthenticated(client):
    for path, body in (
        ("/api/internal/automation/jobs/interactive-intake", _interactive_body()),
        (
            "/api/internal/automation/jobs/lead-intake",
            {
                "tenant_id": "fikiri",
                "trigger_id": "trig_lead_anon",
                "lead": {"email": "ada@example.com", "name": "Ada"},
            },
        ),
    ):
        resp = client.post(path, data=json.dumps(body), content_type="application/json")
        assert resp.status_code == 401
        assert resp.get_json()["error_code"] == "MISSING_API_KEY"


def test_intake_endpoints_reject_invalid_api_key(client, monkeypatch):
    monkeypatch.setattr(
        "routes.internal_automation_api.api_key_manager.validate_api_key",
        lambda _key: None,
    )
    resp = client.post(
        "/api/internal/automation/jobs/interactive-intake",
        data=json.dumps(_interactive_body(trigger_id="trig_intake_bad_key")),
        content_type="application/json",
        headers={"X-API-Key": "fik_invalid"},
    )
    assert resp.status_code == 401
    assert resp.get_json()["error_code"] == "INVALID_API_KEY"


def test_intake_endpoints_reject_insufficient_scope(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch, scopes=["chatbot:query"])
    interactive = client.post(
        "/api/internal/automation/jobs/interactive-intake",
        data=json.dumps(_interactive_body(trigger_id="trig_intake_scope")),
        content_type="application/json",
        headers={"X-API-Key": "fik_test"},
    )
    lead = client.post(
        "/api/internal/automation/jobs/lead-intake",
        data=json.dumps(
            {
                "tenant_id": "fikiri",
                "trigger_id": "trig_lead_scope",
                "lead": {"email": "ada@example.com", "name": "Ada"},
            }
        ),
        content_type="application/json",
        headers={"X-API-Key": "fik_test"},
    )
    assert interactive.status_code == 403
    assert interactive.get_json()["error_code"] == "INSUFFICIENT_SCOPE"
    assert lead.status_code == 403
    assert lead.get_json()["error_code"] == "INSUFFICIENT_SCOPE"


def test_disabled_flags_do_not_start_windmill_jobs(client, monkeypatch):
    _mock_key(monkeypatch)
    with patch("core.automation_intake_trigger.run_flow") as run_mock:
        interactive = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(_interactive_body(trigger_id="trig_intake_flag_off")),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
        lead = client.post(
            "/api/internal/automation/jobs/lead-intake",
            data=json.dumps(
                {
                    "tenant_id": "fikiri",
                    "trigger_id": "trig_lead_flag_off",
                    "lead": {"email": "ada@example.com", "name": "Ada"},
                }
            ),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
    assert interactive.status_code == 503
    assert lead.status_code == 503
    assert run_mock.call_count == 0


def test_client_a_key_cannot_dispatch_client_b(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch, tenant_id="client-a")
    with patch("core.automation_intake_trigger.run_flow") as run_mock:
        interactive = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(
                _interactive_body(tenant_id="client-b", trigger_id="trig_tenant_body")
            ),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
        lead = client.post(
            "/api/internal/automation/jobs/lead-intake",
            data=json.dumps(
                {
                    "tenant_id": "client-b",
                    "trigger_id": "trig_lead_tenant_body",
                    "lead": {"email": "jordan@example.com", "name": "Jordan"},
                }
            ),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
    assert interactive.status_code == 400
    assert interactive.get_json()["error_code"] == "TENANT_MISMATCH"
    assert lead.status_code == 400
    assert lead.get_json()["error_code"] == "TENANT_MISMATCH"
    assert run_mock.call_count == 0


def test_interactive_intake_rejects_client_id_mismatch(client, monkeypatch):
    _mock_key(monkeypatch)
    body = _interactive_body(trigger_id="trig_intake_mismatch")
    body["event"]["client_id"] = "other-client"
    resp = client.post(
        "/api/internal/automation/jobs/interactive-intake",
        data=json.dumps(body),
        content_type="application/json",
        headers={"X-API-Key": "fik_test"},
    )
    assert resp.status_code == 400
    assert resp.get_json()["error_code"] == "CLIENT_MISMATCH"


def test_interactive_intake_windmill_failure(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    with patch(
        "core.automation_intake_trigger.run_flow",
        side_effect=WindmillClientError("down", error_code="WINDMILL_UNREACHABLE"),
    ):
        resp = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(_interactive_body(trigger_id="trig_intake_fail")),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
    assert resp.status_code == 502
    assert resp.get_json()["error_code"] == "WINDMILL_UNREACHABLE"
    assert resp.get_json()["status"] == "unknown"
    assert resp.get_json()["review_required"] is True


def test_unknown_dispatch_is_not_retried_or_marked_failed(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    body = _interactive_body(trigger_id="trig_intake_recover")
    with patch(
        "core.automation_intake_trigger.run_flow",
        side_effect=WindmillClientError("timeout", error_code="WINDMILL_UNREACHABLE"),
    ) as run_mock:
        first = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(body),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
        second = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(body),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
    assert first.status_code == 502
    assert first.get_json()["status"] == "unknown"
    assert second.status_code == 409
    assert second.get_json()["duplicate"] is True
    assert second.get_json()["status"] == "unknown"
    assert second.get_json()["review_required"] is True
    assert run_mock.call_count == 1


def test_proven_windmill_reject_retries_once_then_stops(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    body = _interactive_body(trigger_id="trig_intake_reject")
    reject = WindmillClientError(
        "rejected", status_code=400, error_code="WINDMILL_HTTP_ERROR"
    )
    with patch(
        "core.automation_intake_trigger.run_flow",
        side_effect=reject,
    ) as run_mock:
        first = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(body),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
        second = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(body),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
        third = client.post(
            "/api/internal/automation/jobs/interactive-intake",
            data=json.dumps(body),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
    assert first.status_code == 502
    assert first.get_json()["status"] == "failed"
    assert second.status_code == 502
    assert third.status_code == 200
    assert third.get_json()["duplicate"] is True
    assert third.get_json()["status"] == "failed"
    assert run_mock.call_count == 2


def test_lead_intake_same_email_stays_tenant_scoped(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")

    def fake_run(args, *, flow_path, config=None, wait=False):
        assert args["client_id"] in ("client-a", "client-b")
        return {
            "workspace": "fikiri-dev",
            "script_path": flow_path,
            "wait": False,
            "http_status": 201,
            "job_id": "job-lead-" + args["client_id"],
        }

    with patch("core.automation_intake_trigger.run_flow", side_effect=fake_run):
        _mock_key(monkeypatch, tenant_id="client-a")
        first = client.post(
            "/api/internal/automation/jobs/lead-intake",
            data=json.dumps(
                {
                    "tenant_id": "client-a",
                    "trigger_id": "trig_lead_a",
                    "lead": {
                        "email": "jordan@example.com",
                        "name": "Jordan A",
                        "company": "Client A",
                    },
                }
            ),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
        _mock_key(monkeypatch, tenant_id="client-b")
        second = client.post(
            "/api/internal/automation/jobs/lead-intake",
            data=json.dumps(
                {
                    "tenant_id": "client-b",
                    "trigger_id": "trig_lead_b",
                    "lead": {
                        "email": "jordan@example.com",
                        "name": "Jordan B",
                        "company": "Client B",
                    },
                }
            ),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
        _mock_key(monkeypatch, tenant_id="client-a")
        duplicate = client.post(
            "/api/internal/automation/jobs/lead-intake",
            data=json.dumps(
                {
                    "tenant_id": "client-a",
                    "trigger_id": "trig_lead_a_dup_event",
                    "lead": {
                        "email": "jordan@example.com",
                        "name": "Jordan A2",
                        "company": "Should Not Cross",
                    },
                }
            ),
            content_type="application/json",
            headers={"X-API-Key": "fik_test"},
        )
    assert first.status_code == 202
    assert second.status_code == 202
    assert duplicate.status_code == 202
    contact_a = get_lead_contact("client-a", "jordan@example.com")
    contact_b = get_lead_contact("client-b", "jordan@example.com")
    assert contact_a["company"] == "Should Not Cross"
    assert contact_b["company"] == "Client B"
    assert contact_a["id"] != contact_b["id"]
    rows = db_optimizer.execute_query(
        "SELECT client_id, email FROM automation_lead_contacts WHERE email=?",
        ("jordan@example.com",),
    )
    assert len(rows) == 2


_RUN_OK = {
    "workspace": "fikiri",
    "script_path": "f/lead_management/lead_intake",
    "wait": False,
    "http_status": 201,
    "job_id": "job-alert",
}


def _post(client, path, body):
    return client.post(
        f"/api/internal/automation/jobs/{path}",
        data=json.dumps(body),
        content_type="application/json",
        headers={"X-API-Key": "fik_test"},
    )


def test_lead_intake_alerts_slack_and_business_email_once(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    body = {
        "trigger_id": "trig_lead_alert",
        "lead": {"email": "sam@example.com", "name": "Sam <!channel>", "phone": "555-0100"},
    }
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK), patch(
        "core.lead_form_notifications.send_lead_slack_notification", return_value=True
    ) as slack, patch("core.contact_api._send_contact_email", return_value=True) as email:
        first = _post(client, "lead-intake", body)
        again = _post(client, "lead-intake", body)

    assert first.status_code == 202
    assert again.get_json()["duplicate"] is True
    assert slack.call_count == 1
    assert email.call_count == 1
    fields = {f["title"]: f["value"] for f in slack.call_args.kwargs["fields"]}
    assert fields["Email"] == "sam@example.com"
    assert fields["Tenant"] == "fikiri"
    to_email, subject, html_body = email.call_args.args
    assert to_email == "info@fikirisolutions.com"
    assert subject.startswith("New lead: Sam")
    assert "&lt;!channel&gt;" in html_body and "<!channel>" not in html_body


def test_interactive_intake_alerts_only_when_complete(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    later = _interactive_body(trigger_id="trig_alert_3")
    later["event"] = dict(later["event"], event_id="evt-3", fields={"phone": "555-0101"})

    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK), patch(
        "core.lead_form_notifications.send_lead_slack_notification", return_value=True
    ) as slack, patch("core.contact_api._send_contact_email", return_value=True) as email:
        first = _post(client, "interactive-intake", _interactive_body(trigger_id="trig_alert_1"))
        assert first.status_code == 202
        assert slack.call_count == 0 and email.call_count == 0

        intake = first.get_json()["intake"]
        assert intake["status"] == "needs_info" and intake["missing"] == ["email"]
        pending = intake["pending_request_id"]
        done = _interactive_body(trigger_id="trig_alert_2")
        done["event"] = dict(
            done["event"],
            event_id="evt-2",
            pending_request_id=pending,
            fields={"email": "jordan@example.com"},
        )
        assert _post(client, "interactive-intake", done).status_code == 202
        assert _post(client, "interactive-intake", done).get_json()["duplicate"] is True
        assert _post(client, "interactive-intake", later).status_code == 202

    assert slack.call_count == 1
    assert email.call_count == 1
    assert slack.call_args.kwargs["title"] == "Intake completed: Jordan Mitchell"
    fields = {f["title"]: f["value"] for f in slack.call_args.kwargs["fields"]}
    assert fields["Email"] == "jordan@example.com"
    assert fields["Contact"] == "web:fikiri-1"


def test_failed_alert_does_not_fail_the_intake(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK), patch(
        "core.lead_form_notifications.send_lead_slack_notification",
        side_effect=RuntimeError("slack down"),
    ), patch("core.contact_api._send_contact_email", return_value=False) as email:
        resp = _post(
            client,
            "lead-intake",
            {"trigger_id": "trig_lead_alert_fail", "lead": {"email": "kim@example.com"}},
        )
    assert resp.status_code == 202
    assert email.call_count == 1
    assert get_lead_contact("fikiri", "kim@example.com")["email"] == "kim@example.com"


def test_alert_subject_is_one_line(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK), patch(
        "core.lead_form_notifications.send_lead_slack_notification", return_value=True
    ), patch("core.contact_api._send_contact_email", return_value=True) as email:
        _post(
            client,
            "lead-intake",
            {
                "trigger_id": "trig_lead_subject",
                "lead": {"email": "lee@example.com", "name": "Lee\r\nBcc: x@example.com" + "y" * 300},
            },
        )
    subject = email.call_args.args[1]
    assert "\n" not in subject and "\r" not in subject
    assert len(subject) <= 150


def test_retry_after_windmill_reject_does_not_alert_twice(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    body = {"trigger_id": "trig_lead_retry", "lead": {"email": "ray@example.com"}}
    reject = WindmillClientError("rejected", status_code=400, error_code="WINDMILL_HTTP_ERROR")
    with patch("core.automation_intake_trigger.run_flow", side_effect=[reject, _RUN_OK]), patch(
        "core.lead_form_notifications.send_lead_slack_notification", return_value=True
    ) as slack, patch("core.contact_api._send_contact_email", return_value=True) as email:
        assert _post(client, "lead-intake", body).status_code == 502
        assert _post(client, "lead-intake", body).status_code == 202
    assert slack.call_count == 1
    assert email.call_count == 1


def test_alert_email_builds_through_real_smtp_path(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    monkeypatch.delenv("SENDGRID_API_KEY", raising=False)
    monkeypatch.setenv("SMTP_SERVER", "smtp.invalid")
    monkeypatch.delenv("SMTP_USERNAME", raising=False)
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)
    _mock_key(monkeypatch)
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK), patch(
        "core.lead_form_notifications.send_lead_slack_notification", return_value=True
    ), patch("smtplib.SMTP") as smtp:
        _post(
            client,
            "lead-intake",
            {
                "trigger_id": "trig_lead_real_smtp",
                "lead": {"email": "lou@example.com", "name": "Lou\nBcc: x@example.com"},
            },
        )
    assert smtp.call_args.kwargs["timeout"] == 10
    sendmail = smtp.return_value.__enter__.return_value.sendmail
    assert sendmail.call_count == 1
    assert sendmail.call_args.args[1] == ["info@fikirisolutions.com"]
    assert "Subject: New lead: Lou Bcc: x@example.com" in sendmail.call_args.args[2]


def test_slack_failure_log_omits_webhook_url(caplog):
    import requests

    from core.lead_form_notifications import _post_slack

    secret = "https://hooks.slack.com/services/T000/B000/not-a-real-secret"
    with patch("requests.post", side_effect=requests.ConnectionError(f"cannot reach {secret}")):
        assert _post_slack(secret, {"text": "x"}, "New lead: Pat") is False
    assert "not-a-real-secret" not in caplog.text
    assert "Pat" not in caplog.text


def test_alert_builder_error_does_not_fail_the_intake(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK), patch(
        "core.automation_intake_trigger._owner_alert", side_effect=RuntimeError("boom")
    ):
        resp = _post(
            client,
            "lead-intake",
            {"trigger_id": "trig_lead_builder_fail", "lead": {"email": "max@example.com"}},
        )
    assert resp.status_code == 202
    assert resp.get_json()["status"] == "completed"


def _receipt_status(trigger_id):
    return db_optimizer.execute_query(
        "SELECT status FROM automation_event_receipts WHERE event_id=?", (trigger_id,)
    )[0]["status"]


def test_follow_up_without_pending_id_is_rejected_before_windmill(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    again = _interactive_body(trigger_id="trig_rej_2")
    again["event"] = dict(again["event"], event_id="evt-rej-2", fields={"email": "a@example.com"})
    unknown = _interactive_body(trigger_id="trig_rej_3")
    unknown["event"] = dict(unknown["event"], event_id="evt-rej-3", pending_request_id="req-nope")
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK) as run:
        assert _post(client, "interactive-intake", _interactive_body(trigger_id="trig_rej_1")).status_code == 202
        rejected = _post(client, "interactive-intake", again)
        stale_id = _post(client, "interactive-intake", unknown)

    assert run.call_count == 1
    assert rejected.status_code == 409
    body = rejected.get_json()
    assert body["error_code"] == "INTAKE_REJECTED"
    assert body["intake"] == {"accepted": False, "reason": "missing_pending_request_id"}
    assert stale_id.get_json()["intake"]["reason"] == "unknown_pending_request_id"
    assert _receipt_status("trig_rej_2") == "failed"


def test_rejected_event_can_be_corrected_and_retried(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    wrong = _interactive_body(trigger_id="trig_fix_2")
    wrong["event"] = dict(wrong["event"], event_id="evt-fix-2", fields={"email": "jo@example.com"})
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK) as run, patch(
        "core.lead_form_notifications.send_lead_slack_notification", return_value=True
    ) as slack, patch("core.contact_api._send_contact_email", return_value=True):
        first = _post(client, "interactive-intake", _interactive_body(trigger_id="trig_fix_1"))
        pending = first.get_json()["intake"]["pending_request_id"]
        assert _post(client, "interactive-intake", wrong).status_code == 409
        assert _post(client, "interactive-intake", wrong).status_code == 409

        fixed = _interactive_body(trigger_id="trig_fix_3")
        fixed["event"] = dict(wrong["event"], pending_request_id=pending)
        done = _post(client, "interactive-intake", fixed)

    assert done.status_code == 202
    assert done.get_json()["intake"]["complete"] is True
    assert run.call_count == 2
    assert slack.call_count == 1

    from core.automation_intake_trigger import CORRELATION_REJECTIONS
    from fikiri_automation import intake_recovery

    assert CORRELATION_REJECTIONS == intake_recovery.CORRELATION_REJECTIONS


def test_expired_open_intake_does_not_block_the_contact(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    again = _interactive_body(trigger_id="trig_exp_2")
    again["event"] = dict(again["event"], event_id="evt-exp-2")
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK):
        old = _post(client, "interactive-intake", _interactive_body(trigger_id="trig_exp_1"))
        old_id = old.get_json()["intake"]["intake_id"]
        db_optimizer.execute_query(
            "UPDATE automation_intakes SET expires_at=1 WHERE id=?", (old_id,), fetch=False
        )
        fresh = _post(client, "interactive-intake", again)

    assert fresh.status_code == 202
    assert fresh.get_json()["intake"]["intake_id"] != old_id
    status = db_optimizer.execute_query(
        "SELECT status FROM automation_intakes WHERE id=?", (old_id,)
    )[0]["status"]
    assert status == "escalated"


def test_simultaneous_first_message_conflict_is_409_without_pii_in_log(client, monkeypatch, caplog):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    clash = RuntimeError(
        'duplicate key value violates unique constraint "idx_automation_intakes_open_contact" '
        "DETAIL: Key (client_id, channel, contact_key)=(fikiri, sms, +15550100) already exists."
    )
    with patch("core.automation_intake_trigger._sdk_handle_event", side_effect=clash), patch(
        "core.automation_intake_trigger.run_flow"
    ) as run:
        resp = _post(client, "interactive-intake", _interactive_body(trigger_id="trig_clash"))
    assert resp.status_code == 409
    assert resp.get_json()["error_code"] == "INTAKE_CONFLICT"
    run.assert_not_called()
    assert "+15550100" not in caplog.text


def test_retry_is_not_marked_interrupted_by_its_old_receive_time(client, monkeypatch):
    from core.automation_intake_trigger import recover_stale_intake_receipts

    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    body = {"trigger_id": "trig_lead_slow_retry", "lead": {"email": "ana@example.com"}}
    reject = WindmillClientError("rejected", status_code=400, error_code="WINDMILL_HTTP_ERROR")

    def other_request_sweeps(*_args, **_kwargs):
        recover_stale_intake_receipts()
        return _RUN_OK

    with patch("core.automation_intake_trigger.run_flow", side_effect=reject) as run:
        assert _post(client, "lead-intake", body).status_code == 502
        db_optimizer.execute_query(
            "UPDATE automation_event_receipts SET received_at='2000-01-01 00:00:00' WHERE event_id=?",
            ("trig_lead_slow_retry",),
            fetch=False,
        )
        run.side_effect = other_request_sweeps
        assert _post(client, "lead-intake", body).status_code == 202
    assert _receipt_status("trig_lead_slow_retry") == "completed"


def test_intake_rate_limit_is_per_api_key(client, monkeypatch):
    from core.rate_limiter import RateLimitResult

    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    with patch(
        "core.rate_limiter.enhanced_rate_limiter.check_rate_limit",
        return_value=RateLimitResult(allowed=False, remaining=0, reset_time=0, retry_after=60),
    ) as limit, patch("core.automation_intake_trigger.run_flow") as run:
        resp = _post(client, "lead-intake", {"trigger_id": "trig_rl", "lead": {"email": "x@example.com"}})
    assert resp.status_code == 429
    assert limit.call_args.args[:2] == ("automation_intake", "key:42")
    run.assert_not_called()


def _crm_lead(email):
    rows = db_optimizer.execute_query(
        "SELECT id, name, phone, company, source, stage, notes, metadata FROM leads WHERE user_id=? AND lower(email)=lower(?)",
        (7, email),
    )
    return rows[0] if rows else None


def test_lead_intake_writes_crm_lead_with_next_action(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    body = {
        "trigger_id": "trig_crm_lead",
        "correlation_id": "corr_crm_lead",
        "lead": {
            "email": "crm-lead@example.com",
            "name": "Riley",
            "phone": "555-0144",
            "company": "Riley Co",
            "requested_service": "missed quote requests",
            "timeline": "this month",
        },
    }
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK), patch(
        "core.lead_form_notifications.send_lead_slack_notification", return_value=True
    ), patch("core.contact_api._send_contact_email", return_value=True):
        resp = _post(client, "lead-intake", body)
        again = _post(
            client,
            "lead-intake",
            {
                **body,
                "trigger_id": "trig_crm_lead_2",
                "correlation_id": "corr_crm_lead_2",
                "lead": {**body["lead"], "phone": "555-0199"},
            },
        )
    assert resp.status_code == 202
    assert again.status_code == 202
    row = _crm_lead("crm-lead@example.com")
    assert row is not None
    assert row["name"] == "Riley"
    assert row["phone"] == "555-0199"
    assert row["company"] == "Riley Co"
    assert row["source"] == "automation_intake"
    assert row["stage"] == "new"
    assert "missed quote requests" in row["notes"]
    assert "Follow up by" in row["notes"]
    meta = json.loads(row["metadata"])
    assert meta["next_action"].startswith("Reply during business hours")
    assert meta["timeline"] == "this month"
    assert meta["problem"] == "missed quote requests"
    count = db_optimizer.execute_query(
        "SELECT COUNT(*) AS n FROM leads WHERE user_id=? AND lower(email)=lower(?)",
        (7, "crm-lead@example.com"),
    )
    assert count[0]["n"] == 1


def test_interactive_intake_writes_crm_only_when_complete(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    before = db_optimizer.execute_query(
        "SELECT COUNT(*) AS n FROM leads WHERE user_id=? AND source=?",
        (7, "automation_intake"),
    )[0]["n"]
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK), patch(
        "core.lead_form_notifications.send_lead_slack_notification", return_value=True
    ), patch("core.contact_api._send_contact_email", return_value=True):
        first = _post(client, "interactive-intake", _interactive_body(trigger_id="trig_crm_open"))
        assert first.status_code == 202
        after_open = db_optimizer.execute_query(
            "SELECT COUNT(*) AS n FROM leads WHERE user_id=? AND source=?",
            (7, "automation_intake"),
        )[0]["n"]
        assert after_open == before
        pending = first.get_json()["intake"]["pending_request_id"]
        done = _interactive_body(trigger_id="trig_crm_done", correlation_id="corr_crm_done")
        done["event"] = dict(
            done["event"],
            event_id="evt-crm-done",
            pending_request_id=pending,
            fields={"email": "crm-intake@example.com"},
        )
        finished = _post(client, "interactive-intake", done)
    assert finished.status_code == 202
    row = _crm_lead("crm-intake@example.com")
    assert row is not None
    assert row["name"] == "Jordan Mitchell"
    assert "Follow up by" in row["notes"]
    assert json.loads(row["metadata"])["correlation_id"] == "corr_crm_done"


def test_crm_write_failure_stops_before_alert_and_can_retry(client, monkeypatch):
    monkeypatch.setenv("FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED", "1")
    _mock_key(monkeypatch)
    body = {
        "trigger_id": "trig_crm_fail",
        "lead": {"email": "crm-fail@example.com", "name": "Fail Case"},
    }
    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK) as run, patch(
        "core.automation_intake_trigger._write_crm_lead", return_value=False
    ), patch(
        "core.lead_form_notifications.send_lead_slack_notification", return_value=True
    ) as slack, patch("core.contact_api._send_contact_email", return_value=True) as email:
        failed = _post(client, "lead-intake", body)
    assert failed.status_code == 500
    assert failed.get_json()["error_code"] == "CRM_WRITE_FAILED"
    assert slack.call_count == 0 and email.call_count == 0
    run.assert_not_called()

    with patch("core.automation_intake_trigger.run_flow", return_value=_RUN_OK), patch(
        "core.lead_form_notifications.send_lead_slack_notification", return_value=True
    ) as slack, patch("core.contact_api._send_contact_email", return_value=True) as email:
        retried = _post(client, "lead-intake", body)
    assert retried.status_code == 202
    assert slack.call_count == 1 and email.call_count == 1
    assert _crm_lead("crm-fail@example.com") is not None


@pytest.mark.parametrize(
    "error",
    [ConnectionResetError("reset"), http.client.IncompleteRead(b"")],
)
def test_windmill_connection_errors_are_unknown_outcomes(error):
    from core.windmill_dev_client import _post_json

    with patch("urllib.request.urlopen", side_effect=error):
        with pytest.raises(WindmillClientError) as caught:
            _post_json("http://127.0.0.1:1/x", token="t", body={}, timeout_s=1)
    assert caught.value.error_code == "WINDMILL_UNREACHABLE"
