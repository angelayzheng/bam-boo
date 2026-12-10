from typing import Protocol

from .OutputData import SignUpOutputData


class SignUpOutputBoundary(Protocol):
    def present(self, output: SignUpOutputData) -> None: ...
