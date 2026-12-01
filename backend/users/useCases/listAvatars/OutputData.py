from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AvatarOutputData:
    id: str
    label: str
    asset_url: str


@dataclass(frozen=True, slots=True)
class AvatarFallbackOutputData:
    label: str
    asset_url: str


@dataclass(frozen=True, slots=True)
class ListAvatarsOutputData:
    version: str
    default: str
    avatars: tuple[AvatarOutputData, ...]
    fallback: AvatarFallbackOutputData
