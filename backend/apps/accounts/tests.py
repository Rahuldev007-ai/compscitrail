from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.test import TestCase
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APIClient

from apps.web_admin.models import ActivityLog, Notification

User = get_user_model()


class UserPanelTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="paneluser",
            email="panel@example.com",
            password="PanelPassword123!",
        )

    def test_panel_and_auth_pages_render(self):
        for path in (
            "/panel/",
            "/panel/profile/",
            "/register/",
            "/forgot-password/",
            "/welcome/",
        ):
            res = self.client.get(path, HTTP_HOST="localhost")
            self.assertEqual(res.status_code, 200, path)

        redir = self.client.get("/reset-password/abc/def/", HTTP_HOST="localhost")
        self.assertEqual(redir.status_code, 302)

    def test_account_me_requires_auth_and_updates_profile(self):
        unauth = self.client.get("/api/accounts/me/", HTTP_HOST="localhost")
        self.assertEqual(unauth.status_code, 401)

        self.client.force_authenticate(user=self.user)
        me = self.client.get("/api/accounts/me/", HTTP_HOST="localhost")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["username"], "paneluser")

        updated = self.client.patch(
            "/api/accounts/me/",
            {"display_name": "Panel User", "bio": "CS Learner", "role": "admin"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["display_name"], "Panel User")
        self.assertEqual(updated.data["role"], "learner")

    def test_register_success_forces_learner_and_logs_activity(self):
        res = self.client.post(
            "/api/auth/register/",
            {
                "username": "NewLearner",
                "email": "NEW@Example.com",
                "display_name": "New Learner",
                "password": "StrongPassword99!",
                "password2": "StrongPassword99!",
                "accept_terms": True,
                "role": "admin",
                "is_staff": True,
                "is_superuser": True,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(res.status_code, 201)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)
        self.assertEqual(res.data["user"]["role"], "learner")
        self.assertFalse(res.data["user"]["is_staff"])

        created = User.objects.get(username="NewLearner")
        self.assertEqual(created.email, "new@example.com")
        self.assertFalse(created.is_staff)
        self.assertFalse(created.is_superuser)
        self.assertEqual(created.profile.role, "learner")

        # Returned JWT works on /api/accounts/me/
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + res.data["access"])
        me_res = self.client.get("/api/accounts/me/", HTTP_HOST="localhost")
        self.assertEqual(me_res.status_code, 200)

        # Admin signal fired
        self.assertTrue(ActivityLog.objects.filter(action="user.signup", target_id=str(created.pk)).exists())
        self.assertTrue(Notification.objects.filter(kind="signup").exists())

    def test_register_validation_errors(self):
        # Duplicate username & email (case-insensitive)
        dup = self.client.post(
            "/api/auth/register/",
            {
                "username": "PANELUSER",
                "email": "PANEL@example.com",
                "password": "StrongPassword99!",
                "password2": "StrongPassword99!",
                "accept_terms": True,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(dup.status_code, 400)
        self.assertIn("username", dup.data)
        self.assertIn("email", dup.data)

        # Terms not accepted
        no_terms = self.client.post(
            "/api/auth/register/",
            {
                "username": "freshuser",
                "email": "fresh@example.com",
                "password": "StrongPassword99!",
                "password2": "StrongPassword99!",
                "accept_terms": False,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(no_terms.status_code, 400)
        self.assertIn("accept_terms", no_terms.data)

        # Mismatched passwords
        mismatch = self.client.post(
            "/api/auth/register/",
            {
                "username": "freshuser",
                "email": "fresh@example.com",
                "password": "StrongPassword99!",
                "password2": "DifferentPassword99!",
                "accept_terms": True,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(mismatch.status_code, 400)
        self.assertIn("password2", mismatch.data)

        # Weak password
        weak = self.client.post(
            "/api/auth/register/",
            {
                "username": "freshuser",
                "email": "fresh@example.com",
                "password": "123",
                "password2": "123",
                "accept_terms": True,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(weak.status_code, 400)

    def test_availability_checks(self):
        u_taken = self.client.get("/api/auth/check-username/?u=PANELUSER", HTTP_HOST="localhost")
        self.assertFalse(u_taken.data["available"])
        u_free = self.client.get("/api/auth/check-username/?u=unique99", HTTP_HOST="localhost")
        self.assertTrue(u_free.data["available"])

        e_taken = self.client.get("/api/auth/check-email/?e=PANEL@example.com", HTTP_HOST="localhost")
        self.assertFalse(e_taken.data["available"])

    def test_register_throttling(self):
        letters = ["alpha", "bravo", "charlie", "delta", "echo"]
        for name in letters:
            self.client.post(
                "/api/auth/register/",
                {
                    "username": f"throttle{name}",
                    "email": f"throttle{name}@example.com",
                    "password": "StrongPassword99!",
                    "password2": "StrongPassword99!",
                    "accept_terms": True,
                },
                format="json",
                HTTP_HOST="localhost",
            )
        sixth = self.client.post(
            "/api/auth/register/",
            {
                "username": "throttlefoxtrot",
                "email": "throttlefoxtrot@example.com",
                "password": "StrongPassword99!",
                "password2": "StrongPassword99!",
                "accept_terms": True,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(sixth.status_code, 429)

    def test_register_rejects_digits_in_name_and_username(self):
        res = self.client.post(
            "/api/auth/register/",
            {
                "display_name": "Ada 123",
                "username": "ada99",
                "email": "ada99@example.com",
                "password": "StrongPassword99!",
                "password2": "StrongPassword99!",
                "accept_terms": True,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn("display_name", res.data)
        self.assertIn("username", res.data)

    def test_change_password_and_delete(self):
        self.client.force_authenticate(user=self.user)
        cp = self.client.post(
            "/api/accounts/change-password/",
            {
                "current_password": "PanelPassword123!",
                "new_password": "FinalPassword99!",
                "new_password2": "FinalPassword99!",
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(cp.status_code, 200)

        del_res = self.client.post(
            "/api/accounts/delete-account/",
            {"password": "FinalPassword99!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(del_res.status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())


    def test_profile_extended_fields_and_completion(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.patch(
            "/api/accounts/me/",
            {
                "display_name": "Ada Lovelace",
                "headline": "Computing Pioneer",
                "city": "London",
                "country": "UK",
                "education_level": "bachelor",
                "skills": ["Python", "Algorithms"],
                "learning_goal": "Master graph algorithms",
                "github": "https://github.com/ada",
                "role": "admin",
                "is_staff": True,
            },
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["role"], "learner")
        self.assertFalse(res.data["is_staff"])
        self.assertGreater(res.data["profile_completion"], 50)
        self.assertTrue(ActivityLog.objects.filter(action="profile.updated").exists())

    def test_avatar_upload_validation_replace_and_delete(self):
        import os
        import shutil
        import tempfile
        from io import BytesIO
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        from PIL import Image

        tmp_media = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=tmp_media):
                # Unauthenticated -> 401
                self.assertEqual(
                    self.client.post("/api/accounts/me/avatar/", HTTP_HOST="localhost").status_code,
                    401,
                )

                self.client.force_authenticate(user=self.user)

                # Fake extension
                fake = SimpleUploadedFile("fake.jpg", b"not-an-image", content_type="image/jpeg")
                self.assertEqual(
                    self.client.post("/api/accounts/me/avatar/", {"avatar": fake}, format="multipart", HTTP_HOST="localhost").status_code,
                    400,
                )

                # Too small (< 200x200)
                small_buf = BytesIO()
                Image.new("RGB", (100, 100), color=(168, 134, 79)).save(small_buf, format="PNG")
                small_file = SimpleUploadedFile("small.png", small_buf.getvalue(), content_type="image/png")
                self.assertEqual(
                    self.client.post("/api/accounts/me/avatar/", {"avatar": small_file}, format="multipart", HTTP_HOST="localhost").status_code,
                    400,
                )

                # Valid 250x250 PNG -> resized to 512x512
                valid_buf = BytesIO()
                Image.new("RGB", (250, 250), color=(28, 27, 25)).save(valid_buf, format="PNG")
                valid_file = SimpleUploadedFile("avatar.png", valid_buf.getvalue(), content_type="image/png")
                res1 = self.client.post(
                    "/api/accounts/me/avatar/",
                    {"avatar": valid_file},
                    format="multipart",
                    HTTP_HOST="localhost",
                )
                self.assertEqual(res1.status_code, 200)
                self.user.profile.refresh_from_db()
                first_path = self.user.profile.avatar.path
                self.assertTrue(os.path.exists(first_path))
                with Image.open(first_path) as saved_img:
                    self.assertEqual(saved_img.size, (512, 512))

                # Replace deletes old file
                valid_buf2 = BytesIO()
                Image.new("RGB", (300, 300), color=(168, 134, 79)).save(valid_buf2, format="JPEG")
                valid_file2 = SimpleUploadedFile("avatar2.jpg", valid_buf2.getvalue(), content_type="image/jpeg")
                res2 = self.client.post(
                    "/api/accounts/me/avatar/",
                    {"avatar": valid_file2},
                    format="multipart",
                    HTTP_HOST="localhost",
                )
                self.assertEqual(res2.status_code, 200)
                self.assertFalse(os.path.exists(first_path))

                # Delete removes file
                del_res = self.client.delete("/api/accounts/me/avatar/", HTTP_HOST="localhost")
                self.assertEqual(del_res.status_code, 200)
                self.assertIsNone(del_res.data["avatar_url"])
        finally:
            shutil.rmtree(tmp_media, ignore_errors=True)

    def test_change_email_requires_password_and_uniqueness(self):
        User.objects.create_user(username="other", email="taken@example.com", password="OtherPassword123!")
        self.client.force_authenticate(user=self.user)

        wrong_pw = self.client.post(
            "/api/accounts/change-email/",
            {"new_email": "fresh2@example.com", "current_password": "wrong"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(wrong_pw.status_code, 400)

        taken = self.client.post(
            "/api/accounts/change-email/",
            {"new_email": "TAKEN@example.com", "current_password": "PanelPassword123!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(taken.status_code, 400)

        ok = self.client.post(
            "/api/accounts/change-email/",
            {"new_email": "NEWMAIL@example.com", "current_password": "PanelPassword123!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.data["email"], "newmail@example.com")


    def test_profile_pace_visibility_and_future_dob(self):
        self.client.force_authenticate(user=self.user)

        bad_dob = self.client.patch(
            "/api/accounts/me/",
            {"date_of_birth": "2099-01-01"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(bad_dob.status_code, 400)
        self.assertIn("date_of_birth", bad_dob.data)

        ok = self.client.patch(
            "/api/accounts/me/",
            {"learning_pace": "intensive", "profile_visibility": "private"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.data["learning_pace"], "intensive")
        self.assertEqual(ok.data["profile_visibility"], "private")
        self.assertFalse(ok.data["is_public_profile"])
