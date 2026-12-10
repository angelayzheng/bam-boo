from unittest import TestCase

from users.adapters.logIn.Presenter import LogInPresenter
from users.useCases.logIn.OutputData import LogInOutcome, LogInOutputData
from users.useCases.ports import AuthenticatedAccount


class LogInPresenterTests(TestCase):
    def test_failures_map_to_401_and_success_maps_to_200(self):
        account = AuthenticatedAccount(7, "ada", "ada@example.com", "spring")
        presenter = LogInPresenter(lambda: "token")
        for outcome in (
            LogInOutcome.INVALID_CREDENTIALS,
            LogInOutcome.SESSION_FAILED,
        ):
            with self.subTest(outcome=outcome):
                presenter.present(LogInOutputData(outcome))
                self.assertEqual(presenter.status_code, 401)
                self.assertEqual(
                    presenter.response_body,
                    {"detail": "Invalid username or password."},
                )

        presenter.present(LogInOutputData(LogInOutcome.AUTHENTICATED, account=account))
        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(presenter.response_body["csrfToken"], "token")
        self.assertEqual(presenter.response_body["user"]["username"], "ada")
