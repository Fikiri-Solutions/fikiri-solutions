"""Flask → Windmill interactive-intake and lead-intake triggers.

Disabled by default. Auth, audit, and receipt idempotency stay in Flask.
Windmill executes the existing laboratory flows. Public consultation intake
is not wired here; live Fikiri traffic stays gated for owner review.
"""

from __future__ import annotations

import hashlib
import html
import json
import logging
import sys
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from core.admin_audit import record_admin_audit
from core.automation_event_ingress import (
    CORRELATION_ID_RE,
    EVENT_ID_RE,
    IngressPrincipal,
    IngressResult,
    STATUS_COMPLETED,
    STATUS_FAILED,
    STATUS_PROCESSING,
    STATUS_UNKNOWN,
    _claim_receipt,
    _complete_receipt,
    _fail_receipt,
    _select_receipt,
    receipts_table_ready,
)
from core.automation_intake_store import (
    DbIntakeStore,
    intake_tables_ready,
    upsert_lead_contact,
)
from core.database_optimization import db_optimizer
from core.trace_context import set_trace_id
from core.windmill_dev_client import (
    WindmillClientError,
    WindmillDevConfig,
    interactive_intake_trigger_enabled,
    lead_intake_trigger_enabled,
    run_flow,
)

logger = logging.getLogger(__name__)

REQUIRED_SCOPE = "automation:ingress"
INTERACTIVE_SOURCE = "flask-interactive-intake"
INTERACTIVE_EVENT_TYPE = "automation.interactive_intake.triggered"
LEAD_SOURCE = "flask-lead-intake"
LEAD_EVENT_TYPE = "automation.lead_intake.triggered"
EVENT_VERSION = 1
INTERACTIVE_FLOW = "f/interactive_intake/interactive_intake"
LEAD_FLOW = "f/lead_management/lead_intake"
MAX_EVENT_JSON_BYTES = 8_192
MAX_LEAD_JSON_BYTES = 8_192
TENANT_RE = EVENT_ID_RE
MAX_PROVEN_ATTEMPTS = 2
STALE_PROCESSING_SECONDS = 120
UNKNOWN_ERROR_CODES = frozenset(
    {
        "WINDMILL_UNREACHABLE",
        "WINDMILL_TIMEOUT",
        "WINDMILL_BAD_RESULT",
        "WINDMILL_EMPTY_JOB_ID",
    }
)


def _payload_hash(material: Dict[str, Any]) -> str:
    raw = json.dumps(material, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _ids(
    raw: Dict[str, Any], trusted_tenant_id: Optional[str]
) -> Tuple[Optional[Dict[str, str]], Optional[Dict[str, Any]]]:
    trigger_id = raw.get("trigger_id")
    if trigger_id is None or trigger_id == "":
        trigger_id = f"trig_{uuid.uuid4().hex}"
    elif not isinstance(trigger_id, str) or not EVENT_ID_RE.match(trigger_id):
        return None, {
            "success": False,
            "error": "trigger_id invalid",
            "error_code": "INVALID_TRIGGER_ID",
        }

    correlation_id = raw.get("correlation_id")
    if correlation_id is None or correlation_id == "":
        correlation_id = f"corr_{uuid.uuid4().hex}"
    elif not isinstance(correlation_id, str) or not CORRELATION_ID_RE.match(correlation_id):
        return None, {
            "success": False,
            "error": "correlation_id invalid",
            "error_code": "INVALID_CORRELATION_ID",
        }

    if not isinstance(trusted_tenant_id, str) or not trusted_tenant_id.strip():
        return None, {
            "success": False,
            "error": "API key is not bound to a tenant",
            "error_code": "TENANT_REQUIRED",
        }
    tenant_id = trusted_tenant_id.strip()
    if not TENANT_RE.match(tenant_id):
        return None, {
            "success": False,
            "error": "authenticated tenant_id malformed",
            "error_code": "INVALID_TENANT",
        }
    claimed = raw.get("tenant_id")
    if isinstance(claimed, int):
        claimed = str(claimed)
    if claimed not in (None, ""):
        if not isinstance(claimed, str) or claimed.strip() != tenant_id:
            return None, {
                "success": False,
                "error": "request tenant_id does not match authenticated tenant",
                "error_code": "TENANT_MISMATCH",
            }
    return {
        "trigger_id": trigger_id,
        "correlation_id": correlation_id,
        "tenant_id": tenant_id,
    }, None


def validate_interactive_intake_payload(
    raw: Any, *, trusted_tenant_id: Optional[str] = None
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    if not isinstance(raw, dict):
        return None, {
            "success": False,
            "error": "JSON object required",
            "error_code": "INVALID_JSON",
        }
    allowed = {"event", "trigger_id", "correlation_id", "wait", "tenant_id"}
    unknown = set(raw.keys()) - allowed
    if unknown:
        return None, {
            "success": False,
            "error": "Unknown top-level fields",
            "error_code": "UNKNOWN_FIELDS",
            "fields": sorted(unknown),
        }
    event = raw.get("event")
    if not isinstance(event, dict):
        return None, {
            "success": False,
            "error": "event must be an object",
            "error_code": "INVALID_EVENT",
        }
    if "store_path" in event or "now" in event or "store_path" in raw or "now" in raw:
        return None, {
            "success": False,
            "error": "Caller-controlled store_path or now is not accepted",
            "error_code": "UNTRUSTED_PARAMETER",
        }
    try:
        encoded = json.dumps(event, separators=(",", ":"), ensure_ascii=True)
    except (TypeError, ValueError):
        return None, {
            "success": False,
            "error": "event must be JSON-serializable",
            "error_code": "INVALID_EVENT",
        }
    if len(encoded.encode("utf-8")) > MAX_EVENT_JSON_BYTES:
        return None, {
            "success": False,
            "error": "event payload too large",
            "error_code": "EVENT_TOO_LARGE",
        }
    ids, err = _ids(raw, trusted_tenant_id)
    if err is not None:
        return None, err
    assert ids is not None
    claimed = event.get("client_id")
    if claimed not in (None, "", ids["tenant_id"]):
        return None, {
            "success": False,
            "error": "event client_id does not match authenticated tenant",
            "error_code": "CLIENT_MISMATCH",
        }
    trusted_event = dict(event)
    trusted_event["client_id"] = ids["tenant_id"]
    return {
        "event": trusted_event,
        "trigger_id": ids["trigger_id"],
        "correlation_id": ids["correlation_id"],
        "tenant_id": ids["tenant_id"],
        "wait": bool(raw.get("wait") is True),
    }, None


def validate_lead_intake_payload(
    raw: Any, *, trusted_tenant_id: Optional[str] = None
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    if not isinstance(raw, dict):
        return None, {
            "success": False,
            "error": "JSON object required",
            "error_code": "INVALID_JSON",
        }
    allowed = {"lead", "trigger_id", "correlation_id", "wait", "tenant_id"}
    unknown = set(raw.keys()) - allowed
    if unknown:
        return None, {
            "success": False,
            "error": "Unknown top-level fields",
            "error_code": "UNKNOWN_FIELDS",
            "fields": sorted(unknown),
        }
    lead = raw.get("lead")
    if not isinstance(lead, dict):
        return None, {
            "success": False,
            "error": "lead must be an object",
            "error_code": "INVALID_LEAD",
        }
    try:
        encoded = json.dumps(lead, separators=(",", ":"), ensure_ascii=True)
    except (TypeError, ValueError):
        return None, {
            "success": False,
            "error": "lead must be JSON-serializable",
            "error_code": "INVALID_LEAD",
        }
    if len(encoded.encode("utf-8")) > MAX_LEAD_JSON_BYTES:
        return None, {
            "success": False,
            "error": "lead payload too large",
            "error_code": "LEAD_TOO_LARGE",
        }
    ids, err = _ids(raw, trusted_tenant_id)
    if err is not None:
        return None, err
    assert ids is not None
    claimed = lead.get("client_id")
    if claimed not in (None, "", ids["tenant_id"]):
        return None, {
            "success": False,
            "error": "lead client_id does not match authenticated tenant",
            "error_code": "CLIENT_MISMATCH",
        }
    trusted_lead = dict(lead)
    trusted_lead["client_id"] = ids["tenant_id"]
    return {
        "lead": trusted_lead,
        "trigger_id": ids["trigger_id"],
        "correlation_id": ids["correlation_id"],
        "tenant_id": ids["tenant_id"],
        "wait": bool(raw.get("wait") is True),
    }, None


def _disabled(flag_name: str) -> IngressResult:
    return IngressResult(
        http_status=503,
        body={
            "success": False,
            "error": f"Windmill intake trigger disabled (set {flag_name}=1)",
            "error_code": "TRIGGER_DISABLED",
        },
    )


def _sdk_handle_event(event: Dict[str, Any]) -> Dict[str, Any]:
    sdk_src = (
        Path(__file__).resolve().parents[1]
        / "sdks"
        / "Fikiri_Automation_SDK"
        / "Fikiri_Automation_SDK"
        / "src"
    )
    sdk_src_str = str(sdk_src)
    if sdk_src_str not in sys.path:
        sys.path.insert(0, sdk_src_str)
    from fikiri_automation.intake_recovery import handle_event

    return handle_event(DbIntakeStore(), event)


def _unknown_outcome(exc: WindmillClientError) -> bool:
    if exc.error_code in UNKNOWN_ERROR_CODES:
        return True
    if exc.error_code == "WINDMILL_HTTP_ERROR":
        return exc.status_code is None or int(exc.status_code) >= 500
    return False


def _attempt_count(source: str, event_id: str) -> int:
    try:
        rows = db_optimizer.execute_query(
            """SELECT attempt_count FROM automation_event_receipts
               WHERE source=? AND event_id=? LIMIT 1""",
            (source, event_id),
        )
    except Exception:
        return 1
    if not rows:
        return 1
    try:
        return int(rows[0].get("attempt_count") or 1)
    except (TypeError, ValueError):
        return 1


def _mark_unknown(source: str, event_id: str, *, error_code: str, job_id: Optional[str] = None) -> None:
    result_code = f"wm_job:{job_id}" if job_id else None
    db_optimizer.execute_query(
        """
        UPDATE automation_event_receipts
        SET status = ?, error_code = ?, result_code = COALESCE(?, result_code),
            completed_at = CURRENT_TIMESTAMP
        WHERE source = ? AND event_id = ? AND status = ?
        """,
        (STATUS_UNKNOWN, error_code, result_code, source, event_id, STATUS_PROCESSING),
        fetch=False,
    )


def _reclaim_failed_receipt(source: str, event_id: str, request_hash: str) -> bool:
    changed = db_optimizer.execute_query(
        """
        UPDATE automation_event_receipts
        SET status = ?, error_code = NULL, completed_at = NULL,
            received_at = CURRENT_TIMESTAMP,
            attempt_count = COALESCE(attempt_count, 1) + 1
        WHERE source = ? AND event_id = ? AND request_hash = ?
          AND status = ? AND COALESCE(attempt_count, 1) < ?
        """,
        (
            STATUS_PROCESSING,
            source,
            event_id,
            request_hash,
            STATUS_FAILED,
            MAX_PROVEN_ATTEMPTS,
        ),
        fetch=False,
    )
    return bool(changed)


def recover_stale_intake_receipts(*, max_age_s: int = STALE_PROCESSING_SECONDS) -> int:
    if db_optimizer.db_type == "postgresql":
        sql = """
            UPDATE automation_event_receipts
            SET status = ?, error_code = ?, completed_at = CURRENT_TIMESTAMP
            WHERE status = ?
              AND source IN (?, ?)
              AND received_at <= (CURRENT_TIMESTAMP - (? * INTERVAL '1 second'))
        """
        params = (
            STATUS_UNKNOWN,
            "DISPATCH_INTERRUPTED",
            STATUS_PROCESSING,
            INTERACTIVE_SOURCE,
            LEAD_SOURCE,
            int(max_age_s),
        )
    else:
        sql = """
            UPDATE automation_event_receipts
            SET status = ?, error_code = ?, completed_at = CURRENT_TIMESTAMP
            WHERE status = ?
              AND source IN (?, ?)
              AND datetime(received_at) <= datetime('now', ?)  -- noqa: pg-audit (SQLite branch)
        """
        params = (
            STATUS_UNKNOWN,
            "DISPATCH_INTERRUPTED",
            STATUS_PROCESSING,
            INTERACTIVE_SOURCE,
            LEAD_SOURCE,
            f"-{int(max_age_s)} seconds",
        )
    changed = db_optimizer.execute_query(sql, params, fetch=False)
    return int(changed or 0)


CORRELATION_REJECTIONS = frozenset(
    {
        "invalid_pending_request_id",
        "unknown_pending_request_id",
        "client_mismatch",
        "correlation_mismatch",
        "intake_mismatch",
        "unknown_intake_id",
        "missing_pending_request_id",
    }
)


def _intake_view(source: str, state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The API's own intake record. Windmill keeps a separate store with different request IDs."""
    if source != INTERACTIVE_SOURCE:
        return None
    if state.get("reason") in CORRELATION_REJECTIONS:
        return {"accepted": False, "reason": state.get("reason")}
    return {
        key: state.get(key)
        for key in (
            "intake_id",
            "status",
            "complete",
            "missing",
            "invalid",
            "prompt",
            "pending_request_id",
            "next_action",
            "accepted",
            "reason",
            "duplicate_event",
        )
    }


def _is_unique_violation(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "unique" in msg or "duplicate key" in msg


def _apply_business_state(source: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    if source == INTERACTIVE_SOURCE:
        return _sdk_handle_event(payload["event"])
    if source == LEAD_SOURCE:
        return upsert_lead_contact(payload["tenant_id"], payload["lead"])
    return {}


_QUALIFICATION_KEYS = (
    "requested_service",
    "problem",
    "decision_maker",
    "urgency",
    "budget",
    "timeline",
)


def _crm_intake_fields(
    source: str, payload: Dict[str, Any], state: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """Lead details worth a CRM row. Interactive intakes wait until they are complete."""
    if source == LEAD_SOURCE:
        lead = payload.get("lead") if isinstance(payload.get("lead"), dict) else {}
        fields = dict(lead)
    elif (
        source == INTERACTIVE_SOURCE
        and state.get("complete")
        and state.get("accepted")
        and not state.get("duplicate_event")
    ):
        fields = dict(state.get("collected") or {})
    else:
        return None
    email = fields.get("email")
    if not isinstance(email, str) or "@" not in email:
        return None
    return fields


def _write_crm_lead(user_id: int, fields: Dict[str, Any], correlation_id: str) -> bool:
    """Create or merge the account's CRM lead. Email stays unique for that account."""
    from crm.service import (
        _crm_meta_dict,
        _crm_tags_list,
        enhanced_crm_service,
        normalize_lead_email,
    )

    email = normalize_lead_email(fields.get("email"))
    name = fields.get("name")
    if not isinstance(name, str) or not name.strip():
        name = email.split("@", 1)[0]
    else:
        name = name.strip()
    problem = ""
    for key in ("requested_service", "problem"):
        value = fields.get(key)
        if isinstance(value, str) and value.strip():
            problem = " ".join(value.split())[:300]
            break
    follow_up = (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
    next_action = "Reply during business hours and agree the next step."
    notes = (
        f"Problem: {problem or 'not stated'}. "
        f"Next action: {next_action} Follow up by {follow_up}."
    )
    metadata: Dict[str, Any] = {
        "intake_source": "automation_intake",
        "correlation_id": correlation_id,
        "next_action": next_action,
        "follow_up_date": follow_up,
    }
    if problem:
        metadata["problem"] = problem
    for key in _QUALIFICATION_KEYS:
        value = fields.get(key)
        if isinstance(value, str) and value.strip() and key not in metadata:
            metadata[key] = " ".join(value.split())[:300]

    lead_data = {
        "email": email,
        "name": name[:200],
        "phone": fields.get("phone") if isinstance(fields.get("phone"), str) else None,
        "company": fields.get("company") if isinstance(fields.get("company"), str) else None,
        "source": "automation_intake",
        "stage": "new",
        "notes": notes,
        "tags": ["automation-intake"],
        "metadata": metadata,
        "correlation_id": correlation_id,
    }
    try:
        result = enhanced_crm_service.create_lead(user_id, lead_data)
        if result.get("success"):
            return True
        if result.get("error_code") != "LEAD_EXISTS":
            logger.warning("automation_intake_crm_write_failed")
            return False
        rows = db_optimizer.execute_query(
            """SELECT id, notes, metadata, tags FROM leads
               WHERE user_id = ? AND lower(email) = lower(?) AND withdrawn_at IS NULL
               LIMIT 1""",
            (user_id, email),
        )
        if not rows:
            logger.warning("automation_intake_crm_write_failed")
            return False
        row = rows[0]
        old_meta = _crm_meta_dict(row.get("metadata"))
        if correlation_id and old_meta.get("correlation_id") == correlation_id:
            return True
        merged_meta = {**old_meta, **metadata}
        old_notes = row.get("notes") or ""
        new_notes = f"{old_notes}\n\n{notes}" if old_notes else notes
        tags = list(dict.fromkeys([*_crm_tags_list(row.get("tags")), "automation-intake"]))
        updates: Dict[str, Any] = {
            "name": name[:200],
            "notes": new_notes[:65000],
            "metadata": merged_meta,
            "tags": tags,
            "correlation_id": correlation_id,
        }
        if lead_data["phone"]:
            updates["phone"] = lead_data["phone"]
        if lead_data["company"]:
            updates["company"] = lead_data["company"]
        updated = enhanced_crm_service.update_lead(int(row["id"]), user_id, updates)
        if not updated.get("success"):
            logger.warning("automation_intake_crm_write_failed")
            return False
        return True
    except Exception:
        logger.warning("automation_intake_crm_write_failed")
        return False


def _owner_alert(
    source: str, payload: Dict[str, Any], state: Dict[str, Any]
) -> Optional[Tuple[str, Dict[str, Any]]]:
    """Every lead, and each interactive intake once, on the event that completes it."""
    if source == LEAD_SOURCE:
        lead = payload["lead"]
        details = {
            key: lead.get(key)
            for key in ("name", "email", "phone", "company", "requested_service")
        }
        return f"New lead: {lead.get('name') or lead.get('email')}", details
    if (
        source == INTERACTIVE_SOURCE
        and state.get("complete")
        and state.get("accepted")
        and not state.get("duplicate_event")
    ):
        event = payload["event"]
        details = dict(state.get("collected") or {})
        details["channel"] = event.get("channel")
        details["contact"] = event.get("contact_key")
        return f"Intake completed: {details.get('name') or event.get('contact_key')}", details
    return None


def _send_owner_email(subject: str, body: str) -> None:
    from core.contact_api import CONTACT_TO_EMAIL, _send_contact_email

    if not _send_contact_email(CONTACT_TO_EMAIL, subject, body):
        logger.warning("automation_intake_owner_email_not_sent")


def _notify_owner(source: str, payload: Dict[str, Any], state: Dict[str, Any]) -> None:
    """Slack plus the business inbox. Never raises: the intake is already saved."""
    try:
        alert = _owner_alert(source, payload, state)
        if alert is None:
            return
        title, details = alert
        # Visitor text in the subject: a line break makes the mail library reject the header.
        title = " ".join(title.split())[:150]
        details["tenant"] = payload["tenant_id"]
        details["trigger_id"] = payload["trigger_id"]
        rows = [
            (key.replace("_", " ").capitalize(), str(value))
            for key, value in details.items()
            if value not in (None, "")
        ]

        from core.lead_form_notifications import (
            _is_test_mode,
            lead_dedupe_key,
            send_lead_slack_notification,
        )
    except Exception as exc:
        logger.error("automation_intake_owner_alert_failed: %s", exc)
        return

    try:
        send_lead_slack_notification(
            title=title,
            text="Received through the automation intake API.",
            fields=[{"title": label, "value": value, "short": True} for label, value in rows],
            dedupe_key=lead_dedupe_key(
                source, payload["tenant_id"], _payload_hash({"t": payload["trigger_id"]})
            ),
        )
    except Exception as exc:
        logger.error("automation_intake_owner_slack_failed: %s", exc)

    try:
        from core.email_branding import wrap_html_email_body

        body = wrap_html_email_body(
            "\n".join(
                f"<p><strong>{html.escape(label)}:</strong> {html.escape(value)}</p>"
                for label, value in rows
            )
        )
        if _is_test_mode():
            _send_owner_email(title, body)
        else:
            threading.Thread(
                target=_send_owner_email,
                args=(title, body),
                daemon=True,
                name="intake-owner-email",
            ).start()
    except Exception as exc:
        logger.error("automation_intake_owner_email_failed: %s", exc)


def _dispatch(
    *,
    enabled: bool,
    flag_name: str,
    source: str,
    event_type: str,
    flow_path: str,
    payload: Dict[str, Any],
    flow_args: Dict[str, Any],
    request_hash: str,
    principal: IngressPrincipal,
    ip_address: Optional[str],
    user_agent: Optional[str],
    config: Optional[WindmillDevConfig],
) -> IngressResult:
    if not enabled:
        return _disabled(flag_name)
    if not receipts_table_ready():
        return IngressResult(
            http_status=503,
            body={
                "success": False,
                "error": "automation_event_receipts table not applied",
                "error_code": "SCHEMA_NOT_READY",
            },
        )
    if not intake_tables_ready():
        return IngressResult(
            http_status=503,
            body={
                "success": False,
                "error": "automation intake tables not applied",
                "error_code": "SCHEMA_NOT_READY",
            },
        )

    recover_stale_intake_receipts()
    set_trace_id(payload["correlation_id"])
    claim_payload = {
        "source": source,
        "event_id": payload["trigger_id"],
        "event_type": event_type,
        "event_version": EVENT_VERSION,
        "tenant_id": payload.get("tenant_id"),
        "correlation_id": payload["correlation_id"],
    }
    receipt, dup = _claim_receipt(
        payload=claim_payload,
        request_hash=request_hash,
        principal=principal,
    )
    already_alerted = False
    if dup is not None:
        existing = _select_receipt(source, payload["trigger_id"])
        if (
            existing
            and existing.get("status") == STATUS_FAILED
            and existing.get("request_hash") == request_hash
            and _attempt_count(source, payload["trigger_id"]) < MAX_PROVEN_ATTEMPTS
            and _reclaim_failed_receipt(source, payload["trigger_id"], request_hash)
        ):
            # These attempts stopped before the owner alert.
            already_alerted = existing.get("error_code") not in (
                "PERSIST_FAILED",
                "INTAKE_CONFLICT",
                "INTAKE_REJECTED",
                "CRM_WRITE_FAILED",
            )
            receipt = _select_receipt(source, payload["trigger_id"])
            dup = None
        else:
            return dup
    assert receipt is not None

    try:
        state = _apply_business_state(source, payload)
    except Exception as exc:
        # The database message can quote the visitor's contact key.
        logger.error("automation_intake_persist_failed: %s", type(exc).__name__)
        conflict = source == INTERACTIVE_SOURCE and _is_unique_violation(exc)
        error_code = "INTAKE_CONFLICT" if conflict else "PERSIST_FAILED"
        _fail_receipt(source, payload["trigger_id"], error_code=error_code)
        return IngressResult(
            http_status=409 if conflict else 500,
            body={
                "success": False,
                "error": (
                    "Another message for this contact was saved at the same time"
                    if conflict
                    else "Failed to persist intake state"
                ),
                "error_code": error_code,
                "trigger_id": payload["trigger_id"],
                "correlation_id": payload["correlation_id"],
            },
        )
    intake = _intake_view(source, state)
    if state.get("reason") in CORRELATION_REJECTIONS:
        _fail_receipt(source, payload["trigger_id"], error_code="INTAKE_REJECTED")
        return IngressResult(
            http_status=409,
            body={
                "success": False,
                "error": "Event does not match an open intake",
                "error_code": "INTAKE_REJECTED",
                "trigger_id": payload["trigger_id"],
                "correlation_id": payload["correlation_id"],
                "intake": intake,
            },
        )
    crm_fields = _crm_intake_fields(source, payload, state)
    if crm_fields is not None and not _write_crm_lead(
        principal.user_id, crm_fields, payload["correlation_id"]
    ):
        _fail_receipt(source, payload["trigger_id"], error_code="CRM_WRITE_FAILED")
        return IngressResult(
            http_status=500,
            body={
                "success": False,
                "error": "Failed to save the lead in the CRM",
                "error_code": "CRM_WRITE_FAILED",
                "trigger_id": payload["trigger_id"],
                "correlation_id": payload["correlation_id"],
            },
        )
    if not already_alerted:
        _notify_owner(source, payload, state)

    try:
        run = run_flow(
            flow_args,
            flow_path=flow_path,
            config=config,
            wait=payload["wait"],
        )
    except WindmillClientError as exc:
        if _unknown_outcome(exc):
            _mark_unknown(source, payload["trigger_id"], error_code=exc.error_code)
            status = STATUS_UNKNOWN
            review_required = True
        else:
            _fail_receipt(source, payload["trigger_id"], error_code=exc.error_code)
            status = STATUS_FAILED
            review_required = _attempt_count(source, payload["trigger_id"]) >= MAX_PROVEN_ATTEMPTS
        record_admin_audit(
            actor_user_id=principal.user_id,
            action="automation.windmill.trigger",
            target_type="windmill_flow",
            target_id=flow_path,
            metadata={
                "trigger_id": payload["trigger_id"],
                "api_key_id": principal.api_key_id,
                "key_prefix": principal.key_prefix,
                "wait": payload["wait"],
                "error_code": exc.error_code,
                "status": status,
            },
            ip_address=ip_address,
            user_agent=user_agent,
            outcome="error",
            capability=REQUIRED_SCOPE,
            correlation_id=payload["correlation_id"],
        )
        http_status = 503 if exc.error_code in ("WINDMILL_TOKEN_MISSING", "TRIGGER_DISABLED") else 502
        failure: Dict[str, Any] = {
            "success": False,
            "error": "Windmill trigger failed",
            "error_code": exc.error_code,
            "status": status,
            "review_required": review_required,
            "trigger_id": payload["trigger_id"],
            "correlation_id": payload["correlation_id"],
        }
        if intake is not None:
            failure["intake"] = intake
        return IngressResult(http_status=http_status, body=failure)

    job_id = run.get("job_id")
    result_code = f"wm_job:{job_id}" if job_id else "wm_wait_ok"
    _complete_receipt(source, payload["trigger_id"], result_code=result_code[:240])
    record_admin_audit(
        actor_user_id=principal.user_id,
        action="automation.windmill.trigger",
        target_type="windmill_flow",
        target_id=run.get("script_path"),
        after={
            "trigger_id": payload["trigger_id"],
            "job_id": job_id,
            "wait": payload["wait"],
            "workspace": run.get("workspace"),
            "flow_path": run.get("script_path"),
        },
        metadata={
            "api_key_id": principal.api_key_id,
            "key_prefix": principal.key_prefix,
            "result_code": result_code,
        },
        ip_address=ip_address,
        user_agent=user_agent,
        outcome="success",
        capability=REQUIRED_SCOPE,
        correlation_id=payload["correlation_id"],
    )
    body: Dict[str, Any] = {
        "success": True,
        "status": STATUS_COMPLETED,
        "duplicate": False,
        "trigger_id": payload["trigger_id"],
        "correlation_id": payload["correlation_id"],
        "workspace": run.get("workspace"),
        "flow_path": run.get("script_path"),
        "wait": payload["wait"],
        "result_code": result_code,
    }
    if job_id:
        body["job_id"] = job_id
    if intake is not None:
        body["intake"] = intake
    elif payload["wait"]:
        body["result"] = run.get("result")
    return IngressResult(http_status=202 if not payload["wait"] else 200, body=body)


def handle_interactive_intake_trigger(
    payload: Dict[str, Any],
    *,
    principal: IngressPrincipal,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    config: Optional[WindmillDevConfig] = None,
) -> IngressResult:
    return _dispatch(
        enabled=interactive_intake_trigger_enabled(),
        flag_name="FIKIRI_INTERACTIVE_INTAKE_TRIGGER_ENABLED",
        source=INTERACTIVE_SOURCE,
        event_type=INTERACTIVE_EVENT_TYPE,
        flow_path=INTERACTIVE_FLOW,
        payload=payload,
        flow_args={"event": payload["event"]},
        request_hash=_payload_hash({"event": payload["event"], "wait": payload["wait"]}),
        principal=principal,
        ip_address=ip_address,
        user_agent=user_agent,
        config=config,
    )


def handle_lead_intake_trigger(
    payload: Dict[str, Any],
    *,
    principal: IngressPrincipal,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    config: Optional[WindmillDevConfig] = None,
) -> IngressResult:
    return _dispatch(
        enabled=lead_intake_trigger_enabled(),
        flag_name="FIKIRI_LEAD_INTAKE_TRIGGER_ENABLED",
        source=LEAD_SOURCE,
        event_type=LEAD_EVENT_TYPE,
        flow_path=LEAD_FLOW,
        payload=payload,
        flow_args={"lead": payload["lead"], "client_id": payload["tenant_id"]},
        request_hash=_payload_hash({"lead": payload["lead"], "wait": payload["wait"]}),
        principal=principal,
        ip_address=ip_address,
        user_agent=user_agent,
        config=config,
    )
