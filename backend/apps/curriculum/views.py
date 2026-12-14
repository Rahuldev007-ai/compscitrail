from django.shortcuts import render
from rest_framework import viewsets

from apps.core.permissions import IsAdminOrReadOnly
from .models import Topic, Track
from .serializers import TopicSerializer, TrackSerializer


def curriculum_page_view(request):
    """Render the curriculum tracks page."""
    tracks = Track.objects.prefetch_related("topics").all()
    return render(
        request,
        "curriculum/tracks.html",
        {"tracks": tracks, "active_nav": "curriculum"},
    )


class TrackViewSet(viewsets.ModelViewSet):
    """Curriculum tracks endpoint."""

    queryset = Track.objects.prefetch_related("topics").all()
    serializer_class = TrackSerializer
    permission_classes = (IsAdminOrReadOnly,)


class TopicViewSet(viewsets.ModelViewSet):
    """Curriculum topics endpoint."""

    queryset = Topic.objects.select_related("track").all()
    serializer_class = TopicSerializer
    permission_classes = (IsAdminOrReadOnly,)
