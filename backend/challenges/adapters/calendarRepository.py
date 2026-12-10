"""Django ORM implementation of the challenge calendar port.

Reads the challenges in a month and a user's scores from the database.
"""

from django.db.models.functions import TruncDate

from challenges import models as challenge_models
from challenges.domain.calendarClock import CALENDAR_TIME_ZONE, calendar_today
from challenges.domain.demoChallenge import DEMO_SLUG
from challenges.useCases.ports import ChallengeCalendarRepository, ChallengeRecord
from users.models import ChallengeAttempt, UserProfile


class DjangoChallengeCalendarRepository(ChallengeCalendarRepository):
    def __init__(self, *, today=None):
        self._today = today or (lambda: calendar_today())

    def challenges_in_month(self, year, month):
        today = self._today()
        rows = challenge_models.Challenge.objects.filter(
            challenge_date__year=year, challenge_date__month=month
        ).exclude(slug=DEMO_SLUG)
        records = [_record(row, row.challenge_date) for row in rows]
        # The demo challenge floats to today, replacing anything stored there.
        if (today.year, today.month) == (year, month):
            demo = challenge_models.Challenge.objects.filter(slug=DEMO_SLUG).first()
            if demo is not None:
                records = [r for r in records if r.challenge_date != today]
                records.append(_record(demo, today))
        return records

    def best_scores(self, user_id, challenge_ids):
        profile = UserProfile.objects.filter(user_id=user_id).first()
        if profile is None or not challenge_ids:
            return {}
        slugs_by_id = dict(
            challenge_models.Challenge.objects.filter(id__in=challenge_ids).values_list(
                "id", "slug"
            )
        )
        # The floating demo only counts as done on the day it was completed,
        # so it can be played again each day to extend the streak.
        done_today = set(
            ChallengeAttempt.objects.filter(profile=profile, challenge__slug=DEMO_SLUG)
            .annotate(day=TruncDate("completed_at", tzinfo=CALENDAR_TIME_ZONE))
            .filter(day=self._today())
            .values_list("challenge__slug", flat=True)
        )
        return {
            challenge_id: profile.scores[slug]
            for challenge_id, slug in slugs_by_id.items()
            if slug in profile.scores and (slug != DEMO_SLUG or slug in done_today)
        }


def _record(row, day):
    return ChallengeRecord(
        id=row.id,
        slug=row.slug,
        name=row.name,
        difficulty=row.difficulty,
        category=row.category,
        challenge_date=day,
        playable=bool(row.conversation_tree),
    )
