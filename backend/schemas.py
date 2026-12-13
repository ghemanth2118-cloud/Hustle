"""Pydantic request/response schemas and shared route helpers for Hustle API."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

try:
    from backend.config import DEMO_STUDENT_ID, QUIZ_LENGTH
    from backend.db import Concept, Edge, Mastery, get_db
    from backend.graph import build_graph
    from backend.seed.loader import ensure_student_exists
except ImportError:
    from config import DEMO_STUDENT_ID, QUIZ_LENGTH
    from db import Concept, Edge, Mastery, get_db
    from graph import build_graph
    from seed.loader import ensure_student_exists


def format_utc_iso(dt: datetime) -> str:
    """Format a datetime as UTC ISO 8601 with trailing 'Z'."""
    utc_dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    return utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def get_student_id(
    x_student_id: int | None = Header(default=DEMO_STUDENT_ID, alias="X-Student-Id"),
    db: Session = Depends(get_db),
) -> int:
    """Resolve and ensure the active student from X-Student-Id header (default 1)."""
    student_id = DEMO_STUDENT_ID if x_student_id is None else x_student_id
    if student_id < 1:
        raise HTTPException(
            status_code=422,
            detail={"code": "VALIDATION_ERROR", "message": "X-Student-Id must be >= 1."},
        )
    ensure_student_exists(db, student_id)
    db.commit()
    return student_id


def load_document_graph_context(db: Session, student_id: int, document_id: int):
    """Load concepts, edges, mastery rows, and NetworkX DAG for a document."""
    concepts = list(
        db.scalars(
            select(Concept)
            .where(Concept.document_id == document_id)
            .order_by(Concept.order_index.asc(), Concept.id.asc())
        )
    )
    edges = list(
        db.scalars(
            select(Edge).where(Edge.document_id == document_id).order_by(Edge.id.asc())
        )
    )
    concept_ids = [c.id for c in concepts]
    mastery_rows = (
        list(
            db.scalars(
                select(Mastery).where(
                    Mastery.student_id == student_id,
                    Mastery.concept_id.in_(concept_ids),
                )
            )
        )
        if concept_ids
        else []
    )
    graph = build_graph(concept_ids, [(e.from_concept_id, e.to_concept_id) for e in edges])
    concept_map = {c.id: c for c in concepts}
    mastery_map = {m.concept_id: m for m in mastery_rows}
    return concepts, edges, concept_map, mastery_map, graph


# --- Document & Graph Schemas ---


class UploadResponse(BaseModel):
    document_id: int
    status: str


class DemoLoadResponse(BaseModel):
    document_id: int
    status: str


class DocumentItemSchema(BaseModel):
    id: int
    title: str
    subject: str | None
    status: str
    concept_count: int
    created_at: str


class DocumentsResponse(BaseModel):
    documents: list[DocumentItemSchema]


class DocumentStatusResponse(BaseModel):
    document_id: int
    status: str
    step: str
    progress: float
    error_message: str | None


class GraphNodeSchema(BaseModel):
    id: int
    name: str
    description: str
    mastery: float
    status: Literal["untested", "red", "yellow", "green"]
    attempts: int
    prerequisite_ids: list[int]
    unit_name: str | None = None
    source_page: int | None = None
    completed: bool = False
    learning_status: Literal["not_started", "in_progress", "completed", "needs_revision"] = "not_started"
    accuracy: float | None = None


class ConceptGuideRelatedSchema(BaseModel):
    id: int
    name: str
    status: str


class ConceptGuideResponse(BaseModel):
    concept_id: int
    document_id: int
    name: str
    description: str
    unit_name: str | None = None
    source_page: int | None = None
    mastery: float
    status: Literal["untested", "red", "yellow", "green"]
    learning_status: Literal["not_started", "in_progress", "completed", "needs_revision"]
    completed: bool
    attempts: int
    accuracy: float | None = None
    prerequisites: list[ConceptGuideRelatedSchema]
    downstream: list[ConceptGuideRelatedSchema]
    guide: dict[str, Any]


class ConceptCompleteResponse(BaseModel):
    concept_id: int
    completed: bool
    learning_status: Literal["not_started", "in_progress", "completed", "needs_revision"]


class GraphEdgeSchema(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_id: int = Field(..., alias="from", serialization_alias="from")
    to: int


class DocumentGraphResponse(BaseModel):
    document_id: int
    nodes: list[GraphNodeSchema]
    edges: list[GraphEdgeSchema]


# --- Quiz Schemas ---


class QuizStartRequest(BaseModel):
    document_id: int
    concept_id: int | None = None
    total_questions: int | None = Field(default=None, ge=1, le=200)
    mode: Literal["topic", "unit", "full", "random", "weak", "exam", "timed"] = "full"
    unit_name: str | None = None
    difficulty_filter: Literal["beginner", "easy", "intermediate", "advanced", "expert"] | None = None
    time_limit_seconds: int | None = Field(default=None, ge=30, le=7200)


class QuizProgressSchema(BaseModel):
    answered: int
    total: int


class QuizQuestionPublicSchema(BaseModel):
    id: int
    concept_id: int
    concept_name: str
    text: str
    options: list[str]
    difficulty: int
    difficulty_label: str = "easy"
    question_type: str = "mcq"
    unit_name: str | None = None
    source_page: int | None = None
    matching_prompts: list[str] | None = None
    matching_choices: list[str] | None = None


class QuizStartResponse(BaseModel):
    session_id: int
    progress: QuizProgressSchema
    question: QuizQuestionPublicSchema
    mode: str = "full"
    time_limit_seconds: int | None = None


class QuizAnswerRequest(BaseModel):
    session_id: int
    question_id: int
    chosen_idx: int | None = Field(default=None, ge=0, le=3)
    chosen_indices: list[int] | None = None
    text_answer: str | None = None
    matching_pairs: dict[str, str] | None = None
    time_taken_ms: int = Field(..., ge=0)


class MasteryChangeSchema(BaseModel):
    concept_id: int
    before: float
    after: float
    status: Literal["untested", "red", "yellow", "green"]


class RootCausePathNodeSchema(BaseModel):
    id: int
    name: str


class RootCauseSchema(BaseModel):
    concept_id: int
    name: str
    mastery: float
    status: Literal["untested", "red", "yellow", "green"]
    path: list[RootCausePathNodeSchema]


class QuizAnswerResponse(BaseModel):
    is_correct: bool
    correct_idx: int
    correct_answer_text: str | None = None
    explanation: str
    misconception: str | None
    mastery: MasteryChangeSchema
    root_cause: RootCauseSchema | None
    progress: QuizProgressSchema
    finished: bool
    next_question: QuizQuestionPublicSchema | None
    related_concept: RootCausePathNodeSchema | None = None
    recommended_action: str | None = None


class NewlyRedItemSchema(BaseModel):
    id: int
    name: str
    mastery: float


class ImprovedItemSchema(BaseModel):
    id: int
    name: str
    before: float
    after: float


class QuizSummaryResponse(BaseModel):
    session_id: int
    document_id: int
    score: dict[str, int]
    concepts_tested: int
    newly_red: list[NewlyRedItemSchema]
    improved: list[ImprovedItemSchema]


# --- Gaps, Revision, Dashboard Schemas ---


class GapRootCauseSchema(BaseModel):
    concept_id: int
    name: str
    mastery: float


class GapItemSchema(BaseModel):
    concept_id: int
    name: str
    mastery: float
    status: Literal["untested", "red", "yellow", "green"]
    root_cause: GapRootCauseSchema | None
    mistake_type: str | None
    suggested_action: str


class GapsResponse(BaseModel):
    document_id: int
    gaps: list[GapItemSchema]


class RevisionTodayItemSchema(BaseModel):
    concept_id: int
    name: str
    mastery: float
    status: Literal["untested", "red", "yellow", "green"]
    due_at: str
    reason: str
    estimated_minutes: int


class RevisionUpcomingItemSchema(BaseModel):
    concept_id: int
    name: str
    due_at: str
    status: Literal["untested", "red", "yellow", "green"]
    estimated_minutes: int


class RevisionResponse(BaseModel):
    today: list[RevisionTodayItemSchema]
    upcoming: list[RevisionUpcomingItemSchema]


class CompleteRevisionResponse(BaseModel):
    concept_id: int
    next_review: str


class DashboardReadinessSchema(BaseModel):
    value: int
    label: str


class DashboardCountsSchema(BaseModel):
    green: int
    yellow: int
    red: int
    untested: int


class MasteryTrendPointSchema(BaseModel):
    date: str
    average: float


class RecentActivitySchema(BaseModel):
    type: str
    text: str
    at: str


class UnitPerformanceSchema(BaseModel):
    unit_name: str
    accuracy: float
    attempts: int
    mastery_avg: float
    concepts_count: int


class ConceptPerformanceSchema(BaseModel):
    concept_id: int
    name: str
    unit_name: str | None = None
    mastery: float
    status: str
    attempts: int
    accuracy: float | None = None
    completed: bool = False


class DifficultyAccuracySchema(BaseModel):
    difficulty: str
    attempts: int
    correct: int
    accuracy: float


class DashboardResponse(BaseModel):
    readiness: DashboardReadinessSchema
    counts: DashboardCountsSchema
    streak_days: int
    today_tasks: int
    mastery_trend: list[MasteryTrendPointSchema]
    recent_activity: list[RecentActivitySchema]
    accuracy: float = 0.0
    total_attempts: int = 0
    correct_attempts: int = 0
    completion_percent: float = 0.0
    unit_performance: list[UnitPerformanceSchema] = Field(default_factory=list)
    concept_performance: list[ConceptPerformanceSchema] = Field(default_factory=list)
    difficulty_accuracy: list[DifficultyAccuracySchema] = Field(default_factory=list)
    strongest_concepts: list[ConceptPerformanceSchema] = Field(default_factory=list)
    weakest_concepts: list[ConceptPerformanceSchema] = Field(default_factory=list)
    revision_due: list[ConceptPerformanceSchema] = Field(default_factory=list)

