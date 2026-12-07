from unittest.mock import patch

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.test import Client, TestCase

from .models import UserProfile


class AuthenticationApiTests(TestCase):
    password = "River!Quartz7Maple"
    base_url = "/api/users/auth/"

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.token = self.client.get(self.base_url + "csrf/").json()["csrfToken"]

    def post(self, action, payload=None, **extra):
        return self.client.post(
            self.base_url + action + "/",
            data=payload or {},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=self.token,
            **extra,
        )

    def test_signup_creates_account_profile_and_session(self):
        response = self.post(
            "signup",
            {
                "username": "ada",
                "password": self.password,
                "email": "Ada@Example.COM",
                "is_staff": True,
                "is_superuser": True,
            },
            HTTP_ORIGIN="http://localhost:5173",
        )
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username="ada")
        self.assertTrue(user.check_password(self.password))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.email, "Ada@example.com")
        self.assertEqual(user.profile.avatar, "summer")
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))
        payload = response.json()
        self.assertEqual(
            payload["user"],
            {
                "id": user.pk,
                "username": "ada",
                "email": "Ada@example.com",
                "avatar": "summer",
            },
        )
        self.assertEqual(self.client.get(self.base_url + "me/").status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        # Signup rotates CSRF tokens; the returned token works immediately.
        self.token = payload["csrfToken"]
        self.assertEqual(self.post("logout").status_code, 200)

    def test_signup_email_is_optional(self):
        response = self.post("signup", {"username": "ada", "password": self.password})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(User.objects.get(username="ada").email, "")

    def test_signup_rotates_the_anonymous_session(self):
        session = self.client.session
        session["anonymous_data"] = "retained"
        session.save()
        old_key = session.session_key

        response = self.post("signup", {"username": "ada", "password": self.password})

        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(self.client.session.session_key, old_key)
        self.assertFalse(Session.objects.filter(session_key=old_key).exists())
        self.assertEqual(self.client.session["anonymous_data"], "retained")

    def test_signup_rejects_invalid_fields_without_creating_account(self):
        cases = [
            ({"username": "bad name", "password": self.password}, "username"),
            ({"username": "ada", "password": "password"}, "password"),
            ({"username": "ada", "password": "123456789"}, "password"),
            ({"username": "ada", "password": "short"}, "password"),
            (
                {"username": "ada", "password": self.password, "email": "invalid"},
                "email",
            ),
        ]
        for payload, field in cases:
            with self.subTest(payload=payload):
                response = self.post("signup", payload)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json()["errors"])
        self.assertFalse(User.objects.exists())
        self.assertFalse(UserProfile.objects.exists())

    def test_signup_rejects_duplicate_username(self):
        User.objects.create_user(username="ada", password=self.password)
        for username in ("ada", "ADA"):
            with self.subTest(username=username):
                response = self.post(
                    "signup", {"username": username, "password": self.password}
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("username", response.json()["errors"])
        self.assertEqual(User.objects.count(), 1)

    def test_login_persists_identity_and_logout_invalidates_session(self):
        user = User.objects.create_user(username="ada", password=self.password)
        session = self.client.session
        session["anonymous_data"] = "retained"
        session.save()
        old_key = session.session_key
        response = self.post("login", {"username": "ada", "password": self.password})
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(self.client.session.session_key, old_key)
        self.assertFalse(Session.objects.filter(session_key=old_key).exists())
        self.assertEqual(self.client.session["anonymous_data"], "retained")
        self.assertEqual(
            self.client.get(self.base_url + "me/").json()["user"]["id"], user.pk
        )
        user.refresh_from_db()
        self.assertIsNotNone(user.last_login)
        self.token = response.json()["csrfToken"]
        session_key = self.client.session.session_key
        self.assertEqual(self.post("logout").status_code, 200)
        self.assertFalse(Session.objects.filter(session_key=session_key).exists())
        self.assertEqual(self.client.get(self.base_url + "me/").status_code, 401)
        self.assertEqual(self.post("logout").status_code, 200)

    def test_password_reset_between_authentication_and_session_start_invalidates_login(
        self,
    ):
        User.objects.create_user(username="ada", password=self.password)
        original_password = "ResetDuringLogin!2026"

        def authenticate_then_reset(request, *, username, password):
            user = authenticate(request, username=username, password=password)
            changed_user = User.objects.get(username=username)
            changed_user.set_password(original_password)
            changed_user.save(update_fields=["password"])
            return user

        with patch(
            "users.adapters.authenticationGateway.authenticate",
            side_effect=authenticate_then_reset,
        ):
            response = self.post(
                "login", {"username": "ada", "password": self.password}
            )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Invalid username or password.")
        self.assertEqual(self.client.get(self.base_url + "me/").status_code, 401)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_rejects_invalid_credentials_and_inactive_accounts(self):
        User.objects.create_user(username="ada", password=self.password)
        User.objects.create_user(
            username="inactive", password=self.password, is_active=False
        )
        for username, password in (
            ("ada", "wrong"),
            ("unknown", self.password),
            ("inactive", self.password),
        ):
            with self.subTest(username=username):
                response = self.post(
                    "login", {"username": username, "password": password}
                )
                self.assertEqual(response.status_code, 401)
                self.assertEqual(
                    response.json()["detail"], "Invalid username or password."
                )
                self.assertNotIn("_auth_user_id", self.client.session)

    def test_signup_and_login_reject_malformed_payloads(self):
        bodies = ["{", "[]", "null", '"text"', "{}", b"\xff"]
        for action in ("signup", "login"):
            for body in bodies:
                with self.subTest(action=action, body=body):
                    response = self.client.post(
                        self.base_url + action + "/",
                        data=body,
                        content_type="application/json",
                        HTTP_X_CSRFTOKEN=self.token,
                    )
                    self.assertEqual(response.status_code, 400)
            for field in ("username", "password", "email"):
                for value in (None, 12, [], {}):
                    with self.subTest(action=action, field=field, value=value):
                        payload = {"username": "ada", "password": self.password}
                        payload[field] = value
                        self.assertEqual(self.post(action, payload).status_code, 400)
            response = self.client.post(
                self.base_url + action + "/",
                data={"username": "ada", "password": self.password},
                HTTP_X_CSRFTOKEN=self.token,
            )
            self.assertEqual(response.status_code, 400)

    def test_authentication_posts_require_csrf_and_trusted_origin(self):
        for action in ("signup", "login", "logout"):
            url = self.base_url + action + "/"
            with self.subTest(action=action):
                self.assertEqual(self.client.post(url).status_code, 403)
                self.assertEqual(
                    self.client.post(url, HTTP_X_CSRFTOKEN="invalid").status_code,
                    403,
                )
                self.assertEqual(
                    self.post(
                        action, HTTP_ORIGIN="https://untrusted.example"
                    ).status_code,
                    403,
                )

    def test_anonymous_current_user_and_http_methods(self):
        self.assertEqual(self.client.get(self.base_url + "me/").status_code, 401)
        for action in ("signup", "login", "logout"):
            self.assertEqual(
                self.client.get(self.base_url + action + "/").status_code, 405
            )
        for action in ("csrf", "me"):
            self.assertEqual(self.post(action).status_code, 405)

    def test_current_user_keeps_account_csrf_cache_and_request_isolation_contract(self):
        users = [
            User.objects.create_user(username="ada", email="ada@example.com"),
            User.objects.create_user(username="grace", email="grace@example.com"),
        ]
        users[1].profile.avatar = "spring"
        users[1].profile.save(update_fields=["avatar", "updated_at"])
        for user in users:
            client = Client(enforce_csrf_checks=True)
            client.force_login(user)
            response = client.get(self.base_url + "me/")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(set(response.json()), {"user", "csrfToken"})
            self.assertEqual(
                response.json()["user"],
                {
                    "id": user.pk,
                    "username": user.username,
                    "email": user.email,
                    "avatar": user.profile.avatar,
                },
            )
            self.assertIn("no-store", response["Cache-Control"])
            self.assertEqual(
                client.post(
                    self.base_url + "logout/",
                    HTTP_X_CSRFTOKEN=response.json()["csrfToken"],
                ).status_code,
                200,
            )
        anonymous = self.client.get(self.base_url + "me/")
        self.assertEqual(anonymous.status_code, 401)
        self.assertEqual(anonymous.json(), {"detail": "Authentication required."})
        self.assertIn("no-store", anonymous["Cache-Control"])
