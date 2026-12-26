# Interactive intake candidate evidence — 2026-12-25

Package version remains `0.2.0`. This file does not replace prior release archives.

## Commands

```bash
cd sdks/Fikiri_Automation_SDK/Fikiri_Automation_SDK
python3 -m pytest -q
python3 -m pytest ../../../../tests/test_lead_management_intake.py -q
```

## Baseline

Before this candidate hardening: `36 passed`.

## Result

- Automation SDK: `python3 -m pytest -q` → `49 passed`
- Lead-intake baseline: `python3 -m pytest tests/test_lead_management_intake.py -q` → `3 passed`
- Concurrent reply test repeated 15 times with 0 failures
- Build SDK: `python3 -m unittest discover -s tests -v` → `6 passed`

## Not tested / blocked

- Production PostgreSQL persistence
- Application authentication and tenant isolation
- Live Windmill workers
- Live SMS, email, or voice
- Cross-SDK runtime outbox
- Production activation
