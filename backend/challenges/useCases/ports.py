from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import BinaryIO, Protocol

from challenges.domain.challenge import Challenge


class ChallengeRepository(Protocol):
    def list(self) -> Sequence[Challenge]: ...

    def list_filtered(
        self,
        *,
        category: str | None = None,
        challenge_date: date | None = None,
        difficulty: int | None = None,
    ) -> Sequence[Challenge]: ...

    def get_by_slug(self, slug: str) -> Challenge | None: ...

    def get_by_name(self, name: str) -> Challenge | None: ...

    def get_by_date(self, challenge_date: date) -> Challenge | None: ...

    def save(self, challenge: Challenge) -> Challenge: ...


class LoadedChallengePackage(Protocol):
    folder: Path
    slug: str
    metadata: Mapping[str, object]
    conversation_tree: Mapping[str, object]
    files: frozenset[str]
    turn_count: int


class PreparedChallengePackage(Protocol):
    challenge: Challenge
    source: LoadedChallengePackage


class PackageSource(Protocol):
    def load(self, folder: Path) -> LoadedChallengePackage: ...


class PackageArchiveExtractor(Protocol):
    def extract(self, archive: BinaryIO) -> AbstractContextManager[Path]: ...


class AudioValidator(Protocol):
    def validate(self, folder: Path, relative_path: str) -> None: ...


class MediaStore(Protocol):
    def install(
        self, packages: Sequence[PreparedChallengePackage], *, replace: bool
    ) -> None: ...


class ChallengeValidationGateway(Protocol):
    def database_errors(self) -> Sequence[str]: ...

    def environment_errors(self) -> Sequence[str]: ...

    def challenge_errors(self) -> Sequence[str]: ...


@dataclass(frozen=True)
class ChallengeRecord:
    id: int
    name: str
    challenge_date: date
    slug: str | None
    difficulty: int | None
    category: str | None
    playable: bool = True


class ChallengeCalendarRepository(Protocol):
    def challenges_in_month(self, year: int, month: int) -> list[ChallengeRecord]: ...

    def best_scores(self, user_id: int, challenge_ids: list[int]) -> dict[int, int]:
        """Map of challenge id to the user's best score."""
        ...
