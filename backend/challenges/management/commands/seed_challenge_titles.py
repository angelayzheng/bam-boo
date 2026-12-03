"""Create metadata-only challenge placeholders from the title backlog."""

import json
from datetime import date
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_slug
from django.db import transaction

from challenges.models import Challenge, ChallengeCategory

TITLES_PATH = (
    Path(__file__).resolve().parents[2] / "source_data" / "challenge_titles.json"
)
REQUIRED_FIELDS = (
    "name",
    "slug",
    "challenge_date",
    "category",
    "difficulty",
    "tone",
    "required_action",
)


class Command(BaseCommand):
    help = (
        "Create metadata-only challenge rows from "
        "source_data/challenge_titles.json on the challenge_date fixed in each "
        "entry. Existing slugs are skipped."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report what would be created without writing to the database.",
        )

    def handle(self, *args, **options):
        entries = self._load_entries()
        dry_run = options["dry_run"]
        skipped = 0
        pending = []

        existing_slugs = set(Challenge.objects.values_list("slug", flat=True))
        existing_names = dict(Challenge.objects.values_list("name", "slug"))
        existing_dates = dict(Challenge.objects.values_list("challenge_date", "slug"))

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
            challenge_date = entry["challenge_date"]
            date_owner = existing_dates.get(challenge_date)
            if date_owner is not None and date_owner != slug:
                raise CommandError(
                    f"{challenge_date.isoformat()} for {slug!r} is already used "
                    f"by {date_owner!r}."
                )
            pending.append(entry)

        if pending and not dry_run:
            with transaction.atomic():
                for entry in pending:
                    self._create_challenge(entry)

        for entry in pending:
            self.stdout.write(f"{entry['challenge_date'].isoformat()}  {entry['slug']}")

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
                "These rows have no conversation tree. The calendar shows them as "
                "coming soon until their packages are imported."
            )

    def _create_challenge(self, entry):
        challenge = Challenge(
            name=entry["name"],
            slug=entry["slug"],
            challenge_date=entry["challenge_date"],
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
        seen_dates = set()
        for index, entry in enumerate(entries, start=1):
            self._validate_entry(entry, index, seen_names, seen_slugs, seen_dates)
        return entries

    def _validate_entry(self, entry, index, seen_names, seen_slugs, seen_dates):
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
        raw_date = entry["challenge_date"]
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
        try:
            challenge_date = date.fromisoformat(raw_date)
        except (TypeError, ValueError) as exc:
            raise CommandError(
                f"{label}: challenge_date must be an ISO date (YYYY-MM-DD)."
            ) from exc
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
        if challenge_date in seen_dates:
            raise CommandError(
                f"{label}: duplicate challenge_date {challenge_date.isoformat()}."
            )
        seen_names.add(name)
        seen_slugs.add(slug)
        seen_dates.add(challenge_date)
        entry["challenge_date"] = challenge_date
