from unittest import TestCase

from users.useCases.getLeaderboard.Interactor import GetLeaderboardInteractor
from users.useCases.leaderboardData import LeaderboardEntryData


class RecordingOutput:
    def __init__(self):
        self.successes = []

    def prepare_success_view(self, output):
        self.successes.append(output)


class FakeLeaderboard:
    def __init__(self, entries):
        self.entries = entries
        self.limits = []

    def list_top(self, limit):
        self.limits.append(limit)
        return self.entries[:limit]


class GetLeaderboardInteractorTests(TestCase):
    def test_requests_ten_and_forwards_entries_to_the_output_boundary(self):
        entries = [
            LeaderboardEntryData(7, "ada", "summer", 3),
            LeaderboardEntryData(8, "grace", "spring", 2),
        ]
        repository = FakeLeaderboard(entries)
        output = RecordingOutput()

        GetLeaderboardInteractor(leaderboard=repository, presenter=output).execute()

        self.assertEqual(repository.limits, [10])
        self.assertEqual(len(output.successes), 1)
        self.assertEqual(output.successes[0].entries, tuple(entries))

    def test_forwards_an_empty_leaderboard_to_the_output_boundary(self):
        repository = FakeLeaderboard([])
        output = RecordingOutput()

        GetLeaderboardInteractor(leaderboard=repository, presenter=output).execute()

        self.assertEqual(repository.limits, [10])
        self.assertEqual(output.successes[0].entries, ())
