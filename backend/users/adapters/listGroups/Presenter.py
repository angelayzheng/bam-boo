from users.useCases.listGroups.OutputBoundary import ListGroupsOutputBoundary
from users.useCases.listGroups.OutputData import ListGroupsOutputData


class ListGroupsPresenter(ListGroupsOutputBoundary):
    def __init__(self):
        self.response_body: dict = {}
        self.status_code = 200

    def prepare_success_view(self, output_data: ListGroupsOutputData) -> None:
        self.response_body = {
            "groups": [
                {"id": group.id, "name": group.name} for group in output_data.groups
            ]
        }
        self.status_code = 200
