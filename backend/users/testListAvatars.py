from unittest import TestCase

from users.domain.avatar import AVATAR_CATALOG, AVATAR_CATALOG_VERSION, DEFAULT_AVATAR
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


class RecordingOutput:
    def __init__(self):
        self.successes = []

    def prepare_success_view(self, output_data):
        self.successes.append(output_data)


class ListAvatarsInteractorTests(TestCase):
    def test_builds_catalog_with_versioned_assets(self):
        assets, output = FakeAssets(), RecordingOutput()
        ListAvatarsInteractor(assets=assets, presenter=output).execute()
        result = output.successes[0]
        self.assertEqual(
            (result.version, result.default),
            (AVATAR_CATALOG_VERSION, DEFAULT_AVATAR),
        )
        self.assertEqual(
            [(avatar.id, avatar.label) for avatar in result.avatars],
            [(avatar.id, avatar.label) for avatar in AVATAR_CATALOG],
        )
        self.assertEqual(
            result.fallback.asset_url,
            f"/static/users/avatars/fallback.svg?v={AVATAR_CATALOG_VERSION}",
        )
        self.assertTrue(
            all(
                f"?v={AVATAR_CATALOG_VERSION}" in avatar.asset_url
                for avatar in result.avatars
            )
        )
        self.assertEqual(
            assets.calls,
            [("avatar", avatar.id, AVATAR_CATALOG_VERSION) for avatar in AVATAR_CATALOG]
            + [("fallback", AVATAR_CATALOG_VERSION)],
        )
