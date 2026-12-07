"""Controller for the browse-challenges use case.

Turns raw query-string values into BrowseChallengesInputData and calls the
interactor. Bad input is reported through the presenter.
"""

from challenges.useCases.browseChallenges.InputBoundary import (
    BrowseChallengesInputBoundary,
)
from challenges.useCases.browseChallenges.InputData import BrowseChallengesInputData
from challenges.useCases.browseChallenges.OutputBoundary import (
    BrowseChallengesOutputBoundary,
)


class BrowseChallengesController:
    def __init__(
        self,
        interactor: BrowseChallengesInputBoundary,
        presenter: BrowseChallengesOutputBoundary,
    ):
        self._interactor = interactor
        self._presenter = presenter

    def execute(self, *, raw_year: str, raw_month: str, user_id: int | None) -> None:
        try:
            year = int(raw_year)
            month = int(raw_month)
        except ValueError:
            self._presenter.prepare_fail_view("year and month are required integers.")
            return
        self._interactor.execute(
            BrowseChallengesInputData(year=year, month=month, user_id=user_id)
        )
