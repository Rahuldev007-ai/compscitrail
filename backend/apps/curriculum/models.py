"""Models for the curriculum app."""

from django.db import models
from apps.core.models import TimeStampedModel


class Track(TimeStampedModel):
    """A Computing Science learning track."""

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "title"]

    def __str__(self) -> str:
        return self.title


class Topic(TimeStampedModel):
    """A topic within a Computing Science track."""

    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name="topics")
    slug = models.SlugField()
    title = models.CharField(max_length=200)
    summary = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "title"]
        unique_together = ("track", "slug")

    def __str__(self) -> str:
        return f"{self.track.title} - {self.title}"
