"""The forgot-password demo floats to today on every date the API reports."""

from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from challenges.adapters.calendarRepository import DjangoChallengeCalendarRepository
from challenges.adapters.repositories import DjangoChallengeRepository
from challenges.domain.calendarClock import calendar_today
from challenges.domain.demoChallenge import DEMO_SLUG, effective_challenge_date
from testsupport.challenges import make_challenge
from users.models import ChallengeAttempt


def make_demo(**kwargs):
    return make_challenge(
        name="Forgot Password x3",
        slug=DEMO_SLUG,
        challenge_date="2026-12-03",
        **kwargs,
    )


class EffectiveDateTests(TestCase):
    def test_only_the_demo_floats(self):
        today = calendar_today()
        stored = today - timedelta(days=30)
        self.assertEqual(effective_challenge_date("other", stored, today), stored)
        self.assertEqual(effective_challenge_date(DEMO_SLUG, stored, today), today)


class DemoDateEndpointTests(TestCase):
    def setUp(self):
        self.today = calendar_today()
        self.demo = make_demo()

    def day(self, iso):
        response = self.client.get(
            f"/api/calendar/?year={self.today.year}&month={self.today.month}"
        )
        return next(d for d in response.json()["days"] if d["date"] == iso)

    def test_calendar_shows_the_demo_as_available_today_and_not_on_its_stored_date(
        self,
    ):
        day = self.day(self.today.isoformat())
        self.assertEqual((day["slug"], day["status"]), (DEMO_SLUG, "available"))
        stored = self.demo.challenge_date.isoformat()
        if (
            stored != self.today.isoformat()
            and stored[:7] == self.today.isoformat()[:7]
        ):
            self.assertIsNone(self.day(stored)["slug"])

    def test_demo_replaces_another_challenge_stored_on_today(self):
        self.demo.challenge_date = self.today + timedelta(days=400)
        self.demo.save()
        make_challenge(slug="squatter", name="Squatter", challenge_date=self.today)
        self.assertEqual(self.day(self.today.isoformat())["slug"], DEMO_SLUG)

    def test_demo_is_not_shown_in_other_months(self):
        other = (self.today.replace(day=1) - timedelta(days=1)).replace(day=1)
        response = self.client.get(
            f"/api/calendar/?year={other.year}&month={other.month}"
        )
        self.assertNotIn(DEMO_SLUG, [d["slug"] for d in response.json()["days"]])

    def test_challenge_list_and_detail_report_today(self):
        listed = self.client.get("/api/challenges/").json()["challenges"]
        self.assertEqual(listed[0]["challenge_date"], self.today.isoformat())
        by_date = self.client.get(f"/api/challenges/?date={self.today.isoformat()}")
        self.assertEqual([c["slug"] for c in by_date.json()["challenges"]], [DEMO_SLUG])
        stored = self.client.get("/api/challenges/?date=2026-12-03")
        self.assertEqual(stored.json()["challenges"], [])
        detail = self.client.get(f"/api/challenges/{DEMO_SLUG}/").json()
        self.assertEqual(detail["challenge_date"], self.today.isoformat())

    def test_get_by_date_finds_the_demo_today(self):
        found = DjangoChallengeRepository().get_by_date(self.today)
        self.assertEqual(found.slug, DEMO_SLUG)


class DemoCompletionTests(TestCase):
    def setUp(self):
        self.demo = make_demo()
        self.user = User.objects.create_user(username="agent", password="pw")
        self.profile = self.user.profile
        self.profile.scores = {DEMO_SLUG: 3}
        self.profile.total_score = 3
        self.profile.save()

    def scores(self):
        return DjangoChallengeCalendarRepository().best_scores(
            self.user.id, [self.demo.id]
        )

    def attempt(self, completed_at, sid):
        ChallengeAttempt.objects.create(
            submission_id=sid,
            profile=self.profile,
            challenge=self.demo,
            score=3,
            completed_at=completed_at,
        )

    def test_completed_today_counts_as_done(self):
        self.attempt(timezone.now(), "a" * 36)
        self.assertEqual(self.scores(), {self.demo.id: 3})

    def test_completed_on_an_earlier_day_is_playable_again(self):
        self.attempt(timezone.now() - timedelta(days=2), "b" * 36)
        self.assertEqual(self.scores(), {})
