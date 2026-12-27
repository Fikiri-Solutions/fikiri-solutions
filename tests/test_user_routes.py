#!/usr/bin/env python3
"""User routes tests."""

import unittest
import json
from unittest.mock import patch, MagicMock
import sys
import os
from flask import Flask

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from routes.user import user_bp


def _auth_headers():
    return {"Authorization": "Bearer testtoken"}


class TestUserRoutes(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config['TESTING'] = True
        self.app.register_blueprint(user_bp)
        self.client = self.app.test_client()

    @patch("core.jwt_auth.get_jwt_manager")
    @patch("routes.user.db_optimizer")
    def test_get_user_profile_success(self, mock_db, mock_mgr):
        mock_mgr.return_value.verify_access_token.return_value = {"user_id": 1}
        mock_db.execute_query.return_value = [{
            "id": 1,
            "email": "a@example.com",
            "name": "A",
            "role": "user",
            "onboarding_completed": 1,
            "onboarding_step": 2,
            "metadata": "{}",
            "created_at": "now",
            "last_login": "now",
        }]
        response = self.client.get('/api/user/profile', headers=_auth_headers())
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data.get('data', {}).get('user', {}).get('email'), "a@example.com")

    @patch("core.jwt_auth.get_jwt_manager")
    @patch("routes.user.db_optimizer")
    def test_get_user_profile_not_found(self, mock_db, mock_mgr):
        mock_mgr.return_value.verify_access_token.return_value = {"user_id": 1}
        mock_db.execute_query.return_value = []
        response = self.client.get('/api/user/profile', headers=_auth_headers())
        self.assertEqual(response.status_code, 404)

    @patch("routes.user.get_current_user_id", return_value=None)
    def test_update_user_profile_requires_auth(self, mock_user_id):
        response = self.client.put('/api/user/profile', json={"name": "X"})
        self.assertEqual(response.status_code, 401)

    @patch("routes.user.get_current_user_id", return_value=1)
    def test_update_user_profile_no_valid_fields(self, mock_user_id):
        response = self.client.put('/api/user/profile', json={"bad": "x"})
        self.assertEqual(response.status_code, 400)

    @patch("routes.user.user_auth_manager")
    @patch("routes.user.get_current_user_id", return_value=1)
    def test_update_user_profile_success(self, mock_user_id, mock_manager):
        mock_manager.update_user_profile.return_value = {
            "success": True,
            "user": {"id": 1, "name": "New"}
        }
        response = self.client.put('/api/user/profile', json={"name": "New"})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data.get('data', {}).get('user', {}).get('name'), "New")

    @patch("core.jwt_auth.get_jwt_manager")
    @patch("routes.user.get_current_user_id", return_value=1)
    def test_update_onboarding_step_invalid(self, mock_user_id, mock_mgr):
        mock_mgr.return_value.verify_access_token.return_value = {"user_id": 1}
        response = self.client.put('/api/user/onboarding-step', headers=_auth_headers(), json={"step": 0})
        self.assertEqual(response.status_code, 400)

    @patch("core.jwt_auth.get_jwt_manager")
    @patch("routes.user.db_optimizer")
    @patch("routes.user.get_current_user_id", return_value=1)
    def test_update_onboarding_step_success(self, mock_user_id, mock_db, mock_mgr):
        mock_mgr.return_value.verify_access_token.return_value = {"user_id": 1}
        response = self.client.put('/api/user/onboarding-step', headers=_auth_headers(), json={"step": 4})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data.get('data', {}).get('onboarding_completed'))

    @patch("core.jwt_auth.get_jwt_manager")
    @patch("routes.user.db_optimizer")
    @patch("routes.user.get_current_user_id", return_value=1)
    def test_update_onboarding_step_cannot_skip_in_production(self, mock_user_id, mock_db, mock_mgr):
        mock_mgr.return_value.verify_access_token.return_value = {"user_id": 1}
        mock_db.execute_query.return_value = [{"onboarding_step": 1}]

        def put(step):
            return self.client.put('/api/user/onboarding-step', headers=_auth_headers(), json={"step": step})

        with patch.dict(os.environ, {"FLASK_ENV": "production", "FIKIRI_TEST_MODE": "0"}):
            skipped = put(4)
            forward = put(2)
            mock_db.execute_query.return_value = [{"onboarding_step": 3}]
            backward = put(1)

        self.assertEqual(skipped.status_code, 409)
        self.assertEqual(json.loads(skipped.data).get('code') or json.loads(skipped.data).get('error_code'),
                         'STEP_SKIP_NOT_ALLOWED')
        self.assertEqual(forward.status_code, 200)
        self.assertEqual(backward.status_code, 200)

    @patch("routes.user.get_current_user_id", return_value=1)
    @patch("core.oauth_token_manager.oauth_token_manager")
    def test_get_gmail_connect_status_connected(self, mock_oauth, mock_user_id):
        mock_oauth.get_token_status.return_value = {"success": True, "last_sync": "now", "expires_at": "later"}
        response = self.client.get('/api/user/gmail-connect-status')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data.get('data', {}).get('connected'))

    @patch("routes.user.get_current_user_id", return_value=1)
    @patch("routes.user.automation_safety_manager")
    def test_get_automation_status(self, mock_safety, mock_user_id):
        mock_safety.get_safety_status.return_value = {"automation_enabled": False, "safety_level": "strict"}
        response = self.client.get('/api/user/automation-status')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertFalse(data.get('data', {}).get('automation_enabled'))

    @patch("routes.user.get_current_user_id", return_value=1)
    @patch("crm.service.enhanced_crm_service")
    @patch("core.oauth_token_manager.oauth_token_manager")
    @patch("routes.user.user_auth_manager")
    def test_get_dashboard_data(self, mock_user_mgr, mock_oauth, mock_crm, mock_user_id):
        mock_crm.get_leads.return_value = []
        mock_oauth.get_token_status.return_value = {"success": True}
        mock_user_mgr.get_user_profile.return_value = {"name": "A", "onboarding_completed": True, "onboarding_step": 4}
        response = self.client.get('/api/user/dashboard-data')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('quick_stats', data.get('data', {}))

    @patch("routes.user.get_current_user_id", return_value=1)
    @patch("crm.service.enhanced_crm_service")
    @patch("routes.user.user_auth_manager")
    def test_export_user_data(self, mock_user_mgr, mock_crm, mock_user_id):
        mock_user_mgr.get_user_profile.return_value = {"id": 1}
        mock_crm.get_leads.return_value = []
        response = self.client.post('/api/user/export-data', json={})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data.get('data', {}).get('export_status'), 'completed')

    @patch("core.jwt_auth.get_jwt_manager")
    @patch("routes.user.db_optimizer")
    def test_get_user_profile_includes_timezone_and_notifications(self, mock_db, mock_mgr):
        """Profile response should surface timezone and notification_preferences from metadata."""
        mock_mgr.return_value.verify_access_token.return_value = {"user_id": 1}
        mock_db.execute_query.return_value = [{
            "id": 1,
            "email": "a@example.com",
            "name": "A",
            "role": "user",
            "onboarding_completed": 1,
            "onboarding_step": 2,
            "metadata": json.dumps({
                "phone": "+15555550123",
                "sms_consent": True,
                "timezone": "Europe/London",
                "notification_preferences": {
                    "email": {"marketing": False},
                    "sms": {"security": True},
                    "push": {"all": True},
                },
            }),
            "created_at": "now",
            "last_login": "now",
        }]
        response = self.client.get('/api/user/profile', headers=_auth_headers())
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        user = data.get('data', {}).get('user', {})
        self.assertEqual(user.get('timezone'), "Europe/London")
        self.assertIsInstance(user.get('notification_preferences'), dict)
        self.assertTrue(user['notification_preferences']['sms']['security'])

    @patch("routes.user.user_auth_manager")
    @patch("routes.user.get_current_user_id", return_value=1)
    def test_update_user_profile_saves_timezone_and_notifications(self, mock_user_id, mock_manager):
        """PUT /user/profile should pass timezone and notification_preferences into metadata_updates."""
        mock_manager.update_user_profile.return_value = {
            "success": True,
            "user": {"id": 1, "name": "A"},
        }
        payload = {
            "timezone": "America/Chicago",
            "notification_preferences": {
                "email": {"marketing": False, "updates": True},
                "sms": {"security": True},
                "push": {"all": False},
            },
        }
        response = self.client.put('/api/user/profile', json=payload)
        self.assertEqual(response.status_code, 200)
        # Ensure metadata_updates contained our new fields
        self.assertTrue(mock_manager.update_user_profile.called)
        _args, kwargs = mock_manager.update_user_profile.call_args
        self.assertEqual(_args[0], 1)  # user_id
        metadata_updates = kwargs.get("metadata_updates") or {}
        self.assertEqual(metadata_updates.get("timezone"), "America/Chicago")
        self.assertIn("notification_preferences", metadata_updates)
        self.assertEqual(
            metadata_updates["notification_preferences"]["email"]["updates"],
            True,
        )

    @patch("core.jwt_auth.get_jwt_manager")
    @patch("routes.user.user_auth_manager")
    @patch("routes.user.get_current_user_id", return_value=1)
    def test_delete_account_success(self, mock_user_id, mock_manager, mock_mgr):
        """POST /user/delete-account should soft-deactivate account when authenticated."""
        mock_mgr.return_value.verify_access_token.return_value = {"user_id": 1}
        mock_manager.deactivate_user.return_value = {
            "success": True,
            "message": "Account deactivated successfully",
        }
        response = self.client.post(
            '/api/user/delete-account',
            headers=_auth_headers(),
            json={},
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data.get('success'))
        self.assertEqual(
            data.get('data', {}).get('message'),
            "Account deactivated successfully",
        )
        mock_manager.deactivate_user.assert_called_once_with(1)

    @patch("core.platform_admin.is_platform_admin", return_value=False)
    @patch("routes.user.api_key_manager")
    @patch("routes.user.get_current_user_id", return_value=5)
    def test_customer_cannot_mint_automation_key(self, _uid, mock_keys, _admin):
        response = self.client.post(
            '/api/user/api-keys', json={"scopes": ["leads:create", "automation:ingress"]}
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()["code"], "SCOPE_NOT_ALLOWED")
        mock_keys.generate_api_key.assert_not_called()

    @patch("routes.user.get_current_user_id", return_value=5)
    def test_api_key_scopes_must_be_strings(self, _uid):
        response = self.client.post('/api/user/api-keys', json={"scopes": "automation:ingress"})
        self.assertEqual(response.status_code, 400)

    @patch("routes.user.log_activity_event")
    @patch("core.platform_admin.is_platform_admin", return_value=True)
    @patch("routes.user.api_key_manager")
    @patch("routes.user.get_current_user_id", return_value=1)
    def test_platform_admin_can_mint_automation_key(self, _uid, mock_keys, _admin, _log):
        mock_keys.generate_api_key.return_value = {"api_key": "k", "key_info": {"id": 3}}
        response = self.client.post('/api/user/api-keys', json={"scopes": ["automation:ingress"]})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(mock_keys.generate_api_key.call_args.kwargs["scopes"], ["automation:ingress"])


if __name__ == '__main__':
    unittest.main()
