from dataclasses import dataclass
from enum import Enum

from users.useCases.ports import AuthenticatedAccount


class LogInOutcome(Enum):
    AUTHENTICATED = "authenticated"
    INVALID_CREDENTIALS = "invalid_credentials"
    SESSION_FAILED = "session_failed"


@dataclass(frozen=True, slots=True)
class LogInOutputData:
    outcome: LogInOutcome
    account: AuthenticatedAccount | None = None
