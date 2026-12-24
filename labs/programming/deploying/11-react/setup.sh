#!/bin/bash
# Downloads the images of this lab.
set -e
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
docker pull -q node:24-slim
docker pull -q nginx:1.30-alpine
echo "Ready."
