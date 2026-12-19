"""Run against untouched v0.1.1: PYTHONPATH=.:tests python /path/audit.py."""
import json, random, time, sqlite3, os, sys
from pathlib import Path
from dataclasses import replace
from datetime import timedelta
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from test_trust import TrustTests
from security_sdk.core import *
from security_sdk.trust import *
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
rows=[]
def case(name, family, expected, fn, limitation=False):
    f=TrustTests(); f.setUp(); start=time.perf_counter()
    try:
        try: actual=fn(f)
        except Exception as e: actual='rejected' if isinstance(e,ValueError) else 'error:'+type(e).__name__
        status='verified' if actual==expected else ('boundary_gap' if limitation else 'finding')
        rows.append(dict(name=name,family=family,expected=expected,actual=actual,status=status,seconds=round(time.perf_counter()-start,6)))
    finally: f.doCleanups()
def result(f, **kw): return f.row(f.call(**kw))
def repolicy(f, **kw):
    p=f.envelope(dict(f.p,**kw),f.root,POLICY_DOMAIN); t=replace(f.trust,policy_digest=sha256(p.payload).hexdigest()); return p,t
for field,values in {'signer':['unknown','',None,[],1], 'id':['','../x','a'*81,'\u0000',None], 'policy':['f'*64,None,True], 'run':['other',None,[]], 'scope':[None,[],dict(tenant='other')], 'control':['APP-001',None], 'method':['interview',None], 'outcome':['PASS',None,False,[]], 'observed':['2026-12-14','garbage',None,'9999-12-31T23:59:59-23:59'], 'artifact':['f'*64,None,[]], 'tool':['other',None], 'configuration':['c'*64,None]}.items():
    for i,v in enumerate(values): case(f'evidence.{field}.{i}','signed input','rejected',lambda f,field=field,v=v:result(f,submissions=[f.ev(**{field:v})]))
for name,raw in [('duplicate',b'{"x":1,"x":2}'),('escaped duplicate',b'{"x":1,"\\u0078":2}'),('nan',b'NaN'),('overflow',b'1e999'),('invalid utf8',b'"\xff"'),('deep nesting',b'['*2000+b']'*2000),('oversize',b' '*1000001),('lone surrogate',b'"\\ud800"')]:
    case(name,'parser','rejected',lambda f,raw=raw: ('accepted' if json_load(raw) is not None else 'accepted'))
for field,v in [('version',True),('catalog','f'*64),('run','../x'),('facts',{'multi_tenant':'false'}),('facts',{'unknown':True}),('facts',{'personal_data':False,'health_data':True}),('scope',{}),('expires','2026-12-15T00:00:00+00:00'),('issued','2026-12-15T00:00:00+00:00')]:
    def pcase(f,field=field,v=v):
        p,t=repolicy(f,**{field:v}); return result(f,policy=p,trust=t,submissions=[])
    case('policy.'+field+str(v)[:25],'policy','rejected',pcase)
for i in range(32):
    def sigcase(f,i=i):
        e=f.ev(); sig=bytearray(e.signature); sig[i]^=1; return result(f,submissions=[Envelope(e.payload,bytes(sig))])
    case('signature bit flip '+str(i),'crypto','rejected',sigcase)
for name,delta in [('expiry',60),('before issuance',-61)]: case(name,'time','rejected',lambda f,delta=delta:result(f,now=f.now+timedelta(seconds=delta)))
case('missing assessment','compliance','missing_or_stale',lambda f:result(f,submissions=[]))
case('negative assessment','compliance','failed',lambda f:result(f,submissions=[f.ev(outcome='fail')]))
case('inconclusive assessment','compliance','inconclusive',lambda f:result(f,submissions=[f.ev(outcome='inconclusive')]))
case('production blocked','release',False,lambda f:f.call()['production_approved'])
case('artifact corruption','integrity','rejected',lambda f:result(f,artifacts={f.digest:b'bad'}))
case('missing artifact','integrity','rejected',lambda f:result(f,artifacts={}))
case('aggregate artifact cap','resource','rejected',lambda f:result(f,artifacts={sha256(str(i).encode()).hexdigest():b'x'*1000000 for i in range(17)}))
case('submission cap','resource','rejected',lambda f:result(f,submissions=[f.ev()]*257))
def replay(f): f.call(); return result(f)
case('same ledger replay','replay','rejected',replay)
def rollback(f): f.call(); Path(f.db).unlink(); return result(f)
case('ledger deleted by operator','replay','rejected',rollback,True)
def alternate(f): f.call(); f.db += '.other'; return result(f)
case('alternate ledger','replay','rejected',alternate,True)
def empty(f): f.call([]); return result(f)
case('incomplete submission consumes run','availability','synthetic_pass',empty,True)
def broken(f): Path(f.db).write_bytes(b'not sqlite'); return result(f)
case('corrupt ledger','availability','rejected',broken)
def constraint(f):
    with sqlite3.connect(f.db) as db: db.execute('CREATE TABLE consumed (tenant TEXT,system TEXT,run TEXT)')
    f.call(); return result(f)
case('preexisting ledger lacks uniqueness','replay','rejected',constraint,True)
def fabricated(f): return result(f)
case('authorized signer claims arbitrary bytes prove control','evidence authenticity','missing_or_stale',fabricated,True)
def omitted(f):
    p,t=repolicy(f,facts={'multi_tenant':False}); return result(f,policy=p,trust=t,submissions=[])
case('authorized policy declares isolation irrelevant','compliance','undetermined',omitted,True)
def unused(f): return result(f,artifacts={f.digest:f.blob,'c'*64:b'unverified unused'})
case('unreferenced bad digest','integrity','rejected',unused,True)
def clock(f):
    # Trusted clock moved backwards; no external monotonic clock in prototype.
    return result(f,now=f.now-timedelta(seconds=30),submissions=[f.ev(observed=(f.now-timedelta(seconds=30)).isoformat())])
case('trusted clock rollback within validity','time','rejected',clock,True)
def concurrent(f):
    def x(i):
        try: f.call(); return 1
        except ValueError: return 0
    with ThreadPoolExecutor(max_workers=16) as p: return sum(p.map(x,range(64)))
case('64 concurrent same run submissions','replay',1,concurrent)
# Deterministic parser fuzz: random invalid bytes must not crash with unexpected exception.
def fuzz(f):
    rng=random.Random(8421); counts={}; all_valid=True
    for _ in range(10000):
        raw=rng.randbytes(rng.randrange(0,256))
        try:
            parsed=json_load(raw); key='accepted'
            all_valid=all_valid and parsed==json.loads(raw.decode('utf-8'))
        except ValueError: key='rejected'
        except Exception as exc: key=type(exc).__name__
        counts[key]=counts.get(key,0)+1
    return {'cases':sum(counts.values()),'unexpected_errors':sum(v for k,v in counts.items() if k not in ('accepted','rejected')),'accepted_validated':all_valid}
case('10000 deterministic random byte inputs','fuzz',{'cases':10000,'unexpected_errors':0,'accepted_validated':True},fuzz)
# Compare against independent truth table for applicability and method coverage.
def truth(f):
    import itertools
    mismatch=0; n=0
    for flag, outcomes in itertools.product([True,False,None],itertools.product(['pass','fail','inconclusive',None],repeat=2)):
        ev=[Evidence('e'+str(i),f.scope,'IAM-001',m,o,f.now,f.digest) for i,(m,o) in enumerate(zip(['test','examine'],outcomes)) if o is not None]
        r=assess(f.scope,{'accounts':flag},ev,{f.digest:f.blob},f.now)
        got=next(x['result'] for x in r['controls'] if x['control']=='IAM-001')
        if 'fail' in outcomes: want='failed'
        elif flag is False: want='declared_not_applicable'
        elif flag is None: want='undetermined'
        elif 'inconclusive' in outcomes: want='inconclusive'
        elif outcomes==('pass','pass'): want='synthetic_pass'
        else: want='missing_or_stale'
        n+=1; mismatch+=got!=want
    return {'cases':n,'mismatches':mismatch}
case('48 independent decision table combinations','compliance',{'cases':48,'mismatches':0},truth)
# Verify that randomized tampering never passes even when the underlying payload is well formed.
def signed_fuzz(f):
    rng=random.Random(5829); e=f.ev(); rejected=0; unexpected=0
    for _ in range(2000):
        payload=bytearray(e.payload); i=rng.randrange(len(payload)); payload[i]^=rng.randrange(1,256)
        try: f.call([Envelope(bytes(payload),e.signature)])
        except ValueError: rejected+=1
        except Exception: unexpected+=1
    return {'rejected':rejected,'unexpected_errors':unexpected}
case('2000 mutated signed payloads','fuzz',{'rejected':2000,'unexpected_errors':0},signed_fuzz)
# Check for denial of service via locked ledger; use a bounded, isolated local database.
def locked(f):
    with sqlite3.connect(f.db) as db: db.execute('CREATE TABLE consumed (tenant TEXT,system TEXT,run TEXT,PRIMARY KEY(tenant,system,run))')
    db=sqlite3.connect(f.db); db.execute('BEGIN EXCLUSIVE')
    try: return result(f)
    finally: db.close()
case('ledger locked','availability','rejected',locked)
print(json.dumps(rows,indent=2))
