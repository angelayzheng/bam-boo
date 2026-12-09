"""Cosine-similarity tone matcher backed by the tone-vector repository port."""

import math
import re

from play.useCases.manageChallengeRun.Errors import ToneAnswerUnknown, ToneUnavailable
from tone.useCases.ports import ToneVectorRepository


def _normalized_words(text):
    return re.sub(r"[^\w\s-]", " ", text.casefold()).split()


class VectorToneMatcher:
    """Reports raw cosine similarity in [-1, 1].

    Whether a similarity counts as correct is decided only by
    ``AnswerMatching.TONE_SIMILARITY_THRESHOLD`` in the play domain.
    """

    def __init__(self, vectors: ToneVectorRepository):
        self._vectors = vectors

    def similarity(self, answer, reference):
        if not self._vectors.has_vectors():
            raise ToneUnavailable("Tone vectors are unavailable.")
        first = self._vector_for(answer, answer_vector=True)
        second = self._vector_for(reference, answer_vector=False)
        if len(first) != len(second):
            raise ToneUnavailable("Tone vectors have different dimensions.")
        first_norm = math.sqrt(sum(value * value for value in first))
        second_norm = math.sqrt(sum(value * value for value in second))
        if (
            not first_norm
            or not second_norm
            or not all(math.isfinite(value) for value in first + second)
        ):
            raise ToneUnavailable("Tone vectors are invalid.")
        return sum(a * b for a, b in zip(first, second)) / (first_norm * second_norm)

    def _vector_for(self, text, *, answer_vector):
        words = _normalized_words(text)
        if not words:
            raise ToneAnswerUnknown("Unknown tone answer.")
        phrase = self._lookup("_".join(words))
        if phrase is not None:
            return phrase
        vectors = []
        for word in words:
            vector = self._lookup(word)
            if vector is None:
                if answer_vector:
                    raise ToneAnswerUnknown("Unknown tone answer.")
                raise ToneUnavailable("Reference tone vector is unavailable.")
            vectors.append(vector)
        if len({len(vector) for vector in vectors}) != 1:
            raise ToneUnavailable("Tone vectors are invalid.")
        return [
            sum(vector[i] for vector in vectors) / len(vectors)
            for i in range(len(vectors[0]))
        ]

    def _lookup(self, word):
        try:
            vector = self._vectors.get_vector(word)
        except ValueError as exc:
            raise ToneUnavailable("Tone vectors are invalid.") from exc
        if vector is None:
            return None
        vector = list(vector)
        if not vector or not all(math.isfinite(value) for value in vector):
            raise ToneUnavailable("Tone vectors are invalid.")
        return vector
