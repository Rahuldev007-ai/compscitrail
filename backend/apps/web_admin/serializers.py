from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import ActivityLog, Event, Notification, PageView, SiteSetting

User = get_user_model()


class AdminUserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "is_staff",
            "is_superuser",
            "is_active",
            "role",
            "avatar_url",
            "date_joined",
            "last_login",
        )
        read_only_fields = ("id", "date_joined", "last_login")

    def get_role(self, obj):
        if obj.is_superuser:
            return "superuser"
        return "staff" if obj.is_staff else "learner"

    def get_avatar_url(self, obj):
        profile = getattr(obj, "profile", None)
        if profile and profile.avatar:
            request = self.context.get("request")
            return request.build_absolute_uri(profile.avatar.url) if request else profile.avatar.url
        return None


class SiteSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteSetting
        fields = ("id", "key", "value", "group", "updated_at")


class ActivityLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True, default="system")

    class Meta:
        model = ActivityLog
        fields = ("id", "actor_username", "action", "target_type", "target_id", "summary", "ip", "created_at")


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ("id", "kind", "title", "body", "is_read", "created_at")


class TrackBeaconSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=("duration", "event"), default="event")
    path = serializers.CharField(max_length=255, required=False, default="/")
    title = serializers.CharField(max_length=255, required=False, default="")
    duration_ms = serializers.IntegerField(min_value=0, required=False, default=0)
    name = serializers.CharField(max_length=100, required=False, default="interaction")
    meta = serializers.JSONField(required=False, default=dict)
