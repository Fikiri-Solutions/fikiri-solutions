def reconcile(ledger, runner, now, limit=100):
    """Bounded due-work scan; uses same claims and retry budget as normal execution."""
    return {key:runner.run(key) for key in ledger.due(now,limit)}


def scan_intake_requests(store, now, limit=100):
    """Identify overdue information requests. Reminders are recorded; nothing is sent."""
    from .intake_recovery import scan_intake_requests as scan
    return scan(store, now, limit)
