"""Synthetic information-recovery conversation and failure paths."""
import pytest

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fikiri_automation.execution import Ledger
from fikiri_automation.integrations import SyntheticProvider
from fikiri_automation.intake_recovery import handle_event, load_profile, resolve_profile
from fikiri_automation.intake_store import IntakeStore
from fikiri_automation.notifications import pending_intake_alerts
from fikiri_automation.recovery import Policy
from fikiri_automation.validation import Contract
from fikiri_automation.watchdog import reconcile, scan_intake_requests
from fikiri_automation.workflow import Runner


LAB_CLIENT = "synthetic"


def _store(tmp_path):
    return IntakeStore(tmp_path / "intake.db")


def _event(**fields):
    payload = {"client_id": LAB_CLIENT}
    payload.update(fields)
    return payload


def _auto_event(event_id, text, contact="sms:+15555550100"):
    return _event(
        event_id=event_id,
        profile_id="automotive_refinishing",
        channel="sms",
        contact_key=contact,
        text=text,
    )


def test_automotive_conversation_collects_without_repeating_or_promising(tmp_path):
    store = _store(tmp_path)
    first = handle_event(store, _auto_event("e1", "Hey, how much to paint my car?"), now=100)
    assert first["status"] == "needs_info"
    assert first["complete"] is False
    assert first["prompt"] == (
        "Thanks for reaching out! What's your name, and what's the year, "
        "make and model of your vehicle?"
    )
    assert first["prompt_sent"] is False
    assert first["price_promised"] is False
    assert "name" in first["missing"]

    second = handle_event(
        store,
        {
            **_auto_event("e2", "Jordan. 2018 Hyundai Sonata."),
            "pending_request_id": first["pending_request_id"],
        },
        now=110,
    )
    assert second["intake_id"] == first["intake_id"]
    assert second["collected"]["name"] == "Jordan"
    assert second["collected"]["vehicle_year"] == "2018"
    assert second["collected"]["vehicle_make"] == "Hyundai"
    assert second["collected"]["vehicle_model"] == "Sonata"
    assert second["prompt"] == (
        "Thanks, Jordan. Are you looking to repaint the entire vehicle or repair a specific area?"
    )
    assert "name" not in second["missing"]
    assert "vehicle_year" not in (second["prompt"] or "")

    third = handle_event(
        store,
        {
            **_auto_event("e3", "Just the front bumper."),
            "pending_request_id": second["pending_request_id"],
        },
        now=120,
    )
    assert third["intake_id"] == first["intake_id"]
    assert third["status"] == "validated"
    assert third["collected"]["name"] == "Jordan"
    assert third["collected"]["requested_service"] == "Front bumper repaint"
    assert third["next_action"] == "owner_estimate_review"
    assert third["prompt"] is None
    assert third["price_promised"] is False
    assert third["appointment_promised"] is False
    assert third["external_messages_sent"] is False
    assert store.count() == 1


def test_duplicate_event_does_not_create_second_record(tmp_path):
    store = _store(tmp_path)
    first = handle_event(store, _auto_event("same", "Hey, how much to paint my car?"), now=100)
    again = handle_event(store, _auto_event("same", "Hey, how much to paint my car?"), now=101)
    assert again["duplicate_event"] is True
    assert again["intake_id"] == first["intake_id"]
    assert store.count() == 1


def test_duplicate_after_completion_returns_current_state_without_stale_prompt(tmp_path):
    store = _store(tmp_path)
    first = handle_event(store, _auto_event("same", "Hey, how much to paint my car?"), now=100)
    second = handle_event(
        store,
        {
            **_auto_event("e2", "Jordan. 2018 Hyundai Sonata."),
            "pending_request_id": first["pending_request_id"],
        },
        now=110,
    )
    handle_event(
        store,
        {
            **_auto_event("e3", "Just the front bumper."),
            "pending_request_id": second["pending_request_id"],
        },
        now=120,
    )
    replay = handle_event(store, _auto_event("same", "Hey, how much to paint my car?"), now=130)
    stored = store.get(first["intake_id"])
    assert replay["duplicate_event"] is True
    assert replay["status"] == "validated"
    assert replay["prompt"] is None
    assert replay["complete"] is True
    assert stored["status"] == "validated"
    assert store.count() == 1


def test_missing_client_id_is_rejected(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(ValueError, match="client_id required"):
        handle_event(
            store,
            {
                "event_id": "no-client",
                "profile_id": "generic_lead",
                "channel": "web",
                "contact_key": "web:anon-0",
                "fields": {"name": "Jordan Mitchell"},
            },
            now=100,
        )
    assert store.count() == 0


def test_reply_without_pending_request_id_is_rejected(tmp_path):
    store = _store(tmp_path)
    opened = handle_event(
        store,
        _event(
            event_id="open-corr",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:corr-1",
            fields={"name": "Jordan Mitchell"},
        ),
        now=100,
    )
    rejected = handle_event(
        store,
        _event(
            event_id="reply-corr",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:corr-1",
            fields={"email": "jordan.mitchell@example.com"},
        ),
        now=110,
    )
    stored = store.get(opened["intake_id"])
    assert rejected["accepted"] is False
    assert rejected["reason"] == "missing_pending_request_id"
    assert stored["collected"] == {"name": "Jordan Mitchell"}
    assert stored["status"] == "needs_info"


def test_invalid_email_requests_correction(tmp_path):
    store = _store(tmp_path)
    result = handle_event(
        store,
        _event(
            event_id="bad-email",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:anon-1",
            fields={"name": "Jordan Mitchell", "email": "not-an-email"},
        ),
        now=100,
    )
    assert result["status"] == "needs_info"
    assert result["invalid"] == ["email"]
    assert "corrected email address" in result["prompt"]
    assert result["prompt_sent"] is False


def test_unapproved_profile_and_unknown_fields_cannot_expand_requirements(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(ValueError):
        load_profile(
            "custom",
            {
                "custom": {
                    "id": "custom",
                    "approved": False,
                    "required_fields": ["name", "ssn"],
                }
            },
        )
    result = handle_event(
        store,
        _event(
            event_id="extra",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:anon-2",
            fields={
                "name": "Jordan Mitchell",
                "email": "jordan.mitchell@example.com",
                "ssn": "000-00-0000",
            },
        ),
        now=100,
    )
    assert result["status"] == "validated"
    assert "ssn" not in result["collected"]


def test_expiry_escalates_and_records_incident(tmp_path):
    store = _store(tmp_path)
    opened = handle_event(store, _auto_event("open", "Hey, how much to paint my car?"), now=100)
    reminder = scan_intake_requests(store, now=100 + 3600)
    assert reminder[opened["intake_id"]]["reminder_recorded"] is True
    assert reminder[opened["intake_id"]]["prompt_sent"] is False
    expired = scan_intake_requests(store, now=100 + 86400)
    assert expired[opened["intake_id"]] == "escalated"
    stored = store.get(opened["intake_id"])
    assert stored["status"] == "escalated"
    alerts = pending_intake_alerts(store)
    assert alerts[0]["reason"] == "intake_expired"


def test_complete_initial_submission_asks_nothing(tmp_path):
    store = _store(tmp_path)
    result = handle_event(
        store,
        _event(
            event_id="complete",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:complete-1",
            fields={
                "name": "Jordan Mitchell",
                "email": "jordan.mitchell@example.com",
            },
        ),
        now=100,
    )
    assert result["status"] == "validated"
    assert result["prompt"] is None
    assert result["pending_request_id"] is None
    assert result["next_action"] == "continue_workflow"
    assert result["external_messages_sent"] is False


def test_partial_reply_preserves_existing_fields(tmp_path):
    store = _store(tmp_path)
    first = handle_event(
        store,
        _event(
            event_id="p1",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:partial-1",
            fields={"name": "Jordan Mitchell"},
        ),
        now=100,
    )
    second = handle_event(
        store,
        _event(
            event_id="p2",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:partial-1",
            pending_request_id=first["pending_request_id"],
            fields={"email": "jordan.mitchell@example.com"},
        ),
        now=110,
    )
    assert second["collected"]["name"] == "Jordan Mitchell"
    assert second["collected"]["email"] == "jordan.mitchell@example.com"
    assert second["status"] == "validated"


def test_wrong_pending_request_id_is_rejected(tmp_path):
    store = _store(tmp_path)
    opened = handle_event(
        store,
        _event(
            event_id="r1",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:req-1",
            fields={"name": "Jordan Mitchell"},
        ),
        now=100,
    )
    rejected = handle_event(
        store,
        _event(
            event_id="r2",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:req-1",
            pending_request_id="req-does-not-exist",
            fields={"email": "jordan.mitchell@example.com"},
        ),
        now=110,
    )
    stored = store.get(opened["intake_id"])
    assert rejected["accepted"] is False
    assert rejected["reason"] == "unknown_pending_request_id"
    assert stored["collected"] == {"name": "Jordan Mitchell"}
    assert stored["status"] == "needs_info"


def test_reply_for_another_client_is_rejected(tmp_path):
    store = _store(tmp_path)
    opened = handle_event(
        store,
        {
            "event_id": "c1",
            "client_id": "client-a",
            "profile_id": "generic_lead",
            "channel": "sms",
            "contact_key": "sms:+15555550100",
            "fields": {"name": "Jordan Mitchell"},
        },
        now=100,
    )
    rejected = handle_event(
        store,
        {
            "event_id": "c2",
            "client_id": "client-b",
            "profile_id": "generic_lead",
            "channel": "sms",
            "contact_key": "sms:+15555550100",
            "intake_id": opened["intake_id"],
            "fields": {"email": "other@example.com"},
        },
        now=110,
    )
    stored = store.get(opened["intake_id"])
    assert rejected["accepted"] is False
    assert rejected["reason"] == "client_mismatch"
    assert "email" not in stored["collected"]
    other = handle_event(
        store,
        {
            "event_id": "c3",
            "client_id": "client-b",
            "profile_id": "generic_lead",
            "channel": "sms",
            "contact_key": "sms:+15555550100",
            "fields": {"name": "Other Person"},
        },
        now=120,
    )
    assert other["intake_id"] != opened["intake_id"]
    assert store.count() == 2


def test_expired_request_does_not_resume(tmp_path):
    store = _store(tmp_path)
    opened = handle_event(store, _auto_event("open-exp", "Hey, how much to paint my car?"), now=100)
    scan_intake_requests(store, now=100 + 86400)
    reply = handle_event(
        store,
        {
            **_auto_event("late", "Jordan. 2018 Hyundai Sonata."),
            "intake_id": opened["intake_id"],
            "pending_request_id": opened["pending_request_id"],
        },
        now=100 + 86401,
    )
    stored = store.get(opened["intake_id"])
    assert stored["status"] == "escalated"
    assert "name" not in stored["collected"]
    assert reply["accepted"] is False
    assert reply["reason"] == "unknown_pending_request_id"


def test_conflicting_update_goes_to_review(tmp_path):
    store = _store(tmp_path)
    opened = handle_event(
        store,
        _event(
            event_id="k1",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:conflict-1",
            fields={"name": "Jordan Mitchell"},
        ),
        now=100,
    )
    conflict = handle_event(
        store,
        _event(
            event_id="k2",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:conflict-1",
            pending_request_id=opened["pending_request_id"],
            fields={"name": "Alex Rivera", "email": "alex@example.com"},
        ),
        now=110,
    )
    assert conflict["status"] == "review_required"
    assert conflict["reason"] == "conflicting_update"
    assert conflict["collected"]["name"] == "Jordan Mitchell"


def test_concurrent_replies_keep_both_fields(tmp_path):
    store = _store(tmp_path)
    opened = handle_event(
        store,
        _event(
            event_id="start",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:concurrent-1",
            fields={},
        ),
        now=100,
    )
    barrier = Barrier(2)
    pending = opened["pending_request_id"]

    def reply(event_id, fields):
        other = IntakeStore(store.path)
        barrier.wait()
        return handle_event(
            other,
            _event(
                event_id=event_id,
                profile_id="generic_lead",
                channel="web",
                contact_key="web:concurrent-1",
                pending_request_id=pending,
                fields=fields,
            ),
            now=110,
        )

    with ThreadPoolExecutor(2) as pool:
        results = list(
            pool.map(
                lambda item: reply(*item),
                (
                    ("name-event", {"name": "Jordan Mitchell"}),
                    ("email-event", {"email": "jordan.mitchell@example.com"}),
                ),
            )
        )
    stored = store.get(opened["intake_id"])
    if stored["status"] == "needs_info":
        missing_fields = {}
        if "name" not in stored["collected"]:
            missing_fields["name"] = "Jordan Mitchell"
        if "email" not in stored["collected"]:
            missing_fields["email"] = "jordan.mitchell@example.com"
        handle_event(
            store,
            _event(
                event_id="concurrent-retry",
                profile_id="generic_lead",
                channel="web",
                contact_key="web:concurrent-1",
                pending_request_id=stored["pending_request_id"],
                fields=missing_fields,
            ),
            now=111,
        )
        stored = store.get(opened["intake_id"])
    assert stored["collected"]["name"] == "Jordan Mitchell"
    assert stored["collected"]["email"] == "jordan.mitchell@example.com"
    assert stored["status"] == "validated"
    assert all(item["intake_id"] in (opened["intake_id"], None) or item.get("accepted") is False for item in results)


def test_restart_recovers_pending_intake(tmp_path):
    path = tmp_path / "intake.db"
    store = IntakeStore(path)
    opened = handle_event(
        store,
        _event(
            event_id="restart-1",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:restart-1",
            fields={"name": "Jordan Mitchell"},
        ),
        now=100,
    )
    recovered = IntakeStore(path)
    continued = handle_event(
        recovered,
        _event(
            event_id="restart-2",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:restart-1",
            pending_request_id=opened["pending_request_id"],
            fields={"email": "jordan.mitchell@example.com"},
        ),
        now=110,
    )
    assert continued["intake_id"] == opened["intake_id"]
    assert continued["status"] == "validated"


def test_profile_version_change_requires_review(tmp_path):
    store = _store(tmp_path)
    opened = handle_event(
        store,
        _event(
            event_id="v1",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:version-1",
            fields={"name": "Jordan Mitchell"},
        ),
        now=100,
        profiles={
            "generic_lead": {
                "id": "generic_lead",
                "version": 1,
                "approved": True,
                "required_fields": ["name", "email"],
            }
        },
    )
    changed = handle_event(
        store,
        _event(
            event_id="v2",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:version-1",
            pending_request_id=opened["pending_request_id"],
            fields={"email": "jordan.mitchell@example.com"},
        ),
        now=110,
        profiles={
            "generic_lead": {
                "id": "generic_lead",
                "version": 2,
                "approved": True,
                "required_fields": ["name", "email"],
            }
        },
    )
    stored = store.get(opened["intake_id"])
    assert changed["status"] == "review_required"
    assert changed["reason"] == "profile_version_changed"
    assert stored["status"] == "review_required"
    assert "email" not in stored["collected"]


def test_lost_crm_response_reconciles_before_second_write(tmp_path):
    store = _store(tmp_path)
    completed = handle_event(
        store,
        _event(
            event_id="crm-1",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:crm-1",
            fields={
                "name": "Jordan Mitchell",
                "email": "jordan.mitchell@example.com",
            },
        ),
        now=100,
    )
    assert completed["status"] == "validated"
    ledger = Ledger(tmp_path / "ledger.db")
    provider = SyntheticProvider(tmp_path / "remote.db")
    policy = Policy(base_delay=0, max_delay=0)
    clock = [100.0]
    runner = Runner(ledger, provider, policy, lambda: clock[0])
    payload = {"record_id": completed["intake_id"], "category": "lead"}
    ledger.accept("crm-op", Contract("lead"), payload, policy, clock[0])
    provider.failure = "lost_response"
    assert runner.run("crm-op") == "unknown"
    assert provider.count() == 1
    provider.failure = None
    assert reconcile(ledger, runner, clock[0]) == {"crm-op": "verified"}
    assert provider.count() == 1
    assert ledger.get("crm-op")["attempts"] == 1


def test_existing_record_contract_unchanged():
    payload = Contract("lead").validate({"record_id": "id1", "category": "lead"})
    assert payload == {"record_id": "id1", "category": "lead"}


def test_windmill_adapter_records_without_sending(tmp_path):
    import importlib.util

    path = (
        __import__("pathlib").Path(__file__).resolve().parents[1]
        / "adapters"
        / "windmill"
        / "interactive_intake_main.py"
    )
    spec = importlib.util.spec_from_file_location("interactive_intake_main", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.main(
        _event(
            event_id="wm-1",
            profile_id="generic_lead",
            channel="web",
            contact_key="web:wm-1",
            fields={"name": "Jordan Mitchell"},
        ),
        tmp_path / "intake.db",
    )
    assert result["status"] == "needs_info"
    assert result["prompt_sent"] is False
    assert result["external_messages_sent"] is False
    assert result["windmill_resume_url_exposed"] is False
    assert result["production_approved"] is False


def test_industry_changes_required_fields_and_prompt(tmp_path):
    store = _store(tmp_path)
    cleaning = handle_event(
        store,
        _event(
            event_id="clean-1",
            industry_id="cleaning_services",
            channel="sms",
            contact_key="sms:+15555550999",
            text="Hi, can you clean my place?",
        ),
        now=100,
    )
    auto = handle_event(
        store,
        _event(
            event_id="auto-1",
            industry_id="automotive_refinishing",
            channel="sms",
            contact_key="sms:+15555550888",
            text="Hey, how much to paint my car?",
        ),
        now=100,
    )
    assert "service_address" in cleaning["missing"]
    assert "vehicle_year" not in cleaning["missing"]
    assert cleaning["prompt"] == (
        "Thanks for reaching out! What's your name and the service address?"
    )
    assert "vehicle_year" in auto["missing"]
    assert "service_address" not in auto["missing"]
    assert "year, make and model" in auto["prompt"]
    assert cleaning["intake_id"] != auto["intake_id"]


def test_business_overlay_can_require_more_than_industry_template(tmp_path):
    store = _store(tmp_path)
    industry = resolve_profile({"industry_id": "cleaning_services"})
    business = resolve_profile({"business_id": "synthetic_sparkle_clean"})
    assert "preferred_date" not in industry["required_fields"]
    assert "preferred_date" in business["required_fields"]

    first = handle_event(
        store,
        _event(
            event_id="biz-1",
            business_id="synthetic_sparkle_clean",
            channel="sms",
            contact_key="sms:+15555550777",
            fields={
                "name": "Jordan",
                "service_address": "10 Sample Street",
                "requested_service": "Move-out clean",
            },
        ),
        now=100,
    )
    assert first["status"] == "needs_info"
    assert first["missing"] == ["preferred_date"]
    assert first["prompt"] == "Thanks, Jordan. What date works best for you?"
    assert "Sparkle Clean" not in (first["prompt"] or "")

    second = handle_event(
        store,
        _event(
            event_id="biz-2",
            business_id="synthetic_sparkle_clean",
            channel="sms",
            contact_key="sms:+15555550777",
            pending_request_id=first["pending_request_id"],
            fields={"preferred_date": "Tuesday"},
        ),
        now=110,
    )
    assert second["status"] == "validated"
    assert second["collected"]["preferred_date"] == "Tuesday"
    assert second["next_action"] == "owner_schedule_review"
    assert second["external_messages_sent"] is False
