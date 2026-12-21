from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.curriculum.models import Topic, Track
from apps.pages.models import FAQ, Guide, GuideCategory, Resource
from apps.public_site.models import Announcement

User = get_user_model()


class ContentAndCurriculumAdminTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(username="cstaff", password="StaffPassword123!", is_staff=True)
        self.student = User.objects.create_user(username="cstudent", password="StudentPassword123!", is_staff=False)
        self.cat = GuideCategory.objects.create(name="Algorithms", slug="algorithms")

    def test_permissions_on_content_and_curriculum_endpoints(self):
        endpoints = (
            "/api/web-admin/content/guides/",
            "/api/web-admin/content/resources/",
            "/api/web-admin/content/faqs/",
            "/api/web-admin/content/announcements/",
            "/api/web-admin/content/pages/",
            "/api/web-admin/curriculum/tracks/",
            "/api/web-admin/curriculum/topics/",
        )
        for ep in endpoints:
            self.assertEqual(self.client.get(ep, HTTP_HOST="localhost").status_code, 401, ep)

        self.client.force_authenticate(user=self.student)
        for ep in endpoints:
            self.assertEqual(self.client.get(ep, HTTP_HOST="localhost").status_code, 403, ep)

        self.client.force_authenticate(user=self.staff)
        for ep in endpoints:
            self.assertEqual(self.client.get(ep, HTTP_HOST="localhost").status_code, 200, ep)

    def test_guide_crud_validation_featured_schedule_conflict_restore_duplicate(self):
        self.client.force_authenticate(user=self.staff)
        long_body = "<h2>Intro</h2><p>" + ("Computing science fundamentals and algorithms. " * 4) + "</p><script>alert(1)</script>"

        # Invalid: scheduled in past
        past = (timezone.now() - timedelta(days=1)).isoformat()
        bad_sched = self.client.post(
            "/api/web-admin/content/guides/",
            {
                "title": "Past Guide Title",
                "slug": "past-guide-title",
                "category": self.cat.id,
                "excerpt": "A sufficiently long excerpt for validation.",
                "body": long_body,
                "status": "scheduled",
                "publish_at": past,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(bad_sched.status_code, 400)
        self.assertIn("publish_at", bad_sched.data)

        # Create featured guide 1 (XSS stripped)
        g1 = self.client.post(
            "/api/web-admin/content/guides/",
            {
                "title": "First Editorial Guide",
                "slug": "first-editorial-guide",
                "category": self.cat.id,
                "excerpt": "A sufficiently long excerpt for validation.",
                "body": long_body,
                "status": "published",
                "is_featured": True,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(g1.status_code, 201)
        self.assertNotIn("<script>", g1.data["body"])

        # Create featured guide 2 -> unfeatures guide 1
        g2 = self.client.post(
            "/api/web-admin/content/guides/",
            {
                "title": "Second Editorial Guide",
                "slug": "second-editorial-guide",
                "category": self.cat.id,
                "excerpt": "Another sufficiently long excerpt here.",
                "body": long_body,
                "status": "published",
                "is_featured": True,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(g2.status_code, 201)
        self.assertFalse(Guide.objects.get(pk=g1.data["id"]).is_featured)

        # 409 Conflict check
        upd = self.client.patch(
            f"/api/web-admin/content/guides/{g1.data['id']}/",
            {"title": "First Editorial Updated", "version": 1},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(upd.status_code, 200)
        conflict = self.client.patch(
            f"/api/web-admin/content/guides/{g1.data['id']}/",
            {"title": "Stale Update", "version": 1},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(conflict.status_code, 409)

        # Duplicate + Soft delete + Restore + Public visibility
        dup = self.client.post(f"/api/web-admin/content/guides/{g1.data['id']}/duplicate/", HTTP_HOST="localhost")
        self.assertEqual(dup.status_code, 201)

        self.client.delete(f"/api/web-admin/content/guides/{g1.data['id']}/", HTTP_HOST="localhost")
        self.assertEqual(self.client.get(f"/guides/{g1.data['slug']}/", HTTP_HOST="localhost").status_code, 404)

        self.client.post(f"/api/web-admin/content/guides/{g1.data['id']}/restore/", HTTP_HOST="localhost")
        self.assertEqual(self.client.get(f"/guides/{g1.data['slug']}/", HTTP_HOST="localhost").status_code, 200)

    def test_announcement_max_pinned_and_date_order(self):
        self.client.force_authenticate(user=self.staff)
        now = timezone.now()
        bad_dates = self.client.post(
            "/api/web-admin/content/announcements/",
            {
                "title": "Bad Dates Announcement",
                "summary": "Summary long enough for validation.",
                "starts_at": (now + timedelta(days=2)).isoformat(),
                "ends_at": (now + timedelta(days=1)).isoformat(),
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(bad_dates.status_code, 400)
        self.assertIn("ends_at", bad_dates.data)

        for i in range(3):
            res = self.client.post(
                "/api/web-admin/content/announcements/",
                {"title": f"Pinned Note {i}", "summary": "Summary long enough for validation.", "is_pinned": True},
                format="json",
                HTTP_HOST="localhost",
            )
            self.assertEqual(res.status_code, 201)

        fourth = self.client.post(
            "/api/web-admin/content/announcements/",
            {"title": "Pinned Note 4", "summary": "Summary long enough for validation.", "is_pinned": True},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(fourth.status_code, 400)
        self.assertIn("is_pinned", fourth.data)

    def test_faq_reorder_and_bulk(self):
        self.client.force_authenticate(user=self.staff)
        f1 = FAQ.objects.create(question="Question number one?", answer="Answer number one is long enough.", group="learning", order=1)
        f2 = FAQ.objects.create(question="Question number two?", answer="Answer number two is long enough.", group="learning", order=2)

        reord = self.client.post(
            "/api/web-admin/content/faqs/reorder/",
            {"ids": [f2.id, f1.id]},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(reord.status_code, 200)
        f1.refresh_from_db()
        f2.refresh_from_db()
        self.assertEqual(f2.order, 1)
        self.assertEqual(f1.order, 2)

        bulk = self.client.post(
            "/api/web-admin/content/faqs/bulk/",
            {"ids": [f1.id], "action": "unpublish"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(bulk.status_code, 200)
        f1.refresh_from_db()
        self.assertFalse(f1.is_published)

    def test_curriculum_publish_rule_circular_prereq_and_import(self):
        self.client.force_authenticate(user=self.staff)
        # Cannot publish track with 0 published topics
        bad_tr = self.client.post(
            "/api/web-admin/curriculum/tracks/",
            {
                "title": "Empty Track",
                "slug": "empty-track",
                "description": "Description with enough characters.",
                "is_published": True,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(bad_tr.status_code, 400)
        self.assertIn("is_published", bad_tr.data)

        tr = self.client.post(
            "/api/web-admin/curriculum/tracks/",
            {
                "title": "Algorithms Track",
                "slug": "algorithms-track",
                "description": "Description with enough characters.",
                "is_published": False,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(tr.status_code, 201)
        tid = tr.data["id"]

        t1 = self.client.post(
            "/api/web-admin/curriculum/topics/",
            {"track": tid, "title": "Topic One", "slug": "topic-one", "summary": "Summary for topic one.", "is_published": True},
            format="json",
            HTTP_HOST="localhost",
        ).data
        t2 = self.client.post(
            "/api/web-admin/curriculum/topics/",
            {"track": tid, "title": "Topic Two", "slug": "topic-two", "summary": "Summary for topic two.", "prerequisites": [t1["id"]], "is_published": True},
            format="json",
            HTTP_HOST="localhost",
        ).data

        # Circular prerequisite blocked (t1 -> t2 when t2 -> t1)
        circ = self.client.patch(
            f"/api/web-admin/curriculum/topics/{t1['id']}/",
            {"prerequisites": [t2["id"]]},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(circ.status_code, 400)
        self.assertIn("prerequisites", circ.data)

        # Now track can be published
        pub = self.client.patch(
            f"/api/web-admin/curriculum/tracks/{tid}/",
            {"is_published": True},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(pub.status_code, 200)

        # CSV Import
        csv_text = "track_slug,title,slug,summary,difficulty,duration_minutes,is_published\nalgorithms-track,Topic Three,topic-three,Summary for topic three.,3,25,true\n"
        imp = self.client.post(
            "/api/web-admin/curriculum/topics/import_csv/",
            {"csv_text": csv_text, "commit": True},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(imp.status_code, 200)
        self.assertEqual(imp.data["imported"], 1)
