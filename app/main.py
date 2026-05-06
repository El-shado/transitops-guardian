import time
from collections.abc import Awaitable, Callable

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.observability.metrics import (
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUESTS_TOTAL,
    normalize_path,
)

settings = get_settings()
configure_logging(settings.log_level)

logger = structlog.get_logger()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "OpenShift-ready DevSecOps and observability platform for "
            "public transport reliability."
        ),
    )

    app.include_router(api_router)

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST,
        )

    @app.middleware("http")
    async def request_logging_and_metrics_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        start_time = time.perf_counter()
        normalized_path = normalize_path(request.url.path)

        logger.info(
            "http_request_started",
            method=request.method,
            path=normalized_path,
        )

        response = await call_next(request)

        duration_seconds = time.perf_counter() - start_time

        HTTP_REQUESTS_TOTAL.labels(
            method=request.method,
            path=normalized_path,
            status_code=str(response.status_code),
        ).inc()

        HTTP_REQUEST_DURATION_SECONDS.labels(
            method=request.method,
            path=normalized_path,
        ).observe(duration_seconds)

        logger.info(
            "http_request_completed",
            method=request.method,
            path=normalized_path,
            status_code=response.status_code,
            duration_seconds=round(duration_seconds, 6),
        )

        return response

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        logger.error(
            "unhandled_exception",
            method=request.method,
            path=normalize_path(request.url.path),
            error=str(exc),
        )

        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    return app


app = create_app()
