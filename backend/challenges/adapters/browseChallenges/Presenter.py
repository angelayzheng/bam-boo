"""Presenter for the browse-challenges use case.

Turns BrowseChallengesOutputData into a JSON-ready body and HTTP status.
Implements the output boundary.
"""

from challenges.useCases.browseChallenges.OutputBoundary import (
    BrowseChallengesOutputBoundary,
)


class BrowseChallengesPresenter(BrowseChallengesOutputBoundary):
    def __init__(self):
        self.response_body: dict | None = None
        self.status_code: int = 200

    def prepare_success_view(self, output):
        self.status_code = 200
        self.response_body = {
            "year": output.year,
            "month": output.month,
            "days": [
                {
                    "date": d.date.isoformat(),
                    "status": d.status,
                    "stars": d.stars,
                    "slug": d.slug,
                    "name": d.name,
                    "difficulty": d.difficulty,
                    "category": d.category,
                    "playable": d.playable,
                }
                for d in output.days
            ],
        }

    def prepare_fail_view(self, message):
        self.status_code = 400
        self.response_body = {"detail": message}
