"""Signals to record ActivityLog, Notifications, and invalidate caches."""

from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in
from django.core.cache import cache
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.pages.models import ContactMessage, Guide
from .models import ActivityLog, Notification, SiteSetting

User = get_user_model()
SITE_SETTINGS_CACHE_KEY = "compscitrail_site_settings"


@receiver(post_save, sender=User)
def on_user_created(sender, instance, created, **kwargs):
    if not created:
        return
    ActivityLog.objects.create(
        actor=instance,
        action="user.signup",
        target_type="User",
        target_id=str(instance.pk),
        summary=f"New user registered: {instance.username}",
    )
    Notification.objects.create(
        kind="signup",
        title="New user signup",
        body=f"{instance.username} joined CompSciTrail.",
    )


@receiver(post_save, sender=ContactMessage)
def on_contact_message_created(sender, instance, created, **kwargs):
    if not created:
        return
    ActivityLog.objects.create(
        action="contact.received",
        target_type="ContactMessage",
        target_id=str(instance.pk),
        summary=f"Contact message from {instance.name} ({instance.subject})",
    )
    Notification.objects.create(
        kind="message",
        title=f"New message from {instance.name}",
        body=instance.message[:140],
    )


@receiver(post_save, sender=Guide)
def on_guide_saved(sender, instance, created, **kwargs):
    if instance.is_published:
        ActivityLog.objects.create(
            action="guide.published",
            target_type="Guide",
            target_id=str(instance.pk),
            summary=f"Guide published: {instance.title}",
        )
        if created:
            Notification.objects.create(
                kind="guide",
                title="Guide published",
                body=instance.title,
            )


@receiver(post_save, sender=SiteSetting)
def on_site_setting_saved(sender, instance, **kwargs):
    cache.delete(SITE_SETTINGS_CACHE_KEY)


@receiver(user_logged_in)
def on_user_logged_in(sender, request, user, **kwargs):
    ip = request.META.get("REMOTE_ADDR") if request else None
    ActivityLog.objects.create(
        actor=user,
        action="user.login",
        target_type="User",
        target_id=str(user.pk),
        summary=f"{user.username} signed in",
        ip=ip,
    )
