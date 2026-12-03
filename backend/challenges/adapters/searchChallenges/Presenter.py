from challenges.useCases.searchChallenges.OutputBoundary import (
    SearchChallengesOutputBoundary,
)
from challenges.useCases.searchChallenges.OutputData import (
    SearchChallengesFailureData,
    SearchChallengesOutputData,
)


class SearchChallengesPresenter(SearchChallengesOutputBoundary):
    def __init__(self):
        self.response_body: dict = {}
        self.status_code = 200

    def prepare_success_view(self, output_data: SearchChallengesOutputData) -> None:
        self.response_body = {
            "challenges": [
                {
                    "name": challenge.name,
                    "slug": challenge.slug,
                    "challenge_date": challenge.challenge_date.isoformat(),
                    "difficulty": challenge.difficulty,
                    "category": challenge.category,
                }
                for challenge in output_data.challenges
            ]
        }
        self.status_code = 200

    def prepare_fail_view(self, failure: SearchChallengesFailureData) -> None:
        self.response_body = {"detail": failure.message}
        self.status_code = 400
