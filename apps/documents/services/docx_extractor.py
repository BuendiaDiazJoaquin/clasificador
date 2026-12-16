from pathlib import Path

from docx import Document as DocxDocument
from docx.table import Table
from docx.text.paragraph import Paragraph

from .exceptions import DocumentExtractionError, EmptyDocumentError


def _table_to_markdown(table: Table) -> str:
    rows = []
    for row in table.rows:
        cells = [" ".join(cell.text.split()) for cell in row.cells]
        if any(cells):
            rows.append(cells)
    if not rows:
        return ""

    header = rows[0]
    width = len(header)
    separator = ["---"] * width
    body = rows[1:] if len(rows) > 1 else []
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(separator) + " |",
    ]
    for row in body:
        padded = (row + [""] * width)[:width]
        lines.append("| " + " | ".join(padded) + " |")
    return "\n".join(lines)


def _iter_block_items(document: DocxDocument):
    body = document.element.body
    for child in body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            yield Paragraph(child, document)
        elif tag == "tbl":
            yield Table(child, document)


def extract_docx_text(source: str | Path) -> str:
    path = Path(source)
    try:
        document = DocxDocument(str(path))
    except Exception as exc:  # pragma: no cover - library-specific errors
        raise DocumentExtractionError(f"No se pudo abrir el DOCX: {exc}") from exc

    try:
        parts: list[str] = []
        for block in _iter_block_items(document):
            if isinstance(block, Paragraph):
                paragraph_text = block.text.strip()
                if not paragraph_text:
                    continue
                style_name = (block.style.name or "").lower() if block.style else ""
                if style_name.startswith("heading"):
                    level = "".join(ch for ch in style_name if ch.isdigit()) or "2"
                    parts.append(f"{'#' * min(int(level), 6)} {paragraph_text}")
                else:
                    parts.append(paragraph_text)
            elif isinstance(block, Table):
                markdown = _table_to_markdown(block)
                if markdown:
                    parts.append(markdown)
        text = "\n\n".join(parts).strip()
    except Exception as exc:  # pragma: no cover - library-specific errors
        raise DocumentExtractionError(f"No se pudo extraer texto del DOCX: {exc}") from exc

    if not text:
        raise EmptyDocumentError("El DOCX no contiene texto extraíble.")
    return text
