"""FS-QA-001 targeted lab regressions with independent expected remote state.
Real SQLite files, synthetic provider only. Not Windmill or tenant isolation evidence.
"""
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from pathlib import Path
import pytest
from fikiri_automation.execution import Ledger,Conflict
from fikiri_automation.integrations import SyntheticProvider
from fikiri_automation.validation import Contract
from fikiri_automation.recovery import Policy
from fikiri_automation.workflow import Runner

@pytest.fixture
def setup(tmp_path):
    l=Ledger(tmp_path/'local.db'); p=SyntheticProvider(tmp_path/'remote.db'); policy=Policy(base_delay=0,max_delay=0)
    return l,p,policy

def remote_rows(p):
    with sqlite3.connect(p.path) as c:
        return dict(c.execute('SELECT id,payload FROM remote').fetchall())

@pytest.mark.parametrize('bad',[None,'','x'*129,'a/b','space here',1])
def test_invalid_key_has_no_side_effect(setup,bad):
    l,p,policy=setup
    with pytest.raises(ValueError):l.accept(bad,Contract('lead'),{'record_id':'id','category':'lead'},policy,100)
    with sqlite3.connect(l.path) as c:assert c.execute('SELECT COUNT(*) FROM operations').fetchone()[0]==0
    assert remote_rows(p)=={}

@pytest.mark.parametrize('bad',[0,11,True,2.5])
def test_reject_invalid_attempt_budget(bad):
    with pytest.raises(ValueError):Policy(max_attempts=bad)

def test_concurrent_duplicate_submission_and_write(setup):
    l,p,policy=setup; data={'record_id':'r1','category':'lead'}; barrier=Barrier(8)
    def submit(_):
        local=Ledger(l.path); provider=SyntheticProvider(p.path); barrier.wait(timeout=10)
        accepted=local.accept('same',Contract('lead'),data,policy,100)
        status=Runner(local,provider,policy,lambda:100).run('same')
        return accepted,status
    with ThreadPoolExecutor(8) as ex: results=list(ex.map(submit,range(8)))
    assert sum(a for a,_ in results)==1
    assert sum(s=='verified' for _,s in results)==1
    assert all(s in ('verified','not_claimed') for _,s in results)
    assert remote_rows(p)=={'same':'{"category": "lead", "record_id": "r1"}'}
    assert l.get('same')['status']=='verified';assert l.get('same')['attempts']==1

def test_32_distinct_operations_authoritative_state(setup):
    l,p,policy=setup
    expected={f'op{i}':f'{{"category": "lead", "record_id": "r{i}"}}' for i in range(32)}
    for i in range(32):assert l.accept(f'op{i}',Contract('lead'),{'record_id':f'r{i}','category':'lead'},policy,100)
    def execute(key):
        return Runner(Ledger(l.path),SyntheticProvider(p.path),policy,lambda:100).run(key)
    with ThreadPoolExecutor(8) as ex:assert list(ex.map(execute,expected))==['verified']*32
    assert remote_rows(p)==expected
    with sqlite3.connect(l.path) as c:assert c.execute('SELECT status,attempts,COUNT(*) FROM operations GROUP BY status,attempts').fetchall()==[('verified',1,32)]

def test_expired_lease_cannot_reserve_or_finish(setup):
    l,p,policy=setup; data={'record_id':'r1','category':'lead'}
    l.accept('op',Contract('lead'),data,policy,100); old=l.claim('op',100,lease_seconds=5)
    assert not l.reserve_attempt('op',old['token'],105)
    assert not l.finish('op',old['token'],'verified',105,evidence='bogus')
    new=l.claim('op',105);assert new['uncertain'];assert new['token']!=old['token']
    assert not l.finish('op',old['token'],'verified',105)
    assert remote_rows(p)=={}

def test_conflicting_remote_state_never_overwritten(setup):
    l,p,policy=setup; l.accept('op',Contract('lead'),{'record_id':'r1','category':'lead'},policy,100)
    old=l.claim('op',100);assert l.reserve_attempt('op',old['token'],100)
    p.write('op',{'record_id':'other','category':'lead'})
    assert Runner(l,p,policy,lambda:131).run('op')=='review'
    assert remote_rows(p)=={'op':'{"category": "lead", "record_id": "other"}'}
    assert l.get('op')['reason']=='conflicting_remote_state';assert l.get('op')['attempts']==1
    assert len(l.incidents())==1

def test_policy_reachable():
    root=Path(__file__).resolve().parents[1]
    for name in ('AGENTS.md','README.md','docs/PRODUCTION_GATES.md','quality/ENGINEERING_VALIDATION_STANDARD.md'):
        assert 'quality/FIKIRI_TESTING_STANDARD.md' in (root/name).read_text()
    assert (root/'quality/REQUIREMENT_TEST_MATRIX.csv').is_file()
