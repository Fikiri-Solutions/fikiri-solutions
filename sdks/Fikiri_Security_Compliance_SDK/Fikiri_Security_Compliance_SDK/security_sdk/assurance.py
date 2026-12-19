"""Authenticated laboratory reports. The operator provisions trust and private keys.
No production authority. Local filesystem and trusted clock remain deployment boundaries.
"""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from contextlib import closing
import json, os, stat, sqlite3, uuid
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from .core import json_load, identifier, utc, exact
from .trust import Envelope, Trust, verify
from .pilot import Ledger, PilotError, _finalize, SCHEMA

MANIFEST = b'FIKIRI-LAB-DEPLOYMENT-v1\0'
REPORT = b'FIKIRI-LAB-REPORT-v1\0'
EVENT = b'FIKIRI-LAB-EVENT-v1\0'

def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')

def keyhex(key):
    return key.public_key().public_bytes_raw().hex()

def manifest_body(trust, ledger, report_public_key, owner, actor):
    if type(trust) is not Trust or type(ledger) is not Ledger: raise ValueError('invalid configuration')
    identifier(owner); identifier(actor)
    if type(report_public_key) is not bytes or len(report_public_key)!=32: raise ValueError('invalid report key')
    if report_public_key in (trust.policy_key, *(s.public_key for s in trust.signers)): raise ValueError('report key role overlap')
    roster = [dict(asdict(s), public_key=s.public_key.hex(), valid_from=utc(s.valid_from).isoformat(), valid_until=utc(s.valid_until).isoformat()) for s in sorted(trust.signers,key=lambda s:s.id)]
    return dict(version=1, scope=asdict(trust.scope), policy=trust.policy_digest, ledger=ledger.identity, roster=roster, report_key=report_public_key.hex(), owner=owner, actor=actor)

def _verify_manifest(trust, ledger, manifest, public, owner, actor):
    expected=manifest_body(trust,ledger,public,owner,actor)
    actual=verify(manifest,trust.policy_key,MANIFEST)
    if encode(actual)!=encode(expected): raise ValueError('deployment manifest mismatch')
    return sha256(manifest.payload).hexdigest()

def _protected(path, directory=False):
    p=Path(path)
    if not p.is_absolute(): raise PilotError('storage_path_invalid')
    try: s=p.lstat()
    except OSError as exc: raise PilotError('storage_unavailable') from exc
    if not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)) or s.st_uid!=os.geteuid() or s.st_mode & 0o077:
        raise PilotError('storage_permissions_invalid')
    # Operator must additionally protect ancestor directories and backups.
    return p

def _seal(obj,key,domain):
    raw=encode(obj)
    if len(raw)>65536: raise ValueError('sealed record too large')
    return {'payload':raw.decode('ascii'),'signature':key.sign(domain+raw).hex()}

def _unseal(record,public,domain):
    exact(record,('payload','signature'))
    if type(record['payload']) is not str or type(record['signature']) is not str or len(record['signature'])!=128: raise ValueError('invalid sealed record')
    return verify(Envelope(record['payload'].encode('ascii'),bytes.fromhex(record['signature'])),public,domain)

def _event(directory,key,kind,manifest_id,actor,owner,now,attempt=None):
    event=dict(event=uuid.uuid4().hex,kind=kind,manifest=manifest_id,actor=actor,owner=owner,at=utc(now).isoformat(),attempt=attempt)
    raw=encode(_seal(event,key,EVENT))
    # Unique records, no untrusted payload, no overwrite. Directory is operator-controlled.
    fd=os.open(directory/(event['event']+'.json'),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    return event

def finalize_assured(trust,policy,submissions,artifacts,now,ledger,manifest,report_key,owner,actor,event_directory):
    if not isinstance(report_key,Ed25519PrivateKey): raise ValueError('invalid report signing key')
    public=report_key.public_key().public_bytes_raw()
    mid=_verify_manifest(trust,ledger,manifest,public,owner,actor)
    directory=_protected(event_directory,True)
    attempt=_event(directory,report_key,'assessment_attempt',mid,actor,owner,now)['event']
    try:
        _protected(ledger.path)
        # Snapshot inputs before verifying and signing; immutable bytes/envelopes thereafter.
        if type(submissions) not in (tuple,list) or len(submissions)>256 or type(artifacts) is not dict or len(artifacts)>10000: raise ValueError('invalid assessment collection')
        submissions=tuple(submissions); artifacts=dict(artifacts)
        def seal(report):
            provenance=[]
            for env in submissions:
                e=json_load(env.payload)
                provenance.append(dict(evidence_id=e['id'],producer=e['signer'],control=e['control'],method=e['method'],tool=e['tool'],configuration=e['configuration'],observed=e['observed'],outcome=e['outcome'],artifact=e['artifact'],payload_sha256=sha256(env.payload).hexdigest(),signature_sha256=sha256(env.signature).hexdigest()))
            report.update(attempt=attempt,manifest_sha256=mid, ledger_identity=ledger.identity, actor=actor, owner=owner, finalized_at=utc(now).isoformat(), evidence=provenance, evidence_level='E2_authenticated_assertions', mode='assurance_lab')
            return _seal(report,report_key,REPORT)
        # Sealed report and run consumption committed in the same existing transaction.
        return _finalize(trust,policy,submissions,artifacts,now,ledger,seal)
    except (ValueError, OSError, sqlite3.Error):
        _event(directory,report_key,'assessment_rejected',mid,actor,owner,now,attempt)
        raise

def read_report(trust,ledger,manifest,report_public_key,owner,actor,run):
    mid=_verify_manifest(trust,ledger,manifest,report_public_key,owner,actor)
    identifier(run); path=_protected(ledger.path)
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.25)) as db:
            db.execute('PRAGMA trusted_schema=OFF'); db.execute('BEGIN')
            schema={r[0] for r in db.execute("SELECT sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'")}
            if schema!=set(SCHEMA): raise PilotError('ledger_schema_invalid')
            if db.execute('SELECT id,identity FROM metadata').fetchall()!=[('ledger',ledger.identity)]: raise PilotError('ledger_identity_invalid')
            row=db.execute('SELECT CASE WHEN length(report)<=200000 THEN report ELSE NULL END FROM consumed WHERE tenant=? AND system=? AND run=?',(trust.scope.tenant,trust.scope.system,run)).fetchone()
    except sqlite3.Error as exc: raise PilotError('ledger_unavailable') from exc
    if row is None: raise PilotError('report_missing')
    if type(row[0]) is not str: raise PilotError('report_invalid_or_oversized')
    r=_unseal(json_load(row[0].encode()),report_public_key,REPORT)
    if (r.get('manifest_sha256'),r.get('ledger_identity'),r.get('run'),r.get('scope'),r.get('policy_sha256'),r.get('owner'),r.get('actor'))!=(mid,ledger.identity,run,asdict(trust.scope),trust.policy_digest,owner,actor): raise PilotError('report_context_mismatch')
    if r.get('production_approved') is not False or r.get('compliance_verified') is not False or r.get('assessment_execution_verified') is not False or r.get('release_gate')!='blocked': raise PilotError('unsupported_assurance')
    return r

def read_event(path,public):
    p=_protected(path)
    with p.open('rb') as f: raw=f.read(200000)
    event=_unseal(json_load(raw),public,EVENT)
    if p.name!=event.get('event','')+'.json': raise ValueError('event identity mismatch')
    return event
