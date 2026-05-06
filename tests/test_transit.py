from typing import Any

from fastapi.testclient import TestClient

from app.api.transit import get_vasttrafik_client
from app.main import app


class FakeVasttrafikClient:
    async def search_locations(self, query: str, limit: int = 5) -> dict[str, Any]:
        return {
            "results": [
                {
                    "gid": "9021014001760000",
                    "name": query,
                    "locationType": "stoparea",
                }
            ]
        }

    async def get_departures(
        self,
        stop_area_gid: str,
        limit: int = 20,
    ) -> dict[str, Any]:
        return {
            "results": [
                {
                    "serviceJourney": {
                        "gid": "fake-service-journey",
                    },
                    "line": {
                        "name": "1",
                        "transportMode": "tram",
                    },
                    "stopArea": {
                        "gid": stop_area_gid,
                        "name": "Fake Stop",
                    },
                    "plannedTime": "2026-05-06T12:00:00+02:00",
                    "estimatedTime": "2026-05-06T12:02:00+02:00",
                }
            ]
        }


def override_vasttrafik_client() -> FakeVasttrafikClient:
    return FakeVasttrafikClient()


client = TestClient(app)


def setup_function() -> None:
    app.dependency_overrides[get_vasttrafik_client] = override_vasttrafik_client


def teardown_function() -> None:
    app.dependency_overrides.clear()


def test_search_stops_returns_vasttrafik_data() -> None:
    response = client.get(
        "/api/stops/search",
        params={
            "q": "Brunnsparken",
            "limit": 3,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["query"] == "Brunnsparken"
    assert body["limit"] == 3
    assert body["source"] == "vasttrafik-apr-v4"
    assert body["data"]["results"][0]["name"] == "Brunnsparken"


def test_get_departures_returns_vasttrafik_data() -> None:
    stop_area_gid = "9021014001760000"

    response = client.get(
        f"/api/departures/{stop_area_gid}",
        params={
            "limit": 10,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["stop_area_gid"] == stop_area_gid
    assert body["limit"] == 10
    assert body["source"] == "vasttrafik-apr-v4"
    assert body["data"]["results"][0]["stopArea"]["gid"] == stop_area_gid
