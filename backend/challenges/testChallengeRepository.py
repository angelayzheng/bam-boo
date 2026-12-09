from datetime import date

from django.test import TestCase

from challenges.adapters.repositories import DjangoChallengeRepository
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
        with self.assertNumQueries(1):
            matches = DjangoChallengeRepository().list_filtered(
                category="account",
                challenge_date=date(2026, 10, 15),
                difficulty=2,
            )
        self.assertEqual(
            [challenge.slug for challenge in matches], ["forgot-password-x3"]
        )
