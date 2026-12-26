"""App-store persistence: tenant uniqueness, concurrency, backup, interruption."""

from __future__ import annotations

import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from core.automation_event_ingress import (
    apply_automation_event_receipts_migration_for_tests,
    clear_automation_receipts_for_tests,
)
from core.automation_intake_store import (
    DbIntakeStore,
    apply_automation_intake_migration_for_tests,
    clear_automation_intake_for_tests,
    get_lead_contact,
    sqlite_backup_bytes,
    upsert_lead_contact,
)
from core.automation_intake_trigger import recover_stale_intake_receipts
from core.database_optimization import db_optimizer


@pytest.fixture(autouse=True)
def _schema():
    apply_automation_event_receipts_migration_for_tests()
    apply_automation_intake_migration_for_tests()
    clear_automation_receipts_for_tests()
    clear_automation_intake_for_tests()
    yield
    clear_automation_receipts_for_tests()
    clear_automation_intake_for_tests()


def _event(client_id, event_id, **fields):
    payload = {
        "event_id": event_id,
        "client_id": client_id,
        "profile_id": "generic_lead",
        "channel": "web",
        "contact_key": f"web:{client_id}",
        "fields": {"name": "Jordan Mitchell"},
    }
    payload.update(fields)
    return payload


def test_identical_emails_create_two_app_contacts():
    first = upsert_lead_contact(
        "client-a", {"email": "jordan@example.com", "name": "Jordan A", "company": "A"}
    )
    second = upsert_lead_contact(
        "client-b", {"email": "jordan@example.com", "name": "Jordan B", "company": "B"}
    )
    assert first["action"] == "created"
    assert second["action"] == "created"
    assert first["contact"]["id"] != second["contact"]["id"]
    assert get_lead_contact("client-a", "jordan@example.com")["company"] == "A"
    assert get_lead_contact("client-b", "jordan@example.com")["company"] == "B"


def test_duplicate_event_within_client_does_not_create_second_intake():
    import sys

    sdk_src = (
        Path(__file__).resolve().parents[1]
        / "sdks"
        / "Fikiri_Automation_SDK"
        / "Fikiri_Automation_SDK"
        / "src"
    )
    if str(sdk_src) not in sys.path:
        sys.path.insert(0, str(sdk_src))
    from fikiri_automation.intake_recovery import handle_event

    store = DbIntakeStore()
    first = handle_event(store, _event("client-a", "evt-dup-1"))
    second = handle_event(store, _event("client-a", "evt-dup-1"))
    assert first["accepted"] is True
    assert second.get("duplicate_event") is True
    assert store.count("client-a") == 1


def test_competing_workers_keep_one_contact_per_tenant():
    def submit(client_id):
        return upsert_lead_contact(
            client_id,
            {
                "email": "ada@example.com",
                "name": "Ada",
                "company": client_id,
            },
        )

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(submit, ("client-a", "client-a", "client-b", "client-b")))
    ids_a = {item["contact"]["id"] for item in results if item["contact"]["client_id"] == "client-a"}
    ids_b = {item["contact"]["id"] for item in results if item["contact"]["client_id"] == "client-b"}
    assert len(ids_a) == 1
    assert len(ids_b) == 1
    rows = db_optimizer.execute_query(
        "SELECT client_id FROM automation_lead_contacts WHERE email=?",
        ("ada@example.com",),
    )
    assert sorted(row["client_id"] for row in rows) == ["client-a", "client-b"]


def test_interrupted_processing_receipt_becomes_unknown_and_state_remains():
    upsert_lead_contact(
        "client-a", {"email": "keep@example.com", "name": "Keep", "company": "A"}
    )
    db_optimizer.execute_query(
        """
        INSERT INTO automation_event_receipts (
            source, event_id, event_type, event_version, tenant_id, correlation_id,
            api_key_id, actor_user_id, request_hash, status, result_code, error_code
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL)
        """,
        (
            "flask-lead-intake",
            "trig_interrupt",
            "automation.lead_intake.triggered",
            1,
            "client-a",
            "corr_interrupt",
            42,
            7,
            "hash",
            "processing",
        ),
        fetch=False,
    )
    changed = recover_stale_intake_receipts(max_age_s=0)
    row = db_optimizer.execute_query(
        "SELECT status, error_code FROM automation_event_receipts WHERE event_id=?",
        ("trig_interrupt",),
    )[0]
    assert changed >= 1
    assert row["status"] == "unknown"
    assert row["error_code"] == "DISPATCH_INTERRUPTED"
    assert get_lead_contact("client-a", "keep@example.com")["name"] == "Keep"


def test_sqlite_backup_restore_recovers_intake_contact_and_receipt(tmp_path):
    if db_optimizer.db_type == "postgresql":
        pytest.skip("SQLite backup path; Postgres restore is covered separately")
    upsert_lead_contact(
        "client-a", {"email": "backup@example.com", "name": "Backup", "company": "A"}
    )
    store = DbIntakeStore()
    import sys

    sdk_src = (
        Path(__file__).resolve().parents[1]
        / "sdks"
        / "Fikiri_Automation_SDK"
        / "Fikiri_Automation_SDK"
        / "src"
    )
    if str(sdk_src) not in sys.path:
        sys.path.insert(0, str(sdk_src))
    from fikiri_automation.intake_recovery import handle_event

    handle_event(store, _event("client-a", "evt-backup-1"))
    db_optimizer.execute_query(
        """
        INSERT INTO automation_event_receipts (
            source, event_id, event_type, event_version, tenant_id, correlation_id,
            api_key_id, actor_user_id, request_hash, status, result_code, error_code
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
        """,
        (
            "flask-interactive-intake",
            "trig_backup",
            "automation.interactive_intake.triggered",
            1,
            "client-a",
            "corr_backup",
            42,
            7,
            "hash-backup",
            "completed",
            "wm_job:job-backup",
        ),
        fetch=False,
    )
    snapshot = tmp_path / "fikiri-backup.db"
    source = Path(db_optimizer.db_path)
    shutil.copy2(source, snapshot)
    assert sqlite_backup_bytes()

    clear_automation_intake_for_tests()
    clear_automation_receipts_for_tests()
    assert get_lead_contact("client-a", "backup@example.com") is None

    shutil.copy2(snapshot, source)
    restored_contact = get_lead_contact("client-a", "backup@example.com")
    restored_intake = DbIntakeStore().count("client-a")
    receipt = db_optimizer.execute_query(
        "SELECT status, result_code FROM automation_event_receipts WHERE event_id=?",
        ("trig_backup",),
    )
    assert restored_contact["company"] == "A"
    assert restored_intake == 1
    assert receipt[0]["status"] == "completed"
    assert receipt[0]["result_code"] == "wm_job:job-backup"
    json.dumps(restored_contact)
