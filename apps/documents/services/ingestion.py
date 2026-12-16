from django.db import transaction

from apps.documents.models import Document

from .document_processor import process_document_file
from .exceptions import DocumentExtractionError


def ingest_document(*, uploaded_file) -> Document:
    document = Document.objects.create(
        original_name=uploaded_file.name,
        file=uploaded_file,
        mime_type=getattr(uploaded_file, "content_type", "") or "",
        file_size=getattr(uploaded_file, "size", 0) or 0,
        status=Document.Status.PROCESSING,
    )

    try:
        result = process_document_file(document.file.path, filename=document.original_name)
    except DocumentExtractionError as exc:
        document.status = Document.Status.FAILED
        document.error_message = str(exc)
        document.extracted_text = ""
        document.normalized_text = ""
        document.save(update_fields=["status", "error_message", "extracted_text", "normalized_text", "updated_at"])
        return document
    except Exception as exc:  # pragma: no cover - defensive
        document.status = Document.Status.FAILED
        document.error_message = f"Error inesperado durante la extracción: {exc}"
        document.save(update_fields=["status", "error_message", "updated_at"])
        return document

    document.extracted_text = result.extracted_text
    document.normalized_text = result.normalized_text
    document.status = Document.Status.COMPLETED
    document.error_message = ""
    document.save(
        update_fields=["extracted_text", "normalized_text", "status", "error_message", "updated_at"]
    )
    return document
