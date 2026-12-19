"""Offline pilot candidate. Trusted operator provisions and pins a ledger identity.
Local filesystem, trust configuration and clock are trusted boundaries. No production approval.
"""
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json
import os
import sqlite3
import uuid
from .core import utc, identifier
from .trust import _evaluate_signed, timestamp

SCHEMA = (
    'CREATE TABLE metadata (id TEXT PRIMARY KEY NOT NULL, identity TEXT NOT NULL, clock TEXT NOT NULL)',
    'CREATE TABLE consumed (tenant TEXT NOT NULL, system TEXT NOT NULL, run TEXT NOT NULL, report TEXT NOT NULL, PRIMARY KEY(tenant,system,run))',
)

class PilotError(ValueError):
    """Safe diagnostic code; no raw evidence or database exception exposed."""

@dataclass(frozen=True)
class Ledger:
    path: str
    identity: str
    def __post_init__(self):
        identifier(self.identity)
        if type(self.path) is not str or not Path(self.path).is_absolute():
            raise PilotError('ledger_path_invalid')


def provision(path):
    """Explicit operator-only initialization; never overwrites existing state."""
    path = Path(path).absolute()
    identity = uuid.uuid4().hex
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(str(path))) as db, db:
        for sql in SCHEMA: db.execute(sql)
        db.execute('INSERT INTO metadata VALUES (?,?,?)', ('ledger',identity,'0001-01-01T00:00:00+00:00'))
    return Ledger(str(path), identity)


def finalize(trust, policy, submissions, artifacts, now, ledger):
    """Require complete configured producer roster. This is not control completeness.
    Persist synthetic report atomically with run consumption and local clock watermark.
    """
    return _finalize(trust, policy, submissions, artifacts, now, ledger)


def _finalize(trust, policy, submissions, artifacts, now, ledger, seal=None):
    if type(ledger) is not Ledger: raise PilotError('ledger_configuration_invalid')
    now = utc(now)
    report, seen = _evaluate_signed(trust, policy, submissions, artifacts, now)
    if not trust.signers or seen != {s.id for s in trust.signers}:
        raise PilotError('assessment_roster_incomplete')
    # Verify even unused inputs; no claim that they constitute evidence.
    for key, blob in artifacts.items():
        if sha256(blob).hexdigest() != key: raise PilotError('artifact_integrity_failed')
    for row in report['controls']:
        row['assurance'] = ('unverified_exclusion' if row['result']=='declared_not_applicable'
                            else 'assertion_only' if row['result']=='synthetic_pass'
                            else 'unresolved_or_negative')
    report.update(mode='pilot_lab', assessment_execution_verified=False,
                  compliance_verified=False, production_approved=False,
                  release_gate='blocked')
    path = Path(ledger.path)
    if path.is_symlink() or not path.is_file(): raise PilotError('ledger_missing_or_invalid')
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=rw', uri=True, timeout=0.25)) as db, db:
            db.execute('PRAGMA trusted_schema=OFF')
            db.execute('BEGIN IMMEDIATE')
            schema = {r[0] for r in db.execute("SELECT sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'")}
            if schema != set(SCHEMA): raise PilotError('ledger_schema_invalid')
            meta = db.execute('SELECT id,identity,clock FROM metadata').fetchall()
            if len(meta)!=1 or meta[0][:2]!=('ledger',ledger.identity): raise PilotError('ledger_identity_invalid')
            try: watermark = timestamp(meta[0][2])
            except ValueError as exc: raise PilotError('ledger_clock_invalid') from exc
            if now < watermark: raise PilotError('clock_rollback_detected')
            try:
                db.execute('INSERT INTO consumed VALUES (?,?,?,?)', (trust.scope.tenant,trust.scope.system,report['run'],json.dumps(seal(report) if seal else report,sort_keys=True)))
            except sqlite3.IntegrityError as exc: raise PilotError('run_already_consumed') from exc
            db.execute('UPDATE metadata SET clock=? WHERE id=?',(now.isoformat(),'ledger'))
    except sqlite3.Error as exc:
        raise PilotError('ledger_unavailable') from exc
    return report
