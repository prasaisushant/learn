#!/bin/bash
# Downloads the images and builds the station page.
set -e
cd "$(dirname "$0")"
docker compose version > /dev/null || { echo "Docker Compose does not answer. Is Docker running?"; exit 1; }
docker pull -q composer:2
docker pull -q php:8.5-fpm
docker pull -q nginx:1.30
docker compose build -q
head -c 3000000 /dev/zero > small.jpg     # 3 MB of zeros, as a test for uploads
head -c 9500000 /dev/zero > large.jpg     # 9.5 MB
echo "Ready."
