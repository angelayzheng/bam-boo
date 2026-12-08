from users.useCases.ports import LeaderboardRepository

from .InputBoundary import GetLeaderboardInputBoundary
from .OutputBoundary import GetLeaderboardOutputBoundary
from .OutputData import GetLeaderboardOutputData


class GetLeaderboardInteractor(GetLeaderboardInputBoundary):
    LIMIT = 10

    def __init__(
        self,
        *,
        leaderboard: LeaderboardRepository,
        presenter: GetLeaderboardOutputBoundary,
    ):
        self._leaderboard = leaderboard
        self._presenter = presenter

    def execute(self) -> None:
        entries = self._leaderboard.list_top(self.LIMIT)
        self._presenter.prepare_success_view(
            GetLeaderboardOutputData(entries=tuple(entries))
        )
