from dataclasses import dataclass

from django.test import SimpleTestCase

from challenges.adapters.validateChallenges.Controller import (
    ValidateChallengesController,
)
from challenges.adapters.validateChallenges.Presenter import (
    ValidateChallengesPresenter,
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


class ValidateChallengesInteractorTests(SimpleTestCase):
    def _run(self, validation):
        presenter = ValidateChallengesPresenter()
        ValidateChallengesController(
            ValidateChallengesInteractor(validation=validation, presenter=presenter)
        ).execute()
        return presenter.view_model

    def test_reports_success_short_circuits_and_failures(self):
        for gateway, success, message, errors, calls in (
            (FakeValidationGateway(), True, "OK", (), 1),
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
                view_model = self._run(gateway)
                self.assertEqual(view_model.success, success)
                self.assertEqual(view_model.message, message)
                self.assertEqual(view_model.errors, errors)
                self.assertEqual(gateway.challenge_calls, calls)
