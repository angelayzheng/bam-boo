from unittest import TestCase
from unittest.mock import Mock

from users.adapters.listGroups.Controller import ListGroupsController
from users.adapters.listGroups.Presenter import ListGroupsPresenter
from users.useCases.groupData import GroupData
from users.useCases.listGroups.OutputData import ListGroupsOutputData


class ListGroupsPresenterTests(TestCase):
    def test_presenter_serializes_groups(self):
        presenter = ListGroupsPresenter()

        presenter.prepare_success_view(
            ListGroupsOutputData(groups=(GroupData(id=1, name="Alpha team"),))
        )

        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(
            presenter.response_body,
            {"groups": [{"id": 1, "name": "Alpha team"}]},
        )

    def test_presenter_serializes_an_empty_catalog(self):
        presenter = ListGroupsPresenter()

        presenter.prepare_success_view(ListGroupsOutputData(groups=()))

        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(presenter.response_body, {"groups": []})

    def test_controller_dispatches_to_the_interactor(self):
        interactor = Mock()
        controller = ListGroupsController(interactor)

        controller.execute()

        interactor.execute.assert_called_once_with()
