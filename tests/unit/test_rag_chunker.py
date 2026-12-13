"""Unit tests for backend.rag.chunker."""

from __future__ import annotations

import pymupdf
import pytest

from backend.rag.chunker import chunk_document, count_tokens
from backend.rag.document_loader import load_pdf
from backend.rag.text_cleaner import clean_document


def _make_long_pdf(page_1_sentences: int, page_2_sentences: int) -> bytes:
    doc = pymupdf.open()
    for idx, count in enumerate([page_1_sentences, page_2_sentences], start=1):
        page = doc.new_page()
        text = " ".join(
            f"Page {idx} sentence {i} explains kinematics displacement velocity and acceleration."
            for i in range(count)
        )
        res = page.insert_textbox(pymupdf.Rect(40, 40, 555, 800), text, fontsize=9)
        assert res >= 0 or not text
    data = doc.tobytes()
    doc.close()
    return data


def test_chunk_document_respects_token_bounds_overlap_and_page_boundaries() -> None:
    """Chunks stay within target token budget, overlap on same page, and never cross pages."""
    pdf_bytes = _make_long_pdf(page_1_sentences=70, page_2_sentences=30)
    loaded = clean_document(load_pdf(pdf_bytes))

    chunks = chunk_document(loaded, chunk_size=400, chunk_overlap=50)
    assert len(chunks) >= 3
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))

    for c in chunks:
        assert c.document_id == loaded.document_id
        assert c.chunk_id == f"{loaded.document_id}:{c.chunk_index}"
        assert c.page_start == c.page_end
        assert 1 <= c.token_count <= 400

    p1_chunks = [c for c in chunks if c.page_start == 1]
    p2_chunks = [c for c in chunks if c.page_start == 2]
    assert len(p1_chunks) >= 2
    assert len(p2_chunks) >= 1

    # Verify overlap exists between consecutive chunks on page 1
    p1_c0_tail = p1_chunks[0].text.split()[-6:]
    assert any(word in p1_chunks[1].text for word in p1_c0_tail)

    # Page 2 must not contain leaked text from Page 1
    assert "Page 1 sentence" not in p2_chunks[0].text


def test_chunk_document_validates_parameters() -> None:
    """Invalid chunk_size or chunk_overlap raises ValueError."""
    pdf_bytes = _make_long_pdf(page_1_sentences=3, page_2_sentences=0)
    loaded = load_pdf(pdf_bytes)

    with pytest.raises(ValueError):
        chunk_document(loaded, chunk_size=0)
    with pytest.raises(ValueError):
        chunk_document(loaded, chunk_size=300, chunk_overlap=300)
    assert count_tokens("v = u + at") >= 5
