from datetime import datetime, timezone

from django.test import SimpleTestCase

from play.domain.answerMatching import AnswerMatching
from play.domain.attempt import Attempt
from play.domain.run import Run
from play.domain.starRules import StarRules


class DomainEntityTests(SimpleTestCase):
    def test_attempt_requires_aware_completion_time_and_matches_retry(self):
        completed_at = datetime(2026, 11, 19, 12, tzinfo=timezone.utc)
        attempt = Attempt("submission", 7, "day-one", 2, completed_at)

        self.assertTrue(attempt.matches_completion(7, "day-one", 2, completed_at))
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            Attempt("submission", 7, "day-one", 2, datetime(2026, 11, 19, 12))

    def test_run_keeps_the_tone_stage_until_the_tone_is_correct(self):
        run = Run(
            id="run-1",
            challenge_slug="day-one",
            current_node="q1",
            created_at=datetime(2026, 11, 19, 12, tzinfo=timezone.utc),
        )

        run.record_tone(0.2, False, 4.5, "q1")
        self.assertEqual(run.stage, "tone")
        self.assertFalse(run.tone_correct)
        self.assertEqual(run.tone_similarity, 0.2)
        self.assertEqual(run.tone_time, 4.5)
        self.assertEqual(run.conversation, [])

        run.record_tone(0.9, True, 9.5, "q1")
        self.assertEqual(run.stage, "conversation")
        self.assertTrue(run.tone_correct)
        self.assertEqual(run.tone_similarity, 0.9)
        self.assertEqual(run.tone_time, 4.5)
        self.assertEqual(run.conversation, ["q1"])

    def test_star_rules_apply_each_of_three_independent_stars(self):
        rules = StarRules()

        self.assertEqual(rules.score(True, 10, False), 2)
        self.assertEqual(rules.score(False, 10.01, True), 1)

    def test_answer_matching_uses_a_similarity_threshold_and_whole_words(self):
        self.assertTrue(AnswerMatching.tone_is_correct(0.65))
        self.assertFalse(AnswerMatching.tone_is_correct(0.649))
        self.assertTrue(
            AnswerMatching.action_is_correct("reset password", "Please reset password.")
        )
        self.assertFalse(
            AnswerMatching.action_is_correct("reset password", "reset passwords")
        )

    def test_run_and_attempt_reject_invalid_invariants(self):
        created_at = datetime(2026, 11, 19, 12, tzinfo=timezone.utc)
        run = {
            "id": "run-1",
            "challenge_slug": "day-one",
            "current_node": "q1",
            "created_at": created_at,
        }
        for overrides in (
            {"id": ""},
            {"challenge_slug": ""},
            {"current_node": ""},
            {"user_id": True},
            {"stage": "unknown"},
            {"conversation": [1]},
            {"created_at": datetime(2026, 11, 19, 12)},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                Run(**{**run, **overrides})

        attempt = {
            "submission_id": "submission",
            "profile_id": 7,
            "challenge_slug": "day-one",
            "score": 2,
            "completed_at": created_at,
        }
        for overrides in (
            {"submission_id": ""},
            {"profile_id": True},
            {"challenge_slug": ""},
            {"score": 4},
            {"score": True},
            {"completed_at": datetime(2026, 11, 19, 12)},
            {"received_at": datetime(2026, 11, 19, 12)},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                Attempt(**{**attempt, **overrides})

    def test_star_rules_and_answer_matching_reject_invalid_inputs(self):
        rules = StarRules()
        for args in ((1, 1, True), (True, "1", True), (True, -1, True)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                rules.score(*args)
        for value in (-1, float("nan"), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                StarRules(timed_star_seconds=value)
        for value in (True, "0.65", float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                AnswerMatching.tone_is_correct(value)
        for args in ((None, "x"), ("x", None)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                AnswerMatching.action_is_correct(*args)
