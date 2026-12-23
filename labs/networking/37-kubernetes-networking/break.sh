#!/usr/bin/env bash
# break.sh 1, 2 or 3
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
k="k3s kubectl -n shop"
cd "$(dirname "$0")"
case ${1:-1} in
  1) $k patch service web -p '{"spec":{"selector":{"app":"webshop"}}}' ;;
  2) $k patch service web -p '{"spec":{"ports":[{"port":80,"targetPort":80,"nodePort":30080}]}}' ;;
  3) $k apply -f policy.yaml && $k delete networkpolicy allow-dns ;;
esac >/dev/null
echo "Something is broken now: sudo k3s kubectl -n shop exec client -- wget -T 3 -qO- http://web"
