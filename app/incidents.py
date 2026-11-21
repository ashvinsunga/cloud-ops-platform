import json
import uuid
from datetime import datetime, timezone
from pathlib import Path


INCIDENTS_FILE = Path("data/incidents.json")


def create_incident(service_name, status, http_status):
    incident = {
    "incident_id": str(uuid.uuid4()),
    "service": service_name,
    "status": status,
    "http_status": http_status,
    "recorded_at": datetime.now(timezone.utc).isoformat(),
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