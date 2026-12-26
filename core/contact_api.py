"""
Contact API - Public form submissions to info@fikirisolutions.com
UTF-8, strict text limits to keep cost and abuse low.

Consultation intake: POST /api/intake delegates to ``core.consultation_intake_service`` (CRM + email + backup row).
"""

import html
import json
import logging
import os
import re

from flask import Blueprint, jsonify, request

from core.consultation_intake_service import (
    parse_intake_body,
    process_public_intake,
)
from core.consultation_intake_service import validate_email as validate_intake_email
from core.database_optimization import db_optimizer
from core.email_branding import wrap_html_email_body
from core.rate_limiter import check_public_intake_rate_limit
from core.request_correlation import get_or_create_correlation_id

logger = logging.getLogger(__name__)

# Limits (chars) - feasible to avoid large payloads/cost
CONTACT_LIMITS = {
    "name": 200,
    "email": 254,
    "phone": 50,
    "company": 200,
    "subject": 200,
    "message": 3000,
}

CONTACT_TO_EMAIL = os.getenv("CONTACT_TO_EMAIL", "info@fikirisolutions.com")
CONTACT_FROM_EMAIL = os.getenv("FROM_EMAIL", "noreply@fikirisolutions.com")

contact_bp = Blueprint("contact", __name__, url_prefix="/api")


def _send_contact_email(to_email: str, subject: str, body_utf8: str) -> bool:
    """Send email via SendGrid or SMTP. Body must be UTF-8."""
    if not to_email or "@" not in to_email:
        return False
    try:
        if os.getenv("SENDGRID_API_KEY"):
            return _send_via_sendgrid(to_email, subject, body_utf8)
        # SMTP_HOST is accepted as an alias for SMTP_SERVER (common in prod env files).
        if os.getenv("SMTP_SERVER") or os.getenv("SMTP_HOST"):
            return _send_via_smtp(to_email, subject, body_utf8)
        logger.info(
            "Contact form: no mail provider configured, would send to %s", to_email
        )
        return False
    except Exception as e:
        logger.exception("Contact email send failed: %s", e)
        return False


def _send_via_sendgrid(to_email: str, subject: str, body: str) -> bool:
    try:
        import sendgrid
        from sendgrid.helpers.mail import Mail

        sg = sendgrid.SendGridAPIClient(api_key=os.getenv("SENDGRID_API_KEY"))
        mail = Mail(
            from_email=CONTACT_FROM_EMAIL,
            to_emails=to_email,
            subject=subject,
            html_content=body,
        )
        sg.send(mail)
        logger.info("Contact email sent via SendGrid to %s", to_email)
        return True
    except Exception as e:
        logger.error("SendGrid contact email failed: %s", e)
        return False


def _send_via_smtp(to_email: str, subject: str, body: str) -> bool:
    try:
        import smtplib
        from email.mime.text import MIMEText

        msg = MIMEText(body, "html", "utf-8")
        msg["Subject"] = subject
        msg["From"] = CONTACT_FROM_EMAIL
        msg["To"] = to_email
        smtp_server = os.getenv("SMTP_SERVER") or os.getenv("SMTP_HOST")
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        smtp_user = os.getenv("SMTP_USERNAME")
        smtp_pass = os.getenv("SMTP_PASSWORD")
        with smtplib.SMTP(smtp_server, smtp_port, timeout=10) as s:
            if smtp_user and smtp_pass:
                s.starttls()
                s.login(smtp_user, smtp_pass)
            s.sendmail(CONTACT_FROM_EMAIL, [to_email], msg.as_string())
        logger.info("Contact email sent via SMTP to %s", to_email)
        return True
    except Exception as e:
        logger.error("SMTP contact email failed: %s", e)
        return False


def _truncate(s: str, max_len: int) -> str:
    if s is None:
        return ""
    return (s.strip() or "")[:max_len]


def _validate_email(email: str) -> bool:
    if not email or len(email) > CONTACT_LIMITS["email"]:
        return False
    return bool(re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", email))


@contact_bp.route("/contact", methods=["POST"])
def submit_contact():
    """
    Accept contact form: name, email, phone (optional), company (optional), subject (optional), message.
    UTF-8. Strict character limits. Sends to CONTACT_TO_EMAIL (default info@fikirisolutions.com).
    """
    if request.content_type and "application/json" in request.content_type:
        data = request.get_json(silent=True) or {}
    else:
        data = request.form or {}

    # Honeypot: real users never see or fill these fields. Return a normal success
    # response without sending or persisting so bots cannot tune against rejections.
    if any(
        str(data.get(field) or "").strip()
        for field in ("leave_blank", "website", "url", "honeypot")
    ):
        logger.info("Contact form submission ignored: honeypot field was filled")
        return (
            jsonify(
                {"success": True, "message": "Thank you. We will get back to you soon."}
            ),
            200,
        )

    # Shares the per-IP public form allowance with /api/intake.
    rl = check_public_intake_rate_limit(request.remote_addr or "")
    if not rl.allowed:
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Too many submissions. Please try again later.",
                    "error_code": "RATE_LIMIT_EXCEEDED",
                    "retry_after": rl.retry_after,
                }
            ),
            429,
        )

    name = _truncate(data.get("name") or "", CONTACT_LIMITS["name"])
    email = _truncate(data.get("email") or "", CONTACT_LIMITS["email"])
    phone = _truncate(data.get("phone") or "", CONTACT_LIMITS["phone"])
    company = _truncate(data.get("company") or "", CONTACT_LIMITS["company"])
    subject = _truncate(data.get("subject") or "", CONTACT_LIMITS["subject"])
    message = _truncate(data.get("message") or "", CONTACT_LIMITS["message"])

    if not name:
        return jsonify({"success": False, "error": "Name is required"}), 400
    if not _validate_email(email):
        return jsonify({"success": False, "error": "Valid email is required"}), 400
    if not message:
        return jsonify({"success": False, "error": "Message is required"}), 400

    email_subject = (
        f"Contact form: {subject}" if subject else "Fikiri contact form submission"
    )
    if len(email_subject) > 200:
        email_subject = email_subject[:197] + "..."

    safe_name = html.escape(name)
    safe_email = html.escape(email)
    safe_phone = html.escape(phone)
    safe_company = html.escape(company)
    safe_subject = html.escape(subject)
    safe_message = html.escape(message).replace(chr(10), "<br>")

    lines = [
        f"<p><strong>Name:</strong> {safe_name}</p>",
        f"<p><strong>Email:</strong> {safe_email}</p>",
    ]
    if phone:
        lines.append(f"<p><strong>Phone:</strong> {safe_phone}</p>")
    if company:
        lines.append(f"<p><strong>Company:</strong> {safe_company}</p>")
    if subject:
        lines.append(f"<p><strong>Subject:</strong> {safe_subject}</p>")
    lines.append("<p><strong>Message:</strong></p>")
    lines.append(f"<p>{safe_message}</p>")
    body = wrap_html_email_body("\n".join(lines))

    sent = _send_contact_email(CONTACT_TO_EMAIL, email_subject, body)

    from core.lead_form_notifications import lead_dedupe_key, send_lead_slack_notification

    slack_sent = send_lead_slack_notification(
        title=f"New contact form: {name}",
        text=message[:1500],
        fields=[
            {"title": "Email", "value": email, "short": True},
            {"title": "Phone", "value": phone or "—", "short": True},
            {"title": "Company", "value": company or "—", "short": True},
            {"title": "Subject", "value": subject or "—", "short": False},
            {"title": "To", "value": CONTACT_TO_EMAIL, "short": True},
            {
                "title": "Email delivery",
                "value": "sent" if sent else "FAILED",
                "short": True,
            },
        ],
        dedupe_key=lead_dedupe_key("contact", email, message[:200]),
        blocking=False,
    )

    # Persist customer submission so it isn't lost if email/Slack sending is temporarily failing.
    # Best-effort only: contact should still return its normal response even if DB insert fails.
    persisted = False
    try:
        payload = {
            "name": name,
            "email": email,
            "phone": phone or None,
            "company": company or None,
            "subject": subject or None,
            "message": message,
            "slack_sent": slack_sent,
        }
        payload_json = json.dumps(payload, ensure_ascii=False)
        db_optimizer.execute_query(
            """
            INSERT INTO customer_contact_submissions (
                form_type, name, email, phone, company, subject, message,
                email_subject, to_email, from_email, payload_json, payload_truncated,
                send_status, send_error,
                request_ip, user_agent
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "contact",
                name,
                email,
                phone or None,
                company or None,
                subject or None,
                message,
                email_subject,
                CONTACT_TO_EMAIL,
                CONTACT_FROM_EMAIL,
                payload_json,
                False,
                "sent" if (sent or slack_sent) else "failed",
                None
                if (sent and slack_sent)
                else (
                    "email_send_failed"
                    if not sent and not slack_sent
                    else (
                        "email_send_failed;slack_ok"
                        if not sent
                        else "slack_send_failed;email_ok"
                    )
                ),
                request.remote_addr,
                request.headers.get("User-Agent"),
            ),
            fetch=False,
        )
        persisted = True
    except Exception as e:
        logger.error("Failed to persist contact submission: %s", e)

    # Never drop a lead: succeed if email, Slack, or durable DB backup worked.
    if not sent and not slack_sent and not persisted:
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Unable to send message. Please try again later.",
                }
            ),
            503,
        )
    if not sent:
        logger.warning(
            "Contact form: email failed but lead retained (slack=%s persisted=%s) email=%s",
            slack_sent,
            persisted,
            email,
        )
    return (
        jsonify(
            {"success": True, "message": "Thank you. We will get back to you soon."}
        ),
        200,
    )


@contact_bp.route("/intake", methods=["POST"])
def submit_consultation_intake():
    """
    Public consultation intake — HTTP boundary only. Domain logic lives in
    ``core.consultation_intake_service`` (CRM + email + backup persistence).
    """
    ct = request.content_type or ""
    if "application/json" not in ct:
        return jsonify({"success": False, "error": "JSON body required"}), 400

    data = request.get_json(silent=True) or {}
    p = parse_intake_body(data)

    # Honeypot (bots): pretend success, do not persist.
    if p.get("leave_blank"):
        return (
            jsonify(
                {
                    "success": True,
                    "message": "Thank you. We received your intake and will follow up shortly.",
                }
            ),
            200,
        )

    rl = check_public_intake_rate_limit(request.remote_addr or "")
    if not rl.allowed:
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Too many submissions. Please try again later.",
                    "error_code": "RATE_LIMIT_EXCEEDED",
                    "retry_after": rl.retry_after,
                }
            ),
            429,
        )

    if not p.get("contact_name"):
        return jsonify({"success": False, "error": "Contact name is required"}), 400
    if not validate_intake_email(p.get("email") or ""):
        return jsonify({"success": False, "error": "Valid email is required"}), 400
    # business_name is optional on short-form intake; never fabricate a company name.

    correlation_id = get_or_create_correlation_id(request, data)
    outcome = process_public_intake(
        p=p,
        correlation_id=correlation_id,
        send_notification_email=_send_contact_email,
        contact_to_email=CONTACT_TO_EMAIL,
        contact_from_email=CONTACT_FROM_EMAIL,
        request_ip=request.remote_addr,
        user_agent=request.headers.get("User-Agent"),
    )

    if (
        not outcome.crm_ok
        and not outcome.email_sent
        and not outcome.slack_sent
        and not outcome.persisted
    ):
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Unable to submit intake right now. Please try again later or email us.",
                }
            ),
            503,
        )

    if outcome.email_failed_after_crm or not outcome.email_sent:
        logger.warning(
            "Consultation intake: notification email failed "
            "(crm=%s slack=%s persisted=%s) correlation_id=%s",
            outcome.crm_ok,
            outcome.slack_sent,
            outcome.persisted,
            correlation_id,
        )
    if not outcome.slack_sent:
        logger.warning(
            "Consultation intake: Slack notification failed "
            "(crm=%s email=%s) correlation_id=%s",
            outcome.crm_ok,
            outcome.email_sent,
            correlation_id,
        )

    return (
        jsonify(
            {
                "success": True,
                "message": "Thank you. We received your intake and will use it to prepare for your conversation.",
                "correlation_id": correlation_id,
                "crm_ok": outcome.crm_ok,
                "preferred_next_step": p.get("preferred_next_step") or None,
            }
        ),
        200,
    )
