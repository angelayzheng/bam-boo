from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AvatarDefinition:
    id: str
    label: str


AVATAR_CATALOG = (
    AvatarDefinition("spring", "Spring"),
    AvatarDefinition("summer", "Summer"),
    AvatarDefinition("autumn", "Autumn"),
    AvatarDefinition("harvest", "Harvest"),
    AvatarDefinition("winter", "Winter"),
    AvatarDefinition("wilted", "Wilted"),
)

AVATAR_IDS = frozenset(avatar.id for avatar in AVATAR_CATALOG)
DEFAULT_AVATAR = "summer"
AVATAR_FALLBACK_LABEL = "fallback"
AVATAR_CATALOG_VERSION = "2"


def is_avatar_id(value):
    return isinstance(value, str) and value in AVATAR_IDS
