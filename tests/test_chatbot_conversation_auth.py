"""Conversation and expert feedback routes require a caller; feedback is scoped to its author."""

import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("FLASK_ENV", "test")

from flask import Flask

from core.chatbot_smart_faq_api import chatbot_bp
from routes.expert_api import expert_bp

FEEDBACK = [
    {"id": 1, "user_id": None, "helpful": True},
    {"id": 2, "user_id": 7, "helpful": False},
]


class TestConversationAuth(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.config["TESTING"] = True
        app.register_blueprint(chatbot_bp)
        app.register_blueprint(expert_bp)
        self.client = app.test_client()

    @patch("core.chatbot_auth.get_current_user_id", return_value=None)
    def test_conversation_routes_reject_anonymous(self, _uid):
        cid = "00000000-0000-4000-8000-000000000000"
        for method, path in [
            ("post", "/api/chatbot/conversation/start"),
            ("post", f"/api/chatbot/conversation/{cid}/message"),
            ("post", f"/api/chatbot/conversation/{cid}/respond"),
            ("get", f"/api/chatbot/conversation/{cid}"),
            ("post", f"/api/chatbot/conversation/{cid}/close"),
        ]:
            response = getattr(self.client, method)(path, json={"message": "hi", "reason": "x"})
            self.assertEqual(response.status_code, 401, path)

    @patch("routes.expert_api.get_current_user_id", return_value=None)
    def test_feedback_read_requires_login(self, _uid):
        self.assertEqual(self.client.get("/api/expert/feedback/conv-1").status_code, 401)

    @patch("routes.expert_api.feedback_system")
    @patch("routes.expert_api.is_platform_admin", return_value=False)
    @patch("routes.expert_api.get_current_user_id")
    def test_feedback_read_scoped_to_author_unless_admin(self, mock_uid, mock_admin, mock_feedback):
        mock_feedback.get_conversation_feedback.return_value = list(FEEDBACK)
        mock_feedback.get_feedback_stats.return_value = {}

        mock_uid.return_value = 99
        self.assertEqual(self.client.get("/api/expert/feedback/conv-1").status_code, 404)

        mock_uid.return_value = 7
        own = self.client.get("/api/expert/feedback/conv-1").get_json()["data"]["feedbacks"]
        self.assertEqual([f["id"] for f in own], [2])

        mock_admin.return_value = True
        mock_uid.return_value = 1
        everything = self.client.get("/api/expert/feedback/conv-1").get_json()["data"]["feedbacks"]
        self.assertEqual(len(everything), 2)


if __name__ == "__main__":
    unittest.main()
