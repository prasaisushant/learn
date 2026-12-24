#!/bin/bash
# Downloads the images and builds the service "trouble".
set -e
cd "$(dirname "$0")"
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in eclipse-temurin:25-jdk eclipse-temurin:25-jre; do
  docker pull -q "$image"
done
docker build -q -t trouble app
echo "Ready."
