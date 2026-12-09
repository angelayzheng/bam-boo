from typing import Protocol

from .InputData import (
    ChallengeRunInputData,
    ChooseResponseInputData,
    StartChallengeRunInputData,
    SubmitActionInputData,
    SubmitToneInputData,
)


class ManageChallengeRunInputBoundary(Protocol):
    def start_challenge(self, input_data: StartChallengeRunInputData) -> None: ...

    def get_run(self, input_data: ChallengeRunInputData) -> None: ...

    def submit_tone(self, input_data: SubmitToneInputData) -> None: ...

    def choose_response(self, input_data: ChooseResponseInputData) -> None: ...

    def continue_conversation(self, input_data: ChallengeRunInputData) -> None: ...

    def submit_action(self, input_data: SubmitActionInputData) -> None: ...
