"""Shared information-recovery workflow. Distinct from technical retry/recovery.

AI may not add required fields. Prompts are generated and recorded; delivery stays disabled.
"""
import json
import re
from pathlib import Path

from .intake_store import new_request_id, now_or

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")
_NAME_LEAD_RE = re.compile(r"^([A-Z][a-z]+)\b")
_WS_RE = re.compile(r"\s+")
_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
CORRELATION_REJECTIONS = frozenset(
    {
        "invalid_pending_request_id",
        "unknown_pending_request_id",
        "client_mismatch",
        "correlation_mismatch",
        "intake_mismatch",
        "unknown_intake_id",
        "missing_pending_request_id",
    }
)

PROFILE_DIR = Path(__file__).resolve().parents[2] / "examples" / "intake_profiles"
BUSINESS_DIR = PROFILE_DIR / "businesses"


def load_profile(profile_id, profiles=None):
    if profiles and profile_id in profiles:
        profile = dict(profiles[profile_id])
    else:
        path = PROFILE_DIR / ("%s.json" % profile_id)
        if not path.is_file():
            raise ValueError("unknown intake profile")
        profile = json.loads(path.read_text())
    return _validate_profile(profile, profile_id)


def load_business_profile(business_id, profiles=None):
    if profiles and business_id in profiles:
        overlay = dict(profiles[business_id])
    else:
        path = BUSINESS_DIR / ("%s.json" % business_id)
        if not path.is_file():
            raise ValueError("unknown business intake profile")
        overlay = json.loads(path.read_text())
    if overlay.get("id") != business_id:
        raise ValueError("business profile id mismatch")
    if overlay.get("approved") is not True:
        raise ValueError("intake profile is not approved")
    industry_id = overlay.get("industry_id")
    if not isinstance(industry_id, str) or not industry_id:
        raise ValueError("business profile industry_id missing")
    base = load_profile(industry_id, profiles)
    merged = dict(base)
    for key, value in overlay.items():
        if key in ("id", "kind", "industry_id"):
            continue
        if key == "field_labels" and isinstance(value, dict):
            labels = dict(base.get("field_labels") or {})
            labels.update(value)
            merged[key] = labels
            continue
        merged[key] = value
    merged["id"] = business_id
    merged["kind"] = "business"
    merged["industry_id"] = industry_id
    merged["business_id"] = business_id
    return _validate_profile(merged, business_id)


def resolve_profile(event, profiles=None):
    business_id = event.get("business_id")
    if business_id:
        return load_business_profile(business_id, profiles)
    if event.get("profile_id"):
        return load_profile(event.get("profile_id"), profiles)
    if event.get("industry_id"):
        return load_profile(event.get("industry_id"), profiles)
    raise ValueError("profile_id, industry_id, or business_id required")


def _validate_profile(profile, expected_id):
    if profile.get("id") != expected_id:
        raise ValueError("profile id mismatch")
    if profile.get("approved") is not True:
        raise ValueError("intake profile is not approved")
    required = profile.get("required_fields")
    if not isinstance(required, list) or not required:
        raise ValueError("profile required_fields missing")
    if any(not isinstance(field, str) or not field for field in required):
        raise ValueError("invalid required field")
    version = profile.get("version", 1)
    if type(version) is not int or version < 1:
        raise ValueError("invalid profile version")
    profile["version"] = version
    return profile


def identify_gaps(profile, collected):
    missing = []
    invalid = []
    for field in profile["required_fields"]:
        value = collected.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(field)
            continue
        error = _field_error(profile, field, value)
        if error:
            invalid.append(field)
    return missing, invalid


def extract_updates(profile, event, collected):
    updates = {}
    fields = event.get("fields") if isinstance(event.get("fields"), dict) else {}
    updates.update(fields)
    text = event.get("text") if isinstance(event.get("text"), str) else ""
    updates.update(_apply_extractors(profile, text, collected, updates))
    if "contact_method" in (profile.get("channel_provides") or []) and event.get("contact_key"):
        updates.setdefault("contact_method", event.get("contact_key"))
    return updates


def build_prompt(profile, collected, missing, invalid):
    needed = list(dict.fromkeys(list(missing) + list(invalid)))
    if not needed:
        return None
    if invalid and not missing:
        labels = profile.get("field_labels") or {}
        named = [labels.get(field, field.replace("_", " ")) for field in invalid]
        template = profile.get("correction_prompt") or (
            "Thanks for reaching out. Could you please send a corrected %s?"
        )
        if "%s" in template:
            return template % _join(named)
        return _fill(template, collected)
    staged = _stage_prompt(profile, collected, needed)
    if staged:
        return staged
    prompts = profile.get("prompts") if isinstance(profile.get("prompts"), dict) else {}
    if len(needed) == 1 and needed[0] in prompts:
        return _fill(prompts[needed[0]], collected)
    labels = profile.get("field_labels") or {}
    named = [labels.get(field, field.replace("_", " ")) for field in needed]
    if invalid and not missing:
        joined = _join(named)
        return "Thanks for reaching out. Could you please send a corrected %s?" % joined
    if profile.get("tone") == "friendly":
        return "Thanks for reaching out! Could you please share your %s?" % _join(named)
    return "Thanks for reaching out. Could you please share your %s?" % _join(named)


def handle_event(store, event, now=None, profiles=None):
    now = now_or(now)
    event_id = event.get("event_id")
    if not isinstance(event_id, str) or not event_id:
        raise ValueError("event_id required")
    client_id = _client_id(event.get("client_id"))
    profile = resolve_profile(event, profiles)
    channel = event.get("channel")
    contact_key = event.get("contact_key")
    if not isinstance(channel, str) or not channel:
        raise ValueError("channel required")
    if not isinstance(contact_key, str) or not contact_key:
        raise ValueError("contact_key required")

    with store.tx() as c:
        prior = store.get_event(event_id, c, client_id)
        if prior:
            return _duplicate_result(store, c, prior, profile)
        result = _handle_locked(store, c, event, profile, client_id, channel, contact_key, now)
        # A misrouted event is not processed; saving it would turn the corrected retry into a duplicate.
        if result.get("reason") not in CORRELATION_REJECTIONS:
            store.save_event(
                event_id, result.get("intake_id") or "none", result, now, c, client_id
            )
        return result


def scan_intake_requests(store, now=None, limit=100):
    """Record due reminders and expire incomplete intakes. Does not send messages."""
    now = now_or(now)
    outcomes = {}
    for intake in store.due_needs_info(now, limit):
        if now >= intake["expires_at"]:
            store.update(
                intake["id"],
                "escalated",
                intake["collected"],
                intake["asked"],
                now,
                pending_request_id=None,
            )
            store.add_incident(intake["id"], "intake_expired")
            outcomes[intake["id"]] = "escalated"
            continue
        if now >= intake["reminder_due"] and not intake["reminder_recorded"]:
            store.update(
                intake["id"],
                "needs_info",
                intake["collected"],
                intake["asked"],
                now,
                reminder_recorded=True,
                pending_request_id=intake.get("pending_request_id"),
            )
            outcomes[intake["id"]] = {
                "status": "needs_info",
                "reminder_recorded": True,
                "prompt_sent": False,
            }
    return outcomes


def _handle_locked(store, c, event, profile, client_id, channel, contact_key, now):
    intake, reject = _correlate(store, c, event, client_id, channel, contact_key, now)
    if reject:
        return reject

    if intake and intake["status"] != "needs_info":
        return _result(
            intake,
            prompt=None,
            next_action=profile.get("next_action_when_complete"),
            accepted=False,
            reason="intake_not_open",
        )

    if intake and intake.get("profile_version") != profile["version"]:
        updated = store.update(
            intake["id"],
            "review_required",
            intake["collected"],
            intake["asked"],
            now,
            pending_request_id=None,
            expected_version=intake["record_version"],
            c=c,
        )
        store.add_incident(intake["id"], "profile_version_changed", c)
        return _result(
            updated or intake,
            accepted=False,
            reason="profile_version_changed",
            next_action="review_required",
        )

    if intake and now >= intake["expires_at"]:
        updated = store.update(
            intake["id"],
            "escalated",
            intake["collected"],
            intake["asked"],
            now,
            pending_request_id=None,
            expected_version=intake["record_version"],
            c=c,
        )
        store.add_incident(intake["id"], "intake_expired", c)
        return _result(
            updated or intake,
            accepted=False,
            reason="intake_expired",
            next_action="review_required",
        )

    collected = dict(intake["collected"]) if intake else {}
    asked = list(intake["asked"]) if intake else []
    updates = extract_updates(profile, event, collected)
    collected, conflict = _apply_updates(profile, collected, updates)
    if conflict:
        if intake is None:
            intake = store.create(
                profile["id"],
                channel,
                contact_key,
                collected,
                asked,
                now,
                now + float(profile.get("ttl_seconds") or 86400),
                now + float(profile.get("reminder_after_seconds") or 3600),
                client_id=client_id,
                profile_version=profile["version"],
                status="review_required",
                c=c,
            )
        else:
            intake = store.update(
                intake["id"],
                "review_required",
                collected,
                asked,
                now,
                pending_request_id=None,
                expected_version=intake["record_version"],
                c=c,
            ) or intake
        store.add_incident(intake["id"], "conflicting_update", c)
        return _result(
            intake,
            accepted=False,
            reason="conflicting_update",
            next_action="review_required",
        )

    missing, invalid = identify_gaps(profile, collected)
    if not missing and not invalid:
        status = "validated"
        prompt = None
        pending_request_id = None
    else:
        status = "needs_info"
        prompt = build_prompt(profile, collected, missing, invalid)
        asked = _remember_asked(asked, missing, invalid)
        pending_request_id = new_request_id()

    if intake is None:
        intake = store.create(
            profile["id"],
            channel,
            contact_key,
            collected,
            asked,
            now,
            now + float(profile.get("ttl_seconds") or 86400),
            now + float(profile.get("reminder_after_seconds") or 3600),
            client_id=client_id,
            profile_version=profile["version"],
            pending_request_id=pending_request_id,
            status=status,
            c=c,
        )
    else:
        intake = store.update(
            intake["id"],
            status,
            collected,
            asked,
            now,
            pending_request_id=pending_request_id,
            expected_version=intake["record_version"],
            c=c,
        )
        if intake is None:
            raise RuntimeError("intake version conflict")

    return _result(
        intake,
        prompt=prompt,
        missing=missing,
        invalid=invalid,
        next_action=profile.get("next_action_when_complete"),
    )


def _correlate(store, c, event, client_id, channel, contact_key, now):
    pending_request_id = event.get("pending_request_id")
    intake_id = event.get("intake_id")
    intake = None

    if pending_request_id:
        if not isinstance(pending_request_id, str) or not _ID_RE.match(pending_request_id):
            return None, _rejected("invalid_pending_request_id")
        intake = store.find_by_request(pending_request_id, c, client_id)
        if intake is None:
            return None, _rejected("unknown_pending_request_id")
        if intake["client_id"] != client_id:
            return None, _rejected("client_mismatch")
        if intake["channel"] != channel or intake["contact_key"] != contact_key:
            return None, _rejected("correlation_mismatch", intake)
        if intake_id and intake_id != intake["id"]:
            return None, _rejected("intake_mismatch", intake)
        return intake, None

    if intake_id:
        intake = store.get(intake_id, c)
        if intake is None:
            return None, _rejected("unknown_intake_id")
        if intake["client_id"] != client_id:
            return None, _rejected("client_mismatch")
        return None, _rejected("missing_pending_request_id", intake)

    open_intake = store.find_open(channel, contact_key, client_id, c)
    if open_intake is not None and now >= open_intake["expires_at"]:
        # Nothing else expires intakes on the API side; an expired one must not block the contact.
        if store.update(
            open_intake["id"],
            "escalated",
            open_intake["collected"],
            open_intake["asked"],
            now,
            pending_request_id=None,
            expected_version=open_intake["record_version"],
            c=c,
        ):
            store.add_incident(open_intake["id"], "intake_expired", c)
        return None, None
    if open_intake is not None:
        return None, _rejected("missing_pending_request_id", open_intake)
    return None, None


def _duplicate_result(store, c, prior, profile):
    intake_id = prior.get("intake_id")
    current = store.get(intake_id, c) if intake_id and intake_id != "none" else None
    if current is None:
        prior = dict(prior)
        prior["duplicate_event"] = True
        prior["prompt"] = None
        prior["accepted"] = False
        prior["reason"] = "duplicate_event"
        return prior
    missing, invalid = identify_gaps(profile, current["collected"])
    if current["status"] == "validated":
        next_action = profile.get("next_action_when_complete")
    elif current["status"] == "needs_info":
        next_action = "wait_for_reply"
    else:
        next_action = "review_required"
    return _result(
        current,
        prompt=None,
        missing=missing,
        invalid=invalid,
        duplicate_event=True,
        next_action=next_action,
        accepted=False,
        reason="duplicate_event",
    )


def _apply_updates(profile, collected, updates):
    allowed = set(profile["required_fields"]) | set(profile.get("channel_provides") or [])
    merged = dict(collected)
    for key, value in (updates or {}).items():
        if key not in allowed or value is None:
            continue
        if isinstance(value, str):
            value = _WS_RE.sub(" ", value.strip())
            if not value:
                continue
        current = merged.get(key)
        if current in (None, ""):
            merged[key] = value
            continue
        if str(current) != str(value):
            return merged, True
    return merged, False


def _field_error(profile, field, value):
    rules = profile.get("field_rules") if isinstance(profile.get("field_rules"), dict) else {}
    rule = rules.get(field) if isinstance(rules.get(field), dict) else {}
    kind = rule.get("type")
    if kind == "email" or (not kind and field == "email"):
        if not isinstance(value, str) or not _EMAIL_RE.match(value.strip().lower()):
            return "malformed_email"
    if kind == "year" or (not kind and field == "vehicle_year"):
        text = str(value)
        if not re.fullmatch(r"(?:19|20)\d{2}", text):
            return "invalid_year"
    return None


def _apply_extractors(profile, text, collected, already):
    found = {}
    blob = text or ""
    for rule in profile.get("extractors") or []:
        if not isinstance(rule, dict):
            continue
        kind = rule.get("type")
        if kind == "regex":
            field = rule.get("field")
            if not field or field in already or collected.get(field) or found.get(field):
                continue
            match = re.search(rule.get("pattern") or "", blob)
            if match:
                value = match.group(0).strip()
                if rule.get("normalize") == "lower":
                    value = value.lower()
                found[field] = value
        elif kind == "year":
            field = rule.get("field") or "vehicle_year"
            if field in already or collected.get(field) or found.get(field):
                continue
            match = _YEAR_RE.search(blob)
            if match:
                found[field] = match.group(1)
        elif kind == "tokens_after_year":
            year_field = rule.get("year_field") or "vehicle_year"
            year = found.get(year_field) or already.get(year_field) or collected.get(year_field)
            if not year:
                continue
            match = _YEAR_RE.search(blob)
            if not match:
                continue
            parts = [part for part in re.split(r"\s+", blob[match.end() :].strip(" .,")) if part]
            for index, field in enumerate(rule.get("token_fields") or []):
                if field in already or collected.get(field) or found.get(field):
                    continue
                if index >= len(parts):
                    break
                if index == len(rule.get("token_fields") or []) - 1:
                    found[field] = " ".join(parts[index:]).strip(" .,").title()
                else:
                    found[field] = parts[index].strip(" .,").title()
        elif kind == "leading_name":
            field = rule.get("field") or "name"
            if field in already or collected.get(field) or found.get(field):
                continue
            match = _NAME_LEAD_RE.match(blob.strip())
            skip = {item.lower() for item in (rule.get("skip") or [])}
            if match and match.group(1).lower() not in skip:
                found[field] = match.group(1)
        elif kind == "contains_map":
            field = rule.get("field")
            if not field or field in already or collected.get(field) or found.get(field):
                continue
            lowered = blob.lower()
            mapping = rule.get("map") if isinstance(rule.get("map"), dict) else {}
            for needle, value in mapping.items():
                if needle.lower() in lowered:
                    found[field] = value
                    break
    return found


def _stage_prompt(profile, collected, needed):
    needed_set = set(needed)
    for stage in profile.get("question_stages") or []:
        if not isinstance(stage, dict):
            continue
        trigger = set(stage.get("missing_any") or [])
        if not (needed_set & trigger):
            continue
        for variant in stage.get("prompts") or []:
            if not isinstance(variant, dict):
                continue
            missing_all = set(variant.get("missing_all") or [])
            missing_any = set(variant.get("missing_any") or [])
            if missing_all and not missing_all <= needed_set:
                continue
            if missing_any and not (needed_set & missing_any):
                continue
            if variant.get("text"):
                return _fill(variant["text"], collected)
        if stage.get("text"):
            return _fill(stage["text"], collected)
    return None


def _fill(template, collected):
    values = {"name": collected.get("name") or "there"}
    for key, value in (collected or {}).items():
        if isinstance(value, str) and value:
            values[key] = value
    try:
        return template.format(**values)
    except (KeyError, IndexError, ValueError):
        return template


def _remember_asked(asked, missing, invalid):
    remembered = list(asked)
    for field in list(missing) + list(invalid):
        if field not in remembered:
            remembered.append(field)
    return remembered


def _client_id(raw):
    if raw is None or raw == "":
        raise ValueError("client_id required")
    if not isinstance(raw, str) or not _ID_RE.match(raw):
        raise ValueError("invalid client_id")
    return raw


def _rejected(reason, intake=None):
    if intake is None:
        return {
            "intake_id": None,
            "status": "rejected",
            "complete": False,
            "collected": {},
            "missing": [],
            "invalid": [],
            "asked": [],
            "prompt": None,
            "prompt_sent": False,
            "pending_request_id": None,
            "record_version": None,
            "client_id": None,
            "reminder_recorded": False,
            "next_action": "review_required",
            "price_promised": False,
            "appointment_promised": False,
            "duplicate_event": False,
            "accepted": False,
            "reason": reason,
            "external_messages_sent": False,
        }
    return _result(intake, accepted=False, reason=reason, next_action="review_required")


def _result(
    intake,
    prompt=None,
    missing=None,
    invalid=None,
    duplicate_event=False,
    next_action=None,
    accepted=True,
    reason=None,
):
    collected = intake["collected"]
    complete = intake["status"] == "validated"
    return {
        "intake_id": intake["id"],
        "status": intake["status"],
        "complete": complete,
        "collected": collected,
        "missing": missing if missing is not None else [],
        "invalid": invalid if invalid is not None else [],
        "asked": intake["asked"],
        "prompt": prompt,
        "prompt_sent": False,
        "pending_request_id": intake.get("pending_request_id"),
        "record_version": intake.get("record_version"),
        "client_id": intake.get("client_id"),
        "reminder_recorded": intake["reminder_recorded"],
        "next_action": (
            next_action
            if complete or accepted is False
            else "wait_for_reply"
        ),
        "price_promised": False,
        "appointment_promised": False,
        "duplicate_event": duplicate_event,
        "accepted": accepted,
        "reason": reason,
        "external_messages_sent": False,
    }


def _label(field):
    return field.replace("_", " ")


def _join(items):
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return "%s and %s" % (items[0], items[1])
    return "%s, and %s" % (", ".join(items[:-1]), items[-1])
