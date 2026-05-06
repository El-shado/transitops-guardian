# TransitOps Guardian

TransitOps Guardian is a DevOps/SRE portfolio project for public transport reliability.
It runs a FastAPI service that talks to the Västtrafik public transport API, exposes
Prometheus metrics, emits structured JSON logs, and ships with CI/CD, DevSecOps,
Docker, Kubernetes/OpenShift, Grafana, Loki, and ArgoCD-ready assets.

The project is intentionally honest: it is a local and GitHub-ready demo, not a claim
that it has been deployed to a real Västtrafik environment.

## Why This Exists

The goal is to show the kind of platform thinking expected from a DevOps Engineer:
small production-grade services, observable APIs, secure delivery pipelines, and
deployment manifests that can move from a laptop to Kubernetes or OpenShift.

Public transport is a strong demo domain because reliability matters, upstream APIs
can fail, and the operational questions are concrete:

- Is the service healthy?
- Is the external Västtrafik API reachable?
- Are departures delayed or cancelled?
- Can the team see failures in metrics and logs?
- Can changes move through automated quality and security gates?

## Västtrafik Stack Mapping

This project maps common platform engineering concerns to a transport API context:

| Area | Project implementation |
| --- | --- |
| Backend service | FastAPI application with health, transit, reliability, and metrics endpoints |
| Public transport integration | Västtrafik API proxy using `/pr/v4`, Bearer token auth, and safe 503 behavior when no token is configured |
| Observability | Prometheus metrics, Grafana dashboard JSON, Loki-friendly JSON logs |
| Containers | Python 3.12 slim image, non-root runtime user, no secrets baked into the image |
| Kubernetes/OpenShift | Kustomize base/dev overlays, probes, resources, non-root security context, optional OpenShift Route |
| GitOps | ArgoCD Application manifest with automated prune and self-heal |
| DevSecOps | GitHub Actions for Ruff, mypy, pytest, Bandit, pip-audit, Gitleaks, Trivy, and OWASP ZAP baseline |

## Architecture

```mermaid
flowchart LR
    Developer[Developer] --> GitHub[GitHub Repository]
    GitHub --> CI[GitHub Actions CI]
    CI --> Registry[Container Registry]
    GitHub --> ArgoCD[ArgoCD]
    ArgoCD --> K8s[Kubernetes / OpenShift]
    K8s --> API[FastAPI TransitOps Guardian]
    API --> Vasttrafik[Västtrafik API /pr/v4]
    API --> Prometheus[Prometheus /metrics]
    Prometheus --> Grafana[Grafana Dashboard]
    API --> Logs[JSON Logs]
    Logs --> Loki[Loki]
```

## Tech Stack

- Python 3.12 target runtime
- FastAPI and Uvicorn
- httpx for async Västtrafik API calls
- prometheus-client for metrics
- structlog for JSON logs
- pytest, pytest-cov, Ruff, mypy
- Bandit and pip-audit
- Docker or Podman
- Kubernetes, Kustomize, OpenShift-compatible manifests
- ArgoCD GitOps manifest
- Grafana dashboard JSON
- GitHub Actions CI and DevSecOps workflows

## Local Setup

```bash
python -m venv .venv
source .venv/Scripts/activate  # Git Bash on Windows
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

PowerShell activation:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

## Environment Variables

Copy the example file if you want local overrides:

```bash
cp .env.example .env
```

| Variable | Required | Description |
| --- | --- | --- |
| `APP_NAME` | No | Service display name |
| `APP_VERSION` | No | Application version |
| `ENVIRONMENT` | No | Runtime environment label |
| `LOG_LEVEL` | No | Python/structlog log level |
| `VASTTRAFIK_BASE_URL` | No | Defaults to `https://ext-api.vasttrafik.se` |
| `VASTTRAFIK_API_PATH` | No | Defaults to `/pr/v4` |
| `VASTTRAFIK_TOKEN` | Only for real API calls | Bearer token for Västtrafik. Never commit it. |
| `VASTTRAFIK_TIMEOUT_SECONDS` | No | External API timeout |

The service starts without `VASTTRAFIK_TOKEN`. Real Västtrafik-dependent endpoints
return `503` until a token is provided.

## Running The App

```bash
make run
```

Or directly:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open:

- Health: `http://127.0.0.1:8000/healthz`
- Readiness: `http://127.0.0.1:8000/readyz`
- Metrics: `http://127.0.0.1:8000/metrics`
- OpenAPI docs: `http://127.0.0.1:8000/docs`

## API Examples

Health:

```bash
curl http://127.0.0.1:8000/healthz
```

Search stops:

```bash
curl "http://127.0.0.1:8000/api/stops/search?q=Brunnsparken&limit=5"
```

Departures:

```bash
curl "http://127.0.0.1:8000/api/departures/9021014001760000?limit=20"
```

Reliability summary:

```bash
curl "http://127.0.0.1:8000/api/reliability/9021014001760000?limit=20"
```

Example reliability response:

```json
{
  "stop_area_gid": "9021014001760000",
  "source": "vasttrafik-apr-v4",
  "summary": {
    "total_departures": 20,
    "delayed_departures": 4,
    "cancelled_departures": 1,
    "average_delay_minutes": 2.5,
    "max_delay_minutes": 8,
    "reliability_score": 79.5
  },
  "departures": []
}
```

The exact score depends on live departure data and the local scoring heuristic.

## Quality Commands

```bash
make install
make test
make lint
make typecheck
make security
```

Equivalent direct commands:

```bash
pytest
ruff check .
mypy app
bandit -r app
pip-audit -r requirements.txt
```

## Docker Usage

Build:

```bash
make docker-build
```

Run:

```bash
make docker-run
```

With a real Västtrafik token:

```bash
docker run --rm -p 8000:8000 -e VASTTRAFIK_TOKEN="$VASTTRAFIK_TOKEN" transitops-guardian:local
```

The Docker image uses `python:3.12-slim`, installs runtime dependencies only, runs
as a non-root user, exposes port `8000`, and includes a container healthcheck.

## Kubernetes And OpenShift

Render the dev overlay:

```bash
kubectl kustomize infra/k8s/overlays/dev
```

Deploy to a local cluster:

```bash
kubectl create namespace transitops-guardian --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -k infra/k8s/overlays/dev
```

Before using a real token, replace the example secret with a real cluster secret:

```bash
kubectl -n transitops-guardian create secret generic transitops-guardian-secrets \
  --from-literal=VASTTRAFIK_TOKEN="$VASTTRAFIK_TOKEN" \
  --dry-run=client -o yaml | kubectl apply -f -
```

OpenShift notes:

- The manifests avoid privileged containers and require `runAsNonRoot`.
- The container filesystem is read-only at runtime.
- Resource requests/limits and health probes are defined.
- `infra/k8s/openshift/route.yaml` is optional and not part of the vanilla Kubernetes overlay.
- In a real OpenShift setup, image pull secrets, routes, service monitors, and namespace policies would usually be managed by the platform team.

Optional local helpers:

```bash
./scripts/create-kind-cluster.sh
./scripts/local-k8s-deploy.sh
./scripts/delete-kind-cluster.sh
```

## ArgoCD GitOps

The ArgoCD application lives at:

```text
infra/argocd/application.yaml
```

Before applying it, replace:

```text
https://github.com/YOUR_GITHUB_USERNAME/transitops-guardian.git
```

with the real repository URL. The application points to:

```text
infra/k8s/overlays/dev
```

and enables automated sync with prune and self-heal.

## DevSecOps Pipeline

The CI workflow runs on pushes to `main`/`master` and on pull requests:

- install dependencies on Python 3.12
- Ruff linting
- mypy type checking
- pytest with coverage
- Bandit SAST scan
- pip-audit SCA scan

The DevSecOps workflow adds:

- Gitleaks secret scanning
- Trivy filesystem scanning
- Trivy container image scanning
- OWASP ZAP baseline DAST scan against a temporary local app

The ZAP baseline job is marked `continue-on-error` in the first version because DAST
rules often need tuning before becoming a hard gate.

## Observability

Prometheus metrics are exposed at `/metrics`.

Implemented metrics include:

- `http_requests_total{method,path,status_code}`
- `http_request_duration_seconds{method,path}`
- `vasttrafik_api_requests_total{endpoint,outcome}`
- `vasttrafik_api_request_duration_seconds{endpoint}`
- `transit_reliability_score{stop_area_gid}`
- `transit_delayed_departures_total{stop_area_gid}`
- `transit_cancelled_departures_total{stop_area_gid}`

Dynamic paths are normalized, for example:

- `/api/departures/{stop_area_gid}`
- `/api/reliability/{stop_area_gid}`

Grafana dashboard JSON:

```text
infra/grafana/transitops-dashboard.json
```

Dashboard panels cover HTTP request rate, p95 latency, HTTP status codes,
Västtrafik API outcomes, Västtrafik API latency, and reliability signals.

## Loki-Friendly Logging

The app logs JSON through `structlog`, which makes logs easy to parse in Loki.

Example LogQL queries:

```logql
{app="transitops-guardian"} | json | level="error"
```

```logql
{app="transitops-guardian"} | json | event="http_request_completed" | duration_seconds > 1
```

```logql
{app="transitops-guardian"} | json | event="unhandled_exception"
```

## Ansible

A small optional Ansible playbook is included:

```bash
ansible-playbook infra/ansible/site.yml
```

It checks for `kubectl`, renders the kustomize overlay, ensures the namespace exists,
and applies the dev overlay. It is intentionally simple so the Kubernetes manifests
remain the source of truth.

## Interview Talking Points

- I built a small service around a real public transport API rather than a synthetic todo app.
- The app is safe to run without credentials and returns a clear `503` for real API calls when the token is missing.
- I separated external API access, reliability parsing, routing, and observability.
- Metrics use normalized labels to avoid cardinality problems from dynamic stop IDs.
- Logs are structured JSON so Loki can parse fields without regex-heavy pipelines.
- CI includes code quality, tests, type checking, SAST, and dependency scanning.
- The deployment manifests are Kubernetes-first and OpenShift-friendly.
- ArgoCD makes the intended delivery model explicit even before a real cluster is attached.

## Implemented vs Next Steps

Implemented:

- FastAPI service with health, readiness, transit, reliability, and metrics endpoints
- Västtrafik `/pr/v4` client using Bearer token auth from `VASTTRAFIK_TOKEN`
- Prometheus metrics and Grafana dashboard JSON
- JSON logging suitable for Loki
- Dockerfile and Makefile
- Kubernetes/OpenShift-ready manifests with kustomize
- ArgoCD Application manifest
- GitHub Actions CI and DevSecOps workflows
- Unit tests using fakes, no real Västtrafik token required

Next steps:

- Publish the image to GHCR and update the kustomize image placeholder.
- Attach a real Prometheus/Grafana/Loki stack and capture screenshots.
- Tune ZAP baseline rules after the first real workflow run.
- Add OpenTelemetry tracing if distributed traces become useful.
- Add a ServiceMonitor if the target cluster uses Prometheus Operator.

## Screenshots

Placeholders for a completed demo:

- FastAPI Swagger UI
- `/metrics` output
- Grafana TransitOps dashboard
- GitHub Actions CI run
- ArgoCD application sync status
- Kubernetes/OpenShift workload view

## LinkedIn Post Draft

I built TransitOps Guardian as a hands-on DevOps/SRE portfolio project around a real
public transport use case.

It is a FastAPI service integrating with the Västtrafik API, with Prometheus metrics,
Grafana dashboard JSON, Loki-friendly structured logs, Docker, Kubernetes/OpenShift
manifests, ArgoCD GitOps, and GitHub Actions quality/security gates.

The point was not just to write an API, but to show the operational wrapper around it:
health checks, dependency failure handling, CI/CD, DevSecOps scans, observability, and
deployment assets that an engineering team could discuss in a real interview.

Repo: `<add GitHub URL>`
