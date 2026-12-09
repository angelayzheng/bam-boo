from unittest import TestCase
from unittest.mock import Mock

from users.adapters.getLeaderboard.Controller import GetLeaderboardController
from users.adapters.getLeaderboard.Presenter import GetLeaderboardPresenter
from users.useCases.getLeaderboard.OutputData import GetLeaderboardOutputData
from users.useCases.leaderboardData import LeaderboardEntryData


class GetLeaderboardPresenterTests(TestCase):
    def test_preserves_response_contract(self):
        entries = (
            LeaderboardEntryData(7, "ada", "summer", 3),
            LeaderboardEntryData(8, "grace", "spring", 2),
        )
        presenter = GetLeaderboardPresenter()

        presenter.prepare_success_view(GetLeaderboardOutputData(entries=entries))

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
        presenter = GetLeaderboardPresenter()

        presenter.prepare_success_view(GetLeaderboardOutputData(entries=()))

        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(presenter.response_body, {"leaderboard": []})

    def test_controller_dispatches_to_the_interactor(self):
        interactor = Mock()
        controller = GetLeaderboardController(interactor)

        controller.execute()

        interactor.execute.assert_called_once_with()
