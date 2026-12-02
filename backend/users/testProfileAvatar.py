from types import SimpleNamespace
from unittest import TestCase

from users.adapters.profileAvatar import profile_avatar
from users.domain.avatar import DEFAULT_AVATAR


class ProfileAvatarTests(TestCase):
    def test_reads_valid_avatars_and_normalizes_missing_or_invalid_values(self):
        self.assertEqual(
            profile_avatar(SimpleNamespace(profile=SimpleNamespace(avatar="spring"))),
            "spring",
        )
        self.assertEqual(profile_avatar(SimpleNamespace()), DEFAULT_AVATAR)
        self.assertEqual(
            profile_avatar(SimpleNamespace(profile=SimpleNamespace(avatar="unicorn"))),
            DEFAULT_AVATAR,
        )
