from pathlib import Path

import fitz
import pytest
from docx import Document as DocxDocument

from apps.documents.services import (
    EmptyDocumentError,
    UnsupportedDocumentError,
    extract_document_text,
    process_document_file,
)
from apps.documents.services.normalizer import normalize_text


def _make_pdf(path: Path, text: str) -> Path:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    doc.save(path)
    doc.close()
    return path


def _make_docx(path: Path) -> Path:
    doc = DocxDocument()
    doc.add_heading("Título de prueba", level=1)
    doc.add_paragraph("Primer párrafo con información.")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Campo"
    table.cell(0, 1).text = "Valor"
    table.cell(1, 0).text = "Autor"
    table.cell(1, 1).text = "Ana"
    doc.save(path)
    return path


def test_extract_pdf_valid(tmp_path: Path):
    pdf_path = _make_pdf(tmp_path / "sample.pdf", "Hola PDF\nSegunda línea")
    text = extract_document_text(pdf_path)
    assert "Hola PDF" in text


def test_extract_pdf_without_text_fails(tmp_path: Path):
    path = tmp_path / "empty.pdf"
    doc = fitz.open()
    doc.new_page()
    doc.save(path)
    doc.close()
    with pytest.raises(EmptyDocumentError):
        extract_document_text(path)


def test_extract_docx_valid_and_preserves_heading(tmp_path: Path):
    docx_path = _make_docx(tmp_path / "sample.docx")
    text = extract_document_text(docx_path)
    assert "# Título de prueba" in text
    assert "Primer párrafo con información." in text


def test_extract_docx_table(tmp_path: Path):
    docx_path = _make_docx(tmp_path / "table.docx")
    text = extract_document_text(docx_path)
    assert "| Campo | Valor |" in text
    assert "| Autor | Ana |" in text


def test_normalize_text_preserves_spanish_and_cleans_spaces():
    raw = "  Hola   mundo \r\n\r\n\r\n  Línea\t\tcon   espacios  \n"
    assert normalize_text(raw) == "Hola mundo\n\nLínea con espacios"


def test_unsupported_document_raises(tmp_path: Path):
    bad = tmp_path / "file.txt"
    bad.write_text("hola", encoding="utf-8")
    with pytest.raises(UnsupportedDocumentError):
        extract_document_text(bad)


def test_process_document_returns_both_texts(tmp_path: Path):
    pdf_path = _make_pdf(tmp_path / "sample.pdf", "Texto   con    espacios")
    result = process_document_file(pdf_path)
    assert result.extracted_text
    assert result.normalized_text == "Texto con espacios"
