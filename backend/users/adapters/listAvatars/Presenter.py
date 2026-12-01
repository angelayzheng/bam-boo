from users.useCases.listAvatars.OutputBoundary import ListAvatarsOutputBoundary
from users.useCases.listAvatars.OutputData import ListAvatarsOutputData


class ListAvatarsPresenter(ListAvatarsOutputBoundary):
    def __init__(self):
        self.response_body: dict = {}
        self.status_code = 200

    def prepare_success_view(self, output_data: ListAvatarsOutputData) -> None:
        self.response_body = {
            "version": output_data.version,
            "default": output_data.default,
            "avatars": [
                {
                    "id": avatar.id,
                    "label": avatar.label,
                    "asset_url": avatar.asset_url,
                }
                for avatar in output_data.avatars
            ],
            "fallback": {
                "label": output_data.fallback.label,
                "asset_url": output_data.fallback.asset_url,
            },
        }
        self.status_code = 200
