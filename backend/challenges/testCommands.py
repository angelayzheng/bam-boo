import json
import tempfile
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Challenge
from testsupport.challenges import (
    VALID_MP3_BYTES,
    VALID_TREE,
    MediaTestCase,
)


class MissingChallengeSourceTests(TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.missing_source = Path(temporary.name) / "challenges"

    def test_import_reports_missing_challenge_source_directory(self):
        with patch(
            "challenges.package.CHALLENGES_DIR",
            self.missing_source,
        ):
            with self.assertRaisesMessage(
                CommandError,
                f"Challenge source directory not found: {self.missing_source}",
            ):
                call_command("import_challenges")

    def test_seed_reports_missing_challenge_source_directory(self):
        for force in (False, True):
            with self.subTest(force=force):
                options = {"force": True} if force else {}
                with patch(
                    "challenges.package.CHALLENGES_DIR",
                    self.missing_source,
                ):
                    with self.assertRaisesMessage(
                        CommandError,
                        f"Challenge source directory not found: {self.missing_source}",
                    ):
                        call_command("seed_kale_demo", **options)


PACKAGE_DATES = {
    "greeting": "2026-10-15",
    "farewell": "2026-10-16",
    "first": "2026-10-17",
    "second": "2026-10-18",
}


class ImportChallengesTests(MediaTestCase):
    def _package(self, slug="greeting"):
        folder = self.source / slug
        tree = deepcopy(VALID_TREE)

        def create_files(node):
            key = node["node_key"]
            node["text_file"] = f"transcripts/{key}.txt"
            node["audio_file"] = f"audio/{key}.mp3"
            for field in ("text_file", "audio_file"):
                target = folder / node[field]
                target.parent.mkdir(parents=True, exist_ok=True)
                content = (
                    VALID_MP3_BYTES
                    if field == "audio_file"
                    else "Hello! Let’s begin.\n".encode("utf-8")
                )
                target.write_bytes(content)
            for child in node["children"]:
                create_files(child)

        create_files(tree)
        manifest = {
            "name": slug.title(),
            "slug": slug,
            "challenge_date": PACKAGE_DATES.get(slug, "2026-10-15"),
            "difficulty": 1,
            "category": "social",
            "tone": "friendly",
            "required_action": "greet warmly",
            "conversation_tree": tree,
        }
        self._write_manifest(folder, manifest)
        return folder, manifest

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
                "Let’s begin",
                (self.media / node["text_file"]).read_text(encoding="utf-8"),
            )
            self.assertTrue((self.media / prefix / f"{challenge.slug}.json").is_file())
        self.assertEqual(
            sorted(path.name for path in self.source.iterdir()),
            ["farewell", "greeting"],
        )

    def test_selects_a_challenge_by_its_slug(self):
        _, first = self._package()
        self._package("farewell")
        call_command("import_challenges", first["slug"])
        self.assertEqual(
            list(Challenge.objects.values_list("slug", flat=True)),
            [first["slug"]],
        )

    def test_unknown_challenge_is_an_actionable_error(self):
        with self.assertRaisesMessage(CommandError, "Unknown challenge slugs"):
            call_command("import_challenges", "missing")

    def test_missing_file_prevents_any_selected_challenge_from_being_imported(self):
        self._package("first")
        folder, manifest = self._package("second")
        (folder / manifest["conversation_tree"]["audio_file"]).unlink()
        with self.assertRaisesMessage(CommandError, "Missing or empty file"):
            call_command("import_challenges")
        self.assertEqual(Challenge.objects.count(), 0)
        self.assertEqual(list(self.media.iterdir()), [])

    def test_transcripts_must_be_utf8(self):
        folder, manifest = self._package()
        (folder / manifest["conversation_tree"]["text_file"]).write_bytes(
            b"Let\x92s begin"
        )
        with self.assertRaisesMessage(CommandError, "Invalid challenge package"):
            call_command("import_challenges")

    def test_folder_and_manifest_slugs_must_match(self):
        folder, manifest = self._package()
        manifest["slug"] = "different-challenge"
        self._write_manifest(folder, manifest)
        with self.assertRaisesMessage(CommandError, "slug must match"):
            call_command("import_challenges")

    def test_windows_path_traversal_in_node_key_is_rejected(self):
        folder, manifest = self._package()
        node = manifest["conversation_tree"]
        node["node_key"] = "..\\outside"
        node["text_file"] = "transcripts/..\\outside.txt"
        node["audio_file"] = "audio/..\\outside.mp3"
        self._write_manifest(folder, manifest)
        with self.assertRaises(CommandError):
            call_command("import_challenges")

    def test_existing_challenges_are_skipped_until_replace_is_requested(self):
        folder, manifest = self._package()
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
        self.assertEqual(updated.slug, original.slug)

    def test_duplicate_names_in_batch_are_rejected_before_installing(self):
        self._package("first")
        folder, manifest = self._package("second")
        manifest["name"] = "First"
        self._write_manifest(folder, manifest)
        with self.assertRaisesMessage(CommandError, "duplicate name"):
            call_command("import_challenges")
        self.assertEqual(Challenge.objects.count(), 0)

    def test_failed_replace_restores_published_files(self):
        folder, manifest = self._package()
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
