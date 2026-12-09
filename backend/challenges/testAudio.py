import json
import subprocess
from unittest.mock import patch

from django.test import SimpleTestCase

from .adapters.audio import AudioValidationError, probe_audio
from testsupport.challenges import VALID_MP3_PATH


def completed(*, stdout="", stderr="", returncode=0):
    return subprocess.CompletedProcess(
        args=[], returncode=returncode, stdout=stdout, stderr=stderr
    )


class AudioProbeTests(SimpleTestCase):
    def test_reads_real_mp3_metadata(self):
        info = probe_audio(VALID_MP3_PATH)
        self.assertEqual(info.codec_name, "mp3")
        self.assertGreater(info.duration, 0)

    def test_reports_missing_ffprobe(self):
        with patch(
            "challenges.adapters.audio.subprocess.run",
            side_effect=FileNotFoundError,
        ):
            with self.assertRaisesMessage(AudioValidationError, "ffprobe is required"):
                probe_audio(VALID_MP3_PATH)

    def test_maps_probe_failures_to_audio_errors(self):
        def stream(**overrides):
            return json.dumps(
                {"streams": [{"codec_name": "mp3", "duration": "1.0", **overrides}]}
            )

        no_duration = json.dumps(
            {
                "streams": [{"codec_name": "mp3", "duration": "0"}],
                "format": {"duration": "N/A"},
            }
        )

        for result, message in (
            (completed(stderr="invalid data", returncode=1), "invalid data"),
            (completed(stdout="not json"), "invalid JSON"),
            (completed(stdout=json.dumps({"streams": []})), "no audio stream"),
            (completed(stdout=stream(codec_name="aac")), "Expected MP3"),
            (completed(stdout=no_duration), "duration is missing"),
        ):
            with (
                self.subTest(message=message),
                patch("challenges.adapters.audio.subprocess.run", return_value=result),
            ):
                with self.assertRaisesMessage(AudioValidationError, message):
                    probe_audio(VALID_MP3_PATH)
