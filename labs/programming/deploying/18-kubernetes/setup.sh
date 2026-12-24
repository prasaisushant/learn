#!/bin/bash
# Starts a small Kubernetes cluster (K3s) in one container, with a database and three images.
set -e
cd "$(dirname "$0")"
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in rancher/k3s:v1.37.4-k3s1 node:24-slim postgres:18-alpine; do docker pull -q "$image"; done
for v in 1 2 3; do docker build -q --build-arg VERSION=$v -t ginger:$v app; done
docker rm -fv cluster > /dev/null 2>&1 || true
docker run -d --name cluster --privileged --tmpfs /run --tmpfs /var/run -p 127.0.0.1:8180:30080 \
  rancher/k3s:v1.37.4-k3s1 server --disable traefik,metrics-server \
  --kubelet-arg=image-gc-high-threshold=100 --kubelet-arg=image-gc-low-threshold=99 > /dev/null
k() { docker exec -i cluster kubectl "$@"; }
echo "waiting for the cluster, about one minute"
until k get serviceaccount default > /dev/null 2>&1; do sleep 2; done
docker save ginger:1 ginger:2 ginger:3 postgres:18-alpine | docker exec -i cluster ctr images import - > /dev/null
k apply -f - < k8s/database.yaml
k rollout status deployment db --timeout=180s
sleep 2
k exec -i deploy/db -- psql -q -U postgres < sql/0-start.sql
echo "Ready."
