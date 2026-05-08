from typing import Any

from fastapi.testclient import TestClient

from app.api.transit import get_vasttrafik_client
from app.main import app
from app.services.reliability import build_reliability_report


def test_reliability_report_handles_no_departures() -> None:
    report = build_reliability_report(
        stop_area_gid="9021014001760000",
        payload={"results": []},
    )

    assert report["summary"] == {
        "total_departures": 0,
        "delayed_departures": 0,
        "cancelled_departures": 0,
        "average_delay_minutes": 0.0,
        "max_delay_minutes": 0.0,
        "reliability_score": None,
    }
    assert report["departures"] == []


def test_reliability_report_calculates_delay_and_cancellation() -> None:
    report = build_reliability_report(
        stop_area_gid="9021014001760000",
        payload={
            "results": [
                {
                    "line": {"name": "1"},
                    "plannedTime": "2026-05-06T12:00:00+02:00",
                    "estimatedTime": "2026-05-06T12:08:00+02:00",
                    "direction": "Tynnered",
                },
                {
                    "line": {"name": "6"},
                    "plannedTime": "2026-05-06T12:10:00+02:00",
                    "estimatedTime": "2026-05-06T12:10:00+02:00",
                    "isCancelled": True,
                },
            ]
        },
    )

    assert report["summary"]["total_departures"] == 2
    assert report["summary"]["delayed_departures"] == 1
    assert report["summary"]["cancelled_departures"] == 1
    assert report["summary"]["average_delay_minutes"] == 8.0
    assert report["summary"]["max_delay_minutes"] == 8.0
    assert report["summary"]["reliability_score"] == 45.5
    assert report["departures"][0]["delay_minutes"] == 8.0
    assert report["departures"][1]["cancelled"] is True


def test_reliability_report_handles_missing_estimated_time() -> None:
    report = build_reliability_report(
        stop_area_gid="9021014001760000",
        payload={
            "departures": [
                {
                    "line": "16",
                    "plannedTime": "2026-05-06T12:00:00+02:00",
                }
            ]
        },
    )

    assert report["summary"]["total_departures"] == 1
    assert report["summary"]["delayed_departures"] == 0
    assert report["summary"]["average_delay_minutes"] == 0.0
    assert report["departures"][0]["delay_minutes"] is None


def test_reliability_report_handles_invalid_time_values() -> None:
    report = build_reliability_report(
        stop_area_gid="9021014001760000",
        payload={
            "results": [
                {
                    "plannedTime": "not-a-date",
                    "estimatedTime": "2026-05-06T12:00:00+02:00",
                    "status": "cancelled",
                }
            ]
        },
    )

    assert report["summary"]["cancelled_departures"] == 1
    assert report["departures"][0]["delay_minutes"] is None


class ReliabilityFakeVasttrafikClient:
    async def get_departures(
        self,
        stop_area_gid: str,
        limit: int = 20,
    ) -> dict[str, Any]:
        return {
            "results": [
                {
                    "line": {"name": "11"},
                    "stopArea": {"gid": stop_area_gid},
                    "plannedTime": "2026-05-06T12:00:00+02:00",
                    "estimatedTime": "2026-05-06T12:03:00+02:00",
                }
            ]
        }


def override_reliability_client() -> ReliabilityFakeVasttrafikClient:
    return ReliabilityFakeVasttrafikClient()


client = TestClient(app)


def setup_function() -> None:
    app.dependency_overrides[get_vasttrafik_client] = override_reliability_client


def teardown_function() -> None:
    app.dependency_overrides.clear()


def test_reliability_endpoint_uses_mocked_vasttrafik_data() -> None:
    stop_area_gid = "9021014001760000"

    response = client.get(
        f"/api/reliability/{stop_area_gid}",
        params={"limit": 20},
    )

    assert response.status_code == 200

    body = response.json()

    assert body["stop_area_gid"] == stop_area_gid
    assert body["source"] == "vasttrafik-apr-v4"
    assert body["summary"]["total_departures"] == 1
    assert body["summary"]["delayed_departures"] == 1
    assert body["departures"][0]["delay_minutes"] == 3.0
