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
from challenges.testSupport import MediaTestCase, challenge_manifest, write_package


class SeedChallengeTitlesTests(TestCase):
    def _entries(self):
        return json.loads(TITLES_PATH.read_text(encoding="utf-8"))

    def _entry(self, **overrides):
        entry = {
            "name": "Test Challenge",
            "slug": "test-challenge",
            "category": "account",
            "difficulty": 2,
            "tone": "calm",
            "required_action": "Do the thing",
        }
        entry.update(overrides)
        return entry

    def _call_with_entries(self, entries, *, dry_run=False):
        stdout = StringIO()
        with TemporaryDirectory() as root:
            path = Path(root) / "challenge_titles.json"
            path.write_text(json.dumps(entries), encoding="utf-8")
            with patch(
                "challenges.management.commands.seed_challenge_titles.TITLES_PATH",
                path,
            ):
                args = ["seed_challenge_titles"]
                if dry_run:
                    args.append("--dry-run")
                call_command(*args, stdout=stdout)
        return stdout.getvalue()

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

    def test_dry_run_reports_each_slug_and_assigned_date(self):
        output = self._call_with_entries(
            [
                self._entry(name="First New", slug="first-new"),
                self._entry(name="Second New", slug="second-new"),
            ],
            dry_run=True,
        )

        self.assertIn("Would create first-new on 2027-01-01.", output)
        self.assertIn("Would create second-new on 2027-01-02.", output)
        self.assertEqual(Challenge.objects.count(), 0)

    def test_missing_required_field_is_rejected(self):
        entry = self._entry()
        del entry["tone"]
        with self.assertRaisesMessage(CommandError, "missing: tone"):
            self._call_with_entries([entry])
        self.assertEqual(Challenge.objects.count(), 0)

    def test_unsupported_category_is_rejected(self):
        with self.assertRaisesMessage(CommandError, "category must be one of"):
            self._call_with_entries([self._entry(category="invalid")])
        self.assertEqual(Challenge.objects.count(), 0)

    def test_out_of_range_difficulty_is_rejected(self):
        with self.assertRaisesMessage(
            CommandError, "difficulty must be an integer from 1 to 5"
        ):
            self._call_with_entries([self._entry(difficulty=6)])
        self.assertEqual(Challenge.objects.count(), 0)

    def test_duplicate_slugs_are_rejected(self):
        with self.assertRaisesMessage(CommandError, "duplicate slug"):
            self._call_with_entries(
                [
                    self._entry(name="First Challenge"),
                    self._entry(name="Second Challenge"),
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
            self._call_with_entries(
                [
                    self._entry(name="First New", slug="first-new"),
                    self._entry(name="Already Used", slug="second-new"),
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
                self._call_with_entries(
                    [
                        self._entry(name="First New", slug="first-new"),
                        self._entry(name="Second New", slug="second-new"),
                    ]
                )
        self.assertEqual(Challenge.objects.count(), 0)


class PlaceholderVisibilityTests(TestCase):
    def test_seeded_placeholders_are_hidden_from_calendar_and_date_lookup(self):
        call_command("seed_challenge_titles", stdout=StringIO())

        self.assertEqual(
            DjangoBrowseChallengesDataAccess().challenges_in_month(2027, 1), []
        )
        self.assertIsNone(DjangoChallengeRepository().get_by_date(date(2027, 1, 1)))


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
                "category",
                "difficulty",
                "tone",
                "required_action",
            )
        }
        with TemporaryDirectory() as root:
            path = Path(root) / "challenge_titles.json"
            path.write_text(json.dumps([entry]), encoding="utf-8")
            with patch(
                "challenges.management.commands.seed_challenge_titles.TITLES_PATH",
                path,
            ):
                call_command(
                    "seed_challenge_titles",
                    "--start-date",
                    "2027-01-01",
                    stdout=StringIO(),
                )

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
