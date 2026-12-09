from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from challenges.adapters.audio import probe_audio
from challenges.domain.challengePackage import AudioValidationError
from testsupport.challenges import VALID_MP3_BYTES
from play.adapters.audioDuration import FfprobeAudioDuration, _duration


class AudioDurationTests(SimpleTestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        settings = override_settings(MEDIA_ROOT=self.folder.name)
        settings.enable()
        self.addCleanup(settings.disable)
        _duration.cache_clear()
        self.addCleanup(_duration.cache_clear)
        self.path = Path(self.folder.name) / "opening.mp3"
        self.path.write_bytes(VALID_MP3_BYTES)
        self.duration = FfprobeAudioDuration()

    def test_reads_recording_duration_and_reuses_probe_until_file_changes(self):
        with patch(
            "play.adapters.audioDuration.probe_audio", wraps=probe_audio
        ) as probe:
            expected = probe_audio(self.path).duration
            self.assertEqual(self.duration.seconds("opening.mp3"), expected)
            self.assertEqual(self.duration.seconds("opening.mp3"), expected)
            self.assertEqual(probe.call_count, 1)
            self.path.write_bytes(VALID_MP3_BYTES + b"\x00")
            self.duration.seconds("opening.mp3")
            self.assertEqual(probe.call_count, 2)

    def test_probe_errors_become_duration_errors(self):
        with patch(
            "play.adapters.audioDuration.probe_audio",
            side_effect=AudioValidationError("Invalid MP3"),
        ):
            with self.assertRaises(ValueError):
                self.duration.seconds("opening.mp3")

    def test_rejects_paths_outside_media_root(self):
        with self.assertRaises(ValueError):
            self.duration.seconds("../opening.mp3")
