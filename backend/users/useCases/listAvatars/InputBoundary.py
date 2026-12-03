from typing import Protocol


class ListAvatarsInputBoundary(Protocol):
    def execute(self) -> None: ...
