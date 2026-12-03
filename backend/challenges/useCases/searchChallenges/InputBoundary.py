from typing import Protocol

from .InputData import SearchChallengesInputData


class SearchChallengesInputBoundary(Protocol):
    def execute(self, input_data: SearchChallengesInputData) -> None: ...
