from datetime import date

from challenges.useCases.searchChallenges.InputBoundary import (
    SearchChallengesInputBoundary,
)
from challenges.useCases.searchChallenges.InputData import SearchChallengesInputData
from challenges.useCases.searchChallenges.Errors import INVALID_DIFFICULTY_FILTER
from challenges.useCases.searchChallenges.OutputBoundary import (
    SearchChallengesOutputBoundary,
)
from challenges.useCases.searchChallenges.OutputData import SearchChallengesFailureData


class SearchChallengesController:
    def __init__(
        self,
        interactor: SearchChallengesInputBoundary,
        presenter: SearchChallengesOutputBoundary,
    ):
        self._interactor = interactor
        self._presenter = presenter

    def execute(
        self,
        *,
        name: str = "",
        category: str = "",
        raw_date: str = "",
        raw_difficulty: str = "",
    ) -> None:
        try:
            challenge_date = date.fromisoformat(raw_date) if raw_date else None
            if challenge_date is not None and raw_date != challenge_date.isoformat():
                raise ValueError("Date must use YYYY-MM-DD.")
        except ValueError:
            self._presenter.prepare_fail_view(
                SearchChallengesFailureData("Invalid date filter; expected YYYY-MM-DD.")
            )
            return
        try:
            difficulty = int(raw_difficulty) if raw_difficulty else None
        except ValueError:
            self._presenter.prepare_fail_view(
                SearchChallengesFailureData(INVALID_DIFFICULTY_FILTER)
            )
            return
        self._interactor.execute(
            SearchChallengesInputData(
                name=name,
                category=category,
                challenge_date=challenge_date,
                difficulty=difficulty,
            )
        )
