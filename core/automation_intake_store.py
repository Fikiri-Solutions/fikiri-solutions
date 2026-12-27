"""Tenant-scoped intake and lead-contact persistence via db_optimizer.

Production uses Postgres through DATABASE_URL. Local tests and the SQLite
fallback use the same SQL. The Windmill laboratory SQLite adapter remains
separate and is not a substitute for this store.
"""

from __future__ import annotations

import json
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from core.database_optimization import db_optimizer

OPEN_STATUSES = ("needs_info",)
DEFAULT_CLIENT_ID = "synthetic"


class _RowCursor:
    def __init__(self, cursor):
        self._cursor = cursor
        self.rowcount = 0

    def execute(self, sql: str, params: tuple = ()):
        self._cursor.execute(sql, params)
        self.rowcount = getattr(self._cursor, "rowcount", 0) or 0
        return self

    def fetchone(self):
        row = self._cursor.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        return [dict(row) for row in self._cursor.fetchall()]


def apply_automation_intake_migration_for_tests() -> None:
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "migrations"
        / "013_automation_intake_persistence.sql"
    )
    sql = path.read_text(encoding="utf-8")
    statements: List[str] = []
    buf: List[str] = []
    for line in sql.splitlines():
        stripped = line.strip()
        if stripped.startswith("-- POSTGRES ONLY BELOW"):
            break
        if stripped.startswith("--") or not stripped:
            continue
        buf.append(line)
        if stripped.endswith(";"):
            statements.append("\n".join(buf).strip().rstrip(";"))
            buf = []
    if buf:
        statements.append("\n".join(buf).strip().rstrip(";"))
    for stmt in statements:
        if not stmt:
            continue
        if "attempt_count" in stmt.lower() and stmt.lstrip().upper().startswith("ALTER"):
            try:
                db_optimizer.execute_query(
                    "SELECT attempt_count FROM automation_event_receipts LIMIT 1"
                )
                continue
            except Exception:
                pass
        try:
            db_optimizer.execute_query(stmt, fetch=False)
        except Exception as exc:
            msg = str(exc).lower()
            if "duplicate column" in msg or "already exists" in msg:
                continue
            raise


def intake_tables_ready() -> bool:
    try:
        return bool(
            db_optimizer.table_exists("automation_intakes")
            and db_optimizer.table_exists("automation_lead_contacts")
            and db_optimizer.table_exists("automation_intake_events")
        )
    except Exception:
        return False


def clear_automation_intake_for_tests() -> None:
    for table in (
        "automation_intake_incidents",
        "automation_intake_events",
        "automation_intakes",
        "automation_lead_contacts",
    ):
        if db_optimizer.table_exists(table):
            db_optimizer.execute_query(f"DELETE FROM {table}", fetch=False)


class DbIntakeStore:
    """IntakeStore-compatible adapter backed by db_optimizer."""

    def __init__(self):
        if not intake_tables_ready():
            raise RuntimeError("automation intake tables not applied")

    @contextmanager
    def tx(self) -> Iterator[_RowCursor]:
        with db_optimizer.transaction() as (conn, cursor):
            if db_optimizer.db_type != "postgresql":
                conn.execute("BEGIN IMMEDIATE")
            wrapped = _RowCursor(cursor)
            try:
                yield wrapped
                conn.commit()
            except BaseException:
                conn.rollback()
                raise

    def get_event(self, event_id, c=None, client_id=None):
        if c is None:
            with self.tx() as owned:
                return self.get_event(event_id, owned, client_id)
        if not client_id:
            raise ValueError("client_id required")
        row = c.execute(
            """SELECT result FROM automation_intake_events
               WHERE client_id=? AND event_id=?""",
            (client_id, event_id),
        ).fetchone()
        return json.loads(row["result"]) if row else None

    def save_event(self, event_id, intake_id, result, now, c=None, client_id=None):
        if c is None:
            with self.tx() as owned:
                return self.save_event(event_id, intake_id, result, now, owned, client_id)
        if not client_id:
            raise ValueError("client_id required")
        c.execute(
            """INSERT INTO automation_intake_events(client_id, event_id, intake_id, result, created)
               VALUES(?,?,?,?,?)
               ON CONFLICT(client_id, event_id) DO NOTHING""",
            (client_id, event_id, intake_id, json.dumps(result, sort_keys=True), now),
        )

    def get(self, intake_id, c=None):
        if c is None:
            with self.tx() as owned:
                return self.get(intake_id, owned)
        row = c.execute(
            "SELECT * FROM automation_intakes WHERE id=?", (intake_id,)
        ).fetchone()
        return self._row(row) if row else None

    def find_open(self, channel, contact_key, client_id=DEFAULT_CLIENT_ID, c=None):
        if c is None:
            with self.tx() as owned:
                return self.find_open(channel, contact_key, client_id, owned)
        row = c.execute(
            """SELECT * FROM automation_intakes
               WHERE client_id=? AND channel=? AND contact_key=? AND status='needs_info'""",
            (client_id, channel, contact_key),
        ).fetchone()
        return self._row(row) if row else None

    def find_by_request(self, pending_request_id, c=None, client_id=None):
        if c is None:
            with self.tx() as owned:
                return self.find_by_request(pending_request_id, owned, client_id)
        if not client_id:
            raise ValueError("client_id required")
        row = c.execute(
            """SELECT * FROM automation_intakes
               WHERE client_id=? AND pending_request_id=?""",
            (client_id, pending_request_id),
        ).fetchone()
        return self._row(row) if row else None

    def create(
        self,
        profile_id,
        channel,
        contact_key,
        collected,
        asked,
        now,
        expires_at,
        reminder_due,
        client_id=DEFAULT_CLIENT_ID,
        profile_version=1,
        pending_request_id=None,
        status="needs_info",
        c=None,
    ):
        if c is None:
            with self.tx() as owned:
                return self.create(
                    profile_id,
                    channel,
                    contact_key,
                    collected,
                    asked,
                    now,
                    expires_at,
                    reminder_due,
                    client_id,
                    profile_version,
                    pending_request_id,
                    status,
                    owned,
                )
        intake_id = "intake-" + uuid.uuid4().hex[:16]
        c.execute(
            """INSERT INTO automation_intakes(
                 id,client_id,profile_id,profile_version,channel,contact_key,status,
                 collected,asked,pending_request_id,record_version,created,updated,
                 expires_at,reminder_due,reminder_recorded
               ) VALUES(?,?,?,?,?,?,?,?,?,?,1,?,?,?,?,0)""",
            (
                intake_id,
                client_id,
                profile_id,
                int(profile_version),
                channel,
                contact_key,
                status,
                json.dumps(collected, sort_keys=True),
                json.dumps(asked),
                pending_request_id,
                now,
                now,
                expires_at,
                reminder_due,
            ),
        )
        return self.get(intake_id, c)

    def update(
        self,
        intake_id,
        status,
        collected,
        asked,
        now,
        reminder_recorded=None,
        pending_request_id=None,
        expected_version=None,
        c=None,
    ):
        if c is None:
            with self.tx() as owned:
                return self.update(
                    intake_id,
                    status,
                    collected,
                    asked,
                    now,
                    reminder_recorded,
                    pending_request_id,
                    expected_version,
                    owned,
                )
        params = [
            status,
            json.dumps(collected, sort_keys=True),
            json.dumps(asked),
            now,
            pending_request_id,
        ]
        sql = """UPDATE automation_intakes SET status=?, collected=?, asked=?, updated=?,
                 pending_request_id=?, record_version=record_version+1"""
        if reminder_recorded is not None:
            sql += ", reminder_recorded=?"
            params.append(1 if reminder_recorded else 0)
        sql += " WHERE id=?"
        params.append(intake_id)
        if expected_version is not None:
            sql += " AND record_version=?"
            params.append(expected_version)
        changed = c.execute(sql, tuple(params))
        if expected_version is not None and changed.rowcount != 1:
            return None
        return self.get(intake_id, c)

    def add_incident(self, intake_id, reason, c=None, client_id=None):
        if c is None:
            with self.tx() as owned:
                return self.add_incident(intake_id, reason, owned, client_id)
        incident_id = intake_id + ":" + reason
        owner = client_id
        if not owner:
            row = c.execute(
                "SELECT client_id FROM automation_intakes WHERE id=?", (intake_id,)
            ).fetchone()
            owner = row["client_id"] if row else DEFAULT_CLIENT_ID
        c.execute(
            """INSERT INTO automation_intake_incidents(id, client_id, intake_id, reason)
               VALUES(?,?,?,?)
               ON CONFLICT(id) DO NOTHING""",
            (incident_id, owner, intake_id, reason),
        )
        return incident_id

    def due_needs_info(self, now, limit=100):
        if not 1 <= limit <= 1000:
            raise ValueError("invalid batch")
        with self.tx() as c:
            rows = c.execute(
                """SELECT * FROM automation_intakes
                   WHERE status='needs_info' AND (reminder_due<=? OR expires_at<=?)
                   ORDER BY expires_at, id LIMIT ?""",
                (now, now, limit),
            ).fetchall()
            return [self._row(row) for row in rows]

    def count(self, client_id=None):
        with self.tx() as c:
            if client_id:
                row = c.execute(
                    "SELECT COUNT(*) AS n FROM automation_intakes WHERE client_id=?",
                    (client_id,),
                ).fetchone()
            else:
                row = c.execute("SELECT COUNT(*) AS n FROM automation_intakes").fetchone()
            return int(row["n"] if row else 0)

    def _row(self, row):
        data = dict(row)
        data["collected"] = json.loads(data["collected"])
        data["asked"] = json.loads(data["asked"])
        data["reminder_recorded"] = bool(data["reminder_recorded"])
        data["client_id"] = data.get("client_id") or DEFAULT_CLIENT_ID
        data["profile_version"] = int(data.get("profile_version") or 1)
        data["record_version"] = int(data.get("record_version") or 1)
        return data


def upsert_lead_contact(client_id: str, lead: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(client_id, str) or not client_id.strip():
        raise ValueError("client_id required")
    email_raw = lead.get("email") if isinstance(lead, dict) else None
    if not isinstance(email_raw, str) or not email_raw.strip():
        raise ValueError("email required")
    client_id = client_id.strip()
    email = email_raw.strip().lower()
    # Two leads for one email at once would each merge into the old payload and drop the other's fields.
    lock = " FOR UPDATE" if db_optimizer.db_type == "postgresql" else ""

    with db_optimizer.transaction() as (conn, cursor):
        if db_optimizer.db_type != "postgresql":
            conn.execute("BEGIN IMMEDIATE")
        wrapped = _RowCursor(cursor)
        try:
            row = wrapped.execute(
                """SELECT id, payload FROM automation_lead_contacts
                   WHERE client_id=? AND email=?""" + lock,
                (client_id, email),
            ).fetchone()
            incoming = {
                "email": email,
                "name": lead.get("name"),
                "company": lead.get("company"),
                "phone": lead.get("phone"),
                "requested_service": lead.get("requested_service"),
                "client_id": client_id,
                "source": "synthetic",
            }
            if row:
                stored = json.loads(row["payload"])
                merged = dict(stored)
                merged.update({k: v for k, v in incoming.items() if v is not None})
                merged["id"] = stored.get("id") or row["id"]
                merged["email"] = email
                merged["client_id"] = client_id
                wrapped.execute(
                    """UPDATE automation_lead_contacts
                       SET payload=?, updated_at=CURRENT_TIMESTAMP
                       WHERE client_id=? AND email=?""",
                    (json.dumps(merged, sort_keys=True), client_id, email),
                )
                conn.commit()
                return {"action": "updated", "contact": merged}
            contact_id = "contact-" + uuid.uuid4().hex[:12]
            incoming["id"] = contact_id
            try:
                wrapped.execute(
                    """INSERT INTO automation_lead_contacts(id, client_id, email, payload)
                       VALUES(?,?,?,?)""",
                    (contact_id, client_id, email, json.dumps(incoming, sort_keys=True)),
                )
                conn.commit()
                return {"action": "created", "contact": incoming}
            except Exception as exc:
                msg = str(exc).lower()
                if "unique" not in msg and "duplicate" not in msg:
                    raise
                conn.rollback()
        except BaseException:
            conn.rollback()
            raise

    with db_optimizer.transaction() as (conn, cursor):
        if db_optimizer.db_type != "postgresql":
            conn.execute("BEGIN IMMEDIATE")
        wrapped = _RowCursor(cursor)
        row = wrapped.execute(
            """SELECT id, payload FROM automation_lead_contacts
               WHERE client_id=? AND email=?""" + lock,
            (client_id, email),
        ).fetchone()
        if not row:
            raise RuntimeError("lead contact upsert lost the concurrent row")
        stored = json.loads(row["payload"])
        merged = dict(stored)
        merged.update(
            {
                k: v
                for k, v in {
                    "email": email,
                    "name": lead.get("name"),
                    "company": lead.get("company"),
                    "phone": lead.get("phone"),
                    "requested_service": lead.get("requested_service"),
                    "client_id": client_id,
                    "source": "synthetic",
                }.items()
                if v is not None
            }
        )
        merged["id"] = stored.get("id") or row["id"]
        wrapped.execute(
            """UPDATE automation_lead_contacts
               SET payload=?, updated_at=CURRENT_TIMESTAMP
               WHERE client_id=? AND email=?""",
            (json.dumps(merged, sort_keys=True), client_id, email),
        )
        conn.commit()
        return {"action": "updated", "contact": merged}


def get_lead_contact(client_id: str, email: str) -> Optional[Dict[str, Any]]:
    rows = db_optimizer.execute_query(
        """SELECT payload FROM automation_lead_contacts
           WHERE client_id=? AND email=? LIMIT 1""",
        (client_id.strip(), email.strip().lower()),
    )
    if not rows:
        return None
    return json.loads(rows[0]["payload"])


def list_lead_contacts(client_id: str) -> List[Dict[str, Any]]:
    rows = db_optimizer.execute_query(
        "SELECT payload FROM automation_lead_contacts WHERE client_id=? ORDER BY email",
        (client_id.strip(),),
    )
    return [json.loads(row["payload"]) for row in rows or []]


def sqlite_backup_bytes() -> Optional[bytes]:
    if db_optimizer.db_type == "postgresql":
        return None
    path = Path(db_optimizer.db_path)
    return path.read_bytes() if path.is_file() else None


def now_or(now):
    return time.time() if now is None else now
