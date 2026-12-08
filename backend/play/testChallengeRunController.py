"""Controller payload validation tests; no Django, database, or vectors."""

from unittest import TestCase

from play.adapters.manageChallengeRun.Controller import ChallengeRunController
from play.useCases.manageChallengeRun.InputData import (
    ChallengeRunInputData,
    ChooseResponseInputData,
    StartChallengeRunInputData,
    SubmitActionInputData,
    SubmitToneInputData,
)
from play.useCases.manageChallengeRun.OutputData import PlayFailureReason


class FakeInteractor:
    def __init__(self):
        self.calls = []

    def start_challenge(self, input_data):
        self.calls.append(("start_challenge", input_data))

    def get_run(self, input_data):
        self.calls.append(("get_run", input_data))

    def submit_tone(self, input_data):
        self.calls.append(("submit_tone", input_data))

    def choose_response(self, input_data):
        self.calls.append(("choose_response", input_data))

    def continue_conversation(self, input_data):
        self.calls.append(("continue_conversation", input_data))

    def submit_action(self, input_data):
        self.calls.append(("submit_action", input_data))


class FakePresenter:
    def __init__(self):
        self.failures = []

    def prepare_success_view(self, output_data):
        raise AssertionError("The controller should not present a success view.")

    def prepare_fail_view(self, failure):
        self.failures.append(failure)


class ChallengeRunControllerTests(TestCase):
    def setUp(self):
        self.interactor = FakeInteractor()
        self.presenter = FakePresenter()
        self.controller = ChallengeRunController(self.interactor, self.presenter)

    def assert_invalid(self, message):
        self.assertEqual(self.interactor.calls, [])
        self.assertEqual(len(self.presenter.failures), 1)
        failure = self.presenter.failures[0]
        self.assertEqual(failure.reason, PlayFailureReason.INVALID_INPUT)
        self.assertEqual(failure.message, message)

    def test_start_rejects_client_supplied_state(self):
        self.controller.start_challenge("greeting", 7, {"score": 3})

        self.assert_invalid("Expected an empty JSON object.")

    def test_start_dispatches_an_empty_payload_with_typed_input(self):
        self.controller.start_challenge("greeting", None, {})

        self.assertEqual(
            self.interactor.calls,
            [("start_challenge", StartChallengeRunInputData("greeting", None))],
        )

    def test_tone_rejects_malformed_answers_without_dispatch(self):
        for payload in ({}, {"answer": None}, {"answer": 5}, {"answer": []}):
            with self.subTest(payload=payload):
                self.setUp()
                self.controller.submit_tone("run-1", 7, payload)

                self.assert_invalid("answer must be a string.")

    def test_tone_rejects_non_object_payloads_without_dispatch(self):
        for payload in (None, [], "answer"):
            with self.subTest(payload=payload):
                self.setUp()
                self.controller.submit_tone("run-1", 7, payload)

                self.assert_invalid("Expected a JSON object.")

    def test_tone_rejects_extra_fields_without_dispatch(self):
        self.controller.submit_tone("run-1", 7, {"answer": "warm", "tone_time": 0})

        self.assert_invalid("Unexpected field: tone_time.")

    def test_tone_rejects_oversized_answers_without_dispatch(self):
        self.controller.submit_tone("run-1", 7, {"answer": "x" * 201})

        self.assert_invalid("answer must be at most 200 characters.")

    def test_tone_dispatches_the_typed_answer(self):
        self.controller.submit_tone("run-1", 7, {"answer": "x" * 200})

        self.assertEqual(
            self.interactor.calls,
            [("submit_tone", SubmitToneInputData("run-1", 7, "x" * 200))],
        )

    def test_choice_rejects_non_numeric_or_missing_ids(self):
        for payload, message in (
            ({"choice_id": "one"}, "The selected choice is unavailable."),
            ({"choice_id": "١"}, "The selected choice is unavailable."),
            ({"choice_id": "12345"}, "The selected choice is unavailable."),
            ({"choice_id": "9" * 1000}, "The selected choice is unavailable."),
            ({"choice_id": -1}, "choice_id must be a string."),
            ({}, "choice_id must be a string."),
        ):
            with self.subTest(payload=payload):
                self.setUp()
                self.controller.choose_response("run-1", 7, payload)

                self.assert_invalid(message)

    def test_choice_dispatches_a_numeric_id(self):
        self.controller.choose_response("run-1", 7, {"choice_id": "0"})

        self.assertEqual(
            self.interactor.calls,
            [("choose_response", ChooseResponseInputData("run-1", 7, "0"))],
        )

    def test_continue_rejects_client_supplied_state(self):
        self.controller.continue_conversation("run-1", 7, {"current_node": "q2"})

        self.assert_invalid("Expected an empty JSON object.")

    def test_continue_dispatches_an_empty_payload(self):
        self.controller.continue_conversation("run-1", 7, {})

        self.assertEqual(
            self.interactor.calls,
            [("continue_conversation", ChallengeRunInputData("run-1", 7))],
        )

    def test_action_rejects_malformed_answers_without_dispatch(self):
        for payload in ({}, {"answer": None}, {"answer": 5}):
            with self.subTest(payload=payload):
                self.setUp()
                self.controller.submit_action("run-1", 7, payload)

                self.assert_invalid("answer must be a string.")

    def test_action_rejects_extra_fields_without_dispatch(self):
        self.controller.submit_action("run-1", 7, {"answer": "reset", "score": 3})

        self.assert_invalid("Unexpected field: score.")

    def test_action_rejects_oversized_answers_without_dispatch(self):
        self.controller.submit_action("run-1", 7, {"answer": "x" * 201})

        self.assert_invalid("answer must be at most 200 characters.")

    def test_action_dispatches_the_typed_answer(self):
        self.controller.submit_action("run-1", 7, {"answer": "reset password"})

        self.assertEqual(
            self.interactor.calls,
            [("submit_action", SubmitActionInputData("run-1", 7, "reset password"))],
        )

    def test_http_adapter_errors_use_the_invalid_input_failure(self):
        self.controller.invalid_input("Expected a JSON object.")

        self.assert_invalid("Expected a JSON object.")
