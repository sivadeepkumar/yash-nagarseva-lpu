"""Problem category -> department rules table. Edit this file to change routing."""

CATEGORIES = {
    # category: (department_code, human label)
    "pothole_road_damage": ("ROADS", "Pothole / road damage"),
    "garbage_pile": ("SANITATION", "Garbage pile / bin not cleared"),
    "dead_animal": ("SANITATION", "Dead animal"),
    "blocked_drain": ("DRAINAGE", "Blocked drain"),
    "sewage_overflow": ("DRAINAGE", "Sewage overflow"),
    "waterlogging": ("DRAINAGE", "Waterlogging"),
    "streetlight_fault": ("ELECTRICAL", "Streetlight not working / damaged"),
    "open_wire": ("ELECTRICAL", "Open / hanging electric wire"),
    "no_water": ("WATER_SUPPLY", "No water supply"),
    "pipe_leak": ("WATER_SUPPLY", "Water pipe leak"),
    "dirty_water": ("WATER_SUPPLY", "Dirty / contaminated water"),
    "unclear": ("TRIAGE", "Unclear / needs human review"),
}

DEPARTMENTS = {
    "ROADS": "Roads & Public Works",
    "SANITATION": "Sanitation & Solid Waste",
    "DRAINAGE": "Drainage & Sewerage",
    "ELECTRICAL": "Electrical / Street Lighting",
    "WATER_SUPPLY": "Water Supply",
    "TRIAGE": "Triage Desk (human review)",
}

SEVERITIES = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]

# Complaints in these states can still absorb duplicates.
OPEN_STATUSES = ("REGISTERED", "UNDER_REVIEW", "ASSIGNED", "IN_PROGRESS", "REOPENED")


def department_for(category: str) -> str:
    return CATEGORIES.get(category, CATEGORIES["unclear"])[0]


def bump_severity(sev: str, steps: int = 1) -> str:
    i = SEVERITIES.index(sev) if sev in SEVERITIES else 1
    return SEVERITIES[min(i + steps, len(SEVERITIES) - 1)]


ALL_STATUSES = ("REGISTERED", "UNDER_REVIEW", "ASSIGNED", "IN_PROGRESS", "RESOLVED", "REJECTED", "REOPENED", "CLOSED")
ROLES = ("DEPT_ADMIN", "FIELD_WORKER", "TRIAGE_OFFICER", "CENTRAL_ADMIN")
TRIAGE = "TRIAGE"


def real_departments() -> list[str]:
    """Departments that fix problems (everything except the human Triage Desk)."""
    return [d for d in DEPARTMENTS if d != TRIAGE]
