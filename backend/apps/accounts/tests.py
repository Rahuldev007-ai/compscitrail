from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

User = get_user_model()


class UserPanelTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="paneluser",
            email="panel@example.com",
            password="PanelPassword123!",
        )

    def test_panel_pages_render(self):
        for path in ("/panel/", "/panel/profile/"):
            res = self.client.get(path, HTTP_HOST="localhost")
            self.assertEqual(res.status_code, 200, path)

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
        self.assertEqual(updated.data["role"], "student")
