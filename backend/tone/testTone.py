import gzip
import sys
import tempfile
from array import array
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from tone.adapters.toneVectorRepository import DjangoToneVectorRepository
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase

from tone.adapters.errors import ToneAnswerUnknown, ToneUnavailable
from tone.management.commands.load_vectors import Command, _vector_bytes
from tone.models import ToneVector

SAMPLE_VECTORS = (
    ("cat", ["0.1", "-0.2"]),
    ("dog", ["0.3", "0.4"]),
    ("bird", ["-0.5", "0.6"]),
)


def _write_vectors_gz(path, vectors=SAMPLE_VECTORS, *, dimension=2, header_count=None):
    count = header_count if header_count is not None else len(vectors)
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        fh.write(f"{count} {dimension}\n")
        for word, values in vectors:
            fh.write(f"{word} {' '.join(values)}\n")


def _decode(blob):
    values = array("f")
    values.frombytes(bytes(blob))
    if sys.byteorder != "little":
        values.byteswap()
    return values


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

    def test_loads_vectors_and_is_idempotent(self):
        _write_vectors_gz(self.data_file)
        out, _ = self._load()
        self.assertEqual(ToneVector.objects.count(), 3)
        for word, values in SAMPLE_VECTORS:
            restored = _decode(ToneVector.objects.get(word=word).vector)
            for index, value in enumerate(values):
                self.assertAlmostEqual(restored[index], float(value), places=5)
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
        self.assertEqual(
            list(_decode(ToneVector.objects.get(word="cat").vector)), [9.0, 9.0]
        )

    def test_corrupt_inputs_raise_and_clear_rolls_back(self):
        ToneVector.objects.create(word="old", vector=b"\x00")
        cases = (
            (b"not a gzip file", True, OSError, None),
            (b"bad header line\n", True, CommandError, "invalid header"),
            (b"1 3\nword 0.1 0.2\n", True, CommandError, "Invalid vector on line"),
            (b"1 2\nword not-a-number 0.2\n", True, ValueError, "could not convert"),
        )
        for content, clear, error, message in cases:
            with self.subTest(content=content):
                if error is OSError:
                    self.data_file.write_bytes(content)
                else:
                    with gzip.open(self.data_file, "wt", encoding="utf-8") as fh:
                        fh.write(content.decode())
                if message is None:
                    with self.assertRaises(error):
                        self._load(clear=clear)
                else:
                    with self.assertRaisesMessage(error, message):
                        self._load(clear=clear)
                self.assertTrue(ToneVector.objects.filter(word="old").exists())

    def test_setup_downloads_a_missing_file_automatically(self):
        missing = Path(self.tmpdir.name) / "missing.gz"
        with patch("tone.management.commands.load_vectors.urlretrieve") as retrieve:
            retrieve.side_effect = lambda url, dest: _write_vectors_gz(Path(dest))
            out, _ = self._load(file=str(missing))
        retrieve.assert_called_once()
        self.assertTrue(missing.is_file())
        self.assertIn("Download complete", out)
        self.assertEqual(ToneVector.objects.count(), 3)

    def test_failed_download_removes_partial_file(self):
        missing = Path(self.tmpdir.name) / "missing.gz"
        partial = missing.with_name(missing.name + ".part")

        def failed_download(url, destination):
            Path(destination).write_bytes(b"incomplete download")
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

    def test_missing_file_raises_command_error(self):
        with self.assertRaisesMessage(
            CommandError, f"Numberbatch file does not exist: {self.data_file}"
        ):
            Command()._load_vectors(self.data_file, clear=False)

    def test_header_count_mismatch_warns(self):
        _write_vectors_gz(self.data_file, header_count=999)

        _, err = self._load()

        self.assertIn("Header declares 999", err)
        self.assertIn("read 3", err)

    def test_skips_loading_when_vectors_already_exist(self):
        _write_vectors_gz(self.data_file)
        self._load()
        original = _decode(ToneVector.objects.get(word="cat").vector)
        _write_vectors_gz(
            self.data_file,
            vectors=[
                ("cat", ["9.0", "-9.0"]),
                ("dog", ["0.3", "0.4"]),
                ("bird", ["-0.5", "0.6"]),
            ],
        )
        out, _ = self._load()
        self.assertEqual(ToneVector.objects.count(), 3)
        new = _decode(ToneVector.objects.get(word="cat").vector)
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
        self.matcher = VectorToneMatcher(DjangoToneVectorRepository())

    def score(self, first, second):
        return self.matcher.similarity(first, second)

    def test_cosine_uses_magnitudes_and_preserves_negative_values(self):
        for first, second, expected in (
            ("calm", "calm", 1),
            ("calm", "relaxed", 0.6),
            ("calm", "neutral", 0),
            ("calm", "angry", -1),
            ("relaxed", "calm", 0.6),
        ):
            self.assertAlmostEqual(self.score(first, second), expected)

    def test_normalizes_and_handles_phrases(self):
        self.assertAlmostEqual(self.score(" CALM! ", "calm"), 1)
        self.assertAlmostEqual(self.score("very calm", "calm"), 1)
        self.assertAlmostEqual(self.score("calm neutral", "calm"), 2 / (5**0.5))

    def test_unknown_answers_and_references_raise(self):
        for first, second in (("unknown", "calm"), ("calm unknown", "calm")):
            with self.assertRaises(ToneAnswerUnknown):
                self.score(first, second)
        with self.assertRaises(ToneUnavailable):
            self.score("calm", "unknown")
        ToneVector.objects.all().delete()
        with self.assertRaises(ToneUnavailable):
            self.score("calm", "calm")

    def test_invalid_vectors_are_unavailable(self):
        for values in ([], [0, 0], [1], [float("nan"), 1], [float("inf"), 1]):
            ToneVector.objects.filter(word="calm").update(
                vector=_vector_bytes(map(str, values))
            )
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
