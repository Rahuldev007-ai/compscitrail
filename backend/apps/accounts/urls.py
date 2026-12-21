from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AccountMeView,
    AvatarUploadView,
    ChangeEmailView,
    ChangePasswordView,
    DeleteAccountView,
    UserProfileViewSet,
)

router = DefaultRouter()
router.register("profiles", UserProfileViewSet, basename="user-profile")

urlpatterns = [
    path("me/", AccountMeView.as_view(), name="account-me"),
    path("me/avatar/", AvatarUploadView.as_view(), name="account-avatar"),
    path("change-email/", ChangeEmailView.as_view(), name="account-change-email"),
    path("change-password/", ChangePasswordView.as_view(), name="account-change-password"),
    path("delete-account/", DeleteAccountView.as_view(), name="account-delete"),
    path("", include(router.urls)),
]
