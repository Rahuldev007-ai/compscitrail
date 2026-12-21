"""Models for the curriculum app."""

from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class Track(TimeStampedModel):
    """A Computing Science learning track."""

    LEVEL_CHOICES = (
        ("beginner", "Beginner"),
        ("intermediate", "Intermediate"),
        ("advanced", "Advanced"),
    )

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=80, unique=True)
    description = models.TextField(blank=True)
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default="beginner")
    subject = models.CharField(max_length=60, default="programming")
    icon = models.CharField(max_length=30, default="grid")
    estimated_hours = models.PositiveIntegerField(default=4)
    is_published = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    version = models.PositiveIntegerField(default=1)
    is_deleted = models.BooleanField(default=False, db_index=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        ordering = ["order", "title"]

    def __str__(self) -> str:
        return self.title


class Topic(TimeStampedModel):
    """A topic within a Computing Science track."""

    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name="topics")
    slug = models.SlugField()
    title = models.CharField(max_length=100)
    summary = models.TextField(blank=True)
    content = models.TextField(blank=True)
    difficulty = models.PositiveSmallIntegerField(default=2)
    duration_minutes = models.PositiveIntegerField(default=20)
    prerequisites = models.ManyToManyField("self", symmetrical=False, blank=True, related_name="unlocks")
    resources = models.ManyToManyField("pages.Resource", blank=True, related_name="topics")
    tags = models.JSONField(default=list, blank=True)
    is_published = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    version = models.PositiveIntegerField(default=1)
    is_deleted = models.BooleanField(default=False, db_index=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        ordering = ["order", "title"]
        constraints = [
            models.UniqueConstraint(fields=["track", "slug"], name="uniq_topic_track_slug"),
            models.UniqueConstraint(fields=["track", "title"], name="uniq_topic_track_title"),
        ]

    def __str__(self) -> str:
        return f"{self.track.title} - {self.title}"
