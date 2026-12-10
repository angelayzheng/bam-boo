import sys
from array import array

from django.test import TestCase

from tone.management.commands.load_vectors import _vector_bytes
from tone.models import ToneVector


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
