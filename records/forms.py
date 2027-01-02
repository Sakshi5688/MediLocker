from django import forms

MAX_BYTES = 2 * 1024 * 1024

# The first bytes of a file show its real type. The file name can lie.
SIGNATURES = {
    b"%PDF-": "application/pdf",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"\xff\xd8\xff": "image/jpeg",
}


class RecordForm(forms.Form):
    diagnosis = forms.CharField(max_length=200)
    notes = forms.CharField(max_length=4000, required=False, widget=forms.Textarea(attrs={"rows": 5}))
    report = forms.FileField(required=False, label="Report (PDF, PNG or JPG, up to 2 MB)")

    def clean_report(self):
        upload = self.cleaned_data.get("report")
        if not upload:
            return None
        if upload.size > MAX_BYTES:
            raise forms.ValidationError("The file is larger than 2 MB.")
        data = upload.read()
        for signature, file_type in SIGNATURES.items():
            if data.startswith(signature):
                return {"name": upload.name, "type": file_type, "data": data}
        raise forms.ValidationError("Only PDF, PNG or JPG files are allowed.")
