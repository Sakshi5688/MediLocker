import secrets

from django.conf import settings
from django.db import models, transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import PatientProfile

QR_PREFIX = "MEDILOCKER:"


def new_token():
    """A long random value. It says nothing about the patient."""
    return secrets.token_urlsafe(24)


def new_card_number():
    return "ML-" + secrets.token_hex(4).upper()


class SmartCard(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        BLOCKED = "blocked", "Blocked"

    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name="cards")
    card_number = models.CharField(max_length=11, unique=True, default=new_card_number)
    token = models.CharField(max_length=64, unique=True, default=new_token)
    status = models.CharField(max_length=7, choices=Status.choices, default=Status.ACTIVE)
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    issued_at = models.DateTimeField(auto_now_add=True)
    blocked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-issued_at"]
        constraints = [
            # The database itself refuses a second active card for one patient.
            models.UniqueConstraint(
                fields=["patient"], condition=Q(status="active"), name="one_active_card_per_patient"
            )
        ]

    def __str__(self):
        return f"{self.card_number} ({self.status})"

    @property
    def qr_text(self):
        return QR_PREFIX + self.token

    def block(self):
        if self.status == self.Status.ACTIVE:
            self.status = self.Status.BLOCKED
            self.blocked_at = timezone.now()
            self.save(update_fields=["status", "blocked_at"])

    @classmethod
    @transaction.atomic
    def issue(cls, patient, issued_by):
        """Block any old card, then create a new one with a new token."""
        for card in cls.objects.filter(patient=patient, status=cls.Status.ACTIVE):
            card.block()
        return cls.objects.create(patient=patient, issued_by=issued_by)

    @classmethod
    def from_qr(cls, text):
        text = (text or "").strip()
        if not text.startswith(QR_PREFIX):
            return None
        return (
            cls.objects.select_related("patient__user")
            .filter(token=text.removeprefix(QR_PREFIX))
            .first()
        )
