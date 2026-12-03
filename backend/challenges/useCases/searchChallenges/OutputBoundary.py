from typing import Protocol

from .OutputData import SearchChallengesFailureData, SearchChallengesOutputData


class SearchChallengesOutputBoundary(Protocol):
    def prepare_success_view(self, output_data: SearchChallengesOutputData) -> None: ...

    def prepare_fail_view(self, failure: SearchChallengesFailureData) -> None: ...
