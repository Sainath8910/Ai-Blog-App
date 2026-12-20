import uuid
from types import SimpleNamespace
from unittest.mock import patch

from django.test import Client, TestCase


class SessionCsrfTests(TestCase):
    def test_create_session_rejects_posts_without_csrf(self):
        client = Client(enforce_csrf_checks=True)

        response = client.post(
            "/create-session/",
            data='{"access_token":"not-a-real-token"}',
            content_type="application/json",
            secure=True,
            HTTP_HOST="localhost",
        )

        self.assertEqual(response.status_code, 403)

    def test_oauth_callback_renders_csrf_token_for_session_exchange(self):
        client = Client(enforce_csrf_checks=True)

        response = client.get(
            "/oauth/",
            secure=True,
            HTTP_HOST="localhost",
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

    @patch("authentication.views.verify_token")
    def test_create_session_validates_token_and_rotates_session_key(self, verify_token):
        client = Client(enforce_csrf_checks=True)
        client.get("/oauth/", secure=True, HTTP_HOST="localhost")
        csrf_token = client.cookies["csrftoken"].value

        session = client.session
        session["before_login"] = True
        session.save()
        original_session_key = session.session_key

        user_id = uuid.uuid4()
        verify_token.return_value = SimpleNamespace(
            id=user_id,
            email="user@example.com",
        )
        response = client.post(
            "/create-session/",
            data='{"access_token":"valid-token"}',
            content_type="application/json",
            secure=True,
            HTTP_HOST="localhost",
            HTTP_X_CSRFTOKEN=csrf_token,
            HTTP_REFERER="https://localhost/oauth/",
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(client.session.session_key, original_session_key)
        self.assertEqual(client.session["user"]["id"], str(user_id))
        verify_token.assert_called_once_with("valid-token")

    def test_create_session_rejects_malformed_json(self):
        client = Client(enforce_csrf_checks=True)
        client.get("/oauth/", secure=True, HTTP_HOST="localhost")
        csrf_token = client.cookies["csrftoken"].value
        response = client.post(
            "/create-session/",
            data="{",
            content_type="application/json",
            secure=True,
            HTTP_HOST="localhost",
            HTTP_X_CSRFTOKEN=csrf_token,
            HTTP_REFERER="https://localhost/oauth/",
        )

        self.assertEqual(response.status_code, 400)
