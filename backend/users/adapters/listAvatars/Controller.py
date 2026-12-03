from users.useCases.listAvatars.InputBoundary import ListAvatarsInputBoundary


class ListAvatarsController:
    def __init__(self, interactor: ListAvatarsInputBoundary):
        self._interactor = interactor

    def execute(self) -> None:
        self._interactor.execute()
