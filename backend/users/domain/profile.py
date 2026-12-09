from collections.abc import Mapping
from dataclasses import dataclass, field

from users.domain.avatar import DEFAULT_AVATAR, is_avatar_id


@dataclass(slots=True)
class Profile:
    user_id: int
    username: str
    avatar: str = DEFAULT_AVATAR
    team: str | None = None
    scores: dict[str, int] = field(default_factory=dict)
    record_id: int | None = None

    def __post_init__(self):
        if not isinstance(self.user_id, int) or isinstance(self.user_id, bool):
            raise ValueError("Profile user ID must be an integer.")
        if self.record_id is not None and (
            isinstance(self.record_id, bool) or not isinstance(self.record_id, int)
        ):
            raise ValueError("Profile record ID must be an integer or null.")
        if not isinstance(self.username, str) or not self.username.strip():
            raise ValueError("Profile username must not be empty.")
        if not is_avatar_id(self.avatar):
            raise ValueError("Profile avatar must be a supported avatar ID.")
        if not isinstance(self.scores, Mapping):
            raise ValueError("Profile scores must be a mapping.")
        self.scores = dict(self.scores)
        for challenge_slug, score in self.scores.items():
            if not isinstance(challenge_slug, str) or not challenge_slug.strip():
                raise ValueError("Score challenge slugs must not be empty.")
            _validate_score(score)

    @property
    def total_score(self):
        return sum(self.scores.values())

    def add_score(self, challenge_slug, score):
        if not isinstance(challenge_slug, str) or not challenge_slug.strip():
            raise ValueError("Score challenge slug must not be empty.")
        _validate_score(score)
        self.scores[challenge_slug] = max(self.scores.get(challenge_slug, 0), score)


def _validate_score(score):
    if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 3:
        raise ValueError("Score must be a whole number between 0 and 3.")
