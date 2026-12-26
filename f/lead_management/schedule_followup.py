"""Follow-up stub. Schedules stay disabled."""


def main(lead=None, qualification_status=None):
    email = lead.get("email") if isinstance(lead, dict) else None
    eligible = qualification_status == "qualified"
    return {
        "ok": True,
        "scheduled": False,
        "eligible": eligible,
        "reason": "schedules_disabled",
        "log": {
            "step": "schedule_followup",
            "ok": True,
            "scheduled": False,
            "eligible": eligible,
            "email": email,
        },
    }
