"""Django storage adapter for ConceptNet Numberbatch tone vectors."""

import sys
from array import array
from collections.abc import Iterable, Sequence

from tone.models import ToneVector


class DjangoToneVectorRepository:
    def has_vectors(self) -> bool:
        return ToneVector.objects.exists()

    def get_vector(self, word: str) -> Sequence[float] | None:
        row = ToneVector.objects.filter(word=word).first()
        if row is None:
            return None
        return _decode(row.vector)


def encode_vector(values: Iterable[float | str]) -> bytes:
    """Encode values in the stored little-endian float32 format."""
    vector = array("f", (float(value) for value in values))
    if sys.byteorder != "little":
        vector.byteswap()
    return vector.tobytes()


def _decode(blob) -> list[float]:
    try:
        values = array("f")
        values.frombytes(bytes(blob))
    except (TypeError, ValueError) as exc:
        raise ValueError("Stored tone vector is not a float32 array.") from exc
    if sys.byteorder != "little":
        values.byteswap()
    return list(values)
