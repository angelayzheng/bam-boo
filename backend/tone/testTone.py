import gzip
import sys
import tempfile
from array import array
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from tone.management.commands.load_vectors import Command, _vector_bytes
from tone.models import ToneVector
from challenges.models import Challenge

# A tiny three-word, two-dimension dataset that exercises the full load path
# without needing the real 300-dimension Numberbatch file.
SAMPLE_VECTORS = (
    ("cat", ["0.1", "-0.2"]),
    ("dog", ["0.3", "0.4"]),
    ("bird", ["-0.5", "0.6"]),
)


def _write_vectors_gz(path, vectors=SAMPLE_VECTORS, *, dimension=2, header_count=None):
    """Write a minimal Numberbatch-format gzip file."""
    count = header_count if header_count is not None else len(vectors)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        fh.write(f"{count} {dimension}\n")
        for word, values in vectors:
            fh.write(f"{word} {' '.join(values)}\n")


class ToneVectorModelTests(TestCase):
    def test_create_and_retrieve(self):
        blob = _vector_bytes(["0.1", "-0.2"])
        tv = ToneVector.objects.create(word="hello", vector=blob)
        tv.refresh_from_db()
        self.assertEqual(tv.word, "hello")
        self.assertIsInstance(tv.vector, (bytes, memoryview))

    def test_str_returns_word(self):
        tv = ToneVector(word="goodbye")
        self.assertEqual(str(tv), "goodbye")

    def test_word_is_unique(self):
        ToneVector.objects.create(word="unique", vector=b"\x00")
        with self.assertRaises(Exception):
            ToneVector.objects.create(word="unique", vector=b"\x01")


class VectorBytesTests(TestCase):
    def test_round_trip(self):
        values = ["1.5", "-2.0", "0.0"]
        blob = _vector_bytes(values)
        restored = array("f")
        restored.frombytes(blob)
        if sys.byteorder != "little":
            restored.byteswap()
        self.assertEqual(len(restored), 3)
        self.assertAlmostEqual(restored[0], 1.5, places=5)
        self.assertAlmostEqual(restored[1], -2.0, places=5)
        self.assertAlmostEqual(restored[2], 0.0, places=5)

    def test_output_is_bytes(self):
        self.assertIsInstance(_vector_bytes(["0.0"]), bytes)


class LoadVectorsCommandTests(TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.data_file = Path(self.tmpdir.name) / "vectors.txt.gz"

    def _load(self, **kwargs):
        out = StringIO()
        err = StringIO()
        kwargs.setdefault("file", str(self.data_file))
        call_command("load_vectors", stdout=out, stderr=err, **kwargs)
        return out.getvalue(), err.getvalue()

    def test_loads_all_vectors(self):
        _write_vectors_gz(self.data_file)
        out, _ = self._load()
        self.assertEqual(ToneVector.objects.count(), 3)
        self.assertIn("3", out)
        for word, values in SAMPLE_VECTORS:
            tv = ToneVector.objects.get(word=word)
            restored = array("f")
            restored.frombytes(bytes(tv.vector))
            if sys.byteorder != "little":
                restored.byteswap()
            self.assertEqual(len(restored), 2)
            self.assertAlmostEqual(restored[0], float(values[0]), places=5)
            self.assertAlmostEqual(restored[1], float(values[1]), places=5)

    def test_is_idempotent(self):
        _write_vectors_gz(self.data_file)
        self._load()
        self._load()
        self.assertEqual(ToneVector.objects.count(), 3)

    def test_clear_removes_existing_rows_before_load(self):
        ToneVector.objects.create(word="old", vector=b"\x00")
        _write_vectors_gz(self.data_file)
        out, _ = self._load(clear=True)
        self.assertIn("Cleared 1 existing rows", out)
        self.assertEqual(ToneVector.objects.count(), 3)
        self.assertFalse(ToneVector.objects.filter(word="old").exists())

    @patch("tone.management.commands.load_vectors.BATCH_SIZE", 1)
    def test_loads_across_batches_and_upserts_duplicate_words(self):
        _write_vectors_gz(
            self.data_file,
            vectors=(
                ("cat", ["0.1", "-0.2"]),
                ("dog", ["0.3", "0.4"]),
                ("cat", ["9.0", "9.0"]),
            ),
        )

        self._load()

        self.assertEqual(ToneVector.objects.count(), 2)
        restored = array("f")
        restored.frombytes(bytes(ToneVector.objects.get(word="cat").vector))
        if sys.byteorder != "little":
            restored.byteswap()
        self.assertEqual(list(restored), [9.0, 9.0])

    def test_corrupt_gzip_raises_and_preserves_existing_rows(self):
        ToneVector.objects.create(word="old", vector=b"\x00")
        self.data_file.write_bytes(b"not a gzip file")

        with self.assertRaises(OSError):
            self._load(clear=True)

        self.assertTrue(ToneVector.objects.filter(word="old").exists())

    def test_non_numeric_vectors_are_rejected(self):
        with gzip.open(self.data_file, "wt", encoding="utf-8") as fh:
            fh.write("1 2\n")
            fh.write("word not-a-number 0.2\n")

        with self.assertRaises(ValueError):
            self._load()

    def test_clear_rolls_back_when_the_replacement_load_fails(self):
        ToneVector.objects.create(word="old", vector=b"\x00")
        with gzip.open(self.data_file, "wt", encoding="utf-8") as fh:
            fh.write("1 3\n")
            fh.write("word 0.1 0.2\n")

        with self.assertRaisesMessage(CommandError, "Invalid vector on line"):
            self._load(clear=True)

        self.assertTrue(ToneVector.objects.filter(word="old").exists())

    def test_setup_downloads_missing_file_automatically(self):
        missing = Path(self.tmpdir.name) / "missing.gz"
        with patch(
            "tone.management.commands.load_vectors.urlretrieve"
        ) as mock_retrieve:

            def fake_download(url, dest):
                _write_vectors_gz(Path(dest))

            mock_retrieve.side_effect = fake_download
            out, _ = self._load(file=str(missing))

        mock_retrieve.assert_called_once()
        self.assertTrue(missing.is_file())
        self.assertIn("Download complete", out)
        self.assertEqual(ToneVector.objects.count(), 3)

    def test_load_missing_file_raises(self):
        command = Command()
        with self.assertRaisesMessage(
            CommandError, f"Numberbatch file does not exist: {self.data_file}"
        ):
            command._load_vectors(self.data_file, clear=False)

    def test_failed_download_removes_partial_file(self):
        missing = Path(self.tmpdir.name) / "missing.gz"
        partial = missing.with_name(missing.name + ".part")

        def failed_download(url, dest):
            Path(dest).write_bytes(b"incomplete download")
            raise OSError("download failed")

        with patch(
            "tone.management.commands.load_vectors.urlretrieve",
            side_effect=failed_download,
        ):
            with self.assertRaisesMessage(OSError, "download failed"):
                self._load(file=str(missing))

        self.assertFalse(missing.exists())
        self.assertFalse(partial.exists())
        self.assertEqual(ToneVector.objects.count(), 0)

    def test_invalid_header_raises(self):
        with gzip.open(self.data_file, "wt", encoding="utf-8") as fh:
            fh.write("bad header line\n")
        with self.assertRaisesMessage(CommandError, "invalid header"):
            self._load()

    def test_wrong_dimension_raises(self):
        with gzip.open(self.data_file, "wt", encoding="utf-8") as fh:
            fh.write("1 3\n")
            fh.write("word 0.1 0.2\n")  # only 2 values, header says 3
        with self.assertRaisesMessage(CommandError, "Invalid vector on line"):
            self._load()

    def test_header_count_mismatch_warns(self):
        _write_vectors_gz(self.data_file, header_count=999)
        _, err = self._load()
        self.assertIn("999", err)

    def test_skips_loading_when_vectors_already_exist(self):
        _write_vectors_gz(self.data_file)
        self._load()
        original = array("f")
        original.frombytes(bytes(ToneVector.objects.get(word="cat").vector))
        if sys.byteorder != "little":
            original.byteswap()
        # Rewrite with different values for cat.
        updated = [
            ("cat", ["9.0", "-9.0"]),
            ("dog", ["0.3", "0.4"]),
            ("bird", ["-0.5", "0.6"]),
        ]
        _write_vectors_gz(self.data_file, vectors=updated)
        out, _ = self._load()
        self.assertEqual(ToneVector.objects.count(), 3)
        new = array("f")
        new.frombytes(bytes(ToneVector.objects.get(word="cat").vector))
        if sys.byteorder != "little":
            new.byteswap()
        self.assertIn("Vectors already loaded; skipping.", out)
        self.assertAlmostEqual(new[0], original[0], places=5)


class VectorToneMatcherTests(TestCase):
    def setUp(self):
        from tone.adapters.vectorToneMatcher import VectorToneMatcher

        for word, values in {
            "calm": [2, 0],
            "relaxed": [3, 4],
            "angry": [-1, 0],
            "neutral": [0, 1],
            "very": [0, 2],
            "very_calm": [1, 0],
        }.items():
            ToneVector.objects.create(word=word, vector=_vector_bytes(map(str, values)))
        self.matcher = VectorToneMatcher()

    def score(self, first, second):
        return self.matcher.similarity(first, second)

    def test_cosine_uses_magnitudes_and_preserves_negative_values(self):
        for first, second, expected in [
            ("calm", "calm", 1),
            ("calm", "relaxed", 0.6),
            ("calm", "neutral", 0),
            ("calm", "angry", -1),
            ("relaxed", "calm", 0.6),
        ]:
            with self.subTest(first=first, second=second):
                self.assertAlmostEqual(self.score(first, second), expected)

    def test_normalizes_case_whitespace_and_punctuation(self):
        self.assertAlmostEqual(self.score(" CALM! ", "calm"), 1)

    def test_prefers_numberbatch_phrase_vector(self):
        self.assertAlmostEqual(self.score("very calm", "calm"), 1)

    def test_averages_words_for_missing_phrase(self):
        self.assertAlmostEqual(self.score("calm neutral", "calm"), 2 / (5**0.5))

    def test_unknown_words_are_not_silently_ignored(self):
        from tone.adapters.errors import ToneAnswerUnknown

        for first, second in [
            ("unknown", "calm"),
            ("calm unknown", "calm"),
        ]:
            with self.subTest(first=first, second=second):
                with self.assertRaises(ToneAnswerUnknown):
                    self.score(first, second)

    def test_missing_reference_vector_is_unavailable(self):
        from tone.adapters.errors import ToneUnavailable

        with self.assertRaises(ToneUnavailable):
            self.score("calm", "unknown")

    def test_unloaded_database_is_unavailable(self):
        from tone.adapters.errors import ToneUnavailable

        ToneVector.objects.all().delete()
        with self.assertRaises(ToneUnavailable):
            self.score("calm", "calm")

    def test_invalid_vectors_are_unavailable(self):
        from tone.adapters.errors import ToneUnavailable

        for values in [[], [0, 0], [1], [float("nan"), 1], [float("inf"), 1]]:
            ToneVector.objects.filter(word="calm").update(
                vector=_vector_bytes(map(str, values))
            )
            with self.subTest(values=values):
                with self.assertRaises(ToneUnavailable):
                    self.score("calm", "neutral")
        ToneVector.objects.filter(word="calm").update(vector=b"invalid")
        with self.assertRaises(ToneUnavailable):
            self.score("calm", "neutral")
