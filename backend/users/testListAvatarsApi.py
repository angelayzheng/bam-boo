from django.test import TestCase

from users.domain.avatar import (
    AVATAR_CATALOG,
    AVATAR_CATALOG_VERSION,
    AVATAR_FALLBACK_LABEL,
    DEFAULT_AVATAR,
)


class ListAvatarsApiTests(TestCase):
    def test_catalog_endpoint_is_public_cached_and_safe_only(self):
        response = self.client.get("/api/avatars/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("public", response["Cache-Control"])
        self.assertIn("max-age=60", response["Cache-Control"])
        payload = response.json()
        self.assertEqual(
            (payload["version"], payload["default"]),
            (AVATAR_CATALOG_VERSION, DEFAULT_AVATAR),
        )
        self.assertEqual(
            [avatar["id"] for avatar in payload["avatars"]],
            [avatar.id for avatar in AVATAR_CATALOG],
        )
        self.assertEqual(payload["fallback"]["label"], AVATAR_FALLBACK_LABEL)
        for avatar in payload["avatars"]:
            self.assertTrue(
                avatar["asset_url"].startswith(
                    f"/static/users/avatars/{avatar['id']}.svg?v="
                )
            )
        self.assertEqual(self.client.head("/api/avatars/").status_code, 200)
        self.assertEqual(self.client.post("/api/avatars/").status_code, 405)
