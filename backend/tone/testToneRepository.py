from django.test import TestCase

from tone.adapters.toneVectorRepository import (
    DjangoToneVectorRepository,
    encode_vector,
)
from tone.management.commands.load_vectors import _vector_bytes
from tone.models import ToneVector


class DjangoToneVectorRepositoryTests(TestCase):
    def setUp(self):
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


class EncodeVectorTests(TestCase):
    def test_encoded_vectors_round_trip_through_the_repository(self):
        blob = encode_vector([1.5, -2.0])
        self.assertEqual(blob, _vector_bytes(["1.5", "-2.0"]))
        ToneVector.objects.create(word="calm", vector=blob)
        self.assertEqual(
            list(DjangoToneVectorRepository().get_vector("calm")), [1.5, -2.0]
        )
