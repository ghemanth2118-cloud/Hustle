"""FastAPI routes for gap analysis, revision scheduling, and dashboard metrics."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

try:
    from backend.config import REVIEW_INTERVAL_YELLOW_DAYS, WEAK_THRESHOLD
    from backend.db import (
        Attempt,
        Concept,
        Document,
        Mastery,
        Question,
        QuizSession,
        ensure_mastery_rows,
        get_db,
        utc_now,
    )
    from backend.graph import find_root_cause
    from backend.mastery import readiness as compute_readiness
    from backend.mastery import status as mastery_status
    from backend.scheduler import (
        RevisionConcept,
        build_revision_lists,
        revision_complete_interval_days,
        streak_days,
    )
    from backend.schemas import (
        CompleteRevisionResponse,
        ConceptPerformanceSchema,
        DashboardCountsSchema,
        DashboardReadinessSchema,
        DashboardResponse,
        DifficultyAccuracySchema,
        GapItemSchema,
        GapRootCauseSchema,
        GapsResponse,
        MasteryTrendPointSchema,
        RecentActivitySchema,
        RevisionResponse,
        RevisionTodayItemSchema,
        RevisionUpcomingItemSchema,
        UnitPerformanceSchema,
        format_utc_iso,
        get_student_id,
        load_document_graph_context,
    )
except ImportError:
    from config import REVIEW_INTERVAL_YELLOW_DAYS, WEAK_THRESHOLD
    from db import (
        Attempt,
        Concept,
        Document,
        Mastery,
        Question,
        QuizSession,
        ensure_mastery_rows,
        get_db,
        utc_now,
    )
    from graph import find_root_cause
    from mastery import readiness as compute_readiness
    from mastery import status as mastery_status
    from scheduler import (
        RevisionConcept,
        build_revision_lists,
        revision_complete_interval_days,
        streak_days,
    )
    from schemas import (
        CompleteRevisionResponse,
        ConceptPerformanceSchema,
        DashboardCountsSchema,
        DashboardReadinessSchema,
        DashboardResponse,
        DifficultyAccuracySchema,
        GapItemSchema,
        GapRootCauseSchema,
        GapsResponse,
        MasteryTrendPointSchema,
        RecentActivitySchema,
        RevisionResponse,
        RevisionTodayItemSchema,
        RevisionUpcomingItemSchema,
        UnitPerformanceSchema,
        format_utc_iso,
        get_student_id,
        load_document_graph_context,
    )

router = APIRouter()


def _compute_blocking_counts(
    db: Session,
    student_id: int,
    document_ids: list[int],
) -> dict[int, int]:
    """Count how many weak concepts in each document trace back to each root-cause concept."""
    blocking: dict[int, int] = defaultdict(int)
    for doc_id in document_ids:
        concepts, _edges, _cmap, mastery_map, graph = load_document_graph_context(
            db, student_id, doc_id
        )
        for c in concepts:
            m = mastery_map.get(c.id)
            if m is None or m.attempts_count <= 0 or m.score >= WEAK_THRESHOLD:
                continue
            rc = find_root_cause(graph, c.id, mastery_map)
            if rc is not None:
                blocking[rc[0]] += 1
    return blocking


def _scoped_ready_documents(
    db: Session,
    student_id: int,
    document_id: int | None,
) -> list[Document]:
    if document_id is not None:
        doc = db.scalar(
            select(Document).where(Document.id == document_id, Document.student_id == student_id)
        )
        if doc is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "NOT_FOUND", "message": "Document not found."},
            )
        return [doc]
    return list(
        db.scalars(
            select(Document)
            .where(Document.student_id == student_id, Document.status == "ready")
            .order_by(Document.created_at.desc(), Document.id.desc())
        )
    )


@router.get("/gaps/{document_id}", response_model=GapsResponse)
async def get_gaps(
    document_id: int,
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> GapsResponse:
    """Return weak/red concepts for a document along with their root cause and suggested action."""
    doc = db.scalar(
        select(Document).where(Document.id == document_id, Document.student_id == student_id)
    )
    if doc is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Document not found."},
        )

    ensure_mastery_rows(db, student_id, document_id)
    concepts, _edges, concept_map, mastery_map, graph = load_document_graph_context(
        db, student_id, document_id
    )

    wrong_attempts = list(
        db.scalars(
            select(Attempt)
            .where(
                Attempt.student_id == student_id,
                Attempt.concept_id.in_([c.id for c in concepts]) if concepts else False,
                Attempt.is_correct.is_(False),
            )
            .order_by(Attempt.id.desc())
        )
    )
    latest_mistake_by_concept: dict[int, str | None] = {}
    for att in wrong_attempts:
        if att.concept_id not in latest_mistake_by_concept:
            latest_mistake_by_concept[att.concept_id] = att.mistake_type

    gap_items: list[GapItemSchema] = []
    for concept in concepts:
        m = mastery_map.get(concept.id)
        if m is None or m.attempts_count <= 0:
            continue
        st = mastery_status(float(m.score), int(m.attempts_count))
        if st != "red" and float(m.score) >= WEAK_THRESHOLD:
            continue

        rc = find_root_cause(graph, concept.id, mastery_map)
        if rc is not None:
            root_id = rc[0]
            root_concept = concept_map[root_id]
            root_mastery = mastery_map[root_id]
            root_obj = GapRootCauseSchema(
                concept_id=root_id,
                name=root_concept.name,
                mastery=round(float(root_mastery.score), 4),
            )
            suggested = f"Review {root_concept.name} first, then retry {concept.name}."
        else:
            root_obj = None
            suggested = f"Review {concept.name} and retry easier questions."

        gap_items.append(
            GapItemSchema(
                concept_id=concept.id,
                name=concept.name,
                mastery=round(float(m.score), 4),
                status=st,  # type: ignore[arg-type]
                root_cause=root_obj,
                mistake_type=latest_mistake_by_concept.get(concept.id),
                suggested_action=suggested,
            )
        )

    gap_items.sort(key=lambda g: (g.mastery, g.concept_id))
    return GapsResponse(document_id=document_id, gaps=gap_items)


@router.get("/revision", response_model=RevisionResponse)
async def get_revision(
    document_id: int | None = Query(default=None),
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> RevisionResponse:
    """Return today's and upcoming revision tasks sorted by root-cause impact and mastery."""
    docs = _scoped_ready_documents(db, student_id, document_id)
    if not docs:
        return RevisionResponse(today=[], upcoming=[])

    doc_ids = [d.id for d in docs]
    for doc_id in doc_ids:
        ensure_mastery_rows(db, student_id, doc_id)

    concepts = list(
        db.scalars(
            select(Concept)
            .where(Concept.document_id.in_(doc_ids))
            .order_by(Concept.id.asc())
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
    mastery_map = {m.concept_id: m for m in mastery_rows}
    blocking_counts = _compute_blocking_counts(db, student_id, doc_ids)

    rev_inputs = [
        RevisionConcept(
            concept_id=c.id,
            name=c.name,
            score=float(mastery_map[c.id].score),
            attempts_count=int(mastery_map[c.id].attempts_count),
            next_review=mastery_map[c.id].next_review,
            blocking_count=blocking_counts.get(c.id, 0),
        )
        for c in concepts
        if c.id in mastery_map
    ]

    scheduled = build_revision_lists(rev_inputs, now=utc_now())
    return RevisionResponse(
        today=[
            RevisionTodayItemSchema(
                concept_id=item["concept_id"],
                name=item["name"],
                mastery=round(float(item["mastery"]), 4),
                status=item["status"],
                due_at=format_utc_iso(item["due_at"]),
                reason=item["reason"],
                estimated_minutes=item["estimated_minutes"],
            )
            for item in scheduled["today"]
        ],
        upcoming=[
            RevisionUpcomingItemSchema(
                concept_id=item["concept_id"],
                name=item["name"],
                due_at=format_utc_iso(item["due_at"]),
                status=item["status"],
                estimated_minutes=item["estimated_minutes"],
            )
            for item in scheduled["upcoming"]
        ],
    )


@router.post("/revision/{concept_id}/complete", response_model=CompleteRevisionResponse)
async def complete_revision(
    concept_id: int,
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> CompleteRevisionResponse:
    """Mark a concept reviewed and schedule its next_review without changing mastery score."""
    concept = db.get(Concept, concept_id)
    if concept is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Concept not found."},
        )
    doc = db.get(Document, concept.document_id)
    if doc is None or doc.student_id != student_id:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Concept not found."},
        )

    ensure_mastery_rows(db, student_id, doc.id)
    mastery_row = db.get(Mastery, (student_id, concept_id))
    if mastery_row is None:
        mastery_row = Mastery(student_id=student_id, concept_id=concept_id)
        db.add(mastery_row)
        db.flush()

    st = mastery_status(float(mastery_row.score), int(mastery_row.attempts_count))
    days = (
        revision_complete_interval_days(st)
        if st in ("red", "yellow", "green")
        else REVIEW_INTERVAL_YELLOW_DAYS
    )
    now = utc_now()
    mastery_row.last_reviewed = now
    mastery_row.next_review = now + timedelta(days=days)
    db.commit()

    return CompleteRevisionResponse(
        concept_id=concept_id,
        next_review=format_utc_iso(mastery_row.next_review),
    )


@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    document_id: int | None = Query(default=None),
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> DashboardResponse:
    """Return readiness estimate, status counts, streak, today tasks, trend, and recent activity."""
    docs = _scoped_ready_documents(db, student_id, document_id)
    doc_ids = [d.id for d in docs]
    for doc_id in doc_ids:
        ensure_mastery_rows(db, student_id, doc_id)

    concepts = (
        list(
            db.scalars(
                select(Concept)
                .where(Concept.document_id.in_(doc_ids))
                .order_by(Concept.id.asc())
            )
        )
        if doc_ids
        else []
    )
    concept_ids = [c.id for c in concepts]
    concept_map = {c.id: c for c in concepts}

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
    mastery_map = {m.concept_id: m for m in mastery_rows}

    counts = {"green": 0, "yellow": 0, "red": 0, "untested": 0}
    readiness_items: list[tuple[float, int, float]] = []
    for c in concepts:
        m = mastery_map.get(c.id)
        score = float(m.score) if m is not None else 0.5
        attempts_count = int(m.attempts_count) if m is not None else 0
        counts[mastery_status(score, attempts_count)] += 1
        readiness_items.append((score, attempts_count, float(c.weight)))

    readiness_res = compute_readiness(readiness_items)

    now = utc_now()
    blocking_counts = _compute_blocking_counts(db, student_id, doc_ids) if doc_ids else {}
    rev_inputs = [
        RevisionConcept(
            concept_id=c.id,
            name=c.name,
            score=float(mastery_map[c.id].score),
            attempts_count=int(mastery_map[c.id].attempts_count),
            next_review=mastery_map[c.id].next_review,
            blocking_count=blocking_counts.get(c.id, 0),
        )
        for c in concepts
        if c.id in mastery_map
    ]
    today_tasks = len(build_revision_lists(rev_inputs, now=now)["today"])

    # Streak, mastery trend, and activity
    attempts_query = select(Attempt).where(Attempt.student_id == student_id)
    if concept_ids:
        attempts_query = attempts_query.where(Attempt.concept_id.in_(concept_ids))
    elif document_id is not None:
        attempts_query = attempts_query.where(Attempt.id < 0)

    attempts = list(db.scalars(attempts_query.order_by(Attempt.created_at.asc(), Attempt.id.asc())))

    activity_dates: list[datetime] = [a.created_at for a in attempts]
    for m in mastery_rows:
        if m.last_reviewed is not None:
            activity_dates.append(m.last_reviewed)
    current_streak = streak_days(activity_dates, today=now)

    trend_buckets: dict[str, list[float]] = defaultdict(list)
    for a in attempts:
        day_key = format_utc_iso(a.created_at)[:10]
        trend_buckets[day_key].append(float(a.mastery_after))

    mastery_trend = [
        MasteryTrendPointSchema(
            date=day,
            average=round(sum(vals) / len(vals), 4),
        )
        for day, vals in sorted(trend_buckets.items())[-7:]
    ]

    activity_entries: list[tuple[str, RecentActivitySchema]] = []

    sessions_query = select(QuizSession).where(
        QuizSession.student_id == student_id,
        QuizSession.status == "finished",
    )
    if doc_ids:
        sessions_query = sessions_query.where(QuizSession.document_id.in_(doc_ids))
    elif document_id is not None:
        sessions_query = sessions_query.where(QuizSession.id < 0)

    finished_sessions = list(
        db.scalars(sessions_query.order_by(QuizSession.finished_at.desc(), QuizSession.id.desc()).limit(5))
    )
    for sess in finished_sessions:
        sess_attempts = list(db.scalars(select(Attempt).where(Attempt.session_id == sess.id)))
        correct_n = sum(1 for a in sess_attempts if a.is_correct)
        total_n = len(sess_attempts)
        ts = format_utc_iso(sess.finished_at or sess.started_at)
        activity_entries.append(
            (
                ts,
                RecentActivitySchema(
                    type="quiz",
                    text=f"Finished quiz: {correct_n}/{total_n}",
                    at=ts,
                ),
            )
        )

    for m in mastery_rows:
        if m.last_reviewed is not None and m.concept_id in concept_map:
            ts = format_utc_iso(m.last_reviewed)
            activity_entries.append(
                (
                    ts,
                    RecentActivitySchema(
                        type="revision",
                        text=f"Reviewed {concept_map[m.concept_id].name}",
                        at=ts,
                    ),
                )
            )

    doc_concept_counts = defaultdict(int)
    for c in concepts:
        doc_concept_counts[c.document_id] += 1
    for doc in docs[:5]:
        ts = format_utc_iso(doc.created_at)
        activity_entries.append(
            (
                ts,
                RecentActivitySchema(
                    type="upload",
                    text=f"Mapped {doc.title} ({doc_concept_counts.get(doc.id, 0)} concepts)",
                    at=ts,
                ),
            )
        )

    activity_entries.sort(key=lambda item: item[0], reverse=True)
    recent_activity = [item[1] for item in activity_entries[:8]]

    # Real DB-backed performance analytics
    total_attempts = len(attempts)
    correct_attempts = sum(1 for a in attempts if a.is_correct)
    overall_accuracy = round((correct_attempts / total_attempts) * 100.0, 1) if total_attempts else 0.0

    attempts_by_cid: dict[int, list[Attempt]] = defaultdict(list)
    for a in attempts:
        attempts_by_cid[a.concept_id].append(a)

    completed_count = 0
    concept_perf: list[ConceptPerformanceSchema] = []
    unit_buckets: dict[str, list[ConceptPerformanceSchema]] = defaultdict(list)
    for c in concepts:
        m = mastery_map.get(c.id)
        score = float(m.score) if m is not None else 0.5
        att_n = int(m.attempts_count) if m is not None else 0
        comp = bool(m.completed) if m is not None else False
        st = mastery_status(score, att_n)
        if comp or st == "green":
            completed_count += 1
        c_atts = attempts_by_cid.get(c.id, [])
        c_acc = (
            round((sum(1 for a in c_atts if a.is_correct) / len(c_atts)) * 100.0, 1)
            if c_atts
            else None
        )
        cp = ConceptPerformanceSchema(
            concept_id=c.id,
            name=c.name,
            unit_name=c.unit_name,
            mastery=round(score, 4),
            status=st,
            attempts=att_n,
            accuracy=c_acc,
            completed=comp,
        )
        concept_perf.append(cp)
        unit_buckets[c.unit_name or "General"].append(cp)

    completion_percent = round((completed_count / len(concepts)) * 100.0, 1) if concepts else 0.0

    unit_performance: list[UnitPerformanceSchema] = []
    for u_name, items in unit_buckets.items():
        u_cids = {i.concept_id for i in items}
        u_atts = [a for a in attempts if a.concept_id in u_cids]
        u_acc = round((sum(1 for a in u_atts if a.is_correct) / len(u_atts)) * 100.0, 1) if u_atts else 0.0
        u_mastery_avg = round(sum(i.mastery for i in items) / len(items), 4) if items else 0.5
        unit_performance.append(
            UnitPerformanceSchema(
                unit_name=u_name,
                accuracy=u_acc,
                attempts=len(u_atts),
                mastery_avg=u_mastery_avg,
                concepts_count=len(items),
            )
        )

    q_ids = list({a.question_id for a in attempts})
    q_diff_map: dict[int, str] = {}
    if q_ids:
        for q in db.scalars(select(Question).where(Question.id.in_(q_ids))):
            q_diff_map[q.id] = q.difficulty_label or "easy"

    diff_buckets: dict[str, list[bool]] = defaultdict(list)
    for a in attempts:
        dlabel = q_diff_map.get(a.question_id, "easy")
        diff_buckets[dlabel].append(bool(a.is_correct))

    difficulty_accuracy = [
        DifficultyAccuracySchema(
            difficulty=dlabel,
            attempts=len(diff_buckets[dlabel]),
            correct=sum(1 for ok in diff_buckets[dlabel] if ok),
            accuracy=round((sum(1 for ok in diff_buckets[dlabel] if ok) / len(diff_buckets[dlabel])) * 100.0, 1),
        )
        for dlabel in ("beginner", "easy", "intermediate", "advanced", "expert")
        if diff_buckets.get(dlabel)
    ]

    tested_perf = [cp for cp in concept_perf if cp.attempts > 0]
    strongest_concepts = sorted(tested_perf, key=lambda x: (-x.mastery, -(x.accuracy or 0.0)))[:5]
    weakest_concepts = sorted(tested_perf, key=lambda x: (x.mastery, x.accuracy or 0.0))[:5]
    revision_due = [
        cp for cp in concept_perf if cp.attempts > 0 and cp.mastery < WEAK_THRESHOLD
    ]

    return DashboardResponse(
        readiness=DashboardReadinessSchema(value=readiness_res["value"], label="estimate"),
        counts=DashboardCountsSchema(**counts),
        streak_days=current_streak,
        today_tasks=today_tasks,
        mastery_trend=mastery_trend,
        recent_activity=recent_activity,
        accuracy=overall_accuracy,
        total_attempts=total_attempts,
        correct_attempts=correct_attempts,
        completion_percent=completion_percent,
        unit_performance=unit_performance,
        concept_performance=concept_perf,
        difficulty_accuracy=difficulty_accuracy,
        strongest_concepts=strongest_concepts,
        weakest_concepts=weakest_concepts,
        revision_due=revision_due,
    )

