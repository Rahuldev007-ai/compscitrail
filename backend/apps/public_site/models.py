"""Models for the public_site app."""

from django.db import models
from apps.core.models import TimeStampedModel


class Announcement(TimeStampedModel):
    """Public announcement displayed on the CompSciTrail landing page."""

    title = models.CharField(max_length=200)
    summary = models.TextField(blank=True)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title
