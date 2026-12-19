"""SQLite reference ledger. Each instance belongs to one isolated test tenant.
No network calls inside transactions. Stale workers cannot finalize local state.
A remote write requires provider-enforced stable idempotency; never infer it from leases.
"""
import sqlite3, json, time, uuid
from contextlib import contextmanager
from .validation import identifier, digest

class Conflict(Exception): pass
class Ledger:
    def __init__(self, path):
        self.path = str(path)
        with self.tx() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS operations (
              id TEXT PRIMARY KEY, kind TEXT NOT NULL, version TEXT NOT NULL,
              payload TEXT NOT NULL, digest TEXT NOT NULL, status TEXT NOT NULL,
              attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL,
              deadline REAL NOT NULL, due REAL NOT NULL, lease REAL,
              token TEXT, reason TEXT, evidence TEXT)""")
            c.execute("CREATE INDEX IF NOT EXISTS pending ON operations(status,due)")
            c.execute("CREATE TABLE IF NOT EXISTS incidents (id TEXT PRIMARY KEY, operation_id TEXT NOT NULL, reason TEXT NOT NULL, acknowledged INTEGER NOT NULL DEFAULT 0)")
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.path, timeout=5, isolation_level=None)
        c.row_factory=sqlite3.Row
        try:
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.commit()
        except BaseException:
            c.rollback(); raise
        finally: c.close()
    def accept(self, key, contract, payload, policy, now=None):
        now=time.time() if now is None else now
        identifier(key); payload=contract.validate(payload)
        h=digest(payload)
        with self.tx() as c:
            old=c.execute("SELECT * FROM operations WHERE id=?",(key,)).fetchone()
            if old:
                if (old['kind'],old['version'],old['digest']) != (contract.operation,contract.version,h): raise Conflict("same identity, different intent")
                return False
            c.execute("INSERT INTO operations(id,kind,version,payload,digest,status,max_attempts,deadline,due) VALUES(?,?,?,?,?,'received',?,?,?)",(key,contract.operation,contract.version,json.dumps(payload),h,policy.max_attempts,now+policy.deadline_seconds,now))
            return True
    def get(self,key):
        with self.tx() as c:
            r=c.execute("SELECT * FROM operations WHERE id=?",(key,)).fetchone(); return dict(r) if r else None
    def claim(self,key,now,lease_seconds=30):
        if lease_seconds <= 0: raise ValueError("invalid lease")
        with self.tx() as c:
            r=c.execute("SELECT * FROM operations WHERE id=?",(key,)).fetchone()
            if not r or r['status'] in ('verified','review') or r['due']>now: return None
            if r['status']=='processing' and r['lease']>now: return None
            # Expired processing means a write may already have happened. Reconcile first.
            uncertain=r['status'] in ('processing','unknown')
            token=uuid.uuid4().hex
            c.execute("UPDATE operations SET status='processing',lease=?,token=? WHERE id=?",(now+lease_seconds,token,key))
            return dict(r)|{'token':token,'uncertain':uncertain}
    def reserve_attempt(self,key,token,now):
        with self.tx() as c:
            q=c.execute("UPDATE operations SET attempts=attempts+1 WHERE id=? AND token=? AND status='processing' AND lease>? AND deadline>? AND attempts<max_attempts",(key,token,now,now))
            return q.rowcount==1
    def finish(self,key,token,status,now,reason=None,due=None,evidence=None):
        if status not in ('verified','retry','unknown','review'): raise ValueError("invalid state")
        with self.tx() as c:
            q=c.execute("UPDATE operations SET status=?,reason=?,due=?,evidence=?,token=NULL,lease=NULL WHERE id=? AND token=? AND status='processing' AND lease>?",(status,reason,now if due is None else due,evidence,key,token,now))
            if q.rowcount!=1: return False
            if status=='review':
                c.execute("INSERT OR IGNORE INTO incidents(id,operation_id,reason) VALUES(?,?,?)",(key+':review',key,reason or 'review_required'))
            return True
    def due(self,now,limit=100):
        if not 1<=limit<=1000: raise ValueError("invalid batch")
        with self.tx() as c:
            return [r[0] for r in c.execute("SELECT id FROM operations WHERE ((status IN ('received','retry','unknown') AND due<=?) OR (status='processing' AND lease<=?)) ORDER BY due,id LIMIT ?",(now,now,limit))]
    def incidents(self):
        with self.tx() as c: return [dict(r) for r in c.execute("SELECT * FROM incidents WHERE acknowledged=0 ORDER BY id")]
    def acknowledge(self,incident):
        with self.tx() as c: c.execute("UPDATE incidents SET acknowledged=1 WHERE id=?",(incident,))
