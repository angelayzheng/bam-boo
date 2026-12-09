from collections.abc import Sequence
from typing import Protocol


class ToneVectorRepository(Protocol):
    """Read access to stored word embeddings.

    ``get_vector`` returns ``None`` for unknown words and raises ``ValueError``
    when a stored vector cannot be decoded.
    """

    def has_vectors(self) -> bool: ...

    def get_vector(self, word: str) -> Sequence[float] | None: ...
