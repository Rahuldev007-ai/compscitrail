import re
from django.utils import timezone
from django.utils.text import slugify
from rest_framework import serializers

from apps.curriculum.models import Topic, Track
from apps.pages.models import FAQ, Guide, GuideCategory, Resource
from apps.public_site.models import Announcement
from .sanitizer import sanitize_html

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class AdminGuideSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    updated_by_username = serializers.CharField(source="updated_by.username", read_only=True, default="—")

    class Meta:
        model = Guide
        fields = (
            "id", "title", "slug", "excerpt", "body", "category", "category_name",
            "cover_pattern", "tags", "status", "reading_time", "is_featured",
            "is_published", "publish_at", "published_at", "version", "is_deleted",
            "updated_by_username", "created_at", "updated_at",
        )
        read_only_fields = ("id", "is_deleted", "updated_by_username", "created_at", "updated_at")

    def validate_title(self, value):
        v = value.strip()
        if len(v) < 5 or len(v) > 120:
            raise serializers.ValidationError("Title must be between 5 and 120 characters.")
        qs = Guide.objects.filter(title__iexact=v)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A guide with this title already exists.")
        return v

    def validate_slug(self, value):
        v = value.strip().lower()
        if not SLUG_RE.match(v):
            raise serializers.ValidationError("Slug must contain lowercase letters, numbers, and hyphens only.")
        qs = Guide.objects.filter(slug=v)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A guide with this slug already exists.")
        return v

    def validate_category(self, value):
        if value is None:
            raise serializers.ValidationError("Category is required.")
        return value

    def validate_excerpt(self, value):
        v = value.strip()
        if len(v) < 20 or len(v) > 240:
            raise serializers.ValidationError("Excerpt must be between 20 and 240 characters.")
        return v

    def validate_body(self, value):
        cleaned = sanitize_html(value.strip())
        if len(cleaned) < 100:
            raise serializers.ValidationError("Body must be at least 100 characters.")
        return cleaned

    def validate_tags(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Tags must be a list.")
        cleaned = [str(t).strip() for t in value if str(t).strip()]
        if len(cleaned) > 8:
            raise serializers.ValidationError("Maximum 8 tags allowed.")
        return cleaned

    def validate(self, attrs):
        status_val = attrs.get("status", getattr(self.instance, "status", "published"))
        publish_at = attrs.get("publish_at", getattr(self.instance, "publish_at", None))
        if status_val == "scheduled":
            if not publish_at:
                raise serializers.ValidationError({"publish_at": "Publish date is required for scheduled guides."})
            if publish_at <= timezone.now():
                raise serializers.ValidationError({"publish_at": "Scheduled publish date must be in the future."})
        attrs["is_published"] = status_val == "published"
        return attrs

    def create(self, validated_data):
        if validated_data.get("is_featured"):
            Guide.objects.filter(is_featured=True).update(is_featured=False)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if validated_data.get("is_featured"):
            Guide.objects.filter(is_featured=True).exclude(pk=instance.pk).update(is_featured=False)
        return super().update(instance, validated_data)


class AdminResourceSerializer(serializers.ModelSerializer):
    updated_by_username = serializers.CharField(source="updated_by.username", read_only=True, default="—")

    class Meta:
        model = Resource
        fields = (
            "id", "title", "url", "description", "type", "level", "is_featured",
            "is_published", "version", "is_deleted", "updated_by_username", "created_at", "updated_at",
        )
        read_only_fields = ("id", "is_deleted", "updated_by_username", "created_at", "updated_at")

    def validate_title(self, value):
        v = value.strip()
        if len(v) < 3 or len(v) > 100:
            raise serializers.ValidationError("Title must be between 3 and 100 characters.")
        return v

    def validate_url(self, value):
        v = value.strip()
        if not (v.startswith("http://") or v.startswith("https://")):
            raise serializers.ValidationError("URL must start with http:// or https://.")
        qs = Resource.objects.filter(url__iexact=v)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A resource with this URL already exists.")
        return v

    def validate_description(self, value):
        v = value.strip()
        if len(v) < 10 or len(v) > 200:
            raise serializers.ValidationError("Description must be between 10 and 200 characters.")
        return v


class AdminFAQSerializer(serializers.ModelSerializer):
    updated_by_username = serializers.CharField(source="updated_by.username", read_only=True, default="—")

    class Meta:
        model = FAQ
        fields = (
            "id", "question", "answer", "group", "order", "is_published",
            "version", "is_deleted", "updated_by_username", "created_at", "updated_at",
        )
        read_only_fields = ("id", "is_deleted", "updated_by_username", "created_at", "updated_at")

    def validate_question(self, value):
        v = value.strip()
        if len(v) < 10 or len(v) > 200:
            raise serializers.ValidationError("Question must be between 10 and 200 characters.")
        qs = FAQ.objects.filter(question__iexact=v)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("This FAQ question already exists.")
        return v

    def validate_answer(self, value):
        v = value.strip()
        if len(v) < 20 or len(v) > 1000:
            raise serializers.ValidationError("Answer must be between 20 and 1000 characters.")
        return v


class AdminAnnouncementSerializer(serializers.ModelSerializer):
    updated_by_username = serializers.CharField(source="updated_by.username", read_only=True, default="—")

    class Meta:
        model = Announcement
        fields = (
            "id", "title", "summary", "tag", "is_pinned", "is_published", "is_active",
            "starts_at", "ends_at", "version", "is_deleted", "updated_by_username", "created_at", "updated_at",
        )
        read_only_fields = ("id", "is_deleted", "updated_by_username", "created_at", "updated_at")

    def validate_title(self, value):
        v = value.strip()
        if len(v) < 5 or len(v) > 100:
            raise serializers.ValidationError("Title must be between 5 and 100 characters.")
        return v

    def validate_summary(self, value):
        v = value.strip()
        if len(v) < 10 or len(v) > 500:
            raise serializers.ValidationError("Body must be between 10 and 500 characters.")
        return v

    def validate(self, attrs):
        starts = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        ends = attrs.get("ends_at", getattr(self.instance, "ends_at", None))
        if starts and ends and ends <= starts:
            raise serializers.ValidationError({"ends_at": "End date must be after start date."})

        is_pinned = attrs.get("is_pinned", getattr(self.instance, "is_pinned", False))
        if is_pinned:
            pinned_qs = Announcement.objects.filter(is_pinned=True, is_deleted=False)
            if self.instance:
                pinned_qs = pinned_qs.exclude(pk=self.instance.pk)
            if pinned_qs.count() >= 3:
                raise serializers.ValidationError({"is_pinned": "Maximum 3 pinned announcements allowed."})
        return attrs


class AdminTopicSerializer(serializers.ModelSerializer):
    updated_by_username = serializers.CharField(source="updated_by.username", read_only=True, default="—")

    class Meta:
        model = Topic
        fields = (
            "id", "track", "slug", "title", "summary", "content", "difficulty",
            "duration_minutes", "prerequisites", "resources", "tags",
            "is_published", "order", "version", "is_deleted", "updated_by_username",
            "created_at", "updated_at",
        )
        read_only_fields = ("id", "is_deleted", "updated_by_username", "created_at", "updated_at")

    def validate_title(self, value):
        v = value.strip()
        if len(v) < 3 or len(v) > 100:
            raise serializers.ValidationError("Title must be between 3 and 100 characters.")
        return v

    def validate_summary(self, value):
        v = value.strip()
        if len(v) < 10 or len(v) > 240:
            raise serializers.ValidationError("Summary must be between 10 and 240 characters.")
        return v

    def validate_content(self, value):
        return sanitize_html(value or "")

    def validate_difficulty(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Difficulty must be between 1 and 5.")
        return value

    def validate_duration_minutes(self, value):
        if value < 5 or value > 600:
            raise serializers.ValidationError("Duration must be between 5 and 600 minutes.")
        return value

    def validate(self, attrs):
        track = attrs.get("track", getattr(self.instance, "track", None))
        title = attrs.get("title", getattr(self.instance, "title", ""))
        slug = attrs.get("slug", getattr(self.instance, "slug", "")) or slugify(title)
        attrs["slug"] = slug.lower()

        if track:
            qs_t = Topic.objects.filter(track=track, title__iexact=title)
            qs_s = Topic.objects.filter(track=track, slug=attrs["slug"])
            if self.instance:
                qs_t = qs_t.exclude(pk=self.instance.pk)
                qs_s = qs_s.exclude(pk=self.instance.pk)
            if qs_t.exists():
                raise serializers.ValidationError({"title": "Topic title already exists in this track."})
            if qs_s.exists():
                raise serializers.ValidationError({"slug": "Topic slug already exists in this track."})

        prereqs = attrs.get("prerequisites")
        if prereqs is not None:
            for p in prereqs:
                if track and p.track_id != track.id:
                    raise serializers.ValidationError({"prerequisites": "Prerequisites must belong to the same track."})
                if self.instance and p.pk == self.instance.pk:
                    raise serializers.ValidationError({"prerequisites": "A topic cannot be a prerequisite of itself."})

            if self.instance:
                # DFS cycle check: ensure self.instance is not reachable from any prereq
                visited = set()
                stack = list(prereqs)
                while stack:
                    cur = stack.pop()
                    if cur.pk == self.instance.pk:
                        raise serializers.ValidationError({"prerequisites": "Circular prerequisite dependency detected."})
                    if cur.pk not in visited:
                        visited.add(cur.pk)
                        stack.extend(cur.prerequisites.all())

        return attrs


class AdminTrackSerializer(serializers.ModelSerializer):
    topics_count = serializers.SerializerMethodField()
    published_topics_count = serializers.SerializerMethodField()
    updated_by_username = serializers.CharField(source="updated_by.username", read_only=True, default="—")

    class Meta:
        model = Track
        fields = (
            "id", "slug", "title", "description", "level", "subject", "icon",
            "estimated_hours", "is_published", "order", "topics_count",
            "published_topics_count", "version", "is_deleted",
            "updated_by_username", "created_at", "updated_at",
        )
        read_only_fields = ("id", "is_deleted", "updated_by_username", "created_at", "updated_at")

    def get_topics_count(self, obj):
        return obj.topics.filter(is_deleted=False).count()

    def get_published_topics_count(self, obj):
        return obj.topics.filter(is_deleted=False, is_published=True).count()

    def validate_title(self, value):
        v = value.strip()
        if len(v) < 3 or len(v) > 80:
            raise serializers.ValidationError("Title must be between 3 and 80 characters.")
        qs = Track.objects.filter(title__iexact=v)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A track with this title already exists.")
        return v

    def validate_description(self, value):
        v = value.strip()
        if len(v) < 20 or len(v) > 300:
            raise serializers.ValidationError("Description must be between 20 and 300 characters.")
        return v

    def validate_estimated_hours(self, value):
        if value < 1 or value > 500:
            raise serializers.ValidationError("Estimated hours must be between 1 and 500.")
        return value

    def validate(self, attrs):
        is_pub = attrs.get("is_published", getattr(self.instance, "is_published", False))
        if is_pub:
            pub_topics = (
                self.instance.topics.filter(is_deleted=False, is_published=True).count()
                if self.instance
                else 0
            )
            if pub_topics == 0:
                raise serializers.ValidationError(
                    {"is_published": "Cannot publish a track with zero published topics."}
                )
        return attrs
