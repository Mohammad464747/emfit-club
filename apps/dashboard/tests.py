from django.contrib.auth import get_user_model
from django.test import TestCase


class DashboardTests(TestCase):
    def test_removed_dashboard_returns_not_found(self):
        User = get_user_model()
        User.objects.create_user(username="manager", password="pass", role="manager")
        self.client.login(username="manager", password="pass")
        self.assertEqual(self.client.get("/en/dashboard/").status_code, 404)
