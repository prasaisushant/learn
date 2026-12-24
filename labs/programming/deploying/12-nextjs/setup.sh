#!/bin/bash
# Downloads the image of this lab.
set -e
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
docker pull -q node:24-slim
echo "Ready."
