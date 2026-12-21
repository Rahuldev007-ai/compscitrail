"""Models for CompSciTrail content pages."""

from django.conf import settings
from django.db import models
from django.utils import timezone
from apps.core.models import TimeStampedModel


class ContactMessage(TimeStampedModel):
    """Inbound message submitted via the Contact page."""

    SUBJECT_CHOICES = (
        ("general", "General Inquiry"),
        ("curriculum", "Curriculum Feedback"),
        ("account", "Account Support"),
        ("partnership", "Educator Partnership"),
    )

    name = models.CharField(max_length=150)
    email = models.EmailField()
    subject = models.CharField(max_length=40, choices=SUBJECT_CHOICES, default="general")
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.subject})"


class GuideCategory(TimeStampedModel):
    """Category for editorial guides."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Guide categories"

    def __str__(self) -> str:
        return self.name


class Guide(TimeStampedModel):
    """Editorial Computing Science guide or article."""

    PATTERN_CHOICES = (
        ("grid", "Grid"),
        ("dots", "Dots"),
        ("lines", "Lines"),
    )
    STATUS_CHOICES = (
        ("draft", "Draft"),
        ("scheduled", "Scheduled"),
        ("published", "Published"),
    )

    title = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(unique=True)
    excerpt = models.TextField(blank=True)
    body = models.TextField()
    category = models.ForeignKey(
        GuideCategory, on_delete=models.SET_NULL, null=True, related_name="guides"
    )
    cover_pattern = models.CharField(max_length=20, choices=PATTERN_CHOICES, default="grid")
    tags = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="published")
    reading_time = models.PositiveIntegerField(default=5)
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    publish_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(default=timezone.now)
    version = models.PositiveIntegerField(default=1)
    is_deleted = models.BooleanField(default=False, db_index=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def __str__(self) -> str:
        return self.title


class Resource(TimeStampedModel):
    """Curated external or internal computing science resource."""

    TYPE_CHOICES = (
        ("cheat_sheet", "Cheat sheets"),
        ("tool", "Tools"),
        ("book", "Books"),
        ("practice", "Practice sites"),
        ("video", "Videos"),
    )
    LEVEL_CHOICES = (
        ("beginner", "Beginner"),
        ("intermediate", "Intermediate"),
        ("advanced", "Advanced"),
    )

    title = models.CharField(max_length=100)
    url = models.URLField(unique=True)
    description = models.TextField(blank=True)
    type = models.CharField(max_length=30, choices=TYPE_CHOICES, default="tool")
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default="beginner")
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    version = models.PositiveIntegerField(default=1)
    is_deleted = models.BooleanField(default=False, db_index=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        ordering = ["-is_featured", "title"]

    def __str__(self) -> str:
        return self.title


class FAQ(TimeStampedModel):
    """Frequently asked question grouped by topic."""

    GROUP_CHOICES = (
        ("account", "Account"),
        ("learning", "Learning"),
        ("technical", "Technical"),
        ("privacy", "Privacy"),
    )

    question = models.CharField(max_length=200, unique=True)
    answer = models.TextField()
    group = models.CharField(max_length=30, choices=GROUP_CHOICES, default="learning")
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    version = models.PositiveIntegerField(default=1)
    is_deleted = models.BooleanField(default=False, db_index=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        ordering = ["group", "order", "id"]
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"

    def __str__(self) -> str:
        return self.question
