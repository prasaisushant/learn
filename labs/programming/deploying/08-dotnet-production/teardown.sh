#!/bin/bash
# Removes containers, volumes, networks and images of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker rm -f desk > /dev/null 2>&1
docker compose down > /dev/null 2>&1
[ -d broken ] && docker compose -f broken/compose.yaml down -v > /dev/null 2>&1
rm -rf broken cookies.txt stacks.txt heap.txt
docker volume rm desk-keys desk-tmp > /dev/null 2>&1
docker rmi -f desk dotnet-tools > /dev/null 2>&1
echo "Clean."
