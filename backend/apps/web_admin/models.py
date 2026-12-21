"""Models for CompSciTrail Web Admin, Analytics, Site Settings, and Activity."""

from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class PageView(TimeStampedModel):
    """Tracks public page views and dwell duration."""

    path = models.CharField(max_length=255, db_index=True)
    title = models.CharField(max_length=255, blank=True)
    session_key = models.CharField(max_length=64, blank=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="page_views",
    )
    referrer = models.CharField(max_length=500, blank=True)
    device_type = models.CharField(max_length=20, default="desktop")
    browser = models.CharField(max_length=40, default="Other")
    country = models.CharField(max_length=64, blank=True, null=True)
    duration_ms = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["path"]),
        ]

    def __str__(self) -> str:
        return f"{self.path} ({self.device_type})"


class Event(TimeStampedModel):
    """Custom front-end and system interaction events."""

    name = models.CharField(max_length=100, db_index=True)
    path = models.CharField(max_length=255, blank=True)
    meta = models.JSONField(default=dict, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tracked_events",
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["name"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} @ {self.path}"


class SiteSetting(TimeStampedModel):
    """Dynamic site-wide settings editable from Web Admin."""

    GROUP_CHOICES = (
        ("general", "General"),
        ("hero", "Home Hero"),
        ("about", "About"),
        ("contact", "Contact"),
        ("footer", "Footer"),
        ("plans", "Plans"),
        ("seo", "SEO"),
    )

    key = models.CharField(max_length=100, unique=True)
    value = models.JSONField(default=dict)
    group = models.CharField(max_length=30, choices=GROUP_CHOICES, default="general")

    class Meta:
        ordering = ["group", "key"]

    def __str__(self) -> str:
        return f"{self.group}.{self.key}"


class ActivityLog(TimeStampedModel):
    """Audit timeline of staff and system actions."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs",
    )
    action = models.CharField(max_length=120)
    target_type = models.CharField(max_length=60, blank=True)
    target_id = models.CharField(max_length=64, blank=True)
    summary = models.TextField(blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["created_at"])]

    def __str__(self) -> str:
        return f"{self.action}: {self.summary}"


class Notification(TimeStampedModel):
    """Real-time admin notifications."""

    KIND_CHOICES = (
        ("message", "Message"),
        ("signup", "Signup"),
        ("guide", "Guide"),
        ("system", "System"),
    )

    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default="system")
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True)
    is_read = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title
