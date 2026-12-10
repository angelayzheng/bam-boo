from dataclasses import asdict
from datetime import date
from unittest import TestCase

from challenges.domain.challenge import Challenge
from challenges.useCases.getChallenge.InputData import GetChallengeInputData
from challenges.useCases.getChallenge.Interactor import GetChallengeInteractor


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
