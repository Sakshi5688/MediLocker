from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from accounts.models import PatientProfile, Role, User
from patients.models import SmartCard

PASSWORD = "Str0ng-Test-Pass!"


def make_user(role, username):
    return User.objects.create_user(username, password=PASSWORD, role=role)


class CardTests(TestCase):
    def setUp(self):
        self.hospital = make_user(Role.HOSPITAL, "hosp")
        self.doctor = make_user(Role.DOCTOR, "doc")
        self.asha = make_user(Role.PATIENT, "asha")
        self.profile = PatientProfile.objects.create(
            user=self.asha, blood_group="O+", allergies="Penicillin"
        )

    def scan(self, code):
        self.client.force_login(self.doctor)
        return self.client.post(reverse("scan"), {"code": code})

    def test_hospital_registers_a_patient_and_sees_the_password_once(self):
        self.client.force_login(self.hospital)
        response = self.client.post(
            reverse("register_patient"),
            {"username": "ravi", "first_name": "Ravi", "last_name": "K", "blood_group": "A+"},
        )
        profile = PatientProfile.objects.get(user__username="ravi")
        url = reverse("patient_detail", args=[profile.pk])
        self.assertRedirects(response, url, fetch_redirect_response=False)
        password = self.client.get(url).context["new_password"]
        self.assertTrue(User.objects.get(username="ravi").check_password(password))
        self.assertIsNone(self.client.get(url).context["new_password"])

    def test_qr_text_holds_no_personal_data(self):
        card = SmartCard.issue(self.profile, self.hospital)
        self.assertEqual(card.qr_text, "MEDILOCKER:" + card.token)
        for secret in ("asha", "O+", "Penicillin"):
            self.assertNotIn(secret, card.qr_text)

    def test_reissue_blocks_the_old_card(self):
        old = SmartCard.issue(self.profile, self.hospital)
        new = SmartCard.issue(self.profile, self.hospital)
        old.refresh_from_db()
        self.assertEqual(old.status, SmartCard.Status.BLOCKED)
        self.assertNotEqual(old.token, new.token)
        self.assertNotContains(self.scan(old.qr_text), "Penicillin")
        self.assertContains(self.scan(new.qr_text), "Penicillin")

    def test_database_refuses_two_active_cards(self):
        SmartCard.issue(self.profile, self.hospital)
        with self.assertRaises(IntegrityError), transaction.atomic():
            SmartCard.objects.create(patient=self.profile)

    def test_unknown_code_shows_nothing(self):
        for code in ("", "hello", "MEDILOCKER:wrong"):
            self.assertContains(self.scan(code), "not a MediLocker card")

    def test_only_a_doctor_can_scan(self):
        card = SmartCard.issue(self.profile, self.hospital)
        for user in (self.asha, self.hospital):
            self.client.force_login(user)
            response = self.client.post(reverse("scan"), {"code": card.qr_text})
            self.assertEqual(response.status_code, 403)

    def test_patient_cannot_use_hospital_pages(self):
        self.client.force_login(self.asha)
        self.assertEqual(self.client.get(reverse("patient_list")).status_code, 403)
        url = reverse("patient_detail", args=[self.profile.pk])
        self.assertEqual(self.client.get(url).status_code, 403)
        url = reverse("issue_card", args=[self.profile.pk])
        self.assertEqual(self.client.post(url).status_code, 403)

    def test_patient_blocks_only_their_own_card(self):
        mine = SmartCard.issue(self.profile, self.hospital)
        other = PatientProfile.objects.create(user=make_user(Role.PATIENT, "meena"))
        theirs = SmartCard.issue(other, self.hospital)
        self.client.force_login(self.asha)
        self.client.post(reverse("block_my_card"))
        mine.refresh_from_db()
        theirs.refresh_from_db()
        self.assertEqual(mine.status, SmartCard.Status.BLOCKED)
        self.assertEqual(theirs.status, SmartCard.Status.ACTIVE)

    def test_blocking_needs_a_post_request(self):
        SmartCard.issue(self.profile, self.hospital)
        self.client.force_login(self.asha)
        self.assertEqual(self.client.get(reverse("block_my_card")).status_code, 405)

    def test_card_pages_load(self):
        SmartCard.issue(self.profile, self.hospital)
        self.client.force_login(self.asha)
        self.assertContains(self.client.get(reverse("my_card")), "data:image/svg+xml")
        self.client.force_login(self.hospital)
        self.assertContains(self.client.get(reverse("patient_list") + "?q=asha"), "asha")
