from dataclasses import dataclass
from enum import Enum

from users.useCases.ports import AuthenticatedAccount


class SignUpOutcome(Enum):
    CREATED = "created"
    INVALID_INPUT = "invalid_input"
    SESSION_FAILED = "session_failed"


@dataclass(frozen=True, slots=True)
class SignUpOutputData:
    outcome: SignUpOutcome
    account: AuthenticatedAccount | None = None
    errors: dict[str, list[str]] | None = None
