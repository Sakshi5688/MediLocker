from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render

from .forms import PatientSignupForm
from .models import Role

# (feature, URL name). None means a later step builds it.
FEATURES = {
    Role.PATIENT: [("My smart card", "my_card"), ("My medical records", "my_records"), ("Who can see my data", None)],
    Role.HOSPITAL: [("Register a patient", "register_patient"), ("Patients and smart cards", "patient_list"), ("Appointments", None)],
    Role.DOCTOR: [("Scan a card", "scan"), ("Add diagnosis", "add_record"), ("Write a prescription", None)],
    Role.PHARMACY: [("Check a prescription", None), ("Dispense medicine", None)],
    Role.INSURER: [("View claims", None), ("Verify claim records", None)],
    Role.ADMIN: [("Manage users", "admin:index"), ("Audit log", None), ("Analytics", None)],
}


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = PatientSignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("dashboard")
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def dashboard(request):
    """Send each user to the page for their own role."""
    return redirect("role_home", role=request.user.role)


@login_required
def role_home(request, role):
    """A user can open only the dashboard that matches their own role."""
    if role != request.user.role:
        raise PermissionDenied
    return render(request, "accounts/home.html", {"features": FEATURES[request.user.role]})
