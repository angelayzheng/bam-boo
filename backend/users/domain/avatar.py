from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AvatarDefinition:
    id: str
    label: str


AVATAR_CATALOG = (
    AvatarDefinition("fox", "Fox"),
    AvatarDefinition("owl", "Owl"),
    AvatarDefinition("bear", "Bear"),
    AvatarDefinition("cat", "Cat"),
    AvatarDefinition("robot", "Robot"),
    AvatarDefinition("ghost", "Ghost"),
)

AVATAR_IDS = frozenset(avatar.id for avatar in AVATAR_CATALOG)
DEFAULT_AVATAR = AVATAR_CATALOG[0].id
AVATAR_CATALOG_VERSION = "1"


def is_avatar_id(value):
    return isinstance(value, str) and value in AVATAR_IDS
