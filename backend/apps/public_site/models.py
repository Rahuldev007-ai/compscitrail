"""Models for the public_site app."""

from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class Announcement(TimeStampedModel):
    """Public announcement displayed on the CompSciTrail landing page and changelog."""

    TAG_CHOICES = (
        ("new", "New"),
        ("improved", "Improved"),
        ("fix", "Fix"),
    )

    title = models.CharField(max_length=100)
    summary = models.TextField(blank=True)
    tag = models.CharField(max_length=20, choices=TAG_CHOICES, default="new")
    is_pinned = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)
    is_deleted = models.BooleanField(default=False, db_index=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        ordering = ["-is_pinned", "-created_at"]

    def __str__(self) -> str:
        return self.title
