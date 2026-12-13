"""Unit tests for adaptive question selection and root-cause trace mode (T09)."""

from __future__ import annotations

import pytest

from backend.adaptive import (
    ConceptInfo,
    ConceptState,
    QuestionInfo,
    RootCauseResult,
    SessionContext,
    TraceState,
    after_answer,
    difficulty_for,
    pick_first_concept,
)
from backend.config import MAX_CONSECUTIVE_ON_CONCEPT, MAX_PROBES
from backend.graph import build_graph, depth
from backend.mastery import apply_attempt


def _make_section_10_setup():
    """Build the doc 06 section 10 graph, concepts, states, and 3 questions per concept."""
    concept_ids = [1, 3, 4, 5]
    edges = [(1, 3), (3, 4), (5, 4)]
    g = build_graph(concept_ids, edges)
    concepts = {
        cid: ConceptInfo(id=cid, weight=1.0, depth=depth(g, cid))
        for cid in concept_ids
    }
    states = {cid: ConceptState(score=0.5, attempts_count=0) for cid in concept_ids}
    questions: list[QuestionInfo] = []
    qid = 1
    for cid in concept_ids:
        for diff in (1, 2, 3):
            questions.append(QuestionInfo(id=qid, concept_id=cid, difficulty=diff))
            qid += 1
    return g, concepts, states, questions


def _q_lookup(questions: list[QuestionInfo]) -> dict[int, QuestionInfo]:
    return {q.id: q for q in questions}


def _find_q(questions: list[QuestionInfo], concept_id: int, difficulty: int) -> QuestionInfo:
    for q in questions:
        if q.concept_id == concept_id and q.difficulty == difficulty:
            return q
    raise AssertionError(f"Missing question for concept={concept_id}, diff={difficulty}")


def test_difficulty_for_and_pick_first_concept() -> None:
    """difficulty_for and pick_first_concept follow doc 06 section 6 rules."""
    assert difficulty_for(0.39) == 1
    assert difficulty_for(0.40) == 2
    assert difficulty_for(0.69) == 2
    assert difficulty_for(0.70) == 3
    assert difficulty_for(0.50, after_wrong_no_trace=True, previous_difficulty=3) == 2
    assert difficulty_for(0.50, after_wrong_no_trace=True, previous_difficulty=1) == 1

    # Depths: [0, 1, 2, 2] -> median 1.5 -> closest to 1.5 are depth 1 (id=2) and depth 2 (ids 3,4)
    concepts = {
        1: ConceptInfo(id=1, weight=3.0, depth=0),
        2: ConceptInfo(id=2, weight=1.0, depth=1),
        3: ConceptInfo(id=3, weight=2.0, depth=2),
        4: ConceptInfo(id=4, weight=3.0, depth=2),
    }
    states = {cid: ConceptState(0.5, 0) for cid in concepts}
    # |1 - 1.5| == 0.5 == |2 - 1.5|; tie-break higher weight picks id=4 (weight 3)
    assert pick_first_concept(concepts, states) == 4


def test_section_10_full_scenario_all_wrong() -> None:
    """Full doc 06 section 10 scenario: Projectile Motion -> Vector Components -> Vectors."""
    g, concepts, states, questions = _make_section_10_setup()
    qmap = _q_lookup(questions)

    # Step 1: Q1 on Projectile Motion (4), difficulty 2, WRONG
    q1 = _find_q(questions, 4, 2)
    s4, a4, _ = apply_attempt(states[4].score, states[4].attempts_count, 0, q1.difficulty, False)
    states[4] = ConceptState(s4, a4)
    assert s4 == pytest.approx(0.3125, abs=0.001)

    res1 = after_answer(
        g,
        concepts,
        states,
        questions,
        SessionContext(
            answered_question_ids={q1.id},
            last_concept_id=4,
            consecutive_on_concept=1,
            last_difficulty=q1.difficulty,
            trace=None,
        ),
        is_correct=False,
    )
    assert res1.root_cause is None
    assert res1.trace == TraceState(target_id=4, probe_count=1)
    assert res1.next_concept_id == 3  # Vector Components (direct unknown prerequisite, lower id than 5)
    q2 = qmap[res1.next_question_id]
    assert q2.difficulty == 1
    assert not res1.finished

    # Step 2: Q2 on Vector Components (3), difficulty 1, WRONG
    s3, a3, _ = apply_attempt(states[3].score, states[3].attempts_count, 0, q2.difficulty, False)
    states[3] = ConceptState(s3, a3)
    assert s3 == pytest.approx(0.2698, abs=0.001)

    res2 = after_answer(
        g,
        concepts,
        states,
        questions,
        SessionContext(
            answered_question_ids={q1.id, q2.id},
            last_concept_id=3,
            consecutive_on_concept=1,
            last_difficulty=q2.difficulty,
            trace=res1.trace,
        ),
        is_correct=False,
    )
    assert res2.root_cause == RootCauseResult(concept_id=3, path=[3, 4])
    assert res2.trace == TraceState(target_id=4, probe_count=2)
    assert res2.next_concept_id == 1  # Vectors
    q3 = qmap[res2.next_question_id]
    assert q3.difficulty == 1

    # Step 3: Q3 on Vectors (1), difficulty 1, WRONG -> confirmed root cause, trace ends!
    s1, a1, _ = apply_attempt(states[1].score, states[1].attempts_count, 0, q3.difficulty, False)
    states[1] = ConceptState(s1, a1)
    assert s1 == pytest.approx(0.2698, abs=0.001)

    res3 = after_answer(
        g,
        concepts,
        states,
        questions,
        SessionContext(
            answered_question_ids={q1.id, q2.id, q3.id},
            last_concept_id=1,
            consecutive_on_concept=1,
            last_difficulty=q3.difficulty,
            trace=res2.trace,
        ),
        is_correct=False,
    )
    assert res3.root_cause == RootCauseResult(concept_id=1, path=[1, 3, 4])
    assert res3.trace is None  # trace ended
    assert states[5].attempts_count == 0  # Kinematics Equations stayed untested
    # Step 4: next question is easier question on Vectors (1); diff 1 was seen -> fallback to diff 2
    assert res3.next_concept_id == 1
    q4 = qmap[res3.next_question_id]
    assert q4.id not in {q1.id, q2.id, q3.id}
    assert q4.difficulty == 2


def test_section_10_alternate_branch_q3_correct() -> None:
    """Alternate doc 06 sec 10 branch: Q3 on Vectors is CORRECT -> root cause stays Vector Components."""
    g, concepts, states, questions = _make_section_10_setup()
    qmap = _q_lookup(questions)

    q1 = _find_q(questions, 4, 2)
    s4, a4, _ = apply_attempt(states[4].score, states[4].attempts_count, 0, 2, False)
    states[4] = ConceptState(s4, a4)
    res1 = after_answer(
        g, concepts, states, questions,
        SessionContext({q1.id}, 4, 1, 2, None),
        is_correct=False,
    )
    q2 = qmap[res1.next_question_id]

    s3, a3, _ = apply_attempt(states[3].score, states[3].attempts_count, 0, 1, False)
    states[3] = ConceptState(s3, a3)
    res2 = after_answer(
        g, concepts, states, questions,
        SessionContext({q1.id, q2.id}, 3, 1, 1, res1.trace),
        is_correct=False,
    )
    q3 = qmap[res2.next_question_id]
    assert q3.concept_id == 1

    # Q3 on Vectors answered CORRECT -> Vectors becomes ok (>=0.5), root cause confirmed as 3!
    s1, a1, _ = apply_attempt(states[1].score, states[1].attempts_count, 0, 1, True)
    states[1] = ConceptState(s1, a1)
    assert s1 >= 0.5

    res3 = after_answer(
        g, concepts, states, questions,
        SessionContext({q1.id, q2.id, q3.id}, 1, 1, 1, res2.trace),
        is_correct=True,
    )
    assert res3.root_cause == RootCauseResult(concept_id=3, path=[3, 4])
    assert res3.trace is None
    # Follow-up easier question on Vector Components (3); diff 1 was seen -> diff 2
    assert res3.next_concept_id == 3
    assert qmap[res3.next_question_id].difficulty == 2


def test_trace_termination_probe_cap_and_target_correct() -> None:
    """Trace terminates when probe_count >= MAX_PROBES or trace_target is answered correctly."""
    # Chain of 6 concepts: 1 -> 2 -> 3 -> 4 -> 5 -> 6 (all unknown except target)
    ids = [1, 2, 3, 4, 5, 6]
    edges = [(1, 2), (2, 3), (3, 4), (4, 5), (5, 6)]
    g = build_graph(ids, edges)
    concepts = {cid: ConceptInfo(cid, 1.0, depth(g, cid)) for cid in ids}
    states = {cid: ConceptState(0.5, 0) for cid in ids}
    questions = [
        QuestionInfo(id=cid * 10 + d, concept_id=cid, difficulty=d)
        for cid in ids
        for d in (1, 2, 3)
    ]

    # Probe cap: trace target=6, probe_count already MAX_PROBES
    states[6] = ConceptState(0.3, 1)
    states[5] = ConceptState(0.6, 1)
    res_cap = after_answer(
        g, concepts, states, questions,
        SessionContext({62, 51}, 5, 1, 1, TraceState(target_id=6, probe_count=MAX_PROBES)),
        is_correct=True,
    )
    assert res_cap.trace is None
    assert res_cap.next_question_id is not None

    # Target answered correctly while trace active
    states[5] = ConceptState(0.5, 0)
    states[6] = ConceptState(0.6, 2)
    res_target_ok = after_answer(
        g, concepts, states, questions,
        SessionContext({62, 61}, 6, 2, 1, TraceState(target_id=6, probe_count=1)),
        is_correct=True,
    )
    assert res_target_ok.trace is None
    assert res_target_ok.next_question_id is not None


def test_adaptive_never_repeats_and_max_3_consecutive_on_concept() -> None:
    """Adaptive selection never repeats a question and never exceeds 3 consecutive on a concept."""
    g = build_graph([1, 2], [(1, 2)])
    concepts = {1: ConceptInfo(1, 1.0, 0), 2: ConceptInfo(2, 1.0, 1)}
    states = {1: ConceptState(0.5, 0), 2: ConceptState(0.5, 0)}
    # Give concept 1 five medium questions so score stays < GREEN_MIN or consecutive cap forces switch
    questions = [
        QuestionInfo(id=10 + i, concept_id=1, difficulty=2) for i in range(5)
    ] + [
        QuestionInfo(id=20 + i, concept_id=2, difficulty=2) for i in range(5)
    ]
    qmap = _q_lookup(questions)

    answered: set[int] = set()
    # Start on concept 1, answer 3 times correctly (with difficulty 2, score after 3 answers:
    # 0.5 -> 0.6125 -> 0.683 -> 0.728, OR keep score < 0.7 by using diff 1 for a lower score)
    # Use score=0.45, diff=2 -> 0.57 -> 0.65 -> stays < 0.7 after 2, wait let's force 3 consecutive
    states[1] = ConceptState(0.1, 1)
    last_cid = 1
    consecutive = 0
    last_diff = 2

    seen_sequence: list[int] = []
    for step in range(4):
        qid = 10 + step if step == 0 else next_qid
        q = qmap[qid]
        assert q.id not in answered
        answered.add(q.id)
        seen_sequence.append(q.concept_id)
        consecutive = consecutive + 1 if q.concept_id == last_cid else 1
        last_cid = q.concept_id
        last_diff = q.difficulty

        # Keep score below GREEN_MIN so only the consecutive cap forces switching off concept 1
        states[q.concept_id] = ConceptState(0.45, states[q.concept_id].attempts_count + 1)
        res = after_answer(
            g, concepts, states, questions,
            SessionContext(answered, last_cid, consecutive, last_diff, None),
            is_correct=True,
        )
        assert not res.finished
        assert res.next_question_id not in answered
        if consecutive == MAX_CONSECUTIVE_ON_CONCEPT:
            assert res.next_concept_id == 2
        next_qid = res.next_question_id

    assert len(answered) == len(set(answered))
    assert seen_sequence[:3] == [1, 1, 1]
    assert seen_sequence[3] == 2
