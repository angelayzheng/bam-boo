from dataclasses import dataclass

from users.useCases.groupData import GroupData


@dataclass(frozen=True, slots=True)
class ListGroupsOutputData:
    groups: tuple[GroupData, ...]
