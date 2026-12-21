from rest_framework import serializers
from .models import ContactMessage, FAQ, Guide, GuideCategory, Resource


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ("id", "name", "email", "subject", "message", "is_resolved", "created_at")
        read_only_fields = ("id", "created_at")


class GuideCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = GuideCategory
        fields = ("id", "name", "slug")


class GuideSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Guide
        fields = (
            "id",
            "title",
            "slug",
            "excerpt",
            "body",
            "category",
            "category_name",
            "cover_pattern",
            "reading_time",
            "is_featured",
            "is_published",
            "published_at",
            "created_at",
        )


class ResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resource
        fields = ("id", "title", "url", "description", "type", "level", "is_featured", "created_at")


class FAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQ
        fields = ("id", "question", "answer", "group", "order", "created_at")
