from datetime import timedelta
import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import PasswordResetOTP
from apps.web_admin.models import ActivityLog

User = get_user_model()


class OTPLoginAndResetTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="otplearner",
            email="OTP.Learner@Example.com",
            password="InitialPassword99!",
        )
        self.user.email = "otp.learner@example.com"
        self.user.save(update_fields=["email"])

    def _extract_code(self, email_body: str) -> str:
        match = re.search(r"\b(\d{6})\b", email_body)
        self.assertIsNotNone(match)
        return match.group(1)

    def test_otp_request_verify_confirm_full_flow(self):
        # Non-existing and existing return identical 200 shape
        r_missing = self.client.post(
            "/api/auth/password-reset/request/",
            {"identifier": "nobody@example.com"},
            format="json",
            HTTP_HOST="localhost",
        )
        r_real = self.client.post(
            "/api/auth/password-reset/request/",
            {"identifier": "OTP.Learner@Example.com"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(r_missing.status_code, 200)
        self.assertEqual(r_real.status_code, 200)
        self.assertEqual(r_missing.data["detail"], r_real.data["detail"])
        self.assertEqual(len(mail.outbox), 1)

        code = self._extract_code(mail.outbox[0].body)
        otp_obj = PasswordResetOTP.objects.get(user=self.user)
        self.assertNotEqual(otp_obj.code_hash, code)

        # Cooldown enforced (429 with Retry-After)
        cd = self.client.post(
            "/api/auth/password-reset/resend/",
            {"identifier": "OTP.Learner@Example.com"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(cd.status_code, 429)
        self.assertIn("Retry-After", cd.headers)

        # Verify correct code
        ver = self.client.post(
            "/api/auth/password-reset/verify/",
            {"identifier": "otplearner", "otp": code},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(ver.status_code, 200)
        token = ver.data["reset_token"]

        # Confirm mismatch rejected
        bad_conf = self.client.post(
            "/api/auth/password-reset/confirm/",
            {"reset_token": token, "new_password": "NewStrongPassword99!", "new_password2": "OtherPassword99!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(bad_conf.status_code, 400)

        # Confirm valid
        conf = self.client.post(
            "/api/auth/password-reset/confirm/",
            {"reset_token": token, "new_password": "NewStrongPassword99!", "new_password2": "NewStrongPassword99!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(conf.status_code, 200)
        self.assertTrue(ActivityLog.objects.filter(action="password.reset", actor=self.user).exists())
        self.assertEqual(len(mail.outbox), 2)  # confirmation email sent

        # Single-use reset_token cannot be reused
        reuse = self.client.post(
            "/api/auth/password-reset/confirm/",
            {"reset_token": token, "new_password": "AnotherPassword99!", "new_password2": "AnotherPassword99!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(reuse.status_code, 400)

        # Old password stops working, new password works
        old_login = self.client.post(
            "/api/auth/token/",
            {"username": "otplearner", "password": "InitialPassword99!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(old_login.status_code, 401)

        new_login = self.client.post(
            "/api/auth/token/",
            {"username": "OTP.Learner@Example.com", "password": "NewStrongPassword99!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(new_login.status_code, 200)
        self.assertIn("access", new_login.data)

    def test_otp_attempts_lock_and_expiry(self):
        self.client.post(
            "/api/auth/password-reset/request/",
            {"identifier": "otplearner"},
            format="json",
            HTTP_HOST="localhost",
        )
        for i in range(4):
            bad = self.client.post(
                "/api/auth/password-reset/verify/",
                {"identifier": "otplearner", "otp": "000000"},
                format="json",
                HTTP_HOST="localhost",
            )
            self.assertEqual(bad.status_code, 400)

        fifth = self.client.post(
            "/api/auth/password-reset/verify/",
            {"identifier": "otplearner", "otp": "000000"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(fifth.status_code, 429)

        # Expired code rejected
        otp_obj = PasswordResetOTP.objects.get(user=self.user)
        otp_obj.attempts = 0
        otp_obj.expires_at = timezone.now() - timedelta(minutes=1)
        otp_obj.save()
        code = self._extract_code(mail.outbox[0].body)
        exp = self.client.post(
            "/api/auth/password-reset/verify/",
            {"identifier": "otplearner", "otp": code},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(exp.status_code, 400)

    def test_login_with_username_email_inactive_and_lockout(self):
        # Username
        u_ok = self.client.post(
            "/api/auth/token/",
            {"username": "OTPLearner", "password": "InitialPassword99!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(u_ok.status_code, 200)

        # Email
        e_ok = self.client.post(
            "/api/auth/token/",
            {"username": "OTP.Learner@Example.com", "password": "InitialPassword99!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(e_ok.status_code, 200)

        # 5 wrong passwords -> 429 lockout
        for _ in range(5):
            r = self.client.post(
                "/api/auth/token/",
                {"username": "otplearner", "password": "WrongPassword!"},
                format="json",
                HTTP_HOST="localhost",
            )
            self.assertEqual(r.status_code, 401)
        locked = self.client.post(
            "/api/auth/token/",
            {"username": "otplearner", "password": "InitialPassword99!"},
            format="json",
            HTTP_HOST="localhost",
        )
        self.assertEqual(locked.status_code, 429)

        # Legacy reset link redirects to /forgot-password/
        redir = self.client.get("/reset-password/abc/def/", HTTP_HOST="localhost")
        self.assertEqual(redir.status_code, 302)
        self.assertEqual(redir.url, "/forgot-password/")
