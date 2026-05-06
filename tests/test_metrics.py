from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_metrics_endpoint_returns_prometheus_format() -> None:
    client.get("/healthz")
    client.get("/api/reliability/9021014001760000")

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]

    body = response.text

    assert "http_requests_total" in body
    assert "http_request_duration_seconds" in body
    assert 'path="/api/reliability/{stop_area_gid}"' in body
