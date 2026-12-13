"""FastAPI routes for adaptive quiz start, multi-format grading, deduplication, and summary."""

from __future__ import annotations

import random
import re
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

try:
    from backend.adaptive import (
        ConceptInfo,
        ConceptState,
        QuestionInfo,
        SessionContext,
        TraceState,
        after_answer,
        difficulty_for,
        pick_first_concept,
    )
    from backend.config import RED_MAX, WEAK_THRESHOLD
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
    from backend.graph import ancestors, depth
    from backend.learning_content import normalize_text
    from backend.mastery import apply_attempt
    from backend.mastery import status as mastery_status
    from backend.scheduler import next_review_interval_days
    from backend.schemas import (
        ImprovedItemSchema,
        MasteryChangeSchema,
        NewlyRedItemSchema,
        QuizAnswerRequest,
        QuizAnswerResponse,
        QuizProgressSchema,
        QuizQuestionPublicSchema,
        QuizStartRequest,
        QuizStartResponse,
        QuizSummaryResponse,
        RootCausePathNodeSchema,
        RootCauseSchema,
        get_student_id,
        load_document_graph_context,
    )
except ImportError:
    from adaptive import (
        ConceptInfo,
        ConceptState,
        QuestionInfo,
        SessionContext,
        TraceState,
        after_answer,
        difficulty_for,
        pick_first_concept,
    )
    from config import RED_MAX, WEAK_THRESHOLD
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
    from graph import ancestors, depth
    from learning_content import normalize_text
    from mastery import apply_attempt
    from mastery import status as mastery_status
    from scheduler import next_review_interval_days
    from schemas import (
        ImprovedItemSchema,
        MasteryChangeSchema,
        NewlyRedItemSchema,
        QuizAnswerRequest,
        QuizAnswerResponse,
        QuizProgressSchema,
        QuizQuestionPublicSchema,
        QuizStartRequest,
        QuizStartResponse,
        QuizSummaryResponse,
        RootCausePathNodeSchema,
        RootCauseSchema,
        get_student_id,
        load_document_graph_context,
    )

router = APIRouter()


def _to_public_question(question: Question, concept_name: str) -> QuizQuestionPublicSchema:
    ans_data = question.answer_data or {}
    matching_prompts = ans_data.get("prompts") if question.question_type == "matching" else None
    matching_choices = ans_data.get("choices") if question.question_type == "matching" else None
    return QuizQuestionPublicSchema(
        id=question.id,
        concept_id=question.concept_id,
        concept_name=concept_name,
        text=question.text,
        options=list(question.options),
        difficulty=question.difficulty,
        difficulty_label=question.difficulty_label or "easy",
        question_type=question.question_type or "mcq",
        unit_name=question.unit_name,
        source_page=question.source_page,
        matching_prompts=matching_prompts,
        matching_choices=matching_choices,
    )


def _filter_questions_for_session(
    questions: list[Question],
    concepts: list[Concept],
    mastery_map: dict[int, Mastery],
    *,
    mode: str,
    concept_id: int | None,
    unit_name: str | None,
    difficulty_filter: str | None,
) -> list[Question]:
    pool = list(questions)
    if unit_name:
        unit_cids = {c.id for c in concepts if (c.unit_name or "") == unit_name}
        unit_pool = [q for q in pool if q.concept_id in unit_cids or q.unit_name == unit_name]
        if unit_pool:
            pool = unit_pool

    if mode == "weak" and concept_id is None:
        weak_cids = {
            cid for cid, m in mastery_map.items() if m.attempts_count > 0 and m.score < WEAK_THRESHOLD
        }
        if weak_cids:
            weak_pool = [q for q in pool if q.concept_id in weak_cids]
            if weak_pool:
                pool = weak_pool

    if difficulty_filter:
        diff_pool = [q for q in pool if (q.difficulty_label or "easy") == difficulty_filter]
        if diff_pool:
            pool = diff_pool

    return pool or questions


def _pick_question_for_concept(
    questions: list[Question],
    concept_id: int,
    target_difficulty: int,
    *,
    prior_answered_qids: set[int] | None = None,
    prior_hashes: set[str] | None = None,
    randomize: bool = False,
) -> Question | None:
    candidates = [q for q in questions if q.concept_id == concept_id]
    if not candidates:
        return None
    if prior_answered_qids or prior_hashes:
        unseen = [
            q
            for q in candidates
            if q.id not in (prior_answered_qids or set())
            and (not q.content_hash or q.content_hash not in (prior_hashes or set()))
        ]
        if unseen:
            candidates = unseen
    if randomize:
        matching = [q for q in candidates if q.difficulty == target_difficulty]
        return random.choice(matching or candidates)
    return min(candidates, key=lambda q: (abs(q.difficulty - target_difficulty), q.difficulty, q.id))


def _grade_answer(question: Question, body: QuizAnswerRequest) -> tuple[bool, int, str]:
    """Grade MCQ, multi-select, true/false, fill-blank, numerical, and matching answers."""
    qtype = question.question_type or "mcq"
    ans_data = question.answer_data or {}
    correct_display = ans_data.get("display_answer") or question.options[question.correct_idx]

    if qtype == "multi_select" and body.chosen_indices is not None:
        expected = set(ans_data.get("correct_indices") or [question.correct_idx])
        chosen = {int(i) for i in body.chosen_indices}
        is_ok = chosen == expected
        first_chosen = sorted(chosen)[0] if chosen else question.correct_idx
        correct_display = ", ".join(question.options[i] for i in sorted(expected) if 0 <= i < 4)
        return is_ok, first_chosen, correct_display

    if qtype in ("fill_blank", "short_answer") and body.text_answer is not None:
        norm = normalize_text(body.text_answer)
        accepted = [normalize_text(a) for a in (ans_data.get("accepted_answers") or []) if a]
        accepted.append(normalize_text(question.options[question.correct_idx]))
        is_ok = bool(norm) and any(norm == acc or (len(norm) >= 4 and norm in acc) for acc in accepted)
        return is_ok, (question.correct_idx if is_ok else (question.correct_idx + 1) % 4), correct_display

    if qtype == "numerical" and body.text_answer is not None:
        raw = body.text_answer.strip()
        target_val = ans_data.get("numeric_value")
        tol = float(ans_data.get("tolerance") or 0.05)
        is_ok = False
        if target_val is not None:
            m = re.search(r"-?\d+(?:\.\d+)?", raw)
            if m:
                is_ok = abs(float(m.group(0)) - float(target_val)) <= tol
        if not is_ok and normalize_text(raw) == normalize_text(correct_display):
            is_ok = True
        return is_ok, (question.correct_idx if is_ok else (question.correct_idx + 1) % 4), correct_display

    if qtype == "matching" and body.matching_pairs is not None:
        expected_pairs: dict[str, str] = ans_data.get("pairs") or {}
        is_ok = bool(expected_pairs) and all(
            normalize_text(body.matching_pairs.get(k, "")) == normalize_text(v)
            for k, v in expected_pairs.items()
        )
        correct_display = "; ".join(f"{k} -> {v}" for k, v in expected_pairs.items())
        return is_ok, (question.correct_idx if is_ok else (question.correct_idx + 1) % 4), correct_display

    chosen_idx = 0 if body.chosen_idx is None else body.chosen_idx
    return chosen_idx == question.correct_idx, chosen_idx, correct_display


@router.post("/quiz/start", response_model=QuizStartResponse)
async def quiz_start(
    body: QuizStartRequest,
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> QuizStartResponse:
    """Start an adaptive quiz session and return the first question (without correct_idx)."""
    doc = db.scalar(
        select(Document).where(Document.id == body.document_id, Document.student_id == student_id)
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

    ensure_mastery_rows(db, student_id, doc.id)
    concepts, _edges, concept_map, mastery_map, graph = load_document_graph_context(
        db, student_id, doc.id
    )
    if not concepts:
        raise HTTPException(
            status_code=409,
            detail={"code": "NOT_READY", "message": "Document has no concepts yet."},
        )

    if body.concept_id is not None and body.concept_id not in concept_map:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Concept not found in this document."},
        )

    all_questions = list(
        db.scalars(
            select(Question)
            .where(Question.concept_id.in_([c.id for c in concepts]))
            .order_by(Question.concept_id.asc(), Question.difficulty.asc(), Question.id.asc())
        )
    )
    if not all_questions:
        raise HTTPException(
            status_code=409,
            detail={"code": "NOT_READY", "message": "No questions are available for this document."},
        )

    questions = _filter_questions_for_session(
        all_questions,
        concepts,
        mastery_map,
        mode=body.mode,
        concept_id=body.concept_id,
        unit_name=body.unit_name,
        difficulty_filter=body.difficulty_filter,
    )

    # Track student's prior attempted questions in this document to prevent repetition
    prior_attempts = list(
        db.scalars(
            select(Attempt).where(
                Attempt.student_id == student_id,
                Attempt.concept_id.in_([c.id for c in concepts]),
            )
        )
    )
    prior_qids = {a.question_id for a in prior_attempts}
    q_by_id = {q.id: q for q in all_questions}
    prior_hashes = {
        q_by_id[qid].content_hash
        for qid in prior_qids
        if qid in q_by_id and q_by_id[qid].content_hash
    }

    concepts_info = {
        c.id: ConceptInfo(id=c.id, weight=float(c.weight), depth=depth(graph, c.id))
        for c in concepts
    }
    states = {
        c.id: ConceptState(
            score=float(mastery_map[c.id].score),
            attempts_count=int(mastery_map[c.id].attempts_count),
        )
        for c in concepts
        if c.id in mastery_map
    }
    questions_info = [
        QuestionInfo(id=q.id, concept_id=q.concept_id, difficulty=q.difficulty)
        for q in questions
    ]

    if body.concept_id is not None:
        first_cid = body.concept_id
    elif body.mode == "random":
        first_cid = random.choice(list({q.concept_id for q in questions}))
    else:
        first_cid = pick_first_concept(concepts_info, states, questions_info)
        if first_cid is None:
            raise HTTPException(
                status_code=409,
                detail={"code": "NOT_READY", "message": "No questions are available for this document."},
            )

    first_state = states.get(first_cid, ConceptState(score=0.5, attempts_count=0))
    first_question = _pick_question_for_concept(
        questions,
        first_cid,
        difficulty_for(first_state.score),
        prior_answered_qids=None if body.mode == "weak" else prior_qids,
        prior_hashes=None if body.mode == "weak" else prior_hashes,
        randomize=body.mode == "random",
    )
    if first_question is None:
        raise HTTPException(
            status_code=409,
            detail={"code": "NOT_READY", "message": "No questions available for the selected concept."},
        )

    if body.total_questions is not None:
        effective_total = body.total_questions
    elif body.concept_id is not None:
        relevant_cids = ancestors(graph, body.concept_id) | {body.concept_id}
        effective_total = max(1, sum(1 for q in questions if q.concept_id in relevant_cids))
    else:
        effective_total = max(1, len(questions))

    session = QuizSession(
        student_id=student_id,
        document_id=doc.id,
        focus_concept_id=body.concept_id,
        trace_target_concept_id=None,
        probe_count=0,
        status="active",
        total_questions=effective_total,
        answered_count=0,
        mode=body.mode,
        unit_name=body.unit_name,
        time_limit_seconds=body.time_limit_seconds,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return QuizStartResponse(
        session_id=session.id,
        progress=QuizProgressSchema(answered=0, total=session.total_questions),
        question=_to_public_question(first_question, concept_map[first_cid].name),
        mode=session.mode,
        time_limit_seconds=session.time_limit_seconds,
    )


@router.post("/quiz/answer", response_model=QuizAnswerResponse)
async def quiz_answer(
    body: QuizAnswerRequest,
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> QuizAnswerResponse:
    """Record an answer, update mastery/schedule, run root-cause trace, and return next question."""
    session = db.scalar(
        select(QuizSession).where(
            QuizSession.id == body.session_id,
            QuizSession.student_id == student_id,
        )
    )
    if session is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Quiz session not found."},
        )
    if session.status == "finished":
        raise HTTPException(
            status_code=422,
            detail={"code": "VALIDATION_ERROR", "message": "Quiz session is already finished."},
        )

    question = db.get(Question, body.question_id)
    if question is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Question not found."},
        )
    concept = db.get(Concept, question.concept_id)
    if concept is None or concept.document_id != session.document_id:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Question does not belong to this session document."},
        )

    duplicate = db.scalar(
        select(Attempt).where(
            Attempt.session_id == session.id,
            Attempt.question_id == question.id,
        )
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "This question has already been answered in this session.",
            },
        )

    ensure_mastery_rows(db, student_id, session.document_id)
    mastery_row = db.get(Mastery, (student_id, concept.id))
    if mastery_row is None:
        mastery_row = Mastery(student_id=student_id, concept_id=concept.id)
        db.add(mastery_row)
        db.flush()

    now = utc_now()
    is_correct, graded_idx, correct_answer_text = _grade_answer(question, body)
    before_score = float(mastery_row.score)
    after_score, new_attempts, new_streak = apply_attempt(
        before_score,
        int(mastery_row.attempts_count),
        int(mastery_row.correct_streak),
        int(question.difficulty),
        is_correct,
    )

    mastery_row.score = after_score
    mastery_row.attempts_count = new_attempts
    mastery_row.correct_streak = new_streak
    mastery_row.last_reviewed = now
    if after_score < WEAK_THRESHOLD:
        mastery_row.next_review = now
    else:
        interval_days = next_review_interval_days(after_score, new_streak)
        mastery_row.next_review = now + timedelta(days=interval_days)

    misconception: str | None = None
    if not is_correct:
        misc_map = question.misconceptions or {}
        misconception = (
            misc_map.get(str(graded_idx))
            or misc_map.get(graded_idx)  # type: ignore[arg-type]
            or "Review this concept and its prerequisites before retrying."
        )

    if is_correct:
        mistake_type = None
    elif body.time_taken_ms < 3000:
        mistake_type = "careless"
    elif misconception:
        mistake_type = "conceptual"
    else:
        mistake_type = None

    attempt = Attempt(
        session_id=session.id,
        student_id=student_id,
        question_id=question.id,
        concept_id=concept.id,
        chosen_idx=graded_idx,
        is_correct=is_correct,
        time_taken_ms=body.time_taken_ms,
        mastery_before=before_score,
        mastery_after=after_score,
        mistake_type=mistake_type,
        answer_payload={
            "chosen_indices": body.chosen_indices,
            "text_answer": body.text_answer,
            "matching_pairs": body.matching_pairs,
        }
        if (body.chosen_indices is not None or body.text_answer is not None or body.matching_pairs is not None)
        else None,
        created_at=now,
    )
    db.add(attempt)
    session.answered_count += 1
    db.flush()

    session_attempts = list(
        db.scalars(
            select(Attempt)
            .where(Attempt.session_id == session.id)
            .order_by(Attempt.id.asc())
        )
    )
    consecutive_on_concept = 0
    for past in reversed(session_attempts):
        if past.concept_id == concept.id:
            consecutive_on_concept += 1
        else:
            break

    concepts, _edges, concept_map, mastery_map, graph = load_document_graph_context(
        db, student_id, session.document_id
    )
    raw_questions = list(
        db.scalars(
            select(Question)
            .where(Question.concept_id.in_([c.id for c in concepts]))
            .order_by(Question.concept_id.asc(), Question.difficulty.asc(), Question.id.asc())
        )
    )
    all_questions = _filter_questions_for_session(
        raw_questions,
        concepts,
        mastery_map,
        mode=session.mode or "full",
        concept_id=session.focus_concept_id,
        unit_name=session.unit_name,
        difficulty_filter=None,
    )
    question_map = {q.id: q for q in all_questions}

    # Deduplicate by content_hash within the current session
    answered_qids = {a.question_id for a in session_attempts}
    answered_hashes = {
        question_map[qid].content_hash
        for qid in answered_qids
        if qid in question_map and question_map[qid].content_hash
    }
    excluded_qids = set(answered_qids)
    for q in all_questions:
        if q.id not in excluded_qids and q.content_hash and q.content_hash in answered_hashes:
            excluded_qids.add(q.id)

    concepts_info = {
        c.id: ConceptInfo(id=c.id, weight=float(c.weight), depth=depth(graph, c.id))
        for c in concepts
    }
    states = {
        c.id: ConceptState(
            score=float(mastery_map[c.id].score),
            attempts_count=int(mastery_map[c.id].attempts_count),
        )
        for c in concepts
        if c.id in mastery_map
    }
    questions_info = [
        QuestionInfo(id=q.id, concept_id=q.concept_id, difficulty=q.difficulty)
        for q in all_questions
    ]

    trace_state = (
        TraceState(
            target_id=session.trace_target_concept_id,
            probe_count=int(session.probe_count),
        )
        if session.trace_target_concept_id is not None
        else None
    )

    adaptive_res = after_answer(
        graph,
        concepts_info,
        states,
        questions_info,
        SessionContext(
            answered_question_ids=excluded_qids,
            last_concept_id=concept.id,
            consecutive_on_concept=consecutive_on_concept,
            last_difficulty=question.difficulty,
            trace=trace_state,
        ),
        is_correct=is_correct,
        total_questions=session.total_questions,
        focus_concept_id=session.focus_concept_id,
    )

    if adaptive_res.trace is not None:
        session.trace_target_concept_id = adaptive_res.trace.target_id
        session.probe_count = adaptive_res.trace.probe_count
    else:
        session.trace_target_concept_id = None
        session.probe_count = 0

    if adaptive_res.finished:
        session.status = "finished"
        session.finished_at = now

    db.commit()

    root_cause_payload: RootCauseSchema | None = None
    if not is_correct and adaptive_res.root_cause is not None:
        rc_cid = adaptive_res.root_cause.concept_id
        rc_concept = concept_map[rc_cid]
        rc_mastery = mastery_map[rc_cid]
        root_cause_payload = RootCauseSchema(
            concept_id=rc_cid,
            name=rc_concept.name,
            mastery=round(float(rc_mastery.score), 4),
            status=mastery_status(float(rc_mastery.score), int(rc_mastery.attempts_count)),  # type: ignore[arg-type]
            path=[
                RootCausePathNodeSchema(id=pid, name=concept_map[pid].name)
                for pid in adaptive_res.root_cause.path
                if pid in concept_map
            ],
        )

    next_q_payload: QuizQuestionPublicSchema | None = None
    if not adaptive_res.finished and adaptive_res.next_question_id is not None:
        next_q = question_map.get(adaptive_res.next_question_id)
        if next_q is not None:
            next_q_payload = _to_public_question(next_q, concept_map[next_q.concept_id].name)

    if is_correct:
        rec_action = (
            "Great work — continue to the next concept."
            if after_score >= 0.7
            else f"Keep practicing {concept.name} to reach mastery."
        )
    elif root_cause_payload is not None:
        rec_action = f"Review {root_cause_payload.name} first, then retry {concept.name}."
    else:
        rec_action = f"Open the learning guide for {concept.name} and review common mistakes."

    return QuizAnswerResponse(
        is_correct=is_correct,
        correct_idx=question.correct_idx,
        correct_answer_text=correct_answer_text,
        explanation=question.explanation,
        misconception=misconception,
        mastery=MasteryChangeSchema(
            concept_id=concept.id,
            before=round(before_score, 4),
            after=round(after_score, 4),
            status=mastery_status(after_score, new_attempts),  # type: ignore[arg-type]
        ),
        root_cause=root_cause_payload,
        progress=QuizProgressSchema(
            answered=session.answered_count,
            total=session.total_questions,
        ),
        finished=adaptive_res.finished,
        next_question=next_q_payload,
        related_concept=RootCausePathNodeSchema(id=concept.id, name=concept.name),
        recommended_action=rec_action,
    )


@router.get("/quiz/{session_id}/summary", response_model=QuizSummaryResponse)
async def quiz_summary(
    session_id: int,
    student_id: int = Depends(get_student_id),
    db: Session = Depends(get_db),
) -> QuizSummaryResponse:
    """Return score, tested concept count, newly weak concepts, and improved concepts."""
    session = db.scalar(
        select(QuizSession).where(
            QuizSession.id == session_id,
            QuizSession.student_id == student_id,
        )
    )
    if session is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "NOT_FOUND", "message": "Quiz session not found."},
        )

    attempts = list(
        db.scalars(
            select(Attempt)
            .where(Attempt.session_id == session.id)
            .order_by(Attempt.id.asc())
        )
    )
    concepts = list(
        db.scalars(select(Concept).where(Concept.document_id == session.document_id))
    )
    concept_map = {c.id: c for c in concepts}

    grouped: dict[int, list[Attempt]] = {}
    for attempt in attempts:
        grouped.setdefault(attempt.concept_id, []).append(attempt)

    newly_red: list[NewlyRedItemSchema] = []
    improved: list[ImprovedItemSchema] = []
    for cid, c_attempts in grouped.items():
        first_before = float(c_attempts[0].mastery_before)
        last_after = float(c_attempts[-1].mastery_after)
        cname = concept_map[cid].name if cid in concept_map else f"Concept {cid}"
        if last_after < RED_MAX and first_before >= RED_MAX:
            newly_red.append(
                NewlyRedItemSchema(id=cid, name=cname, mastery=round(last_after, 4))
            )
        elif last_after > first_before:
            improved.append(
                ImprovedItemSchema(
                    id=cid,
                    name=cname,
                    before=round(first_before, 4),
                    after=round(last_after, 4),
                )
            )

    correct_count = sum(1 for a in attempts if a.is_correct)
    return QuizSummaryResponse(
        session_id=session.id,
        document_id=session.document_id,
        score={"correct": correct_count, "total": len(attempts)},
        concepts_tested=len(grouped),
        newly_red=newly_red,
        improved=improved,
    )
