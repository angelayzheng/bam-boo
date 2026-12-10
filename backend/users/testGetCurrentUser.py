from unittest import TestCase

from users.useCases.getCurrentUser.Interactor import GetCurrentUserInteractor
from users.useCases.getCurrentUser.OutputData import GetCurrentUserOutputData


class RecordingOutput:
    def __init__(self):
        self.successes = []
        self.failures = []

    def prepare_success_view(self, output):
        self.successes.append(output)

    def prepare_fail_view(self):
        self.failures.append(None)


class FakeAccounts:
    account = None

    def current_account(self):
        return self.account


class GetCurrentUserInteractorTests(TestCase):
    def test_anonymous_and_signed_in_accounts_use_the_output_boundary(self):
        accounts = FakeAccounts()
        output = RecordingOutput()
        interactor = GetCurrentUserInteractor(accounts=accounts, presenter=output)
        interactor.execute()
        self.assertEqual(output.failures, [None])
        self.assertEqual(output.successes, [])
        accounts.account = GetCurrentUserOutputData(
            7, "ada", "ada@example.com", "spring"
        )
        interactor.execute()
        self.assertEqual(output.successes, [accounts.account])
