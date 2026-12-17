from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import DocumentUploadForm
from .models import Document
from .services.ingestion import ingest_document


def document_list(request):
    documents = Document.objects.all()
    context = {"documents": documents, "form": DocumentUploadForm()}
    if request.headers.get("HX-Request"):
        return render(request, "documents/partials/document_table.html", context)
    return render(request, "documents/list.html", context)


@require_http_methods(["GET", "POST"])
def document_upload(request):
    if request.method == "POST":
        form = DocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            document = ingest_document(uploaded_file=form.cleaned_data["file"])
            if document.status == Document.Status.COMPLETED:
                messages.success(request, f"Documento procesado: {document.original_name}")
            else:
                messages.error(request, f"No se pudo procesar el documento: {document.error_message}")
            if request.headers.get("HX-Request"):
                context = {"documents": Document.objects.all(), "form": DocumentUploadForm()}
                return render(request, "documents/partials/upload_result.html", context)
            return redirect("documents:detail", pk=document.pk)
    else:
        form = DocumentUploadForm()
    return render(request, "documents/upload.html", {"form": form})


def document_detail(request, pk: int):
    document = get_object_or_404(Document, pk=pk)
    latest_proposal = document.classification_proposals.order_by("-created_at").first()
    return render(request, "documents/detail.html", {"document": document, "latest_proposal": latest_proposal})
