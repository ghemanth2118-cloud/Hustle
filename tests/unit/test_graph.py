"""Unit tests for prerequisite graph, cycle removal, depth, and root-cause logic (T08)."""

from __future__ import annotations

from backend.graph import (
    ancestors,
    build_graph,
    classify,
    depth,
    find_root_cause,
    is_root_confirmed,
    remove_cycles,
    unknown_ancestors,
)


def test_classify_uses_weak_threshold() -> None:
    """classify distinguishes unknown, weak (<0.5), and ok (>=0.5)."""
    assert classify(0.2, 0) == "unknown"
    assert classify(0.49, 1) == "weak"
    assert classify(0.50, 1) == "ok"
    assert classify(0.80, 3) == "ok"


def test_remove_cycles_and_build_graph() -> None:
    """remove_cycles drops self-loops and cycle-closing edges deterministically."""
    kept, dropped = remove_cycles([(1, 2), (2, 3), (3, 1), (2, 2), (1, 2)])
    assert kept == [(1, 2), (2, 3)]
    assert dropped == [(3, 1), (2, 2), (1, 2)]

    g = build_graph([1, 2, 3], [(1, 2), (2, 3), (3, 1)])
    assert set(g.edges()) == {(1, 2), (2, 3)}


def test_ancestors_and_depth_longest_path() -> None:
    """depth computes longest path from any root node."""
    # 1 -> 3 -> 4 and 5 -> 4, plus 1 -> 2 -> 3 -> 4 (longest path to 4 has length 3)
    g = build_graph([1, 2, 3, 4, 5], [(1, 2), (2, 3), (1, 3), (3, 4), (5, 4)])
    assert depth(g, 1) == 0
    assert depth(g, 5) == 0
    assert depth(g, 2) == 1
    assert depth(g, 3) == 2
    assert depth(g, 4) == 3
    assert ancestors(g, 4) == {1, 2, 3, 5}


def test_find_root_cause_no_weak_and_single_weak() -> None:
    """Returns None when no weak ancestors exist; returns single weak ancestor otherwise."""
    g = build_graph([1, 2], [(1, 2)])

    # No weak ancestors (1 is ok, 2 is weak)
    mastery_ok = {1: (0.7, 1), 2: (0.3, 1)}
    assert find_root_cause(g, 2, mastery_ok) is None

    # No weak ancestors (1 is unknown)
    mastery_unknown = {1: (0.5, 0), 2: (0.3, 1)}
    assert find_root_cause(g, 2, mastery_unknown) is None
    assert unknown_ancestors(g, 2, mastery_unknown) == {1}

    # Single weak ancestor
    mastery_single = {1: (0.35, 1), 2: (0.3, 1)}
    assert find_root_cause(g, 2, mastery_single) == (1, [1, 2])
    assert is_root_confirmed(g, 1, mastery_single) is True


def test_find_root_cause_chain_of_weak() -> None:
    """Chain 1 -> 2 -> 3 with all weak returns deepest weak ancestor 1 and full path."""
    g = build_graph([1, 2, 3], [(1, 2), (2, 3)])
    mastery = {1: (0.4, 1), 2: (0.2, 1), 3: (0.3, 1)}
    # Even though 2 has lower score than 1, 1 is an ancestor of 2 so 1 is the root cause.
    assert find_root_cause(g, 3, mastery) == (1, [1, 2, 3])


def test_find_root_cause_diamond_and_tie_break() -> None:
    """Diamond graph picks candidate with lowest score, breaking ties by lowest id."""
    # 1 -> 2 -> 4 and 1 -> 3 -> 4
    g = build_graph([1, 2, 3, 4], [(1, 2), (1, 3), (2, 4), (3, 4)])

    # 1 is ok; both 2 and 3 are weak -> lower score wins (3)
    mastery_diff = {1: (0.7, 1), 2: (0.45, 1), 3: (0.3, 1), 4: (0.2, 1)}
    assert find_root_cause(g, 4, mastery_diff) == (3, [3, 4])

    # Equal score tie -> lowest id wins (2)
    mastery_tie = {1: (0.7, 1), 2: (0.35, 1), 3: (0.35, 1), 4: (0.2, 1)}
    assert find_root_cause(g, 4, mastery_tie) == (2, [2, 4])

    # 1 is unknown while 2 is weak -> root 2 is NOT confirmed yet
    mastery_unconfirmed = {1: (0.5, 0), 2: (0.35, 1), 3: (0.6, 1), 4: (0.2, 1)}
    assert find_root_cause(g, 4, mastery_unconfirmed) == (2, [2, 4])
    assert is_root_confirmed(g, 2, mastery_unconfirmed) is False
