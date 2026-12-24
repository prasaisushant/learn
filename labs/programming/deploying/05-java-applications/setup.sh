#!/bin/bash
# Downloads the images, builds the stock service and starts a database for it.
set -e
cd "$(dirname "$0")"
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in maven:3.9-eclipse-temurin-25 eclipse-temurin:25-jre tomcat:11-jre25-temurin postgres:18-alpine; do
  docker pull -q "$image"
done
docker network inspect cafe > /dev/null 2>&1 || docker network create cafe > /dev/null
docker volume create lab-m2 > /dev/null
docker rm -f db > /dev/null 2>&1 || true
docker run -d --name db --network cafe -e POSTGRES_PASSWORD=lab -e POSTGRES_DB=stock postgres:18-alpine > /dev/null
echo "Building the stock service. The first build takes a few minutes."
docker build -q -t stock stock
echo "Ready."
