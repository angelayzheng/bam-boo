from contextlib import contextmanager
from types import SimpleNamespace
from unittest import TestCase
from users.domain.profileChanges import ProfileChanges

from users.useCases.updateProfile.InputData import UpdateProfileInputData
from users.useCases.updateProfile.Interactor import UpdateProfileInteractor
from users.useCases.viewProfile.InputData import ViewProfileInputData
from users.useCases.viewProfile.Interactor import ViewProfileInteractor


class RecordingOutput:
    def __init__(self):
        self.successes, self.failures = [], []

    def prepare_success_view(self, output):
        self.successes.append(output)

    def prepare_fail_view(self, failure=None):
        self.failures.append(failure)


class FakeProfiles:
    def __init__(self):
        self.profile = SimpleNamespace(
            user_id=7,
            username="ada",
            name="",
            email="ada@example.com",
            team="",
            avatar="summer",
            scores={"sample": 2},
            total_score=2,
            login_days=["2026-10-12", "2026-10-10"],
            challenge_days=[],
        )
        self.updates = []

    def get_by_user_id(self, user_id):
        return self.profile if user_id == 7 else None

    def get_by_username(self, username, *, for_update=False):
        return self.profile if username == "ada" else None

    def update(self, user_id, changes, *, group_id):
        self.updates.append((user_id, changes, group_id))
        for key in ("name", "email", "avatar", "team"):
            value = getattr(changes, key)
            if value is not None:
                setattr(self.profile, key, value)
        return self.profile


class FakeDependencies:
    def find_by_slug(self, slug):
        return {"alpha": [3], "ambiguous": [4, 5]}.get(slug, [])

    def is_valid(self, email):
        return email == "ada@example.com"

    @contextmanager
    def atomic(self):
        yield


class ViewProfileTests(TestCase):
    def test_routes_by_id_or_username_and_reports_missing_profiles(self):
        profiles, output = FakeProfiles(), RecordingOutput()
        interactor = ViewProfileInteractor(profiles=profiles, presenter=output)
        for input_data in (
            ViewProfileInputData(user_id=7),
            ViewProfileInputData(username="ada"),
            ViewProfileInputData(username="missing"),
        ):
            interactor.execute(input_data)
        self.assertEqual([item.by_username for item in output.successes], [False, True])
        self.assertEqual(output.failures, [None])


class UpdateProfileTests(TestCase):
    def setUp(self):
        self.profiles, self.output = FakeProfiles(), RecordingOutput()
        self.dependencies = FakeDependencies()
        self.interactor = UpdateProfileInteractor(
            profiles=self.profiles,
            teams=self.dependencies,
            email_validator=self.dependencies,
            unit_of_work=self.dependencies,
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

    def test_updates_preserve_progress_and_clear_optional_values(self):
        self.execute(
            ProfileChanges(
                name="  Ada Lovelace  ",
                email="ada@example.com",
                team="alpha",
                avatar="spring",
            )
        )
        self.assertEqual(
            (self.profiles.updates[0][0], self.profiles.updates[0][1].name),
            (7, "Ada Lovelace"),
        )
        self.assertEqual(self.profiles.updates[0][2], 3)
        self.assertEqual(self.output.successes[0].profile.scores, {"sample": 2})
        for changes in (ProfileChanges(avatar="spring"), ProfileChanges()):
            self.execute(changes)
        self.execute(ProfileChanges(team="", email=""))
        self.assertIsNone(self.profiles.updates[-1][2])
        self.assertEqual(
            (self.profiles.profile.total_score, self.profiles.profile.email), (2, "")
        )
        self.assertFalse(self.output.failures)

    def test_failure_reasons_prevent_persistence(self):
        for kwargs, reason in (
            ({"username": "missing", "user_id": None}, "unauthenticated"),
            ({"username": "missing", "user_id": 7}, "not_found"),
            ({"username": "ada", "user_id": 8}, "forbidden"),
            ({"changes": ProfileChanges(email="invalid")}, "invalid"),
            ({"changes": ProfileChanges(team="missing")}, "invalid"),
            ({"changes": ProfileChanges(team="ambiguous")}, "invalid"),
        ):
            self.execute(**kwargs)
            self.assertEqual(self.output.failures[-1].reason, reason)
            self.assertFalse(hasattr(self.output.failures[-1], "status_code"))
        self.assertEqual(self.profiles.updates, [])
