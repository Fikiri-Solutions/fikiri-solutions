"""Durable partial-intake state. SQLite laboratory store; no outbound delivery.

Business process state, pending-request identity, and event receipts live here.
External-action execution remains in execution.py.
"""
import json
import sqlite3
import time
import uuid
from contextlib import contextmanager


OPEN_STATUSES = ("needs_info",)
TERMINAL_STATUSES = ("validated", "escalated", "expired", "review_required", "cancelled")
DEFAULT_CLIENT_ID = "synthetic"


class IntakeStore:
    def __init__(self, path):
        self.path = str(path)
        with self.tx() as c:
            c.execute(
                """CREATE TABLE IF NOT EXISTS intakes (
                  id TEXT PRIMARY KEY,
                  client_id TEXT NOT NULL DEFAULT 'synthetic',
                  profile_id TEXT NOT NULL,
                  profile_version INTEGER NOT NULL DEFAULT 1,
                  channel TEXT NOT NULL,
                  contact_key TEXT NOT NULL,
                  status TEXT NOT NULL,
                  collected TEXT NOT NULL,
                  asked TEXT NOT NULL,
                  pending_request_id TEXT,
                  record_version INTEGER NOT NULL DEFAULT 1,
                  created REAL NOT NULL,
                  updated REAL NOT NULL,
                  expires_at REAL NOT NULL,
                  reminder_due REAL NOT NULL,
                  reminder_recorded INTEGER NOT NULL DEFAULT 0
                )"""
            )
            c.execute(
                """CREATE UNIQUE INDEX IF NOT EXISTS open_intake_contact
                   ON intakes(client_id, channel, contact_key) WHERE status='needs_info'"""
            )
            self._ensure_event_schema(c)
            c.execute(
                """CREATE TABLE IF NOT EXISTS intake_incidents (
                  id TEXT PRIMARY KEY,
                  intake_id TEXT NOT NULL,
                  reason TEXT NOT NULL,
                  acknowledged INTEGER NOT NULL DEFAULT 0
                )"""
            )

    @contextmanager
    def tx(self):
        c = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    def get_event(self, event_id, c=None, client_id=None):
        if c is None:
            with self.tx() as owned:
                return self.get_event(event_id, owned, client_id)
        if not client_id:
            raise ValueError("client_id required")
        row = c.execute(
            "SELECT result FROM intake_events WHERE client_id=? AND event_id=?",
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
            """INSERT OR IGNORE INTO intake_events(client_id,event_id,intake_id,result,created)
               VALUES(?,?,?,?,?)""",
            (client_id, event_id, intake_id, json.dumps(result, sort_keys=True), now),
        )

    def get(self, intake_id, c=None):
        if c is None:
            with self.tx() as owned:
                return self.get(intake_id, owned)
        row = c.execute("SELECT * FROM intakes WHERE id=?", (intake_id,)).fetchone()
        return self._row(row) if row else None

    def find_open(self, channel, contact_key, client_id=DEFAULT_CLIENT_ID, c=None):
        if c is None:
            with self.tx() as owned:
                return self.find_open(channel, contact_key, client_id, owned)
        row = c.execute(
            """SELECT * FROM intakes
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
            "SELECT * FROM intakes WHERE client_id=? AND pending_request_id=?",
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
            """INSERT INTO intakes(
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
        sql = """UPDATE intakes SET status=?, collected=?, asked=?, updated=?,
                 pending_request_id=?, record_version=record_version+1"""
        if reminder_recorded is not None:
            sql += ", reminder_recorded=?"
            params.append(1 if reminder_recorded else 0)
        sql += " WHERE id=?"
        params.append(intake_id)
        if expected_version is not None:
            sql += " AND record_version=?"
            params.append(expected_version)
        changed = c.execute(sql, params)
        if expected_version is not None and changed.rowcount != 1:
            return None
        return self.get(intake_id, c)

    def due_needs_info(self, now, limit=100):
        if not 1 <= limit <= 1000:
            raise ValueError("invalid batch")
        with self.tx() as c:
            rows = c.execute(
                """SELECT * FROM intakes
                   WHERE status='needs_info' AND (reminder_due<=? OR expires_at<=?)
                   ORDER BY expires_at, id LIMIT ?""",
                (now, now, limit),
            ).fetchall()
            return [self._row(row) for row in rows]

    def add_incident(self, intake_id, reason, c=None):
        if c is None:
            with self.tx() as owned:
                return self.add_incident(intake_id, reason, owned)
        incident_id = intake_id + ":" + reason
        c.execute(
            "INSERT OR IGNORE INTO intake_incidents(id,intake_id,reason) VALUES(?,?,?)",
            (incident_id, intake_id, reason),
        )
        return incident_id

    def incidents(self):
        with self.tx() as c:
            return [
                dict(row)
                for row in c.execute(
                    "SELECT * FROM intake_incidents WHERE acknowledged=0 ORDER BY id"
                )
            ]

    def count(self):
        with self.tx() as c:
            return c.execute("SELECT COUNT(*) FROM intakes").fetchone()[0]

    def _ensure_event_schema(self, c):
        existing = c.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='intake_events'"
        ).fetchone()
        if existing:
            columns = {
                row[1] for row in c.execute("PRAGMA table_info(intake_events)").fetchall()
            }
            if "client_id" not in columns:
                c.execute("ALTER TABLE intake_events RENAME TO intake_events_unowned")
                existing = None
        if not existing:
            c.execute(
                """CREATE TABLE IF NOT EXISTS intake_events (
                  client_id TEXT NOT NULL,
                  event_id TEXT NOT NULL,
                  intake_id TEXT NOT NULL,
                  result TEXT NOT NULL,
                  created REAL NOT NULL,
                  PRIMARY KEY (client_id, event_id)
                )"""
            )
        legacy = c.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='intake_events_unowned'"
        ).fetchone()
        if not legacy:
            return
        migrated = c.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='intake_events_migrated'"
        ).fetchone()
        if migrated:
            return
        rows = c.execute(
            """SELECT e.event_id, e.intake_id, e.result, e.created, i.client_id
               FROM intake_events_unowned e
               LEFT JOIN intakes i ON i.id = e.intake_id"""
        ).fetchall()
        for row in rows:
            owner = row["client_id"] if row["client_id"] else None
            if not owner:
                continue
            c.execute(
                """INSERT OR IGNORE INTO intake_events(client_id,event_id,intake_id,result,created)
                   VALUES(?,?,?,?,?)""",
                (owner, row["event_id"], row["intake_id"], row["result"], row["created"]),
            )
        c.execute(
            "CREATE TABLE IF NOT EXISTS intake_events_migrated (done INTEGER NOT NULL)"
        )
        c.execute("INSERT INTO intake_events_migrated(done) VALUES(1)")

    def _row(self, row):
        data = dict(row)
        data["collected"] = json.loads(data["collected"])
        data["asked"] = json.loads(data["asked"])
        data["reminder_recorded"] = bool(data["reminder_recorded"])
        data["client_id"] = data.get("client_id") or DEFAULT_CLIENT_ID
        data["profile_version"] = int(data.get("profile_version") or 1)
        data["record_version"] = int(data.get("record_version") or 1)
        return data


def now_or(now):
    return time.time() if now is None else now


def new_request_id():
    return "req-" + uuid.uuid4().hex[:16]
