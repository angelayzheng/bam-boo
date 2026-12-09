from users.useCases.getLeaderboard.InputBoundary import GetLeaderboardInputBoundary


class GetLeaderboardController:
    def __init__(self, interactor: GetLeaderboardInputBoundary):
        self._interactor = interactor

    def execute(self) -> None:
        self._interactor.execute()
