from django.test import SimpleTestCase

from users.adapters.listGroups.Controller import ListGroupsController
from users.adapters.listGroups.Presenter import ListGroupsPresenter
from users.useCases.groupData import GroupData
from users.useCases.listGroups.Interactor import ListGroupsInteractor


class RecordingOutput:
    def __init__(self):
        self.successes = []

    def prepare_success_view(self, output):
        self.successes.append(output)


class FakeGroupRepository:
    def __init__(self, groups):
        self.groups = list(groups)
        self.calls = 0

    def list_groups(self):
        self.calls += 1
        return list(self.groups)


class ListGroupsUseCaseTests(SimpleTestCase):
    def test_interactor_returns_repository_groups(self):
        repo = FakeGroupRepository(
            [GroupData(id=2, name="Alpha team"), GroupData(id=1, name="Zeta team")]
        )
        output = RecordingOutput()

        ListGroupsInteractor(groups=repo, presenter=output).execute()

        self.assertEqual(repo.calls, 1)
        self.assertEqual(len(output.successes), 1)
        self.assertEqual(output.successes[0].groups, tuple(repo.groups))

    def test_presenter_serializes_groups(self):
        repo = FakeGroupRepository([GroupData(id=1, name="Alpha team")])
        presenter = ListGroupsPresenter()

        ListGroupsController(
            ListGroupsInteractor(groups=repo, presenter=presenter)
        ).execute()

        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(
            presenter.response_body,
            {"groups": [{"id": 1, "name": "Alpha team"}]},
        )

    def test_presenter_serializes_an_empty_catalog(self):
        presenter = ListGroupsPresenter()

        ListGroupsController(
            ListGroupsInteractor(groups=FakeGroupRepository([]), presenter=presenter)
        ).execute()

        self.assertEqual(presenter.response_body, {"groups": []})
