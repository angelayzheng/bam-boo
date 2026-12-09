from unittest import TestCase

from users.adapters.getCurrentUser.Controller import GetCurrentUserController
from users.adapters.getCurrentUser.Presenter import GetCurrentUserPresenter
from users.useCases.getCurrentUser.OutputData import GetCurrentUserOutputData


class StubInteractor:
    def __init__(self):
        self.calls = 0

    def execute(self):
        self.calls += 1


class GetCurrentUserPresenterTests(TestCase):
    def test_presenter_adds_csrf_only_on_success_and_resets_status(self):
        tokens = []
        presenter = GetCurrentUserPresenter(lambda: tokens.append(True) or "token")

        presenter.prepare_fail_view()
        self.assertEqual(presenter.status_code, 401)
        self.assertEqual(tokens, [])
        self.assertEqual(
            presenter.response_body, {"detail": "Authentication required."}
        )

        presenter.prepare_success_view(
            GetCurrentUserOutputData(7, "ada", "ada@example.com", "spring")
        )
        self.assertEqual(presenter.status_code, 200)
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

        presenter.prepare_fail_view()
        self.assertEqual(presenter.status_code, 401)

    def test_controller_dispatches_to_the_interactor(self):
        interactor = StubInteractor()
        GetCurrentUserController(interactor).execute()
        self.assertEqual(interactor.calls, 1)
