from django.contrib import admin
from .models import ContactMessage, FAQ, Guide, GuideCategory, Resource


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "is_resolved", "created_at")
    list_filter = ("subject", "is_resolved")
    search_fields = ("name", "email", "message")


@admin.register(GuideCategory)
class GuideCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Guide)
class GuideAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "is_featured", "is_published", "published_at")
    list_filter = ("category", "is_featured", "is_published")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "type", "level", "is_featured")
    list_filter = ("type", "level", "is_featured")
    search_fields = ("title", "description")


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "group", "order")
    list_filter = ("group",)
