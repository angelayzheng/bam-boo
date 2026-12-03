import json
from datetime import date, timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from challenges.management.commands.seed_challenge_titles import TITLES_PATH
from challenges.models import Challenge


class SeedChallengeTitlesTests(TestCase):
    def _entries(self):
        return json.loads(TITLES_PATH.read_text(encoding="utf-8"))

    def test_title_backlog_has_thirty_unique_entries(self):
        entries = self._entries()
        self.assertEqual(len(entries), 30)
        self.assertEqual(len({entry["slug"] for entry in entries}), 30)
        self.assertEqual(len({entry["name"] for entry in entries}), 30)

    def test_creates_placeholder_rows_with_consecutive_dates(self):
        entries = self._entries()
        call_command("seed_challenge_titles", stdout=StringIO())

        challenges = list(Challenge.objects.order_by("challenge_date"))
        self.assertEqual(len(challenges), 30)
        self.assertEqual(
            [challenge.challenge_date for challenge in challenges],
            [date(2027, 1, 1) + timedelta(days=index) for index in range(30)],
        )
        self.assertEqual(
            {challenge.slug for challenge in challenges},
            {entry["slug"] for entry in entries},
        )
        self.assertTrue(
            all(challenge.conversation_tree == {} for challenge in challenges)
        )

    def test_rerunning_skips_existing_slugs(self):
        call_command("seed_challenge_titles", stdout=StringIO())
        call_command("seed_challenge_titles", stdout=StringIO())

        self.assertEqual(Challenge.objects.count(), 30)

    def test_skips_dates_used_by_other_challenges(self):
        Challenge.objects.create(
            name="Existing Challenge",
            slug="existing-challenge",
            challenge_date=date(2027, 1, 1),
            difficulty=1,
            category="account",
            tone="calm",
            required_action="Do the thing",
        )

        call_command("seed_challenge_titles", stdout=StringIO())

        dates = list(
            Challenge.objects.order_by("challenge_date").values_list(
                "challenge_date", flat=True
            )
        )
        self.assertEqual(dates[:2], [date(2027, 1, 1), date(2027, 1, 2)])
        self.assertEqual(Challenge.objects.count(), 31)

    def test_start_date_is_respected_and_dry_run_writes_nothing(self):
        call_command(
            "seed_challenge_titles",
            "--start-date",
            "2030-06-01",
            "--dry-run",
            stdout=StringIO(),
        )
        self.assertEqual(Challenge.objects.count(), 0)

        call_command(
            "seed_challenge_titles",
            "--start-date",
            "2030-06-01",
            stdout=StringIO(),
        )
        first = Challenge.objects.order_by("challenge_date").first()
        self.assertEqual(first.challenge_date, date(2030, 6, 1))
