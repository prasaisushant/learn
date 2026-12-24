#!/bin/bash
# Downloads the images of this lab.
set -e
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in gcc:15 debian:12-slim debian:13-slim alpine:3.23; do docker pull -q $image; done
echo "Ready."
