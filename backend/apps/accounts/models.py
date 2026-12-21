"""Models for the accounts (User Panel) app."""

from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class UserProfile(TimeStampedModel):
    """Extended profile for User Panel accounts."""

    GENDER_CHOICES = (
        ("", "Prefer not to say"),
        ("female", "Female"),
        ("male", "Male"),
        ("non_binary", "Non-binary"),
        ("other", "Other"),
    )

    EDUCATION_CHOICES = (
        ("", "Select education level"),
        ("school", "School"),
        ("diploma", "Diploma"),
        ("bachelor", "Bachelor"),
        ("master", "Master"),
        ("other", "Other"),
    )

    PACE_CHOICES = (
        ("relaxed", "Relaxed"),
        ("regular", "Regular"),
        ("intensive", "Intensive"),
    )

    VISIBILITY_CHOICES = (
        ("public", "Public"),
        ("private", "Private"),
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    avatar = models.ImageField(upload_to="avatars/%Y/%m/", null=True, blank=True)
    display_name = models.CharField(max_length=150, blank=True)
    headline = models.CharField(max_length=120, blank=True)
    role = models.CharField(max_length=50, default="learner")
    bio = models.TextField(max_length=500, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, choices=GENDER_CHOICES, blank=True, default="")
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    education_level = models.CharField(max_length=20, choices=EDUCATION_CHOICES, blank=True, default="")
    institution = models.CharField(max_length=150, blank=True)
    field_of_study = models.CharField(max_length=150, blank=True)
    skills = models.JSONField(default=list, blank=True)
    interests = models.JSONField(default=list, blank=True)
    learning_goal = models.TextField(max_length=300, blank=True)
    learning_pace = models.CharField(max_length=20, choices=PACE_CHOICES, default="regular")
    profile_visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default="public")
    website = models.URLField(blank=True)
    github = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)
    is_public_profile = models.BooleanField(default=True)
    email_notifications = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.display_name or self.user.get_username()



class PasswordResetOTP(TimeStampedModel):
    """Hashed 6-digit OTP for password reset with expiry and attempt limits."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="password_reset_otps",
    )
    code_hash = models.CharField(max_length=128)
    purpose = models.CharField(max_length=30, default="password_reset")
    attempts = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)
    used_at = models.DateTimeField(null=True, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "created_at"])]

    def __str__(self) -> str:
        return f"OTP({self.user_id}, {self.purpose})"
