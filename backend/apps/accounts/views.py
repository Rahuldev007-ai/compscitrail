from django.shortcuts import render
from rest_framework import permissions, response, views, viewsets

from .models import UserProfile
from .serializers import UserProfileSerializer


def panel_dashboard_view(request):
    """Render the User Panel dashboard reusing common UI components."""
    return render(request, "panel/dashboard.html", {"active_nav": "panel"})


def panel_profile_view(request):
    """Render the User Panel profile page reusing common UI and JWT helpers."""
    return render(request, "panel/profile.html", {"active_nav": "panel"})


class AccountMeView(views.APIView):
    """Return or update the authenticated user's profile."""

    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile)
        return response.Response(serializer.data)

    def patch(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return response.Response(serializer.data)


class UserProfileViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only viewset for User Panel profiles."""

    queryset = UserProfile.objects.select_related("user").all()
    serializer_class = UserProfileSerializer
    permission_classes = (permissions.IsAuthenticated,)
