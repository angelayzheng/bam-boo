import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Challenge
from testsupport.challenges import MediaTestCase, challenge_manifest, write_package

PACKAGE_DATES = {
    "greeting": "2026-10-15",
    "farewell": "2026-10-16",
    "first": "2026-10-17",
    "second": "2026-10-18",
}


class MissingChallengeSourceTests(TestCase):
    def test_commands_report_a_missing_challenge_source_directory(self):
        with tempfile.TemporaryDirectory() as root:
            missing_source = Path(root) / "challenges"
            for command, options in (
                ("import_challenges", {}),
                ("seed_kale_demo", {}),
                ("seed_kale_demo", {"force": True}),
            ):
                with self.subTest(command=command, options=options):
                    with patch(
                        "challenges.adapters.package.CHALLENGES_DIR", missing_source
                    ):
                        with self.assertRaisesMessage(
                            CommandError,
                            f"Challenge source directory not found: {missing_source}",
                        ):
                            call_command(command, **options)


class ImportChallengesTests(MediaTestCase):
    def _package(self, slug, *, name=None, challenge_date=None):
        manifest = challenge_manifest(
            slug=slug,
            name=name or slug.title(),
            challenge_date=challenge_date or PACKAGE_DATES.get(slug, "2026-10-15"),
        )
        return write_package(self.source, manifest), manifest

    def _write_manifest(self, folder, manifest):
        (folder / f"{folder.name}.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )

    def test_imports_all_challenges_into_separate_local_directories(self):
        for slug in ("greeting", "farewell"):
            self._package(slug)
        call_command("import_challenges")
        self.assertEqual(Challenge.objects.count(), 2)
        for challenge in Challenge.objects.all():
            prefix = f"challenges/{challenge.slug}/"
            node = challenge.conversation_tree
            self.assertTrue(node["text_file"].startswith(prefix))
            self.assertTrue((self.media / node["audio_file"]).is_file())
            self.assertIn(
                "Transcript for",
                (self.media / node["text_file"]).read_text(encoding="utf-8"),
            )
            self.assertTrue((self.media / prefix / f"{challenge.slug}.json").is_file())
        self.assertEqual(
            sorted(path.name for path in self.source.iterdir()),
            ["farewell", "greeting"],
        )

    def test_errors_do_not_import_any_challenges(self):
        with self.assertRaisesMessage(CommandError, "Unknown challenge slugs"):
            call_command("import_challenges", "missing")
        self._package("first")
        folder, manifest = self._package("second")
        (folder / manifest["conversation_tree"]["audio_file"]).unlink()
        with self.assertRaisesMessage(CommandError, "Missing or empty file"):
            call_command("import_challenges")
        self.assertEqual(Challenge.objects.count(), 0)
        self.assertEqual(list(self.media.iterdir()), [])

    def test_rejects_invalid_packages(self):
        for label, mutate, message in (
            (
                "invalid utf8",
                lambda folder, manifest: (
                    folder / manifest["conversation_tree"]["text_file"]
                ).write_bytes(b"Let\x92s begin"),
                "Invalid challenge package",
            ),
            (
                "slug mismatch",
                lambda folder, manifest: (
                    manifest.update(slug="different-challenge"),
                    self._write_manifest(folder, manifest),
                ),
                "slug must match",
            ),
            (
                "windows traversal",
                lambda folder, manifest: (
                    manifest["conversation_tree"].update(
                        node_key="..\\outside",
                        text_file="transcripts/..\\outside.txt",
                        audio_file="audio/..\\outside.mp3",
                    ),
                    self._write_manifest(folder, manifest),
                ),
                "Invalid challenge package",
            ),
        ):
            with self.subTest(label):
                folder, manifest = self._package("greeting")
                mutate(folder, manifest)
                with self.assertRaisesMessage(CommandError, message):
                    call_command("import_challenges")
                self.assertEqual(Challenge.objects.count(), 0)

    def test_existing_challenges_are_skipped_until_replace_is_requested(self):
        folder, manifest = self._package("greeting")
        call_command("import_challenges")
        original = Challenge.objects.get()
        manifest["name"] = "Updated Greeting"
        self._write_manifest(folder, manifest)
        call_command("import_challenges")
        original.refresh_from_db()
        self.assertEqual(original.name, "Greeting")
        call_command("import_challenges", replace=True)
        updated = Challenge.objects.get()
        self.assertEqual(updated.pk, original.pk)
        self.assertEqual(updated.name, "Updated Greeting")

    def test_failed_replace_restores_published_files(self):
        folder, manifest = self._package("greeting")
        call_command("import_challenges")
        original = Challenge.objects.get()
        relative = manifest["conversation_tree"]["text_file"]
        original_text = (
            self.media / original.conversation_tree["text_file"]
        ).read_bytes()
        (folder / relative).write_text("Changed text", encoding="utf-8")
        with patch.object(
            Challenge, "save", side_effect=RuntimeError("Simulated failure")
        ):
            with self.assertRaisesMessage(RuntimeError, "Simulated failure"):
                call_command("import_challenges", replace=True)
        self.assertEqual(
            (self.media / original.conversation_tree["text_file"]).read_bytes(),
            original_text,
        )
        self.assertEqual(
            list((self.media / "challenges").iterdir()),
            [self.media / "challenges" / original.slug],
        )
