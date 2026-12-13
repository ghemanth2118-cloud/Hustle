"""FastAPI routes for demo loading, PDF upload, document status, and knowledge graph."""

from __future__ import annotations

import logging
import re
import threading

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session, sessionmaker

try:
    from backend.ai.generation_service import GenerationService
    from backend.ai.llm_client import LLMError
    from backend.ai.output_schemas import ConceptExtractionOutput, QuestionGenerationOutput
    from backend.config import PDF_MAX_BYTES, WEAK_THRESHOLD
    from backend.db import Attempt, Concept, Document, Edge, Mastery, Question, ensure_mastery_rows, get_db, utc_now
    from backend.graph import remove_cycles
    from backend.learning_content import (
        build_detailed_learning_guide,
        is_duplicate_question,
        question_content_hash,
    )
    from backend.mastery import status as mastery_status
    from backend.pdf_fallback_extractor import extract_rich_from_pdf_text
    from backend.pdf_parser import InvalidPdfError, extract_pdf_text
    from backend.rag.rag_pipeline import RagPipeline
    from backend.routes_rag_ai import get_generation_provider, get_rag_pipeline
    from backend.schemas import (
        ConceptCompleteResponse,
        ConceptGuideRelatedSchema,
        ConceptGuideResponse,
        DemoLoadResponse,
        DocumentGraphResponse,
        DocumentItemSchema,
        DocumentsResponse,
        DocumentStatusResponse,
        GraphEdgeSchema,
        GraphNodeSchema,
        UploadResponse,
        format_utc_iso,
        get_student_id,
        load_document_graph_context,
    )
    from backend.seed.loader import load_demo_document, populate_document_with_seed
except ImportError:
    from ai.generation_service import GenerationService
    from ai.llm_client import LLMError
    from ai.output_schemas import ConceptExtractionOutput, QuestionGenerationOutput
    from config import PDF_MAX_BYTES, WEAK_THRESHOLD
    from db import Attempt, Concept, Document, Edge, Mastery, Question, ensure_mastery_rows, get_db, utc_now
    from graph import remove_cycles
    from learning_content import (
        build_detailed_learning_guide,
        is_duplicate_question,
        question_content_hash,
    )
    from mastery import status as mastery_status
    from pdf_fallback_extractor import extract_rich_from_pdf_text
    from pdf_parser import InvalidPdfError, extract_pdf_text
    from rag.rag_pipeline import RagPipeline
    from routes_rag_ai import get_generation_provider, get_rag_pipeline
    from schemas import (
        ConceptCompleteResponse,
        ConceptGuideRelatedSchema,
        ConceptGuideResponse,
        DemoLoadResponse,
        DocumentGraphResponse,
        DocumentItemSchema,
        DocumentsResponse,
        DocumentStatusResponse,
        GraphEdgeSchema,
        GraphNodeSchema,
        UploadResponse,
        format_utc_iso,
        get_student_id,
        load_document_graph_context,
    )
    from seed.loader import load_demo_document, populate_document_with_seed

logger = logging.getLogger("hustle.routes.documents")

router = APIRouter()

_STEP_LOCK = threading.Lock()
_DOCUMENT_PROGRESS: dict[int, tuple[str, float]] = {}

_STATUS_DEFAULTS: dict[str, tuple[str, float]] = {
    "uploaded": ("Reading PDF", 0.15),
    "extracting": ("Finding concepts", 0.35),
    "questions_pending": ("Preparing questions", 0.75),
    "ready": ("Ready", 1.0),
    "failed": ("Reading PDF", 0.0),
}


def get_upload_rag_pipeline() -> RagPipeline:
    """Return the RagPipeline instance used by /upload (overridable in tests)."""
    return get_rag_pipeline()


def get_upload_generation_service() -> GenerationService:
    """Return the GenerationService instance used by /upload (overridable in tests)."""
    return GenerationService(provider=get_generation_provider())


def _set_progress(document_id: int, step: str, progress: float) -> None:
    with _STEP_LOCK:
        _DOCUMENT_PROGRESS[document_id] = (step, progress)


def _clear_progress(document_id: int) -> None:
    with _STEP_LOCK:
        _DOCUMENT_PROGRESS.pop(document_id, None)


def _get_progress(document_id: int, status: str) -> tuple[str, float]:
    if status == "ready":
        return "Ready", 1.0
    if status == "failed":
        return "Reading PDF", 0.0
    with _STEP_LOCK:
        tracked = _DOCUMENT_PROGRESS.get(document_id)
    if tracked is not None:
        return tracked
    return _STATUS_DEFAULTS.get(status, ("Reading PDF", 0.15))


def _page_excerpt(raw_text: str, source_page: int | None) -> str:
    """Return text around source_page (-1..+1) bounded to 6000 characters."""
    if source_page is None:
        return raw_text[:6000]
    pages = re.split(r"(?=\[Page \d+\])", raw_text)
    selected: list[str] = []
    for chunk in pages:
        m = re.match(r"\[Page (\d+)\]", chunk.strip())
        if m:
            pnum = int(m.group(1))
            if source_page - 1 <= pnum <= source_page + 1:
                selected.append(chunk)
    joined = "\n\n".join(selected).strip()
    return (joined or raw_text)[:6000]


def _derive_learning_status(score: float, attempts: int, completed: bool) -> str:
    if attempts > 0 and score < WEAK_THRESHOLD:
        return "needs_revision"
    if completed:
        return "completed"
    if attempts > 0:
        return "in_progress"
    return "not_started"


def _save_extracted_document(
    db: Session,
    doc: Document,
    student_id: int,
    extracted: ConceptExtractionOutput,
    questions_by_concept: dict[str, QuestionGenerationOutput],
    raw_text: str = "",
) -> None:
    """Persist validated concepts, guides, cycle-free edges, and deduplicated MCQs."""
    diff_label_map = {1: "easy", 2: "intermediate", 3: "advanced"}
    concept_by_name: dict[str, Concept] = {}
    for idx, item in enumerate(extracted.concepts, start=1):
        unit_name = f"Unit {((item.source_page or idx) - 1) // 3 + 1}"
        excerpt = _page_excerpt(raw_text, item.source_page) if raw_text else item.description
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", excerpt) if len(s.strip()) >= 25][:4]
        downstream = [
            other.name for other in extracted.concepts if item.name in other.prerequisites
        ]
        related = list(dict.fromkeys(list(item.prerequisites) + downstream))[:4]
        guide = build_detailed_learning_guide(
            name=item.name,
            description=item.description,
            unit_name=unit_name,
            source_page=item.source_page,
            source_sentences=sents or [item.description],
            prerequisites=list(item.prerequisites),
            related_concepts=related,
        )
        concept = Concept(
            document_id=doc.id,
            name=item.name,
            description=item.description,
            source_page=item.source_page,
            weight=item.weight,
            order_index=idx,
            unit_name=unit_name,
            learning_guide=guide,
        )
        db.add(concept)
        db.flush()
        concept_by_name[item.name] = concept

    raw_edges: list[tuple[int, int]] = []
    for item in extracted.concepts:
        to_concept = concept_by_name[item.name]
        for prereq_name in item.prerequisites:
            from_concept = concept_by_name.get(prereq_name)
            if from_concept is not None:
                raw_edges.append((from_concept.id, to_concept.id))

    kept_edges, _ = remove_cycles(raw_edges)
    for from_id, to_id in kept_edges:
        db.add(Edge(document_id=doc.id, from_concept_id=from_id, to_concept_id=to_id))

    seen_hashes: set[str] = set()
    for item in extracted.concepts:
        concept = concept_by_name[item.name]
        q_out = questions_by_concept.get(item.name)
        if q_out is None:
            continue
        concept_seen_texts: list[str] = []
        for q in q_out.questions:
            chash = question_content_hash(q.text, q.options[q.correct_idx])
            if is_duplicate_question(q.text, chash, seen_hashes, concept_seen_texts):
                continue
            seen_hashes.add(chash)
            concept_seen_texts.append(q.text)
            db.add(
                Question(
                    concept_id=concept.id,
                    text=q.text,
                    options=list(q.options),
                    correct_idx=q.correct_idx,
                    difficulty=q.difficulty,
                    difficulty_label=diff_label_map.get(q.difficulty, "easy"),
                    question_type="mcq",
                    unit_name=concept.unit_name,
                    source_page=concept.source_page,
                    content_hash=chash,
                    misconceptions=dict(q.misconceptions),
                    explanation=q.explanation,
                )
            )

    doc.status = "ready"
    doc.error_message = None
    db.commit()
    ensure_mastery_rows(db, student_id, doc.id)


def _save_rich_extracted_document(
    db: Session,
    doc: Document,
    student_id: int,
    concept_dicts: list[dict],
    questions_by_concept: dict[str, list[dict]],
) -> None:
    """Persist rich PDF-extracted units, concepts, learning guides, edges, and diverse questions."""
    concept_by_name: dict[str, Concept] = {}
    for item in concept_dicts:
        concept = Concept(
            document_id=doc.id,
            name=item["name"],
            description=item["description"],
            source_page=item.get("source_page"),
            weight=item.get("weight", 2),
            order_index=item.get("order_index", 1),
            unit_name=item.get("unit_name"),
            learning_guide=item.get("learning_guide"),
        )
        db.add(concept)
        db.flush()
        concept_by_name[item["name"]] = concept

    raw_edges: list[tuple[int, int]] = []
    for item in concept_dicts:
        to_concept = concept_by_name[item["name"]]
        for prereq_name in item.get("prerequisites", []):
            from_concept = concept_by_name.get(prereq_name)
            if from_concept is not None:
                raw_edges.append((from_concept.id, to_concept.id))

    kept_edges, _ = remove_cycles(raw_edges)
    for from_id, to_id in kept_edges:
        db.add(Edge(document_id=doc.id, from_concept_id=from_id, to_concept_id=to_id))

    seen_hashes: set[str] = set()
    for item in concept_dicts:
        concept = concept_by_name[item["name"]]
        concept_seen_texts: list[str] = []
        for q in questions_by_concept.get(item["name"], []):
            chash = q.get("content_hash") or question_content_hash(
                q["text"], q["options"][int(q["correct_idx"])]
            )
            if is_duplicate_question(q["text"], chash, seen_hashes, concept_seen_texts):
                continue
            seen_hashes.add(chash)
            concept_seen_texts.append(q["text"])
            db.add(
                Question(
                    concept_id=concept.id,
                    text=q["text"],
                    options=list(q["options"]),
                    correct_idx=int(q["correct_idx"]),
                    difficulty=int(q["difficulty"]),
                    difficulty_label=q.get("difficulty_label", "easy"),
                    question_type=q.get("question_type", "mcq"),
                    answer_data=q.get("answer_data"),
                    unit_name=q.get("unit_name") or concept.unit_name,
                    source_page=q.get("source_page") or concept.source_page,
                    content_hash=chash,
                    misconceptions=dict(q.get("misconceptions", {})),
                    explanation=q["explanation"],
                )
            )

    doc.status = "ready"
    doc.error_message = None
    db.commit()
    ensure_mastery_rows(db, student_id, doc.id)


async def _run_llm_pipeline(
    raw_bytes: bytes,
    filename: str | None,
    raw_text: str,
    page_count: int,
    document_id: int,
) -> tuple[ConceptExtractionOutput, dict[str, QuestionGenerationOutput]] | None:
    """Index PDF with RagPipeline and extract concepts, edges, and 3 MCQs per concept."""
    try:
        rag_pipeline = get_upload_rag_pipeline()
        await rag_pipeline.aindex_pdf(raw_bytes, filename=filename)
    except Exception as exc:
        logger.warning("RAG indexing skipped/failed for document %s: %s", document_id, exc)

    try:
        gen_service = get_upload_generation_service()
    except LLMError as exc:
        if exc.code != "PROVIDER_NOT_CONFIGURED":
            raise
        logger.info(
            "AI provider configuration is incomplete; using text-grounded fallback for doc %s.",
            document_id,
        )
        return None
    if not gen_service.model_name:
        try:
            health = await gen_service.provider.health()
            if health.server_reachable and health.available_models:
                gen_service = GenerationService(
                    provider=gen_service.provider,
                    model_name=health.available_models[0],
                )
            else:
                logger.info("Ollama unavailable/unconfigured; using text-grounded fallback for doc %s.", document_id)
                return None
        except Exception:
            logger.info("Ollama unavailable; using text-grounded fallback for doc %s.", document_id)
            return None

    try:
        extracted = await gen_service.extract_concepts_and_edges(
            document_text=raw_text,
            page_count=page_count,
        )
    except Exception as exc:
        logger.warning("Concept extraction failed for document %s (%s); falling back to seed.", document_id, exc)
        return None

    _set_progress(document_id, "Mapping prerequisites", 0.60)
    questions_by_concept: dict[str, QuestionGenerationOutput] = {}
    failed_concepts = 0
    for item in extracted.concepts:
        excerpt = _page_excerpt(raw_text, item.source_page)
        try:
            q_out = await gen_service.generate_concept_questions(
                concept_name=item.name,
                concept_description=item.description,
                excerpt=excerpt,
            )
            questions_by_concept[item.name] = q_out
        except Exception as exc:
            failed_concepts += 1
            logger.warning(
                "Question generation failed for concept %r (doc %s): %s",
                item.name,
                document_id,
                exc,
            )

    if len(questions_by_concept) == 0 or (failed_concepts / len(extracted.concepts)) > 0.3:
        logger.warning(
            "Too many question generation failures (%s/%s) for document %s; falling back to seed.",
            failed_concepts,
            len(extracted.concepts),
            document_id,
        )
        return None

    return extracted, questions_by_concept


async def _process_uploaded_document(
    document_id: int,
    bind_engine: Engine,
    raw_bytes: bytes,
    filename: str | None,
    raw_text: str,
    page_count: int,
) -> None:
    """Index PDF, run LLM concept+question extraction, and fall back to seed on failure."""
    session_factory = sessionmaker(
        bind=bind_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    try:
        _set_progress(document_id, "Finding concepts", 0.35)
        llm_result = await _run_llm_pipeline(
            raw_bytes, filename, raw_text, page_count, document_id
        )

        with session_factory() as db:
            doc = db.get(Document, document_id)
            if doc is None:
                _clear_progress(document_id)
                return

            doc.status = "questions_pending"
            db.commit()
            _set_progress(document_id, "Preparing questions", 0.85)

            if llm_result is not None:
                extracted, questions_by_concept = llm_result
                _save_extracted_document(db, doc, doc.student_id, extracted, questions_by_concept, raw_text=raw_text)
            else:
                rich_result = extract_rich_from_pdf_text(raw_text, page_count)
                if rich_result is not None:
                    concept_dicts, q_by_concept = rich_result
                    _save_rich_extracted_document(db, doc, doc.student_id, concept_dicts, q_by_concept)
                else:
                    populate_document_with_seed(db, doc, doc.student_id, commit=True)

            _set_progress(document_id, "Ready", 1.0)
    except Exception:
        logger.exception("Background processing failed for document %s; attempting seed fallback.", document_id)
        try:
            with session_factory() as db:
                doc = db.get(Document, document_id)
                if doc is not None:
                    existing_concepts = db.scalar(
                        select(func.count(Concept.id)).where(Concept.document_id == doc.id)
                    )
                    if not existing_concepts:
                        populate_document_with_seed(db, doc, doc.student_id, commit=True)
                    else:
                        doc.status = "ready"
                        doc.error_message = None
                        db.commit()
                    _set_progress(document_id, "Ready", 1.0)
        except Exception:
            logger.exception("Fallback failed for document %s.", document_id)
            with session_factory() as db:
                doc = db.get(Document, document_id)
                if doc is not None:
                    doc.status = "failed"
                    doc.error_message = "Could not process document."
                    db.commit()
            _clear_progress(document_id)


@router.post("/demo/load", response_model=DemoLoadResponse)
async def demo_load(
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> DemoLoadResponse:
    """Load (or reset) the pre-seeded Kinematics demo document."""
    doc = load_demo_document(db, student_id=student_id, reset=True)
    return DemoLoadResponse(document_id=doc.id, status=doc.status)


@router.post("/upload", response_model=UploadResponse, status_code=202)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    subject: str | None = Form(default=None),
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> UploadResponse:
    """Validate and store an uploaded PDF, then index and extract concepts asynchronously."""
    filename = (file.filename or "").strip()
    if filename and not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_FILE", "message": "Only PDF files are allowed."},
        )

    raw_bytes = await file.read()
    if len(raw_bytes) > PDF_MAX_BYTES:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_FILE", "message": "File is too large (max 20 MB)."},
        )

    try:
        raw_text, page_count = extract_pdf_text(raw_bytes)
    except InvalidPdfError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": exc.code, "message": exc.message},
        ) from exc

    cleaned_subject = subject.strip() if subject and subject.strip() else None
    doc = Document(
        student_id=student_id,
        title=filename or "Uploaded.pdf",
        subject=cleaned_subject,
        status="extracting",
        raw_text=raw_text,
        page_count=page_count,
        is_demo=False,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    _set_progress(doc.id, "Finding concepts", 0.35)
    background_tasks.add_task(
        _process_uploaded_document,
        doc.id,
        db.get_bind(),
        raw_bytes,
        filename or None,
        raw_text,
        page_count,
    )
    return UploadResponse(document_id=doc.id, status="extracting")


@router.get("/documents", response_model=DocumentsResponse)
async def list_documents(
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> DocumentsResponse:
    """List all documents for the active student with concept counts."""
    docs = list(
        db.scalars(
            select(Document)
            .where(Document.student_id == student_id)
            .order_by(Document.created_at.desc(), Document.id.desc())
        )
    )
    if not docs:
        return DocumentsResponse(documents=[])

    counts_rows = db.execute(
        select(Concept.document_id, func.count(Concept.id))
        .where(Concept.document_id.in_([d.id for d in docs]))
        .group_by(Concept.document_id)
    ).all()
    concept_counts = {doc_id: int(count) for doc_id, count in counts_rows}

    return DocumentsResponse(
        documents=[
            DocumentItemSchema(
                id=doc.id,
                title=doc.title,
                subject=doc.subject,
                status=doc.status,
                concept_count=concept_counts.get(doc.id, 0),
                created_at=format_utc_iso(doc.created_at),
            )
            for doc in docs
        ]
    )


@router.get("/documents/{document_id}/status", response_model=DocumentStatusResponse)
async def document_status(
    document_id: int,
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> DocumentStatusResponse:
    """Return current processing status, step label, and progress fraction for a document."""
    doc = db.scalar(
        select(Document).where(Document.id == document_id, Document.student_id == student_id)
    )
    if doc is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Document not found."},
        )
    step, progress = _get_progress(doc.id, doc.status)
    return DocumentStatusResponse(
        document_id=doc.id,
        status=doc.status,
        step=step,
        progress=progress,
        error_message=doc.error_message,
    )


@router.get(
    "/documents/{document_id}/graph",
    response_model=DocumentGraphResponse,
    response_model_by_alias=True,
)
async def document_graph(
    document_id: int,
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> DocumentGraphResponse:
    """Return the concept prerequisite DAG and current mastery status for a document."""
    doc = db.scalar(
        select(Document).where(Document.id == document_id, Document.student_id == student_id)
    )
    if doc is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Document not found."},
        )
    if doc.status != "ready":
        raise HTTPException(
            status_code=409,
            detail={"code": "NOT_READY", "message": "Document is not ready yet."},
        )

    ensure_mastery_rows(db, student_id, document_id)
    concepts, edges, _concept_map, mastery_map, _graph = load_document_graph_context(
        db, student_id, document_id
    )

    prereqs_by_to: dict[int, list[int]] = {c.id: [] for c in concepts}
    for edge in edges:
        if edge.to_concept_id in prereqs_by_to:
            prereqs_by_to[edge.to_concept_id].append(edge.from_concept_id)

    concept_ids = [c.id for c in concepts]
    attempt_rows = (
        list(
            db.scalars(
                select(Attempt).where(
                    Attempt.student_id == student_id,
                    Attempt.concept_id.in_(concept_ids),
                )
            )
        )
        if concept_ids
        else []
    )
    attempts_by_cid: dict[int, list[bool]] = {cid: [] for cid in concept_ids}
    for att in attempt_rows:
        attempts_by_cid.setdefault(att.concept_id, []).append(bool(att.is_correct))

    nodes: list[GraphNodeSchema] = []
    for concept in concepts:
        m = mastery_map.get(concept.id)
        score = float(m.score) if m is not None else 0.5
        attempts = int(m.attempts_count) if m is not None else 0
        completed = bool(m.completed) if m is not None else False
        c_atts = attempts_by_cid.get(concept.id, [])
        acc = round((sum(1 for ok in c_atts if ok) / len(c_atts)) * 100.0, 1) if c_atts else None
        nodes.append(
            GraphNodeSchema(
                id=concept.id,
                name=concept.name,
                description=concept.description,
                mastery=round(score, 4),
                status=mastery_status(score, attempts),  # type: ignore[arg-type]
                attempts=attempts,
                prerequisite_ids=sorted(prereqs_by_to.get(concept.id, [])),
                unit_name=concept.unit_name,
                source_page=concept.source_page,
                completed=completed,
                learning_status=_derive_learning_status(score, attempts, completed),  # type: ignore[arg-type]
                accuracy=acc,
            )
        )

    edge_schemas = [
        GraphEdgeSchema(from_id=e.from_concept_id, to=e.to_concept_id)
        for e in edges
    ]
    return DocumentGraphResponse(document_id=doc.id, nodes=nodes, edges=edge_schemas)


@router.get("/concepts/{concept_id}/guide", response_model=ConceptGuideResponse)
async def get_concept_guide(
    concept_id: int,
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> ConceptGuideResponse:
    """Return the detailed 15-section learning guide and graph connections for a concept."""
    concept = db.get(Concept, concept_id)
    if concept is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Concept not found."})
    doc = db.get(Document, concept.document_id)
    if doc is None or doc.student_id != student_id:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Concept not found."})

    ensure_mastery_rows(db, student_id, doc.id)
    concepts, edges, concept_map, mastery_map, _graph = load_document_graph_context(db, student_id, doc.id)

    prereq_ids = sorted({e.from_concept_id for e in edges if e.to_concept_id == concept.id})
    downstream_ids = sorted({e.to_concept_id for e in edges if e.from_concept_id == concept.id})

    def _rel_item(cid: int) -> ConceptGuideRelatedSchema:
        c = concept_map[cid]
        m_row = mastery_map.get(cid)
        sc = float(m_row.score) if m_row else 0.5
        at = int(m_row.attempts_count) if m_row else 0
        return ConceptGuideRelatedSchema(id=cid, name=c.name, status=mastery_status(sc, at))

    m = mastery_map.get(concept.id)
    score = float(m.score) if m else 0.5
    attempts = int(m.attempts_count) if m else 0
    completed = bool(m.completed) if m else False

    att_rows = list(
        db.scalars(
            select(Attempt).where(Attempt.student_id == student_id, Attempt.concept_id == concept.id)
        )
    )
    acc = round((sum(1 for a in att_rows if a.is_correct) / len(att_rows)) * 100.0, 1) if att_rows else None

    guide = concept.learning_guide or build_detailed_learning_guide(
        name=concept.name,
        description=concept.description,
        unit_name=concept.unit_name or "Chapter",
        source_page=concept.source_page,
        source_sentences=[concept.description],
        prerequisites=[concept_map[pid].name for pid in prereq_ids if pid in concept_map],
        related_concepts=[concept_map[did].name for did in downstream_ids if did in concept_map],
    )

    return ConceptGuideResponse(
        concept_id=concept.id,
        document_id=doc.id,
        name=concept.name,
        description=concept.description,
        unit_name=concept.unit_name,
        source_page=concept.source_page,
        mastery=round(score, 4),
        status=mastery_status(score, attempts),  # type: ignore[arg-type]
        learning_status=_derive_learning_status(score, attempts, completed),  # type: ignore[arg-type]
        completed=completed,
        attempts=attempts,
        accuracy=acc,
        prerequisites=[_rel_item(pid) for pid in prereq_ids if pid in concept_map],
        downstream=[_rel_item(did) for did in downstream_ids if did in concept_map],
        guide=guide,
    )


@router.post("/concepts/{concept_id}/complete", response_model=ConceptCompleteResponse)
async def complete_concept(
    concept_id: int,
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> ConceptCompleteResponse:
    """Mark a concept's learning guide as completed for the active student."""
    concept = db.get(Concept, concept_id)
    if concept is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Concept not found."})
    doc = db.get(Document, concept.document_id)
    if doc is None or doc.student_id != student_id:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Concept not found."})

    ensure_mastery_rows(db, student_id, doc.id)
    m = db.get(Mastery, (student_id, concept_id))
    if m is None:
        m = Mastery(student_id=student_id, concept_id=concept_id)
        db.add(m)
        db.flush()
    m.completed = True
    m.completed_at = utc_now()
    db.commit()

    return ConceptCompleteResponse(
        concept_id=concept.id,
        completed=True,
        learning_status=_derive_learning_status(float(m.score), int(m.attempts_count), True),  # type: ignore[arg-type]
    )
