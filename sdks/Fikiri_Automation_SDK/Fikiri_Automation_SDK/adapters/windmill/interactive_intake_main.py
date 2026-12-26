"""Offline Windmill reference for durable interactive intake.

Loads prior synthetic state, applies one event, and returns. It does not keep a
worker running while waiting for a reply, send messages, or resume via capability
URLs. The laboratory clock and store path are trusted in-process arguments, not
Windmill flow inputs. Not a verified Windmill deployment.
"""
from pathlib import Path


def main(event, store_path):
    from fikiri_automation.intake_recovery import handle_event
    from fikiri_automation.intake_store import IntakeStore

    store = IntakeStore(Path(store_path))
    result = handle_event(store, event)
    result["production_approved"] = False
    result["windmill_resume_url_exposed"] = False
    return result
