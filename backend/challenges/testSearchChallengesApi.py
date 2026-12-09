from datetime import date
from unittest.mock import patch

from django.test import TestCase

from testsupport.challenges import make_challenge


class SearchChallengesApiTests(TestCase):
    def setUp(self):
        # The demo floats to today, so freeze the date used by the API filters.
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

    def test_search_is_get_only(self):
        for method in ("post", "put", "patch", "delete", "head"):
            with self.subTest(method=method):
                self.assertEqual(
                    getattr(self.client, method)("/api/challenges/").status_code, 405
                )
