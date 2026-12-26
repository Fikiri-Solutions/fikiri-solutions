"""Detect a duplicate against durable synthetic contacts. No live CRM."""

import json
import os
import sqlite3
from pathlib import Path


def _email_of(contact):
    if not isinstance(contact, dict):
        return None
    email = contact.get("email")
    if not isinstance(email, str):
        return None
    value = email.strip().lower()
    return value or None


def _client_id_of(value):
    if not isinstance(value, str):
        return None
    client_id = value.strip()
    return client_id or None


def _lab_dir():
    return Path(os.environ.get("FIKIRI_AUTOMATION_LAB_DIR") or "/var/fikiri/automation_lab")


def _load_stored_contacts(client_id):
    root = _lab_dir()
    path = root / "lead_contacts.db"
    if not path.is_file():
        return []
    conn = sqlite3.connect(str(path), timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        columns = {
            row[1] for row in conn.execute("PRAGMA table_info(contacts)").fetchall()
        }
        if "client_id" not in columns:
            return []
        rows = conn.execute(
            "SELECT payload FROM contacts WHERE client_id=? ORDER BY email",
            (client_id,),
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        conn.close()
    contacts = []
    for row in rows:
        try:
            payload = json.loads(row["payload"])
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict):
            contacts.append(payload)
    return contacts


def main(lead=None, existing_contacts=None, client_id=None):
    trusted = _client_id_of(client_id)
    if trusted is None and isinstance(lead, dict):
        trusted = _client_id_of(lead.get("client_id"))
    if not isinstance(lead, dict) or not lead.get("email") or not trusted:
        return {
            "ok": False,
            "duplicate": False,
            "matched_contact": None,
            "errors": ["validated_lead_and_client_id_required"],
            "log": {"step": "detect_duplicate", "ok": False},
        }

    contacts = []
    seen = set()
    for contact in list(_load_stored_contacts(trusted)) + (
        existing_contacts if isinstance(existing_contacts, list) else []
    ):
        email = _email_of(contact)
        contact_client = _client_id_of(contact.get("client_id")) if isinstance(contact, dict) else None
        if contact_client and contact_client != trusted:
            continue
        if not email or email in seen:
            continue
        seen.add(email)
        contacts.append(contact)

    target = str(lead.get("email")).strip().lower()
    matched = None
    for contact in contacts:
        if _email_of(contact) == target:
            matched = contact
            break

    duplicate = matched is not None
    return {
        "ok": True,
        "duplicate": duplicate,
        "matched_contact": matched,
        "errors": [],
        "log": {
            "step": "detect_duplicate",
            "ok": True,
            "email": target,
            "client_id": trusted,
            "duplicate": duplicate,
        },
    }
