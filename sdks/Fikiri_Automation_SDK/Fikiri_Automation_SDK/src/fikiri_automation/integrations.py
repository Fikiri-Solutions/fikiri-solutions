"""Provider boundary and durable synthetic adapter. No real API calls."""
import sqlite3, json
from contextlib import closing
from typing import Protocol
from .recovery import Ambiguous, Transient, Permanent
from .execution import Conflict

class Provider(Protocol):
    safe_replay: bool
    def write(self,key,payload): ...
    def read(self,key): ...

class SyntheticProvider:
    safe_replay=True
    def __init__(self,path):
        self.path=str(path); self.failure=None
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute("CREATE TABLE IF NOT EXISTS remote (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    def write(self,key,payload):
        if self.failure=='transient': raise Transient()
        if self.failure=='permanent': raise Permanent()
        if self.failure=='false_success': return
        data=json.dumps(payload,sort_keys=True)
        with closing(sqlite3.connect(self.path,timeout=5)) as c, c:
            c.execute("INSERT OR IGNORE INTO remote VALUES(?,?)",(key,data))
            if c.execute("SELECT payload FROM remote WHERE id=?",(key,)).fetchone()[0]!=data: raise Conflict("intent mismatch")
        if self.failure=='lost_response': raise Ambiguous()
    def read(self,key):
        if self.failure=='read_unavailable': raise Transient()
        with closing(sqlite3.connect(self.path)) as c:
            r=c.execute("SELECT payload FROM remote WHERE id=?",(key,)).fetchone()
            return json.loads(r[0]) if r else None
    def count(self):
        with closing(sqlite3.connect(self.path)) as c: return c.execute("SELECT COUNT(*) FROM remote").fetchone()[0]
