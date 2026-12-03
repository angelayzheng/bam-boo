"""Create metadata-only challenge placeholders from the title backlog."""

import json
from datetime import date, timedelta
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_slug
from django.db import transaction

from challenges.models import Challenge, ChallengeCategory

TITLES_PATH = (
    Path(__file__).resolve().parents[2] / "source_data" / "challenge_titles.json"
)
DEFAULT_START_DATE = date(2027, 1, 1)
REQUIRED_FIELDS = (
    "name",
    "slug",
    "category",
    "difficulty",
    "tone",
    "required_action",
)


class Command(BaseCommand):
    help = (
        "Create metadata-only challenge rows from "
        "source_data/challenge_titles.json, assigning each new row the next free "
        "day on or after --start-date."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--start-date",
            type=date.fromisoformat,
            default=DEFAULT_START_DATE,
            help=(
                "First date to consider; each new challenge takes the next free "
                f"day on or after it (default {DEFAULT_START_DATE.isoformat()})."
            ),
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report what would be created without writing to the database.",
        )

    def handle(self, *args, **options):
        entries = self._load_entries()
        dry_run = options["dry_run"]
        cursor = options["start_date"]
        skipped = 0
        pending = []

        existing_slugs = set(Challenge.objects.values_list("slug", flat=True))
        existing_names = dict(Challenge.objects.values_list("name", "slug"))
        reserved_dates = set(Challenge.objects.values_list("challenge_date", flat=True))

        for entry in entries:
            slug = entry["slug"]
            if slug in existing_slugs:
                skipped += 1
                continue
            name_owner = existing_names.get(entry["name"])
            if name_owner is not None and name_owner != slug:
                raise CommandError(
                    f"Challenge name {entry['name']!r} is already used by "
                    f"{name_owner!r}."
                )
            while cursor in reserved_dates:
                cursor += timedelta(days=1)
            pending.append((entry, cursor))
            reserved_dates.add(cursor)
            existing_slugs.add(slug)
            cursor += timedelta(days=1)

        if pending and not dry_run:
            with transaction.atomic():
                for entry, challenge_date in pending:
                    self._create_challenge(entry, challenge_date)

        if dry_run:
            for entry, challenge_date in pending:
                self.stdout.write(
                    f"Would create {entry['slug']} on {challenge_date.isoformat()}."
                )

        created = len(pending)
        verb = "Would create" if dry_run else "Created"
        self.stdout.write(
            self.style.SUCCESS(
                f"{verb} {created} challenge placeholder(s); "
                f"skipped {skipped} existing."
            )
        )
        if created and not dry_run:
            self.stdout.write(
                "These rows have no conversation tree. Author and import their "
                "packages before running validate_challenges."
            )

    def _create_challenge(self, entry, challenge_date):
        challenge = Challenge(
            name=entry["name"],
            slug=entry["slug"],
            challenge_date=challenge_date,
            difficulty=entry["difficulty"],
            category=entry["category"],
            tone=entry["tone"],
            required_action=entry["required_action"],
        )
        try:
            challenge.save()
        except ValidationError as exc:
            raise CommandError(
                f"Could not create {entry['slug']!r}: {'; '.join(exc.messages)}"
            ) from exc

    def _load_entries(self):
        if not TITLES_PATH.is_file():
            raise CommandError(f"Challenge title file not found: {TITLES_PATH}")
        try:
            entries = json.loads(TITLES_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CommandError(f"Could not read {TITLES_PATH}: {exc}") from exc
        if not isinstance(entries, list) or not entries:
            raise CommandError(f"{TITLES_PATH} must contain a nonempty list.")

        seen_names = set()
        seen_slugs = set()
        for index, entry in enumerate(entries, start=1):
            self._validate_entry(entry, index, seen_names, seen_slugs)
        return entries

    def _validate_entry(self, entry, index, seen_names, seen_slugs):
        label = f"Entry {index}"
        if not isinstance(entry, dict):
            raise CommandError(f"{label} must be an object.")
        missing = set(REQUIRED_FIELDS) - entry.keys()
        if missing:
            raise CommandError(f"{label} is missing: {', '.join(sorted(missing))}.")
        unknown = entry.keys() - set(REQUIRED_FIELDS)
        if unknown:
            raise CommandError(
                f"{label} has unknown fields: {', '.join(sorted(unknown))}."
            )

        name = entry["name"]
        slug = entry["slug"]
        category = entry["category"]
        difficulty = entry["difficulty"]
        tone = entry["tone"]
        required_action = entry["required_action"]

        if not isinstance(name, str) or not name.strip():
            raise CommandError(f"{label}: name must be a non-empty string.")
        if len(name) > Challenge._meta.get_field("name").max_length:
            raise CommandError(f"{label}: name is too long.")
        if not isinstance(slug, str):
            raise CommandError(f"{label}: slug must be a string.")
        try:
            validate_slug(slug)
        except ValidationError as exc:
            raise CommandError(f"{label}: invalid slug {slug!r}.") from exc
        if len(slug) > Challenge._meta.get_field("slug").max_length:
            raise CommandError(f"{label}: slug is too long.")
        if category not in ChallengeCategory.values:
            choices = ", ".join(ChallengeCategory.values)
            raise CommandError(f"{label}: category must be one of {choices}.")
        if (
            isinstance(difficulty, bool)
            or not isinstance(difficulty, int)
            or not 1 <= difficulty <= 5
        ):
            raise CommandError(f"{label}: difficulty must be an integer from 1 to 5.")
        if not isinstance(tone, str) or not tone.strip():
            raise CommandError(f"{label}: tone must be a non-empty string.")
        if len(tone) > Challenge._meta.get_field("tone").max_length:
            raise CommandError(f"{label}: tone is too long.")
        if not isinstance(required_action, str) or not required_action.strip():
            raise CommandError(f"{label}: required_action must be a non-empty string.")
        if name in seen_names:
            raise CommandError(f"{label}: duplicate name {name!r}.")
        if slug in seen_slugs:
            raise CommandError(f"{label}: duplicate slug {slug!r}.")
        seen_names.add(name)
        seen_slugs.add(slug)
