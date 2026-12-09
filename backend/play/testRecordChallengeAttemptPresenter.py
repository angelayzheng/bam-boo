from datetime import datetime, timezone
from unittest import TestCase

from play.adapters.recordChallengeAttempt.Presenter import (
    RecordChallengeAttemptPresenter,
)
from play.useCases.recordChallengeAttempt.OutputData import (
    AttemptOutputData,
    RecordChallengeAttemptFailureData,
    RecordChallengeAttemptFailureReason,
    RecordChallengeAttemptOutputData,
)

COMPLETED_AT = datetime(2026, 11, 19, 12, tzinfo=timezone.utc)


def output_data(*, created):
    return RecordChallengeAttemptOutputData(
        user_id=1,
        username="tester",
        avatar="summer",
        total_score=3,
        scores={"greeting": 3},
        attempt=AttemptOutputData(
            id=1,
            attempt_id="12345678-1234-5678-1234-567812345678",
            challenge_slug="greeting",
            score=3,
            completed_at=COMPLETED_AT,
            received_at=COMPLETED_AT,
        ),
        created=created,
    )


class RecordChallengeAttemptPresenterTests(TestCase):
    def test_success_status_depends_on_created(self):
        presenter = RecordChallengeAttemptPresenter()

        presenter.prepare_success_view(output_data(created=True))
        self.assertEqual(presenter.status_code, 201)
        self.assertEqual(
            presenter.response_body["attempt"],
            {
                "attempt_id": "12345678-1234-5678-1234-567812345678",
                "challenge_slug": "greeting",
                "score": 3,
                "completed_at": "2026-11-19T12:00:00+00:00",
            },
        )
        self.assertEqual(presenter.response_body["total_score"], 3)
        self.assertEqual(presenter.response_body["completed_challenges"], 1)

        presenter.prepare_success_view(output_data(created=False))
        self.assertEqual(presenter.status_code, 200)

    def test_failure_reasons_map_to_statuses(self):
        for reason, status in (
            (RecordChallengeAttemptFailureReason.INVALID_INPUT, 400),
            (RecordChallengeAttemptFailureReason.CHALLENGE_NOT_FOUND, 404),
            (RecordChallengeAttemptFailureReason.PROFILE_NOT_FOUND, 404),
            (RecordChallengeAttemptFailureReason.ATTEMPT_CONFLICT, 409),
            (RecordChallengeAttemptFailureReason.RUN_NOT_FOUND, 404),
            (RecordChallengeAttemptFailureReason.RUN_INCOMPLETE, 409),
            (RecordChallengeAttemptFailureReason.RUN_FORBIDDEN, 409),
        ):
            with self.subTest(reason=reason):
                presenter = RecordChallengeAttemptPresenter()
                presenter.prepare_fail_view(
                    RecordChallengeAttemptFailureData(reason=reason, message="Failed.")
                )
                self.assertEqual(presenter.status_code, status)
                self.assertEqual(presenter.response_body, {"detail": "Failed."})
