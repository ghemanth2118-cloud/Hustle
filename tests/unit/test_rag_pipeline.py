"""Real-PDF integration tests for backend.rag.rag_pipeline (no mocks)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pymupdf

from backend.rag.rag_pipeline import RagPipeline


def _build_real_pdf(pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for content in pages:
        page = doc.new_page()
        res = page.insert_textbox(pymupdf.Rect(50, 50, 545, 780), content, fontsize=10)
        assert res >= 0
    data = doc.tobytes()
    doc.close()
    return data


def test_rag_pipeline_real_pdf_end_to_end(tmp_path: Path) -> None:
    """Indexes real PDFs, avoids duplicate indexing, enforces isolation, threshold, and delete."""
    kinematics_pdf = _build_real_pdf([
        (
            "Vectors and Scalars. A scalar quantity has only magnitude, such as speed, mass, or time. "
            "A vector quantity has both magnitude and direction, such as displacement, velocity, and acceleration. "
            "Vector addition combines components along orthogonal x and y axes."
        ),
        (
            "Projectile Motion. When an object is launched into the air near Earth's surface, "
            "its horizontal velocity remains constant when air resistance is neglected, while vertical motion "
            "undergoes constant downward acceleration g = 9.8 m/s^2 due to gravity."
        ),
        (
            "Kinematics Equations. Under uniform acceleration a, final velocity is v = u + at, "
            "displacement is s = ut + 0.5 a t^2, and v^2 = u^2 + 2as."
        ),
    ])
    biology_pdf = _build_real_pdf([
        (
            "Cellular Respiration. Mitochondria generate ATP through oxidative phosphorylation "
            "and the citric acid cycle inside eukaryotic cells."
        ),
    ])

    pipeline = RagPipeline(persist_directory=tmp_path / "chroma_pipeline")

    # 1. Index first time
    idx1 = pipeline.index_pdf(kinematics_pdf, filename="kinematics.pdf")
    assert idx1.status == "indexed"
    assert idx1.page_count == 3
    assert idx1.chunk_count >= 3

    # 2. Re-indexing identical PDF bytes is a no-op reporting already_indexed
    idx2 = pipeline.index_pdf(kinematics_pdf, filename="kinematics_copy.pdf")
    assert idx2.status == "already_indexed"
    assert idx2.document_id == idx1.document_id
    assert idx2.chunk_count == 0

    # 3. Index second distinct PDF
    bio_idx = pipeline.index_pdf(biology_pdf, filename="biology.pdf")
    assert bio_idx.status == "indexed"
    assert bio_idx.document_id != idx1.document_id

    # 4. Retrieve from kinematics PDF and check page provenance
    proj_res = pipeline.retrieve_context(
        "What is the vertical acceleration in projectile motion?",
        idx1.document_id,
        top_k=3,
    )
    assert proj_res.status == "ok"
    assert proj_res.best_score >= 0.25
    assert proj_res.context is not None
    assert proj_res.chunks[0].page_start == 2
    assert 2 in proj_res.pages
    assert '<chunk id="' in proj_res.context.context_text
    assert "<untrusted_document_context>" in proj_res.context.context_text

    # 5. Document isolation: asking kinematics PDF about mitochondria -> insufficient_evidence
    iso_res = pipeline.retrieve_context(
        "How do mitochondria generate ATP via oxidative phosphorylation?",
        idx1.document_id,
        top_k=3,
    )
    assert iso_res.status == "insufficient_evidence"
    assert iso_res.context is None
    assert iso_res.citations == ()

    # 6. Async path works off event loop and delete removes every vector
    async def _async_flow():
        bio_res = await pipeline.aretrieve_context(
            "Where is ATP generated in eukaryotic cells?",
            bio_idx.document_id,
            top_k=2,
        )
        assert bio_res.status == "ok"
        del_res = await pipeline.adelete_document(idx1.document_id)
        return del_res

    deleted = asyncio.run(_async_flow())
    assert deleted.deleted is True
    assert deleted.deleted_vectors == idx1.chunk_count
    assert pipeline.vector_store.has_document(idx1.document_id) is False
    assert pipeline.vector_store.has_document(bio_idx.document_id) is True
