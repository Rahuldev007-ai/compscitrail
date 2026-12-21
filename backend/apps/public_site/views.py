from django.shortcuts import render
from rest_framework import viewsets

from apps.core.permissions import IsAdminOrReadOnly
from .models import Announcement
from .serializers import AnnouncementSerializer


def home_page_view(request):
    """Render the public website landing page."""
    announcements = Announcement.objects.filter(is_published=True, is_active=True, is_deleted=False)
    return render(
        request,
        "public_site/home.html",
        {"announcements": announcements, "active_nav": "home"},
    )


def login_page_view(request):
    """Render the JWT login page."""
    return render(request, "public_site/login.html", {"active_nav": "login"})


class AnnouncementViewSet(viewsets.ModelViewSet):
    """Public announcements endpoint."""

    queryset = Announcement.objects.filter(is_published=True, is_active=True, is_deleted=False)
    serializer_class = AnnouncementSerializer
    permission_classes = (IsAdminOrReadOnly,)
