from django import forms


class DocumentUploadForm(forms.Form):
    file = forms.FileField(label="Documento (PDF o DOCX)")

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        name = (uploaded.name or "").lower()
        if not (name.endswith(".pdf") or name.endswith(".docx")):
            raise forms.ValidationError("Solo se permiten archivos PDF o DOCX.")
        if uploaded.size > 20 * 1024 * 1024:
            raise forms.ValidationError("El archivo supera el tamaño máximo de 20 MB.")
        return uploaded
