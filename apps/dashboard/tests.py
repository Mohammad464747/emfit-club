from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class DashboardTests(TestCase):
    def test_dashboard_requires_internal_role(self):
        User = get_user_model()
        User.objects.create_user(username="manager", password="pass", role="manager")
        self.client.login(username="manager", password="pass")
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
