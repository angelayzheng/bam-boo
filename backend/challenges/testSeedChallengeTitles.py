import json
from datetime import date, timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from challenges.adapters.browseChallengesDataAccess import (
    DjangoBrowseChallengesDataAccess,
)
from challenges.adapters.repositories import DjangoChallengeRepository
from challenges.management.commands.seed_challenge_titles import TITLES_PATH
from challenges.models import Challenge
from testsupport.challenges import MediaTestCase, challenge_manifest, write_package

BACKLOG_DATES = (
    [date(2026, 10, d) for d in (21, 22, 23, 26, 27, 28, 29, 30)]
    + [
        date(2026, 11, d)
        for d in (2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 16, 17, 18, 19, 20)
        + (23, 24, 25, 26, 27, 30)
    ]
    + [date(2026, 12, 1)]
)


def call_with_entries(entries, *args):
    stdout = StringIO()
    with TemporaryDirectory() as root:
        path = Path(root) / "challenge_titles.json"
        path.write_text(json.dumps(entries), encoding="utf-8")
        with patch(
            "challenges.management.commands.seed_challenge_titles.TITLES_PATH",
            path,
        ):
            call_command("seed_challenge_titles", *args, stdout=stdout)
    return stdout.getvalue()


class SeedChallengeTitlesTests(TestCase):
    def _entries(self):
        return json.loads(TITLES_PATH.read_text(encoding="utf-8"))

    def _entry(self, **overrides):
        entry = {
            "name": "Test Challenge",
            "slug": "test-challenge",
            "challenge_date": "2026-11-01",
            "category": "account",
            "difficulty": 2,
            "tone": "calm",
            "required_action": "Do the thing",
        }
        entry.update(overrides)
        return entry

    def test_title_backlog_has_thirty_unique_entries(self):
        entries = self._entries()
        self.assertEqual(len(entries), 30)
        self.assertEqual(len({entry["slug"] for entry in entries}), 30)
        self.assertEqual(len({entry["name"] for entry in entries}), 30)

    def test_title_backlog_uses_the_expected_weekdays(self):
        dates = [
            date.fromisoformat(entry["challenge_date"]) for entry in self._entries()
        ]
        self.assertEqual(dates, BACKLOG_DATES)
        self.assertTrue(all(day.weekday() < 5 for day in dates))

    def test_creates_placeholder_rows_on_their_fixed_dates(self):
        entries = self._entries()
        call_command("seed_challenge_titles", stdout=StringIO())

        challenges = list(Challenge.objects.order_by("challenge_date"))
        self.assertEqual(
            [(c.challenge_date, c.slug) for c in challenges],
            [(date.fromisoformat(e["challenge_date"]), e["slug"]) for e in entries],
        )
        self.assertTrue(
            all(challenge.conversation_tree == {} for challenge in challenges)
        )

    def test_rerunning_skips_existing_slugs(self):
        call_command("seed_challenge_titles", stdout=StringIO())
        call_command("seed_challenge_titles", stdout=StringIO())

        self.assertEqual(Challenge.objects.count(), 30)

    def test_date_used_by_another_challenge_aborts_without_writing(self):
        Challenge.objects.create(
            name="Existing Challenge",
            slug="existing-challenge",
            challenge_date=date(2026, 11, 19),
            difficulty=1,
            category="account",
            tone="calm",
            required_action="Do the thing",
        )

        with self.assertRaisesMessage(CommandError, "already used by"):
            call_command("seed_challenge_titles", stdout=StringIO())
        self.assertEqual(Challenge.objects.count(), 1)

    def test_dry_run_writes_nothing(self):
        call_command("seed_challenge_titles", "--dry-run", stdout=StringIO())
        self.assertEqual(Challenge.objects.count(), 0)

    def test_dry_run_reports_each_slug_and_its_date(self):
        output = call_with_entries(
            [
                self._entry(name="First New", slug="first-new"),
                self._entry(
                    name="Second New",
                    slug="second-new",
                    challenge_date="2026-11-02",
                ),
            ],
            "--dry-run",
        )

        self.assertIn("2026-11-01  first-new", output)
        self.assertIn("2026-11-02  second-new", output)
        self.assertIn("Would create 2 challenge placeholder(s)", output)
        self.assertEqual(Challenge.objects.count(), 0)

    def test_missing_required_field_is_rejected(self):
        entry = self._entry()
        del entry["tone"]
        with self.assertRaisesMessage(CommandError, "missing: tone"):
            call_with_entries([entry])
        self.assertEqual(Challenge.objects.count(), 0)

    def test_missing_challenge_date_is_rejected(self):
        entry = self._entry()
        del entry["challenge_date"]
        with self.assertRaisesMessage(CommandError, "missing: challenge_date"):
            call_with_entries([entry])
        self.assertEqual(Challenge.objects.count(), 0)

    def test_malformed_challenge_date_is_rejected(self):
        with self.assertRaisesMessage(CommandError, "must be an ISO date"):
            call_with_entries([self._entry(challenge_date="Nov 1")])
        self.assertEqual(Challenge.objects.count(), 0)

    def test_unsupported_category_is_rejected(self):
        with self.assertRaisesMessage(CommandError, "category must be one of"):
            call_with_entries([self._entry(category="invalid")])
        self.assertEqual(Challenge.objects.count(), 0)

    def test_out_of_range_difficulty_is_rejected(self):
        with self.assertRaisesMessage(
            CommandError, "difficulty must be an integer from 1 to 5"
        ):
            call_with_entries([self._entry(difficulty=6)])
        self.assertEqual(Challenge.objects.count(), 0)

    def test_duplicate_slugs_are_rejected(self):
        with self.assertRaisesMessage(CommandError, "duplicate slug"):
            call_with_entries(
                [
                    self._entry(name="First Challenge"),
                    self._entry(name="Second Challenge", challenge_date="2026-11-02"),
                ]
            )
        self.assertEqual(Challenge.objects.count(), 0)

    def test_duplicate_dates_are_rejected(self):
        with self.assertRaisesMessage(CommandError, "duplicate challenge_date"):
            call_with_entries(
                [
                    self._entry(name="First Challenge", slug="first"),
                    self._entry(name="Second Challenge", slug="second"),
                ]
            )
        self.assertEqual(Challenge.objects.count(), 0)

    def test_existing_name_aborts_without_writing_any_rows(self):
        Challenge.objects.create(
            name="Already Used",
            slug="already-used",
            challenge_date=date(2027, 1, 1),
            difficulty=1,
            category="account",
            tone="calm",
            required_action="Do the thing",
        )
        with self.assertRaisesMessage(CommandError, "already used"):
            call_with_entries(
                [
                    self._entry(name="First New", slug="first-new"),
                    self._entry(
                        name="Already Used",
                        slug="second-new",
                        challenge_date="2026-11-02",
                    ),
                ]
            )
        self.assertEqual(Challenge.objects.count(), 1)

    def test_validation_failure_rolls_back_earlier_creations(self):
        original_save = Challenge.save

        def save_until_second(challenge, *args, **kwargs):
            if challenge.slug == "second-new":
                raise ValidationError("Simulated failure")
            return original_save(challenge, *args, **kwargs)

        with patch.object(Challenge, "save", save_until_second):
            with self.assertRaisesMessage(CommandError, "Simulated failure"):
                call_with_entries(
                    [
                        self._entry(name="First New", slug="first-new"),
                        self._entry(
                            name="Second New",
                            slug="second-new",
                            challenge_date="2026-11-02",
                        ),
                    ]
                )
        self.assertEqual(Challenge.objects.count(), 0)


class PlaceholderVisibilityTests(TestCase):
    def test_seeded_titles_show_on_the_calendar_but_not_as_playable(self):
        call_command("seed_challenge_titles", stdout=StringIO())

        records = DjangoBrowseChallengesDataAccess().challenges_in_month(2026, 11)
        self.assertEqual(len(records), 21)
        self.assertTrue(all(not record.playable for record in records))
        self.assertIsNone(DjangoChallengeRepository().get_by_date(date(2026, 11, 2)))


class SeedThenImportTests(MediaTestCase):
    def test_seeded_placeholder_can_be_replaced_by_its_package(self):
        manifest = challenge_manifest(
            slug="account-locked",
            name="Account Locked",
            challenge_date="2027-01-01",
        )
        write_package(self.source, manifest)
        entry = {
            key: manifest[key]
            for key in (
                "name",
                "slug",
                "challenge_date",
                "category",
                "difficulty",
                "tone",
                "required_action",
            )
        }
        call_with_entries([entry])

        placeholder = Challenge.objects.get(slug="account-locked")
        self.assertEqual(placeholder.conversation_tree, {})

        call_command(
            "import_challenges",
            "account-locked",
            replace=True,
            stdout=StringIO(),
        )

        imported = Challenge.objects.get(slug="account-locked")
        self.assertEqual(imported.pk, placeholder.pk)
        self.assertEqual(imported.name, "Account Locked")
        self.assertEqual(imported.challenge_date, date(2027, 1, 1))
        self.assertNotEqual(imported.conversation_tree, {})
