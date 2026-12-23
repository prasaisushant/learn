#!/usr/bin/env bash
# Needs a small Kubernetes on this machine. The page explains how to install k3s.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
command -v k3s >/dev/null || { echo "k3s is missing. See the page for the installation." >&2; exit 1; }
cd "$(dirname "$0")"
k3s kubectl apply -f shop.yaml
k3s kubectl -n shop rollout status deployment/web --timeout=180s
k3s kubectl -n shop wait --for=condition=Ready pod/client --timeout=120s
echo "Ready. Try: sudo k3s kubectl -n shop exec client -- wget -qO- http://web"
