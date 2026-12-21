from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ContactMessageAdminViewSet,
    ContactMessageCreateView,
    FAQViewSet,
    GuideCategoryViewSet,
    GuideViewSet,
    PublicTrackBeaconView,
    ResourceViewSet,
)

router = DefaultRouter()
router.register("guide-categories", GuideCategoryViewSet, basename="guide-category")
router.register("guides", GuideViewSet, basename="guide")
router.register("resources", ResourceViewSet, basename="resource")
router.register("faqs", FAQViewSet, basename="faq")
router.register("contact-messages", ContactMessageAdminViewSet, basename="contact-message")

urlpatterns = [
    path("contact/", ContactMessageCreateView.as_view(), name="api-contact-create"),
    path("track/", PublicTrackBeaconView.as_view(), name="api-public-track"),
    path("", include(router.urls)),
]
