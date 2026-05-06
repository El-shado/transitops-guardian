from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.config import get_settings
from app.services.vasttrafik import (
    VasttrafikAPIError,
    VasttrafikClient,
    VasttrafikConfigurationError,
    VasttrafikUnauthorizedError,
)

router = APIRouter(prefix="/api", tags=["transit"])


def get_vasttrafik_client() -> VasttrafikClient:
    settings = get_settings()

    return VasttrafikClient(
        base_url=settings.vasttrafik_base_url,
        api_path=settings.vasttrafik_api_path,
        token=settings.vasttrafik_token,
        timeout_seconds=settings.vasttrafik_timeout_seconds,
    )


@router.get("/stops/search")
async def search_stops(
    q: str = Query(..., min_length=2, max_length=100),
    limit: int = Query(5, ge=1, le=20),
    client: VasttrafikClient = Depends(get_vasttrafik_client),
) -> dict[str, Any]:
    try:
        data = await client.search_locations(query=q, limit=limit)

        return {
            "query": q,
            "limit": limit,
            "source": "vasttrafik-apr-v4",
            "data": data,
        }

    except VasttrafikConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except VasttrafikUnauthorizedError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except VasttrafikAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/departures/{stop_area_gid}")
async def get_departures(
    stop_area_gid: str,
    limit: int = Query(20, ge=1, le=50),
    client: VasttrafikClient = Depends(get_vasttrafik_client),
) -> dict[str, Any]:
    try:
        data = await client.get_departures(
            stop_area_gid=stop_area_gid,
            limit=limit,
        )

        return {
            "stop_area_gid": stop_area_gid,
            "limit": limit,
            "source": "vasttrafik-apr-v4",
            "data": data,
        }

    except VasttrafikConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except VasttrafikUnauthorizedError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except VasttrafikAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
