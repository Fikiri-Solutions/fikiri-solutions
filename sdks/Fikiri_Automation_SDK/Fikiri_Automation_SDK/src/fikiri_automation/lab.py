import tempfile
from pathlib import Path
from fikiri_automation.execution import Ledger
from fikiri_automation.integrations import SyntheticProvider
from fikiri_automation.validation import Contract
from fikiri_automation.recovery import Policy
from fikiri_automation.workflow import Runner
from fikiri_automation.watchdog import reconcile
from fikiri_automation.ai import classify,AIPolicy

def main():
    with tempfile.TemporaryDirectory() as d:
        ledger=Ledger(Path(d)/'ledger.db'); provider=SyntheticProvider(Path(d)/'remote.db'); policy=Policy()
        runner=Runner(ledger,provider,policy)
        for kind in ('lead','reminder'):
            ledger.accept(kind+'-1',Contract(kind),{'record_id':'synthetic-1','category':kind},policy)
            provider.failure='lost_response' if kind=='lead' else None
            print(kind,runner.run(kind+'-1'))
            provider.failure=None
        import time
        print('watchdog',reconcile(ledger,runner,time.time()))
        print('classification',classify('synthetic inquiry','mock',lambda _: {'category':'lead'},AIPolicy(('mock',))))
        assert provider.count()==2
if __name__=='__main__': main()
