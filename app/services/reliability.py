from __future__ import annotations

from datetime import datetime
from typing import Any

DELAYED_DEPARTURE_WEIGHT = 35
CANCELLED_DEPARTURE_WEIGHT = 50
AVERAGE_DELAY_PENALTY_MULTIPLIER = 1.5
MAX_DELAY_PENALTY = 20

def build_reliability_report(
    stop_area_gid: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    departures = [
        _summarize_departure(departure)
        for departure in _extract_departures(payload)
    ]

    total_departures = len(departures)
    delayed_departures = sum(
        1
        for departure in departures
        if (departure["delay_minutes"] or 0) > 0 and not departure["cancelled"]
    )
    cancelled_departures = sum(
        1 for departure in departures if departure["cancelled"]
    )

    positive_delays = [
        departure["delay_minutes"]
        for departure in departures
        if departure["delay_minutes"] is not None and departure["delay_minutes"] > 0
    ]
    average_delay_minutes = _average(positive_delays)
    max_delay_minutes = max(positive_delays, default=0.0)

    return {
        "stop_area_gid": stop_area_gid,
        "source": "vasttrafik-apr-v4",
        "summary": {
            "total_departures": total_departures,
            "delayed_departures": delayed_departures,
            "cancelled_departures": cancelled_departures,
            "average_delay_minutes": average_delay_minutes,
            "max_delay_minutes": round(max_delay_minutes, 2),
            "reliability_score": _score_reliability(
                total_departures=total_departures,
                delayed_departures=delayed_departures,
                cancelled_departures=cancelled_departures,
                average_delay_minutes=average_delay_minutes,
            ),
        },
        "departures": departures,
    }


def _extract_departures(payload: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("results", "departures"):
        value = payload.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]

    embedded_data = payload.get("data")
    if isinstance(embedded_data, dict):
        return _extract_departures(embedded_data)

    if isinstance(embedded_data, list):
        return [item for item in embedded_data if isinstance(item, dict)]

    return []


def _summarize_departure(departure: dict[str, Any]) -> dict[str, Any]:
    planned_time = _string_or_none(departure.get("plannedTime"))
    estimated_time = _string_or_none(departure.get("estimatedTime"))

    return {
        "line": _line_name(departure),
        "direction": _string_or_none(
            departure.get("direction")
            or departure.get("destination")
            or departure.get("destinationName")
        ),
        "planned_time": planned_time,
        "estimated_time": estimated_time,
        "delay_minutes": _delay_minutes(planned_time, estimated_time),
        "cancelled": _is_cancelled(departure),
        "raw": departure,
    }


def _line_name(departure: dict[str, Any]) -> str | None:
    line = departure.get("line")
    if isinstance(line, dict):
        return _string_or_none(line.get("name") or line.get("shortName"))

    return _string_or_none(line)


def _delay_minutes(
    planned_time: str | None,
    estimated_time: str | None,
) -> float | None:
    planned = _parse_datetime(planned_time)
    estimated = _parse_datetime(estimated_time)

    if planned is None or estimated is None:
        return None

    try:
        return round((estimated - planned).total_seconds() / 60, 2)
    except TypeError:
        return None


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None

    try:
        normalized_value = value.replace("Z", "+00:00")
        return datetime.fromisoformat(normalized_value)
    except ValueError:
        return None


def _is_cancelled(value: Any) -> bool:
    if isinstance(value, dict):
        for key, item in value.items():
            key_normalized = key.lower()

            if "cancel" in key_normalized and _truthy_cancellation_value(item):
                return True

            if key_normalized in {"status", "state", "departurestate"}:
                if isinstance(item, str) and item.lower() in {"cancelled", "canceled"}:
                    return True

            if isinstance(item, dict | list) and _is_cancelled(item):
                return True

    if isinstance(value, list):
        return any(_is_cancelled(item) for item in value)

    return False


def _truthy_cancellation_value(value: Any) -> bool:
    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        return value.strip().lower() in {
            "true",
            "yes",
            "cancelled",
            "canceled",
            "cancelleddeparture",
        }

    if isinstance(value, dict):
        return bool(value)

    return value is not None


def _average(values: list[float]) -> float:
    if not values:
        return 0.0

    return round(sum(values) / len(values), 2)


def _score_reliability(
    total_departures: int,
    delayed_departures: int,
    cancelled_departures: int,
    average_delay_minutes: float,
) -> float | None:
    if total_departures == 0:
        return None

    delayed_rate = delayed_departures / total_departures
    cancelled_rate = cancelled_departures / total_departures
    delay_penalty = min(
    average_delay_minutes * AVERAGE_DELAY_PENALTY_MULTIPLIER,
    MAX_DELAY_PENALTY,
)

    score = (
    100
    - (delayed_rate * DELAYED_DEPARTURE_WEIGHT)
    - (cancelled_rate * CANCELLED_DEPARTURE_WEIGHT)
    - delay_penalty
)

    return round(max(score, 0), 2)


def _string_or_none(value: Any) -> str | None:
    if isinstance(value, str):
        return value

    return None
