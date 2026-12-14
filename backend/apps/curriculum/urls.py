from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import TopicViewSet, TrackViewSet

router = DefaultRouter()
router.register("tracks", TrackViewSet, basename="track")
router.register("topics", TopicViewSet, basename="topic")

urlpatterns = [
    path("", include(router.urls)),
]
