import unittest
from pathlib import Path
from datetime import timedelta
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
import sqlite3, json
from hashlib import sha256
from contextlib import closing
import test_trust
from security_sdk.core import json_load
from security_sdk.trust import POLICY_DOMAIN
from security_sdk.pilot import provision, finalize, PilotError

class PilotTests(unittest.TestCase):
    def setUp(self):
        self.f=test_trust.TrustTests(); self.f.setUp(); self.addCleanup(self.f.doCleanups)
        self.ledger=provision(self.f.db)
    def call(self, submissions=None, artifacts=None, now=None, ledger=None, policy=None, trust=None):
        f=self.f
        return finalize(trust or f.trust,policy or f.policy,[f.ev()] if submissions is None else submissions,{f.digest:f.blob} if artifacts is None else artifacts,now or f.now,ledger or self.ledger)
    def test_finalized_report(self):
        r=self.call(); self.assertFalse(r['production_approved']); self.assertFalse(r['assessment_execution_verified']); self.assertFalse(r['compliance_verified'])
        self.assertEqual(next(x['assurance'] for x in r['controls'] if x['control']=='IAM-002'),'assertion_only')
        with closing(sqlite3.connect(self.ledger.path)) as db: self.assertEqual(json.loads(db.execute('SELECT report FROM consumed').fetchone()[0]),r)
    def test_replay(self):
        self.call()
        with self.assertRaisesRegex(PilotError,'consumed'): self.call()
    def test_deleted(self):
        self.call(); Path(self.ledger.path).unlink()
        with self.assertRaisesRegex(PilotError,'missing'): self.call()
        self.assertFalse(Path(self.ledger.path).exists())
    def test_alternate_identity(self):
        other=provision(self.ledger.path+'.other')
        with self.assertRaisesRegex(PilotError,'identity'): self.call(ledger=replace(self.ledger,path=other.path))
    def test_schema(self):
        with closing(sqlite3.connect(self.ledger.path)) as db, db:
            db.execute('DROP TABLE consumed'); db.execute('CREATE TABLE consumed (tenant TEXT,system TEXT,run TEXT,report TEXT)')
        with self.assertRaisesRegex(PilotError,'schema'): self.call()
    def test_incomplete_retry(self):
        with self.assertRaisesRegex(PilotError,'incomplete'): self.call([])
        self.call()
    def test_failed_assessment_retained(self):
        r=self.call([self.f.ev(outcome='fail')]); self.assertEqual(self.f.row(r),'failed')
        with self.assertRaisesRegex(PilotError,'consumed'): self.call()
    def test_unused_corrupt(self):
        with self.assertRaisesRegex(PilotError,'integrity'): self.call(artifacts={self.f.digest:self.f.blob,'c'*64:b'bad'})
        self.call()
    def test_corrupt_db(self):
        Path(self.ledger.path).write_bytes(b'bad')
        with self.assertRaisesRegex(PilotError,'unavailable'): self.call()
    def test_locked(self):
        with closing(sqlite3.connect(self.ledger.path)) as db:
            db.execute('BEGIN EXCLUSIVE')
            with self.assertRaisesRegex(PilotError,'unavailable'): self.call()
        self.call()
    def test_clock(self):
        self.call(); f=self.f; now=f.now-timedelta(seconds=15)
        p=f.envelope(dict(f.p,run='run-2'),f.root,POLICY_DOMAIN); digest=sha256(p.payload).hexdigest()
        with self.assertRaisesRegex(PilotError,'clock_rollback'): self.call([f.ev(run='run-2',policy=digest,observed=now.isoformat())],now=now,policy=p,trust=replace(f.trust,policy_digest=digest))
    def test_exclusion_unverified(self):
        f=self.f; p=f.envelope(dict(f.p,facts={'multi_tenant':False}),f.root,POLICY_DOMAIN); d=sha256(p.payload).hexdigest()
        r=self.call([f.ev(policy=d)],policy=p,trust=replace(f.trust,policy_digest=d)); self.assertEqual(next(x['assurance'] for x in r['controls'] if x['control']=='IAM-002'),'unverified_exclusion')
    def test_concurrent(self):
        def attempt(i):
            try: self.call(); return 1
            except PilotError as e:
                if str(e) not in ('run_already_consumed','ledger_unavailable'): raise
                return 0
        with ThreadPoolExecutor(max_workers=16) as pool: self.assertEqual(sum(pool.map(attempt,range(64))),1)
    def test_parser_boundaries(self):
        for raw in (b'['*65+b']'*65,b'"\\ud800"',b'{"\\ud800":1}'):
            with self.subTest(raw=raw),self.assertRaises(ValueError): json_load(raw)
        self.assertEqual(json_load(b'['*64+b']'*64),json.loads(b'['*64+b']'*64))
        self.assertEqual(json_load(b'"'+b'['*100+b'"'),'['*100)
        self.assertEqual(json_load(b'"\\ud83d\\ude00"'),'😀')
    def test_timestamp_overflow(self):
        with self.assertRaises(ValueError): self.call([self.f.ev(observed='9999-12-31T23:59:59-23:59')])
    def test_provision_no_overwrite(self):
        with self.assertRaises(FileExistsError): provision(self.ledger.path)
        self.call()
    def test_symlink(self):
        link=Path(self.ledger.path+'.link'); link.symlink_to(self.ledger.path)
        with self.assertRaisesRegex(PilotError,'invalid'): self.call(ledger=replace(self.ledger,path=str(link)))

# Avoid unittest discovery duplicating imported baseline class.
