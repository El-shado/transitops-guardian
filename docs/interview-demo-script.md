# Interview Demo Script

## 1. Why I Built This

I wanted a portfolio project that looks like real platform work rather than only
application code. Public transport is a useful domain because reliability, upstream API
failures, metrics, and deployment safety all matter.

## 2. What The Service Does

Show the FastAPI app:

```bash
make run
```

Open:

- `/healthz`
- `/readyz`
- `/docs`
- `/metrics`

Explain that the app can run without `VASTTRAFIK_TOKEN`, and real API endpoints return
`503` until credentials are provided.

## 3. Västtrafik Integration

Walk through:

- `app/services/vasttrafik.py`
- `app/api/transit.py`
- `.env.example`

Key points:

- Bearer token comes only from `VASTTRAFIK_TOKEN`.
- Tests use fakes, not real credentials.
- HTTP failures are mapped to clear API responses.

## 4. Reliability Feature

Open:

- `app/services/reliability.py`
- `tests/test_reliability.py`

Explain:

- planned and estimated times are compared defensively
- missing or invalid times do not crash the service
- cancellations are detected defensively from multiple possible fields
- score is a small demo heuristic, not a production transport KPI

## 5. CI/CD

Open:

- `.github/workflows/ci.yml`

Explain:

- Python 3.12 is the target runtime
- Ruff catches style/import issues
- mypy catches typing drift
- pytest runs with coverage
- Bandit and pip-audit provide security gates

## 6. DevSecOps

Open:

- `.github/workflows/devsecops.yml`

Explain:

- Gitleaks scans for secrets
- Trivy scans filesystem and image risks
- ZAP baseline demonstrates DAST and is initially non-blocking for tuning

## 7. Observability

Show:

- `app/observability/metrics.py`
- `/metrics`
- `infra/grafana/transitops-dashboard.json`

Talking points:

- HTTP metrics include normalized paths
- external Västtrafik API calls have endpoint/outcome metrics
- JSON logs are ready for Loki parsing
- reliability score can be visualized in Grafana

## 8. Kubernetes And OpenShift

Run:

```bash
kubectl kustomize infra/k8s/overlays/dev
```

Open:

- `infra/k8s/base/deployment.yaml`
- `infra/k8s/overlays/dev/kustomization.yaml`
- `infra/k8s/openshift/route.yaml`

Explain:

- non-root security context
- read-only root filesystem
- liveness and readiness probes
- ConfigMap and Secret separation
- optional OpenShift Route

## 9. GitOps

Open:

- `infra/argocd/application.yaml`

Explain:

- ArgoCD points at the dev overlay
- automated sync uses prune and self-heal
- repo URL is a placeholder until the project is published

## 10. How I Would Extend It In A Team

- publish images to GHCR
- add Prometheus Operator ServiceMonitor
- manage secrets with External Secrets or Sealed Secrets
- tune ZAP and Trivy policies with the team
- add OpenTelemetry tracing once there are more service dependencies
- add SLOs for external API availability and reliability endpoint latency
