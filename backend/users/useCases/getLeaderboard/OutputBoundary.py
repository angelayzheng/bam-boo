from typing import Protocol

from .OutputData import GetLeaderboardOutputData


class GetLeaderboardOutputBoundary(Protocol):
    def prepare_success_view(self, output_data: GetLeaderboardOutputData) -> None: ...
