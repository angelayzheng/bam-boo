from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone

from django.test import SimpleTestCase

from play.adapters.recordChallengeAttempt.Presenter import (
    RecordChallengeAttemptPresenter,
)
from play.domain.attempt import Attempt
from play.domain.run import Run
from play.useCases.recordChallengeAttempt.Interactor import (
    RecordChallengeAttemptInteractor,
)
from play.useCases.recordChallengeAttempt.InputData import (
    RecordChallengeAttemptInputData,
)
from users.domain.profile import Profile

COMPLETED_AT = datetime(2026, 11, 19, 12, tzinfo=timezone.utc)
SUBMISSION_ID = "12345678-1234-5678-1234-567812345678"


class InMemoryRuns:
    def __init__(self, runs=()):
        self.records = {run.id: deepcopy(run) for run in runs}

    def get_by_id(self, run_id, *, for_update=False):
        return deepcopy(self.records.get(run_id))

    def save(self, run):
        self.records[run.id] = deepcopy(run)
        return run


class InMemoryAttempts:
    def __init__(self):
        self.records = {}
        self.get_or_create_calls = 0

    def save(self, attempt):
        record = replace(
            attempt, received_at=COMPLETED_AT, record_id=len(self.records) + 1
        )
        self.records[attempt.submission_id] = record
        return record

    def get_or_create(self, attempt):
        self.get_or_create_calls += 1
        existing = self.records.get(attempt.submission_id)
        return (existing, False) if existing else (self.save(attempt), True)


class InMemoryProfiles:
    def __init__(self, user_id=1, username="tester"):
        self.profile = Profile(user_id=user_id, username=username)
        self.error = None

    def get_by_user_id(self, user_id, *, for_update=False):
        return deepcopy(self.profile) if self.profile.user_id == user_id else None

    def save(self, profile):
        if self.error is not None:
            raise self.error
        self.profile = deepcopy(profile)
        return deepcopy(profile)


class InMemoryUnitOfWork:
    def __init__(self, runs, attempts, profiles):
        self.runs, self.attempts, self.profiles = runs, attempts, profiles

    @contextmanager
    def atomic(self):
        snapshot = deepcopy(
            (self.runs.records, self.attempts.records, self.profiles.profile)
        )
        try:
            yield
        except Exception:
            (
                self.runs.records,
                self.attempts.records,
                self.profiles.profile,
            ) = snapshot
            raise


class RecordChallengeAttemptInteractorTests(SimpleTestCase):
    def interactor(self, run=None, *, attempts=None, profiles=None):
        self.runs = InMemoryRuns([run] if run else [])
        self.attempts = attempts or InMemoryAttempts()
        self.profiles = profiles or InMemoryProfiles()
        self.presenter = RecordChallengeAttemptPresenter()
        return RecordChallengeAttemptInteractor(
            runs=self.runs,
            attempts=self.attempts,
            profiles=self.profiles,
            unit_of_work=InMemoryUnitOfWork(self.runs, self.attempts, self.profiles),
            presenter=self.presenter,
        )

    def input_data(self, **overrides):
        values = dict(user_id=1, challenge_slug="greeting", attempt_id=SUBMISSION_ID)
        values.update(overrides)
        return RecordChallengeAttemptInputData(**values)

    def completed_run(self, **overrides):
        run = Run.__new__(Run)
        values = dict(
            id=SUBMISSION_ID,
            challenge_slug="greeting",
            current_node="a1",
            created_at=datetime(2026, 11, 19, 11, tzinfo=timezone.utc),
            stage="completed",
            user_id=None,
            score=3,
            completed_at=COMPLETED_AT,
        )
        for field, value in {**values, **overrides}.items():
            setattr(run, field, value)
        return run

    def test_success_and_repeat_prepare_201_then_200(self):
        interactor = self.interactor(self.completed_run())
        interactor.execute(self.input_data())
        body = self.presenter.response_body
        self.assertEqual(
            (self.presenter.status_code, body["attempt"]["score"], body["total_score"]),
            (201, 3, 3),
        )
        self.assertEqual(body["completed_challenges"], 1)
        interactor.execute(self.input_data())
        self.assertEqual(
            (self.presenter.status_code, len(self.attempts.records)), (200, 1)
        )
        self.assertEqual(self.profiles.profile.scores, {"greeting": 3})

    def test_conflicting_and_forbidden_claims_prepare_409_and_roll_back(self):
        self.attempts = InMemoryAttempts()
        self.attempts.records[SUBMISSION_ID] = Attempt(
            submission_id=SUBMISSION_ID,
            profile_id=2,
            challenge_slug="greeting",
            score=3,
            completed_at=COMPLETED_AT,
            received_at=COMPLETED_AT,
            record_id=1,
        )
        interactor = self.interactor(self.completed_run(), attempts=self.attempts)
        interactor.execute(self.input_data())
        detail = (self.presenter.status_code, self.presenter.response_body["detail"])
        self.assertEqual(
            detail,
            (409, "This attempt ID has already been used for a different completion."),
        )
        self.assertIsNone(self.runs.records[SUBMISSION_ID].user_id)
        interactor = self.interactor(self.completed_run(user_id=2))
        interactor.execute(self.input_data(user_id=1))
        detail = (self.presenter.status_code, self.presenter.response_body["detail"])
        self.assertEqual(
            detail, (409, "This completed attempt belongs to another account.")
        )
        self.assertEqual(self.runs.records[SUBMISSION_ID].user_id, 2)

    def test_invalid_attempt_ids_are_rejected_before_repository_access(self):
        for attempt_id in ("not-a-uuid", None, 123):
            with self.subTest(attempt_id=attempt_id):
                interactor = self.interactor(self.completed_run())
                interactor.execute(self.input_data(attempt_id=attempt_id))
                self.assertEqual(
                    (self.presenter.status_code, self.presenter.response_body),
                    (400, {"detail": "attempt_id must be a valid UUID."}),
                )
                self.assertEqual(self.attempts.get_or_create_calls, 0)
                self.assertIsNone(self.runs.records[SUBMISSION_ID].user_id)

    def test_unrecordable_runs_fail_before_recording(self):
        taken = "Completed attempt not found."
        incomplete = "The attempt is not complete."
        mismatch = self.completed_run()
        naive = self.completed_run(completed_at=datetime(2026, 11, 19, 12))
        cases = (
            ("missing", None, {}, 404, taken),
            ("mismatch", mismatch, {"challenge_slug": "another-challenge"}, 404, taken),
            ("naive_time", naive, {}, 409, incomplete),
            ("incomplete", self.completed_run(stage="action"), {}, 409, incomplete),
            ("invalid_score", self.completed_run(score=4), {}, 409, incomplete),
        )
        for name, run, overrides, status, detail in cases:
            with self.subTest(name=name):
                interactor = self.interactor(run)
                interactor.execute(self.input_data(**overrides))
                self.assertEqual(
                    (self.presenter.status_code, self.presenter.response_body),
                    (status, {"detail": detail}),
                )
                self.assertEqual(self.attempts.get_or_create_calls, 0)
                if run:
                    self.assertIsNone(self.runs.records[SUBMISSION_ID].user_id)

    def test_profile_failure_rolls_back_guest_assignment_and_recording(self):
        interactor = self.interactor(
            self.completed_run(), profiles=InMemoryProfiles(user_id=2)
        )
        interactor.execute(self.input_data(user_id=1))
        self.assertEqual(self.presenter.status_code, 404)
        self.assertEqual(self.presenter.response_body, {"detail": "Profile not found."})
        self.assertIsNone(self.runs.records[SUBMISSION_ID].user_id)
        profiles = InMemoryProfiles()
        profiles.error = RuntimeError("Profile save failed.")
        interactor = self.interactor(self.completed_run(), profiles=profiles)
        with self.assertRaisesMessage(RuntimeError, "Profile save failed."):
            interactor.execute(self.input_data())
        self.assertEqual(self.attempts.records, {})
        self.assertIsNone(self.runs.records[SUBMISSION_ID].user_id)

    def test_lower_replay_does_not_replace_the_best_score(self):
        profiles = InMemoryProfiles()
        profiles.profile.add_score("greeting", 3)
        replay_id = "87654321-4321-8765-4321-876543218765"
        interactor = self.interactor(
            self.completed_run(id=replay_id, score=2), profiles=profiles
        )
        interactor.execute(self.input_data(attempt_id=replay_id))
        self.assertEqual(
            (
                self.presenter.status_code,
                profiles.profile.scores,
                profiles.profile.total_score,
                self.presenter.response_body["total_score"],
            ),
            (201, {"greeting": 3}, 3, 3),
        )
