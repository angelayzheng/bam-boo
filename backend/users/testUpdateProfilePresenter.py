from dataclasses import replace
from unittest import TestCase
from unittest.mock import Mock

from testsupport.users import FakeProfiles
from users.adapters.updateProfile.Controller import UpdateProfileController
from users.adapters.updateProfile.Presenter import UpdateProfilePresenter
from users.domain.profileChanges import ProfileChanges
from users.useCases.updateProfile.InputData import UpdateProfileInputData
from users.useCases.updateProfile.OutputData import UpdateProfileOutputData


class StubInteractor:
    def __init__(self, presenter, profile):
        self.presenter = presenter
        self.profile = profile

    def execute(self, input_data):
        self.presenter.prepare_success_view(UpdateProfileOutputData(self.profile))


class UpdateProfilePresenterTests(TestCase):
    def test_controller_rejects_invalid_transport_without_calling_interactor(self):
        presenter = UpdateProfilePresenter()
        interactor = Mock()
        controller = UpdateProfileController(interactor, presenter)
        for body, content_type in (
            (b"{}", "text/plain"),
            (b"{", "application/json"),
            (b"\xff", "application/json"),
            (b"[]", "application/json"),
            (b'{"challenge_scores": {"sample": 3}}', "application/json"),
            (b'{"total_score": 2}', "application/json"),
            (b'{"challenge_days": []}', "application/json"),
            (b'{"email": null}', "application/json"),
            (b'{"avatar": "unicorn"}', "application/json"),
            (b'{"slug": "other"}', "application/json"),
            (b'{"name": " "}', "application/json"),
        ):
            with self.subTest(body=body):
                controller.execute(
                    username="ada", user_id=7, body=body, content_type=content_type
                )
                self.assertEqual(presenter.status_code, 400)
                interactor.execute.assert_not_called()
        controller.execute(
            username="ada",
            user_id=7,
            body=b'{"name": " Ada ", "email": ""}',
            content_type="application/json",
        )
        interactor.execute.assert_called_once_with(
            UpdateProfileInputData("ada", 7, ProfileChanges(name="Ada", email=""))
        )

    def test_controller_and_presenter_clear_an_old_error_on_success(self):
        presenter = UpdateProfilePresenter()
        controller = UpdateProfileController(
            StubInteractor(presenter, replace(FakeProfiles().profile, avatar="spring")),
            presenter,
        )
        controller.execute(
            username="ada", user_id=7, body=b"{", content_type="application/json"
        )
        self.assertEqual(presenter.status_code, 400)
        controller.execute(
            username="ada",
            user_id=7,
            body=b'{"avatar": "spring"}',
            content_type="application/json",
        )
        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(presenter.response_body["avatar"], "spring")
        self.assertNotIn("email", presenter.response_body)
