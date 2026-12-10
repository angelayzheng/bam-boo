from typing import Protocol

from .OutputData import LogInOutputData


class LogInOutputBoundary(Protocol):
    def present(self, output: LogInOutputData) -> None: ...
