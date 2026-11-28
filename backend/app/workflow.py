"""Complaint status rules: the one place that says which status can follow which.

    REGISTERED ──► UNDER_REVIEW ──► ASSIGNED ──► IN_PROGRESS ──► RESOLVED ──► CLOSED (after the reopen window)
        │               │              │                            │
        └──► REJECTED ◄─┴──────────────┘                            └──► REOPENED ──► (back to review/assign)

Re-routing (triage assignment, approved transfer) moves a complaint back to REGISTERED in its new department.
Anything not listed here is refused with HTTP 409.
"""
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from .config import settings

ALLOWED: dict[str, set[str]] = {
    "REGISTERED": {"UNDER_REVIEW", "ASSIGNED", "REJECTED", "REGISTERED"},
    "UNDER_REVIEW": {"ASSIGNED", "REJECTED", "REGISTERED"},
    "ASSIGNED": {"ASSIGNED", "IN_PROGRESS", "RESOLVED", "REJECTED", "REGISTERED"},
    "IN_PROGRESS": {"IN_PROGRESS", "RESOLVED"},
    "RESOLVED": {"REOPENED", "CLOSED"},
    "REOPENED": {"UNDER_REVIEW", "ASSIGNED", "REJECTED", "REGISTERED"},
    "REJECTED": set(),
    "CLOSED": set(),
}

# Statuses in which each action may start (checked before ALLOWED, for clearer messages).
ACTION_FROM: dict[str, set[str]] = {
    "mark_genuine": {"REGISTERED", "UNDER_REVIEW", "REOPENED"},
    "assign": {"UNDER_REVIEW", "ASSIGNED", "IN_PROGRESS", "REOPENED"},
    "reject": {"REGISTERED", "UNDER_REVIEW", "ASSIGNED", "REOPENED"},
    "start": {"ASSIGNED"},
    "resolve": {"ASSIGNED", "IN_PROGRESS"},
    "request_transfer": {"REGISTERED", "UNDER_REVIEW", "ASSIGNED", "REOPENED"},
    "approve_transfer": {"REGISTERED", "UNDER_REVIEW", "ASSIGNED", "REOPENED"},
    "triage_assign": {"REGISTERED", "UNDER_REVIEW"},
    "link_duplicate": {"REGISTERED", "UNDER_REVIEW", "REOPENED"},
    "reopen": {"RESOLVED"},
    "close": {"RESOLVED"},
}

STATUS_TEXT = {
    "REGISTERED": "Complaint registered",
    "UNDER_REVIEW": "Being checked by the department",
    "ASSIGNED": "Field worker assigned",
    "IN_PROGRESS": "Work started on site",
    "RESOLVED": "Marked as fixed",
    "REJECTED": "Not accepted",
    "REOPENED": "Reopened by citizen",
    "CLOSED": "Closed",
}


def can_start(action: str, status: str) -> bool:
    return status in ACTION_FROM.get(action, set())


def check_action(action: str, status: str) -> None:
    if not can_start(action, status):
        raise HTTPException(409, f"Can't do '{action.replace('_', ' ')}' while the complaint is {status}.")


def check_transition(current: str, new: str) -> None:
    if new not in ALLOWED.get(current, set()):
        raise HTTPException(409, f"Status can't change from {current} to {new}.")


def sla_deadline(severity: str, start: datetime) -> datetime:
    return start + timedelta(hours=settings.sla_hours.get(severity, 72))


def reopen_allowed_until(resolved_at: datetime | None) -> datetime | None:
    return resolved_at + timedelta(days=settings.reopen_window_days) if resolved_at else None


def now() -> datetime:
    return datetime.now(timezone.utc)
