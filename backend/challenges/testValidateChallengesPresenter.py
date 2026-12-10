from unittest import TestCase

from challenges.adapters.validateChallenges.Controller import (
    ValidateChallengesController,
)
from challenges.adapters.validateChallenges.Presenter import (
    ValidateChallengesPresenter,
)
from challenges.useCases.validateChallenges.OutputData import (
    ValidateChallengesFailureData,
    ValidateChallengesOutputData,
)


class StubInteractor:
    def __init__(self):
        self.inputs = []

    def execute(self, input_data):
        self.inputs.append(input_data)


class ValidateChallengesPresenterTests(TestCase):
    def test_presenter_maps_success_and_failure_view_models(self):
        presenter = ValidateChallengesPresenter()

        presenter.prepare_success_view(ValidateChallengesOutputData())
        self.assertTrue(presenter.view_model.success)
        self.assertEqual(presenter.view_model.message, "OK")
        self.assertEqual(presenter.view_model.errors, ())

        presenter.prepare_fail_view(
            ValidateChallengesFailureData(
                message="Challenge validation failed.", errors=("db error",)
            )
        )
        self.assertFalse(presenter.view_model.success)
        self.assertEqual(presenter.view_model.message, "Challenge validation failed.")
        self.assertEqual(presenter.view_model.errors, ("db error",))

    def test_controller_dispatches_empty_input(self):
        interactor = StubInteractor()
        ValidateChallengesController(interactor).execute()
        self.assertEqual(len(interactor.inputs), 1)
