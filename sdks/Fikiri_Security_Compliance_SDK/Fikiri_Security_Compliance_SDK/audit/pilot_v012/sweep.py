"""Run against an extracted v0.1.2 root: PYTHONPATH=.:tests python /path/sweep.py."""
import json, sqlite3, os, shutil, multiprocessing as mp, time, random
from pathlib import Path
from dataclasses import replace
from datetime import timedelta
from hashlib import sha256
from contextlib import closing
from unittest.mock import patch
from test_pilot import PilotTests
from security_sdk.pilot import PilotError, provision
from security_sdk.trust import POLICY_DOMAIN
from security_sdk.core import json_load
results=[]
def check(name, fn, category='verified'):
    p=PilotTests(); p.setUp()
    try:
        detail=fn(p); results.append(dict(name=name,category=category,observed=detail))
    except Exception as e: results.append(dict(name=name,category='unexpected',observed=repr(e)))
    finally:p.doCleanups()
def reject(fn, msg):
    try:fn()
    except ValueError as e:
        assert msg in str(e),str(e); return str(e)
    raise AssertionError('accepted')
def restore(p):
    backup=p.ledger.path+'.bak'; shutil.copyfile(p.ledger.path,backup); p.call(); shutil.copyfile(backup,p.ledger.path); assert p.call()['production_approved'] is False; return 'same run accepted after restore; approval blocked'
def tamper(p):
    p.call()
    with closing(sqlite3.connect(p.ledger.path)) as db,db: db.execute("UPDATE consumed SET report=?", ('{"production_approved":true}',))
    with closing(sqlite3.connect(p.ledger.path)) as db: assert json.loads(db.execute('SELECT report FROM consumed').fetchone()[0])['production_approved']
    return 'stored report altered without authenticated readback mechanism; not an actual release approval'
def roster(p):
    f=p.f; from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    other=Ed25519PrivateKey.generate(); s=replace(f.signer,public_key=other.public_key().public_bytes_raw()); env=f.envelope(f.e,other,b'FIKIRI-LAB-EVIDENCE-v1\x00'); r=p.call([env],trust=replace(f.trust,signers=(s,))); assert r['authenticated_assertions']==1; return 'same policy accepted with a different trusted roster; operator boundary'
def provenance(p):
    r=p.call(); assert 'policy_sha256' in r and 'observed' not in json.dumps(r) and p.f.digest not in json.dumps(r); return 'report lacks per-evidence artifact digest, signer identity and observed timestamp'
def missing(p):
    r=p.call(); assert any(x['result']=='missing_or_stale' for x in r['controls']); return 'complete roster finalizes incomplete controls; blocked as designed'
def permissions(p):
    os.chmod(p.ledger.path,0o666); p.call(); return 'world-writable ledger accepted; trusted filesystem assumption'
def logging(p):
    reject(lambda:p.call([p.f.ev(run='wrong')]),'authorization');
    with closing(sqlite3.connect(p.ledger.path)) as db: assert db.execute('SELECT count(*) FROM consumed').fetchone()[0]==0
    return 'rejected attempt leaves no persistent event in ledger'
def fail_commit(p):
    import security_sdk.pilot as pilot
    original=sqlite3.connect
    class Broken(sqlite3.Connection):
        def __exit__(self,*args):
            if args[0] is None:
                self.rollback(); raise sqlite3.OperationalError('injected commit failure')
            return super().__exit__(*args)
    def connect(*a,**kw):return original(*a,**kw,factory=Broken)
    with patch.object(pilot.sqlite3,'connect',connect):reject(p.call,'ledger_unavailable')
    p.call(); return 'injected commit failure rolls back; retry accepted'
def multi(p):
    ctx=mp.get_context('fork'); q=ctx.Queue(); start=ctx.Event()
    def worker():
        start.wait()
        try:p.call();q.put('accepted')
        except PilotError as e:q.put(str(e))
        except Exception as e:q.put(repr(e))
    ps=[ctx.Process(target=worker) for _ in range(16)]
    for x in ps:x.start()
    start.set(); out=[q.get(timeout=10) for _ in ps]
    for x in ps:x.join(10)
    assert out.count('accepted')==1 and all(x in ('accepted','run_already_consumed','ledger_unavailable') for x in out),out
    return {k:out.count(k) for k in set(out)}
def depth(p):
    for i in range(1,129):
        raw=b'['*i+b'0'+b']'*i
        if i<=64:json_load(raw)
        else:reject(lambda:json_load(raw),'nesting')
    return '128 depth boundaries checked'
def fuzz(p):
    rng=random.Random(20261215); n=0
    for _ in range(20000):
        raw=rng.randbytes(rng.randrange(0,256))
        try:json_load(raw)
        except ValueError:pass
        n+=1
    return f'{n} byte inputs; no unexpected exception'
def signed(p):
    f=p.f; rng=random.Random(241); good=f.ev(); from security_sdk.trust import Envelope
    for _ in range(1000):
        sig=bytearray(good.signature); sig[rng.randrange(64)]^=rng.randrange(1,256)
        reject(lambda:p.call([Envelope(good.payload,bytes(sig))]),'signature')
    p.call(); return '1000 signature mutations rejected; valid retry accepted'
if __name__=='__main__':
    for name,fn,cat in [('rollback restoration',restore,'known_gap'),('stored report tampering',tamper,'gap'),('trust roster substitution',roster,'trust_boundary'),('report provenance',provenance,'gap'),('roster vs control completeness',missing,'verified'),('ledger permissions',permissions,'trust_boundary'),('rejection audit trail',logging,'gap'),('commit failure rollback',fail_commit,'verified'),('cross-process replay',multi,'verified'),('nesting boundaries',depth,'verified'),('random byte fuzz',fuzz,'verified'),('signature mutations',signed,'verified')]:check(name,fn,cat)
    print(json.dumps(results,indent=2))
