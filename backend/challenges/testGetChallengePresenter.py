from datetime import date
from unittest import TestCase

from challenges.adapters.getChallenge.Controller import GetChallengeController
from challenges.adapters.getChallenge.Presenter import GetChallengePresenter
from challenges.useCases.getChallenge.OutputData import (
    GetChallengeFailureData,
    GetChallengeOutputData,
)


class StubInteractor:
    def __init__(self, presenter):
        self.presenter = presenter
        self.slugs = []

    def execute(self, input_data):
        self.slugs.append(input_data.slug)
        if input_data.slug == "missing":
            self.presenter.prepare_fail_view(
                GetChallengeFailureData(message="Challenge not found.")
            )
            return
        self.presenter.prepare_success_view(
            GetChallengeOutputData(
                name="Greeting",
                slug="greeting",
                challenge_date=date(2026, 11, 25),
                difficulty=2,
                category="social",
            )
        )


class GetChallengePresenterTests(TestCase):
    def test_controller_and_presenter_preserve_the_json_contract(self):
        presenter = GetChallengePresenter()
        interactor = StubInteractor(presenter)
        controller = GetChallengeController(interactor)

        controller.execute("missing")
        self.assertEqual(presenter.status_code, 404)
        self.assertEqual(presenter.response_body, {"detail": "Challenge not found."})
        controller.execute("greeting")
        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(presenter.response_body["slug"], "greeting")
        self.assertEqual(presenter.response_body["challenge_date"], "2026-11-25")
        self.assertEqual(interactor.slugs, ["missing", "greeting"])
