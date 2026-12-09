import mimetypes
import shutil
from copy import deepcopy
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

from .adapters import package
from .models import Challenge
from testsupport.challenges import MediaTestCase, challenge_manifest, write_package


class ChallengeValidationTests(MediaTestCase):
    def create_challenge(self, slug="greeting", challenge_date=None):
        source_folder = write_package(self.source, challenge_manifest(slug=slug))
        shutil.copytree(source_folder, self.media / "challenges" / slug)
        loaded = package.load_challenge_package(source_folder)
        return Challenge.objects.create(
            name=loaded.metadata["name"],
            slug=loaded.slug,
            challenge_date=challenge_date or loaded.metadata["challenge_date"],
            difficulty=loaded.metadata["difficulty"],
            category=loaded.metadata["category"],
            tone=loaded.metadata["tone"],
            required_action=loaded.metadata["required_action"],
            conversation_tree=loaded.conversation_tree,
        )

    def reset(self):
        Challenge.objects.all().delete()
        shutil.rmtree(self.media / "challenges", ignore_errors=True)
        shutil.rmtree(self.source / "greeting", ignore_errors=True)

    def run_validation(self):
        stdout = StringIO()
        stderr = StringIO()
        try:
            call_command("validate_challenges", stdout=stdout, stderr=stderr)
        except CommandError as error:
            return str(error), stdout.getvalue(), stderr.getvalue()
        return None, stdout.getvalue(), stderr.getvalue()

    def assert_validation_passes(self):
        message, stdout, stderr = self.run_validation()
        self.assertIsNone(message)
        self.assertEqual(stdout.strip(), "OK")
        self.assertEqual(stderr, "")

    def validation_errors(self):
        message, _, stderr = self.run_validation()
        self.assertEqual(message, "Challenge validation failed.")
        return [line.removeprefix("ERROR: ") for line in stderr.splitlines()]

    def test_clean_database_and_retrievable_media_pass(self):
        self.create_challenge()
        self.assert_validation_passes()
        with override_settings(ROOT_URLCONF="testsupport.urls"):
            self.assert_validation_passes()

    def test_published_media_errors_are_reported(self):
        def symlink_audio(challenge):
            audio = self.media / challenge.conversation_tree["audio_file"]
            target = audio.with_name("target.mp3")
            target.write_bytes(audio.read_bytes())
            audio.unlink()
            audio.symlink_to(target)

        for label, mutate, message in (
            (
                "missing transcript",
                lambda c: (self.media / c.conversation_tree["text_file"]).unlink(),
                "media file is missing",
            ),
            (
                "blank transcript",
                lambda c: (self.media / c.conversation_tree["text_file"]).write_text(
                    "   \n", encoding="utf-8"
                ),
                "transcript is blank",
            ),
            (
                "invalid utf8",
                lambda c: (self.media / c.conversation_tree["text_file"]).write_bytes(
                    b"invalid \x92 text"
                ),
                "transcript is not valid UTF-8",
            ),
            ("symlink", symlink_audio, "must not be a symbolic link"),
        ):
            with self.subTest(label):
                self.reset()
                challenge = self.create_challenge()
                mutate(challenge)
                self.assertTrue(
                    any(message in error for error in self.validation_errors())
                )

    def test_missing_source_package_is_reported(self):
        self.create_challenge()
        shutil.rmtree(self.source / "greeting")
        self.assertTrue(
            any(
                "source package folder is missing" in error
                for error in self.validation_errors()
            )
        )

    @override_settings(ROOT_URLCONF="testsupport.brokenUrls")
    def test_unretrievable_media_url_fails(self):
        self.create_challenge()
        self.assertTrue(
            any("media URL returned HTTP 404" in e for e in self.validation_errors())
        )

    def test_media_mime_mismatch_fails(self):
        self.create_challenge()
        real_guess = mimetypes.guess_type

        def wrong_mp3(path):
            if str(path).endswith(".mp3"):
                return ("audio/wav", None)
            return real_guess(path)

        with patch(
            "challenges.adapters.validation.mimetypes.guess_type", side_effect=wrong_mp3
        ):
            errors = self.validation_errors()
        self.assertTrue(any("expected media type 'audio/mpeg'" in e for e in errors))

    def test_missing_media_root_fails_environment_validation(self):
        self.create_challenge()
        with override_settings(MEDIA_ROOT=Path(self.media) / "missing"):
            errors = self.validation_errors()
        self.assertTrue(any("MEDIA_ROOT is not a directory" in e for e in errors))

    def test_wrong_published_path_fails(self):
        challenge = self.create_challenge()
        tree = deepcopy(challenge.conversation_tree)
        tree["text_file"] = "challenges/greeting/other/q1.txt"
        challenge.conversation_tree = tree
        challenge.save()
        self.assertTrue(
            any("stored path must be" in e for e in self.validation_errors())
        )
