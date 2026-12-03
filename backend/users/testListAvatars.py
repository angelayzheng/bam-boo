from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from users.adapters.avatarAssetUrls import DjangoAvatarAssetUrlResolver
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


class RecordingOutput:
    def __init__(self):
        self.successes = []

    def prepare_success_view(self, output):
        self.successes.append(output)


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
    def test_interactor_builds_the_domain_catalog_with_asset_urls(self):
        assets = FakeAssets()
        output = RecordingOutput()
        interactor = ListAvatarsInteractor(assets=assets, presenter=output)

        interactor.execute()

        self.assertEqual(len(output.successes), 1)
        catalog = output.successes[0]
        self.assertEqual(catalog.version, AVATAR_CATALOG_VERSION)
        self.assertEqual(catalog.default, DEFAULT_AVATAR)
        self.assertEqual(
            [(avatar.id, avatar.label) for avatar in catalog.avatars],
            [(avatar.id, avatar.label) for avatar in AVATAR_CATALOG],
        )
        self.assertEqual(catalog.fallback.label, AVATAR_FALLBACK_LABEL)
        self.assertEqual(
            assets.calls,
            [("avatar", avatar.id, AVATAR_CATALOG_VERSION) for avatar in AVATAR_CATALOG]
            + [("fallback", AVATAR_CATALOG_VERSION)],
        )

    def test_presenter_serializes_the_catalog(self):
        presenter = ListAvatarsPresenter()
        interactor = ListAvatarsInteractor(assets=FakeAssets(), presenter=presenter)

        ListAvatarsController(interactor).execute()

        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(
            presenter.response_body,
            {
                "version": AVATAR_CATALOG_VERSION,
                "default": DEFAULT_AVATAR,
                "avatars": [
                    {
                        "id": avatar.id,
                        "label": avatar.label,
                        "asset_url": (
                            f"/static/users/avatars/{avatar.id}.svg"
                            f"?v={AVATAR_CATALOG_VERSION}"
                        ),
                    }
                    for avatar in AVATAR_CATALOG
                ],
                "fallback": {
                    "label": AVATAR_FALLBACK_LABEL,
                    "asset_url": (
                        "/static/users/avatars/fallback.svg"
                        f"?v={AVATAR_CATALOG_VERSION}"
                    ),
                },
            },
        )


class ListAvatarsApiTests(TestCase):
    def test_catalog_endpoint_is_public_cached_and_safe_only(self):
        response = self.client.get("/api/avatars/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("public", response["Cache-Control"])
        self.assertIn("max-age=60", response["Cache-Control"])
        payload = response.json()
        self.assertEqual(payload["version"], AVATAR_CATALOG_VERSION)
        self.assertEqual(payload["default"], DEFAULT_AVATAR)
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

    def test_every_catalog_entry_has_a_static_asset(self):
        for avatar in AVATAR_CATALOG:
            with self.subTest(avatar=avatar.id):
                self.assertIsNotNone(finders.find(f"users/avatars/{avatar.id}.svg"))
        self.assertIsNotNone(finders.find("users/avatars/fallback.svg"))

    def test_catalog_invariants_are_consistent(self):
        ids = [avatar.id for avatar in AVATAR_CATALOG]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), set(AVATAR_IDS))
        self.assertTrue(all(avatar.label.strip() for avatar in AVATAR_CATALOG))
        self.assertIn(DEFAULT_AVATAR, AVATAR_IDS)

    def test_model_and_admin_use_the_domain_catalog(self):
        field = UserProfile._meta.get_field("avatar")
        self.assertIsNone(field.choices)
        self.assertEqual(field.default, DEFAULT_AVATAR)
        self.assertIn(validate_avatar, field.validators)
        self.assertEqual(
            list(UserProfileAdminForm.base_fields["avatar"].choices),
            [(avatar.id, avatar.label) for avatar in AVATAR_CATALOG],
        )

    def test_model_rejects_an_avatar_outside_the_catalog(self):
        user = User.objects.create_user(username="ada", password="s3cure-pass")
        profile = user.profile
        profile.avatar = "not-an-avatar"

        with self.assertRaises(ValidationError):
            profile.save()

    def test_django_asset_resolver_builds_root_relative_versioned_urls(self):
        resolver = DjangoAvatarAssetUrlResolver()

        self.assertEqual(
            resolver.avatar_url("summer", version="1"),
            "/static/users/avatars/summer.svg?v=1",
        )
        self.assertEqual(
            resolver.fallback_url(version="1"),
            "/static/users/avatars/fallback.svg?v=1",
        )
