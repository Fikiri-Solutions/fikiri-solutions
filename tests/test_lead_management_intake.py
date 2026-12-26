"""Synthetic lead-intake scripts: success and failure paths."""

import importlib.util
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "f" / "lead_management"


def _load(name):
    path = ROOT / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validate_lead = _load("validate_lead")
detect_duplicate = _load("detect_duplicate")
upsert_synthetic_crm = _load("upsert_synthetic_crm")
qualify_lead = _load("qualify_lead")
send_acknowledgment = _load("send_acknowledgment")
notify_owner = _load("notify_owner")
schedule_followup = _load("schedule_followup")
record_outcome = _load("record_outcome")


@pytest.fixture(autouse=True)
def _lab_store(tmp_path, monkeypatch):
    monkeypatch.setenv("FIKIRI_AUTOMATION_LAB_DIR", str(tmp_path))


def test_valid_lead_creates_synthetic_contact_and_disables_outbound():
    validation = validate_lead.main(
        {
            "email": " Ada@Example.COM ",
            "name": " Ada Lovelace ",
            "requested_service": "automation",
        }
    )
    assert validation["ok"] is True
    assert validation["lead"]["email"] == "ada@example.com"

    lead = {**validation["lead"], "client_id": "client-a"}
    duplicate = detect_duplicate.main(lead, [], "client-a")
    assert duplicate["duplicate"] is False

    crm = upsert_synthetic_crm.main(
        lead, duplicate["duplicate"], duplicate["matched_contact"], "client-a"
    )
    assert crm["action"] == "created"

    qualification = qualify_lead.main(validation["lead"])
    assert qualification["status"] == "qualified"

    acknowledgment = send_acknowledgment.main(validation["lead"])
    owner = notify_owner.main(validation["lead"], qualification["status"])
    followup = schedule_followup.main(validation["lead"], qualification["status"])
    assert acknowledgment["sent"] is False
    assert owner["sent"] is False
    assert followup["scheduled"] is False
    assert followup["eligible"] is True

    outcome = record_outcome.main(
        validation,
        duplicate,
        crm,
        qualification,
        acknowledgment,
        owner,
        followup,
    )
    assert outcome["ok"] is True
    assert outcome["external_messages_sent"] is False
    assert outcome["production_approved"] is False


def test_invalid_lead_fails_validation():
    validation = validate_lead.main({"name": "No Email"})
    assert validation["ok"] is False
    assert "missing_email" in validation["errors"]


def test_duplicate_updates_synthetic_contact():
    lead = validate_lead.main(
        {"email": "ada@example.com", "name": "Ada", "company": "Analytical"}
    )["lead"]
    lead["client_id"] = "client-a"
    duplicate = detect_duplicate.main(
        lead, [{"email": "ADA@example.com", "name": "Old", "id": "c1", "client_id": "client-a"}], "client-a"
    )
    assert duplicate["duplicate"] is True
    crm = upsert_synthetic_crm.main(
        lead, duplicate["duplicate"], duplicate["matched_contact"], "client-a"
    )
    assert crm["action"] == "updated"
    assert crm["contact"]["id"] == "c1"
    assert crm["contact"]["company"] == "Analytical"


def test_repeat_lead_updates_durable_contact_without_caller_list():
    lead = validate_lead.main(
        {"email": "ada@example.com", "name": "Ada", "company": "Analytical"}
    )["lead"]
    lead["client_id"] = "client-a"
    first = upsert_synthetic_crm.main(lead, False, None, "client-a")
    assert first["action"] == "created"
    again = detect_duplicate.main(lead, [], "client-a")
    assert again["duplicate"] is True
    second = upsert_synthetic_crm.main(
        {**lead, "company": "Analytical Engines"},
        again["duplicate"],
        again["matched_contact"],
        "client-a",
    )
    assert second["action"] == "updated"
    assert second["contact"]["id"] == first["contact"]["id"]
    assert second["contact"]["company"] == "Analytical Engines"


def test_concurrent_identical_leads_keep_one_contact():
    lead = validate_lead.main({"email": "ada@example.com", "name": "Ada"})["lead"]
    lead["client_id"] = "client-a"

    def submit(_):
        duplicate = detect_duplicate.main(lead, [], "client-a")
        return upsert_synthetic_crm.main(
            lead, duplicate["duplicate"], duplicate["matched_contact"], "client-a"
        )

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(submit, (1, 2)))
    ids = {item["contact"]["id"] for item in results}
    stored = detect_duplicate.main(lead, [], "client-a")
    assert stored["duplicate"] is True
    assert len(ids) == 1


def test_same_email_is_isolated_across_clients():
    first = upsert_synthetic_crm.main(
        {"email": "jordan@example.com", "name": "Jordan A", "company": "Client A"},
        False,
        None,
        "client-a",
    )
    duplicate_b = detect_duplicate.main(
        {"email": "jordan@example.com", "name": "Jordan B", "company": "Client B"},
        [],
        "client-b",
    )
    second = upsert_synthetic_crm.main(
        {"email": "jordan@example.com", "name": "Jordan B", "company": "Client B"},
        duplicate_b["duplicate"],
        duplicate_b["matched_contact"],
        "client-b",
    )
    again_a = detect_duplicate.main(
        {"email": "jordan@example.com", "name": "Jordan A"},
        [],
        "client-a",
    )
    assert first["action"] == "created"
    assert duplicate_b["duplicate"] is False
    assert second["action"] == "created"
    assert second["contact"]["id"] != first["contact"]["id"]
    assert again_a["duplicate"] is True
    assert again_a["matched_contact"]["company"] == "Client A"
    assert again_a["matched_contact"]["id"] == first["contact"]["id"]


def test_unowned_legacy_contacts_are_preserved_without_assignment(tmp_path, monkeypatch):
    import json
    import sqlite3

    monkeypatch.setenv("FIKIRI_AUTOMATION_LAB_DIR", str(tmp_path))
    db = tmp_path / "lead_contacts.db"
    conn = sqlite3.connect(str(db))
    conn.execute(
        "CREATE TABLE contacts (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, payload TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT INTO contacts(id, email, payload) VALUES(?,?,?)",
        (
            "legacy-1",
            "jordan@example.com",
            json.dumps({"id": "legacy-1", "email": "jordan@example.com", "company": "Unknown"}),
        ),
    )
    conn.commit()
    conn.close()

    created = upsert_synthetic_crm.main(
        {"email": "jordan@example.com", "name": "Jordan A", "company": "Client A"},
        False,
        None,
        "client-a",
    )
    conn = sqlite3.connect(str(db))
    conn.row_factory = sqlite3.Row
    unowned = conn.execute("SELECT id, email FROM contacts_unowned").fetchall()
    owned = conn.execute(
        "SELECT client_id, email FROM contacts WHERE email=?",
        ("jordan@example.com",),
    ).fetchall()
    conn.close()
    assert created["action"] == "created"
    assert len(unowned) == 1
    assert unowned[0]["id"] == "legacy-1"
    assert [(row["client_id"], row["email"]) for row in owned] == [
        ("client-a", "jordan@example.com")
    ]
