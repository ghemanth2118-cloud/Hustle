"""Unit tests for backend.rag.text_cleaner."""

from __future__ import annotations

import pymupdf

from backend.rag.document_loader import load_pdf
from backend.rag.text_cleaner import clean_document, clean_text


def test_clean_text_normalizes_whitespace_controls_and_hyphenation() -> None:
    """clean_text strips control chars, rejoins hyphenated breaks, and collapses excess spaces."""
    raw = "Accelera-\ntion\x00\x07  is   the\t\trate of\r\n\r\n\r\nchange of velocity.\u00ad"
    cleaned = clean_text(raw)
    assert cleaned == "Acceleration is the rate of\n\nchange of velocity."


def test_clean_document_preserves_page_numbers_on_real_pdf() -> None:
    """clean_document cleans page text extracted from a real PDF while keeping page numbers."""
    doc = pymupdf.open()
    p1 = doc.new_page()
    p1.insert_textbox(pymupdf.Rect(50, 50, 545, 780), "Page 1:   Vectors  have\x07 magnitude.")
    p2 = doc.new_page()
    p2.insert_textbox(pymupdf.Rect(50, 50, 545, 780), "Page 2:   Scalars  have   only magnitude.")
    pdf_bytes = doc.tobytes()
    doc.close()

    loaded = load_pdf(pdf_bytes, filename="sample.pdf")
    cleaned = clean_document(loaded)

    assert cleaned.document_id == loaded.document_id
    assert cleaned.page_count == 2
    assert [p.page_number for p in cleaned.pages] == [1, 2]
    assert "Vectors have magnitude." in cleaned.pages[0].text
    assert "\x07" not in cleaned.pages[0].text
    assert "Scalars have only magnitude." in cleaned.pages[1].text
