import unittest, json, sqlite3, random, os
from pathlib import Path
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from contextlib import closing
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from security_sdk.assurance import (manifest_body, MANIFEST, REPORT, EVENT, finalize_assured, read_report, read_event, encode)
from security_sdk.pilot import provision
from security_sdk.trust import Envelope
import test_trust

class AssuranceTests(unittest.TestCase):
    def setUp(self):
        self.f=test_trust.TrustTests(); self.f.setUp(); self.addCleanup(self.f.doCleanups)
        self.ledger=provision(self.f.db); self.key=Ed25519PrivateKey.generate(); self.public=self.key.public_key().public_bytes_raw()
        self.events=Path(self.f.tmp.name)/'events'; self.events.mkdir(mode=0o700)
        self.manifest=self.make_manifest()
    def make_manifest(self, **kw):
        return self.f.envelope(dict(manifest_body(self.f.trust,self.ledger,self.public,'owner','service'),**kw),self.f.root,MANIFEST)
    def call(self, **kw):
        f=self.f; args=dict(trust=f.trust,policy=f.policy,submissions=[f.ev()],artifacts={f.digest:f.blob},now=f.now,ledger=self.ledger,manifest=self.manifest,report_key=self.key,owner='owner',actor='service',event_directory=str(self.events)); args.update(kw)
        return finalize_assured(**args)
    def read(self, **kw):
        args=dict(trust=self.f.trust,ledger=self.ledger,manifest=self.manifest,report_public_key=self.public,owner='owner',actor='service',run='run-1'); args.update(kw); return read_report(**args)
    def update(self, fn):
        with closing(sqlite3.connect(self.ledger.path)) as db,db:
            raw=db.execute('SELECT report FROM consumed').fetchone()[0]; db.execute('UPDATE consumed SET report=?',(fn(raw),))
    def test_roundtrip_and_provenance(self):
        r=self.call(); self.assertEqual(self.read(),r); self.assertFalse(r['production_approved']); self.assertFalse(r['compliance_verified']); self.assertFalse(r['assessment_execution_verified']); self.assertEqual(r['evidence_level'],'E2_authenticated_assertions'); self.assertEqual(r['evidence'][0]['producer'],'worker'); self.assertEqual(r['evidence'][0]['payload_sha256'],sha256(self.f.ev().payload).hexdigest()); self.assertEqual(r['evidence'][0]['artifact'],self.f.digest); self.assertEqual(r['evidence'][0]['observed'],self.f.now.isoformat()); self.assertNotIn(self.f.blob.decode(),json.dumps(r))
    def test_manifest_fields(self):
        for name,value in [('version',True),('policy','f'*64),('ledger','other'),('owner','other'),('actor','other'),('roster',[]),('report_key','f'*64),('scope',{})]:
            with self.subTest(name=name),self.assertRaises(ValueError): self.call(manifest=self.make_manifest(**{name:value}))
        self.call()
    def test_roster_substitution(self):
        for changes in ({'tool':'other'},{'configuration':'c'*64},{'revoked':True},{'id':'another'},{'public_key':Ed25519PrivateKey.generate().public_key().public_bytes_raw()}):
            with self.subTest(changes=changes),self.assertRaises(ValueError): self.call(trust=replace(self.f.trust,signers=(replace(self.f.signer,**changes),)))
        self.call()
    def test_report_key_substitution(self):
        for key in (self.f.root,self.f.worker,Ed25519PrivateKey.generate()):
            with self.assertRaises(ValueError): self.call(report_key=key)
        self.call()
    def test_manifest_wrong_domain(self):
        m=self.f.envelope(manifest_body(self.f.trust,self.ledger,self.public,'owner','service'),self.f.root,REPORT)
        with self.assertRaises(ValueError): self.call(manifest=m)
    def test_report_tamper(self):
        self.call()
        def alter(raw):
            r=json.loads(raw); r['payload']=r['payload'].replace('"production_approved":false','"production_approved":true'); return json.dumps(r)
        self.update(alter)
        with self.assertRaises(ValueError): self.read()
    def test_report_replaced_unsigned(self):
        self.call(); self.update(lambda _: '{"production_approved":true}')
        with self.assertRaises(ValueError): self.read()
    def test_signed_wrong_context(self):
        self.call()
        def alter(raw):
            obj=json.loads(json.loads(raw)['payload']); obj['run']='another'; payload=encode(obj); return json.dumps(dict(payload=payload.decode(),signature=self.key.sign(REPORT+payload).hex()))
        self.update(alter)
        with self.assertRaisesRegex(ValueError,'context'): self.read()
    def test_even_signed_approval_rejected(self):
        self.call()
        def alter(raw):
            obj=json.loads(json.loads(raw)['payload']); obj['production_approved']=True; payload=encode(obj); return json.dumps(dict(payload=payload.decode(),signature=self.key.sign(REPORT+payload).hex()))
        self.update(alter)
        with self.assertRaisesRegex(ValueError,'assurance'): self.read()
    def test_permission_rejected(self):
        os.chmod(self.ledger.path,0o644)
        with self.assertRaisesRegex(ValueError,'permissions'): self.call()
        os.chmod(self.ledger.path,0o600); self.call()
    def test_event_directory_permissions(self):
        self.events.chmod(0o755)
        with self.assertRaisesRegex(ValueError,'permissions'): self.call()
        self.events.chmod(0o700); self.call()
    def test_event_rejection_and_redaction(self):
        with self.assertRaises(ValueError): self.call(submissions=[self.f.ev(tool='secret-marker')])
        rows=[read_event(p,self.public) for p in self.events.glob('*.json')]; self.assertCountEqual([r['kind'] for r in rows],['assessment_attempt','assessment_rejected']); self.assertNotIn('secret-marker',json.dumps(rows)); self.call(); self.assertEqual(len(list(self.events.glob('*.json'))),3)
    def test_event_tamper(self):
        self.call(); p=next(self.events.glob('*.json')); p.write_text(p.read_text().replace('assessment_attempt','assessment_rejected'))
        with self.assertRaises(ValueError): read_event(p,self.public)
    def test_no_report_after_invalid_submission(self):
        with self.assertRaises(ValueError): self.call(submissions=[])
        with self.assertRaisesRegex(ValueError,'missing'): self.read()
        self.call()
    def test_concurrent(self):
        def attempt(_):
            try: self.call(); return 1
            except ValueError as e:
                if str(e) not in ('run_already_consumed','ledger_unavailable'): raise
                return 0
        with ThreadPoolExecutor(max_workers=16) as p: self.assertEqual(sum(p.map(attempt,range(64))),1)
        self.assertFalse(self.read()['production_approved'])
    def test_bad_manifest_signature_campaign(self):
        rng=random.Random(813); sig=self.manifest.signature
        for _ in range(2000):
            b=bytearray(sig); bit=rng.randrange(512); b[bit//8]^=1<<(bit%8)
            with self.assertRaises(ValueError): self.call(manifest=Envelope(self.manifest.payload,bytes(b)))
        self.assertEqual(len(list(self.events.glob('*.json'))),0); self.call()
