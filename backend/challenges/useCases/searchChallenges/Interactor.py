from challenges.domain.challenge import CHALLENGE_CATEGORIES
from challenges.domain.challengeSearch import name_match_score
from challenges.useCases.ports import ChallengeRepository

from .InputBoundary import SearchChallengesInputBoundary
from .InputData import SearchChallengesInputData
from .OutputBoundary import SearchChallengesOutputBoundary
from .OutputData import (
    ChallengeSummaryData,
    SearchChallengesFailureData,
    SearchChallengesOutputData,
)


class SearchChallengesInteractor(SearchChallengesInputBoundary):
    def __init__(
        self,
        *,
        challenges: ChallengeRepository,
        presenter: SearchChallengesOutputBoundary,
    ):
        self._challenges = challenges
        self._presenter = presenter

    def execute(self, input_data: SearchChallengesInputData) -> None:
        if input_data.category and input_data.category not in CHALLENGE_CATEGORIES:
            self._presenter.prepare_fail_view(
                SearchChallengesFailureData("Invalid category filter.")
            )
            return
        if input_data.difficulty is not None and not 1 <= input_data.difficulty <= 5:
            self._presenter.prepare_fail_view(
                SearchChallengesFailureData(
                    "Invalid difficulty filter; expected an integer from 1 to 5."
                )
            )
            return

        matches = [
            challenge
            for challenge in self._challenges.list()
            if (not input_data.category or challenge.category == input_data.category)
            and (
                input_data.challenge_date is None
                or challenge.challenge_date == input_data.challenge_date
            )
            and (
                input_data.difficulty is None
                or challenge.difficulty == input_data.difficulty
            )
        ]
        if input_data.name.strip():
            scored = [
                (score, challenge)
                for challenge in matches
                if (score := name_match_score(challenge.name, input_data.name))
                is not None
            ]
            scored.sort(
                key=lambda pair: (
                    -pair[0][0],
                    -pair[0][1],
                    -pair[1].challenge_date.toordinal(),
                    pair[1].name.casefold(),
                )
            )
            matches = [challenge for _, challenge in scored]

        self._presenter.prepare_success_view(
            SearchChallengesOutputData(
                challenges=tuple(
                    ChallengeSummaryData(
                        name=challenge.name,
                        slug=challenge.slug,
                        challenge_date=challenge.challenge_date,
                        difficulty=challenge.difficulty,
                        category=challenge.category,
                    )
                    for challenge in matches
                )
            )
        )
