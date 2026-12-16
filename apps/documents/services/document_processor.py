from dataclasses import dataclass
from pathlib import Path

from .docx_extractor import extract_docx_text
from .exceptions import UnsupportedDocumentError
from .normalizer import normalize_text
from .pdf_extractor import extract_pdf_text


@dataclass(slots=True)
class DocumentExtractionResult:
    extracted_text: str
    normalized_text: str


def extract_document_text(source: str | Path, filename: str | None = None) -> str:
    path = Path(source)
    name = (filename or path.name).lower()
    if name.endswith(".pdf"):
        return extract_pdf_text(path)
    if name.endswith(".docx"):
        return extract_docx_text(path)
    raise UnsupportedDocumentError("Formato no soportado. Solo se permiten archivos PDF o DOCX.")


def process_document_file(source: str | Path, filename: str | None = None) -> DocumentExtractionResult:
    extracted = extract_document_text(source, filename=filename)
    normalized = normalize_text(extracted)
    return DocumentExtractionResult(extracted_text=extracted, normalized_text=normalized)
