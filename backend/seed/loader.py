"""Database seed helpers for the Kinematics demo document and upload fallback."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

try:
    from backend.config import DEFAULT_MASTERY, DEMO_STUDENT_ID, DEMO_STUDENT_NAME
    from backend.db import (
        Concept,
        Document,
        Edge,
        Mastery,
        Question,
        QuizSession,
        Student,
        ensure_mastery_rows,
    )
    from backend.graph import remove_cycles
    from backend.learning_content import (
        build_detailed_learning_guide,
        generate_diverse_concept_questions,
        question_content_hash,
    )
    from backend.seed.kinematics_data import (
        DEMO_DOCUMENT_SUBJECT,
        DEMO_DOCUMENT_TITLE,
        DEMO_PAGE_COUNT,
        DEMO_RAW_TEXT,
        SEED_CONCEPTS,
        SEED_QUESTIONS,
    )
except ImportError:
    from config import DEFAULT_MASTERY, DEMO_STUDENT_ID, DEMO_STUDENT_NAME
    from db import (
        Concept,
        Document,
        Edge,
        Mastery,
        Question,
        QuizSession,
        Student,
        ensure_mastery_rows,
    )
    from graph import remove_cycles
    from learning_content import (
        build_detailed_learning_guide,
        generate_diverse_concept_questions,
        question_content_hash,
    )
    from seed.kinematics_data import (
        DEMO_DOCUMENT_SUBJECT,
        DEMO_DOCUMENT_TITLE,
        DEMO_PAGE_COUNT,
        DEMO_RAW_TEXT,
        SEED_CONCEPTS,
        SEED_QUESTIONS,
    )

_SEED_UNIT_MAP: dict[str, str] = {
    "Units & Dimensions": "Unit 1: Foundations & Vectors",
    "Scalars": "Unit 1: Foundations & Vectors",
    "Coordinate Frames": "Unit 1: Foundations & Vectors",
    "Trigonometry": "Unit 1: Foundations & Vectors",
    "Vectors": "Unit 1: Foundations & Vectors",
    "Vector Components": "Unit 1: Foundations & Vectors",
    "Displacement": "Unit 2: 1D Motion & Graphs",
    "Velocity": "Unit 2: 1D Motion & Graphs",
    "Acceleration": "Unit 2: 1D Motion & Graphs",
    "Kinematic Equations": "Unit 2: 1D Motion & Graphs",
    "Motion Graphs": "Unit 2: 1D Motion & Graphs",
    "Free Fall": "Unit 3: 2D Motion & Relativity",
    "Projectile Motion": "Unit 3: 2D Motion & Relativity",
    "Relative Velocity": "Unit 3: 2D Motion & Relativity",
}

_DIFF_INT_TO_LABEL: dict[int, str] = {1: "easy", 2: "intermediate", 3: "advanced"}


def ensure_student_exists(db: Session, student_id: int) -> Student:
    """Ensure the given student row exists in SQLite."""
    student = db.get(Student, student_id)
    if student is None:
        name = DEMO_STUDENT_NAME if student_id == DEMO_STUDENT_ID else f"Student {student_id}"
        student = Student(id=student_id, name=name)
        db.add(student)
        db.flush()
    return student


def populate_document_with_seed(
    db: Session,
    doc: Document,
    student_id: int,
    *,
    commit: bool = True,
) -> Document:
    """Populate a document with Kinematics seed concepts, guides, edges, and diverse MCQs."""
    concept_by_name: dict[str, Concept] = {}
    for item in SEED_CONCEPTS:
        unit_name = _SEED_UNIT_MAP.get(item["name"], "Unit 1: Kinematics")
        downstream = [
            other["name"]
            for other in SEED_CONCEPTS
            if item["name"] in other["prerequisites"]
        ]
        related = list(dict.fromkeys(list(item["prerequisites"]) + downstream))[:4]
        guide = build_detailed_learning_guide(
            name=item["name"],
            description=item["description"],
            unit_name=unit_name,
            source_page=item["source_page"],
            source_sentences=[item["description"]],
            prerequisites=list(item["prerequisites"]),
            related_concepts=related,
            practice_prompts=[
                q["text"] for q in SEED_QUESTIONS.get(item["name"], [])[:3]
            ],
        )
        concept = Concept(
            document_id=doc.id,
            name=item["name"],
            description=item["description"],
            source_page=item["source_page"],
            weight=item["weight"],
            order_index=item["order_index"],
            unit_name=unit_name,
            learning_guide=guide,
        )
        db.add(concept)
        db.flush()
        concept_by_name[concept.name] = concept

    raw_edges: list[tuple[int, int]] = []
    for item in SEED_CONCEPTS:
        to_concept = concept_by_name[item["name"]]
        for prereq_name in item["prerequisites"]:
            from_concept = concept_by_name.get(prereq_name)
            if from_concept is not None:
                raw_edges.append((from_concept.id, to_concept.id))

    kept_edges, _ = remove_cycles(raw_edges)
    for from_id, to_id in kept_edges:
        db.add(Edge(document_id=doc.id, from_concept_id=from_id, to_concept_id=to_id))

    for idx, item in enumerate(SEED_CONCEPTS):
        concept_name = item["name"]
        concept = concept_by_name.get(concept_name)
        if concept is None:
            continue
        unit_name = _SEED_UNIT_MAP.get(concept_name, "Unit 1: Kinematics")
        seen_hashes: set[str] = set()

        # Primary 3 curated MCQs (preserving deterministic probe order & difficulty)
        for q in SEED_QUESTIONS.get(concept_name, []):
            diff_int = int(q["difficulty"])
            c_idx = int(q["correct_idx"])
            chash = question_content_hash(q["text"], q["options"][c_idx])
            seen_hashes.add(chash)
            db.add(
                Question(
                    concept_id=concept.id,
                    text=q["text"],
                    options=list(q["options"]),
                    correct_idx=c_idx,
                    difficulty=diff_int,
                    difficulty_label=_DIFF_INT_TO_LABEL.get(diff_int, "easy"),
                    question_type="mcq",
                    unit_name=unit_name,
                    source_page=item["source_page"],
                    content_hash=chash,
                    misconceptions=dict(q["misconceptions"]),
                    explanation=q["explanation"],
                )
            )

        # Additional diverse question formats (beginner..expert, T/F, fill-blank, multi-select, etc.)
        extra_qs = generate_diverse_concept_questions(
            concept_name=concept_name,
            description=item["description"],
            unit_name=unit_name,
            source_page=item["source_page"],
            source_sentences=[item["description"]],
            other_concepts=SEED_CONCEPTS,
            concept_idx=idx,
        )
        for eq in extra_qs:
            if eq["content_hash"] in seen_hashes or eq["question_type"] == "mcq":
                continue
            seen_hashes.add(eq["content_hash"])
            db.add(
                Question(
                    concept_id=concept.id,
                    text=eq["text"],
                    options=list(eq["options"]),
                    correct_idx=int(eq["correct_idx"]),
                    difficulty=int(eq["difficulty"]),
                    difficulty_label=eq["difficulty_label"],
                    question_type=eq["question_type"],
                    answer_data=eq.get("answer_data"),
                    unit_name=unit_name,
                    source_page=item["source_page"],
                    content_hash=eq["content_hash"],
                    misconceptions=dict(eq["misconceptions"]),
                    explanation=eq["explanation"],
                )
            )

    doc.status = "ready"
    doc.error_message = None
    if commit:
        db.commit()
    else:
        db.flush()

    ensure_mastery_rows(db, student_id, doc.id)
    return doc


def reset_document_progress(db: Session, student_id: int, document_id: int) -> None:
    """Reset quiz sessions, attempts, and mastery scores for a document back to untested."""
    db.execute(
        delete(QuizSession).where(
            QuizSession.student_id == student_id,
            QuizSession.document_id == document_id,
        )
    )
    concept_ids = list(
        db.scalars(select(Concept.id).where(Concept.document_id == document_id))
    )
    if concept_ids:
        mastery_rows = list(
            db.scalars(
                select(Mastery).where(
                    Mastery.student_id == student_id,
                    Mastery.concept_id.in_(concept_ids),
                )
            )
        )
        for row in mastery_rows:
            row.score = DEFAULT_MASTERY
            row.attempts_count = 0
            row.correct_streak = 0
            row.last_reviewed = None
            row.next_review = None
            row.completed = False
            row.completed_at = None
    db.commit()
    ensure_mastery_rows(db, student_id, document_id)


def load_demo_document(
    db: Session,
    student_id: int = DEMO_STUDENT_ID,
    *,
    reset: bool = True,
) -> Document:
    """Load (or reset) the pre-seeded Kinematics demo document for student_id."""
    ensure_student_exists(db, student_id)
    existing = db.scalar(
        select(Document)
        .where(Document.student_id == student_id, Document.is_demo.is_(True))
        .order_by(Document.id.asc())
    )
    if existing is not None:
        existing.status = "ready"
        existing.error_message = None
        if reset:
            reset_document_progress(db, student_id, existing.id)
        else:
            ensure_mastery_rows(db, student_id, existing.id)
        return existing

    doc = Document(
        student_id=student_id,
        title=DEMO_DOCUMENT_TITLE,
        subject=DEMO_DOCUMENT_SUBJECT,
        status="ready",
        raw_text=DEMO_RAW_TEXT,
        page_count=DEMO_PAGE_COUNT,
        is_demo=True,
    )
    db.add(doc)
    db.flush()
    return populate_document_with_seed(db, doc, student_id, commit=True)
