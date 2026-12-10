from unittest import TestCase

from testsupport.users import (
    FakeEmailValidator,
    FakeProfiles,
    FakeTeams,
    FakeUnitOfWork,
    RecordingOutput,
)
from users.domain.profileChanges import ProfileChanges
from users.useCases.updateProfile.InputData import UpdateProfileInputData
from users.useCases.updateProfile.Interactor import UpdateProfileInteractor


class UpdateProfileInteractorTests(TestCase):
    def setUp(self):
        self.profiles, self.output = FakeProfiles(), RecordingOutput()
        self.unit_of_work = FakeUnitOfWork(self.profiles)
        self.interactor = UpdateProfileInteractor(
            profiles=self.profiles,
            teams=FakeTeams(),
            email_validator=FakeEmailValidator(),
            unit_of_work=self.unit_of_work,
            presenter=self.output,
        )

    def execute(self, changes=None, *, username="ada", user_id=7):
        self.interactor.execute(
            UpdateProfileInputData(
                username=username,
                user_id=user_id,
                changes=ProfileChanges() if changes is None else changes,
            )
        )

    def test_updates_typed_account_details_without_replacing_progress(self):
        self.execute(
            ProfileChanges(
                name="  Ada Lovelace  ",
                email="ada@example.com",
                team="alpha",
                avatar="spring",
            )
        )
        user_id, changes, group_id = self.profiles.updates[0]
        self.assertEqual(user_id, 7)
        self.assertEqual(changes.name, "Ada Lovelace")
        self.assertEqual(group_id, 3)
        self.assertEqual(self.output.successes[0].profile.scores, {"sample": 2})
        self.assertEqual(self.unit_of_work.commits, 1)
        self.assertEqual(self.profiles.lookups, [("username", "ada", True)])

    def test_authentication_and_ownership_prevent_persistence(self):
        for username, user_id, reason in (
            ("missing", None, "unauthenticated"),
            ("missing", 7, "not_found"),
            ("ada", 8, "forbidden"),
        ):
            with self.subTest(reason=reason):
                self.execute(username=username, user_id=user_id)
                self.assertEqual(self.output.failures[-1].reason, reason)
                self.assertFalse(hasattr(self.output.failures[-1], "status_code"))
        self.assertEqual(self.profiles.updates, [])

    def test_rejects_invalid_email_and_missing_or_ambiguous_teams(self):
        for changes in (
            ProfileChanges(email="invalid"),
            ProfileChanges(team="missing"),
            ProfileChanges(team="ambiguous"),
        ):
            self.execute(changes)
            self.assertEqual(self.output.failures[-1].reason, "invalid")
        self.assertEqual(self.profiles.updates, [])
        self.assertEqual(self.output.successes, [])

    def test_avatar_only_empty_patch_and_clearing_optional_values(self):
        for changes in (
            ProfileChanges(avatar="spring"),
            ProfileChanges(),
            ProfileChanges(team="", email=""),
        ):
            self.execute(changes)
        self.assertEqual(self.output.failures, [])
        self.assertIsNone(self.profiles.updates[-1][2])
        self.assertEqual(self.profiles.profile.total_score, 2)
        self.assertEqual(self.profiles.profile.email, "")
