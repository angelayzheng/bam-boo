from unittest import TestCase

from users.adapters.listAvatars.Controller import ListAvatarsController
from users.adapters.listAvatars.Presenter import ListAvatarsPresenter
from users.useCases.listAvatars.OutputData import (
    AvatarFallbackOutputData,
    AvatarOutputData,
    ListAvatarsOutputData,
)


class StubInteractor:
    def __init__(self):
        self.calls = 0

    def execute(self):
        self.calls += 1


class ListAvatarsPresenterTests(TestCase):
    def test_presenter_maps_the_catalog_contract(self):
        presenter = ListAvatarsPresenter()
        presenter.prepare_success_view(
            ListAvatarsOutputData(
                version="v1",
                default="spring",
                avatars=(AvatarOutputData("spring", "Spring", "/spring.svg?v=v1"),),
                fallback=AvatarFallbackOutputData("Fallback", "/fallback.svg?v=v1"),
            )
        )

        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(
            presenter.response_body,
            {
                "version": "v1",
                "default": "spring",
                "avatars": [
                    {
                        "id": "spring",
                        "label": "Spring",
                        "asset_url": "/spring.svg?v=v1",
                    }
                ],
                "fallback": {
                    "label": "Fallback",
                    "asset_url": "/fallback.svg?v=v1",
                },
            },
        )

    def test_controller_dispatches_to_the_interactor(self):
        interactor = StubInteractor()
        ListAvatarsController(interactor).execute()
        self.assertEqual(interactor.calls, 1)
