from pathlib import Path

import pymupdf

from .exceptions import DocumentExtractionError, EmptyDocumentError


def extract_pdf_text(source: str | Path) -> str:
    path = Path(source)
    try:
        document = pymupdf.open(path)
    except Exception as exc:  # pragma: no cover - library-specific errors
        raise DocumentExtractionError(f"No se pudo abrir el PDF: {exc}") from exc

    try:
        pages: list[str] = []
        for page in document:
            page_text = page.get_text("text").strip()
            if page_text:
                pages.append(page_text)
        text = "\n\n".join(pages).strip()
    except Exception as exc:  # pragma: no cover - library-specific errors
        raise DocumentExtractionError(f"No se pudo extraer texto del PDF: {exc}") from exc
    finally:
        document.close()

    if not text:
        raise EmptyDocumentError(
            "El PDF no contiene texto extraíble. Puede ser un documento escaneado; el OCR se podrá incorporar después."
        )
    return text
