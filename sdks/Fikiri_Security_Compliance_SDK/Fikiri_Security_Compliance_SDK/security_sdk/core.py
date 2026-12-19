"""Strict, offline assessment of declared facts and synthetic evidence.
Trust boundary: all inputs are untrusted; no production release authority is provided.
"""
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from enum import Enum
import hashlib
import json
import re
import math

class State(str, Enum):
    APPLICABLE = 'applicable'
    NOT_APPLICABLE = 'not_applicable'
    UNDETERMINED = 'undetermined'
    LEGAL_REVIEW = 'pending_legal_review'

FACTS = frozenset({'accounts','personal_data','multi_tenant','payments','health_data','financial_data','ai','external_integrations','children_data'})
METHODS = frozenset({'test','examine','interview'})
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}', re.ASCII)
HEX = re.compile(r'[0-9a-f]{64}', re.ASCII)

def identifier(value):
    if type(value) is not str or not ID.fullmatch(value):
        raise ValueError('invalid identifier')
    return value

def digest(value):
    if type(value) is not str or not HEX.fullmatch(value):
        raise ValueError('invalid digest')
    return value

def utc(value):
    if type(value) is not datetime or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError('timezone-aware datetime required')
    try:
        return value.astimezone(timezone.utc)
    except (OverflowError, ValueError) as exc:
        raise ValueError("invalid UTC timestamp") from exc

def exact(obj, keys):
    if type(obj) is not dict or set(obj) != set(keys):
        raise ValueError('invalid object fields')

def json_load(raw):
    if type(raw) is not bytes or len(raw) > 1_000_000:
        raise ValueError('invalid input size or type')
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('duplicate JSON key')
            out[key] = value
        return out
    def invalid(_):
        raise ValueError('nonfinite JSON number')
    def finite_float(text):
        value = float(text)
        if not math.isfinite(value): raise ValueError("nonfinite JSON number")
        return value
    try:
        text = raw.decode('utf-8')
        # Bound nesting before the parser allocates nested objects. Quoted braces are data.
        depth = 0; quoted = False; escaped = False
        for ch in text:
            if quoted:
                if escaped: escaped = False
                elif ch == "\\": escaped = True
                elif ch == '"': quoted = False
            elif ch == '"': quoted = True
            elif ch in '[{':
                depth += 1
                if depth > 64: raise ValueError('JSON nesting limit')
            elif ch in ']}': depth -= 1
        result = json.loads(text, object_pairs_hook=pairs, parse_constant=invalid, parse_float=finite_float)
        stack = [result]
        while stack:
            item = stack.pop()
            if type(item) is str: item.encode('utf-8', errors='strict')
            elif type(item) is dict: stack.extend(item.keys()); stack.extend(item.values())
            elif type(item) is list: stack.extend(item)
        return result
    except (RecursionError, UnicodeError) as exc:
        raise ValueError('invalid JSON') from exc

@dataclass(frozen=True)
class Control:
    id: str
    module: str
    title: str
    fact: str | None
    methods: tuple[str, ...]
    legal_review: bool = False
    max_age_days: int = 30
    def __post_init__(self):
        identifier(self.id); identifier(self.module)
        if type(self.title) is not str or not self.title.strip(): raise ValueError('invalid title')
        if self.fact is not None and (type(self.fact) is not str or self.fact not in FACTS): raise ValueError('unknown fact')
        if type(self.methods) is not tuple or not self.methods or any(type(m) is not str for m in self.methods) or not set(self.methods) <= METHODS or len(set(self.methods)) != len(self.methods): raise ValueError('invalid methods')
        if type(self.legal_review) is not bool or type(self.max_age_days) is not int or not 1 <= self.max_age_days <= 365: raise ValueError('invalid control settings')

# Internal objectives, not a complete or normative standards catalog.
CONTROLS = (
    Control('GOV-001','governance','Authorized scope and asset inventory',None,('examine',)),
    Control('IAM-001','identity','Access control and privileged authentication','accounts',('test','examine')),
    Control('IAM-002','identity','Tenant isolation','multi_tenant',('test',)),
    Control('DAT-001','privacy','Sensitive data handling and classification','personal_data',('test','examine')),
    Control('APP-001','application','Secure input and output boundaries',None,('test',)),
    Control('INF-001','infrastructure','Deployment configuration review',None,('examine',)),
    Control('INT-001','integrations','Integration authorization and replay resistance','external_integrations',('test',)),
    Control('FIN-001','financial','Payment integrity and duplicate prevention','payments',('test',)),
    Control('AI-001','ai_security','Server-side agent authorization','ai',('test',)),
    Control('SUP-001','supply_chain','Dependency and secret assessment',None,('test','examine')),
    Control('IR-001','incident_response','Incident response and escalation',None,('test','interview')),
    Control('REC-001','recovery','Recovery and continuity assessment',None,('test','examine')),
    Control('EVD-001','evidence','Assessment scope and evidence review',None,('examine',)),
    Control('LAW-001','evidence','Healthcare applicability review','health_data',('examine',),True),
    Control('LAW-002','evidence','Financial privacy applicability review','financial_data',('examine',),True),
    Control('LAW-003','evidence','Payment obligations applicability review','payments',('examine',),True),
    Control('LAW-004','evidence','Children privacy applicability review','children_data',('examine',),True),
    Control('LAW-005','evidence','Privacy and breach jurisdiction review',None,('examine',),True),
)

@dataclass(frozen=True)
class Scope:
    tenant: str
    system: str
    environment: str
    artifact_sha256: str
    def __post_init__(self):
        identifier(self.tenant); identifier(self.system); identifier(self.environment); digest(self.artifact_sha256)
        if self.environment != 'synthetic': raise ValueError('v0.1 accepts synthetic scope only')

@dataclass(frozen=True)
class Evidence:
    id: str
    scope: Scope
    control: str
    method: str
    outcome: str
    observed_at: datetime
    artifact_sha256: str
    def __post_init__(self):
        identifier(self.id); identifier(self.control); digest(self.artifact_sha256); utc(self.observed_at)
        if type(self.scope) is not Scope or type(self.method) is not str or self.method not in METHODS or type(self.outcome) is not str or self.outcome not in ('pass','fail','inconclusive'): raise ValueError('invalid evidence')


def validate_facts(facts):
    if type(facts) is not dict or not set(facts) <= FACTS: raise ValueError('invalid facts')
    if any(v is not None and type(v) is not bool for v in facts.values()): raise ValueError('fact must be boolean or null')
    # Contradictions are rejected, not resolved in favor of less protection.
    if facts.get('personal_data') is False and any(facts.get(k) is True for k in ('health_data','financial_data','children_data')):
        raise ValueError('contradictory sensitive data facts')


def applicability(control, facts):
    validate_facts(facts)
    value = True if control.fact is None else facts.get(control.fact)
    if value is False: return State.NOT_APPLICABLE
    if value is None: return State.UNDETERMINED
    if control.legal_review: return State.LEGAL_REVIEW
    return State.APPLICABLE


def assess(scope, facts, evidence, artifacts, now):
    """Artifacts are supplied bytes, not paths. Digests establish equality, not authenticity.
    Evidence assertions remain synthetic/untrusted. No result authorizes production.
    """
    if type(scope) is not Scope: raise ValueError('invalid scope')
    validate_facts(facts); now = utc(now)
    if type(evidence) not in (tuple,list) or len(evidence)>10000 or type(artifacts) is not dict: raise ValueError('invalid evidence collection')
    if len(artifacts)>10000: raise ValueError('artifact count limit')
    total_bytes = 0
    for key, value in artifacts.items():
        digest(key)
        if type(value) is not bytes or len(value)>1_000_000: raise ValueError('invalid artifact')
        total_bytes += len(value)
        if total_bytes > 16_000_000: raise ValueError('aggregate artifact size limit')
    known = {c.id:c for c in CONTROLS}
    by_control = {key:[] for key in known}; seen=set()
    verified = set()
    for e in evidence:
        if type(e) is not Evidence or e.id in seen: raise ValueError('invalid or duplicate evidence')
        seen.add(e.id)
        if e.scope != scope or e.control not in known or e.method not in known[e.control].methods: raise ValueError('evidence scope or method mismatch')
        if utc(e.observed_at)>now: raise ValueError('future evidence')
        blob=artifacts.get(e.artifact_sha256)
        if blob is None: raise ValueError("missing evidence artifact")
        if e.artifact_sha256 not in verified:
            if hashlib.sha256(blob).hexdigest()!=e.artifact_sha256: raise ValueError("mismatched evidence artifact")
            verified.add(e.artifact_sha256)
        by_control[e.control].append(e)
    rows=[]
    for c in CONTROLS:
        state=applicability(c,facts)
        items=by_control[c.id]
        recent=[e for e in items if now-utc(e.observed_at)<=timedelta(days=c.max_age_days)]
        if any(e.outcome=='fail' for e in items): result='failed'
        elif state is State.NOT_APPLICABLE: result='declared_not_applicable'
        elif state is State.UNDETERMINED: result='undetermined'
        elif state is State.LEGAL_REVIEW: result='legal_review_required'
        elif any(e.outcome=='inconclusive' for e in recent): result='inconclusive'
        elif set(c.methods)<= {e.method for e in recent if e.outcome=='pass'}: result='synthetic_pass'
        else: result='missing_or_stale'
        rows.append({'control':c.id,'applicability':state.value,'result':result})
    return {'scope':{'tenant':scope.tenant,'system':scope.system,'environment':scope.environment,'artifact_sha256':scope.artifact_sha256},'mode':'synthetic','production_approved':False,'release_gate':'blocked','controls':rows}
