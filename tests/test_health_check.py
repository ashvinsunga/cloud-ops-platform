from unittest.mock import patch, MagicMock
from urllib.error import URLError, HTTPError

from app.health_check import check_service


def test_check_service_returns_healthy():
    mock_response = MagicMock()
    mock_response.__enter__.return_value.status = 200
    mock_response.__enter__.return_value.read.return_value = b"healthy"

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
    mock_response.__enter__.return_value.read.return_value = b"starting"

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