"""Pure prerequisite graph and root-cause traversal helpers using NetworkX."""

from __future__ import annotations

import logging
from collections.abc import Iterable, Mapping
from typing import Any

import networkx as nx

try:
    from backend.config import DEFAULT_MASTERY, WEAK_THRESHOLD
except ImportError:
    from config import DEFAULT_MASTERY, WEAK_THRESHOLD

logger = logging.getLogger("hustle.graph")


def _unpack_mastery(mastery_lookup: Mapping[int, Any], concept_id: int) -> tuple[float, int]:
    """Extract (score, attempts_count) from a mastery lookup entry, defaulting to untested."""
    entry = mastery_lookup.get(concept_id)
    if entry is None:
        return DEFAULT_MASTERY, 0
    if isinstance(entry, tuple):
        return float(entry[0]), int(entry[1])
    if isinstance(entry, Mapping):
        return float(entry.get("score", DEFAULT_MASTERY)), int(entry.get("attempts_count", 0))
    return float(entry.score), int(entry.attempts_count)


def remove_cycles(
    edges: Iterable[tuple[int, int]],
) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Filter edges to a DAG by dropping any self-loop, duplicate, or cycle-closing edge.

    Returns (kept_edges, dropped_edges).
    """
    graph = nx.DiGraph()
    kept: list[tuple[int, int]] = []
    dropped: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()

    for from_id, to_id in edges:
        edge = (from_id, to_id)
        if from_id == to_id:
            logger.warning("Dropping self-loop edge %s -> %s", from_id, to_id)
            dropped.append(edge)
            continue
        if edge in seen:
            logger.warning("Dropping duplicate edge %s -> %s", from_id, to_id)
            dropped.append(edge)
            continue

        graph.add_nodes_from((from_id, to_id))
        if nx.has_path(graph, to_id, from_id):
            logger.warning("Dropping cycle-closing edge %s -> %s", from_id, to_id)
            dropped.append(edge)
            continue

        graph.add_edge(from_id, to_id)
        seen.add(edge)
        kept.append(edge)

    return kept, dropped


def build_graph(concept_ids: Iterable[int], edges: Iterable[tuple[int, int]]) -> nx.DiGraph:
    """Build an acyclic directed prerequisite graph over the given concept ids."""
    nodes = list(concept_ids)
    node_set = set(nodes)
    valid_edges: list[tuple[int, int]] = []
    for from_id, to_id in edges:
        if from_id not in node_set or to_id not in node_set:
            logger.warning("Ignoring edge (%s, %s) referencing unknown concept id", from_id, to_id)
            continue
        valid_edges.append((from_id, to_id))

    kept_edges, _ = remove_cycles(valid_edges)
    graph = nx.DiGraph()
    graph.add_nodes_from(nodes)
    graph.add_edges_from(kept_edges)
    return graph


def ancestors(g: nx.DiGraph, c: int) -> set[int]:
    """Return all prerequisite ancestor concept ids that can reach concept c."""
    if c not in g:
        raise KeyError(f"Concept {c!r} not in graph.")
    return set(nx.ancestors(g, c))


def depth(g: nx.DiGraph, c: int) -> int:
    """Return the length of the longest path from any root node to concept c."""
    if c not in g:
        raise KeyError(f"Concept {c!r} not in graph.")
    if not nx.is_directed_acyclic_graph(g):
        raise ValueError("Graph must be acyclic to compute concept depth.")

    memo: dict[int, int] = {}

    def _depth(node: int) -> int:
        if node in memo:
            return memo[node]
        preds = list(g.predecessors(node))
        val = 0 if not preds else 1 + max(_depth(p) for p in preds)
        memo[node] = val
        return val

    return _depth(c)


def classify(score: float, attempts_count: int) -> str:
    """Classify a concept for root-cause logic as 'unknown', 'weak', or 'ok'."""
    if attempts_count <= 0:
        return "unknown"
    if score < WEAK_THRESHOLD:
        return "weak"
    return "ok"


def unknown_ancestors(
    g: nx.DiGraph, c: int, mastery_lookup: Mapping[int, Any]
) -> set[int]:
    """Return the set of untested (attempts_count == 0) ancestor ids of concept c."""
    return {
        anc_id
        for anc_id in ancestors(g, c)
        if classify(*_unpack_mastery(mastery_lookup, anc_id)) == "unknown"
    }


def find_root_cause(
    g: nx.DiGraph, target: int, mastery_lookup: Mapping[int, Any]
) -> tuple[int, list[int]] | None:
    """Find the deepest weak ancestor of target and shortest path root -> target.

    Per doc 06 section 4:
    - weak_anc = ancestors of target that are weak
    - candidates = weak ancestors that have no weak ancestor of their own
    - tie-break: lowest score, then lowest concept id
    """
    weak_anc = {
        anc_id
        for anc_id in ancestors(g, target)
        if classify(*_unpack_mastery(mastery_lookup, anc_id)) == "weak"
    }
    if not weak_anc:
        return None

    candidates = [
        anc_id
        for anc_id in weak_anc
        if not any(
            classify(*_unpack_mastery(mastery_lookup, upper_id)) == "weak"
            for upper_id in ancestors(g, anc_id)
        )
    ]
    root = min(candidates, key=lambda cid: (_unpack_mastery(mastery_lookup, cid)[0], cid))
    path = list(nx.shortest_path(g, source=root, target=target))
    return root, path


def is_root_confirmed(
    g: nx.DiGraph, root: int, mastery_lookup: Mapping[int, Any]
) -> bool:
    """Return True when root has no unknown ancestors (or no ancestors at all)."""
    return len(unknown_ancestors(g, root, mastery_lookup)) == 0
