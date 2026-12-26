"""Deterministic lead qualification. No LLM."""


def main(lead=None):
    if not isinstance(lead, dict) or not lead.get("email"):
        return {
            "ok": False,
            "status": "rejected",
            "reason": "validated_lead_required",
            "log": {"step": "qualify_lead", "ok": False},
        }

    service = lead.get("requested_service")
    if isinstance(service, str) and service.strip():
        status = "qualified"
        reason = "requested_service_present"
    else:
        status = "needs_review"
        reason = "requested_service_missing"

    return {
        "ok": True,
        "status": status,
        "reason": reason,
        "log": {
            "step": "qualify_lead",
            "ok": True,
            "status": status,
            "email": lead.get("email"),
        },
    }
