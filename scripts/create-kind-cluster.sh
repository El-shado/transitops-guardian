#!/usr/bin/env bash
set -euo pipefail

CLUSTER_NAME="${CLUSTER_NAME:-transitops-guardian}"

command -v kind >/dev/null 2>&1 || {
  echo "kind is required. Install it first: https://kind.sigs.k8s.io/"
  exit 1
}

kind create cluster --name "${CLUSTER_NAME}" --wait 120s
kubectl cluster-info --context "kind-${CLUSTER_NAME}"
