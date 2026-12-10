from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q

from challenges import models as challenge_models
from challenges.domain.challengePackage import ChallengePackageError
from challenges.domain.calendarClock import calendar_today
from challenges.domain.challenge import Challenge
from challenges.domain.demoChallenge import DEMO_SLUG, effective_challenge_date
from challenges.useCases.ports import ChallengeRepository


def _to_domain(row: challenge_models.Challenge, today: date) -> Challenge:
    return Challenge(
        name=row.name,
        slug=row.slug,
        challenge_date=effective_challenge_date(row.slug, row.challenge_date, today),
        difficulty=row.difficulty,
        category=row.category,
        tone=row.tone,
        required_action=row.required_action,
        conversation_tree=row.conversation_tree or {},
    )


class DjangoChallengeRepository(ChallengeRepository):
    def __init__(self, *, today=None):
        self._today = today or (lambda: calendar_today())

    def list(self):
        today = self._today()
        return [
            _to_domain(row, today) for row in challenge_models.Challenge.objects.all()
        ]

    def list_filtered(
        self,
        *,
        category: str | None = None,
        challenge_date: date | None = None,
        difficulty: int | None = None,
    ):
        queryset = challenge_models.Challenge.objects.all()
        if category is not None:
            queryset = queryset.filter(category=category)
        if difficulty is not None:
            queryset = queryset.filter(difficulty=difficulty)
        if challenge_date is not None:
            # Filter on the date shown to users: the demo floats to today.
            on_date = Q(challenge_date=challenge_date) & ~Q(slug=DEMO_SLUG)
            if challenge_date == self._today():
                on_date |= Q(slug=DEMO_SLUG)
            queryset = queryset.filter(on_date)
        today = self._today()
        return [_to_domain(row, today) for row in queryset]

    def get_by_slug(self, slug: str) -> Challenge | None:
        row = challenge_models.Challenge.objects.filter(slug=slug).first()
        return None if row is None else _to_domain(row, self._today())

    def get_by_name(self, name: str) -> Challenge | None:
        row = challenge_models.Challenge.objects.filter(name=name).first()
        return None if row is None else _to_domain(row, self._today())

    def get_by_date(self, challenge_date):
        today = self._today()
        published = challenge_models.Challenge.objects.published()
        if challenge_date == today:
            row = published.filter(slug=DEMO_SLUG).first()
            if row is not None:
                return _to_domain(row, today)
        row = (
            published.filter(challenge_date=challenge_date)
            .exclude(slug=DEMO_SLUG)
            .first()
        )
        return None if row is None else _to_domain(row, today)

    def save(self, challenge: Challenge) -> Challenge:
        tree = (
            challenge.conversation_tree.to_dict()
            if challenge.conversation_tree is not None
            else {}
        )
        try:
            row, _ = challenge_models.Challenge.objects.update_or_create(
                slug=challenge.slug,
                defaults={
                    "name": challenge.name,
                    "challenge_date": challenge.challenge_date,
                    "difficulty": challenge.difficulty,
                    "category": challenge.category,
                    "tone": challenge.tone,
                    "required_action": challenge.required_action,
                    "conversation_tree": tree,
                },
            )
        except IntegrityError as exc:
            if transaction.get_connection().in_atomic_block:
                transaction.set_rollback(True)
            raise ChallengePackageError(
                f"Could not save challenge {challenge.slug!r}: {exc}"
            ) from exc
        except ValidationError as exc:
            raise ChallengePackageError(
                f"Could not save challenge {challenge.slug!r}: {exc}"
            ) from exc
        return _to_domain(row, self._today())
