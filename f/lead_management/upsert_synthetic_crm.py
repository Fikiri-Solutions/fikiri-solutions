"""Create or update a synthetic CRM contact. No live provider calls."""

import json
import os
import sqlite3
import uuid
from pathlib import Path


def _lab_dir():
    return Path(os.environ.get("FIKIRI_AUTOMATION_LAB_DIR") or "/var/fikiri/automation_lab")


def _migrate_unowned(conn):
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    if "contacts" not in tables:
        return
    columns = {row[1] for row in conn.execute("PRAGMA table_info(contacts)").fetchall()}
    if "client_id" in columns:
        return
    if "contacts_unowned" not in tables:
        conn.execute("ALTER TABLE contacts RENAME TO contacts_unowned")
    conn.execute(
        """CREATE TABLE IF NOT EXISTS contacts (
             id TEXT PRIMARY KEY,
             client_id TEXT NOT NULL,
             email TEXT NOT NULL,
             payload TEXT NOT NULL,
             UNIQUE(client_id, email)
           )"""
    )


def _connect():
    root = _lab_dir()
    root.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(root / "lead_contacts.db"), timeout=5, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("BEGIN IMMEDIATE")
    conn.execute(
        """CREATE TABLE IF NOT EXISTS contacts (
             id TEXT PRIMARY KEY,
             client_id TEXT NOT NULL,
             email TEXT NOT NULL,
             payload TEXT NOT NULL,
             UNIQUE(client_id, email)
           )"""
    )
    _migrate_unowned(conn)
    return conn


def _email_of(value):
    if not isinstance(value, str):
        return None
    email = value.strip().lower()
    return email or None


def _client_id_of(lead, client_id):
    raw = client_id
    if raw in (None, "") and isinstance(lead, dict):
        raw = lead.get("client_id")
    if not isinstance(raw, str):
        return None
    value = raw.strip()
    return value or None


def _update_contact(conn, client_id, email, stored, contact, row):
    merged = dict(stored)
    merged.update({k: v for k, v in contact.items() if v is not None})
    contact_id = merged.get("id") or (row["id"] if row else None) or (
        "contact-" + uuid.uuid4().hex[:12]
    )
    merged["id"] = contact_id
    merged["email"] = email
    merged["client_id"] = client_id
    conn.execute(
        """INSERT INTO contacts(id, client_id, email, payload) VALUES(?,?,?,?)
           ON CONFLICT(client_id, email) DO UPDATE SET payload=excluded.payload""",
        (contact_id, client_id, email, json.dumps(merged, sort_keys=True)),
    )
    return merged, "updated"


def main(lead=None, duplicate=False, matched_contact=None, client_id=None):
    trusted = _client_id_of(lead, client_id)
    if not isinstance(lead, dict) or not lead.get("email") or not trusted:
        return {
            "ok": False,
            "action": None,
            "contact": None,
            "errors": ["validated_lead_and_client_id_required"],
            "log": {"step": "upsert_synthetic_crm", "ok": False},
        }

    email = _email_of(lead.get("email"))
    contact = {
        "email": lead.get("email"),
        "name": lead.get("name"),
        "company": lead.get("company"),
        "phone": lead.get("phone"),
        "requested_service": lead.get("requested_service"),
        "client_id": trusted,
        "source": "synthetic",
    }

    conn = _connect()
    try:
        row = conn.execute(
            "SELECT id, payload FROM contacts WHERE client_id=? AND email=?",
            (trusted, email),
        ).fetchone()
        stored = json.loads(row["payload"]) if row else None
        if stored is None and duplicate and isinstance(matched_contact, dict):
            matched_client = matched_contact.get("client_id")
            if matched_client in (None, "", trusted):
                stored = dict(matched_contact)
        if stored is not None:
            contact, action = _update_contact(conn, trusted, email, stored, contact, row)
        else:
            contact_id = "contact-" + uuid.uuid4().hex[:12]
            contact["id"] = contact_id
            contact["email"] = email
            try:
                conn.execute(
                    "INSERT INTO contacts(id, client_id, email, payload) VALUES(?,?,?,?)",
                    (contact_id, trusted, email, json.dumps(contact, sort_keys=True)),
                )
                action = "created"
            except sqlite3.IntegrityError:
                row = conn.execute(
                    "SELECT id, payload FROM contacts WHERE client_id=? AND email=?",
                    (trusted, email),
                ).fetchone()
                stored = json.loads(row["payload"]) if row else {}
                contact, action = _update_contact(
                    conn, trusted, email, stored, contact, row
                )
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {
        "ok": True,
        "action": action,
        "contact": contact,
        "errors": [],
        "log": {
            "step": "upsert_synthetic_crm",
            "ok": True,
            "action": action,
            "email": contact.get("email"),
            "client_id": trusted,
        },
    }
