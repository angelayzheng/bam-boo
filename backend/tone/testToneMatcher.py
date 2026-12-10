from django.test import SimpleTestCase, TestCase

from tone.adapters.errors import ToneAnswerUnknown, ToneUnavailable
from tone.adapters.toneVectorRepository import DjangoToneVectorRepository
from tone.adapters.vectorToneMatcher import VectorToneMatcher
from tone.management.commands.load_vectors import _vector_bytes
from tone.models import ToneVector


class VectorToneMatcherTests(TestCase):
    def setUp(self):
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
        vectors = InMemoryToneVectors({"calm": [2.0, 0.0], "relaxed": [3.0, 4.0]})
        matcher = VectorToneMatcher(vectors)

        self.assertAlmostEqual(matcher.similarity("calm", "relaxed"), 0.6)
        self.assertEqual(vectors.lookups, ["calm", "relaxed"])
