#!/bin/bash
# Downloads the images for this lab.
set -e
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in node:24 node:24-slim node:24-alpine gcc:15 alpine:3.23; do
  docker pull -q "$image"
done
echo "Ready."
