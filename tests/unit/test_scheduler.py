"""Unit tests for revision scheduler, ordering rules, and activity streak (T10)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from backend.scheduler import (
    RevisionConcept,
    build_revision_lists,
    estimated_minutes,
    next_review_interval_days,
    revision_complete_interval_days,
    streak_days,
)


def test_next_review_interval_days_boundaries_and_cap() -> None:
    """Intervals match doc 06 sec 7 at 0.39, 0.4, 0.69, 0.7 and streaks 1, 2, 5."""
    assert next_review_interval_days(0.39, 3) == 1
    assert next_review_interval_days(0.4, 2) == 3
    assert next_review_interval_days(0.69, 2) == 3
    assert next_review_interval_days(0.7, 1) == 7
    assert next_review_interval_days(0.7, 2) == 14
    assert next_review_interval_days(0.7, 5) == 30  # 7 * 2^4 = 112 -> capped at 30
    assert next_review_interval_days(0.7, 0) == 7


def test_revision_complete_interval_and_estimated_minutes() -> None:
    """Completion intervals and estimated minutes map cleanly by status."""
    assert revision_complete_interval_days("red") == 1
    assert revision_complete_interval_days("yellow") == 3
    assert revision_complete_interval_days("green") == 7

    assert estimated_minutes("red") == 20
    assert estimated_minutes("yellow") == 10
    assert estimated_minutes("green") == 5

    with pytest.raises(ValueError):
        revision_complete_interval_days("untested")
    with pytest.raises(ValueError):
        estimated_minutes("untested")


def test_build_revision_lists_ordering_and_filtering() -> None:
    """Sorts by blocking_count desc, score asc, id asc; excludes untested and >7 days."""
    now = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
    end_today = datetime(2026, 12, 12, 23, 59, 59, tzinfo=timezone.utc)
    concepts = [
        # Untested: never scheduled even if next_review is somehow set
        RevisionConcept(10, "Untested", 0.5, 0, now, blocking_count=3),
        # Red non-root-cause due today
        RevisionConcept(2, "Kinematics", 0.25, 2, now - timedelta(hours=1), blocking_count=0),
        # Yellow root-cause blocking 2 topics due today (must come BEFORE red non-root-cause!)
        RevisionConcept(1, "Vectors", 0.45, 2, end_today, blocking_count=2),
        # Another root cause blocking 1 topic due today
        RevisionConcept(3, "Algebra", 0.30, 1, now, blocking_count=1),
        # Same blocking_count=0 and score=0.25 as id=2, higher id=5 -> after id=2
        RevisionConcept(5, "Units", 0.25, 1, now, blocking_count=0),
        # Upcoming within 7 days
        RevisionConcept(6, "Optics", 0.60, 1, now + timedelta(days=3), blocking_count=0),
        # Beyond 7 days -> excluded
        RevisionConcept(7, "Waves", 0.80, 3, now + timedelta(days=10), blocking_count=0),
    ]

    result = build_revision_lists(concepts, now)
    today_ids = [item["concept_id"] for item in result["today"]]
    assert today_ids == [1, 3, 2, 5]
    assert result["today"][0]["reason"] == "Needs reinforcement, root cause of 2 weak topics"
    assert result["today"][1]["reason"] == "Low mastery, root cause of 1 weak topic"
    assert result["today"][1]["estimated_minutes"] == 20

    upcoming_ids = [item["concept_id"] for item in result["upcoming"]]
    assert upcoming_ids == [6]
    assert result["upcoming"][0]["estimated_minutes"] == 10


def test_streak_days() -> None:
    """streak_days counts consecutive UTC days ending on today."""
    today = date(2026, 12, 12)
    assert streak_days([], today) == 0
    assert (
        streak_days(
            [
                datetime(2026, 12, 12, 23, 0, tzinfo=timezone.utc),
                datetime(2026, 12, 11, 2, 0, tzinfo=timezone.utc),
                date(2026, 12, 10),
                date(2026, 12, 8),
            ],
            datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc),
        )
        == 3
    )
    assert streak_days([date(2026, 12, 11), date(2026, 12, 10)], today) == 0
