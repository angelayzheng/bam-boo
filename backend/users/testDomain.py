from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import UserProfile


class UserProfileModelTests(TestCase):
    def test_profile_defaults_email_normalization_and_password_hashing(self):
        user = User.objects.create_user(
            username="ada", email="Ada@Example.com", password="s3cure-pass"
        )
        profile = UserProfile.objects.get(user=user)
        self.assertEqual(
            (profile.avatar, profile.scores, profile.total_score),
            ("summer", {}, 0),
        )
        self.assertEqual(user.email, "Ada@example.com")
        self.assertNotEqual(user.password, "s3cure-pass")
        self.assertTrue(user.check_password("s3cure-pass"))

    def test_validators_reject_bad_scores(self):
        user = User.objects.create_user(username="ada", password="s3cure-pass")
        profile = UserProfile.objects.get(user=user)
        profile.scores = {"morning-greeting": "high"}
        with self.assertRaises(ValidationError):
            profile.save()
