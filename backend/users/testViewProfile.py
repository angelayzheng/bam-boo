from unittest import TestCase

from testsupport.users import FakeProfiles, RecordingOutput
from users.useCases.viewProfile.InputData import ViewProfileInputData
from users.useCases.viewProfile.Interactor import ViewProfileInteractor


class ViewProfileInteractorTests(TestCase):
    def test_reads_by_id_or_username_and_reports_missing_profiles(self):
        profiles, output = FakeProfiles(), RecordingOutput()
        interactor = ViewProfileInteractor(profiles=profiles, presenter=output)
        interactor.execute(ViewProfileInputData(user_id=7))
        interactor.execute(ViewProfileInputData(username="ada"))
        interactor.execute(ViewProfileInputData(username="missing"))
        interactor.execute(ViewProfileInputData(user_id=99))
        self.assertEqual([item.by_username for item in output.successes], [False, True])
        self.assertEqual(output.failures, [None, None])
        self.assertEqual(
            profiles.lookups,
            [
                ("id", 7),
                ("username", "ada", False),
                ("username", "missing", False),
                ("id", 99),
            ],
        )
