from dataclasses import dataclass

from users.useCases.leaderboardData import LeaderboardEntryData


@dataclass(frozen=True, slots=True)
class GetLeaderboardOutputData:
    entries: tuple[LeaderboardEntryData, ...]
