import unittest
from dataclasses import replace
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from security_sdk.core import *
from security_sdk.demo import demo

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.scope=Scope('tenant-a','system-a','synthetic','a'*64)
        self.blob=b'fixture'; self.key=sha256(self.blob).hexdigest()
        self.e=Evidence('e1',self.scope,'IAM-002','test','pass',self.now,self.key)
    def run_assess(self, es=(), facts=None, blobs=None):
        return assess(self.scope, {'multi_tenant':True} if facts is None else facts, es, {self.key:self.blob} if blobs is None else blobs, self.now)
    def result(self, out, key='IAM-002'):
        return next(r['result'] for r in out['controls'] if r['control']==key)
    def test_unknown(self): self.assertEqual(self.result(self.run_assess(facts={})), 'undetermined')
    def test_false(self): self.assertEqual(self.result(self.run_assess(facts={'multi_tenant':False})), 'declared_not_applicable')
    def test_pass(self): self.assertEqual(self.result(self.run_assess([self.e])), 'synthetic_pass')
    def test_missing(self): self.assertEqual(self.result(self.run_assess()), 'missing_or_stale')
    def test_stale(self): self.assertEqual(self.result(self.run_assess([replace(self.e,observed_at=self.now-timedelta(days=31))])), 'missing_or_stale')
    def test_boundary(self): self.assertEqual(self.result(self.run_assess([replace(self.e,observed_at=self.now-timedelta(days=30))])), 'synthetic_pass')
    def test_conflict(self): self.assertEqual(self.result(self.run_assess([self.e,replace(self.e,id='e2',outcome='fail')])), 'failed')
    def test_stale_failure(self): self.assertEqual(self.result(self.run_assess([replace(self.e,outcome='fail',observed_at=self.now-timedelta(days=100))])), 'failed')
    def test_inconclusive(self): self.assertEqual(self.result(self.run_assess([self.e,replace(self.e,id='e2',outcome='inconclusive')])), 'inconclusive')
    def test_false_with_failure(self): self.assertEqual(self.result(self.run_assess([replace(self.e,outcome='fail')],{'multi_tenant':False})), 'failed')
    def test_tenant(self):
        with self.assertRaises(ValueError): self.run_assess([replace(self.e,scope=replace(self.scope,tenant='tenant-b'))])
    def test_build(self):
        with self.assertRaises(ValueError): self.run_assess([replace(self.e,scope=replace(self.scope,artifact_sha256='b'*64))])
    def test_system(self):
        with self.assertRaises(ValueError): self.run_assess([replace(self.e,scope=replace(self.scope,system='system-b'))])
    def test_method(self):
        with self.assertRaises(ValueError): self.run_assess([replace(self.e,method='interview')])
    def test_duplicate(self):
        with self.assertRaises(ValueError): self.run_assess([self.e,self.e])
    def test_future(self):
        with self.assertRaises(ValueError): self.run_assess([replace(self.e,observed_at=self.now+timedelta(seconds=1))])
    def test_tamper(self):
        with self.assertRaises(ValueError): self.run_assess([self.e],blobs={self.key:b'changed'})
    def test_missing_blob(self):
        with self.assertRaises(ValueError): self.run_assess([self.e],blobs={})
    def test_unknown_control(self):
        with self.assertRaises(ValueError): self.run_assess([replace(self.e,control='BAD')])
    def test_legal(self): self.assertEqual(self.result(self.run_assess(facts={'health_data':True}),'LAW-001'),'legal_review_required')
    def test_legal_not_cleared_by_pass(self):
        e=replace(self.e,control='LAW-001',method='examine')
        self.assertEqual(self.result(self.run_assess([e],{'health_data':True}),'LAW-001'),'legal_review_required')
    def test_all_methods(self):
        e=replace(self.e,control='IAM-001')
        self.assertEqual(self.result(self.run_assess([e],{'accounts':True}),'IAM-001'),'missing_or_stale')
        self.assertEqual(self.result(self.run_assess([e,replace(e,id='e2',method='examine')],{'accounts':True}),'IAM-001'),'synthetic_pass')
    def test_bad_boolean(self):
        for v in (0,1,'false',[],{}):
            with self.subTest(v=v), self.assertRaises(ValueError): self.run_assess(facts={'multi_tenant':v})
    def test_conflicting_facts(self):
        with self.assertRaises(ValueError): self.run_assess(facts={'personal_data':False,'health_data':True})
    def test_unknown_fact(self):
        with self.assertRaises(ValueError): self.run_assess(facts={'typo':False})
    def test_naive_time(self):
        with self.assertRaises(ValueError): replace(self.e,observed_at=datetime(2026,12,14))
    def test_production_rejected(self):
        with self.assertRaises(ValueError): replace(self.scope,environment='production')
    def test_no_approval(self):
        self.assertIs(demo()['production_approved'],False)
        self.assertEqual(demo()['release_gate'],'blocked')
    def test_no_blob_leak(self): self.assertNotIn('fixture',str(self.run_assess([self.e])))
    def test_json_duplicates(self):
        with self.assertRaises(ValueError): json_load(b'{"x":1,"x":2}')
    def test_json_nan(self):
        with self.assertRaises(ValueError): json_load(b'{"x":NaN}')
    def test_json_size(self):
        with self.assertRaises(ValueError): json_load(b' '*1000001)
    def test_registry_unique(self): self.assertEqual(len(CONTROLS),len({c.id for c in CONTROLS}))
    def test_permutation(self):
        es=[self.e,replace(self.e,id='e2',outcome='fail')]
        self.assertEqual(self.run_assess(es),self.run_assess(es[::-1]))

if __name__=='__main__': unittest.main()
