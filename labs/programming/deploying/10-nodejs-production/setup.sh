#!/bin/bash
# Downloads the image of this lab and makes a folder for the diagnostic files.
set -e
cd "$(dirname "$0")"
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
docker pull -q node:24-slim
mkdir -p files && chmod 777 files
echo "Ready."
