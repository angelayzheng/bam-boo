from unittest import TestCase

from testsupport.users import FakeProfiles
from users.adapters.viewProfile.Controller import ViewProfileController
from users.adapters.viewProfile.Presenter import ViewProfilePresenter
from users.useCases.viewProfile.OutputData import ViewProfileOutputData


class StubInteractor:
    def __init__(self, presenter, profile):
        self.presenter = presenter
        self.profile = profile

    def execute(self, input_data):
        if input_data.username == "missing":
            self.presenter.prepare_fail_view()
            return
        self.presenter.prepare_success_view(
            ViewProfileOutputData(
                profile=self.profile,
                by_username=input_data.username is not None,
            )
        )


class ViewProfilePresenterTests(TestCase):
    def test_presenter_preserves_both_schemas_and_resets_status(self):
        presenter = ViewProfilePresenter()
        controller = ViewProfileController(
            StubInteractor(presenter, FakeProfiles().profile)
        )
        controller.execute(username="missing")
        self.assertEqual(presenter.status_code, 404)
        controller.execute(user_id=7)
        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(
            presenter.response_body,
            {
                "user_id": 7,
                "username": "ada",
                "avatar": "summer",
                "total_score": 2,
                "completed_challenges": 1,
                "scores": {"sample": 2},
            },
        )
        controller.execute(username="ada")
        self.assertEqual(
            presenter.response_body,
            {
                "slug": "ada",
                "name": "ada",
                "team": "",
                "challenge_scores": {"sample": 2},
                "total_score": 2.0,
                "avatar": "summer",
                "challenge_days": [],
                "challenge_day_counts": {},
            },
        )
