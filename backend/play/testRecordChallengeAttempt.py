from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone

from django.test import SimpleTestCase

from play.adapters.recordChallengeAttempt.Presenter import (
    RecordChallengeAttemptPresenter,
)
from play.domain.run import Run
from play.domain.attempt import Attempt
from play.useCases.ports import AttemptRecordingError
from play.useCases.recordChallengeAttempt.InputData import (
    RecordChallengeAttemptInputData,
)
from play.useCases.recordChallengeAttempt.Interactor import (
    RecordChallengeAttemptInteractor,
)
from play.useCases.recordChallengeAttempt.OutputData import (
    RecordChallengeAttemptFailureReason,
)
from users.domain.profile import Profile

COMPLETED_AT = datetime(2026, 11, 19, 12, tzinfo=timezone.utc)
SUBMISSION_ID = "12345678-1234-5678-1234-567812345678"


class InMemoryRunRepository:
    def __init__(self, runs=()):
        self.records: dict[str, Run] = {run.id: deepcopy(run) for run in runs}

    def get_by_id(self, run_id, *, for_update=False):
        return deepcopy(self.records.get(run_id))

    def create(self, run):
        self.records[run.id] = deepcopy(run)
        return run

    def save(self, run):
        self.records[run.id] = deepcopy(run)
        return run


class InMemoryAttemptRepository:
    def __init__(self):
        self.records: dict[str, Attempt] = {}
        self.get_or_create_calls = 0

    def get_by_submission_id(self, submission_id):
        return self.records.get(submission_id)

    def save(self, attempt):
        record = Attempt(
            submission_id=attempt.submission_id,
            profile_id=attempt.profile_id,
            challenge_slug=attempt.challenge_slug,
            score=attempt.score,
            completed_at=attempt.completed_at,
            received_at=COMPLETED_AT,
            record_id=len(self.records) + 1,
        )
        self.records[attempt.submission_id] = record
        return record

    def get_or_create(self, attempt):
        self.get_or_create_calls += 1
        existing = self.records.get(attempt.submission_id)
        if existing is not None:
            return existing, False
        return self.save(attempt), True

    def list_for_profile(self, profile_id):
        return [
            record
            for record in self.records.values()
            if record.profile_id == profile_id
        ]


class InMemoryProfileRepository:
    def __init__(self, user_id=1, username="tester"):
        self.profile = Profile(user_id=user_id, username=username)
        self.error = None

    def get_by_user_id(self, user_id, *, for_update=False):
        if self.profile.user_id == user_id:
            return deepcopy(self.profile)
        return None

    def get_by_username(self, username):
        if self.profile.username == username:
            return deepcopy(self.profile)
        return None

    def list_top(self, limit):
        return [deepcopy(self.profile)][:limit]

    def save(self, profile):
        if self.error is not None:
            raise self.error
        self.profile = deepcopy(profile)
        return deepcopy(profile)


class InMemoryUnitOfWork:
    def __init__(self, runs, attempts, profiles):
        self.runs = runs
        self.attempts = attempts
        self.profiles = profiles

    @contextmanager
    def atomic(self):
        runs = deepcopy(self.runs.records)
        attempts = deepcopy(self.attempts.records)
        profile = deepcopy(self.profiles.profile)
        try:
            yield
        except Exception:
            self.runs.records = runs
            self.attempts.records = attempts
            self.profiles.profile = profile
            raise


class RecordingOutputBoundary:
    def __init__(self):
        self.success = None
        self.failure = None

    def prepare_success_view(self, output_data):
        self.success = output_data

    def prepare_fail_view(self, failure):
        self.failure = failure


class RecordChallengeAttemptInteractorTests(SimpleTestCase):
    def build_interactor(self, runs, attempts, profiles, presenter=None):
        presenter = presenter or RecordChallengeAttemptPresenter()
        interactor = RecordChallengeAttemptInteractor(
            runs=runs,
            attempts=attempts,
            profiles=profiles,
            unit_of_work=InMemoryUnitOfWork(runs, attempts, profiles),
            presenter=presenter,
        )
        return interactor, presenter

    def input_data(self, **overrides):
        values = {
            "user_id": 1,
            "challenge_slug": "greeting",
            "attempt_id": SUBMISSION_ID,
        }
        values.update(overrides)
        return RecordChallengeAttemptInputData(**values)

    def completed_run(self, **overrides):
        values = {
            "id": SUBMISSION_ID,
            "challenge_slug": "greeting",
            "current_node": "a1",
            "created_at": datetime(2026, 11, 19, 11, tzinfo=timezone.utc),
            "stage": "completed",
            "user_id": None,
            "score": 3,
            "completed_at": COMPLETED_AT,
        }
        values.update(overrides)
        run = Run.__new__(Run)
        for field, value in values.items():
            setattr(run, field, value)
        return run

    def test_success_records_completed_run_and_prepares_201_view(self):
        interactor, presenter = self.build_interactor(
            InMemoryRunRepository([self.completed_run()]),
            InMemoryAttemptRepository(),
            InMemoryProfileRepository(),
        )

        interactor.execute(self.input_data())

        self.assertEqual(presenter.status_code, 201)
        self.assertEqual(presenter.response_body["attempt"]["score"], 3)
        self.assertEqual(presenter.response_body["total_score"], 3)
        self.assertEqual(presenter.response_body["completed_challenges"], 1)

    def test_repeated_submission_prepares_200_view(self):
        attempts = InMemoryAttemptRepository()
        interactor, presenter = self.build_interactor(
            InMemoryRunRepository([self.completed_run()]),
            attempts,
            InMemoryProfileRepository(),
        )
        interactor.execute(self.input_data())

        interactor.execute(self.input_data())

        self.assertEqual(presenter.status_code, 200)
        self.assertEqual(attempts.get_or_create_calls, 2)
        self.assertEqual(len(attempts.records), 1)

    def test_conflicting_submission_prepares_409_view_and_rolls_back(self):
        attempts = InMemoryAttemptRepository()
        attempts.records[SUBMISSION_ID] = Attempt(
            submission_id=SUBMISSION_ID,
            profile_id=2,
            challenge_slug="greeting",
            score=3,
            completed_at=COMPLETED_AT,
            received_at=COMPLETED_AT,
            record_id=1,
        )
        runs = InMemoryRunRepository([self.completed_run()])
        interactor, presenter = self.build_interactor(
            runs,
            attempts,
            InMemoryProfileRepository(),
        )
        interactor.execute(self.input_data())

        self.assertEqual(presenter.status_code, 409)
        self.assertEqual(
            presenter.response_body,
            {
                "detail": "This attempt ID has already been used for a different completion."
            },
        )
        self.assertIsNone(runs.records[SUBMISSION_ID].user_id)

    def test_invalid_attempt_ids_are_rejected_before_repository_access(self):
        for attempt_id in ("not-a-uuid", None, 123):
            with self.subTest(attempt_id=attempt_id):
                runs = InMemoryRunRepository([self.completed_run()])
                attempts = InMemoryAttemptRepository()
                interactor, presenter = self.build_interactor(
                    runs,
                    attempts,
                    InMemoryProfileRepository(),
                )

                interactor.execute(self.input_data(attempt_id=attempt_id))

                self.assertEqual(presenter.status_code, 400)
                self.assertEqual(
                    presenter.response_body,
                    {"detail": "attempt_id must be a valid UUID."},
                )
                self.assertEqual(attempts.get_or_create_calls, 0)
                self.assertIsNone(runs.records[SUBMISSION_ID].user_id)

    def test_owned_run_cannot_be_claimed_by_another_user(self):
        runs = InMemoryRunRepository([self.completed_run(user_id=2)])
        interactor, presenter = self.build_interactor(
            runs,
            InMemoryAttemptRepository(),
            InMemoryProfileRepository(),
        )

        interactor.execute(self.input_data(user_id=1))

        self.assertEqual(presenter.status_code, 409)
        self.assertEqual(
            presenter.response_body,
            {"detail": "This completed attempt belongs to another account."},
        )
        self.assertEqual(runs.records[SUBMISSION_ID].user_id, 2)

    def test_challenge_slug_mismatch_is_not_found(self):
        runs = InMemoryRunRepository([self.completed_run()])
        attempts = InMemoryAttemptRepository()
        interactor, presenter = self.build_interactor(
            runs,
            attempts,
            InMemoryProfileRepository(),
        )

        interactor.execute(self.input_data(challenge_slug="another-challenge"))

        self.assertEqual(presenter.status_code, 404)
        self.assertEqual(
            presenter.response_body, {"detail": "Completed attempt not found."}
        )
        self.assertEqual(attempts.get_or_create_calls, 0)
        self.assertIsNone(runs.records[SUBMISSION_ID].user_id)

    def test_missing_profile_rolls_back_guest_run_assignment(self):
        runs = InMemoryRunRepository([self.completed_run()])
        profiles = InMemoryProfileRepository(user_id=2)
        interactor, presenter = self.build_interactor(
            runs,
            InMemoryAttemptRepository(),
            profiles,
        )

        interactor.execute(self.input_data(user_id=1))

        self.assertEqual(presenter.status_code, 404)
        self.assertEqual(presenter.response_body, {"detail": "Profile not found."})
        self.assertIsNone(runs.records[SUBMISSION_ID].user_id)

    def test_profile_save_failure_rolls_back_attempt_and_run(self):
        runs = InMemoryRunRepository([self.completed_run()])
        attempts = InMemoryAttemptRepository()
        profiles = InMemoryProfileRepository()
        profiles.error = RuntimeError("Profile save failed.")
        interactor, _ = self.build_interactor(runs, attempts, profiles)

        with self.assertRaisesMessage(RuntimeError, "Profile save failed."):
            interactor.execute(self.input_data())

        self.assertEqual(attempts.records, {})
        self.assertIsNone(runs.records[SUBMISSION_ID].user_id)

    def test_lower_replay_does_not_replace_the_best_score(self):
        replay_id = "87654321-4321-8765-4321-876543218765"
        runs = InMemoryRunRepository([self.completed_run(id=replay_id, score=2)])
        profiles = InMemoryProfileRepository()
        profiles.profile.add_score("greeting", 3)
        interactor, presenter = self.build_interactor(
            runs,
            InMemoryAttemptRepository(),
            profiles,
        )

        interactor.execute(self.input_data(attempt_id=replay_id))

        self.assertEqual(presenter.status_code, 201)
        self.assertEqual(profiles.profile.scores, {"greeting": 3})
        self.assertEqual(profiles.profile.total_score, 3)
        self.assertEqual(presenter.response_body["total_score"], 3)

    def test_record_completed_run_requires_a_profile(self):
        interactor, _ = self.build_interactor(
            InMemoryRunRepository(),
            InMemoryAttemptRepository(),
            InMemoryProfileRepository(user_id=2),
        )

        with self.assertRaises(AttemptRecordingError) as error:
            interactor.record_completed_run(self.completed_run(user_id=1))

        self.assertEqual(error.exception.reason, "profile_not_found")

    def test_missing_challenge_prepares_404_view(self):
        interactor, presenter = self.build_interactor(
            InMemoryRunRepository(),
            InMemoryAttemptRepository(),
            InMemoryProfileRepository(),
        )

        interactor.execute(self.input_data())

        self.assertEqual(presenter.status_code, 404)
        self.assertEqual(
            presenter.response_body, {"detail": "Completed attempt not found."}
        )

    def test_missing_completion_time_is_rejected(self):
        interactor, presenter = self.build_interactor(
            InMemoryRunRepository(
                [self.completed_run(completed_at=datetime(2026, 11, 19, 12))]
            ),
            InMemoryAttemptRepository(),
            InMemoryProfileRepository(),
        )

        interactor.execute(self.input_data())

        self.assertEqual(presenter.status_code, 409)

    def test_uncompleted_run_is_rejected(self):
        interactor, presenter = self.build_interactor(
            InMemoryRunRepository([self.completed_run(stage="action")]),
            InMemoryAttemptRepository(),
            InMemoryProfileRepository(),
        )

        interactor.execute(self.input_data())

        self.assertEqual(presenter.status_code, 409)
        self.assertEqual(
            presenter.response_body, {"detail": "The attempt is not complete."}
        )

    def test_failure_carries_semantic_reason_without_status_code(self):
        output_boundary = RecordingOutputBoundary()
        interactor, _ = self.build_interactor(
            InMemoryRunRepository(),
            InMemoryAttemptRepository(),
            InMemoryProfileRepository(),
            presenter=output_boundary,
        )

        interactor.execute(self.input_data())

        self.assertEqual(
            output_boundary.failure.reason,
            RecordChallengeAttemptFailureReason.RUN_NOT_FOUND,
        )
        self.assertFalse(hasattr(output_boundary.failure, "status_code"))
