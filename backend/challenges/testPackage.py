import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from .adapters.package import (
    ChallengePackageError,
    iter_conversation_nodes,
    load_challenge_package,
)
from testsupport.challenges import challenge_manifest, write_package


class ChallengePackageTests(SimpleTestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_loads_and_normalizes_a_package(self):
        loaded = load_challenge_package(
            write_package(self.root, challenge_manifest(difficulty="1"))
        )
        self.assertEqual(loaded.slug, "greeting")
        self.assertEqual(loaded.turn_count, 3)
        self.assertIs(type(loaded.metadata["difficulty"]), int)
        self.assertEqual(
            loaded.conversation_tree["text_file"],
            "challenges/greeting/transcripts/q1.txt",
        )
        self.assertEqual(
            [
                node["node_key"]
                for node in iter_conversation_nodes(loaded.conversation_tree)
            ],
            ["q1", "r1", "q2"],
        )

    def test_reports_package_file_errors(self):
        for label, message, mutate in (
            (
                "missing media",
                "Missing or empty file",
                lambda folder: (folder / "audio" / "q1.mp3").unlink(),
            ),
            (
                "invalid utf8",
                "Invalid challenge package",
                lambda folder: (folder / "transcripts" / "q1.txt").write_bytes(
                    b"invalid \x92 text"
                ),
            ),
            (
                "missing manifest",
                "Invalid challenge package",
                lambda folder: (folder / "greeting.json").unlink(),
            ),
        ):
            with self.subTest(label):
                folder = write_package(self.root, challenge_manifest())
                mutate(folder)
                with self.assertRaisesMessage(ChallengePackageError, message):
                    load_challenge_package(folder)
