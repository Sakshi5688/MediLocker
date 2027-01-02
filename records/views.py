from cryptography.exceptions import InvalidTag
from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import content_disposition_header
from django.views.decorators.cache import never_cache

from accounts.models import Role
from accounts.permissions import role_required
from patients.visits import visit_patient

from .forms import RecordForm
from .models import MedicalRecord


@never_cache
@role_required(Role.DOCTOR)
def add_record(request):
    # The patient comes from the scanned card, never from the address bar.
    patient = visit_patient(request)
    if patient is None:
        messages.info(request, "Scan the patient's card first.")
        return redirect("scan")

    form = RecordForm(request.POST or None, request.FILES or None)
    # The hidden field stops a form left open from saving to a later patient.
    same_patient = request.POST.get("patient") == str(patient.pk)
    if request.method == "POST" and not same_patient:
        messages.info(request, "The patient changed. Nothing was saved.")
        return redirect("add_record")
    if request.method == "POST" and form.is_valid():
        report = form.cleaned_data["report"]
        record = MedicalRecord(patient=patient, doctor=request.user)
        record.set_content(
            form.cleaned_data["diagnosis"],
            form.cleaned_data["notes"],
            report["name"] if report else "",
            report["type"] if report else "",
        )
        if report:
            record.set_attachment(report["data"])
        record.save()
        messages.success(request, "Record saved and encrypted.")
        return redirect("add_record")

    # Until patient consent arrives (step 4), a doctor sees only their own entries.
    records = patient.records.filter(doctor=request.user)
    return render(
        request, "records/add.html", {"patient": patient, "form": form, "records": records}
    )


@never_cache
@role_required(Role.PATIENT)
def my_records(request):
    records = MedicalRecord.objects.filter(patient__user=request.user).select_related("doctor")
    return render(request, "records/mine.html", {"records": records})


@never_cache
@role_required(Role.PATIENT, Role.DOCTOR)
def download(request, pk):
    if request.user.role == Role.PATIENT:
        allowed = MedicalRecord.objects.filter(patient__user=request.user)
    else:
        patient = visit_patient(request)
        allowed = MedicalRecord.objects.filter(patient=patient, doctor=request.user)
    # Anything outside the allowed set looks like it does not exist.
    record = get_object_or_404(allowed, pk=pk, attachment__isnull=False)
    info = record.data
    if info is None:
        raise Http404
    try:
        data = record.read_attachment()
    except InvalidTag:
        raise Http404
    response = HttpResponse(data, content_type=info["file_type"])
    response["Content-Disposition"] = content_disposition_header(True, info["file_name"])
    return response
