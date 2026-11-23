import json
import uuid
from datetime import datetime, timezone
from pathlib import Path


INCIDENTS_FILE = Path("data/incidents.json")


def determine_severity(status, http_status):
    if status == "unreachable":
        return "HIGH"

    if http_status is not None and http_status >= 500:
        return "HIGH"

    if status == "unhealthy":
        return "MEDIUM"

    return "LOW"


def create_incident(service_name, status, http_status):
    severity = determine_severity(status, http_status)
    incident = {
        "incident_id": str(uuid.uuid4()),
        "service": service_name,
        "status": status,
        "http_status": http_status,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "severity": severity,
        "lifecycle_status": "OPEN",
    }

    INCIDENTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    if INCIDENTS_FILE.exists():
        with INCIDENTS_FILE.open("r", encoding="utf-8") as file:
            incidents = json.load(file)
    else:
        incidents = []

    incidents.append(incident)

    with INCIDENTS_FILE.open("w", encoding="utf-8") as file:
        json.dump(incidents, file, indent=4)

    return incident


def acknowledge_incident(incident_id):
    if not INCIDENTS_FILE.exists():
        raise ValueError("Incident not found")

    with INCIDENTS_FILE.open("r", encoding="utf-8") as file:
        incidents = json.load(file)

    for incident in incidents:
        if incident.get("incident_id") == incident_id:
            lifecycle_status = incident.get("lifecycle_status", "OPEN")

            if lifecycle_status != "OPEN":
                raise ValueError(
                    "Only OPEN incidents can be acknowledged"
                )

            incident["lifecycle_status"] = "ACKNOWLEDGED"
            incident["acknowledged_at"] = datetime.now(timezone.utc).isoformat()

            with INCIDENTS_FILE.open("w", encoding="utf-8") as file:
                json.dump(incidents, file, indent=4)

            return incident

    raise ValueError("Incident not found")


def resolve_incident(incident_id):
    if not INCIDENTS_FILE.exists():
        raise ValueError("Incident not found")

    with INCIDENTS_FILE.open("r", encoding="utf-8") as file:
        incidents = json.load(file)

    for incident in incidents:
        if incident.get("incident_id") == incident_id:
            lifecycle_status = incident.get("lifecycle_status", "OPEN")

            if lifecycle_status != "ACKNOWLEDGED":
                raise ValueError(
                    "Only ACKNOWLEDGED incidents can be resolved"
                )

            incident["lifecycle_status"] = "RESOLVED"
            incident["resolved_at"] = datetime.now(timezone.utc).isoformat()

            with INCIDENTS_FILE.open("w", encoding="utf-8") as file:
                json.dump(incidents, file, indent=4)

            return incident

    raise ValueError("Incident not found")


def get_all_incidents():
    if not INCIDENTS_FILE.exists():
        return []

    with INCIDENTS_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_incidents_paginated(page=1, page_size=10):
    if page < 1:
        raise ValueError("Page must be at least 1")

    if page_size < 1:
        raise ValueError("Page size must be at least 1")

    incidents = get_all_incidents()

    start = (page - 1) * page_size
    end = start + page_size

    return incidents[start:end]


def get_incidents_by_status(status):
    incidents = get_all_incidents()

    return [
        incident
        for incident in incidents
        if incident.get("lifecycle_status", "OPEN") == status
    ]


def get_incidents_by_severity(severity):
    incidents = get_all_incidents()

    return [
        incident
        for incident in incidents
        if incident.get("severity") == severity
    ]


def get_incidents_by_status_and_severity(status, severity):
    incidents = get_all_incidents()

    return [
        incident
        for incident in incidents
        if (
            incident.get("lifecycle_status", "OPEN") == status
            and incident.get("severity") == severity
        )
    ]


def get_incidents_by_service(service_name):
    incidents = get_all_incidents()

    return [
        incident
        for incident in incidents
        if incident.get("service") == service_name
    ]


def get_incidents_newest_first():
    incidents = get_all_incidents()

    return sorted(
        incidents,
        key=lambda incident: incident.get("recorded_at", ""),
        reverse=True,
    )


def filter_incidents(service=None, severity=None, lifecycle_status=None):
    valid_severities = {"LOW", "MEDIUM", "HIGH"}
    valid_lifecycle_statuses = {"OPEN", "ACKNOWLEDGED", "RESOLVED"}

    if severity is not None and severity not in valid_severities:
        raise ValueError(
            f"Invalid severity: {severity}. "
            f"Valid values are {sorted(valid_severities)}"
        )

    if (
        lifecycle_status is not None
        and lifecycle_status not in valid_lifecycle_statuses
    ):
        raise ValueError(
            f"Invalid lifecycle status: {lifecycle_status}. "
            f"Valid values are {sorted(valid_lifecycle_statuses)}"
        )

    incidents = get_all_incidents()

    return [
        incident
        for incident in incidents
        if (
            (service is None or incident.get("service") == service)
            and (
                severity is None
                or incident.get("severity") == severity
            )
            and (
                lifecycle_status is None
                or incident.get("lifecycle_status", "OPEN")
                == lifecycle_status
            )
        )
    ]


def get_incident_summary():
    incidents = get_all_incidents()

    return {
        "total": len(incidents),
        "open": sum(
            1
            for incident in incidents
            if incident.get("lifecycle_status", "OPEN") == "OPEN"
        ),
        "acknowledged": sum(
            1
            for incident in incidents
            if incident.get("lifecycle_status", "OPEN") == "ACKNOWLEDGED"
        ),
        "resolved": sum(
            1
            for incident in incidents
            if incident.get("lifecycle_status", "OPEN") == "RESOLVED"
        ),
        "high_severity": sum(
            1
            for incident in incidents
            if incident.get("severity") == "HIGH"
        ),
    }


def calculate_resolution_time(incident):
    acknowledged_at = incident.get("acknowledged_at")
    resolved_at = incident.get("resolved_at")

    if not acknowledged_at or not resolved_at:
        raise ValueError(
            "Incident must be acknowledged and resolved"
        )

    acknowledged_time = datetime.fromisoformat(acknowledged_at)
    resolved_time = datetime.fromisoformat(resolved_at)

    return resolved_time - acknowledged_time
