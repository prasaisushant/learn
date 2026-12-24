#!/bin/bash
# Replaces the good service by a broken one. The file is my.yaml, change it and apply it again.
set -e
cd "$(dirname "$0")"
k() { docker exec -i cluster kubectl "$@"; }
k get nodes > /dev/null || { echo "Run ./setup.sh first."; exit 1; }
k delete deployment,service ginger --ignore-not-found
k exec -i deploy/db -- psql -q -U postgres -c 'drop table if exists orders'
k exec -i deploy/db -- psql -q -U postgres < sql/0-start.sql
cp k8s/broken.yaml my.yaml
k apply -f - < my.yaml
echo "Broken. Repair my.yaml, then: docker exec -i cluster kubectl apply -f - < my.yaml"
