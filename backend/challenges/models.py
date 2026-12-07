from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from challenges.domain.conversationNode import ConversationNode


class ChallengeCategory(models.TextChoices):
    WORK = "work", "Work"
    SOCIAL = "social", "Social"
    FAMILY = "family", "Family"
    HEALTH = "health", "Health"
    EMERGENCY = "emergency", "Emergency"
    ACCOUNT_HELP = "account", "Account Help"
    OTHER = "other", "Other"


def validate_conversation_tree(tree):
    """Validate a conversation tree through the framework-free domain entity.

    Django's model and package layers depend on ``ValidationError`` while the
    ``ConversationNode`` entity raises ``ValueError``. Translate at this
    adapter boundary so the tree rules live in exactly one place.
    """
    try:
        ConversationNode.from_dict(tree)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


class ChallengeQuerySet(models.QuerySet):
    def published(self):
        return self.exclude(conversation_tree={})


class Challenge(models.Model):
    objects = ChallengeQuerySet.as_manager()

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    challenge_date = models.DateField(unique=True)
    difficulty = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    category = models.CharField(
        max_length=32, choices=ChallengeCategory.choices, db_index=True
    )
    tone = models.CharField(max_length=64)
    required_action = models.TextField()
    conversation_tree = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-challenge_date", "name"]
        indexes = [
            models.Index(fields=["category", "difficulty"]),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if self.conversation_tree:
            validate_conversation_tree(self.conversation_tree)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
