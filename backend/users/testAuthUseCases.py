from django.test import SimpleTestCase

from users.useCases.getCurrentUser.Interactor import GetCurrentUserInteractor
from users.useCases.getCurrentUser.OutputData import GetCurrentUserOutputData
from users.useCases.logIn.InputData import LogInInputData
from users.useCases.logIn.Interactor import LogInInteractor
from users.useCases.ports import AccountCreationResult, AuthenticatedAccount
from users.useCases.signUp.InputData import SignUpInputData
from users.useCases.signUp.Interactor import SignUpInteractor


class FakeGateway:
    def __init__(self, *, account=None, errors=None, session_started=True):
        self.account = account
        self.errors = errors or {}
        self.session_started = session_started
        self.created, self.sessions = [], []

    def create_account(self, **values):
        self.created.append(values)
        return AccountCreationResult(self.account, self.errors)

    def authenticate(self, **values):
        return self.account

    def start_session(self, account):
        self.sessions.append(account.user_id)
        return self.session_started


class FakeAccounts:
    account = None

    def current_account(self):
        return self.account


class RecordingOutput:
    def __init__(self):
        self.output = None

    def present(self, output):
        self.output = output


class RecordingCurrentUserOutput:
    def __init__(self):
        self.success = None
        self.failed = False

    def prepare_success_view(self, output_data):
        self.success = output_data

    def prepare_fail_view(self):
        self.failed = True


class AuthUseCaseTests(SimpleTestCase):
    def setUp(self):
        self.account = AuthenticatedAccount(7, "ada", "ada@example.com", "spring")

    def test_sign_up_creates_account_and_session(self):
        gateway = FakeGateway(account=self.account)
        output = RecordingOutput()

        SignUpInteractor(authentication=gateway, presenter=output).execute(
            SignUpInputData("ada", "secret", "ada@example.com", 3)
        )

        self.assertEqual(
            (output.output.status_code, output.output.account),
            (201, self.account),
        )
        self.assertEqual((gateway.created[0]["group_id"], gateway.sessions), (3, [7]))

    def test_sign_up_failures_do_not_start_a_session(self):
        validation = FakeGateway(errors={"username": ["Taken."]})
        output = RecordingOutput()

        SignUpInteractor(authentication=validation, presenter=output).execute(
            SignUpInputData("ada", "secret")
        )

        self.assertEqual(
            (validation.sessions, output.output.status_code),
            ([], 400),
        )
        self.assertEqual(output.output.errors, {"username": ["Taken."]})

        no_session = FakeGateway(account=self.account, session_started=False)
        output = RecordingOutput()

        SignUpInteractor(authentication=no_session, presenter=output).execute(
            SignUpInputData("ada", "secret")
        )

        self.assertEqual((no_session.sessions, output.output.status_code), ([7], 503))
        self.assertEqual(output.output.account, None)
        self.assertIn("could not be completed", output.output.errors["detail"][0])

    def test_log_in_matrix(self):
        for case, gateway, status, account, sessions in (
            ("missing account", FakeGateway(), 401, None, []),
            (
                "session start failure",
                FakeGateway(account=self.account, session_started=False),
                401,
                None,
                [7],
            ),
            (
                "accepted",
                FakeGateway(account=self.account),
                200,
                self.account,
                [7],
            ),
        ):
            with self.subTest(case=case):
                output = RecordingOutput()

                LogInInteractor(authentication=gateway, presenter=output).execute(
                    LogInInputData("ada", "secret")
                )

                self.assertEqual(
                    (
                        output.output.status_code,
                        output.output.account,
                        gateway.sessions,
                    ),
                    (status, account, sessions),
                )

    def test_current_user_uses_the_output_boundary(self):
        accounts = FakeAccounts()
        output = RecordingCurrentUserOutput()

        GetCurrentUserInteractor(accounts=accounts, presenter=output).execute()

        self.assertTrue(output.failed)
        self.assertIsNone(output.success)

        accounts.account = GetCurrentUserOutputData(
            7, "ada", "ada@example.com", "spring"
        )
        output = RecordingCurrentUserOutput()

        GetCurrentUserInteractor(accounts=accounts, presenter=output).execute()

        self.assertFalse(output.failed)
        self.assertEqual(
            output.success,
            GetCurrentUserOutputData(7, "ada", "ada@example.com", "spring"),
        )
