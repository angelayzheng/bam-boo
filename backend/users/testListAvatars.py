from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from users.adapters.listAvatars.Controller import ListAvatarsController
from users.adapters.listAvatars.Presenter import ListAvatarsPresenter
from users.domain.avatar import (
    AVATAR_CATALOG,
    AVATAR_CATALOG_VERSION,
    AVATAR_FALLBACK_LABEL,
    AVATAR_IDS,
    DEFAULT_AVATAR,
)
from users.forms import UserProfileAdminForm
from users.models import UserProfile, validate_avatar
from users.useCases.listAvatars.Interactor import ListAvatarsInteractor


class FakeAssets:
    def __init__(self):
        self.calls = []

    def avatar_url(self, avatar_id, *, version):
        self.calls.append(("avatar", avatar_id, version))
        return f"/static/users/avatars/{avatar_id}.svg?v={version}"

    def fallback_url(self, *, version):
        self.calls.append(("fallback", version))
        return f"/static/users/avatars/fallback.svg?v={version}"


class ListAvatarsUseCaseTests(SimpleTestCase):
    def test_builds_catalog_with_versioned_assets(self):
        assets, presenter = FakeAssets(), ListAvatarsPresenter()
        ListAvatarsController(
            ListAvatarsInteractor(assets=assets, presenter=presenter)
        ).execute()
        body = presenter.response_body
        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(
            (body["version"], body["default"]), (AVATAR_CATALOG_VERSION, DEFAULT_AVATAR)
        )
        self.assertEqual(
            [(avatar["id"], avatar["label"]) for avatar in body["avatars"]],
            [(avatar.id, avatar.label) for avatar in AVATAR_CATALOG],
        )
        self.assertEqual(body["fallback"]["label"], AVATAR_FALLBACK_LABEL)
        self.assertTrue(
            all(
                f"?v={AVATAR_CATALOG_VERSION}" in a["asset_url"]
                for a in body["avatars"]
            )
        )
        self.assertEqual(
            assets.calls,
            [("avatar", avatar.id, AVATAR_CATALOG_VERSION) for avatar in AVATAR_CATALOG]
            + [("fallback", AVATAR_CATALOG_VERSION)],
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

    def test_catalog_assets_and_invariants_hold(self):
        ids = [avatar.id for avatar in AVATAR_CATALOG]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), set(AVATAR_IDS))
        self.assertTrue(all(avatar.label.strip() for avatar in AVATAR_CATALOG))
        self.assertIn(DEFAULT_AVATAR, AVATAR_IDS)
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
