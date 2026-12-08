import re
from typing import Any

from play.useCases.manageChallengeRun.InputBoundary import (
    ManageChallengeRunInputBoundary,
)
from play.useCases.manageChallengeRun.InputData import (
    ChallengeRunInputData,
    ChooseResponseInputData,
    StartChallengeRunInputData,
    SubmitActionInputData,
    SubmitToneInputData,
)
from play.useCases.manageChallengeRun.OutputBoundary import (
    ManageChallengeRunOutputBoundary,
)
from play.useCases.manageChallengeRun.OutputData import (
    PlayFailureData,
    PlayFailureReason,
)

MAX_ANSWER_LENGTH = 200


class ChallengeRunController:
    def __init__(
        self,
        interactor: ManageChallengeRunInputBoundary,
        presenter: ManageChallengeRunOutputBoundary,
    ):
        self._interactor = interactor
        self._presenter = presenter

    def start_challenge(self, slug: str, user_id: int | None, payload: Any) -> None:
        if payload != {}:
            self._invalid("Expected an empty JSON object.")
            return
        self._interactor.start_challenge(
            StartChallengeRunInputData(challenge_slug=slug, user_id=user_id)
        )

    def get_run(self, run_id: str, user_id: int | None) -> None:
        self._interactor.get_run(ChallengeRunInputData(run_id=run_id, user_id=user_id))

    def submit_tone(self, run_id: str, user_id: int | None, payload: Any) -> None:
        answer = self._string_field(payload, "answer")
        if answer is None:
            return
        if len(answer) > MAX_ANSWER_LENGTH:
            self._invalid(f"answer must be at most {MAX_ANSWER_LENGTH} characters.")
            return
        self._interactor.submit_tone(
            SubmitToneInputData(run_id=run_id, user_id=user_id, answer=answer)
        )

    def choose_response(self, run_id: str, user_id: int | None, payload: Any) -> None:
        choice_id = self._string_field(payload, "choice_id")
        if choice_id is None:
            return
        if not re.fullmatch(r"[0-9]{1,4}", choice_id):
            self._invalid("The selected choice is unavailable.")
            return
        self._interactor.choose_response(
            ChooseResponseInputData(run_id=run_id, user_id=user_id, choice_id=choice_id)
        )

    def continue_conversation(
        self, run_id: str, user_id: int | None, payload: Any
    ) -> None:
        if payload != {}:
            self._invalid("Expected an empty JSON object.")
            return
        self._interactor.continue_conversation(
            ChallengeRunInputData(run_id=run_id, user_id=user_id)
        )

    def submit_action(self, run_id: str, user_id: int | None, payload: Any) -> None:
        answer = self._string_field(payload, "answer")
        if answer is None:
            return
        if len(answer) > MAX_ANSWER_LENGTH:
            self._invalid(f"answer must be at most {MAX_ANSWER_LENGTH} characters.")
            return
        self._interactor.submit_action(
            SubmitActionInputData(run_id=run_id, user_id=user_id, answer=answer)
        )

    def invalid_input(self, message: str) -> None:
        self._invalid(message)

    def _string_field(self, payload: Any, field: str) -> str | None:
        if not isinstance(payload, dict):
            self._invalid("Expected a JSON object.")
            return None
        extra_fields = sorted(set(payload) - {field})
        if extra_fields:
            self._invalid(f"Unexpected field: {extra_fields[0]}.")
            return None
        if not isinstance(payload.get(field), str):
            self._invalid(f"{field} must be a string.")
            return None
        return payload[field]

    def _invalid(self, message: str) -> None:
        self._presenter.prepare_fail_view(
            PlayFailureData(PlayFailureReason.INVALID_INPUT, message)
        )
