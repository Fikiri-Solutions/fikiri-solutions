"""Twilio inbound webhooks must fail closed outside local development."""

import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("FLASK_ENV", "test")

from flask import Flask
from twilio.request_validator import RequestValidator

from core.webhook_api import webhook_bp

SMS_URL = "http://localhost/api/webhooks/twilio/sms"
FORM = {"From": "+15550001111", "To": "+15550002222", "Body": "hi", "MessageSid": "SM1"}


class TestTwilioWebhookSignature(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.config["TESTING"] = True
        app.register_blueprint(webhook_bp)
        self.client = app.test_client()

    def test_production_without_token_rejects(self):
        with patch.dict(os.environ, {"FLASK_ENV": "production", "TWILIO_AUTH_TOKEN": ""}):
            self.assertEqual(self.client.post("/api/webhooks/twilio/sms", data=FORM).status_code, 403)
            self.assertEqual(self.client.post("/api/webhooks/twilio/voice", data=FORM).status_code, 403)

    def test_production_with_token_requires_valid_signature(self):
        token = "synthetic-test-token"
        signature = RequestValidator(token).compute_signature(SMS_URL, FORM)
        with patch.dict(os.environ, {"FLASK_ENV": "production", "TWILIO_AUTH_TOKEN": token}):
            forged = self.client.post(
                "/api/webhooks/twilio/sms", data=FORM, headers={"X-Twilio-Signature": "forged"}
            )
            signed = self.client.post(
                "/api/webhooks/twilio/sms", data=FORM, headers={"X-Twilio-Signature": signature}
            )
        self.assertEqual(forged.status_code, 403)
        self.assertEqual(signed.status_code, 200)

    def test_development_without_token_allows(self):
        with patch.dict(os.environ, {"FLASK_ENV": "development", "TWILIO_AUTH_TOKEN": ""}):
            self.assertEqual(self.client.post("/api/webhooks/twilio/sms", data=FORM).status_code, 200)


if __name__ == "__main__":
    unittest.main()
