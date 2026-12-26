"""Validate and normalize one synthetic lead. No network, LLM, or secrets."""

import re

MAX_FIELD_LEN = 320
MAX_EMAIL_LEN = 254
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_WS_RE = re.compile(r"\s+")


def _collapse_ws(value):
    return _WS_RE.sub(" ", (value or "").strip())


def _normalize_email(raw):
    if raw is None:
        return None, "missing_email"
    if not isinstance(raw, str):
        return None, "invalid_email_type"
    email = raw.strip().lower()
    if not email:
        return None, "missing_email"
    if len(email) > MAX_EMAIL_LEN:
        return None, "email_too_long"
    if not _EMAIL_RE.match(email):
        return None, "malformed_email"
    return email, None


def _normalize_name(raw):
    if raw is None:
        return None, "missing_name"
    if not isinstance(raw, str):
        return None, "invalid_name_type"
    name = _collapse_ws(raw)
    if not name:
        return None, "missing_name"
    if len(name) > MAX_FIELD_LEN:
        return None, "name_too_long"
    return name, None


def _optional_field(raw, field_name):
    if raw is None or raw == "":
        return None, None
    if not isinstance(raw, str):
        return None, "invalid_%s_type" % field_name
    value = _collapse_ws(raw)
    if not value:
        return None, None
    if len(value) > MAX_FIELD_LEN:
        return None, "%s_too_long" % field_name
    return value, None


def main(lead=None):
    errors = []
    if not isinstance(lead, dict):
        return {
            "ok": False,
            "lead": None,
            "errors": ["lead_must_be_an_object"],
            "log": {"step": "validate_lead", "ok": False},
        }

    email, email_err = _normalize_email(lead.get("email"))
    if email_err:
        errors.append(email_err)
    name, name_err = _normalize_name(lead.get("name"))
    if name_err:
        errors.append(name_err)
    company, company_err = _optional_field(lead.get("company"), "company")
    if company_err:
        errors.append(company_err)
    phone, phone_err = _optional_field(lead.get("phone"), "phone")
    if phone_err:
        errors.append(phone_err)
    service, service_err = _optional_field(
        lead.get("requested_service"), "requested_service"
    )
    if service_err:
        errors.append(service_err)

    if errors:
        return {
            "ok": False,
            "lead": None,
            "errors": errors,
            "log": {"step": "validate_lead", "ok": False, "errors": errors},
        }

    normalized = {"email": email, "name": name}
    if company is not None:
        normalized["company"] = company
    if phone is not None:
        normalized["phone"] = phone
    if service is not None:
        normalized["requested_service"] = service
    return {
        "ok": True,
        "lead": normalized,
        "errors": [],
        "log": {"step": "validate_lead", "ok": True, "email": email},
    }
