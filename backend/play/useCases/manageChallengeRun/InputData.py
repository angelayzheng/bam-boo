from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StartChallengeRunInputData:
    challenge_slug: str
    user_id: int | None


@dataclass(frozen=True, slots=True)
class ChallengeRunInputData:
    run_id: str
    user_id: int | None


@dataclass(frozen=True, slots=True)
class SubmitToneInputData:
    run_id: str
    user_id: int | None
    answer: str


@dataclass(frozen=True, slots=True)
class ChooseResponseInputData:
    run_id: str
    user_id: int | None
    choice_id: str


@dataclass(frozen=True, slots=True)
class SubmitActionInputData:
    run_id: str
    user_id: int | None
    answer: str
