"""Acknowledgment stub. External messages stay disabled."""


def main(lead=None):
    email = lead.get("email") if isinstance(lead, dict) else None
    return {
        "ok": True,
        "sent": False,
        "channel": None,
        "reason": "external_messages_disabled",
        "log": {
            "step": "send_acknowledgment",
            "ok": True,
            "sent": False,
            "email": email,
        },
    }
