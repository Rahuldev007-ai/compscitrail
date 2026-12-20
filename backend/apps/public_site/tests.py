from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.curriculum.models import Topic, Track
from .models import Announcement

User = get_user_model()


class PublicWebsiteTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(
            username="staffuser", password="StaffPassword123!", is_staff=True
        )
        self.student = User.objects.create_user(
            username="studentuser", password="StudentPassword123!", is_staff=False
        )
        self.announcement = Announcement.objects.create(
            title="Welcome", summary="Week 1 starter", is_published=True
        )
        self.track = Track.objects.create(
            slug="cs-101", title="CS 101", description="Intro", order=1
        )
        self.topic = Topic.objects.create(
            track=self.track, slug="variables", title="Variables", order=1
        )

    def test_public_and_curriculum_pages_render(self):
        for path in ("/", "/login/", "/curriculum/"):
            res = self.client.get(path, HTTP_HOST="localhost")
            self.assertEqual(res.status_code, 200, path)
            self.assertContains(res, "CompSciTrail")

    def test_no_setup_or_health_endpoints(self):
        self.assertEqual(self.client.get("/api/setup/", HTTP_HOST="localhost").status_code, 404)
        self.assertEqual(self.client.get("/api/health/", HTTP_HOST="localhost").status_code, 404)

    def test_public_and_curriculum_api_permissions(self):
        self.assertEqual(
            self.client.get("/api/public/announcements/", HTTP_HOST="localhost").status_code, 200
        )
        self.assertEqual(
            self.client.get("/api/curriculum/tracks/", HTTP_HOST="localhost").status_code, 200
        )
        self.assertEqual(
            self.client.get("/api/curriculum/topics/", HTTP_HOST="localhost").status_code, 200
        )
        # Write denied for anonymous and non-staff
        res_anon = self.client.post(
            "/api/public/announcements/",
            {"title": "Blocked"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(res_anon.status_code, 401)

        self.client.force_authenticate(user=self.student)
        res_student = self.client.post(
            "/api/public/announcements/",
            {"title": "Blocked"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(res_student.status_code, 403)

        self.client.force_authenticate(user=self.staff)
        res_staff = self.client.post(
            "/api/public/announcements/",
            {"title": "Allowed", "summary": "By staff"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(res_staff.status_code, 201)

    def test_jwt_login_success_and_error(self):
        bad = self.client.post(
            "/api/auth/token/",
            {"username": "studentuser", "password": "wrong"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(bad.status_code, 401)

        ok = self.client.post(
            "/api/auth/token/",
            {"username": "studentuser", "password": "StudentPassword123!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertIn("access", ok.data)
        self.assertIn("refresh", ok.data)

        refreshed = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": ok.data["refresh"]},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(refreshed.status_code, 200)
        self.assertIn("access", refreshed.data)
