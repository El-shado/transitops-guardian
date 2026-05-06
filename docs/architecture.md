# Architecture

TransitOps Guardian is a small FastAPI service designed to show production-oriented
platform engineering around a real public transport API.

## Runtime Flow

```mermaid
sequenceDiagram
    participant Client
    participant API as FastAPI
    participant Service as VasttrafikClient
    participant Vasttrafik as Västtrafik API
    participant Prom as Prometheus
    participant Loki

    Client->>API: GET /api/reliability/{stop_area_gid}
    API->>Service: get_departures(stop_area_gid, limit)
    Service->>Vasttrafik: GET /pr/v4/stop-areas/{gid}/departures
    Vasttrafik-->>Service: departure payload
    Service-->>API: JSON payload
    API->>API: calculate reliability summary
    API-->>Client: reliability response
    Prom->>API: scrape /metrics
    API-->>Loki: structured JSON logs via stdout
```

## Service Boundaries

- `app/api`: FastAPI routes and dependency wiring.
- `app/services/vasttrafik.py`: Västtrafik HTTP client and API error mapping.
- `app/services/reliability.py`: Defensive parsing and reliability scoring.
- `app/observability/metrics.py`: Prometheus metric definitions and path normalization.
- `app/core`: settings and structured logging configuration.

## Failure Handling

The service can start without external credentials. If `VASTTRAFIK_TOKEN` is missing,
Västtrafik-dependent endpoints return `503` instead of failing at startup. That keeps
health checks, docs, metrics, and local tests usable in CI and demo environments.

## OpenShift Adaptation

The Kubernetes manifests already include non-root execution, read-only root filesystem,
probes, and resource limits. In a real OpenShift team, the next platform-specific
additions would likely be:

- namespace/project ownership labels
- image stream or internal registry strategy
- Route or ingress policy
- ServiceMonitor for Prometheus Operator
- sealed secrets or External Secrets integration
- network policies and egress controls for the Västtrafik API

## OpenTelemetry Next Step

OpenTelemetry is intentionally left as a next step. The app already has useful metrics
and logs; tracing becomes more valuable once the service has more internal dependencies
or a real cluster-level collector.
