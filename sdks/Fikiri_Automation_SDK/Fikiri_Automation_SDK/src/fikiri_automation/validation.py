"""Strict contracts for the synthetic reference workflows; no real PII."""
import re
from dataclasses import dataclass
from hashlib import sha256
import json

def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value):
        raise ValueError("invalid opaque identifier")
    return value

@dataclass(frozen=True)
class Contract:
    operation: str
    version: str = "1"
    def validate(self, payload):
        if not isinstance(payload, dict) or set(payload) != {"record_id", "category"}:
            raise ValueError("unexpected payload shape")
        identifier(payload["record_id"])
        if payload["category"] not in ("lead", "reminder") or payload["category"] != self.operation:
            raise ValueError("invalid category")
        return dict(payload)
    def verify(self, expected, observed):
        return isinstance(observed, dict) and observed == expected

def digest(payload):
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
