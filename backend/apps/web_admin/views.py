from django.contrib.auth import get_user_model
from django.shortcuts import render
from rest_framework import permissions, response, views

from apps.curriculum.models import Topic, Track
from apps.public_site.models import Announcement

User = get_user_model()


def web_admin_dashboard_view(request):
    """Render the Web Admin dashboard reusing common UI components."""
    return render(request, "web_admin/dashboard.html", {"active_nav": "web_admin"})


def web_admin_users_view(request):
    """Render the Web Admin users list reusing common UI and JWT helpers."""
    return render(request, "web_admin/users.html", {"active_nav": "web_admin"})


class WebAdminOverviewView(views.APIView):
    """Staff-only overview counts for Web Admin."""

    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        return response.Response(
            {
                "users_count": User.objects.count(),
                "announcements_count": Announcement.objects.count(),
                "tracks_count": Track.objects.count(),
                "topics_count": Topic.objects.count(),
            }
        )


class WebAdminUsersView(views.APIView):
    """Staff-only user directory endpoint for Web Admin."""

    permission_classes = (permissions.IsAdminUser,)

    def get(self, request):
        users = User.objects.order_by("id").values(
            "id", "username", "email", "is_staff", "is_active"
        )
        return response.Response({"results": list(users)})
