from io import StringIO
from unittest.mock import call, patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase, override_settings

from .models import UserProfile


@override_settings(DEBUG=True)
class LocalSuperuserCommandTests(TestCase):
    password = "DemoOnly!Maple7Quartz"

    def setUp(self):
        self.prompt = self.enterContext(
            patch(
                "users.management.commands.seed_local_superuser.getpass",
                return_value=self.password,
            )
        )

    def seed(self):
        output = StringIO()
        call_command("seed_local_superuser", stdout=output)
        return output.getvalue()

    def test_creates_superuser_with_hashed_password_and_usable_auth(self):
        output = self.seed()
        self.assertEqual(
            self.prompt.call_args_list,
            [call("Password: "), call("Password (again): ")],
        )
        self.assertNotIn(self.password, output)
        user = User.objects.get(username="admin")
        self.assertEqual(
            (user.email, user.profile.avatar), ("admin@example.test", "summer")
        )
        self.assertEqual(
            (user.is_active, user.is_staff, user.is_superuser), (True, True, True)
        )
        self.assertTrue(user.check_password(self.password))
        client = Client(enforce_csrf_checks=True)
        token = client.get("/api/users/auth/csrf/").json()["csrfToken"]
        response = client.post(
            "/api/users/auth/login/",
            data={"username": "admin", "password": self.password},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(
            (response.status_code, response.json()["user"]["username"]),
            (200, "admin"),
        )
        self.assertEqual(client.get("/admin/").status_code, 200)

    def test_rerun_preserves_existing_password_and_profile(self):
        self.seed()
        user = User.objects.get(username="admin")
        user.set_password("ChangedLocalPassword!2026")
        user.email = "custom@example.test"
        user.save()
        profile = user.profile
        profile.avatar, profile.scores, profile.total_score = (
            "spring",
            {"forgot-password-x3": 2},
            2,
        )
        profile.save()
        self.prompt.reset_mock()
        output = self.seed()
        self.prompt.assert_not_called()
        user.refresh_from_db()
        profile.refresh_from_db()
        self.assertIn("already exists", output)
        self.assertTrue(user.check_password("ChangedLocalPassword!2026"))
        self.assertEqual(user.email, "custom@example.test")
        self.assertEqual(
            (profile.avatar, profile.scores),
            ("spring", {"forgot-password-x3": 2}),
        )
        self.assertEqual((User.objects.count(), UserProfile.objects.count()), (1, 1))

    def test_conflicting_accounts_are_not_promoted_or_reactivated(self):
        for flags in (
            {},
            {"is_staff": True},
            {"is_staff": True, "is_superuser": True, "is_active": False},
        ):
            with self.subTest(flags=flags):
                user = User.objects.create_user(
                    username="admin", password="ExistingPassword!2026", **flags
                )
                with self.assertRaisesMessage(CommandError, "No account was changed"):
                    self.seed()
                self.prompt.assert_not_called()
                user.refresh_from_db()
                self.assertTrue(user.check_password("ExistingPassword!2026"))
                self.assertEqual(user.is_superuser, flags.get("is_superuser", False))
                self.assertEqual(user.is_staff, flags.get("is_staff", False))
                self.assertEqual(user.is_active, flags.get("is_active", True))
                user.delete()

    def test_invalid_or_cancelled_passwords_create_nothing(self):
        for password, confirmation, error in (
            ("", "", "cannot be blank"),
            ("   ", "   ", "cannot be blank"),
            (self.password, "different", "do not match"),
            ("short", "short", "too short"),
            ("password", "password", "too common"),
            ("123456789", "123456789", "entirely numeric"),
            ("admin", "admin", "too similar"),
        ):
            self.prompt.side_effect = [password, confirmation]
            with self.assertRaisesMessage(CommandError, error):
                self.seed()
            self.assertFalse(User.objects.exists())
            self.assertFalse(UserProfile.objects.exists())
        for error in (EOFError, KeyboardInterrupt):
            for responses in ([error], [self.password, error]):
                self.prompt.side_effect = responses
                with self.assertRaisesMessage(CommandError, "entry cancelled"):
                    self.seed()
                self.assertFalse(User.objects.exists())
                self.assertFalse(UserProfile.objects.exists())

    @override_settings(DEBUG=False)
    def test_shared_account_is_not_created_outside_debug_mode(self):
        with self.assertRaisesMessage(CommandError, "requires DEBUG=True"):
            self.seed()
        self.prompt.assert_not_called()
        self.assertFalse(User.objects.exists())
