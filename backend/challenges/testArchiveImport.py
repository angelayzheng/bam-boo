import io
import stat
import zipfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings

from .importer import import_challenge_archive
from .models import Challenge
from .package import CHALLENGES_DIR, ChallengePackageError
from testsupport.challenges import (
    MediaTestCase,
    challenge_manifest,
    make_corrupt_zip,
    make_zip,
    make_zip_from_folder,
)


class ChallengeArchiveImportTests(MediaTestCase):
    def test_imports_a_valid_zip(self):
        result = import_challenge_archive(make_zip())
        self.assertFalse(result.replaced)
        self.assertEqual(result.turn_count, 3)
        challenge = Challenge.objects.get(slug="greeting")
        self.assertEqual(challenge.name, "Greeting")
        self.assertTrue(
            (self.media / challenge.conversation_tree["audio_file"]).is_file()
        )
        self.assertTrue(
            (self.media / challenge.conversation_tree["text_file"]).is_file()
        )
        self.assertTrue(
            (self.media / "challenges" / "greeting" / "greeting.json").is_file()
        )
        self.assertTrue((self.source / "greeting" / "greeting.json").is_file())
        self.assertTrue((self.source / "greeting" / "audio" / "q1.mp3").is_file())

    def test_rejects_invalid_audio(self):
        with self.assertRaisesMessage(
            ChallengePackageError, "Invalid challenge package"
        ):
            import_challenge_archive(make_zip(audio_bytes=b"not audio"))

    def test_reports_missing_ffprobe(self):
        with patch(
            "challenges.audio.subprocess.run",
            side_effect=FileNotFoundError,
        ):
            with self.assertRaisesMessage(ChallengePackageError, "ffprobe is required"):
                import_challenge_archive(make_zip())

    def test_failed_replace_restores_source_and_media(self):
        import_challenge_archive(make_zip())
        source_manifest = self.source / "greeting" / "greeting.json"
        media_manifest = self.media / "challenges" / "greeting" / "greeting.json"
        original_source = source_manifest.read_bytes()
        original_media = media_manifest.read_bytes()
        with patch.object(
            Challenge, "save", side_effect=RuntimeError("Simulated failure")
        ):
            with self.assertRaisesMessage(RuntimeError, "Simulated failure"):
                import_challenge_archive(
                    make_zip(challenge_manifest(name="Changed Greeting")),
                    replace=True,
                )
        self.assertEqual(source_manifest.read_bytes(), original_source)
        self.assertEqual(media_manifest.read_bytes(), original_media)
        self.assertEqual(Challenge.objects.get().name, "Greeting")

    def test_bundled_demo_package_is_importable(self):
        folder = CHALLENGES_DIR / "forgot-password-x3"
        result = import_challenge_archive(make_zip_from_folder(folder))
        self.assertEqual(result.challenge.slug, "forgot-password-x3")
        self.assertEqual(result.turn_count, 13)

    def test_ignores_common_macos_metadata(self):
        upload = make_zip(
            extra_entries={
                "__MACOSX/._greeting": b"metadata",
                "._greeting": b"metadata",
                ".DS_Store": b"metadata",
            }
        )
        result = import_challenge_archive(upload)
        self.assertEqual(result.challenge.slug, "greeting")

    def test_existing_slug_requires_replace_and_preserves_id(self):
        first = import_challenge_archive(make_zip())
        with self.assertRaisesMessage(ChallengePackageError, "already exists"):
            import_challenge_archive(
                make_zip(challenge_manifest(name="Updated Greeting"))
            )
        second = import_challenge_archive(
            make_zip(challenge_manifest(name="Updated Greeting")),
            replace=True,
        )
        self.assertTrue(second.replaced)
        self.assertEqual(second.challenge.pk, first.challenge.pk)
        self.assertEqual(Challenge.objects.get().name, "Updated Greeting")

    def test_rejects_path_traversal(self):
        for entry in ("../evil.txt", "/evil.txt", "greeting\\..\\evil.txt"):
            with self.subTest(entry=entry):
                with self.assertRaises(ChallengePackageError):
                    import_challenge_archive(make_zip(extra_entries={entry: b"bad"}))

    def test_rejects_unsupported_file_type(self):
        with self.assertRaisesMessage(ChallengePackageError, "unsupported file type"):
            import_challenge_archive(
                make_zip(extra_entries={"greeting/run.sh": b"bad"})
            )

    def test_rejects_multiple_top_level_folders(self):
        with self.assertRaisesMessage(ChallengePackageError, "exactly one top-level"):
            import_challenge_archive(
                make_zip(extra_entries={"other/readme.txt": b"other"})
            )

    def test_rejects_folder_name_that_does_not_match_slug(self):
        with self.assertRaisesMessage(ChallengePackageError, "slug must match"):
            import_challenge_archive(make_zip(folder_name="wrong-name"))

    def test_rejects_invalid_zip(self):
        upload = SimpleUploadedFile(
            "challenge.zip",
            b"not a zip",
            content_type="application/zip",
        )
        with self.assertRaisesMessage(ChallengePackageError, "valid .zip"):
            import_challenge_archive(upload)

    def test_reports_decompression_failure_as_package_error(self):
        with self.assertRaisesMessage(ChallengePackageError, "Could not extract"):
            import_challenge_archive(make_corrupt_zip())
        self.assertEqual(Challenge.objects.count(), 0)
        self.assertEqual(list(self.source.iterdir()), [])

    def test_rejects_symbolic_links(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            info = zipfile.ZipInfo("greeting/link")
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(info, "target")
        upload = SimpleUploadedFile(
            "challenge.zip",
            buffer.getvalue(),
            content_type="application/zip",
        )
        with self.assertRaisesMessage(ChallengePackageError, "symbolic link"):
            import_challenge_archive(upload)

    def test_enforces_file_count_limit(self):
        with override_settings(CHALLENGE_IMPORT_MAX_FILES=1):
            with self.assertRaisesMessage(ChallengePackageError, "more than 1 files"):
                import_challenge_archive(make_zip())

    def test_enforces_archive_size_limit(self):
        with override_settings(CHALLENGE_IMPORT_MAX_ARCHIVE_BYTES=10):
            with self.assertRaisesMessage(ChallengePackageError, "MB or smaller"):
                import_challenge_archive(make_zip())

    def test_enforces_uncompressed_size_limit(self):
        with override_settings(CHALLENGE_IMPORT_MAX_UNCOMPRESSED_BYTES=10):
            with self.assertRaisesMessage(ChallengePackageError, "expands beyond"):
                import_challenge_archive(make_zip())
