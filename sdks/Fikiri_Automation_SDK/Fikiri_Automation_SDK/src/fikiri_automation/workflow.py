"""One step reference orchestration; Windmill remains the production runtime."""
import json,time
from .validation import Contract, digest
from .recovery import Transient, Ambiguous, Permanent
from .execution import Conflict

class Runner:
    def __init__(self,ledger,provider,policy,clock=time.time):
        self.ledger=ledger;self.provider=provider;self.policy=policy;self.clock=clock
    def run(self,key):
        r=self.ledger.claim(key,self.clock())
        if not r: return 'not_claimed'
        token=r['token']; p=json.loads(r['payload']); contract=Contract(r['kind'])
        def finish(state,reason=None,delay=0,evidence=None):
            now=self.clock()
            return state if self.ledger.finish(key,token,state,now,reason,now+delay,evidence) else 'lease_lost'
        if r['version']!=contract.version: return finish('review','contract_version_mismatch')
        # Even with exhausted write budget, reconcile ambiguous prior effects first.
        if r['uncertain']:
            try: observed=self.provider.read(key)
            except Exception: return finish('review','reconciliation_unavailable')
            if contract.verify(p,observed): return finish('verified',evidence=digest(observed))
            if observed is not None: return finish('review','conflicting_remote_state')
            if not self.provider.safe_replay: return finish('review','unsafe_ambiguous_write')
        if not self.ledger.reserve_attempt(key,token,self.clock()): return finish('review','budget_exhausted')
        attempt=r['attempts']+1
        try:
            self.provider.write(key,p)
        except Transient:
            # Adapter must classify only proven non-commit failures as transient.
            if attempt>=r['max_attempts']: return finish('review','retry_exhausted')
            return finish('retry','transient',self.policy.delay(attempt))
        except (Permanent,Conflict): return finish('review','permanent_or_conflict')
        except Exception: # Unknown write outcome, including timeouts.
            return finish('unknown','write_outcome_unknown')
        try: observed=self.provider.read(key)
        except Exception: return finish('unknown','verification_unavailable')
        if contract.verify(p,observed): return finish('verified',evidence=digest(observed))
        if observed is not None: return finish('review','postcondition_mismatch')
        return finish('unknown','postcondition_unconfirmed')
