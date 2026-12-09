from dataclasses import asdict, replace
from datetime import date
from unittest import TestCase

from challenges.domain.challenge import Challenge
from challenges.useCases.searchChallenges.InputData import SearchChallengesInputData
from challenges.useCases.searchChallenges.Interactor import SearchChallengesInteractor


class InMemoryChallenges:
    def __init__(self, challenges):
        self.challenges = challenges
        self.calls = 0

    def list_filtered(self, *, category=None, challenge_date=None, difficulty=None):
        self.calls += 1
        return [
            challenge
            for challenge in self.challenges
            if (category is None or challenge.category == category)
            and (challenge_date is None or challenge.challenge_date == challenge_date)
            and (difficulty is None or challenge.difficulty == difficulty)
        ]


class RecordingOutput:
    def __init__(self):
        self.successes = []
        self.failures = []

    def prepare_success_view(self, output):
        self.successes.append(output)

    def prepare_fail_view(self, failure):
        self.failures.append(failure)


class SearchChallengesInteractorTests(TestCase):
    def setUp(self):
        self.password = Challenge(
            name="Forgot Password x3",
            slug="forgot-password-x3",
            challenge_date=date(2026, 10, 15),
            difficulty=2,
            category="account",
            tone="private tone",
            required_action="private action",
        )
        self.charged = replace(
            self.password,
            name="Charged Twice",
            slug="charged-twice",
            challenge_date=date(2026, 10, 16),
            difficulty=3,
            category="work",
        )
        self.repository = InMemoryChallenges([self.charged, self.password])
        self.output = RecordingOutput()
        self.interactor = SearchChallengesInteractor(
            challenges=self.repository, presenter=self.output
        )

    def slugs(self):
        return [item.slug for item in self.output.successes[-1].challenges]

    def test_blank_queries_and_strict_filters(self):
        for name in ("", "   "):
            self.interactor.execute(SearchChallengesInputData(name=name))
            self.assertEqual(self.slugs(), ["charged-twice", "forgot-password-x3"])
        for filters in (
            {"category": "account"},
            {"difficulty": 2},
            {"challenge_date": date(2026, 10, 15)},
            {
                "category": "account",
                "difficulty": 2,
                "challenge_date": date(2026, 10, 15),
            },
        ):
            with self.subTest(filters=filters):
                self.interactor.execute(
                    SearchChallengesInputData(name="pass", **filters)
                )
                self.assertEqual(self.slugs(), ["forgot-password-x3"])
        self.interactor.execute(SearchChallengesInputData(name="pass", category="work"))
        self.assertEqual(self.slugs(), [])
        self.assertEqual(self.output.failures, [])

    def test_invalid_semantic_filters_fail_before_repository_access(self):
        for filters, message in (
            ({"category": "invalid"}, "Invalid category filter."),
            (
                {"difficulty": 0},
                "Invalid difficulty filter; expected an integer from 1 to 5.",
            ),
            (
                {"difficulty": 6},
                "Invalid difficulty filter; expected an integer from 1 to 5.",
            ),
        ):
            with self.subTest(filters=filters):
                self.interactor.execute(SearchChallengesInputData(**filters))
                self.assertEqual(self.output.failures[-1].message, message)
        self.assertEqual(self.repository.calls, 0)
        self.assertEqual(self.output.successes, [])

    def test_output_is_public_and_relevance_and_date_ties_are_deterministic(self):
        self.interactor.execute(SearchChallengesInputData(name="pass"))
        self.assertEqual(
            asdict(self.output.successes[0].challenges[0]),
            {
                "name": "Forgot Password x3",
                "slug": "forgot-password-x3",
                "challenge_date": date(2026, 10, 15),
                "difficulty": 2,
                "category": "account",
            },
        )
        self.repository.challenges = [
            replace(self.password, name="Reset Your Password", slug="keywords"),
            replace(self.password, name="Password Rest", slug="typo"),
            replace(self.password, name="Password Reset Help", slug="substring"),
            replace(self.password, name="Password Reset", slug="exact"),
        ]
        self.interactor.execute(SearchChallengesInputData(name="password reset"))
        self.assertEqual(self.slugs(), ["exact", "substring", "keywords", "typo"])
        self.repository.challenges = [
            replace(self.password, name="Password Reset", slug="older"),
            replace(
                self.password,
                name="Password Reset",
                slug="newer",
                challenge_date=date(2026, 10, 16),
            ),
        ]
        self.interactor.execute(SearchChallengesInputData(name="password reset"))
        self.assertEqual(self.slugs(), ["newer", "older"])
