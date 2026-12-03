from users.domain.avatar import (
    AVATAR_CATALOG,
    AVATAR_CATALOG_VERSION,
    AVATAR_FALLBACK_LABEL,
    DEFAULT_AVATAR,
)
from users.useCases.ports import AvatarAssetUrlResolver

from .InputBoundary import ListAvatarsInputBoundary
from .OutputBoundary import ListAvatarsOutputBoundary
from .OutputData import (
    AvatarFallbackOutputData,
    AvatarOutputData,
    ListAvatarsOutputData,
)


class ListAvatarsInteractor(ListAvatarsInputBoundary):
    def __init__(
        self,
        *,
        assets: AvatarAssetUrlResolver,
        presenter: ListAvatarsOutputBoundary,
    ):
        self._assets = assets
        self._presenter = presenter

    def execute(self) -> None:
        version = AVATAR_CATALOG_VERSION
        avatars = tuple(
            AvatarOutputData(
                id=avatar.id,
                label=avatar.label,
                asset_url=self._assets.avatar_url(avatar.id, version=version),
            )
            for avatar in AVATAR_CATALOG
        )
        self._presenter.prepare_success_view(
            ListAvatarsOutputData(
                version=version,
                default=DEFAULT_AVATAR,
                avatars=avatars,
                fallback=AvatarFallbackOutputData(
                    label=AVATAR_FALLBACK_LABEL,
                    asset_url=self._assets.fallback_url(version=version),
                ),
            )
        )
