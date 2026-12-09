from users.useCases.getLeaderboard.OutputBoundary import GetLeaderboardOutputBoundary
from users.useCases.getLeaderboard.OutputData import GetLeaderboardOutputData


class GetLeaderboardPresenter(GetLeaderboardOutputBoundary):
    def __init__(self):
        self.response_body: dict = {}
        self.status_code = 200

    def prepare_success_view(self, output_data: GetLeaderboardOutputData) -> None:
        self.response_body = {
            "leaderboard": [
                {
                    "user_id": entry.user_id,
                    "username": entry.username,
                    "avatar": entry.avatar,
                    "total_score": entry.total_score,
                }
                for entry in output_data.entries
            ]
        }
        self.status_code = 200
