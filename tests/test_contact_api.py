#!/usr/bin/env python3
"""Tests for public contact form persistence."""

import json
import os
import sys
import unittest
from unittest.mock import patch

from flask import Flask

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.contact_api import contact_bp
from core.rate_limiter import RateLimitResult


class TestContactApi(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.register_blueprint(contact_bp)
        self.client = self.app.test_client()
        rl_patcher = patch(
            "core.contact_api.check_public_intake_rate_limit",
            return_value=RateLimitResult(allowed=True, remaining=9, reset_time=0),
        )
        rl_patcher.start()
        self.addCleanup(rl_patcher.stop)

    @patch("core.contact_api.db_optimizer")
    @patch("core.lead_form_notifications.send_lead_slack_notification")
    @patch("core.contact_api._send_contact_email")
    def test_submit_contact_rate_limited_returns_429_without_sending(
        self, mock_send, mock_slack, mock_db
    ):
        with patch(
            "core.contact_api.check_public_intake_rate_limit",
            return_value=RateLimitResult(
                allowed=False, remaining=0, reset_time=0, retry_after=1200
            ),
        ):
            response = self.client.post(
                "/api/contact",
                json={"name": "Jane Smith", "email": "jane@example.com", "message": "Hi there"},
            )
        self.assertEqual(response.status_code, 429)
        data = json.loads(response.data)
        self.assertFalse(data.get("success"))
        self.assertEqual(data.get("error_code"), "RATE_LIMIT_EXCEEDED")
        mock_send.assert_not_called()
        mock_slack.assert_not_called()
        mock_db.execute_query.assert_not_called()

    @patch("core.contact_api.CONTACT_FROM_EMAIL", "noreply@test.com")
    @patch("core.contact_api.CONTACT_TO_EMAIL", "info@test.com")
    @patch("core.contact_api.db_optimizer")
    @patch("core.lead_form_notifications.send_lead_slack_notification", return_value=True)
    @patch("core.contact_api._send_contact_email")
    def test_submit_contact_success_persists(self, mock_send, mock_slack, mock_db, *_):
        mock_send.return_value = True
        mock_db.execute_query.return_value = None

        payload = {
            "name": "Jane Smith",
            "email": "jane@example.com",
            "phone": "+15550001111",
            "company": "Acme",
            "subject": "Pricing",
            "message": "Hi there",
        }

        response = self.client.post("/api/contact", json=payload)
        self.assertEqual(response.status_code, 200)

        data = json.loads(response.data)
        self.assertTrue(data.get("success"))

        # Best-effort: verify we attempted to insert a row.
        self.assertTrue(mock_db.execute_query.called)
        _q, params = mock_db.execute_query.call_args[0]
        self.assertIn("jane@example.com", params)
        mock_slack.assert_called_once()
        self.assertIn("Jane Smith", mock_slack.call_args.kwargs["title"])

    @patch("core.contact_api.CONTACT_FROM_EMAIL", "noreply@test.com")
    @patch("core.contact_api.CONTACT_TO_EMAIL", "info@test.com")
    @patch("core.contact_api.db_optimizer")
    @patch("core.lead_form_notifications.send_lead_slack_notification", return_value=False)
    @patch("core.contact_api._send_contact_email")
    def test_submit_contact_email_failure_still_succeeds_when_persisted(
        self,
        mock_send,
        mock_slack,
        mock_db,
        *_,
    ):
        """Email+Slack can fail; durable DB backup must still keep the lead."""
        mock_send.return_value = False
        mock_db.execute_query.return_value = None

        payload = {
            "name": "Jane Smith",
            "email": "jane@example.com",
            "message": "Hi there",
        }

        response = self.client.post("/api/contact", json=payload)
        self.assertEqual(response.status_code, 200)

        data = json.loads(response.data)
        self.assertTrue(data.get("success"))

        self.assertTrue(mock_db.execute_query.called)
        _q, params = mock_db.execute_query.call_args[0]
        self.assertIn("failed", params)
        mock_slack.assert_called_once()

    @patch("core.contact_api.CONTACT_FROM_EMAIL", "noreply@test.com")
    @patch("core.contact_api.CONTACT_TO_EMAIL", "info@test.com")
    @patch("core.contact_api.db_optimizer")
    @patch("core.lead_form_notifications.send_lead_slack_notification", return_value=False)
    @patch("core.contact_api._send_contact_email", return_value=False)
    def test_submit_contact_total_failure_returns_503(
        self, mock_send, mock_slack, mock_db, *_
    ):
        mock_db.execute_query.side_effect = RuntimeError("db down")

        payload = {
            "name": "Jane Smith",
            "email": "jane@example.com",
            "message": "Hi there",
        }

        response = self.client.post("/api/contact", json=payload)
        self.assertEqual(response.status_code, 503)
        data = json.loads(response.data)
        self.assertFalse(data.get("success"))

    @patch.dict(os.environ, {"FIKIRI_INTAKE_LEAD_OWNER_USER_ID": "1"}, clear=False)
    @patch("core.contact_api.CONTACT_FROM_EMAIL", "noreply@test.com")
    @patch("core.contact_api.CONTACT_TO_EMAIL", "info@test.com")
    @patch("core.contact_api.check_public_intake_rate_limit")
    @patch("core.lead_form_notifications.send_lead_slack_notification", return_value=True)
    @patch("core.contact_api._send_contact_email")
    @patch("core.consultation_intake_service.db_optimizer")
    @patch("crm.service.enhanced_crm_service")
    def test_submit_intake_creates_lead(
        self, mock_crm, mock_intake_db, mock_send, mock_slack, mock_rl, *_
    ):
        from core.rate_limiter import RateLimitResult

        mock_rl.return_value = RateLimitResult(
            allowed=True, remaining=9, reset_time=0, retry_after=0, limit=10
        )
        mock_send.return_value = True
        mock_crm.create_lead.return_value = {"success": True, "data": {"lead_id": 99}}
        mock_intake_db.execute_query.return_value = None

        payload = {
            "business_name": "Acme Co",
            "contact_name": "Jane Doe",
            "email": "jane@acme.com",
            "source": "Referral",
            "workflow_focus": "Inquiry to paid job",
        }
        response = self.client.post("/api/intake", json=payload)
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        data = json.loads(response.data)
        self.assertTrue(data.get("success"))
        mock_crm.create_lead.assert_called()
        args = mock_crm.create_lead.call_args[0]
        self.assertEqual(args[0], 1)
        self.assertEqual(args[1]["email"], "jane@acme.com")
        self.assertIn("Acme", args[1].get("company", ""))
        mock_slack.assert_called_once()
        self.assertIn("Acme Co", mock_slack.call_args.kwargs["title"])
        # Durable backup always written (even when CRM succeeds).
        self.assertTrue(mock_intake_db.execute_query.called)

    @patch("core.contact_api.check_public_intake_rate_limit")
    @patch("core.lead_form_notifications.send_lead_slack_notification")
    @patch("core.contact_api._send_contact_email")
    def test_intake_honeypot_succeeds_without_crm(self, mock_send, mock_slack, mock_rl, *_):
        from core.rate_limiter import RateLimitResult

        mock_rl.return_value = RateLimitResult(
            allowed=True, remaining=9, reset_time=0, retry_after=0, limit=10
        )
        payload = {
            "business_name": "Bot Inc",
            "contact_name": "Bot",
            "email": "bot@example.com",
            "leave_blank": "filled-by-bot",
        }
        response = self.client.post("/api/intake", json=payload)
        self.assertEqual(response.status_code, 200)
        mock_send.assert_not_called()
        mock_slack.assert_not_called()

    @patch("core.contact_api.db_optimizer")
    @patch("core.lead_form_notifications.send_lead_slack_notification")
    @patch("core.contact_api._send_contact_email")
    def test_submit_contact_honeypot_returns_success_without_sending(
        self, mock_send, mock_slack, mock_db
    ):
        payload = {
            "name": "Spam Bot",
            "email": "bot@example.com",
            "message": "Buy now",
            "leave_blank": "filled",
        }

        response = self.client.post("/api/contact", json=payload)
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data.get("success"))
        mock_send.assert_not_called()
        mock_slack.assert_not_called()
        mock_db.execute_query.assert_not_called()

    @patch("core.contact_api.CONTACT_FROM_EMAIL", "noreply@test.com")
    @patch("core.contact_api.CONTACT_TO_EMAIL", "info@test.com")
    @patch("core.contact_api.db_optimizer")
    @patch("core.lead_form_notifications.send_lead_slack_notification", return_value=True)
    @patch("core.contact_api._send_contact_email")
    def test_submit_contact_escapes_html_in_email_body(
        self, mock_send, mock_slack, mock_db, *_
    ):
        mock_send.return_value = True
        mock_db.execute_query.return_value = None

        payload = {
            "name": "<b>Jane</b>",
            "email": "jane@example.com",
            "message": "<script>alert(1)</script>",
        }

        response = self.client.post("/api/contact", json=payload)
        self.assertEqual(response.status_code, 200)
        sent_body = mock_send.call_args[0][2]
        self.assertIn("&lt;b&gt;Jane&lt;/b&gt;", sent_body)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", sent_body)
        self.assertNotIn("<script>alert(1)</script>", sent_body)

    @patch.dict(os.environ, {"FIKIRI_INTAKE_LEAD_OWNER_USER_ID": ""}, clear=False)
    @patch("core.contact_api.CONTACT_FROM_EMAIL", "noreply@test.com")
    @patch("core.contact_api.CONTACT_TO_EMAIL", "info@test.com")
    @patch("core.contact_api.check_public_intake_rate_limit")
    @patch("core.lead_form_notifications.send_lead_slack_notification", return_value=True)
    @patch("core.contact_api._send_contact_email", return_value=False)
    @patch("core.consultation_intake_service.db_optimizer")
    def test_intake_succeeds_via_slack_and_backup_when_email_fails(
        self, mock_intake_db, mock_send, mock_slack, mock_rl, *_
    ):
        from core.rate_limiter import RateLimitResult

        mock_rl.return_value = RateLimitResult(
            allowed=True, remaining=9, reset_time=0, retry_after=0, limit=10
        )
        mock_intake_db.execute_query.return_value = None

        payload = {
            "business_name": "Solo Shop",
            "contact_name": "Pat",
            "email": "pat@solo.test",
        }
        response = self.client.post("/api/intake", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(json.loads(response.data).get("success"))
        mock_slack.assert_called_once()
        mock_send.assert_called_once()
        self.assertTrue(mock_intake_db.execute_query.called)

    @patch.dict(os.environ, {"FIKIRI_INTAKE_LEAD_OWNER_USER_ID": "1"}, clear=False)
    @patch("core.contact_api.CONTACT_FROM_EMAIL", "noreply@test.com")
    @patch("core.contact_api.CONTACT_TO_EMAIL", "info@test.com")
    @patch("core.contact_api.check_public_intake_rate_limit")
    @patch("core.lead_form_notifications.send_lead_slack_notification", return_value=True)
    @patch("core.contact_api._send_contact_email", return_value=True)
    @patch("core.consultation_intake_service.db_optimizer")
    @patch("crm.service.enhanced_crm_service")
    def test_short_form_intake_without_business_name_stores_interests(
        self, mock_crm, mock_intake_db, mock_send, mock_slack, mock_rl, *_
    ):
        from core.rate_limiter import RateLimitResult

        mock_rl.return_value = RateLimitResult(
            allowed=True, remaining=9, reset_time=0, retry_after=0, limit=10
        )
        mock_crm.create_lead.return_value = {"success": True, "data": {"lead_id": 101}}
        mock_intake_db.execute_query.return_value = None

        payload = {
            "contact_name": "Alex Rivera",
            "email": "alex@example.com",
            "main_pain": "Website redesign and lead follow-up",
            "service_interests": [
                "website_design_development",
                "leads_customer_management",
            ],
            "service_detail": "redesign",
            "preferred_next_step": "follow_up",
            "correlation_id": "short-form-test-1",
        }
        response = self.client.post("/api/intake", json=payload)
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        data = json.loads(response.data)
        self.assertTrue(data.get("success"))
        self.assertEqual(data.get("correlation_id"), "short-form-test-1")
        self.assertEqual(data.get("preferred_next_step"), "follow_up")

        lead = mock_crm.create_lead.call_args[0][1]
        self.assertEqual(lead["email"], "alex@example.com")
        self.assertIsNone(lead.get("company"))
        meta = lead.get("metadata") or {}
        self.assertEqual(meta.get("intake_version"), 2)
        self.assertEqual(
            meta.get("service_interests"),
            ["website_design_development", "leads_customer_management"],
        )
        self.assertEqual(meta.get("lead_interests"), meta.get("service_interests"))
        self.assertEqual(meta.get("service_detail"), "redesign")
        mock_slack.assert_called_once()


if __name__ == "__main__":
    unittest.main()
