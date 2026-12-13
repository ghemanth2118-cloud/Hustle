"""Pure deterministic adaptive question selection and root-cause trace mode."""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from statistics import median

import networkx as nx

try:
    from backend.config import (
        GREEN_MIN,
        MAX_CONSECUTIVE_ON_CONCEPT,
        MAX_PROBES,
        QUIZ_LENGTH,
        RED_MAX,
    )
    from backend.graph import classify, find_root_cause, is_root_confirmed, unknown_ancestors
except ImportError:
    from config import (
        GREEN_MIN,
        MAX_CONSECUTIVE_ON_CONCEPT,
        MAX_PROBES,
        QUIZ_LENGTH,
        RED_MAX,
    )
    from graph import classify, find_root_cause, is_root_confirmed, unknown_ancestors


@dataclass(frozen=True)
class ConceptInfo:
    """Static concept metadata needed by adaptive selection."""

    id: int
    weight: float
    depth: int


@dataclass(frozen=True)
class ConceptState:
    """Current student mastery state for a concept."""

    score: float
    attempts_count: int


@dataclass(frozen=True)
class QuestionInfo:
    """Question metadata needed for adaptive selection."""

    id: int
    concept_id: int
    difficulty: int


@dataclass(frozen=True)
class TraceState:
    """Active root-cause trace state."""

    target_id: int
    probe_count: int = 0


@dataclass(frozen=True)
class SessionContext:
    """Session progress context reflecting all answered questions including the latest."""

    answered_question_ids: frozenset[int] | set[int]
    last_concept_id: int | None
    consecutive_on_concept: int
    last_difficulty: int | None
    trace: TraceState | None = None


@dataclass(frozen=True)
class RootCauseResult:
    """Identified root-cause concept and shortest prerequisite path to target."""

    concept_id: int
    path: list[int]


@dataclass(frozen=True)
class AdaptiveResult:
    """Deterministic output of after_answer."""

    next_concept_id: int | None
    next_question_id: int | None
    trace: TraceState | None
    root_cause: RootCauseResult | None
    finished: bool


def difficulty_for(
    score: float,
    *,
    after_wrong_no_trace: bool = False,
    previous_difficulty: int | None = None,
) -> int:
    """Return target question difficulty (1..3) for a mastery score or post-wrong fallback."""
    if after_wrong_no_trace and previous_difficulty is not None:
        return max(1, previous_difficulty - 1)
    if score < RED_MAX:
        return 1
    if score < GREEN_MIN:
        return 2
    return 3


def pick_first_concept(
    concepts: Sequence[ConceptInfo] | Mapping[int, ConceptInfo],
    states: Mapping[int, ConceptState],
    questions: Sequence[QuestionInfo] | None = None,
) -> int | None:
    """Pick the unknown concept with depth closest to median depth (tie: weight desc, id asc)."""
    concept_list = list(concepts.values()) if isinstance(concepts, Mapping) else list(concepts)
    if not concept_list:
        return None

    available_concept_ids: set[int] | None = None
    if questions is not None:
        available_concept_ids = {q.concept_id for q in questions}
        concept_list = [c for c in concept_list if c.id in available_concept_ids]
        if not concept_list:
            return None

    med_depth = median(c.depth for c in concept_list)
    unknown = [
        c
        for c in concept_list
        if states.get(c.id, ConceptState(0.5, 0)).attempts_count == 0
    ]
    if unknown:
        chosen = min(unknown, key=lambda c: (abs(c.depth - med_depth), -c.weight, c.id))
        return chosen.id

    weakest = min(
        concept_list,
        key=lambda c: (states.get(c.id, ConceptState(0.5, 0)).score, -c.weight, c.id),
    )
    return weakest.id


def _unseen_questions_for_concept(
    concept_id: int,
    questions: Sequence[QuestionInfo],
    answered_ids: set[int] | frozenset[int],
) -> list[QuestionInfo]:
    return [
        q for q in questions if q.concept_id == concept_id and q.id not in answered_ids
    ]


def _pick_unseen_question(
    concept_id: int,
    target_difficulty: int,
    questions: Sequence[QuestionInfo],
    answered_ids: set[int] | frozenset[int],
) -> QuestionInfo | None:
    candidates = _unseen_questions_for_concept(concept_id, questions, answered_ids)
    if not candidates:
        return None
    return min(
        candidates,
        key=lambda q: (abs(q.difficulty - target_difficulty), q.difficulty, q.id),
    )


def _bfs_ancestor_distances(graph: nx.DiGraph, start: int) -> dict[int, int]:
    """Compute shortest reverse-edge distance from start to all reachable ancestors."""
    distances: dict[int, int] = {}
    queue: deque[tuple[int, int]] = deque([(start, 0)])
    visited = {start}
    while queue:
        node, dist = queue.popleft()
        for pred in graph.predecessors(node):
            if pred not in visited:
                visited.add(pred)
                distances[pred] = dist + 1
                queue.append((pred, dist + 1))
    return distances


def _pick_probe(
    graph: nx.DiGraph,
    candidate_id: int,
    concepts: Mapping[int, ConceptInfo],
    states: Mapping[int, ConceptState],
    questions: Sequence[QuestionInfo],
    answered_ids: set[int] | frozenset[int],
    blocked_concept_id: int | None,
) -> tuple[int, QuestionInfo] | None:
    """Pick the best unknown ancestor probe (direct first, else nearest BFS; weight desc, id asc)."""
    unknown_ids = unknown_ancestors(graph, candidate_id, states)
    if not unknown_ids:
        return None

    distances = _bfs_ancestor_distances(graph, candidate_id)
    eligible: list[tuple[int, float, int, QuestionInfo]] = []
    for anc_id in unknown_ids:
        if anc_id == blocked_concept_id:
            continue
        q = _pick_unseen_question(anc_id, 1, questions, answered_ids)
        if q is None:
            continue
        info = concepts[anc_id]
        eligible.append((distances[anc_id], -info.weight, anc_id, q))

    if not eligible:
        return None

    _, _, chosen_cid, chosen_q = min(eligible, key=lambda item: (item[0], item[1], item[2]))
    return chosen_cid, chosen_q


def _prerequisites_all_ok(
    graph: nx.DiGraph, concept_id: int, states: Mapping[int, ConceptState]
) -> bool:
    for prereq_id in graph.predecessors(concept_id):
        st = states.get(prereq_id, ConceptState(0.5, 0))
        if classify(st.score, st.attempts_count) != "ok":
            return False
    return True


def _pick_next_normal_question(
    graph: nx.DiGraph,
    concepts: Mapping[int, ConceptInfo],
    states: Mapping[int, ConceptState],
    questions: Sequence[QuestionInfo],
    context: SessionContext,
    is_correct: bool,
    focus_concept_id: int | None,
) -> tuple[int, QuestionInfo] | None:
    """Select next concept + unseen question under doc 06 section 6 rules."""
    answered_ids = context.answered_question_ids
    last_cid = context.last_concept_id
    blocked_cid = (
        last_cid
        if last_cid is not None and context.consecutive_on_concept >= MAX_CONSECUTIVE_ON_CONCEPT
        else None
    )

    if focus_concept_id is not None:
        if focus_concept_id == blocked_cid:
            return None
        focus_score = states[focus_concept_id].score
        target_diff = (
            context.last_difficulty
            if is_correct and last_cid == focus_concept_id and context.last_difficulty is not None
            else difficulty_for(
                focus_score,
                after_wrong_no_trace=not is_correct and last_cid == focus_concept_id,
                previous_difficulty=context.last_difficulty,
            )
        )
        q = _pick_unseen_question(focus_concept_id, target_diff, questions, answered_ids)
        return (focus_concept_id, q) if q is not None else None

    # Stay on same concept if answered correctly and not yet green (within consecutive cap)
    if (
        is_correct
        and last_cid is not None
        and last_cid != blocked_cid
        and states[last_cid].score < GREEN_MIN
    ):
        same_diff = (
            context.last_difficulty
            if context.last_difficulty is not None
            else difficulty_for(states[last_cid].score)
        )
        q = _pick_unseen_question(last_cid, same_diff, questions, answered_ids)
        if q is not None:
            return last_cid, q

    # Move to best unknown concept whose prerequisites are all ok, preferring higher depth
    unknown_ready: list[tuple[int, float, int, QuestionInfo]] = []
    for cid, info in concepts.items():
        if cid == blocked_cid:
            continue
        st = states.get(cid, ConceptState(0.5, 0))
        if st.attempts_count != 0:
            continue
        if not _prerequisites_all_ok(graph, cid, states):
            continue
        q = _pick_unseen_question(cid, difficulty_for(st.score), questions, answered_ids)
        if q is not None:
            unknown_ready.append((-info.depth, -info.weight, cid, q))

    if unknown_ready:
        _, _, chosen_cid, chosen_q = min(unknown_ready, key=lambda item: (item[0], item[1], item[2]))
        return chosen_cid, chosen_q

    # Fallback: weakest concept with unseen questions (respecting consecutive limit)
    weakest_candidates: list[tuple[float, float, int, QuestionInfo]] = []
    for cid, info in concepts.items():
        if cid == blocked_cid:
            continue
        st = states.get(cid, ConceptState(0.5, 0))
        q = _pick_unseen_question(cid, difficulty_for(st.score), questions, answered_ids)
        if q is not None:
            weakest_candidates.append((st.score, -info.weight, cid, q))

    if weakest_candidates:
        _, _, chosen_cid, chosen_q = min(
            weakest_candidates, key=lambda item: (item[0], item[1], item[2])
        )
        return chosen_cid, chosen_q

    return None


def after_answer(
    graph: nx.DiGraph,
    concepts: Mapping[int, ConceptInfo],
    states: Mapping[int, ConceptState],
    questions: Sequence[QuestionInfo],
    context: SessionContext,
    is_correct: bool,
    *,
    total_questions: int = QUIZ_LENGTH,
    focus_concept_id: int | None = None,
) -> AdaptiveResult:
    """Compute updated trace state, root cause, and next question after an answer."""
    if context.last_concept_id is None:
        raise ValueError("SessionContext.last_concept_id must be set to the just-answered concept.")

    answered_ids = context.answered_question_ids
    answered_cid = context.last_concept_id
    blocked_cid = (
        answered_cid if context.consecutive_on_concept >= MAX_CONSECUTIVE_ON_CONCEPT else None
    )

    trace = context.trace
    if trace is None and not is_correct:
        trace = TraceState(target_id=answered_cid, probe_count=0)

    root_cause: RootCauseResult | None = None
    trace_ended = False

    if trace is not None:
        rc = find_root_cause(graph, trace.target_id, states)
        if rc is not None:
            root_cause = RootCauseResult(concept_id=rc[0], path=rc[1])

        candidate_id = root_cause.concept_id if root_cause is not None else trace.target_id
        confirmed = root_cause is not None and is_root_confirmed(graph, root_cause.concept_id, states)
        no_unknown = len(unknown_ancestors(graph, candidate_id, states)) == 0
        cap_reached = trace.probe_count >= MAX_PROBES
        target_correct = answered_cid == trace.target_id and is_correct

        if confirmed or no_unknown or cap_reached or target_correct:
            trace_ended = True
            saved_target_id = trace.target_id
            trace = None
        else:
            saved_target_id = trace.target_id
    else:
        saved_target_id = answered_cid

    # Stop immediately if question budget reached or no unseen questions exist
    if len(answered_ids) >= total_questions or not any(
        q.id not in answered_ids for q in questions
    ):
        return AdaptiveResult(
            next_concept_id=None,
            next_question_id=None,
            trace=trace,
            root_cause=root_cause,
            finished=True,
        )

    # Continue active trace by selecting next probe
    if trace is not None:
        candidate_id = root_cause.concept_id if root_cause is not None else trace.target_id
        probe_choice = _pick_probe(
            graph, candidate_id, concepts, states, questions, answered_ids, blocked_cid
        )
        if probe_choice is not None:
            probe_cid, probe_q = probe_choice
            return AdaptiveResult(
                next_concept_id=probe_cid,
                next_question_id=probe_q.id,
                trace=TraceState(target_id=trace.target_id, probe_count=trace.probe_count + 1),
                root_cause=root_cause,
                finished=False,
            )
        # No unknown ancestor with unseen questions remains: end trace and fall through
        trace_ended = True
        trace = None

    # After trace ends, ask one easier question on root cause (if any) or target (unless target was just answered correctly with no root cause)
    if trace_ended:
        if answered_cid == saved_target_id and is_correct and root_cause is None:
            follow_up_cid = None
        else:
            follow_up_cid = root_cause.concept_id if root_cause is not None else saved_target_id

        if follow_up_cid is not None and follow_up_cid != blocked_cid:
            if follow_up_cid == answered_cid and not is_correct and context.last_difficulty is not None:
                easier_diff = max(1, context.last_difficulty - 1)
            else:
                easier_diff = max(1, difficulty_for(states[follow_up_cid].score) - 1)
            follow_up_q = _pick_unseen_question(
                follow_up_cid, easier_diff, questions, answered_ids
            )
            if follow_up_q is not None:
                return AdaptiveResult(
                    next_concept_id=follow_up_cid,
                    next_question_id=follow_up_q.id,
                    trace=None,
                    root_cause=root_cause,
                    finished=False,
                )

    normal_choice = _pick_next_normal_question(
        graph, concepts, states, questions, context, is_correct, focus_concept_id
    )
    if normal_choice is None:
        return AdaptiveResult(
            next_concept_id=None,
            next_question_id=None,
            trace=None,
            root_cause=root_cause,
            finished=True,
        )

    next_cid, next_q = normal_choice
    return AdaptiveResult(
        next_concept_id=next_cid,
        next_question_id=next_q.id,
        trace=None,
        root_cause=root_cause,
        finished=False,
    )
