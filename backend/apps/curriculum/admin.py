from django.contrib import admin
from .models import Topic, Track


@admin.register(Track)
class TrackAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "order", "created_at")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("title", "track", "slug", "order")
    list_filter = ("track",)
    prepopulated_fields = {"slug": ("title",)}
