from datetime import date
from unittest.mock import patch

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from challenges.adapters.repositories import DjangoChallengeRepository, _to_domain
from testsupport.challenges import make_challenge


class DjangoChallengeRepositoryTests(TestCase):
    def test_list_filtered_applies_constraints_before_loading(self):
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
        today = date(2026, 10, 17)
        with (
            patch(
                "challenges.adapters.repositories.calendar_today", return_value=today
            ),
            patch("challenges.domain.demoChallenge.calendar_today", return_value=today),
            CaptureQueriesContext(connection) as queries,
            patch(
                "challenges.adapters.repositories._to_domain", wraps=_to_domain
            ) as convert,
        ):
            matches = DjangoChallengeRepository().list_filtered(
                category="account",
                challenge_date=today,
                difficulty=2,
            )
        self.assertEqual(
            [challenge.slug for challenge in matches], ["forgot-password-x3"]
        )
        self.assertEqual(matches[0].challenge_date, today)
        convert.assert_called_once()
        self.assertEqual(len(queries), 1)
        _, where, predicates = queries[0]["sql"].partition(" WHERE ")
        self.assertTrue(where, queries[0]["sql"])
        for field in ("category", "challenge_date", "difficulty"):
            with self.subTest(field=field):
                self.assertIn(connection.ops.quote_name(field), predicates)
