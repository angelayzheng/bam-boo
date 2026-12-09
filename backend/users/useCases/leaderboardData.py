from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LeaderboardEntryData:
    user_id: int
    username: str
    avatar: str
    total_score: int
