import time
from typing import Any

import httpx

from app.observability.metrics import (
    VASTTRAFIK_API_REQUEST_DURATION_SECONDS,
    VASTTRAFIK_API_REQUESTS_TOTAL,
)


class VasttrafikConfigurationError(Exception):
    """Raised when the Vasttrafik client is missing required configuration."""


class VasttrafikAPIError(Exception):
    """Raised when the Vasttrafik API returns an unexpected error."""


class VasttrafikUnauthorizedError(Exception):
    """Raised when the Vasttrafik API token is invalid or expired."""


class VasttrafikClient:
    def __init__(
        self,
        base_url: str,
        api_path: str,
        token: str | None,
        timeout_seconds: float = 10.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_path = api_path.strip("/")
        self.token = token
        self.timeout_seconds = timeout_seconds

    def _headers(self) -> dict[str, str]:
        if not self.token:
            raise VasttrafikConfigurationError(
                "Vasttrafik API token is not configured."
            )

        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }

    def _url(self, path: str) -> str:
        clean_path = path.lstrip("/")
        return f"{self.base_url}/{self.api_path}/{clean_path}"

    @staticmethod
    def _endpoint_label(path: str) -> str:
        if path.startswith("/stop-areas/") and path.endswith("/departures"):
            return "/stop-areas/{stop_area_gid}/departures"

        return path

    async def _get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        endpoint_label = self._endpoint_label(path)
        start_time = time.perf_counter()
        outcome = "success"

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.get(
                    self._url(path),
                    params=params,
                    headers=self._headers(),
                )

            if response.status_code == 401:
                outcome = "unauthorized"
                raise VasttrafikUnauthorizedError(
                    "Vasttrafik API token is unauthorized or expired."
                )

            response.raise_for_status()
            data = response.json()

            if not isinstance(data, dict):
                outcome = "invalid_json"
                raise VasttrafikAPIError("Vasttrafik API returned a non-object JSON response.")

            return data

        except VasttrafikConfigurationError:
            outcome = "configuration_error"
            raise
        except httpx.HTTPStatusError as exc:
            outcome = "http_error"
            raise VasttrafikAPIError(
                f"Vasttrafik API returned HTTP {exc.response.status_code}."
            ) from exc
        except httpx.RequestError as exc:
            outcome = "request_error"
            raise VasttrafikAPIError(
                "Could not reach Vasttrafik API."
            ) from exc
        finally:
            duration_seconds = time.perf_counter() - start_time

            VASTTRAFIK_API_REQUESTS_TOTAL.labels(
                endpoint=endpoint_label,
                outcome=outcome,
            ).inc()

            VASTTRAFIK_API_REQUEST_DURATION_SECONDS.labels(
                endpoint=endpoint_label,
            ).observe(duration_seconds)

    async def search_locations(self, query: str, limit: int = 5) -> dict[str, Any]:
        return await self._get(
            "/locations/by-text",
            params={
                "input": query,
                "limit": limit,
            },
        )

    async def get_departures(
        self,
        stop_area_gid: str,
        limit: int = 20,
    ) -> dict[str, Any]:
        return await self._get(
            f"/stop-areas/{stop_area_gid}/departures",
            params={
                "limit": limit,
            },
        )
