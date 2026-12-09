from users.useCases.ports import GroupRepository

from .InputBoundary import ListGroupsInputBoundary
from .OutputBoundary import ListGroupsOutputBoundary
from .OutputData import ListGroupsOutputData


class ListGroupsInteractor(ListGroupsInputBoundary):
    def __init__(
        self,
        *,
        groups: GroupRepository,
        presenter: ListGroupsOutputBoundary,
    ):
        self._groups = groups
        self._presenter = presenter

    def execute(self) -> None:
        self._presenter.prepare_success_view(
            ListGroupsOutputData(groups=tuple(self._groups.list_groups()))
        )
