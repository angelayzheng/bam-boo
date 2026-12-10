from contextlib import contextmanager
from dataclasses import replace

from users.useCases.profileData import ProfileData


class RecordingOutput:
    def __init__(self):
        self.successes = []
        self.failures = []

    def prepare_success_view(self, output):
        self.successes.append(output)

    def prepare_fail_view(self, failure=None):
        self.failures.append(failure)


class FakeProfiles:
    def __init__(self):
        self.profile = ProfileData(
            user_id=7,
            username="ada",
            name="",
            email="ada@example.com",
            team="",
            avatar="summer",
            scores={"sample": 2},
            total_score=2,
            challenge_days=[],
            challenge_day_counts={},
        )
        self.lookups = []
        self.updates = []
        self.in_transaction = False

    def get_by_user_id(self, user_id):
        self.lookups.append(("id", user_id))
        return self.profile if user_id == self.profile.user_id else None

    def get_by_username(self, username, *, for_update=False):
        if for_update:
            assert self.in_transaction
        self.lookups.append(("username", username, for_update))
        return self.profile if username == self.profile.username else None

    def update(self, user_id, changes, *, group_id):
        assert self.in_transaction
        self.updates.append((user_id, changes, group_id))
        fields = {
            key: getattr(changes, key)
            for key in ("name", "email", "avatar", "team")
            if getattr(changes, key) is not None
        }
        self.profile = replace(self.profile, **fields)
        return self.profile


class FakeTeams:
    def find_by_slug(self, slug):
        return {"alpha": [3], "ambiguous": [4, 5]}.get(slug, [])


class FakeEmailValidator:
    def is_valid(self, email):
        return email == "ada@example.com"


class FakeUnitOfWork:
    def __init__(self, profiles):
        self.profiles = profiles
        self.commits = 0

    @contextmanager
    def atomic(self):
        self.profiles.in_transaction = True
        try:
            yield
        except Exception:
            raise
        else:
            self.commits += 1
        finally:
            self.profiles.in_transaction = False
