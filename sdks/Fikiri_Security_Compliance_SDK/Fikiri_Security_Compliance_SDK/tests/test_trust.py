import unittest
from dataclasses import asdict, replace
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from security_sdk.core import Scope, Evidence, assess, json_load
from security_sdk.trust import (Trust, Signer, Envelope, CATALOG_DIGEST,
    POLICY_DOMAIN, EVIDENCE_DOMAIN, assess_signed)

class TrustTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.db=str(Path(self.tmp.name)/'runs.sqlite')
        self.now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.scope=Scope('tenant-a','system-a','synthetic','a'*64)
        self.root=Ed25519PrivateKey.generate(); self.worker=Ed25519PrivateKey.generate()
        self.blob=b'synthetic lab result'; self.digest=sha256(self.blob).hexdigest()
        self.signer=Signer('worker',self.worker.public_key().public_bytes_raw(),'IAM-002','test','tool-v1','b'*64,self.now-timedelta(days=1),self.now+timedelta(days=1))
        self.p=dict(version=1,run='run-1',scope=asdict(self.scope),catalog=CATALOG_DIGEST,facts={'multi_tenant':True},issued=(self.now-timedelta(minutes=1)).isoformat(),expires=(self.now+timedelta(minutes=1)).isoformat())
        self.policy=self.envelope(self.p,self.root,POLICY_DOMAIN)
        self.trust=Trust(self.scope,self.root.public_key().public_bytes_raw(),sha256(self.policy.payload).hexdigest(),(self.signer,))
        self.e=dict(signer='worker',id='ev-1',policy=self.trust.policy_digest,run='run-1',scope=asdict(self.scope),control='IAM-002',method='test',outcome='pass',observed=self.now.isoformat(),artifact=self.digest,tool='tool-v1',configuration='b'*64)
    def envelope(self,p,key,domain):
        raw=json.dumps(p,sort_keys=True,separators=(',',':')).encode()
        return Envelope(raw,key.sign(domain+raw))
    def ev(self, **changes): return self.envelope(dict(self.e,**changes),self.worker,EVIDENCE_DOMAIN)
    def call(self, submissions=None, trust=None, policy=None, artifacts=None, now=None):
        return assess_signed(self.trust if trust is None else trust,self.policy if policy is None else policy,[self.ev()] if submissions is None else submissions,{self.digest:self.blob} if artifacts is None else artifacts,self.now if now is None else now,self.db)
    def row(self,r): return next(c['result'] for c in r['controls'] if c['control']=='IAM-002')
    def test_valid(self):
        r=self.call(); self.assertEqual(self.row(r),'synthetic_pass'); self.assertEqual(r['authenticated_assertions'],1); self.assertFalse(r['production_approved']); self.assertEqual(r['release_gate'],'blocked')
    def test_policy_tamper(self):
        with self.assertRaises(ValueError): self.call(policy=self.envelope(dict(self.p,facts={'multi_tenant':False}),self.root,POLICY_DOMAIN))
    def test_policy_wrong_key(self):
        with self.assertRaises(ValueError): self.call(policy=self.envelope(self.p,self.worker,POLICY_DOMAIN))
    def test_policy_wrong_domain(self):
        with self.assertRaises(ValueError): self.call(policy=self.envelope(self.p,self.root,EVIDENCE_DOMAIN))
    def test_policy_bad_catalog(self):
        p=self.envelope(dict(self.p,catalog='f'*64),self.root,POLICY_DOMAIN)
        with self.assertRaises(ValueError): self.call(policy=p,trust=replace(self.trust,policy_digest=sha256(p.payload).hexdigest()))
    def test_expiry(self):
        with self.assertRaises(ValueError): self.call(now=self.now+timedelta(minutes=1))
    def test_evidence_wrong_key(self):
        with self.assertRaises(ValueError): self.call([self.envelope(self.e,self.root,EVIDENCE_DOMAIN)])
    def test_evidence_tamper(self):
        good=self.ev(); bad=Envelope(good.payload.replace(b'"pass"',b'"fail"'),good.signature)
        with self.assertRaises(ValueError): self.call([bad])
    def test_context(self):
        for field,value in [('scope',dict(self.e['scope'],tenant='other')),('scope',dict(self.e['scope'],artifact_sha256='c'*64)),('run','other'),('policy','c'*64),('control','APP-001'),('method','examine'),('tool','other'),('configuration','c'*64)]:
            with self.subTest(field=field,value=value), self.assertRaises(ValueError): self.call([self.ev(**{field:value})])
    def test_revoked(self):
        with self.assertRaises(ValueError): self.call(trust=replace(self.trust,signers=(replace(self.signer,revoked=True),)))
    def test_expired_signer(self):
        with self.assertRaises(ValueError): self.call(trust=replace(self.trust,signers=(replace(self.signer,valid_until=self.now),)))
    def test_unknown_signer(self):
        with self.assertRaises(ValueError): self.call([self.ev(signer='unknown')])
    def test_future_evidence(self):
        with self.assertRaises(ValueError): self.call([self.ev(observed=(self.now+timedelta(seconds=1)).isoformat())])
    def test_before_run(self):
        with self.assertRaises(ValueError): self.call([self.ev(observed=(self.now-timedelta(minutes=2)).isoformat())])
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.call([self.ev(),self.ev(id='ev-2')])
    def test_duplicate_key_identity(self):
        with self.assertRaises(ValueError): replace(self.trust,signers=(self.signer,replace(self.signer,id='other')))
    def test_role_overlap(self):
        with self.assertRaises(ValueError): replace(self.trust,policy_key=self.signer.public_key)
    def test_artifact_mismatch(self):
        with self.assertRaises(ValueError): self.call(artifacts={self.digest:b'changed'})
    def test_replay(self):
        self.call()
        with self.assertRaisesRegex(ValueError,'consumed'): self.call()
    def test_invalid_does_not_consume(self):
        with self.assertRaises(ValueError): self.call([self.ev(run='wrong')])
        self.assertEqual(self.row(self.call()),'synthetic_pass')
    def test_failure_consumes(self):
        self.assertEqual(self.row(self.call([self.ev(outcome='fail')])), 'failed')
        with self.assertRaisesRegex(ValueError,'consumed'): self.call()
    def test_concurrent_replay(self):
        def attempt(_):
            try: self.call(); return True
            except ValueError as exc:
                if 'consumed' not in str(exc): raise
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt,range(8))),1)
    def test_missing(self): self.assertEqual(self.row(self.call([])),'missing_or_stale')
    def test_bad_ledger(self):
        with self.assertRaises(ValueError): assess_signed(self.trust,self.policy,[self.ev()],{self.digest:self.blob},self.now,':memory:')
    def test_limits(self):
        with self.assertRaises(ValueError): self.call([self.ev()]*257)
    def test_numeric_overflow(self):
        for raw in (b'1e999',b'-1e999',b'{"x":[1e999]}'):
            with self.subTest(raw=raw),self.assertRaises(ValueError): json_load(raw)
        self.assertEqual(json_load(b'1.25'),1.25)
    def test_hash_once(self):
        es=[Evidence(f'e-{i}',self.scope,'IAM-002','test','pass',self.now,self.digest) for i in range(100)]
        with patch('security_sdk.core.hashlib.sha256', wraps=sha256) as h:
            assess(self.scope,{'multi_tenant':True},es,{self.digest:self.blob},self.now)
            self.assertEqual(h.call_count,1)
    def test_rfc8032_vector(self):
        # RFC 8032 section 7.1 test 1, empty message; independent known-answer vector.
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        key=bytes.fromhex('d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a')
        sig=bytes.fromhex('e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155' '5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b')
        Ed25519PublicKey.from_public_bytes(key).verify(sig,b'')
