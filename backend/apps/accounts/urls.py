from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import AccountMeView, UserProfileViewSet

router = DefaultRouter()
router.register("profiles", UserProfileViewSet, basename="user-profile")

urlpatterns = [
    path("me/", AccountMeView.as_view(), name="account-me"),
    path("", include(router.urls)),
]
