import re

from django import forms
from django.db import transaction
from django.utils import timezone

from accounts.models import PatientProfile, Role, User

PROFILE_FIELDS = (
    "date_of_birth",
    "blood_group",
    "allergies",
    "emergency_contact_name",
    "emergency_contact_phone",
)


class ProfileForm(forms.ModelForm):
    class Meta:
        model = PatientProfile
        fields = PROFILE_FIELDS
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "allergies": forms.Textarea(attrs={"rows": 2}),
        }

    def clean_emergency_contact_name(self):
        name = self.cleaned_data.get("emergency_contact_name", "").strip()
        if any(character.isdigit() for character in name):
            raise forms.ValidationError("Enter a name, not a number.")
        return name

    def clean_emergency_contact_phone(self):
        phone = re.sub(r"[ -]", "", self.cleaned_data.get("emergency_contact_phone", ""))
        if phone and not re.fullmatch(r"(\+91)?[0-9]{10}", phone):
            raise forms.ValidationError("Enter a 10-digit phone number.")
        return phone

    def clean_date_of_birth(self):
        value = self.cleaned_data.get("date_of_birth")
        if value and value > timezone.localdate():
            raise forms.ValidationError("Date of birth cannot be in the future.")
        return value


class RegisterPatientForm(ProfileForm):
    """Used by hospital staff: creates the login account and the profile together."""

    username = forms.CharField(max_length=150, validators=[User.username_validator])
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)

    field_order = ("username", "first_name", "last_name", *PROFILE_FIELDS)

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    @transaction.atomic
    def save_with_password(self, password):
        data = self.cleaned_data
        user = User.objects.create_user(
            data["username"],
            password=password,
            role=Role.PATIENT,
            first_name=data["first_name"],
            last_name=data["last_name"],
        )
        profile = super().save(commit=False)
        profile.user = user
        profile.save()
        return profile
