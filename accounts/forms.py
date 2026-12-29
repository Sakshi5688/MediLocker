from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import PatientProfile, Role, User


class PatientSignupForm(UserCreationForm):
    """Public signup. It can only ever create patients."""

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = Role.PATIENT
        user.save()
        PatientProfile.objects.create(user=user)
        return user
