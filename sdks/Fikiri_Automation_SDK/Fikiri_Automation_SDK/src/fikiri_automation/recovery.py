from dataclasses import dataclass
from random import uniform

class Transient(Exception): pass
class Ambiguous(Exception): pass
class Permanent(Exception): pass

@dataclass(frozen=True)
class Policy:
    max_attempts: int = 3
    base_delay: float = 1
    max_delay: float = 60
    deadline_seconds: float = 300
    def __post_init__(self):
        if type(self.max_attempts) is not int or not 1 <= self.max_attempts <= 10:
            raise ValueError("invalid attempts")
        if not 0 <= self.base_delay <= self.max_delay <= 3600 or not 0 < self.deadline_seconds <= 86400:
            raise ValueError("invalid delay/deadline")
    def delay(self, attempt):
        return uniform(0, min(self.max_delay, self.base_delay * 2 ** max(0, attempt-1)))
