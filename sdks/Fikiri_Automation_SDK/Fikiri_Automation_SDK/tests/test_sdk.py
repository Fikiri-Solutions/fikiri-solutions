import pytest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from fikiri_automation.execution import Ledger,Conflict
from fikiri_automation.integrations import SyntheticProvider
from fikiri_automation.validation import Contract
from fikiri_automation.recovery import Policy
from fikiri_automation.workflow import Runner
from fikiri_automation.watchdog import reconcile
from fikiri_automation.notifications import pending_alerts
from fikiri_automation.ai import AIPolicy,classify
from fikiri_automation.resolver import resolve

@pytest.fixture
def lab(tmp_path):
    l=Ledger(tmp_path/'local.db'); p=SyntheticProvider(tmp_path/'remote.db'); policy=Policy(base_delay=0,max_delay=0); clock=[100.]
    r=Runner(l,p,policy,lambda:clock[0]); c=Contract('lead'); payload={'record_id':'id1','category':'lead'}
    l.accept('op',c,payload,policy,clock[0]); return l,p,r,clock,c,payload,policy

def test_normal(lab):
    l,p,r,*_=lab
    assert r.run('op')=='verified'; assert l.get('op')['evidence']; assert p.count()==1
    assert r.run('op')=='not_claimed'

def test_duplicate_intent(lab):
    l,p,r,t,c,d,policy=lab
    assert not l.accept('op',c,d,policy,t[0])
    with pytest.raises(Conflict): l.accept('op',c,{**d,'record_id':'different'},policy,t[0])

def test_invalid(lab):
    l,p,r,t,c,d,policy=lab
    with pytest.raises(ValueError): l.accept('bad',c,{**d,'extra':'no'},policy,t[0])
    assert l.get('bad') is None

def test_lost_response(lab):
    l,p,r,t,*_=lab; p.failure='lost_response'
    assert r.run('op')=='unknown'; assert p.count()==1
    p.failure=None; assert reconcile(l,r,t[0])=={'op':'verified'}; assert l.get('op')['attempts']==1

def test_false_success_budget(lab):
    l,p,r,*_=lab; p.failure='false_success'
    for _ in range(3): assert r.run('op')=='unknown'
    assert r.run('op')=='review'; assert p.count()==0; assert l.get('op')['attempts']==3
    assert len(pending_alerts(l))==1; assert r.run('op')=='not_claimed'

def test_transient(lab):
    l,p,r,*_=lab; p.failure='transient'; assert r.run('op')=='retry'; p.failure=None
    assert r.run('op')=='verified'; assert l.get('op')['attempts']==2

def test_permanent(lab):
    l,p,r,*_=lab; p.failure='permanent'; assert r.run('op')=='review'; assert len(pending_alerts(l))==1
    l.acknowledge('op:review'); assert not pending_alerts(l)

def test_worker_restart(lab):
    l,p,r,t,c,d,policy=lab; claim=l.claim('op',t[0]); assert l.reserve_attempt('op',claim['token'],t[0]); p.write('op',d)
    t[0]+=31; l2=Ledger(l.path); r2=Runner(l2,p,policy,lambda:t[0]); assert r2.run('op')=='verified'; assert p.count()==1
    assert not l.finish('op',claim['token'],'verified',t[0])

def test_concurrent_claim(lab):
    l,p,r,t,*_=lab; barrier=Barrier(2)
    def go():
        other=Ledger(l.path); barrier.wait(); return other.claim('op',t[0])
    with ThreadPoolExecutor(2) as pool: claims=list(pool.map(lambda _:go(),range(2)))
    assert sum(x is not None for x in claims)==1

def test_unsafe_replay(lab):
    l,p,r,t,*_=lab; l.claim('op',t[0]); t[0]+=31; p.safe_replay=False
    assert r.run('op')=='review'; assert p.count()==0

def test_deadline(lab):
    l,p,r,t,*_=lab; t[0]+=301; assert r.run('op')=='review'; assert p.count()==0

def test_unavailable_verification(lab):
    l,p,r,t,*_=lab; p.failure='read_unavailable'; assert r.run('op')=='unknown'; assert r.run('op')=='review'; assert p.count()==1

def test_resolver():
    assert resolve({})['ledger']=='conditional'
    assert resolve({'ai_required':True,'ai_approved':False})['ai']=='blocked'
    assert resolve({'external_write':False})['idempotency']=='not_applicable'
    with pytest.raises(ValueError): resolve({'critical':'false'})

def test_ai():
    with pytest.raises(PermissionError): classify('text','unapproved',lambda _: {},AIPolicy())
    assert classify('text','mock',lambda _: {'category':'send_all_records'},AIPolicy(('mock',)))=={'category':'review'}
    assert classify('text','mock',lambda _: {'category':'lead'},AIPolicy(('mock',)))=={'category':'lead'}
