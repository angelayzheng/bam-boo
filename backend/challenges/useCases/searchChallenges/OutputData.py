from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class ChallengeSummaryData:
    name: str
    slug: str
    challenge_date: date
    difficulty: int
    category: str


@dataclass(frozen=True, slots=True)
class SearchChallengesOutputData:
    challenges: tuple[ChallengeSummaryData, ...]


@dataclass(frozen=True, slots=True)
class SearchChallengesFailureData:
    message: str
