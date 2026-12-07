from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from .models import UserProfile


class UserProfileModelTests(TestCase):
    def test_profile_auto_created_with_defaults(self):
        user = User.objects.create_user(
            username="ada", email="Ada@Example.com", password="s3cure-pass"
        )
        profile = UserProfile.objects.get(user=user)
        self.assertEqual(profile.avatar, "summer")
        self.assertEqual(profile.scores, {})
        self.assertEqual(profile.total_score, 0)
        self.assertEqual(profile.login_days, [])

    def test_email_is_normalized(self):
        user = User.objects.create_user(
            username="grace", email="Grace@Example.COM", password="s3cure-pass"
        )
        self.assertEqual(user.email, "Grace@example.com")

    def test_password_uses_django_hashing(self):
        user = User.objects.create_user(username="lin", password="s3cure-pass")
        self.assertNotEqual(user.password, "s3cure-pass")
        self.assertTrue(user.check_password("s3cure-pass"))

    @override_settings(
        PASSWORD_HASHERS=["django.contrib.auth.hashers.PBKDF2PasswordHasher"]
    )
    def test_production_password_hasher_remains_usable(self):
        user = User.objects.create_user(username="hash", password="s3cure-pass")
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))

    def test_scores_validator_rejects_non_numeric(self):
        user = User.objects.create_user(username="ada", password="s3cure-pass")
        profile = user.profile
        profile.scores = {"morning-greeting": "high"}
        with self.assertRaises(ValidationError):
            profile.save()

    def test_login_days_validator_rejects_bad_format(self):
        user = User.objects.create_user(username="ada", password="s3cure-pass")
        profile = user.profile
        profile.login_days = ["14-10-2026"]
        with self.assertRaises(ValidationError):
            profile.save()
