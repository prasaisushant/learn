#!/bin/bash
# Removes everything that this lab has made.
cd "$(dirname "$0")"
docker rm -f registry prices-test prices-prod prices-test-old prices-prod-old station-prices > /dev/null 2>&1
docker buildx rm runner > /dev/null 2>&1
docker images --format '{{.Repository}}:{{.Tag}}' | grep '^localhost:8170/' | grep -v '<none>' | xargs -r docker rmi > /dev/null 2>&1
docker rmi -f prices:ci > /dev/null 2>&1
docker volume rm bluecup-trivy > /dev/null 2>&1
rm -rf work broken
echo "Clean."
