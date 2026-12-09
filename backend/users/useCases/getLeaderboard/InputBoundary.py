from typing import Protocol


class GetLeaderboardInputBoundary(Protocol):
    def execute(self) -> None: ...
