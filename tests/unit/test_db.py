"""Unit tests for database models, constraints, cascades, and init_db (T05)."""

from __future__ import annotations

from datetime import timezone
from pathlib import Path

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend.config import DEFAULT_MASTERY, DEMO_STUDENT_ID, DEMO_STUDENT_NAME
from backend.db import (
    Attempt,
    Concept,
    Document,
    Edge,
    Mastery,
    Question,
    QuizSession,
    Student,
    create_db_engine,
    ensure_mastery_rows,
    init_db,
)


def _make_session_factory(tmp_path: Path):
    db_file = tmp_path / "test_hustle.db"
    test_engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    init_db(test_engine)
    return test_engine, sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )


def test_init_db_creates_all_tables_and_demo_student(tmp_path: Path) -> None:
    """init_db creates all doc 04 tables (with amendment) and demo student id=1."""
    test_engine, session_factory = _make_session_factory(tmp_path)
    inspector = inspect(test_engine)
    tables = set(inspector.get_table_names())
    assert tables == {
        "students",
        "documents",
        "concepts",
        "edges",
        "questions",
        "quiz_sessions",
        "attempts",
        "mastery",
    }

    session_cols = {col["name"] for col in inspector.get_columns("quiz_sessions")}
    assert {"trace_target_concept_id", "probe_count"}.issubset(session_cols)

    # Calling init_db again is idempotent
    init_db(test_engine)
    with session_factory() as db:
        students = list(db.scalars(select(Student)))
        assert len(students) == 1
        assert students[0].id == DEMO_STUDENT_ID
        assert students[0].name == DEMO_STUDENT_NAME
        assert students[0].created_at.tzinfo == timezone.utc

    test_engine.dispose()


def test_concept_weight_validation(tmp_path: Path) -> None:
    """Concept weight stores float column but validates integer 1..3."""
    test_engine, session_factory = _make_session_factory(tmp_path)
    with session_factory() as db:
        doc = Document(
            student_id=DEMO_STUDENT_ID,
            title="Physics.pdf",
            status="ready",
            raw_text="Sample text",
            page_count=1,
        )
        db.add(doc)
        db.flush()

        c = Concept(document_id=doc.id, name="Vectors", weight=2, order_index=0)
        db.add(c)
        db.commit()
        assert c.weight == 2.0

        with pytest.raises(ValueError):
            Concept(document_id=doc.id, name="Invalid0", weight=0)
        with pytest.raises(ValueError):
            Concept(document_id=doc.id, name="Invalid4", weight=4)
        with pytest.raises(ValueError):
            Concept(document_id=doc.id, name="InvalidFrac", weight=1.5)

    test_engine.dispose()


def test_attempts_unique_session_question_constraint(tmp_path: Path) -> None:
    """attempts enforces UNIQUE(session_id, question_id)."""
    test_engine, session_factory = _make_session_factory(tmp_path)
    with session_factory() as db:
        doc = Document(
            student_id=DEMO_STUDENT_ID,
            title="Kinematics.pdf",
            status="ready",
            raw_text="text",
            page_count=1,
        )
        db.add(doc)
        db.flush()

        concept = Concept(document_id=doc.id, name="Vectors", weight=2, order_index=0)
        db.add(concept)
        db.flush()

        question = Question(
            concept_id=concept.id,
            text="What is a vector?",
            options=["A", "B", "C", "D"],
            correct_idx=0,
            difficulty=1,
            misconceptions={"1": "m1", "2": "m2", "3": "m3"},
            explanation="Vectors have magnitude and direction.",
        )
        db.add(question)
        db.flush()

        session = QuizSession(student_id=DEMO_STUDENT_ID, document_id=doc.id)
        db.add(session)
        db.flush()

        db.add(
            Attempt(
                session_id=session.id,
                student_id=DEMO_STUDENT_ID,
                question_id=question.id,
                concept_id=concept.id,
                chosen_idx=0,
                is_correct=True,
                time_taken_ms=2000,
                mastery_before=0.5,
                mastery_after=0.7,
            )
        )
        db.commit()

        db.add(
            Attempt(
                session_id=session.id,
                student_id=DEMO_STUDENT_ID,
                question_id=question.id,
                concept_id=concept.id,
                chosen_idx=1,
                is_correct=False,
                time_taken_ms=2500,
                mastery_before=0.7,
                mastery_after=0.5,
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

    test_engine.dispose()


def test_ensure_mastery_rows_and_document_cascade_delete(tmp_path: Path) -> None:
    """ensure_mastery_rows creates lazy defaults; deleting document cascades cleanly."""
    test_engine, session_factory = _make_session_factory(tmp_path)
    with session_factory() as db:
        doc = Document(
            student_id=DEMO_STUDENT_ID,
            title="Kinematics.pdf",
            status="ready",
            raw_text="text",
            page_count=2,
        )
        db.add(doc)
        db.flush()

        c1 = Concept(document_id=doc.id, name="Vectors", weight=1, order_index=0)
        c2 = Concept(document_id=doc.id, name="Projectile Motion", weight=3, order_index=1)
        db.add_all([c1, c2])
        db.flush()

        edge = Edge(document_id=doc.id, from_concept_id=c1.id, to_concept_id=c2.id)
        q1 = Question(
            concept_id=c1.id,
            text="Define vector.",
            options=["A", "B", "C", "D"],
            correct_idx=0,
            difficulty=1,
            misconceptions={"1": "m1", "2": "m2", "3": "m3"},
            explanation="exp",
        )
        db.add_all([edge, q1])
        db.commit()

        rows = ensure_mastery_rows(db, DEMO_STUDENT_ID, doc.id)
        assert len(rows) == 2
        assert all(r.score == DEFAULT_MASTERY and r.attempts_count == 0 for r in rows)

        # Calling again should not duplicate
        rows_again = ensure_mastery_rows(db, DEMO_STUDENT_ID, doc.id)
        assert len(rows_again) == 2

        # Delete document and verify cascade to concepts, edges, questions, mastery
        db.delete(doc)
        db.commit()

        assert list(db.scalars(select(Concept))) == []
        assert list(db.scalars(select(Edge))) == []
        assert list(db.scalars(select(Question))) == []
        assert list(db.scalars(select(Mastery))) == []

    test_engine.dispose()
