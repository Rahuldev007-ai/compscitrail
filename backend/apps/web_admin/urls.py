from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .content_views import (
    AdminContentAnnouncementViewSet,
    AdminCurriculumTopicViewSet,
    AdminCurriculumTrackViewSet,
    AdminFAQViewSet,
    AdminGuideViewSet,
    AdminPagesSettingsView,
    AdminResourceViewSet,
)
from .views import (
    ActivityLogViewSet,
    AdminAnnouncementViewSet,
    AdminContactMessageViewSet,
    AdminTopicViewSet,
    AdminTrackViewSet,
    LiveFeedView,
    NotificationViewSet,
    SiteSettingAdminView,
    StatsAudienceView,
    StatsContentView,
    StatsLearningView,
    StatsOverviewView,
    StatsTrafficView,
    WebAdminOverviewView,
    WebAdminUsersView,
)

router = DefaultRouter()
router.register("users", WebAdminUsersView, basename="web-admin-users")
router.register("notifications", NotificationViewSet, basename="web-admin-notifications")
router.register("activity", ActivityLogViewSet, basename="web-admin-activity")
router.register("tracks", AdminTrackViewSet, basename="web-admin-tracks")
router.register("topics", AdminTopicViewSet, basename="web-admin-topics")
router.register("announcements", AdminAnnouncementViewSet, basename="web-admin-announcements")
router.register("messages", AdminContactMessageViewSet, basename="web-admin-messages")
# Dedicated Content & Curriculum Manager endpoints
router.register("content/guides", AdminGuideViewSet, basename="web-admin-content-guides")
router.register("content/resources", AdminResourceViewSet, basename="web-admin-content-resources")
router.register("content/faqs", AdminFAQViewSet, basename="web-admin-content-faqs")
router.register("content/announcements", AdminContentAnnouncementViewSet, basename="web-admin-content-announcements")
router.register("curriculum/tracks", AdminCurriculumTrackViewSet, basename="web-admin-curriculum-tracks")
router.register("curriculum/topics", AdminCurriculumTopicViewSet, basename="web-admin-curriculum-topics")

urlpatterns = [
    path("overview/", WebAdminOverviewView.as_view(), name="web-admin-overview"),
    path("stats/overview/", StatsOverviewView.as_view(), name="web-admin-stats-overview"),
    path("stats/traffic/", StatsTrafficView.as_view(), name="web-admin-stats-traffic"),
    path("stats/audience/", StatsAudienceView.as_view(), name="web-admin-stats-audience"),
    path("stats/content/", StatsContentView.as_view(), name="web-admin-stats-content"),
    path("stats/learning/", StatsLearningView.as_view(), name="web-admin-stats-learning"),
    path("live/feed/", LiveFeedView.as_view(), name="web-admin-live-feed"),
    path("settings/", SiteSettingAdminView.as_view(), name="web-admin-settings"),
    path("content/pages/", AdminPagesSettingsView.as_view(), name="web-admin-content-pages"),
    path("", include(router.urls)),
]
