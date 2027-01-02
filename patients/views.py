import secrets

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from accounts.models import PatientProfile, Role
from accounts.permissions import role_required

from .forms import ProfileForm, RegisterPatientForm
from .models import SmartCard
from .qr import qr_data_uri
from .visits import end_visit, start_visit


def active_card(patient):
    return patient.cards.filter(status=SmartCard.Status.ACTIVE).first()


def age_of(date_of_birth):
    if not date_of_birth:
        return None
    today = timezone.localdate()
    had_birthday = (today.month, today.day) >= (date_of_birth.month, date_of_birth.day)
    return today.year - date_of_birth.year - (0 if had_birthday else 1)


# ---------- Hospital ----------


@role_required(Role.HOSPITAL)
def register_patient(request):
    form = RegisterPatientForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        password = secrets.token_urlsafe(9)
        profile = form.save_with_password(password)
        # Kept in the session only until the next page shows it once.
        request.session["new_password"] = [profile.pk, password]
        return redirect("patient_detail", pk=profile.pk)
    return render(request, "patients/register.html", {"form": form})


@role_required(Role.HOSPITAL)
def patient_list(request):
    query = request.GET.get("q", "").strip()
    patients = PatientProfile.objects.select_related("user").order_by("-pk")
    if query:
        patients = patients.filter(
            Q(user__username__icontains=query)
            | Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
            | Q(cards__card_number__iexact=query)
        ).distinct()
    return render(request, "patients/list.html", {"patients": patients[:50], "query": query})


@never_cache
@role_required(Role.HOSPITAL)
def patient_detail(request, pk):
    patient = get_object_or_404(PatientProfile.objects.select_related("user"), pk=pk)
    form = ProfileForm(request.POST or None, instance=patient)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Patient details saved.")
        return redirect("patient_detail", pk=pk)

    new_password = None
    stored = request.session.get("new_password")
    if stored and stored[0] == patient.pk:
        new_password = request.session.pop("new_password")[1]

    card = active_card(patient)
    return render(
        request,
        "patients/detail.html",
        {
            "patient": patient,
            "form": form,
            "card": card,
            "qr": qr_data_uri(card.qr_text) if card else None,
            "new_password": new_password,
        },
    )


@require_POST
@role_required(Role.HOSPITAL)
def issue_card(request, pk):
    patient = get_object_or_404(PatientProfile, pk=pk)
    card = SmartCard.issue(patient, request.user)
    messages.success(request, f"Card {card.card_number} issued. Any older card is now blocked.")
    return redirect("patient_detail", pk=pk)


@require_POST
@role_required(Role.HOSPITAL)
def block_card(request, pk):
    patient = get_object_or_404(PatientProfile, pk=pk)
    card = active_card(patient)
    if card:
        card.block()
        messages.success(request, f"Card {card.card_number} is blocked.")
    return redirect("patient_detail", pk=pk)


# ---------- Patient (always their own record, never an ID from the URL) ----------


@never_cache
@role_required(Role.PATIENT)
def my_card(request):
    patient, _ = PatientProfile.objects.get_or_create(user=request.user)
    card = active_card(patient)
    return render(
        request,
        "patients/my_card.html",
        {"patient": patient, "card": card, "qr": qr_data_uri(card.qr_text) if card else None},
    )


@require_POST
@role_required(Role.PATIENT)
def block_my_card(request):
    card = SmartCard.objects.filter(
        patient__user=request.user, status=SmartCard.Status.ACTIVE
    ).first()
    if card:
        card.block()
        messages.success(request, "Your card is blocked. Ask your hospital for a new one.")
    return redirect("my_card")


# ---------- Doctor ----------


@never_cache
@role_required(Role.DOCTOR)
def scan(request):
    context = {}
    if request.method == "POST":
        # Sent by POST so the token never appears in the address bar or server logs.
        end_visit(request)
        card = SmartCard.from_qr(request.POST.get("code"))
        if card is None:
            context["error"] = "This is not a MediLocker card."
        elif card.status != SmartCard.Status.ACTIVE:
            context["error"] = "This card is blocked. No patient details are shown."
        else:
            start_visit(request, card)
            context["patient"] = card.patient
            context["age"] = age_of(card.patient.date_of_birth)
            context["card"] = card
    return render(request, "patients/scan.html", context)
