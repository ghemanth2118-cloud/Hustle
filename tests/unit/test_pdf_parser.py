"""Unit tests for PyMuPDF PDF extraction and validation (T06)."""

from __future__ import annotations

import pymupdf
import pytest

from backend.config import PDF_MAX_BYTES
from backend.pdf_parser import InvalidPdfError, extract_pdf_text


def _build_pdf_bytes(pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for content in pages:
        page = doc.new_page()
        if content:
            page.insert_textbox(pymupdf.Rect(50, 50, 545, 780), content)
    data = doc.tobytes()
    doc.close()
    return data


def test_extract_pdf_text_valid_multi_page_and_strips_control_chars() -> None:
    """Valid text PDF returns [Page N] markers, page_count, and strips control chars."""
    p1_text = ("Kinematics describes motion using vectors and scalars. " * 12) + "\x00\x07\x1b"
    p2_text = "Projectile motion separates horizontal and vertical components. " * 6
    pdf_bytes = _build_pdf_bytes([p1_text, p2_text])

    text, page_count = extract_pdf_text(pdf_bytes)
    assert page_count == 2
    assert "[Page 1]" in text
    assert "[Page 2]" in text
    assert "Kinematics describes motion" in text
    assert "Projectile motion separates" in text
    assert "\x00" not in text
    assert "\x07" not in text
    assert "\x1b" not in text


def test_extract_pdf_text_rejects_empty_or_short_pdf() -> None:
    """Empty/scanned PDF or < 500 chars raises InvalidPdfError('No extractable text found.')."""
    empty_pdf = _build_pdf_bytes(["", ""])
    with pytest.raises(InvalidPdfError, match="No extractable text found."):
        extract_pdf_text(empty_pdf)

    short_pdf = _build_pdf_bytes(["Too short."])
    with pytest.raises(InvalidPdfError, match="No extractable text found."):
        extract_pdf_text(short_pdf)


def test_extract_pdf_text_rejects_non_pdf_and_oversized_files() -> None:
    """Non-PDF payloads and files > 20 MB raise InvalidPdfError."""
    with pytest.raises(InvalidPdfError, match="Only PDF files are allowed."):
        extract_pdf_text(b"This is a plain text file, not a PDF.")

    with pytest.raises(InvalidPdfError, match="Only PDF files are allowed."):
        extract_pdf_text(b"")

    oversized = b"%PDF-1.4\n" + (b"0" * PDF_MAX_BYTES)
    with pytest.raises(InvalidPdfError, match="20 MB"):
        extract_pdf_text(oversized)
