from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from apps.web_admin.models import PageView

User = get_user_model()


class WebAdminTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(
            username="adminstaff", password="AdminPassword123!", is_staff=True
        )
        self.student = User.objects.create_user(
            username="regularuser", password="UserPassword123!", is_staff=False
        )

    def test_web_admin_pages_render(self):
        routes = (
            "/web-admin/",
            "/web-admin/analytics/",
            "/web-admin/users/",
            "/web-admin/curriculum/",
            "/web-admin/content/",
            "/web-admin/messages/",
            "/web-admin/settings/",
            "/web-admin/activity/",
        )
        for path in routes:
            res = self.client.get(path, HTTP_HOST="localhost")
            self.assertEqual(res.status_code, 200, path)

    def test_web_admin_api_requires_staff(self):
        endpoints = (
            "/api/web-admin/overview/",
            "/api/web-admin/users/",
            "/api/web-admin/stats/overview/",
            "/api/web-admin/stats/traffic/?range=7d",
            "/api/web-admin/stats/audience/",
            "/api/web-admin/stats/content/",
            "/api/web-admin/stats/learning/",
            "/api/web-admin/live/feed/",
            "/api/web-admin/settings/",
            "/api/web-admin/activity/",
            "/api/web-admin/notifications/",
        )
        for endpoint in endpoints:
            self.assertEqual(
                self.client.get(endpoint, HTTP_HOST="localhost").status_code, 401, endpoint
            )

        self.client.force_authenticate(user=self.student)
        for endpoint in endpoints:
            self.assertEqual(
                self.client.get(endpoint, HTTP_HOST="localhost").status_code, 403, endpoint
            )

        self.client.force_authenticate(user=self.staff)
        overview = self.client.get("/api/web-admin/overview/", HTTP_HOST="localhost")
        self.assertEqual(overview.status_code, 200)
        self.assertEqual(overview.data["users_count"], 2)

        stats = self.client.get("/api/web-admin/stats/overview/", HTTP_HOST="localhost")
        self.assertEqual(stats.status_code, 200)
        self.assertIn("kpis", stats.data)

    def test_middleware_tracks_public_and_skips_admin_api_bots(self):
        before = PageView.objects.count()
        self.client.get("/", HTTP_HOST="localhost", HTTP_USER_AGENT="Mozilla/5.0")
        self.assertEqual(PageView.objects.count(), before + 1)

        # Excluded: /api/, /web-admin/, bot UA
        self.client.get("/api/public/announcements/", HTTP_HOST="localhost")
        self.client.get("/web-admin/", HTTP_HOST="localhost")
        self.client.get("/", HTTP_HOST="localhost", HTTP_USER_AGENT="Googlebot/2.1")
        self.assertEqual(PageView.objects.count(), before + 1)

    def test_site_settings_reflect_on_public_home(self):
        self.client.force_authenticate(user=self.staff)
        res = self.client.patch(
            "/api/web-admin/settings/",
            {"settings": {"announcement_text": "Custom Luxury Banner 2026"}},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(res.status_code, 200)

        self.client.force_authenticate(user=None)
        home = self.client.get("/", HTTP_HOST="localhost")
        self.assertContains(home, "Custom Luxury Banner 2026")

    def test_seed_analytics_command(self):
        call_command("seed_analytics", days=5)
        self.assertGreater(PageView.objects.count(), 0)
