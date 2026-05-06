from prometheus_client import Counter, Gauge, Histogram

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

TRANSIT_RELIABILITY_SCORE = Gauge(
    "transit_reliability_score",
    "Latest calculated public transport reliability score.",
    ["stop_area_gid"],
)

TRANSIT_DELAYED_DEPARTURES_TOTAL = Counter(
    "transit_delayed_departures_total",
    "Total delayed departures observed in reliability checks.",
    ["stop_area_gid"],
)

TRANSIT_CANCELLED_DEPARTURES_TOTAL = Counter(
    "transit_cancelled_departures_total",
    "Total cancelled departures observed in reliability checks.",
    ["stop_area_gid"],
)


def normalize_path(path: str) -> str:
    if path.startswith("/api/departures/"):
        return "/api/departures/{stop_area_gid}"

    if path.startswith("/api/reliability/"):
        return "/api/reliability/{stop_area_gid}"

    return path
