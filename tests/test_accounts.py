from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import PatientProfile, Role, User

PASSWORD = "Str0ng-Test-Pass!"


def make_user(role, username=None):
    return User.objects.create_user(username or f"u_{role}", password=PASSWORD, role=role)


class SignupTests(TestCase):
    def test_signup_creates_a_patient_with_a_profile(self):
        response = self.client.post(
            reverse("signup"),
            {"username": "asha", "password1": PASSWORD, "password2": PASSWORD},
        )
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        user = User.objects.get(username="asha")
        self.assertEqual(user.role, Role.PATIENT)
        self.assertTrue(PatientProfile.objects.filter(user=user).exists())

    def test_signup_cannot_choose_a_role_or_become_staff(self):
        self.client.post(
            reverse("signup"),
            {"username": "sneaky", "password1": PASSWORD, "password2": PASSWORD,
             "role": "admin", "is_staff": "on", "is_superuser": "on"},
        )
        user = User.objects.get(username="sneaky")
        self.assertEqual(user.role, Role.PATIENT)
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_password_is_stored_as_an_argon2_hash(self):
        user = make_user(Role.PATIENT)
        self.assertTrue(user.password.startswith("argon2"))


class AccessTests(TestCase):
    def test_anonymous_user_is_sent_to_login(self):
        response = self.client.get(reverse("role_home", args=[Role.DOCTOR]))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_each_role_can_open_only_its_own_dashboard(self):
        for role in Role:
            self.client.force_login(make_user(role.value))
            for target in Role:
                response = self.client.get(reverse("role_home", args=[target.value]))
                expected = 200 if target == role else 403
                self.assertEqual(response.status_code, expected, f"{role} -> {target}")

    def test_login_and_logout(self):
        make_user(Role.DOCTOR, "drk")
        response = self.client.post(reverse("login"), {"username": "drk", "password": PASSWORD})
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_superuser_gets_the_admin_role(self):
        user = User.objects.create_superuser("boss", "b@example.com", PASSWORD)
        self.assertEqual(user.role, Role.ADMIN)


class SeedDemoTests(TestCase):
    def test_demo_admin_can_open_the_django_admin(self):
        with self.settings(DEBUG=True):
            call_command("seed_demo", stdout=StringIO())
        self.client.force_login(User.objects.get(username="demo_admin"))
        self.assertEqual(self.client.get("/admin/").status_code, 200)
