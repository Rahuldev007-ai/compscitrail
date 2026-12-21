from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from .models import ContactMessage, FAQ, Guide, Resource

User = get_user_model()


class PagesAppTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(
            username="pagesstaff", password="StaffPassword123!", is_staff=True
        )
        self.student = User.objects.create_user(
            username="pagesstudent", password="StudentPassword123!", is_staff=False
        )
        call_command("seed_pages")

    def test_seed_pages_counts(self):
        self.assertGreaterEqual(Guide.objects.count(), 6)
        self.assertGreaterEqual(Resource.objects.count(), 15)
        self.assertGreaterEqual(FAQ.objects.count(), 12)

    def test_all_new_pages_and_seo_render(self):
        guide = Guide.objects.first()
        routes = [
            "/about/",
            "/contact/",
            "/guides/",
            f"/guides/{guide.slug}/",
            "/resources/",
            "/roadmap/",
            "/faq/",
            "/plans/",
            "/announcements/",
            "/privacy/",
            "/terms/",
            "/search/?q=python",
            "/web-admin/content/",
            "/sitemap.xml",
            "/robots.txt",
        ]
        for path in routes:
            res = self.client.get(path, HTTP_HOST="localhost")
            self.assertEqual(res.status_code, 200, path)

    def test_contact_submission_and_staff_messages_api(self):
        res = self.client.post(
            "/api/pages/contact/",
            {
                "name": "Ada",
                "email": "ada@example.com",
                "subject": "general",
                "message": "Hello CompSciTrail!",
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(ContactMessage.objects.count(), 1)

        # Contact messages list requires staff
        self.assertEqual(
            self.client.get("/api/pages/contact-messages/", HTTP_HOST="localhost").status_code,
            401,
        )
        self.client.force_authenticate(user=self.student)
        self.assertEqual(
            self.client.get("/api/pages/contact-messages/", HTTP_HOST="localhost").status_code,
            403,
        )
        self.client.force_authenticate(user=self.staff)
        staff_res = self.client.get("/api/pages/contact-messages/", HTTP_HOST="localhost")
        self.assertEqual(staff_res.status_code, 200)
        self.assertEqual(staff_res.data["count"], 1)

    def test_guides_resources_faqs_api_permissions(self):
        for ep in ("/api/pages/guides/", "/api/pages/resources/", "/api/pages/faqs/"):
            res = self.client.get(ep, HTTP_HOST="localhost")
            self.assertEqual(res.status_code, 200, ep)
            self.assertIn("results", res.data)

        self.client.force_authenticate(user=self.student)
        self.assertEqual(
            self.client.post(
                "/api/pages/faqs/",
                {"question": "Q?", "answer": "A", "group": "learning"},
                format="json",
                HTTP_HOST="localhost",
            ).status_code,
            403,
        )

        self.client.force_authenticate(user=self.staff)
        self.assertEqual(
            self.client.post(
                "/api/pages/faqs/",
                {"question": "Staff Q?", "answer": "Staff A", "group": "learning"},
                format="json",
                HTTP_HOST="localhost",
            ).status_code,
            201,
        )
