from typing import Protocol

from .OutputData import LogOutOutputData


class LogOutOutputBoundary(Protocol):
    def present(self, output: LogOutOutputData) -> None: ...
