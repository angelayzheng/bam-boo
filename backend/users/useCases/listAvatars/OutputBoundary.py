from typing import Protocol

from .OutputData import ListAvatarsOutputData


class ListAvatarsOutputBoundary(Protocol):
    def prepare_success_view(self, output_data: ListAvatarsOutputData) -> None: ...
