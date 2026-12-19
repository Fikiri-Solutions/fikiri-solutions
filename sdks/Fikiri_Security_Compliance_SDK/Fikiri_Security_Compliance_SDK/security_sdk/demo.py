import json
from datetime import datetime, timezone
from hashlib import sha256
from .core import Scope, Evidence, assess

def demo():
    now=datetime(2026,12,14,12,tzinfo=timezone.utc)
    scope=Scope('demo-tenant','demo-system','synthetic',sha256(b'demo-build').hexdigest())
    blob=b'synthetic authorization fixture, not a real assessment'
    key=sha256(blob).hexdigest()
    evidence=[Evidence('e1',scope,'IAM-002','test','pass',now,key)]
    return assess(scope,{'accounts':True,'multi_tenant':True,'payments':False,'ai':True},evidence,{key:blob},now)

if __name__=='__main__': print(json.dumps(demo(),indent=2))
