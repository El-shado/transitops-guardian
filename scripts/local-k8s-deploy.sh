#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
NAMESPACE="${NAMESPACE:-transitops-guardian}"

command -v kubectl >/dev/null 2>&1 || {
  echo "kubectl is required."
  exit 1
}

kubectl create namespace "${NAMESPACE}" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -k "${REPO_ROOT}/infra/k8s/overlays/dev"
kubectl -n "${NAMESPACE}" rollout status deployment/transitops-guardian
