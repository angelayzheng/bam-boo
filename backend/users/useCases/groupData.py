from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GroupData:
    """Framework-free snapshot of a signup group."""

    id: int
    name: str
