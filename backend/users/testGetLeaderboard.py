from unittest import TestCase

from users.adapters.getLeaderboard.Controller import GetLeaderboardController
from users.adapters.getLeaderboard.Presenter import GetLeaderboardPresenter
from users.useCases.getLeaderboard.Interactor import GetLeaderboardInteractor
from users.useCases.leaderboardData import LeaderboardEntryData


class FakeLeaderboard:
    def __init__(self, entries):
        self.entries = entries
        self.limits = []

    def list_top(self, limit):
        self.limits.append(limit)
        return self.entries[:limit]


class GetLeaderboardTests(TestCase):
    def test_interactor_requests_ten_and_preserves_response_contract(self):
        entries = [
            LeaderboardEntryData(7, "ada", "summer", 3),
            LeaderboardEntryData(8, "grace", "spring", 2),
        ]
        repository = FakeLeaderboard(entries)
        presenter = GetLeaderboardPresenter()
        controller = GetLeaderboardController(
            GetLeaderboardInteractor(leaderboard=repository, presenter=presenter)
        )

        controller.execute()

        self.assertEqual(repository.limits, [10])
        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(
            presenter.response_body,
            {
                "leaderboard": [
                    {
                        "user_id": 7,
                        "username": "ada",
                        "avatar": "summer",
                        "total_score": 3,
                    },
                    {
                        "user_id": 8,
                        "username": "grace",
                        "avatar": "spring",
                        "total_score": 2,
                    },
                ]
            },
        )

    def test_empty_leaderboard_has_empty_array(self):
        repository = FakeLeaderboard([])
        presenter = GetLeaderboardPresenter()
        controller = GetLeaderboardController(
            GetLeaderboardInteractor(leaderboard=repository, presenter=presenter)
        )

        controller.execute()

        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(presenter.response_body, {"leaderboard": []})
