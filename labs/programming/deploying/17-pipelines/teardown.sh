#!/bin/bash
# Removes everything that this lab has made.
cd "$(dirname "$0")"
docker rm -fv registry prices-test prices-prod prices-test-old prices-prod-old station-prices > /dev/null 2>&1
docker buildx rm runner > /dev/null 2>&1
# By name, not by number: the base image node:24-slim has the same number and must stay.
docker images --digests --format '{{.Repository}}:{{.Tag}} {{.Repository}}@{{.Digest}}' | grep '^localhost:8170/' | while read -r tag digest; do
  docker rmi "$tag" || docker rmi "$digest"
done > /dev/null 2>&1
docker rmi -f prices:ci > /dev/null 2>&1
docker volume rm bluecup-trivy > /dev/null 2>&1
rm -rf work broken
echo "Clean."
