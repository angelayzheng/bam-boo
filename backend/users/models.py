from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from users.domain.avatar import DEFAULT_AVATAR, is_avatar_id
from users.domain.profileChanges import (
    validate_scores as validate_profile_scores,
    validate_login_days as validate_profile_login_days,
)


def validate_avatar(value):
    if not is_avatar_id(value):
        raise ValidationError("avatar must be one of the supported avatar values.")


def validate_scores(value):
    try:
        validate_profile_scores(value)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


def validate_login_days(value):
    try:
        validate_profile_login_days(value)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    group = models.ForeignKey(
        Group, on_delete=models.SET_NULL, null=True, blank=True, related_name="profiles"
    )
    avatar = models.CharField(
        max_length=16, default=DEFAULT_AVATAR, validators=[validate_avatar]
    )
    scores = models.JSONField(default=dict, blank=True, validators=[validate_scores])
    total_score = models.PositiveIntegerField(default=0)
    login_days = models.JSONField(
        default=list, blank=True, validators=[validate_login_days]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-total_score"]

    def __str__(self):
        return f"Profile of {self.user.username}"

    def clean(self):
        super().clean()
        validate_scores(self.scores)
        validate_login_days(self.login_days)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class ChallengeAttempt(models.Model):
    submission_id = models.CharField(max_length=36, unique=True, editable=False)
    profile = models.ForeignKey(
        UserProfile, on_delete=models.CASCADE, related_name="attempts"
    )
    challenge = models.ForeignKey(
        "challenges.Challenge",
        to_field="slug",
        db_column="challenge_slug",
        on_delete=models.CASCADE,
        related_name="attempts",
    )
    score = models.PositiveSmallIntegerField(validators=[MaxValueValidator(3)])
    completed_at = models.DateTimeField()
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-completed_at", "-received_at"]

    def __str__(self):
        return f"{self.profile.user.username}: {self.challenge.name} ({self.score})"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)
