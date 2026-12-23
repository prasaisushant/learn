#!/usr/bin/env bash
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
k3s kubectl delete namespace shop
