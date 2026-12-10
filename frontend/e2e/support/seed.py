"""Seed deterministic browser-test data into the isolated E2E database."""

import json
import os
import sys
from datetime import date, datetime, time, timedelta, timezone as dt_timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.e2e")

import django  # noqa: E402

django.setup()

from django.contrib.auth.models import Group, User  # noqa: E402

from challenges.models import Challenge  # noqa: E402
from users.models import ChallengeAttempt, UserProfile  # noqa: E402

PASSWORD = "E2ePassword!23"


def e2e_today() -> date:
    configured = os.environ.get("BAMBOO_E2E_TODAY")
    if configured:
        return date.fromisoformat(configured)
    data = json.loads(
        (Path(__file__).parent / "e2e-date.json").read_text(encoding="utf-8")
    )
    return date.fromisoformat(data["today"])


TODAY = e2e_today()


def completed_at(day: date) -> datetime:
    return datetime.combine(day, time(15, 0), tzinfo=dt_timezone.utc)


def user(username, *, email="", avatar="summer", total_score=0, scores=None):
    account, _ = User.objects.get_or_create(
        username=username,
        defaults={"email": email, "is_active": True},
    )
    account.email = email
    account.set_password(PASSWORD)
    account.save()
    profile = account.profile
    profile.avatar = avatar
    profile.scores = scores or {}
    profile.total_score = total_score
    profile.save()
    return account


def attempt(profile, challenge, score, day):
    ChallengeAttempt.objects.get_or_create(
        submission_id=f"e2e-{profile.user_id}-{day.isoformat()}",
        defaults={
            "profile": profile,
            "challenge": challenge,
            "score": score,
            "completed_at": completed_at(day),
        },
    )


def main():
    team_kale, _ = Group.objects.get_or_create(name="Team Kale")
    Group.objects.get_or_create(name="Team Bamboo")

    admin, _ = User.objects.get_or_create(
        username="e2e-admin",
        defaults={"email": "admin@example.test"},
    )
    admin.is_staff = True
    admin.is_superuser = True
    admin.is_active = True
    admin.set_password(PASSWORD)
    admin.save()

    avatar = user("e2e-avatar", avatar="summer")
    avatar.profile.group = team_kale
    avatar.profile.save()

    completed = user(
        "e2e-completed",
        email="completed@example.test",
        avatar="autumn",
        total_score=2,
        scores={"charged-twice": 2},
    )
    gap = user("e2e-gap", email="gap@example.test", avatar="winter")
    user("e2e-signed", email="signed@example.test")
    player = user(
        "e2e-player",
        email="player@example.test",
        avatar="spring",
        total_score=99,
    )
    user("e2e-high", email="high@example.test", total_score=100)
    other = user("e2e-other", email="other@example.test", total_score=0)
    other.profile.group = team_kale
    other.profile.save()

    inactive, _ = User.objects.get_or_create(
        username="e2e-inactive",
        defaults={"email": "inactive@example.test"},
    )
    inactive.set_password(PASSWORD)
    inactive.is_active = False
    inactive.save()

    for index in range(1, 13):
        user(f"e2e-rival-{index:02d}", total_score=50)

    charged = Challenge.objects.get(slug="charged-twice")
    for days_ago in (2, 1, 0):
        attempt(completed.profile, charged, 2, TODAY - timedelta(days=days_ago))

    for days_ago in (2, 0):
        attempt(gap.profile, charged, 1, TODAY - timedelta(days=days_ago))

    Challenge.objects.get_or_create(
        slug="placeholder-challenge",
        defaults={
            "name": "Placeholder Challenge",
            "challenge_date": TODAY + timedelta(days=365),
            "difficulty": 2,
            "category": "other",
            "tone": "curious",
            "required_action": "Share the next step",
            "conversation_tree": {},
        },
    )

    print(f"Seeded E2E users for {TODAY.isoformat()}:")
    print(f"  admin:      e2e-admin / {PASSWORD}")
    print(f"  player:     e2e-player / {PASSWORD}")
    print(f"  completed:  e2e-completed / {PASSWORD}")
    print(f"  avatar:     e2e-avatar / {PASSWORD}")
    print(f"  inactive:   e2e-inactive / {PASSWORD}")
    print(f"  other:      e2e-other / {PASSWORD}")


if __name__ == "__main__":
    main()
