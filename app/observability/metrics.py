from prometheus_client import Counter, Histogram

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests.",
    ["method", "path", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds.",
    ["method", "path"],
)

VASTTRAFIK_API_REQUESTS_TOTAL = Counter(
    "vasttrafik_api_requests_total",
    "Total number of outgoing requests to the Vasttrafik API.",
    ["endpoint", "outcome"],
)

VASTTRAFIK_API_REQUEST_DURATION_SECONDS = Histogram(
    "vasttrafik_api_request_duration_seconds",
    "Outgoing Vasttrafik API request duration in seconds.",
    ["endpoint"],
)


def normalize_path(path: str) -> str:
    if path.startswith("/api/departures/"):
        return "/api/departures/{stop_area_gid}"

    return path
