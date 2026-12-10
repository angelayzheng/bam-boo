from unittest import TestCase

from users.adapters.signUp.Presenter import SignUpPresenter
from users.useCases.ports import AuthenticatedAccount
from users.useCases.signUp.OutputData import SignUpOutcome, SignUpOutputData


class SignUpPresenterTests(TestCase):
    def test_session_failure_preserves_503_and_error_body(self):
        tokens = []
        presenter = SignUpPresenter(lambda: tokens.append(True) or "token")
        errors = {
            "detail": [
                "Account created, but sign-in could not be completed. "
                "Please sign in."
            ]
        }

        presenter.present(SignUpOutputData(SignUpOutcome.SESSION_FAILED, errors=errors))

        self.assertEqual(presenter.status_code, 503)
        self.assertEqual(presenter.response_body, {"errors": errors})
        self.assertEqual(tokens, [])

    def test_success_returns_account_and_csrf_token(self):
        account = AuthenticatedAccount(7, "ada", "ada@example.com", "spring")
        presenter = SignUpPresenter(lambda: "token")

        presenter.present(SignUpOutputData(SignUpOutcome.CREATED, account=account))

        self.assertEqual(presenter.status_code, 201)
        self.assertEqual(
            presenter.response_body,
            {
                "user": {
                    "id": 7,
                    "username": "ada",
                    "email": "ada@example.com",
                    "avatar": "spring",
                },
                "csrfToken": "token",
            },
        )
