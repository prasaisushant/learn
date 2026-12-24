#!/bin/bash
# Downloads the images and builds the cash desk service of this lab.
set -e
cd "$(dirname "$0")"
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in node:24-slim eclipse-temurin:25-jre; do
  docker pull -q "$image"
done
docker build -q -t till .
echo "Ready."
