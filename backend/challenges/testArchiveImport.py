import io
import stat
import zipfile
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings

from challenges.adapters.archives import extract_challenge_archive

from challenges.adapters.importer import import_challenge_archive
from challenges.adapters.package import ChallengePackageError
from .models import Challenge
from testsupport.challenges import (
    MediaTestCase,
    challenge_manifest,
    make_corrupt_zip,
    make_zip,
)


def make_archive(entries):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in entries:
            archive.writestr(name, content)
    return SimpleUploadedFile(
        "challenge.zip", buffer.getvalue(), content_type="application/zip"
    )


def encrypted_archive():
    upload = make_archive([("greeting/greeting.json", "{}")])
    data = bytearray(upload.read())
    for signature, offset in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        index = data.index(signature)
        flags = int.from_bytes(data[index + offset : index + offset + 2], "little")
        data[index + offset : index + offset + 2] = (flags | 1).to_bytes(2, "little")
    return SimpleUploadedFile(
        "challenge.zip", bytes(data), content_type="application/zip"
    )


def symlink_archive():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        info = zipfile.ZipInfo("greeting/link")
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, "target")
    return SimpleUploadedFile(
        "challenge.zip", buffer.getvalue(), content_type="application/zip"
    )


class ChallengeArchiveImportTests(MediaTestCase):
    def test_imports_a_valid_zip(self):
        result = import_challenge_archive(make_zip())
        self.assertFalse(result.replaced)
        self.assertEqual(result.turn_count, 3)
        challenge = Challenge.objects.get(slug="greeting")
        for field in ("audio_file", "text_file"):
            self.assertTrue((self.media / challenge.conversation_tree[field]).is_file())
        self.assertTrue(
            (self.media / "challenges" / "greeting" / "greeting.json").is_file()
        )
        self.assertTrue((self.source / "greeting" / "greeting.json").is_file())
        self.assertTrue((self.source / "greeting" / "audio" / "q1.mp3").is_file())

    def test_rejects_invalid_audio_and_missing_ffprobe(self):
        with self.assertRaisesMessage(
            ChallengePackageError, "Invalid challenge package"
        ):
            import_challenge_archive(make_zip(audio_bytes=b"not audio"))
        with patch(
            "challenges.adapters.audio.subprocess.run", side_effect=FileNotFoundError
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

    def test_rejects_bad_packages_and_respects_limits(self):
        for upload, message in (
            (
                SimpleUploadedFile(
                    "challenge.zip", b"not a zip", content_type="application/zip"
                ),
                "valid .zip",
            ),
            (make_corrupt_zip(), "Could not extract"),
        ):
            with self.subTest(message=message):
                with self.assertRaisesMessage(ChallengePackageError, message):
                    import_challenge_archive(upload)
        self.assertEqual(Challenge.objects.count(), 0)
        self.assertEqual(list(self.source.iterdir()), [])
        for setting, value, message in (
            ("CHALLENGE_IMPORT_MAX_FILES", 1, "more than 1 files"),
            ("CHALLENGE_IMPORT_MAX_ARCHIVE_BYTES", 10, "MB or smaller"),
            ("CHALLENGE_IMPORT_MAX_UNCOMPRESSED_BYTES", 10, "expands beyond"),
        ):
            with self.subTest(setting), override_settings(**{setting: value}):
                with self.assertRaisesMessage(ChallengePackageError, message):
                    import_challenge_archive(make_zip())


class ArchiveSecurityTests(SimpleTestCase):
    def assert_rejected(self, upload, message):
        with TemporaryDirectory() as root:
            with self.assertRaisesMessage(ChallengePackageError, message):
                extract_challenge_archive(upload, root)

    def test_rejects_empty_encrypted_duplicate_and_structural_entries(self):
        for label, upload, message in (
            ("empty", make_archive([]), "The ZIP is empty."),
            ("encrypted", encrypted_archive(), "encrypted file"),
            (
                "casefold duplicate",
                make_archive(
                    [("greeting/a.txt", "first"), ("greeting/A.TXT", "second")]
                ),
                "duplicate file",
            ),
            (
                "top-level file",
                make_archive(
                    [("greeting/greeting.json", "{}"), ("README.txt", "nope")]
                ),
                "exactly one top-level challenge folder",
            ),
            (
                "reserved filename",
                make_archive([("greeting/CON.txt", "reserved")]),
                "reserved filename",
            ),
            ("symlink", symlink_archive(), "symbolic link"),
        ):
            with self.subTest(label):
                self.assert_rejected(upload, message)

    def test_rejects_unsafe_paths_and_unsupported_types(self):
        for label, name, message in (
            ("traversal", "../evil.txt", "path traversal"),
            ("absolute", "/evil.txt", "absolute path"),
            ("backslash", "greeting\\..\\evil.txt", "backslash"),
            ("unsupported", "greeting/run.sh", "unsupported file type"),
        ):
            with self.subTest(label):
                self.assert_rejected(make_archive([(name, "bad")]), message)
