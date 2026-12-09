from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError
from django.test import TestCase

from users.domain.avatar import AVATAR_CATALOG, DEFAULT_AVATAR
from users.forms import UserProfileAdminForm
from users.models import UserProfile, validate_avatar


class AvatarAdapterTests(TestCase):
    def test_catalog_assets_exist(self):
        for avatar in AVATAR_CATALOG:
            self.assertIsNotNone(finders.find(f"users/avatars/{avatar.id}.svg"))
        self.assertIsNotNone(finders.find("users/avatars/fallback.svg"))

    def test_model_and_admin_use_the_domain_catalog(self):
        field = UserProfile._meta.get_field("avatar")
        self.assertEqual((field.choices, field.default), (None, DEFAULT_AVATAR))
        self.assertIn(validate_avatar, field.validators)
        self.assertEqual(
            list(UserProfileAdminForm.base_fields["avatar"].choices),
            [(avatar.id, avatar.label) for avatar in AVATAR_CATALOG],
        )
        user = User.objects.create_user(username="ada", password="s3cure-pass")
        user.profile.avatar = "not-an-avatar"
        with self.assertRaises(ValidationError):
            user.profile.save()
