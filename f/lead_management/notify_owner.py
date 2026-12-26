"""Owner notification stub. External messages stay disabled."""


def main(lead=None, qualification_status=None):
    email = lead.get("email") if isinstance(lead, dict) else None
    return {
        "ok": True,
        "sent": False,
        "channel": None,
        "reason": "external_messages_disabled",
        "qualification_status": qualification_status,
        "log": {
            "step": "notify_owner",
            "ok": True,
            "sent": False,
            "email": email,
        },
    }
