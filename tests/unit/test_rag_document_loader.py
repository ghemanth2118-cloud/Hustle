"""Unit tests for backend.rag.document_loader."""

from __future__ import annotations

import hashlib

import pymupdf
import pytest

from backend.rag.document_loader import (
    CorruptPdfError,
    EmptyOrScannedPdfError,
    InvalidDocumentError,
    compute_document_id,
    load_pdf,
)


def _make_pdf(page_texts: list[str]) -> bytes:
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page()
        if text:
            page.insert_textbox(pymupdf.Rect(50, 50, 545, 780), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_load_pdf_extracts_pages_and_sha256_id() -> None:
    """load_pdf keeps 1-indexed page numbers and deterministic SHA-256 document_id."""
    pdf_bytes = _make_pdf([
        "Page one discusses vectors and scalars in physics.",
        "Page two covers projectile motion under constant gravity.",
    ])
    loaded = load_pdf(pdf_bytes, filename="kinematics.pdf")

    assert loaded.document_id == hashlib.sha256(pdf_bytes).hexdigest()
    assert loaded.document_id == compute_document_id(pdf_bytes)
    assert loaded.filename == "kinematics.pdf"
    assert loaded.page_count == 2
    assert [p.page_number for p in loaded.pages] == [1, 2]
    assert "vectors and scalars" in loaded.pages[0].text
    assert "projectile motion" in loaded.pages[1].text


def test_load_pdf_detects_empty_or_scanned_pdf() -> None:
    """Empty/image-only PDF raises EmptyOrScannedPdfError."""
    empty_pdf = _make_pdf(["", "   \n  "])
    with pytest.raises(EmptyOrScannedPdfError):
        load_pdf(empty_pdf)


def test_load_pdf_rejects_corrupt_and_non_pdf_inputs() -> None:
    """Non-PDF bytes, empty bytes, oversized payloads, and corrupt PDFs raise typed errors."""
    with pytest.raises(InvalidDocumentError):
        load_pdf(b"")

    with pytest.raises(InvalidDocumentError):
        load_pdf(b"Plain text is not a PDF")

    small_pdf = _make_pdf(["Valid text"])
    with pytest.raises(InvalidDocumentError):
        load_pdf(small_pdf, max_bytes=10)

    corrupt_bytes = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\ngarbage-corrupt-trailer"
    with pytest.raises(CorruptPdfError):
        load_pdf(corrupt_bytes)
