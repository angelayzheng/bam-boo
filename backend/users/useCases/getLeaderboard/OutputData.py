from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LeaderboardEntryOutputData:
    user_id: int
    username: str
    avatar: str
    total_score: int


@dataclass(frozen=True, slots=True)
class GetLeaderboardOutputData:
    entries: tuple[LeaderboardEntryOutputData, ...]
