#!/bin/bash
# Downloads the images and builds the booking of the tables.
set -e
cd "$(dirname "$0")"
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
docker pull -q ruby:4.0
docker pull -q ruby:4.0-slim
docker build -q -t booking booking
echo "Ready."
