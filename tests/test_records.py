import base64

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import PatientProfile, Role, User
from patients.forms import ProfileForm
from patients.models import SmartCard
from records.models import MedicalRecord

PASSWORD = "Str0ng-Test-Pass!"
TEST_KEY = base64.b64encode(b"k" * 32).decode()
PDF = b"%PDF-1.4 made-up report"


def make_user(role, username):
    return User.objects.create_user(username, password=PASSWORD, role=role)


@override_settings(RECORD_KEY=TEST_KEY)
class RecordTests(TestCase):
    def setUp(self):
        self.doctor = make_user(Role.DOCTOR, "doc")
        self.asha = make_user(Role.PATIENT, "asha")
        self.profile = PatientProfile.objects.create(user=self.asha)
        self.card = SmartCard.issue(self.profile, None)

    def scan(self, card=None):
        self.client.force_login(self.doctor)
        self.client.post(reverse("scan"), {"code": (card or self.card).qr_text})

    def add(self, **extra):
        data = {"patient": self.profile.pk, "diagnosis": "Viral fever", "notes": "Rest and fluids"}
        return self.client.post(reverse("add_record"), {**data, **extra})

    def test_database_holds_only_encrypted_bytes(self):
        self.scan()
        self.add(report=SimpleUploadedFile("blood.pdf", PDF))
        record = MedicalRecord.objects.get()
        stored = bytes(record.content) + bytes(record.attachment)
        for secret in (b"Viral", b"fluids", b"blood.pdf", b"made-up"):
            self.assertNotIn(secret, stored)
        self.assertEqual(record.data["diagnosis"], "Viral fever")
        self.assertEqual(record.read_attachment(), PDF)

    def test_tampering_is_detected(self):
        self.scan()
        self.add()
        record = MedicalRecord.objects.get()
        changed = bytearray(record.content)
        changed[-1] ^= 1
        record.content = bytes(changed)
        self.assertIsNone(record.data)

    def test_record_cannot_be_moved_to_another_patient(self):
        self.scan()
        self.add()
        record = MedicalRecord.objects.get()
        record.patient = PatientProfile.objects.create(user=make_user(Role.PATIENT, "meena"))
        self.assertIsNone(record.data)

    def test_doctor_must_scan_first(self):
        self.client.force_login(self.doctor)
        response = self.add()
        self.assertRedirects(response, reverse("scan"), fetch_redirect_response=False)
        self.assertFalse(MedicalRecord.objects.exists())

    def test_blocking_the_card_ends_the_visit(self):
        self.scan()
        self.card.block()
        self.add()
        self.assertFalse(MedicalRecord.objects.exists())

    def test_old_form_cannot_save_to_the_next_patient(self):
        other = PatientProfile.objects.create(user=make_user(Role.PATIENT, "meena"))
        self.scan(SmartCard.issue(other, None))
        self.add()  # form still carries asha's id
        self.assertFalse(MedicalRecord.objects.exists())

    def test_fake_pdf_is_rejected(self):
        self.scan()
        response = self.add(report=SimpleUploadedFile("virus.pdf", b"<script>alert(1)</script>"))
        self.assertContains(response, "Only PDF, PNG or JPG")
        self.assertFalse(MedicalRecord.objects.exists())

    def test_only_the_owner_can_read_and_download(self):
        self.scan()
        self.add(report=SimpleUploadedFile("blood.pdf", PDF))
        url = reverse("download_report", args=[MedicalRecord.objects.get().pk])

        self.client.force_login(self.asha)
        self.assertContains(self.client.get(reverse("my_records")), "Viral fever")
        self.assertEqual(self.client.get(url).content, PDF)

        self.client.force_login(make_user(Role.PATIENT, "stranger"))
        self.assertNotContains(self.client.get(reverse("my_records")), "Viral fever")
        self.assertEqual(self.client.get(url).status_code, 404)

        # Another doctor, even after a scan, does not see this doctor's entry yet.
        self.client.force_login(make_user(Role.DOCTOR, "doc2"))
        self.client.post(reverse("scan"), {"code": self.card.qr_text})
        self.assertNotContains(self.client.get(reverse("add_record")), "Viral fever")
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_emergency_contact_checks(self):
        bad = ProfileForm({"emergency_contact_name": "123456789", "emergency_contact_phone": "12"})
        self.assertFalse(bad.is_valid())
        self.assertEqual(set(bad.errors), {"emergency_contact_name", "emergency_contact_phone"})
        good = ProfileForm({"emergency_contact_name": "Mother", "emergency_contact_phone": "90000 00000"})
        self.assertTrue(good.is_valid(), good.errors)
