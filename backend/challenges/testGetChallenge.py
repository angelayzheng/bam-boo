from dataclasses import asdict
from datetime import date
from unittest import TestCase

from django.test import TestCase as DjangoTestCase

from challenges.adapters.getChallenge.Controller import GetChallengeController
from challenges.adapters.getChallenge.Presenter import GetChallengePresenter
from challenges.domain.challenge import Challenge
from challenges.useCases.getChallenge.InputData import GetChallengeInputData
from challenges.useCases.getChallenge.Interactor import GetChallengeInteractor
from testsupport.challenges import make_challenge


class InMemoryChallenges:
    def __init__(self, challenge):
        self.challenge = challenge

    def get_by_slug(self, slug):
        return self.challenge if slug == self.challenge.slug else None


class RecordingOutput:
    def __init__(self):
        self.successes = []
        self.failures = []

    def prepare_success_view(self, output):
        self.successes.append(output)

    def prepare_fail_view(self, failure):
        self.failures.append(failure)


class GetChallengeInteractorTests(TestCase):
    def setUp(self):
        self.challenge = Challenge(
            name="Greeting",
            slug="greeting",
            challenge_date=date(2026, 11, 25),
            difficulty=2,
            category="social",
            tone="private tone",
            required_action="private action",
        )
        self.challenges = InMemoryChallenges(self.challenge)
        self.output = RecordingOutput()
        self.interactor = GetChallengeInteractor(
            challenges=self.challenges, presenter=self.output
        )

    def test_public_metadata_and_semantic_failures(self):
        self.interactor.execute(GetChallengeInputData(slug="greeting"))
        self.assertEqual(self.output.failures, [])
        self.assertEqual(
            asdict(self.output.successes[0]),
            {
                "name": "Greeting",
                "slug": "greeting",
                "challenge_date": date(2026, 11, 25),
                "difficulty": 2,
                "category": "social",
            },
        )
        self.interactor.execute(GetChallengeInputData(slug="missing"))
        self.assertEqual(self.output.failures[0].message, "Challenge not found.")
        self.assertFalse(hasattr(self.output.failures[0], "status_code"))

    def test_controller_and_presenter_preserve_the_json_contract(self):
        presenter = GetChallengePresenter()
        controller = GetChallengeController(
            GetChallengeInteractor(challenges=self.challenges, presenter=presenter)
        )

        controller.execute("missing")
        self.assertEqual(presenter.status_code, 404)
        self.assertEqual(presenter.response_body, {"detail": "Challenge not found."})
        controller.execute("greeting")
        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(presenter.response_body["slug"], "greeting")
        self.assertEqual(presenter.response_body["challenge_date"], "2026-11-25")


class GetChallengeEndpointTests(DjangoTestCase):
    def test_detail_contract_and_placeholder_listing(self):
        challenge = make_challenge(conversation_tree={})

        self.assertEqual(
            [
                item["slug"]
                for item in self.client.get("/api/challenges/").json()["challenges"]
            ],
            [challenge.slug],
        )
        response = self.client.get(f"/api/challenges/{challenge.slug}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "name": challenge.name,
                "slug": challenge.slug,
                "challenge_date": challenge.challenge_date.isoformat(),
                "difficulty": challenge.difficulty,
                "category": challenge.category,
            },
        )
        missing = self.client.get("/api/challenges/missing-challenge/")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json(), {"detail": "Challenge not found."})
        response = self.client.post(f"/api/challenges/{challenge.slug}/")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.headers["Allow"], "GET")
