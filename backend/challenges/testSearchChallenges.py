from dataclasses import asdict, replace
from datetime import date
from unittest import TestCase
from unittest.mock import patch

from django.db import connection
from django.test import TestCase as DjangoTestCase
from django.test.utils import CaptureQueriesContext

from challenges.adapters.repositories import DjangoChallengeRepository, _to_domain
from challenges.adapters.searchChallenges.Controller import SearchChallengesController
from challenges.adapters.searchChallenges.Presenter import SearchChallengesPresenter
from challenges.domain.challenge import Challenge
from challenges.domain.challengeSearch import name_match_score
from challenges.testSupport import make_challenge
from challenges.useCases.searchChallenges.InputData import SearchChallengesInputData
from challenges.useCases.searchChallenges.Interactor import SearchChallengesInteractor


class InMemoryChallenges:
    def __init__(self, challenges):
        self.challenges = challenges
        self.calls = 0
        self.filters = []

    def list_filtered(self, *, category=None, challenge_date=None, difficulty=None):
        self.calls += 1
        self.filters.append(
            {
                "category": category,
                "challenge_date": challenge_date,
                "difficulty": difficulty,
            }
        )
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
    def test_substrings_keywords_and_typos_match_long_names(self):
        for query in (
            "pass",
            "WORD",
            "x3",
            "forgot password",
            "password forgot",
            "  PASSWORD   forgot  ",
            "password, forgot",
            "passwrd",
            "forgt passwrd",
        ):
            with self.subTest(query=query):
                self.assertIsNotNone(name_match_score("Forgot Password x3", query))

    def test_unrelated_names_do_not_match(self):
        for query in (
            "outage",
            "password emergency",
            "forgot password impossible",
            "zzzzzz",
        ):
            with self.subTest(query=query):
                self.assertIsNone(name_match_score("Forgot Password x3", query))

    def test_relevance_prioritizes_exact_then_substring_then_keywords_then_fuzzy(self):
        names = (
            "Password Reset",
            "Password Reset Help",
            "Reset Your Password",
            "Password Rest",
        )
        scores = [name_match_score(name, "password reset") for name in names]
        self.assertTrue(all(score is not None for score in scores))
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_single_token_fuzzy_full_name_matching_is_preserved(self):
        self.assertIsNotNone(name_match_score("Forgot Password x3", "forgotpassword"))

    def test_four_letter_keywords_require_a_real_substring_match(self):
        for name, query in (
            ("Fork", "work"),
            ("Hard", "card"),
            ("Fork Support", "work"),
            ("Hard Payment", "card payment"),
        ):
            with self.subTest(name=name, query=query):
                self.assertIsNone(name_match_score(name, query))
        self.assertIsNotNone(name_match_score("Working Together", "work"))
        self.assertIsNotNone(name_match_score("Card Payment", "card payment"))

    def test_multi_keyword_queries_ignore_one_and_two_letter_terms(self):
        for query in ("a password", "password in", "in a password"):
            with self.subTest(query=query):
                self.assertEqual(
                    name_match_score("Forgot Password x3", query),
                    name_match_score("Forgot Password x3", "password"),
                )
        self.assertIsNone(name_match_score("Morning Greeting", "in a"))
        self.assertIsNone(name_match_score("Forgot Password x3", "password foo"))

    def test_short_whole_queries_and_exact_names_still_match(self):
        for name, query in (
            ("Charged Twice", "a"),
            ("Morning Greeting", "in"),
            ("Forgot Password x3", "x3"),
        ):
            with self.subTest(name=name, query=query):
                self.assertIsNotNone(name_match_score(name, query))
        self.assertEqual(
            name_match_score("Forgot Password x3", "forgot password x3"), (3, 1.0)
        )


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

    def test_blank_queries_return_all_challenges_in_repository_order(self):
        for name in ("", "   "):
            self.interactor.execute(SearchChallengesInputData(name=name))
            self.assertEqual(self.slugs(), ["charged-twice", "forgot-password-x3"])
        self.assertEqual(self.output.failures, [])
        self.assertEqual(
            self.repository.filters,
            [
                {"category": None, "challenge_date": None, "difficulty": None},
                {"category": None, "challenge_date": None, "difficulty": None},
            ],
        )

    def test_name_matching_combines_with_each_strict_filter(self):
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
                self.assertEqual(
                    self.repository.filters[-1],
                    {
                        "category": filters.get("category"),
                        "challenge_date": filters.get("challenge_date"),
                        "difficulty": filters.get("difficulty"),
                    },
                )
        self.interactor.execute(SearchChallengesInputData(name="pass", category="work"))
        self.assertEqual(self.slugs(), [])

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
            self.interactor.execute(SearchChallengesInputData(**filters))
            self.assertEqual(self.output.failures[-1].message, message)
        self.assertEqual(self.repository.calls, 0)
        self.assertEqual(self.output.successes, [])

    def test_output_exposes_only_public_metadata(self):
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

    def test_relevance_and_date_ties_are_deterministic(self):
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

    def test_controller_parses_filters_and_presenter_preserves_json_contract(self):
        presenter = SearchChallengesPresenter()
        controller = SearchChallengesController(
            SearchChallengesInteractor(challenges=self.repository, presenter=presenter),
            presenter,
        )
        for filters, message in (
            (
                {"raw_date": "not-a-date"},
                "Invalid date filter; expected YYYY-MM-DD.",
            ),
            (
                {"raw_date": "20261015"},
                "Invalid date filter; expected YYYY-MM-DD.",
            ),
            (
                {"raw_date": "2026-W42-4"},
                "Invalid date filter; expected YYYY-MM-DD.",
            ),
            (
                {"raw_difficulty": "hard"},
                "Invalid difficulty filter; expected an integer from 1 to 5.",
            ),
        ):
            controller.execute(**filters)
            self.assertEqual(presenter.status_code, 400)
            self.assertEqual(presenter.response_body, {"detail": message})
        self.assertEqual(self.repository.calls, 0)
        controller.execute(
            name="pass",
            category="account",
            raw_date="2026-10-15",
            raw_difficulty="2",
        )
        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(
            presenter.response_body,
            {
                "challenges": [
                    {
                        "name": "Forgot Password x3",
                        "slug": "forgot-password-x3",
                        "challenge_date": "2026-10-15",
                        "difficulty": 2,
                        "category": "account",
                    }
                ]
            },
        )
        controller.execute(category="invalid")
        self.assertEqual(presenter.status_code, 400)
        self.assertEqual(
            presenter.response_body, {"detail": "Invalid category filter."}
        )


class SearchChallengesEndpointTests(DjangoTestCase):
    def setUp(self):
        # The demo floats to "today"; pin it to its fixture date for these tests.
        for target in (
            "challenges.domain.demoChallenge.calendar_today",
            "challenges.adapters.repositories.calendar_today",
        ):
            patcher = patch(target, return_value=date(2026, 10, 15))
            patcher.start()
            self.addCleanup(patcher.stop)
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

    def test_partial_names_keywords_and_typos_work_through_the_api(self):
        for query, expected in (
            ("pass", ["forgot-password-x3"]),
            ("WORD", ["forgot-password-x3"]),
            ("password forgot", ["forgot-password-x3"]),
            ("passwrd", ["forgot-password-x3"]),
            ("twice charged", ["charged-twice"]),
            ("zzzzzz", []),
        ):
            with self.subTest(query=query):
                response = self.client.get("/api/challenges/", {"name": query})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [item["slug"] for item in response.json()["challenges"]], expected
                )

    def test_api_combines_keywords_with_strict_filters(self):
        filters = {
            "name": "word",
            "category": "account",
            "difficulty": "2",
            "date": "2026-10-15",
        }
        response = self.client.get("/api/challenges/", filters)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["slug"] for item in response.json()["challenges"]],
            ["forgot-password-x3"],
        )
        response = self.client.get("/api/challenges/", {**filters, "difficulty": "3"})
        self.assertEqual(response.json(), {"challenges": []})

    def test_cleared_filters_restore_all_challenges_without_private_fields(self):
        for filters in ({}, {"name": "   "}):
            response = self.client.get("/api/challenges/", filters)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.json()["challenges"]), 2)
            for item in response.json()["challenges"]:
                self.assertEqual(
                    set(item),
                    {"name", "slug", "challenge_date", "difficulty", "category"},
                )

    def test_search_is_get_only(self):
        for method in ("post", "put", "patch", "delete", "head"):
            with self.subTest(method=method):
                self.assertEqual(
                    getattr(self.client, method)("/api/challenges/").status_code, 405
                )

    def test_repository_applies_strict_filters_in_sql_before_loading_entities(self):
        with CaptureQueriesContext(connection) as queries:
            with patch(
                "challenges.adapters.repositories._to_domain", wraps=_to_domain
            ) as convert:
                matches = DjangoChallengeRepository().list_filtered(
                    category="account", challenge_date=date(2026, 10, 15), difficulty=2
                )
        self.assertEqual(
            [challenge.slug for challenge in matches], ["forgot-password-x3"]
        )
        self.assertEqual(convert.call_count, 1)
        self.assertEqual(len(queries), 1)
        where = queries[0]["sql"].split(" WHERE ", 1)[1]
        for field in ('"category"', '"challenge_date"', '"difficulty"'):
            self.assertIn(field, where)

    def test_repository_preserves_default_order_without_filters(self):
        self.assertEqual(
            [
                challenge.slug
                for challenge in DjangoChallengeRepository().list_filtered()
            ],
            ["charged-twice", "forgot-password-x3"],
        )

    def test_ignored_short_terms_work_through_the_api(self):
        for query in ("a password", "password in", "in a password"):
            with self.subTest(query=query):
                response = self.client.get("/api/challenges/", {"name": query})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [item["slug"] for item in response.json()["challenges"]],
                    ["forgot-password-x3"],
                )

    def test_short_typos_do_not_match_through_the_api(self):
        make_challenge(name="Fork", slug="fork")
        make_challenge(name="Hard Payment", slug="hard-payment")
        for query in ("work", "card payment"):
            with self.subTest(query=query):
                response = self.client.get("/api/challenges/", {"name": query})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"challenges": []})

    def test_malformed_and_out_of_range_difficulties_have_the_same_error(self):
        for difficulty in ("hard", "1.5", "0", "6"):
            with self.subTest(difficulty=difficulty):
                with self.assertNumQueries(0):
                    response = self.client.get(
                        "/api/challenges/", {"difficulty": difficulty}
                    )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.json(),
                    {
                        "detail": "Invalid difficulty filter; expected an integer from 1 to 5."
                    },
                )

    def test_date_filter_rejects_noncanonical_formats_before_querying(self):
        for raw_date in (
            "20261015",
            "2026-W42-4",
            "2026W424",
            "2026-W42",
            "2026-1-5",
            "2026-10-15 ",
            " 2026-10-15",
            "2026-10-15T00:00:00",
            "2026-02-29",
            "2026-13-01",
            "0000-01-01",
        ):
            with self.subTest(raw_date=raw_date):
                with self.assertNumQueries(0):
                    response = self.client.get("/api/challenges/", {"date": raw_date})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.json(),
                    {"detail": "Invalid date filter; expected YYYY-MM-DD."},
                )

    def test_date_filter_accepts_canonical_dates_and_an_empty_filter(self):
        for raw_date, expected in (
            ("2026-10-15", ["forgot-password-x3"]),
            ("", ["charged-twice", "forgot-password-x3"]),
            ("2024-02-29", []),
            ("0001-01-01", []),
            ("9999-12-31", []),
        ):
            with self.subTest(raw_date=raw_date):
                response = self.client.get("/api/challenges/", {"date": raw_date})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [challenge["slug"] for challenge in response.json()["challenges"]],
                    expected,
                )
