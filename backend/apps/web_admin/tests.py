from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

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
        for path in ("/web-admin/", "/web-admin/users/"):
            res = self.client.get(path, HTTP_HOST="localhost")
            self.assertEqual(res.status_code, 200, path)

    def test_web_admin_api_requires_staff(self):
        for endpoint in ("/api/web-admin/overview/", "/api/web-admin/users/"):
            self.assertEqual(
                self.client.get(endpoint, HTTP_HOST="localhost").status_code, 401
            )

        self.client.force_authenticate(user=self.student)
        for endpoint in ("/api/web-admin/overview/", "/api/web-admin/users/"):
            self.assertEqual(
                self.client.get(endpoint, HTTP_HOST="localhost").status_code, 403
            )

        self.client.force_authenticate(user=self.staff)
        overview = self.client.get("/api/web-admin/overview/", HTTP_HOST="localhost")
        self.assertEqual(overview.status_code, 200)
        self.assertEqual(overview.data["users_count"], 2)

        users = self.client.get("/api/web-admin/users/", HTTP_HOST="localhost")
        self.assertEqual(users.status_code, 200)
        self.assertEqual(len(users.data["results"]), 2)
