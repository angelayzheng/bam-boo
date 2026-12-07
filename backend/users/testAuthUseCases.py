from django.test import SimpleTestCase

from users.adapters.getCurrentUser.Controller import GetCurrentUserController
from users.adapters.getCurrentUser.Presenter import GetCurrentUserPresenter
from users.adapters.logIn.Presenter import LogInPresenter
from users.adapters.signUp.Presenter import SignUpPresenter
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


class AuthUseCaseTests(SimpleTestCase):
    def setUp(self):
        self.account = AuthenticatedAccount(7, "ada", "ada@example.com", "spring")

    def test_sign_up_creates_account_and_session(self):
        gateway = FakeGateway(account=self.account)
        presenter = SignUpPresenter(lambda: "csrf")
        SignUpInteractor(authentication=gateway, presenter=presenter).execute(
            SignUpInputData("ada", "secret", "ada@example.com", 3)
        )
        self.assertEqual((gateway.created[0]["group_id"], gateway.sessions), (3, [7]))
        self.assertEqual(presenter.status_code, 201)
        self.assertEqual(
            (
                presenter.response_body["user"]["id"],
                presenter.response_body["user"]["avatar"],
                presenter.response_body["csrfToken"],
            ),
            (7, "spring", "csrf"),
        )

    def test_sign_up_failures_do_not_start_a_session(self):
        validation = FakeGateway(errors={"username": ["Taken."]})
        presenter = SignUpPresenter(lambda: "unused")
        SignUpInteractor(authentication=validation, presenter=presenter).execute(
            SignUpInputData("ada", "secret")
        )
        self.assertEqual((validation.sessions, presenter.status_code), ([], 400))
        self.assertIn("Taken.", str(presenter.response_body))

        no_session = FakeGateway(account=self.account, session_started=False)
        presenter = SignUpPresenter(lambda: "unused")
        SignUpInteractor(authentication=no_session, presenter=presenter).execute(
            SignUpInputData("ada", "secret")
        )
        self.assertEqual((no_session.sessions, presenter.status_code), ([7], 503))
        self.assertIn("could not be completed", str(presenter.response_body))

    def test_log_in_matrix(self):
        for case, gateway, status, sessions in (
            ("missing account", FakeGateway(), 401, []),
            (
                "session start failure",
                FakeGateway(account=self.account, session_started=False),
                401,
                [7],
            ),
        ):
            with self.subTest(case=case):
                presenter = LogInPresenter(lambda: "unused")
                LogInInteractor(authentication=gateway, presenter=presenter).execute(
                    LogInInputData("ada", "secret")
                )
                self.assertEqual(
                    (presenter.status_code, gateway.sessions), (status, sessions)
                )
                self.assertNotIn("user", presenter.response_body)

        accepted = FakeGateway(account=self.account)
        presenter = LogInPresenter(lambda: "csrf")
        LogInInteractor(authentication=accepted, presenter=presenter).execute(
            LogInInputData("ada", "secret")
        )
        self.assertEqual(
            (
                accepted.sessions,
                presenter.status_code,
                presenter.response_body["user"]["id"],
                presenter.response_body["csrfToken"],
            ),
            ([7], 200, 7, "csrf"),
        )

    def test_current_user_interactor_and_presenter(self):
        accounts = FakeAccounts()
        tokens = []
        presenter = GetCurrentUserPresenter(lambda: tokens.append(True) or "token")
        controller = GetCurrentUserController(
            GetCurrentUserInteractor(accounts=accounts, presenter=presenter)
        )
        controller.execute()
        self.assertEqual((presenter.status_code, tokens), (401, []))
        self.assertEqual(
            presenter.response_body, {"detail": "Authentication required."}
        )
        accounts.account = GetCurrentUserOutputData(
            7, "ada", "ada@example.com", "spring"
        )
        controller.execute()
        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(
            (
                presenter.response_body["user"]["id"],
                presenter.response_body["csrfToken"],
            ),
            (7, "token"),
        )
        self.assertEqual(tokens, [True])
