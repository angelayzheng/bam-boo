from dataclasses import dataclass

from users.domain.avatar import DEFAULT_AVATAR


@dataclass(frozen=True, slots=True)
class GetCurrentUserOutputData:
    user_id: int
    username: str
    email: str
    avatar: str = DEFAULT_AVATAR
