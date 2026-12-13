"""Unit tests validating the Kinematics offline seed dataset."""

from __future__ import annotations

from backend.graph import build_graph, remove_cycles
from backend.seed.kinematics_data import SEED_CONCEPTS, SEED_QUESTIONS


def test_seed_concepts_edges_and_questions_valid() -> None:
    """Seed dataset has 12-15 concepts, acyclic prerequisite edges, and 3+ valid MCQs each."""
    assert 12 <= len(SEED_CONCEPTS) <= 15

    names = [c["name"] for c in SEED_CONCEPTS]
    assert len(names) == len(set(names))
    name_to_idx = {name: i for i, name in enumerate(names)}

    raw_edges: list[tuple[int, int]] = []
    for c in SEED_CONCEPTS:
        assert 1 <= int(c["weight"]) <= 3
        for prereq in c["prerequisites"]:
            assert prereq in name_to_idx
            raw_edges.append((name_to_idx[prereq], name_to_idx[c["name"]]))

    kept, dropped = remove_cycles(raw_edges)
    assert dropped == []
    assert len(kept) == len(raw_edges)
    graph = build_graph(range(len(SEED_CONCEPTS)), kept)
    assert graph.number_of_nodes() == len(SEED_CONCEPTS)

    for name in names:
        qs = SEED_QUESTIONS.get(name, [])
        assert len(qs) >= 3
        difficulties = {q["difficulty"] for q in qs}
        assert {1, 2, 3}.issubset(difficulties)
        for q in qs:
            assert len(q["options"]) == 4
            assert len({opt.strip().lower() for opt in q["options"]}) == 4
            cidx = q["correct_idx"]
            assert 0 <= cidx <= 3
            assert q["explanation"].strip()
            expected_misc_keys = {str(i) for i in range(4) if i != cidx}
            assert set(q["misconceptions"].keys()) == expected_misc_keys
            assert all(v.strip() for v in q["misconceptions"].values())

