from collections.abc import Callable

from users.adapters.accountBody import account_body
from users.useCases.signUp.OutputData import SignUpOutcome, SignUpOutputData


class SignUpPresenter:
    _STATUS_CODES = {
        SignUpOutcome.CREATED: 201,
        SignUpOutcome.INVALID_INPUT: 400,
        SignUpOutcome.SESSION_FAILED: 503,
    }

    def __init__(self, csrf_token: Callable[[], str]):
        self._csrf_token = csrf_token
        self.response_body: dict = {}
        self.status_code = 201

    def present(self, output: SignUpOutputData) -> None:
        self.status_code = self._STATUS_CODES[output.outcome]
        if output.account is None:
            self.response_body = {"errors": output.errors or {}}
            return
        self.response_body = {
            "user": _account_body(output.account),
            "csrfToken": self._csrf_token(),
        }


def _account_body(account) -> dict:
    return account_body(
        user_id=account.user_id,
        username=account.username,
        email=account.email,
        avatar=account.avatar,
    )
