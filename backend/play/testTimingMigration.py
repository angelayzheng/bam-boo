from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from testsupport.challenges import make_challenge


class TimingOutcomeMigrationTests(TransactionTestCase):
    def test_backfill_preserves_saved_scores_and_unfinished_timing(self):
        challenge = make_challenge()
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(latest))
        previous = [("play", "0001_initial")]
        executor.migrate(previous)
        old_run = executor.loader.project_state(previous).apps.get_model(
            "play", "ChallengeRun"
        )
        cases = [
            # Saved score overrides elapsed time for completed runs.
            (
                {
                    "stage": "completed",
                    "tone_correct": True,
                    "action_correct": True,
                    "tone_time": 1,
                    "score": 2,
                },
                False,
            ),
            (
                {
                    "stage": "completed",
                    "tone_correct": True,
                    "action_correct": True,
                    "tone_time": 50,
                    "score": 3,
                },
                True,
            ),
            (
                {
                    "stage": "completed",
                    "tone_correct": False,
                    "action_correct": False,
                    "tone_time": 4,
                    "score": 1,
                },
                True,
            ),
            (
                {
                    "stage": "completed",
                    "tone_correct": True,
                    "action_correct": False,
                    "tone_time": 1,
                    "score": 1,
                },
                False,
            ),
            ({"stage": "tone", "tone_time": 10}, True),
            ({"stage": "conversation", "tone_time": 10.01}, False),
            ({"stage": "tone"}, None),
        ]
        records = [
            (old_run.objects.create(challenge_id=challenge.slug, **values).pk, expected)
            for values, expected in cases
        ]
        executor = MigrationExecutor(connection)
        executor.migrate(latest)
        run_model = executor.loader.project_state(latest).apps.get_model(
            "play", "ChallengeRun"
        )
        for pk, expected in records:
            with self.subTest(pk=pk):
                self.assertIs(run_model.objects.get(pk=pk).tone_speed_correct, expected)
