"""Run workflow tests with in-memory ports; no Django, database, or vectors."""

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import Mock
from uuid import UUID

from challenges.domain.challenge import Challenge
from challenges.domain.conversationNode import ConversationNode
from play.domain.run import Run
from play.useCases.manageChallengeRun.Errors import ToneAnswerUnknown, ToneUnavailable
from play.useCases.manageChallengeRun import InputData
from play.useCases.manageChallengeRun.Interactor import ManageChallengeRunInteractor
from play.useCases.manageChallengeRun.OutputData import PlayFailureReason
from play.useCases.ports import AttemptRecordingError

NOW = datetime(2026, 11, 25, 15, tzinfo=timezone.utc)
RUN_ID = "12345678-1234-5678-1234-567812345678"
EMPTY_PAYLOAD = "Expected an empty JSON object."
CHALLENGE_MISSING = "Challenge not found."
CHALLENGE_UNPLAYABLE = "Challenge is not available to play."


class InMemoryChallenges:
    def __init__(self, challenge):
        self.challenge = challenge

    def get_by_slug(self, slug):
        return self.challenge if self.challenge.slug == slug else None


class InMemoryRuns:
    def __init__(self):
        self.records, self.write_error = {}, None

    def get_by_id(self, run_id, *, for_update=False):
        return deepcopy(self.records.get(run_id))

    def create(self, run):
        if self.write_error:
            raise self.write_error
        self.records[run.id] = deepcopy(run)
        return run

    save = create


class RecordingUnitOfWork:
    def __init__(self, runs):
        self.runs = runs

    @contextmanager
    def atomic(self):
        snapshot = deepcopy(self.runs.records)
        try:
            yield
        except Exception:
            self.runs.records = snapshot
            raise


class RecordingToneMatcher:
    def __init__(self):
        self.calls, self.value, self.error = [], 0.8, None

    def similarity(self, answer, reference_tone):
        self.calls.append((answer, reference_tone))
        if self.error:
            raise self.error
        return self.value


class RecordingAttemptRecorder:
    def __init__(self):
        self.calls, self.error = [], None

    def record_completed_run(self, run):
        self.calls.append(deepcopy(run))
        if self.error is not None:
            raise self.error


class RecordingOutput:
    def __init__(self):
        self.successes, self.failures = [], []

    def prepare_success_view(self, output):
        self.successes.append(output)

    def prepare_fail_view(self, failure):
        self.failures.append(failure)


class ManageChallengeRunInteractorTests(TestCase):
    METHODS = {
        "get_run": ({}, "tone"),
        "submit_tone": ({"answer": "warm"}, "tone"),
        "choose_response": ({"choice_id": "0"}, "conversation"),
        "continue_conversation": ({}, "conversation"),
        "submit_action": ({"answer": "say hello"}, "action"),
    }

    def setUp(self):
        self.challenge = self.make_challenge()
        self.challenges = InMemoryChallenges(self.challenge)
        self.runs = InMemoryRuns()
        self.matcher = RecordingToneMatcher()
        self.recorder = RecordingAttemptRecorder()
        self.output = RecordingOutput()
        self.audio_duration = Mock()
        self.audio_duration.seconds.return_value = 10

    @staticmethod
    def node(kind, key, *children):
        return ConversationNode(
            kind=kind,
            text_file=f"{key}.txt",
            audio_file=f"{key}.mp3",
            node_key=key,
            children=children,
        )

    def make_challenge(self, tree=None):
        return Challenge(
            name="Greeting",
            slug="greeting",
            challenge_date=date(2026, 11, 25),
            difficulty=1,
            category="social",
            tone="friendly",
            required_action="say hello",
            conversation_tree=tree or self.node("question", "q1"),
        )

    def interactor(self, **overrides):
        ports = dict(
            challenges=self.challenges,
            runs=self.runs,
            attempt_recorder=self.recorder,
            unit_of_work=RecordingUnitOfWork(self.runs),
            tone_matcher=self.matcher,
            presenter=self.output,
            audio_duration=self.audio_duration,
            now=lambda: NOW,
        )
        ports.update(overrides)
        return ManageChallengeRunInteractor(**ports)

    def store_run(self, **overrides):
        values = dict(
            id=RUN_ID,
            challenge_slug="greeting",
            current_node="q1",
            created_at=NOW - timedelta(seconds=13.25),
            user_id=7,
        )
        values.update(overrides)
        run = Run(**values)
        self.runs.records[run.id] = deepcopy(run)
        return run

    def run_input(self, **overrides):
        values = dict(run_id=RUN_ID, user_id=7, payload={"answer": "warm"})
        values.update(overrides)
        return InputData.ChallengeRunInputData(**values)

    def call(self, method, payload, user_id=7):
        getattr(self.interactor(), method)(
            self.run_input(user_id=user_id, payload=payload)
        )

    def assert_failure(self, reason, message, original=None):
        failures = [
            (failure.reason, failure.message) for failure in self.output.failures
        ]
        self.assertEqual((self.output.successes, failures), ([], [(reason, message)]))
        if original is not None:
            self.assertEqual(self.runs.records[RUN_ID], original)

    def success_run(self):
        self.assertEqual(self.output.failures, [])
        return self.output.successes[-1].run

    def use_tree(self, *responses):
        tree = self.node("question", "q1", *responses)
        self.challenge = replace(self.challenge, conversation_tree=tree)
        self.challenges.challenge = self.challenge

    def test_start_creates_a_fresh_run_for_guests_and_owners(self):
        for user_id in (None, 7):
            with self.subTest(user_id=user_id):
                self.setUp()
                self.interactor().start_challenge(
                    InputData.StartChallengeRunInputData("greeting", user_id, {})
                )
                output = self.output.successes[0]
                run = output.run
                self.assertEqual(
                    (output.status_code, output.challenge), (201, self.challenge)
                )
                self.assertEqual(UUID(run.id).version, 4)
                self.assertEqual(
                    (run.challenge_slug, run.user_id, run.created_at, run.current_node),
                    ("greeting", user_id, NOW, "q1"),
                )
                self.assertEqual(
                    (run.stage, run.conversation, run.tone_correct, run.score),
                    ("tone", [], None, None),
                )
                self.assertEqual(self.runs.records, {run.id: run})

    def test_start_rejects_client_state_and_unavailable_challenges(self):
        start = InputData.StartChallengeRunInputData
        invalid = PlayFailureReason.INVALID_INPUT
        not_found = PlayFailureReason.CHALLENGE_NOT_FOUND
        unplayable = PlayFailureReason.CHALLENGE_UNAVAILABLE
        no_tree = replace(self.challenge, conversation_tree=None)
        keyless = replace(
            self.challenge,
            conversation_tree=replace(self.challenge.conversation_tree, node_key=None),
        )
        mismatch = start("greeting", 7, {"score": 3})
        missing = start("missing", 7, {})
        greeting = start("greeting", 7, {})
        cases = (
            (mismatch, self.challenge, invalid, EMPTY_PAYLOAD),
            (missing, self.challenge, not_found, CHALLENGE_MISSING),
            (greeting, no_tree, unplayable, CHALLENGE_UNPLAYABLE),
            (greeting, keyless, unplayable, CHALLENGE_UNPLAYABLE),
        )
        for input_data, challenge, reason, message in cases:
            with self.subTest(reason=reason, message=message):
                self.setUp()
                self.challenges.challenge = challenge
                self.interactor().start_challenge(input_data)
                self.assert_failure(reason, message)
                self.assertEqual(self.runs.records, {})

    def test_resume_preserves_progress_in_every_stage_without_writing(self):
        for stage in ("tone", "conversation", "action", "completed"):
            with self.subTest(stage=stage):
                self.setUp()
                run = self.store_run(stage=stage)
                if stage != "tone":
                    run.record_tone(0.8, True, 13.25, "q1", False)
                    run.stage = stage
                if stage == "completed":
                    run.complete(True, 2, NOW)
                self.runs.records[run.id] = deepcopy(run)
                self.interactor().get_run(self.run_input(payload={}))
                self.assertEqual(self.success_run(), run)
                self.assertEqual(self.output.successes[0].challenge, self.challenge)
                self.assertEqual(self.runs.records[RUN_ID], run)

    def test_resume_allows_guest_runs_for_any_caller(self):
        run = self.store_run(user_id=None)
        for user_id in (None, 7):
            with self.subTest(user_id=user_id):
                self.output.successes.clear()
                self.interactor().get_run(self.run_input(user_id=user_id, payload={}))
                self.assertEqual(self.success_run(), run)

    def test_run_guards_reject_missing_owned_deleted_and_wrong_stage_runs(self):
        not_found = PlayFailureReason.RUN_NOT_FOUND
        forbidden = PlayFailureReason.RUN_FORBIDDEN
        gone = PlayFailureReason.CHALLENGE_NOT_FOUND
        bad_stage = PlayFailureReason.INVALID_STAGE
        missing = "Attempt not found."
        other = "This attempt belongs to another account."
        deleted = "Challenge not found."
        stage_error = "Invalid attempt stage transition."
        for method, (payload, _) in self.METHODS.items():
            with self.subTest(case="missing", method=method):
                self.setUp()
                self.challenges.challenge = None
                self.call(method, payload)
                self.assert_failure(not_found, missing)
        for method, (payload, stage) in self.METHODS.items():
            for user_id in (None, 8):
                with self.subTest(case="owner", method=method, user_id=user_id):
                    self.setUp()
                    original = self.store_run(stage=stage, user_id=7)
                    self.call(method, payload, user_id)
                    self.assert_failure(forbidden, other, original)
        for method in ("get_run", "submit_tone"):
            with self.subTest(case="deleted", method=method):
                self.setUp()
                original = self.store_run(challenge_slug="deleted")
                self.call(method, self.METHODS[method][0])
                self.assert_failure(gone, deleted, original)
        wrong = {
            "submit_tone": ("conversation", "action", "completed"),
            "choose_response": ("tone", "action", "completed"),
            "continue_conversation": ("tone", "action", "completed"),
            "submit_action": ("tone", "conversation", "completed"),
        }
        for method, stages in wrong.items():
            for stage in stages:
                with self.subTest(case="stage", method=method, stage=stage):
                    self.setUp()
                    self.use_tree(self.node("response", "a1"))
                    original = self.store_run(stage=stage)
                    self.call(method, self.METHODS[method][0])
                    self.assert_failure(bad_stage, stage_error, original)

    def test_tone_grades_threshold_and_retries(self):
        grades = ((0.65, True), (0.6499, False), (-0.4, False), (1.0, True))
        for similarity, correct in grades:
            for user_id in (None, 7):
                with self.subTest(similarity=similarity, user_id=user_id):
                    self.setUp()
                    self.store_run(user_id=user_id)
                    self.matcher.value = similarity
                    self.interactor().submit_tone(self.run_input(user_id=user_id))
                    output = self.output.successes[0]
                    run = output.run
                    self.assertEqual(output.status_code, 200)
                    self.assertEqual(self.matcher.calls, [("warm", "friendly")])
                    self.assertEqual(
                        (run.tone_similarity, run.tone_correct), (similarity, correct)
                    )
                    self.assertEqual(run.tone_time, 13.25)
                    self.assertEqual(
                        (run.stage, run.current_node),
                        ("conversation" if correct else "tone", "q1"),
                    )
                    self.assertEqual(run.conversation, ["q1"] if correct else [])
                    self.assertEqual(self.runs.records[RUN_ID], run)
        self.setUp()
        self.store_run()
        self.matcher.value = 0.2
        self.interactor().submit_tone(self.run_input())
        first = self.success_run()
        self.assertEqual(
            (first.stage, first.tone_time, first.conversation), ("tone", 13.25, [])
        )
        self.matcher.value = 0.9
        self.interactor(now=lambda: NOW + timedelta(seconds=30)).submit_tone(
            self.run_input()
        )
        second = self.success_run()
        self.assertEqual(
            (second.stage, second.tone_correct, second.tone_time),
            ("conversation", True, 13.25),
        )
        self.assertEqual(second.conversation, ["q1"])

    def test_tone_rejects_invalid_answers_similarities_and_saves(self):
        string = "answer must be a string."
        too_long = "answer must be at most 200 characters."
        save_error = ValueError("Run could not be saved.")
        cases = (
            ({}, 0.8, None, string),
            ({"answer": None}, 0.8, None, string),
            ({"answer": 5}, 0.8, None, string),
            ({"answer": []}, 0.8, None, string),
            ({"answer": "warm", "tone_time": 0}, 0.8, None, string),
            ({"answer": "x" * 201}, 0.8, None, too_long),
            ({"answer": "warm"}, 0.8, save_error, str(save_error)),
        )
        for payload, similarity, write_error, message in cases:
            with self.subTest(payload=payload, similarity=similarity):
                self.setUp()
                original = self.store_run()
                self.matcher.value = similarity
                self.runs.write_error = write_error
                self.interactor().submit_tone(self.run_input(payload=payload))
                self.assert_failure(PlayFailureReason.INVALID_INPUT, message, original)

    def test_tone_matcher_failures_are_retryable(self):
        unknown = PlayFailureReason.UNKNOWN_TONE_ANSWER
        unavailable = PlayFailureReason.TONE_UNAVAILABLE
        cases = (
            (ToneAnswerUnknown("Unknown tone answer."), unknown),
            (ToneUnavailable("Vectors unavailable."), unavailable),
        )
        for error, reason in cases:
            with self.subTest(reason=reason):
                self.setUp()
                original = self.store_run()
                self.matcher.error = error
                self.interactor().submit_tone(self.run_input())
                self.assert_failure(reason, str(error), original)
                self.matcher.error = None
                self.output.failures.clear()
                self.interactor().submit_tone(self.run_input())
                self.assertEqual(self.runs.records[RUN_ID].stage, "conversation")
        self.setUp()
        original = self.store_run()
        self.interactor(tone_matcher=None).submit_tone(self.run_input())
        self.assert_failure(
            PlayFailureReason.TONE_UNAVAILABLE,
            "Tone vectors are unavailable.",
            original,
        )

    def test_choose_and_continue_advance_the_conversation(self):
        self.use_tree(self.node("response", "a1", self.node("question", "q2")))
        self.store_run(stage="conversation", conversation=["q1"])
        self.interactor().choose_response(self.run_input(payload={"choice_id": "0"}))
        chosen = self.success_run()
        self.assertEqual(
            (chosen.stage, chosen.conversation, chosen.current_node),
            ("conversation", ["q1", "a1", "q2"], "q2"),
        )
        self.assertEqual(self.runs.records[RUN_ID], chosen)
        self.output.successes.clear()
        self.interactor().continue_conversation(self.run_input(payload={}))
        continued = self.success_run()
        self.assertEqual(continued.stage, "action")
        self.assertEqual(self.runs.records[RUN_ID], continued)

    def test_conversation_and_action_reject_invalid_payloads(self):
        choice_string = "choice_id must be a string."
        choice_gone = "The selected choice is unavailable."
        answer_string = "answer must be a string."
        payload_cases = (
            ("choose_response", {}, choice_string),
            ("choose_response", {"choice_id": 0}, choice_string),
            ("choose_response", {"choice_id": "x"}, choice_gone),
            ("choose_response", {"choice_id": "1"}, choice_gone),
            ("choose_response", {"choice_id": "-1"}, choice_gone),
            ("choose_response", {"choice_id": "0", "extra": 1}, choice_string),
            ("submit_action", {}, answer_string),
            ("submit_action", {"answer": 5}, answer_string),
            ("submit_action", {"answer": "say hello", "extra": 1}, answer_string),
        )
        for method, payload, message in payload_cases:
            with self.subTest(method=method, payload=payload):
                self.setUp()
                self.use_tree(self.node("response", "a1"))
                original = self.store_run(stage=self.METHODS[method][1])
                getattr(self.interactor(), method)(self.run_input(payload=payload))
                self.assert_failure(PlayFailureReason.INVALID_INPUT, message, original)
        select = "Available responses must be selected first."
        turn = "The current conversation turn is unavailable."
        open_turn = {"current_node": "q1", "conversation": ["q1"]}
        settled = {"current_node": "a1", "conversation": ["q1", "a1"]}
        continue_cases = (
            (open_turn, {}, select),
            ({"current_node": "missing", "conversation": ["q1"]}, {}, turn),
            (settled, {"extra": 1}, EMPTY_PAYLOAD),
        )
        for overrides, payload, message in continue_cases:
            with self.subTest(overrides=overrides, payload=payload):
                self.setUp()
                self.use_tree(self.node("response", "a1"))
                original = self.store_run(stage="conversation", **overrides)
                self.interactor().continue_conversation(self.run_input(payload=payload))
                self.assert_failure(PlayFailureReason.INVALID_INPUT, message, original)

    def test_submit_action_grades_completes_and_records_owned_runs(self):
        cases = (("say hello", True, 3), ("goodbye", False, 2))
        for answer, action_correct, score in cases:
            with self.subTest(answer=answer):
                self.setUp()
                self.store_run(
                    stage="action",
                    tone_correct=True,
                    tone_time=4.0,
                    tone_speed_correct=True,
                )
                self.interactor().submit_action(
                    self.run_input(payload={"answer": answer})
                )
                run = self.success_run()
                self.assertEqual(
                    (run.stage, run.action_correct, run.score, run.completed_at),
                    ("completed", action_correct, score, NOW),
                )
                self.assertEqual(
                    (run.user_id, self.runs.records[RUN_ID], self.recorder.calls),
                    (7, run, [run]),
                )

    def test_recorder_failure_rolls_back_and_maps_semantic_reason(self):
        for reason, expected in (
            ("attempt_conflict", PlayFailureReason.ATTEMPT_CONFLICT),
            ("profile_not_found", PlayFailureReason.PROFILE_NOT_FOUND),
        ):
            with self.subTest(reason=reason):
                self.setUp()
                original = self.store_run(
                    stage="action",
                    tone_correct=True,
                    tone_time=4.0,
                    tone_speed_correct=True,
                )
                self.recorder.error = AttemptRecordingError(reason, "Recorder failed.")
                self.interactor().submit_action(
                    self.run_input(payload={"answer": "say hello"})
                )
                self.assert_failure(expected, "Recorder failed.", original)

    def test_timing_feedback_and_final_score_use_exact_opening_duration(self):
        for duration, elapsed, earned in (
            (4.5, 4.5, True),
            (4.5, 4.500001, False),
            (18.75, 18.75, True),
            (18.75, 18.750001, False),
        ):
            with self.subTest(duration=duration, elapsed=elapsed):
                self.setUp()
                self.audio_duration.seconds.return_value = duration
                self.store_run(created_at=NOW - timedelta(seconds=elapsed))
                self.interactor().submit_tone(self.run_input())
                self.assertIs(self.output.successes[-1].tone_speed_correct, earned)
                self.audio_duration.seconds.assert_called_with("q1.mp3")

                run = self.runs.records[RUN_ID]
                run.stage = "action"
                self.interactor().submit_action(
                    self.run_input(payload={"answer": "say hello"})
                )
                completed = self.output.successes[-1]
                self.assertIs(completed.tone_speed_correct, earned)
                self.assertEqual(completed.run.score, 2 + int(earned))

    def test_tone_evaluation_latency_does_not_count_toward_submission_time(self):
        self.store_run(created_at=NOW - timedelta(seconds=4))
        self.audio_duration.seconds.return_value = 4.5
        clock = Mock(return_value=NOW)

        def slow_match(answer, reference):
            clock.return_value = NOW + timedelta(seconds=30)
            return 0.9

        self.matcher.similarity = slow_match
        self.interactor(now=clock).submit_tone(self.run_input())

        output = self.output.successes[-1]
        self.assertEqual(output.run.tone_time, 4)
        self.assertTrue(output.tone_speed_correct)

    def test_missing_opening_duration_rejects_start_without_creating_run(self):
        self.audio_duration.seconds.side_effect = OSError("Missing MP3")
        self.interactor().start_challenge(
            InputData.StartChallengeRunInputData("greeting", 7, {})
        )
        self.assert_failure(
            PlayFailureReason.CHALLENGE_UNAVAILABLE,
            "Opening audio duration is unavailable.",
        )

    def test_missing_opening_duration_does_not_save_a_transition(self):
        original = self.store_run()
        self.audio_duration.seconds.side_effect = ValueError("Invalid MP3")
        self.interactor().submit_tone(self.run_input())
        self.assert_failure(
            PlayFailureReason.CHALLENGE_UNAVAILABLE,
            "Opening audio duration is unavailable.",
        )
        self.assertEqual(self.runs.records[RUN_ID], original)
        self.assertEqual(self.matcher.calls, [])

    def test_retry_preserves_timing_star_without_measuring_audio_again(self):
        self.store_run(created_at=NOW - timedelta(seconds=4))
        self.audio_duration.seconds.return_value = 4.5
        self.matcher.value = 0.2
        self.interactor().submit_tone(self.run_input())
        self.assertTrue(self.runs.records[RUN_ID].tone_speed_correct)

        self.audio_duration.seconds.reset_mock()
        self.audio_duration.seconds.side_effect = OSError("Recording deleted")
        self.matcher.value = 0.9
        self.interactor(now=lambda: NOW + timedelta(seconds=30)).submit_tone(
            self.run_input()
        )
        run = self.runs.records[RUN_ID]
        self.assertEqual(run.tone_time, 4)
        self.assertTrue(run.tone_speed_correct)
        self.assertEqual(run.stage, "conversation")
        self.audio_duration.seconds.assert_not_called()

    def test_resume_never_reads_audio_in_any_stage(self):
        for stage in ("tone", "conversation", "action", "completed"):
            with self.subTest(stage=stage):
                self.setUp()
                earned = None if stage == "tone" else True
                self.store_run(stage=stage, tone_speed_correct=earned)
                self.audio_duration.seconds.side_effect = OSError("Recording deleted")
                self.interactor().get_run(self.run_input(payload={}))
                self.assertEqual(self.output.failures, [])
                self.assertIs(self.output.successes[-1].tone_speed_correct, earned)
                self.audio_duration.seconds.assert_not_called()
