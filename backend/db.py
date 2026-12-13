"""SQLAlchemy 2.0 database models, engine configuration, and session helpers."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Engine,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
    create_engine,
    event,
    select,
    text,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
    sessionmaker,
    validates,
)

try:
    from backend.config import (
        DEFAULT_MASTERY,
        DEMO_STUDENT_ID,
        DEMO_STUDENT_NAME,
        MAX_CONCEPT_WEIGHT,
        MIN_CONCEPT_WEIGHT,
        QUIZ_LENGTH,
        settings,
    )
except ImportError:
    from config import (
        DEFAULT_MASTERY,
        DEMO_STUDENT_ID,
        DEMO_STUDENT_NAME,
        MAX_CONCEPT_WEIGHT,
        MIN_CONCEPT_WEIGHT,
        QUIZ_LENGTH,
        settings,
    )

DOCUMENT_STATUSES: tuple[str, ...] = (
    "uploaded",
    "extracting",
    "questions_pending",
    "ready",
    "failed",
)
SESSION_STATUSES: tuple[str, ...] = ("active", "finished")


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator[datetime]):
    """Store datetimes in UTC and ensure naive SQLite values return as UTC-aware."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class Base(DeclarativeBase):
    """Declarative base for all Hustle ORM models."""


class Student(Base):
    """Student account (MVP uses single demo student id=1)."""

    __tablename__ = "students"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)

    documents: Mapped[list[Document]] = relationship(
        "Document", back_populates="student", cascade="all, delete-orphan", passive_deletes=True
    )
    quiz_sessions: Mapped[list[QuizSession]] = relationship(
        "QuizSession", back_populates="student", cascade="all, delete-orphan", passive_deletes=True
    )
    mastery_rows: Mapped[list[Mastery]] = relationship(
        "Mastery", back_populates="student", cascade="all, delete-orphan", passive_deletes=True
    )


class Document(Base):
    """Uploaded or seeded study document."""

    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint(
            "status IN ('uploaded', 'extracting', 'questions_pending', 'ready', 'failed')",
            name="ck_documents_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="uploaded")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)

    student: Mapped[Student] = relationship("Student", back_populates="documents")
    concepts: Mapped[list[Concept]] = relationship(
        "Concept", back_populates="document", cascade="all, delete-orphan", passive_deletes=True
    )
    edges: Mapped[list[Edge]] = relationship(
        "Edge", back_populates="document", cascade="all, delete-orphan", passive_deletes=True
    )
    quiz_sessions: Mapped[list[QuizSession]] = relationship(
        "QuizSession", back_populates="document", cascade="all, delete-orphan", passive_deletes=True
    )

    @validates("status")
    def _validate_status(self, _key: str, value: str) -> str:
        if value not in DOCUMENT_STATUSES:
            raise ValueError(f"Invalid document status: {value!r}")
        return value


class Concept(Base):
    """Extracted or seeded knowledge concept belonging to a document."""

    __tablename__ = "concepts"
    __table_args__ = (
        UniqueConstraint("document_id", "name", name="uq_concepts_document_name"),
        CheckConstraint(
            f"weight >= {MIN_CONCEPT_WEIGHT} AND weight <= {MAX_CONCEPT_WEIGHT}",
            name="ck_concepts_weight_range",
        ),
        Index("ix_concepts_document_id", "document_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=float(MIN_CONCEPT_WEIGHT))
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unit_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    learning_guide: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    document: Mapped[Document] = relationship("Document", back_populates="concepts")
    questions: Mapped[list[Question]] = relationship(
        "Question", back_populates="concept", cascade="all, delete-orphan", passive_deletes=True
    )
    mastery_rows: Mapped[list[Mastery]] = relationship(
        "Mastery", back_populates="concept", cascade="all, delete-orphan", passive_deletes=True
    )

    @validates("weight")
    def _validate_weight(self, _key: str, value: int | float) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Concept weight must be an integer 1..3, got {value!r}")
        numeric = float(value)
        if not numeric.is_integer() or not (MIN_CONCEPT_WEIGHT <= int(numeric) <= MAX_CONCEPT_WEIGHT):
            raise ValueError(
                f"Concept weight must be an integer between {MIN_CONCEPT_WEIGHT} and "
                f"{MAX_CONCEPT_WEIGHT}, got {value!r}"
            )
        return numeric


class Edge(Base):
    """Directed prerequisite edge: from_concept_id -> to_concept_id."""

    __tablename__ = "edges"
    __table_args__ = (
        CheckConstraint("from_concept_id != to_concept_id", name="ck_edges_no_self_loop"),
        UniqueConstraint(
            "document_id", "from_concept_id", "to_concept_id", name="uq_edges_doc_pair"
        ),
        Index("ix_edges_document_id", "document_id"),
        Index("ix_edges_from_concept_id", "from_concept_id"),
        Index("ix_edges_to_concept_id", "to_concept_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    from_concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False
    )
    to_concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False
    )

    document: Mapped[Document] = relationship("Document", back_populates="edges")


class Question(Base):
    """Multiple-choice question with misconception-mapped distractors."""

    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint("correct_idx >= 0 AND correct_idx <= 3", name="ck_questions_correct_idx"),
        CheckConstraint("difficulty >= 1 AND difficulty <= 3", name="ck_questions_difficulty"),
        Index("ix_questions_concept_id", "concept_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    correct_idx: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty_label: Mapped[str] = mapped_column(String(32), nullable=False, default="easy")
    question_type: Mapped[str] = mapped_column(String(32), nullable=False, default="mcq")
    answer_data: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    unit_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    misconceptions: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)

    concept: Mapped[Concept] = relationship("Concept", back_populates="questions")

    @validates("options")
    def _validate_options(self, _key: str, value: list[str]) -> list[str]:
        if not isinstance(value, list) or len(value) != 4:
            raise ValueError("Question options must be a list of exactly 4 strings.")
        return value

    @validates("correct_idx")
    def _validate_correct_idx(self, _key: str, value: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or not (0 <= value <= 3):
            raise ValueError(f"correct_idx must be an integer 0..3, got {value!r}")
        return value


class QuizSession(Base):
    """Adaptive quiz session with optional focus concept and active trace state."""

    __tablename__ = "quiz_sessions"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'finished')", name="ck_quiz_sessions_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    focus_concept_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="SET NULL"), nullable=True
    )
    trace_target_concept_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="SET NULL"), nullable=True
    )
    probe_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False, default=QUIZ_LENGTH)
    answered_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mode: Mapped[str] = mapped_column(String(32), nullable=False, default="full")
    unit_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    time_limit_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)

    student: Mapped[Student] = relationship("Student", back_populates="quiz_sessions")
    document: Mapped[Document] = relationship("Document", back_populates="quiz_sessions")
    attempts: Mapped[list[Attempt]] = relationship(
        "Attempt", back_populates="session", cascade="all, delete-orphan", passive_deletes=True
    )

    @validates("status")
    def _validate_status(self, _key: str, value: str) -> str:
        if value not in SESSION_STATUSES:
            raise ValueError(f"Invalid quiz session status: {value!r}")
        return value


class Attempt(Base):
    """Single answered question inside a quiz session."""

    __tablename__ = "attempts"
    __table_args__ = (
        UniqueConstraint("session_id", "question_id", name="uq_attempts_session_question"),
        Index("ix_attempts_student_concept", "student_id", "concept_id"),
        Index("ix_attempts_session_id", "session_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("quiz_sessions.id", ondelete="CASCADE"), nullable=False
    )
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False
    )
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), nullable=False
    )
    chosen_idx: Mapped[int] = mapped_column(Integer, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    time_taken_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    mastery_before: Mapped[float] = mapped_column(Float, nullable=False)
    mastery_after: Mapped[float] = mapped_column(Float, nullable=False)
    mistake_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    answer_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=utc_now)

    session: Mapped[QuizSession] = relationship("QuizSession", back_populates="attempts")


class Mastery(Base):
    """Per-student, per-concept mastery score and revision scheduling state."""

    __tablename__ = "mastery"
    __table_args__ = (Index("ix_mastery_student_next_review", "student_id", "next_review"),)

    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), primary_key=True
    )
    concept_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("concepts.id", ondelete="CASCADE"), primary_key=True
    )
    score: Mapped[float] = mapped_column(Float, nullable=False, default=DEFAULT_MASTERY)
    attempts_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    correct_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_reviewed: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    next_review: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)

    student: Mapped[Student] = relationship("Student", back_populates="mastery_rows")
    concept: Mapped[Concept] = relationship("Concept", back_populates="mastery_rows")


def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
    """Enable SQLite foreign key enforcement on new DB-API connections."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def configure_sqlite_foreign_keys(target_engine: Engine) -> None:
    """Enable SQLite PRAGMA foreign_keys=ON on every connection for cascade integrity."""
    if target_engine.dialect.name != "sqlite":
        return
    if not event.contains(target_engine, "connect", _set_sqlite_pragma):
        event.listen(target_engine, "connect", _set_sqlite_pragma)


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a configured SQLAlchemy engine for the given or configured DATABASE_URL."""
    url = database_url or settings.DATABASE_URL
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    db_engine = create_engine(url, connect_args=connect_args, future=True)
    configure_sqlite_foreign_keys(db_engine)
    return db_engine


engine: Engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session for FastAPI dependency injection."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_sqlite_columns(target_engine: Engine) -> None:
    """Safely add new upgrade columns to existing SQLite databases."""
    if target_engine.dialect.name != "sqlite":
        return
    migrations: dict[str, list[tuple[str, str]]] = {
        "concepts": [
            ("unit_name", "TEXT"),
            ("learning_guide", "JSON"),
        ],
        "questions": [
            ("difficulty_label", "VARCHAR(32) NOT NULL DEFAULT 'easy'"),
            ("question_type", "VARCHAR(32) NOT NULL DEFAULT 'mcq'"),
            ("answer_data", "JSON"),
            ("unit_name", "TEXT"),
            ("source_page", "INTEGER"),
            ("content_hash", "VARCHAR(64)"),
        ],
        "quiz_sessions": [
            ("mode", "VARCHAR(32) NOT NULL DEFAULT 'full'"),
            ("unit_name", "TEXT"),
            ("time_limit_seconds", "INTEGER"),
        ],
        "attempts": [
            ("answer_payload", "JSON"),
        ],
        "mastery": [
            ("completed", "BOOLEAN NOT NULL DEFAULT 0"),
            ("completed_at", "DATETIME"),
        ],
    }
    with target_engine.begin() as conn:
        for table, cols in migrations.items():
            existing = {
                row[1]
                for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            }
            for col_name, col_ddl in cols:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_ddl}"))


def init_db(target_engine: Engine | None = None) -> None:
    """Create all tables and ensure the demo student (id=1) exists."""
    bind_engine = target_engine or engine
    configure_sqlite_foreign_keys(bind_engine)
    Base.metadata.create_all(bind=bind_engine)
    _ensure_sqlite_columns(bind_engine)

    local_session_factory = sessionmaker(
        bind=bind_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    with local_session_factory() as db:
        demo_student = db.get(Student, DEMO_STUDENT_ID)
        if demo_student is None:
            db.add(Student(id=DEMO_STUDENT_ID, name=DEMO_STUDENT_NAME))
            db.commit()


def ensure_mastery_rows(db: Session, student_id: int, document_id: int) -> list[Mastery]:
    """Lazily create default mastery rows (score=0.5, attempts_count=0) for a document's concepts."""
    concept_ids = list(
        db.scalars(select(Concept.id).where(Concept.document_id == document_id).order_by(Concept.id))
    )
    if not concept_ids:
        return []

    existing_ids = set(
        db.scalars(
            select(Mastery.concept_id).where(
                Mastery.student_id == student_id,
                Mastery.concept_id.in_(concept_ids),
            )
        )
    )
    missing_ids = [cid for cid in concept_ids if cid not in existing_ids]
    if missing_ids:
        db.add_all(
            [
                Mastery(
                    student_id=student_id,
                    concept_id=cid,
                    score=DEFAULT_MASTERY,
                    attempts_count=0,
                    correct_streak=0,
                )
                for cid in missing_ids
            ]
        )
        db.commit()

    return list(
        db.scalars(
            select(Mastery)
            .where(Mastery.student_id == student_id, Mastery.concept_id.in_(concept_ids))
            .order_by(Mastery.concept_id)
        )
    )
