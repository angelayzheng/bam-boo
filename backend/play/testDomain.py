from datetime import datetime, timezone

from django.test import SimpleTestCase

from play.domain.answerMatching import AnswerMatching
from play.domain.attempt import Attempt
from play.domain.run import Run
from play.domain.starRules import StarRules


class DomainEntityTests(SimpleTestCase):
    def test_valid_domain_rules(self):
        rules, matcher = StarRules(10), AnswerMatching
        self.assertEqual(
            (
                rules.tone_is_in_time(10),
                rules.tone_is_in_time(10.01),
                rules.score(True, True, False),
                rules.score(False, False, True),
            ),
            (True, False, 2, 1),
        )
        self.assertEqual(
            (
                matcher.tone_is_correct(0.65),
                matcher.tone_is_correct(0.649),
                matcher.action_is_correct("reset password", "Please reset password."),
                matcher.action_is_correct("reset password", "reset passwords"),
            ),
            (True, False, True, False),
        )

    def test_domain_entities_reject_invalid_inputs(self):
        created_at = datetime(2026, 11, 19, 12, tzinfo=timezone.utc)
        naive = datetime(2026, 11, 19, 12)
        attempt = Attempt("submission", 7, "day-one", 2, created_at)
        self.assertTrue(attempt.matches_completion(7, "day-one", 2, created_at))
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            Attempt("submission", 7, "day-one", 2, naive)
        run = dict(
            id="run-1",
            challenge_slug="day-one",
            current_node="q1",
            created_at=created_at,
        )
        for overrides in (
            {"id": ""},
            {"challenge_slug": ""},
            {"current_node": ""},
            {"user_id": True},
            {"stage": "unknown"},
            {"conversation": [1]},
            {"created_at": naive},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                Run(**{**run, **overrides})
        attempt = dict(
            submission_id="submission",
            profile_id=7,
            challenge_slug="day-one",
            score=2,
            completed_at=created_at,
        )
        for overrides in (
            {"submission_id": ""},
            {"profile_id": True},
            {"challenge_slug": ""},
            {"score": 4},
            {"score": True},
            {"completed_at": naive},
            {"received_at": naive},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                Attempt(**{**attempt, **overrides})
        rules = StarRules(10)
        for args in ((1, True, True), (True, "1", True), (True, True, 1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                rules.score(*args)
        for value in (-1, float("nan"), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                StarRules(timed_star_seconds=value)
        run = Run(
            id="run-1",
            challenge_slug="day-one",
            current_node="q1",
            created_at=created_at,
        )
        run.record_tone(0.2, False, 4.5, "q1", True)
        run.record_tone(0.9, True, 9.5, "q1", False)
        self.assertEqual((run.tone_time, run.tone_speed_correct), (4.5, True))
        for value in (True, "0.65", float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                AnswerMatching.tone_is_correct(value)
        for args in ((None, "x"), ("x", None)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                AnswerMatching.action_is_correct(*args)
