import json

from cryptography.exceptions import InvalidTag
from django.conf import settings
from django.db import models

from accounts.models import PatientProfile

from .crypto import decrypt, encrypt


class MedicalRecord(models.Model):
    patient = models.ForeignKey(PatientProfile, on_delete=models.PROTECT, related_name="records")
    doctor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    # Only encrypted bytes are stored for anything medical.
    content = models.BinaryField()
    attachment = models.BinaryField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def _context(self, part):
        # Ties the encrypted bytes to this patient and doctor, so they
        # cannot be copied into someone else's record.
        return f"{part}:{self.patient_id}:{self.doctor_id}"

    def set_content(self, diagnosis, notes, file_name="", file_type=""):
        data = {"diagnosis": diagnosis, "notes": notes, "file_name": file_name, "file_type": file_type}
        self.content = encrypt(json.dumps(data).encode(), self._context("content"))

    def set_attachment(self, data):
        self.attachment = encrypt(data, self._context("attachment"))

    def read_attachment(self):
        return decrypt(self.attachment, self._context("attachment"))

    @property
    def data(self):
        """Decrypted content, or None if it was changed or the key is wrong."""
        try:
            return json.loads(decrypt(self.content, self._context("content")))
        except InvalidTag:
            return None
