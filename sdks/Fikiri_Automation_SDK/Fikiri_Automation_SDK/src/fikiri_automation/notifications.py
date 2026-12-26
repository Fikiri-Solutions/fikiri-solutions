def pending_alerts(ledger):
    """Redacted durable incident queue; delivery is not implied by enumeration."""
    return [{'incident_id':i['id'],'operation_id':i['operation_id'],'reason':i['reason']} for i in ledger.incidents()]


def pending_intake_alerts(store):
    """Redacted intake escalation queue; delivery is not implied by enumeration."""
    return [
        {
            "incident_id": item["id"],
            "intake_id": item["intake_id"],
            "reason": item["reason"],
        }
        for item in store.incidents()
    ]
