from django.db.models import Prefetch
from django.shortcuts import render
from rest_framework import viewsets

from apps.core.permissions import IsAdminOrReadOnly
from .models import Topic, Track
from .serializers import TopicSerializer, TrackSerializer


def curriculum_page_view(request):
    """Render the curriculum tracks page."""
    published_topics = Topic.objects.filter(is_published=True, is_deleted=False)
    tracks = Track.objects.filter(is_published=True, is_deleted=False).prefetch_related(
        Prefetch("topics", queryset=published_topics)
    )
    return render(
        request,
        "curriculum/tracks.html",
        {"tracks": tracks, "active_nav": "curriculum"},
    )


class TrackViewSet(viewsets.ModelViewSet):
    """Curriculum tracks endpoint."""

    queryset = Track.objects.filter(is_published=True, is_deleted=False).prefetch_related(
        Prefetch("topics", queryset=Topic.objects.filter(is_published=True, is_deleted=False))
    )
    serializer_class = TrackSerializer
    permission_classes = (IsAdminOrReadOnly,)


class TopicViewSet(viewsets.ModelViewSet):
    """Curriculum topics endpoint."""

    queryset = Topic.objects.filter(is_published=True, is_deleted=False).select_related("track")
    serializer_class = TopicSerializer
    permission_classes = (IsAdminOrReadOnly,)
