from django.contrib import admin
from .models import ActivityLog, Event, Notification, PageView, SiteSetting


@admin.register(PageView)
class PageViewAdmin(admin.ModelAdmin):
    list_display = ("path", "device_type", "browser", "duration_ms", "created_at")
    list_filter = ("device_type", "browser")
    search_fields = ("path", "referrer")


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("name", "path", "user", "created_at")
    list_filter = ("name",)


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ("key", "group", "updated_at")
    list_filter = ("group",)


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("action", "actor", "target_type", "ip", "created_at")
    list_filter = ("action",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "is_read", "created_at")
    list_filter = ("kind", "is_read")
