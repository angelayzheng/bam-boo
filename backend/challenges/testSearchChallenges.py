from dataclasses import asdict, replace
from datetime import date
from unittest import TestCase

from django.test import TestCase as DjangoTestCase

from challenges.adapters.repositories import DjangoChallengeRepository
from challenges.domain.challenge import Challenge
from challenges.domain.challengeSearch import name_match_score
from testsupport.challenges import make_challenge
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


class ChallengeNameMatchingTests(TestCase):
    def test_matching_and_non_matching_queries(self):
        for name, query, expected in (
            ("Forgot Password x3", "pass", True),
            ("Forgot Password x3", "WORD", True),
            ("Forgot Password x3", "forgot password", True),
            ("Forgot Password x3", "password forgot", True),
            ("Forgot Password x3", "password, forgot", True),
            ("Forgot Password x3", "passwrd", True),
            ("Forgot Password x3", "forgotpassword", True),
            ("Forgot Password x3", "a password", True),
            ("Working Together", "work", True),
            ("Card Payment", "card payment", True),
            ("Forgot Password x3", "outage", False),
            ("Forgot Password x3", "password emergency", False),
            ("Forgot Password x3", "zzzzzz", False),
            ("Forgot Password x3", "password foo", False),
            ("Morning Greeting", "in a", False),
            ("Fork", "work", False),
            ("Hard Payment", "card payment", False),
        ):
            with self.subTest(name=name, query=query):
                score = name_match_score(name, query)
                self.assertEqual(score is not None, expected)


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


class SearchChallengesEndpointTests(DjangoTestCase):
    def setUp(self):
        make_challenge(
            name="Forgot Password x3",
            slug="forgot-password-x3",
            challenge_date="2026-10-15",
            category="account",
            difficulty=2,
        )
        make_challenge(
            name="Charged Twice",
            slug="charged-twice",
            challenge_date="2026-10-16",
            category="work",
            difficulty=3,
        )

    def test_search_filters_and_public_json_contract(self):
        response = self.client.get(
            "/api/challenges/",
            {
                "name": "word",
                "category": "account",
                "difficulty": "2",
                "date": "2026-10-15",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["slug"] for item in response.json()["challenges"]],
            ["forgot-password-x3"],
        )
        for filters in ({}, {"name": "   "}):
            response = self.client.get("/api/challenges/", filters)
            self.assertEqual(len(response.json()["challenges"]), 2)
            for item in response.json()["challenges"]:
                self.assertEqual(
                    set(item),
                    {"name", "slug", "challenge_date", "difficulty", "category"},
                )

    def test_invalid_filters_fail_before_querying(self):
        for query, message in (
            (
                {"difficulty": "hard"},
                "Invalid difficulty filter; expected an integer from 1 to 5.",
            ),
            (
                {"difficulty": "0"},
                "Invalid difficulty filter; expected an integer from 1 to 5.",
            ),
            (
                {"difficulty": "6"},
                "Invalid difficulty filter; expected an integer from 1 to 5.",
            ),
            ({"category": "invalid"}, "Invalid category filter."),
        ):
            with self.subTest(query=query), self.assertNumQueries(0):
                response = self.client.get("/api/challenges/", query)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), {"detail": message})
        for raw_date in (
            "20261015",
            "2026-1-5",
            "2026-10-15 ",
            "2026-02-29",
            "0000-01-01",
        ):
            with self.subTest(raw_date=raw_date), self.assertNumQueries(0):
                response = self.client.get("/api/challenges/", {"date": raw_date})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.json(),
                    {"detail": "Invalid date filter; expected YYYY-MM-DD."},
                )

    def test_search_is_get_only_and_repository_filters_before_loading(self):
        for method in ("post", "put", "patch", "delete", "head"):
            with self.subTest(method=method):
                self.assertEqual(
                    getattr(self.client, method)("/api/challenges/").status_code, 405
                )
        with self.assertNumQueries(1):
            matches = DjangoChallengeRepository().list_filtered(
                category="account",
                challenge_date=date(2026, 10, 15),
                difficulty=2,
            )
        self.assertEqual(
            [challenge.slug for challenge in matches], ["forgot-password-x3"]
        )
