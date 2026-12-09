from dataclasses import dataclass

from django.test import SimpleTestCase

from challenges.useCases.validateChallenges.InputData import (
    ValidateChallengesInputData,
)
from challenges.useCases.validateChallenges.Interactor import (
    ValidateChallengesInteractor,
)


@dataclass
class FakeValidationGateway:
    database_errors_result: tuple[str, ...] = ()
    environment_errors_result: tuple[str, ...] = ()
    challenge_errors_result: tuple[str, ...] = ()
    error: Exception | None = None
    challenge_error: Exception | None = None

    def __post_init__(self):
        self.challenge_calls = 0

    def database_errors(self):
        if self.error is not None:
            raise self.error
        return self.database_errors_result

    def environment_errors(self):
        return self.environment_errors_result

    def challenge_errors(self):
        self.challenge_calls += 1
        if self.challenge_error is not None:
            raise self.challenge_error
        return self.challenge_errors_result


class RecordingOutput:
    def __init__(self):
        self.successes = []
        self.failures = []

    def prepare_success_view(self, output_data):
        self.successes.append(output_data)

    def prepare_fail_view(self, failure):
        self.failures.append(failure)


class ValidateChallengesInteractorTests(SimpleTestCase):
    def _run(self, validation):
        output = RecordingOutput()
        interactor = ValidateChallengesInteractor(
            validation=validation, presenter=output
        )
        interactor.execute(ValidateChallengesInputData())
        return output

    def test_reports_success_short_circuits_and_failures(self):
        for gateway, success, message, errors, calls in (
            (FakeValidationGateway(), True, "", (), 1),
            (
                FakeValidationGateway(database_errors_result=("db error",)),
                False,
                "Challenge validation failed.",
                ("db error",),
                0,
            ),
            (
                FakeValidationGateway(
                    database_errors_result=("db error",),
                    environment_errors_result=("env error",),
                ),
                False,
                "Challenge validation failed.",
                ("db error", "env error"),
                0,
            ),
            (
                FakeValidationGateway(challenge_errors_result=("challenge error",)),
                False,
                "Challenge validation failed.",
                ("challenge error",),
                1,
            ),
            (
                FakeValidationGateway(error=RuntimeError("boom")),
                False,
                "Could not validate challenges: boom",
                (),
                0,
            ),
            (
                FakeValidationGateway(challenge_error=RuntimeError("boom")),
                False,
                "Could not validate challenges: boom",
                (),
                1,
            ),
        ):
            with self.subTest(message=message, errors=errors):
                output = self._run(gateway)
                self.assertEqual(gateway.challenge_calls, calls)
                if success:
                    self.assertEqual(len(output.successes), 1)
                    self.assertEqual(output.failures, [])
                    continue
                self.assertEqual(output.successes, [])
                self.assertEqual(output.failures[-1].message, message)
                self.assertEqual(output.failures[-1].errors, errors)
