def pending_alerts(ledger):
    """Redacted durable incident queue; delivery is not implied by enumeration."""
    return [{'incident_id':i['id'],'operation_id':i['operation_id'],'reason':i['reason']} for i in ledger.incidents()]
