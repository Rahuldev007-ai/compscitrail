"""Models for the accounts (User Panel) app."""

from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class UserProfile(TimeStampedModel):
    """Extended profile for User Panel accounts."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    display_name = models.CharField(max_length=150, blank=True)
    role = models.CharField(max_length=50, default="student")
    bio = models.TextField(blank=True)

    def __str__(self) -> str:
        return self.display_name or self.user.get_username()
