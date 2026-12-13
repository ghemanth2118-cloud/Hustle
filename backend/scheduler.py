"""Pure SM-2 lite revision scheduler and activity streak calculations."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

try:
    from backend.config import (
        ESTIMATED_MINUTES_BY_STATUS,
        GREEN_MIN,
        RED_MAX,
        REVIEW_INTERVAL_GREEN_BASE_DAYS,
        REVIEW_INTERVAL_MAX_DAYS,
        REVIEW_INTERVAL_RED_DAYS,
        REVIEW_INTERVAL_YELLOW_DAYS,
    )
    from backend.mastery import status as mastery_status
except ImportError:
    from config import (
        ESTIMATED_MINUTES_BY_STATUS,
        GREEN_MIN,
        RED_MAX,
        REVIEW_INTERVAL_GREEN_BASE_DAYS,
        REVIEW_INTERVAL_MAX_DAYS,
        REVIEW_INTERVAL_RED_DAYS,
        REVIEW_INTERVAL_YELLOW_DAYS,
    )
    from mastery import status as mastery_status


@dataclass(frozen=True)
class RevisionConcept:
    """Input representation of a concept for revision scheduling."""

    concept_id: int
    name: str
    score: float
    attempts_count: int
    next_review: datetime | None
    blocking_count: int = 0


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _to_utc_date(val: date | datetime) -> date:
    if isinstance(val, datetime):
        return _to_utc(val).date()
    return val


def next_review_interval_days(score: float, correct_streak: int) -> int:
    """Compute next review interval in days per doc 06 section 7 (capped at 30 days)."""
    if score < RED_MAX:
        return REVIEW_INTERVAL_RED_DAYS
    if score < GREEN_MIN:
        return REVIEW_INTERVAL_YELLOW_DAYS
    exponent = max(correct_streak, 1) - 1
    interval = REVIEW_INTERVAL_GREEN_BASE_DAYS * (2**exponent)
    return min(REVIEW_INTERVAL_MAX_DAYS, interval)


def revision_complete_interval_days(concept_status: str) -> int:
    """Return post-revision interval in days for 'red', 'yellow', or 'green' status."""
    if concept_status == "red":
        return REVIEW_INTERVAL_RED_DAYS
    if concept_status == "yellow":
        return REVIEW_INTERVAL_YELLOW_DAYS
    if concept_status == "green":
        return REVIEW_INTERVAL_GREEN_BASE_DAYS
    raise ValueError(f"Unsupported revision status: {concept_status!r}")


def estimated_minutes(concept_status: str) -> int:
    """Return estimated revision duration in minutes for 'red', 'yellow', or 'green'."""
    if concept_status not in ESTIMATED_MINUTES_BY_STATUS:
        raise ValueError(f"Unsupported revision status: {concept_status!r}")
    return ESTIMATED_MINUTES_BY_STATUS[concept_status]


def _build_reason(concept_status: str, blocking_count: int) -> str:
    if concept_status == "red":
        prefix = "Low mastery"
    elif concept_status == "yellow":
        prefix = "Needs reinforcement"
    else:
        prefix = "Scheduled review"

    if blocking_count > 0:
        topic_word = "topic" if blocking_count == 1 else "topics"
        return f"{prefix}, root cause of {blocking_count} weak {topic_word}"
    if concept_status == "red":
        return "Low mastery, due for review"
    if concept_status == "yellow":
        return "Needs reinforcement, due for review"
    return "Scheduled spaced review"


def _unpack_revision_concept(item: RevisionConcept | Mapping[str, Any]) -> RevisionConcept:
    if isinstance(item, RevisionConcept):
        return item
    cid = item.get("concept_id", item.get("id"))
    if cid is None:
        raise KeyError("Revision concept mapping must include 'concept_id' or 'id'.")
    return RevisionConcept(
        concept_id=int(cid),
        name=str(item["name"]),
        score=float(item["score"]),
        attempts_count=int(item["attempts_count"]),
        next_review=item.get("next_review"),
        blocking_count=int(item.get("blocking_count", 0)),
    )


def build_revision_lists(
    concepts: Sequence[RevisionConcept | Mapping[str, Any]],
    now: datetime,
) -> dict[str, list[dict[str, Any]]]:
    """Partition and sort tested concepts into 'today' and 'upcoming' (next 7 days) lists."""
    now_utc = _to_utc(now)
    end_of_today = datetime(
        now_utc.year, now_utc.month, now_utc.day, 23, 59, 59, 999999, tzinfo=timezone.utc
    )
    upcoming_cutoff = end_of_today + timedelta(days=7)

    today_raw: list[tuple[int, float, int, dict[str, Any]]] = []
    upcoming_raw: list[tuple[int, float, int, dict[str, Any]]] = []

    for raw in concepts:
        c = _unpack_revision_concept(raw)
        if c.attempts_count <= 0 or c.next_review is None:
            continue

        due_utc = _to_utc(c.next_review)
        st = mastery_status(c.score, c.attempts_count)
        entry = {
            "concept_id": c.concept_id,
            "name": c.name,
            "mastery": c.score,
            "status": st,
            "due_at": due_utc,
            "reason": _build_reason(st, c.blocking_count),
            "estimated_minutes": estimated_minutes(st),
        }
        sort_key = (-c.blocking_count, c.score, c.concept_id)

        if due_utc <= end_of_today:
            today_raw.append((*sort_key, entry))
        elif due_utc <= upcoming_cutoff:
            upcoming_raw.append((*sort_key, entry))

    today_raw.sort(key=lambda item: (item[0], item[1], item[2]))
    upcoming_raw.sort(key=lambda item: (item[0], item[1], item[2]))

    return {
        "today": [item[3] for item in today_raw],
        "upcoming": [item[3] for item in upcoming_raw],
    }


def streak_days(activity_dates: Iterable[date | datetime], today: date | datetime) -> int:
    """Count consecutive UTC calendar days ending on today with at least one activity."""
    active_days = {_to_utc_date(item) for item in activity_dates}
    cursor = _to_utc_date(today)
    streak = 0
    while cursor in active_days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak
