from typing import Protocol

from .OutputData import ListGroupsOutputData


class ListGroupsOutputBoundary(Protocol):
    def prepare_success_view(self, output_data: ListGroupsOutputData) -> None: ...
