from unittest import TestCase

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


class ListGroupsUseCaseTests(TestCase):
    def test_interactor_returns_repository_groups(self):
        repo = FakeGroupRepository(
            [GroupData(id=2, name="Alpha team"), GroupData(id=1, name="Zeta team")]
        )
        output = RecordingOutput()

        ListGroupsInteractor(groups=repo, presenter=output).execute()

        self.assertEqual(repo.calls, 1)
        self.assertEqual(len(output.successes), 1)
        self.assertEqual(output.successes[0].groups, tuple(repo.groups))
