from users.useCases.listGroups.InputBoundary import ListGroupsInputBoundary


class ListGroupsController:
    def __init__(self, interactor: ListGroupsInputBoundary):
        self._interactor = interactor

    def execute(self) -> None:
        self._interactor.execute()
