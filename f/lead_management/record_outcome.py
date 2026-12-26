"""Assemble a synthetic execution log. No external writes."""


def main(
    validation=None,
    duplicate=None,
    crm=None,
    qualification=None,
    acknowledgment=None,
    owner_notification=None,
    followup=None,
):
    steps = [
        validation,
        duplicate,
        crm,
        qualification,
        acknowledgment,
        owner_notification,
        followup,
    ]
    logs = []
    for step in steps:
        if isinstance(step, dict) and isinstance(step.get("log"), dict):
            logs.append(step.get("log"))

    crm_ok = isinstance(crm, dict) and crm.get("ok") is True
    status = "completed" if crm_ok else "review"
    return {
        "ok": crm_ok,
        "status": status,
        "crm_action": crm.get("action") if isinstance(crm, dict) else None,
        "qualification_status": (
            qualification.get("status") if isinstance(qualification, dict) else None
        ),
        "external_messages_sent": False,
        "followup_scheduled": False,
        "logs": logs,
        "production_approved": False,
    }
