"""Offline signed-assessment lab. No production authorization or key provisioning.
The caller must provision trust, clock and durable ledger outside untrusted input.
Sign exact UTF-8 JSON bytes; no cross-language canonicalization claim.
"""
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from hashlib import sha256
import json
import sqlite3
from contextlib import closing
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .core import (CONTROLS, Scope, Evidence, assess, json_load, exact,
                   digest, identifier, utc, validate_facts)

CATALOG_DIGEST = sha256(json.dumps([asdict(c) for c in CONTROLS],
    sort_keys=True, separators=(',', ':')).encode()).hexdigest()

@dataclass(frozen=True)
class Envelope:
    payload: bytes
    signature: bytes
    def __post_init__(self):
        if type(self.payload) is not bytes or not 0 < len(self.payload) <= 65536:
            raise ValueError('invalid signed payload')
        if type(self.signature) is not bytes or len(self.signature) != 64:
            raise ValueError('invalid signature')

@dataclass(frozen=True)
class Signer:
    id: str
    public_key: bytes
    control: str
    method: str
    tool: str
    configuration: str
    valid_from: datetime
    valid_until: datetime
    revoked: bool = False
    def __post_init__(self):
        for value in (self.id, self.control, self.method, self.tool): identifier(value)
        digest(self.configuration)
        if type(self.public_key) is not bytes or len(self.public_key) != 32:
            raise ValueError('invalid public key')
        if type(self.revoked) is not bool or utc(self.valid_from) >= utc(self.valid_until):
            raise ValueError('invalid key lifecycle')
        if not any(c.id == self.control and self.method in c.methods for c in CONTROLS):
            raise ValueError('invalid signer permission')

@dataclass(frozen=True)
class Trust:
    scope: Scope
    policy_key: bytes
    policy_digest: str
    signers: tuple[Signer, ...]
    def __post_init__(self):
        if type(self.scope) is not Scope: raise ValueError('invalid trusted scope')
        if type(self.policy_key) is not bytes or len(self.policy_key) != 32:
            raise ValueError('invalid policy key')
        digest(self.policy_digest)
        if type(self.signers) is not tuple or len(self.signers) > 256 or any(type(s) is not Signer for s in self.signers):
            raise ValueError('invalid trust roster')
        ids = [s.id for s in self.signers]
        keys = [s.public_key for s in self.signers]
        if len(set(ids)) != len(ids) or len(set(keys)) != len(keys) or self.policy_key in keys:
            raise ValueError('duplicate identity or role overlap')


def verify(envelope, key, domain):
    if type(envelope) is not Envelope: raise ValueError('invalid envelope')
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(envelope.signature, domain + envelope.payload)
    except InvalidSignature as exc:
        raise ValueError('signature rejected') from exc
    return json_load(envelope.payload)


def timestamp(value):
    if type(value) is not str or len(value) > 40: raise ValueError('invalid timestamp')
    return utc(datetime.fromisoformat(value))


POLICY_DOMAIN = b'FIKIRI-LAB-POLICY-v1\x00'
EVIDENCE_DOMAIN = b'FIKIRI-LAB-EVIDENCE-v1\x00'


def _evaluate_signed(trust, policy, submissions, artifacts, now):
    """Verify one authorized run and atomically consume its identity.
    Local SQLite file must be protected/provisioned by trusted operator.
    No caller-supplied keys from signed payloads, no implicit policy activation.
    A rejected assessment does not consume a run. Accepted failed assessments do.
    """
    if type(trust) is not Trust: raise ValueError('invalid trust')
    now = utc(now)
    if type(submissions) not in (list, tuple) or len(submissions) > 256:
        raise ValueError('submission limit')
    if type(policy) is not Envelope or sha256(policy.payload).hexdigest() != trust.policy_digest:
        raise ValueError('policy not pinned')
    p = verify(policy, trust.policy_key, POLICY_DOMAIN)
    exact(p, ('version','run','scope','catalog','facts','issued','expires'))
    if type(p['version']) is not int or p['version'] != 1 or p['scope'] != asdict(trust.scope) or p['catalog'] != CATALOG_DIGEST:
        raise ValueError('policy context mismatch')
    run = identifier(p['run']); validate_facts(p['facts'])
    issued, expires = timestamp(p['issued']), timestamp(p['expires'])
    if not issued <= now < expires or expires - issued > timedelta(days=1):
        raise ValueError('policy lifetime invalid')
    roster = {s.id:s for s in trust.signers}
    evidence = []
    seen = set()
    for env in submissions:
        # Parse only bounded bytes to select a pre-provisioned public key.
        if type(env) is not Envelope: raise ValueError('invalid envelope')
        e = json_load(env.payload)
        exact(e, ('signer','id','policy','run','scope','control','method','outcome','observed','artifact','tool','configuration'))
        signer = roster.get(identifier(e['signer']))
        if signer is None or signer.revoked or not utc(signer.valid_from) <= now < utc(signer.valid_until):
            raise ValueError('signer not currently authorized')
        verify(env, signer.public_key, EVIDENCE_DOMAIN)
        if (e['policy'] != trust.policy_digest or e['run'] != run or e['scope'] != p['scope'] or
            (e['control'],e['method'],e['tool'],e['configuration']) != (signer.control,signer.method,signer.tool,signer.configuration)):
            raise ValueError('evidence authorization mismatch')
        observed = timestamp(e['observed'])
        if not issued <= observed <= now or not utc(signer.valid_from) <= observed < utc(signer.valid_until):
            raise ValueError('evidence time invalid')
        if signer.id in seen: raise ValueError('duplicate producer in run')
        seen.add(signer.id)
        evidence.append(Evidence(e['id'], trust.scope, e['control'], e['method'], e['outcome'], observed, e['artifact']))
    report = assess(trust.scope, p['facts'], evidence, artifacts, now)
    report.update({'mode':'signed_synthetic','run':run,'policy_sha256':trust.policy_digest,
                   'authenticated_assertions':len(evidence)})
    return report, seen

def assess_signed(trust, policy, submissions, artifacts, now, ledger_path):
    """Legacy laboratory API; not suitable for pilot deployment."""
    if type(ledger_path) is not str or not ledger_path or ledger_path == ':memory:' or ledger_path.startswith('file:'):
        raise ValueError('durable ledger required')
    report, _ = _evaluate_signed(trust, policy, submissions, artifacts, now)
    run = report["run"]
    # SQLite uniqueness arbitrates concurrent submissions, including distinct processes.
    with closing(sqlite3.connect(ledger_path, timeout=5)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS consumed (tenant TEXT, system TEXT, run TEXT, PRIMARY KEY(tenant,system,run))')
        try:
            db.execute('INSERT INTO consumed VALUES (?,?,?)', (trust.scope.tenant, trust.scope.system, run))
        except sqlite3.IntegrityError as exc:
            raise ValueError('run already consumed') from exc
    return report
