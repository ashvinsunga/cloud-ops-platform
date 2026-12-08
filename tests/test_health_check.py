import json
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

import pytest

from app import incidents as incidents_module
from app.health_check import check_service, main
from app.incidents import (
    acknowledge_incident,
    calculate_resolution_time,
    create_incident,
    determine_severity,
    resolve_incident,
)


def test_check_service_returns_healthy():
    mock_response = MagicMock()
    mock_response.__enter__.return_value.status = 200
    mock_response.__enter__.return_value.read.return_value = b'{"status": "healthy"}'

    with patch("app.health_check.urlopen", return_value=mock_response):
        result = check_service(
            "api",
            "http://example.com/health",
        )

    assert result == {
        "service": "api",
        "status": "healthy",
        "http_status": 200,
    }


def test_check_service_returns_unhealthy_when_body_is_not_healthy():
    mock_response = MagicMock()
    mock_response.__enter__.return_value.status = 200
    mock_response.__enter__.return_value.read.return_value = b'{"status": "starting"}'

    with patch("app.health_check.urlopen", return_value=mock_response):
        result = check_service(
            "api",
            "http://example.com/health",
        )

    assert result == {
        "service": "api",
        "status": "unhealthy",
        "http_status": 200,
    }


def test_check_service_returns_unreachable():
    with patch(
        "app.health_check.urlopen",
        side_effect=URLError("Connection refused"),
    ):
        result = check_service(
            "worker",
            "http://example.com/health",
        )

    assert result == {
        "service": "worker",
        "status": "unreachable",
        "http_status": None,
    }

def test_check_service_returns_unhealthy_on_http_error():
    error = HTTPError(
        "http://example.com/health",
        404,
        "Not Found",
        {},
        None,
    )

    with patch(
        "app.health_check.urlopen",
        side_effect=error,
    ):
        result = check_service(
            "api",
            "http://example.com/health",
        )

    assert result == {
        "service": "api",
        "status": "unhealthy",
        "http_status": 404,
    }

def test_create_incident(tmp_path, monkeypatch):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module,
        "INCIDENTS_FILE",
        incident_file,
    )

    incident = create_incident(
        service_name="worker",
        status="unreachable",
        http_status=None,
    )

    assert incident["service"] == "worker"
    assert incident["status"] == "unreachable"
    assert incident["http_status"] is None
    assert "recorded_at" in incident
    assert incident["severity"] == "HIGH"
    assert incident["lifecycle_status"] == "OPEN"

    with incident_file.open("r", encoding="utf-8") as file:
        saved_incidents = json.load(file)

    assert saved_incidents == [incident]

def test_create_incident_appends_to_existing_file(tmp_path, monkeypatch):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module,
        "INCIDENTS_FILE",
        incident_file,
    )

    first_incident = create_incident(
        service_name="api",
        status="unhealthy",
        http_status=500,
    )

    second_incident = create_incident(
        service_name="worker",
        status="unreachable",
        http_status=None,
    )

    with incident_file.open("r", encoding="utf-8") as file:
        saved_incidents = json.load(file)

    assert saved_incidents == [first_incident, second_incident]
    assert len(saved_incidents) == 2

def test_create_incident_generates_unique_ids(tmp_path, monkeypatch):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module,
        "INCIDENTS_FILE",
        incident_file,
    )

    first_incident = create_incident(
        service_name="api",
        status="unhealthy",
        http_status=500,
    )

    second_incident = create_incident(
        service_name="worker",
        status="unreachable",
        http_status=None,
    )

    assert first_incident["incident_id"]
    assert second_incident["incident_id"]
    assert first_incident["incident_id"] != second_incident["incident_id"]


def test_determine_severity_returns_high_for_unreachable():
    assert determine_severity("unreachable", None) == "HIGH"


def test_determine_severity_returns_high_for_server_error():
    assert determine_severity("unhealthy", 500) == "HIGH"


def test_determine_severity_returns_medium_for_unhealthy():
    assert determine_severity("unhealthy", 404) == "MEDIUM"

def test_acknowledge_incident(tmp_path, monkeypatch):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module,
        "INCIDENTS_FILE",
        incident_file,
    )

    incident = create_incident(
        service_name="worker",
        status="unreachable",
        http_status=None,
    )

    acknowledged = acknowledge_incident(incident["incident_id"])

    assert acknowledged["lifecycle_status"] == "ACKNOWLEDGED"
    assert acknowledged["incident_id"] == incident["incident_id"]

    with incident_file.open("r", encoding="utf-8") as file:
        saved_incidents = json.load(file)

    assert saved_incidents[0]["lifecycle_status"] == "ACKNOWLEDGED"
    assert acknowledged["acknowledged_at"]


def test_cannot_acknowledge_incident_twice(tmp_path, monkeypatch):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module,
        "INCIDENTS_FILE",
        incident_file,
    )

    incident = create_incident(
        service_name="worker",
        status="unreachable",
        http_status=None,
    )

    acknowledge_incident(incident["incident_id"])

    with pytest.raises(ValueError, match="Only OPEN incidents can be acknowledged"):
        acknowledge_incident(incident["incident_id"])


def test_resolve_incident(tmp_path, monkeypatch):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module,
        "INCIDENTS_FILE",
        incident_file,
    )

    incident = create_incident(
        service_name="worker",
        status="unreachable",
        http_status=None,
    )

    acknowledge_incident(incident["incident_id"])
    resolved = resolve_incident(incident["incident_id"])

    assert resolved["lifecycle_status"] == "RESOLVED"
    assert resolved["incident_id"] == incident["incident_id"]

    with incident_file.open("r", encoding="utf-8") as file:
        saved_incidents = json.load(file)

    assert saved_incidents[0]["lifecycle_status"] == "RESOLVED"
    assert resolved["resolved_at"]


def test_cannot_resolve_open_incident(tmp_path, monkeypatch):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module,
        "INCIDENTS_FILE",
        incident_file,
    )

    incident = create_incident(
        service_name="worker",
        status="unreachable",
        http_status=None,
    )

    with pytest.raises(
        ValueError,
        match="Only ACKNOWLEDGED incidents can be resolved",
    ):
        resolve_incident(incident["incident_id"])


def test_get_all_incidents_returns_saved_incidents(tmp_path, monkeypatch):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module,
        "INCIDENTS_FILE",
        incident_file,
    )

    first_incident = create_incident(
        service_name="api",
        status="unhealthy",
        http_status=500,
    )
    second_incident = create_incident(
        service_name="worker",
        status="unreachable",
        http_status=None,
    )

    incidents = incidents_module.get_all_incidents()

    assert len(incidents) == 2
    assert incidents[0]["incident_id"] == first_incident["incident_id"]
    assert incidents[1]["incident_id"] == second_incident["incident_id"]


def test_get_all_incidents_returns_empty_list_when_file_does_not_exist(
    tmp_path, monkeypatch
):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module,
        "INCIDENTS_FILE",
        incident_file,
    )

    incidents = incidents_module.get_all_incidents()

    assert incidents == []


def test_get_incidents_by_status_returns_matching_incidents(
    tmp_path, monkeypatch
):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module, "INCIDENTS_FILE", incident_file
    )

    open_incident = create_incident(
        service_name="api",
        status="unhealthy",
        http_status=500,
    )

    acknowledged_incident = create_incident(
        service_name="worker",
        status="unreachable",
        http_status=None,
    )

    acknowledge_incident(acknowledged_incident["incident_id"])

    open_incidents = incidents_module.get_incidents_by_status("OPEN")

    assert len(open_incidents) == 1
    assert open_incidents[0]["incident_id"] == open_incident["incident_id"]


def test_get_incidents_by_severity_returns_matching_incidents(
    tmp_path, monkeypatch
):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module, "INCIDENTS_FILE", incident_file
    )

    high_incident = create_incident(
        service_name="api",
        status="unreachable",
        http_status=None,
    )

    medium_incident = create_incident(
        service_name="database",
        status="unhealthy",
        http_status=400,
    )

    acknowledge_incident(high_incident["incident_id"])

    high_incidents = incidents_module.get_incidents_by_severity("HIGH")

    assert len(high_incidents) == 1
    assert high_incidents[0]["incident_id"] == high_incident["incident_id"]
    assert high_incidents[0]["lifecycle_status"] == "ACKNOWLEDGED"
    assert high_incidents[0]["incident_id"] != medium_incident["incident_id"]


def test_get_incidents_by_status_and_severity_returns_matching_incidents(
    tmp_path, monkeypatch
):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module, "INCIDENTS_FILE", incident_file
    )

    matching_incident = create_incident(
        service_name="api",
        status="unreachable",
        http_status=None,
    )

    acknowledged_incident = create_incident(
        service_name="worker",
        status="unreachable",
        http_status=None,
    )
    acknowledge_incident(acknowledged_incident["incident_id"])

    medium_incident = create_incident(
        service_name="database",
        status="unhealthy",
        http_status=400,
    )

    matching_incidents = (
        incidents_module.get_incidents_by_status_and_severity(
            "OPEN", "HIGH"
        )
    )

    assert len(matching_incidents) == 1
    assert (
        matching_incidents[0]["incident_id"]
        == matching_incident["incident_id"]
    )
    assert (
        matching_incidents[0]["lifecycle_status"] == "OPEN"
    )
    assert matching_incidents[0]["severity"] == "HIGH"
    assert (
        matching_incidents[0]["incident_id"]
        != acknowledged_incident["incident_id"]
    )
    assert (
        matching_incidents[0]["incident_id"]
        != medium_incident["incident_id"]
    )



def test_get_incidents_paginated_returns_requested_page(
    tmp_path, monkeypatch
):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module, "INCIDENTS_FILE", incident_file
    )

    for number in range(1, 6):
        create_incident(
            service_name=f"service-{number}",
            status="unhealthy",
            http_status=500,
        )

    page = incidents_module.get_incidents_paginated(
        page=2, page_size=2
    )

    assert len(page) == 2
    assert page[0]["service"] == "service-3"
    assert page[1]["service"] == "service-4"


def test_get_incidents_paginated_returns_empty_list_for_missing_page(
    tmp_path, monkeypatch
):
    incident_file = tmp_path / "incidents.json"
    monkeypatch.setattr(
        incidents_module, "INCIDENTS_FILE", incident_file
    )

    create_incident(
        service_name="api",
        status="unhealthy",
        http_status=500,
    )

    page = incidents_module.get_incidents_paginated(
        page=2, page_size=10
    )

    assert page == []


@pytest.mark.parametrize(
    ("page", "page_size"),
    [
        (0, 10),
        (-1, 10),
        (1, 0),
        (1, -1),
    ],
)
def test_get_incidents_paginated_rejects_invalid_parameters(
    page, page_size
):
    with pytest.raises(ValueError):
        incidents_module.get_incidents_paginated(
            page=page, page_size=page_size
        )


def test_get_incidents_by_service(tmp_path, monkeypatch):
    incidents_file = tmp_path / "incidents.json"
    monkeypatch.setattr(incidents_module, "INCIDENTS_FILE", incidents_file)

    create_incident("api", "unhealthy", 500)
    create_incident("database", "unreachable", None)
    create_incident("api", "unreachable", None)

    results = incidents_module.get_incidents_by_service("api")

    assert len(results) == 2
    assert all(incident["service"] == "api" for incident in results)


def test_get_incidents_newest_first(tmp_path, monkeypatch):
    incidents_file = tmp_path / "incidents.json"
    monkeypatch.setattr(incidents_module, "INCIDENTS_FILE", incidents_file)

    incidents = [
        {
            "incident_id": "incident-1",
            "recorded_at": "2026-11-20T08:00:00+00:00",
        },
        {
            "incident_id": "incident-2",
            "recorded_at": "2026-11-20T10:00:00+00:00",
        },
        {
            "incident_id": "incident-3",
            "recorded_at": "2026-11-20T09:00:00+00:00",
        },
    ]

    incidents_file.parent.mkdir(parents=True, exist_ok=True)
    incidents_file.write_text(json.dumps(incidents), encoding="utf-8")

    results = incidents_module.get_incidents_newest_first()

    assert [incident["incident_id"] for incident in results] == [
        "incident-2",
        "incident-3",
        "incident-1",
    ]


def test_filter_incidents_applies_all_supplied_filters(tmp_path, monkeypatch):
    incidents_file = tmp_path / "incidents.json"
    monkeypatch.setattr(incidents_module, "INCIDENTS_FILE", incidents_file)

    create_incident("api", "unreachable", None)
    create_incident("api", "unhealthy", 500)
    create_incident("database", "unreachable", None)

    results = incidents_module.filter_incidents(
        service="api",
        severity="HIGH",
        lifecycle_status="OPEN",
    )

    assert len(results) == 2
    assert all(incident["service"] == "api" for incident in results)
    assert all(incident["severity"] == "HIGH" for incident in results)
    assert all(incident["lifecycle_status"] == "OPEN" for incident in results)


def test_filter_incidents_without_filters_returns_all(tmp_path, monkeypatch):
    incidents_file = tmp_path / "incidents.json"
    monkeypatch.setattr(incidents_module, "INCIDENTS_FILE", incidents_file)

    create_incident("api", "unreachable", None)
    create_incident("database", "unhealthy", 500)

    results = incidents_module.filter_incidents()

    assert len(results) == 2


def test_get_incident_summary_counts_incidents_correctly(tmp_path, monkeypatch):
    incidents_file = tmp_path / "incidents.json"
    monkeypatch.setattr(incidents_module, "INCIDENTS_FILE", incidents_file)

    create_incident("api", "unreachable", None)
    create_incident("database", "unhealthy", 500)
    resolved_incident = create_incident("api", "unhealthy", 200)

    incidents_module.acknowledge_incident(resolved_incident["incident_id"])
    incidents_module.resolve_incident(resolved_incident["incident_id"])

    summary = incidents_module.get_incident_summary()

    assert summary == {
        "total": 3,
        "open": 2,
        "acknowledged": 0,
        "resolved": 1,
        "high_severity": 2,
    }


def test_get_incident_summary_returns_zero_counts_when_empty(
    tmp_path, monkeypatch
):
    incidents_file = tmp_path / "incidents.json"
    monkeypatch.setattr(incidents_module, "INCIDENTS_FILE", incidents_file)

    summary = incidents_module.get_incident_summary()

    assert summary == {
        "total": 0,
        "open": 0,
        "acknowledged": 0,
        "resolved": 0,
        "high_severity": 0,
    }


def test_filter_incidents_rejects_invalid_severity():
    with pytest.raises(ValueError, match="Invalid severity"):
        incidents_module.filter_incidents(severity="URGENT")


def test_filter_incidents_rejects_invalid_lifecycle_status():
    with pytest.raises(ValueError, match="Invalid lifecycle status"):
        incidents_module.filter_incidents(lifecycle_status="FINISHED")


def test_calculate_resolution_time():
    incident = {
        "acknowledged_at": "2026-11-23T10:00:00+00:00",
        "resolved_at": "2026-11-23T10:25:00+00:00",
    }

    duration = calculate_resolution_time(incident)

    assert duration.total_seconds() == 1500


def test_calculate_resolution_time_requires_both_timestamps():
    incident = {
        "acknowledged_at": "2026-11-23T10:00:00+00:00",
    }

    with pytest.raises(
        ValueError,
        match="Incident must be acknowledged and resolved",
    ):
        calculate_resolution_time(incident)


def test_main_checks_only_configured_services():
    healthy_result = {
        "service": "api",
        "status": "healthy",
        "http_status": 200,
    }

    with (
        patch("app.health_check.check_service", return_value=healthy_result) as mock_check,
        patch("app.health_check.create_incident") as mock_create_incident,
    ):
        main()

    mock_check.assert_called_once_with(
        "api",
        "http://127.0.0.1:8000/health",
    )
    mock_create_incident.assert_not_called()
