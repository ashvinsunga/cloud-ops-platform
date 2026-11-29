from fastapi.testclient import TestClient

from app import main
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_list_incidents_endpoint(monkeypatch):
    sample_incidents = [
        {
            "incident_id": "test-incident-1",
            "service": "worker",
            "status": "unreachable",
            "severity": "HIGH",
        }
    ]

    monkeypatch.setattr(
        main,
        "get_all_incidents",
        lambda: sample_incidents,
    )

    response = client.get("/incidents")

    assert response.status_code == 200
    assert response.json() == sample_incidents


def test_paginated_incidents_endpoint(monkeypatch):
    sample_incidents = [
        {"incident_id": "test-incident-1", "service": "api"},
        {"incident_id": "test-incident-2", "service": "worker"},
    ]

    def fake_get_incidents_paginated(page, page_size):
        assert page == 2
        assert page_size == 2
        return sample_incidents

    monkeypatch.setattr(
        main,
        "get_incidents_paginated",
        fake_get_incidents_paginated,
    )

    response = client.get(
        "/incidents/paginated?page=2&page_size=2"
    )

    assert response.status_code == 200
    assert response.json() == sample_incidents


def test_paginated_incidents_rejects_invalid_page():
    response = client.get(
        "/incidents/paginated?page=0&page_size=2"
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "page"]


def test_filter_incidents_by_status(monkeypatch):
    sample_incidents = [
        {"incident_id": "test-incident-1", "lifecycle_status": "OPEN"}
    ]

    def fake_get_incidents_by_status(status):
        assert status == "OPEN"
        return sample_incidents

    monkeypatch.setattr(
        main,
        "get_incidents_by_status",
        fake_get_incidents_by_status,
    )

    response = client.get("/incidents/status/OPEN")

    assert response.status_code == 200
    assert response.json() == sample_incidents
    print(response.json())


def test_filter_incidents_by_severity(monkeypatch):
    sample_incidents = [
        {"incident_id": "test-incident-1", "severity": "HIGH"}
    ]

    def fake_get_incidents_by_severity(severity):
        assert severity == "HIGH"
        return sample_incidents

    monkeypatch.setattr(
        main,
        "get_incidents_by_severity",
        fake_get_incidents_by_severity,
    )

    response = client.get("/incidents/severity/HIGH")

    assert response.status_code == 200
    assert response.json() == sample_incidents