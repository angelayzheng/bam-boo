from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class SearchChallengesInputData:
    name: str = ""
    category: str = ""
    challenge_date: date | None = None
    difficulty: int | None = None
