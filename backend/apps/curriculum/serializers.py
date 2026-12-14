from rest_framework import serializers
from .models import Topic, Track


class TopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = ("id", "track", "slug", "title", "summary", "order")


class TrackSerializer(serializers.ModelSerializer):
    topics = TopicSerializer(many=True, read_only=True)

    class Meta:
        model = Track
        fields = ("id", "slug", "title", "description", "order", "topics")
