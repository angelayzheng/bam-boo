from unittest import TestCase

from users.domain.avatar import (
    AVATAR_CATALOG,
    AVATAR_IDS,
    DEFAULT_AVATAR,
)


class AvatarDomainTests(TestCase):
    def test_catalog_ids_and_labels_are_unique_and_complete(self):
        ids = [avatar.id for avatar in AVATAR_CATALOG]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), set(AVATAR_IDS))
        self.assertTrue(all(avatar.label.strip() for avatar in AVATAR_CATALOG))
        self.assertIn(DEFAULT_AVATAR, AVATAR_IDS)
