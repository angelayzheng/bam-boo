from typing import Protocol


class ListGroupsInputBoundary(Protocol):
    def execute(self) -> None: ...
