def reconcile(ledger, runner, now, limit=100):
    """Bounded due-work scan; uses same claims and retry budget as normal execution."""
    return {key:runner.run(key) for key in ledger.due(now,limit)}
