import gzip
import sys
import tempfile
from array import array
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase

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
        from tone.adapters.toneVectorRepository import DjangoToneVectorRepository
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
        self.matcher = VectorToneMatcher(DjangoToneVectorRepository())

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


class DjangoToneVectorRepositoryTests(TestCase):
    def setUp(self):
        from tone.adapters.toneVectorRepository import DjangoToneVectorRepository

        self.repository = DjangoToneVectorRepository()

    def test_reports_whether_any_vectors_are_loaded(self):
        self.assertFalse(self.repository.has_vectors())
        ToneVector.objects.create(word="calm", vector=_vector_bytes(["1", "0"]))
        self.assertTrue(self.repository.has_vectors())

    def test_decodes_stored_vectors_and_returns_none_for_unknown_words(self):
        ToneVector.objects.create(word="calm", vector=_vector_bytes(["1.5", "-2"]))
        self.assertEqual(list(self.repository.get_vector("calm")), [1.5, -2.0])
        self.assertIsNone(self.repository.get_vector("unknown"))

    def test_undecodable_blob_raises_value_error(self):
        ToneVector.objects.create(word="broken", vector=b"invalid")
        with self.assertRaises(ValueError):
            self.repository.get_vector("broken")


class InMemoryToneVectors:
    def __init__(self, vectors):
        self.vectors = vectors
        self.lookups = []

    def has_vectors(self):
        return bool(self.vectors)

    def get_vector(self, word):
        self.lookups.append(word)
        return self.vectors.get(word)


class VectorToneMatcherPortTests(SimpleTestCase):
    def test_scores_through_the_repository_port_without_the_database(self):
        from tone.adapters.vectorToneMatcher import VectorToneMatcher

        vectors = InMemoryToneVectors({"calm": [2.0, 0.0], "relaxed": [3.0, 4.0]})
        matcher = VectorToneMatcher(vectors)

        self.assertAlmostEqual(matcher.similarity("calm", "relaxed"), 0.6)
        self.assertEqual(vectors.lookups, ["calm", "relaxed"])


class EncodeVectorTests(TestCase):
    def test_encoded_vectors_round_trip_through_the_repository(self):
        from tone.adapters.toneVectorRepository import (
            DjangoToneVectorRepository,
            encode_vector,
        )

        blob = encode_vector([1.5, -2.0])
        self.assertEqual(blob, _vector_bytes(["1.5", "-2.0"]))
        ToneVector.objects.create(word="calm", vector=blob)
        self.assertEqual(
            list(DjangoToneVectorRepository().get_vector("calm")), [1.5, -2.0]
        )
