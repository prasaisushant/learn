#!/bin/bash
# Downloads the images of this lab.
set -e
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in elixir:1.20-slim debian:13-slim debian:12-slim denoland/deno:latest perl:5.44-slim; do docker pull -q $image; done
echo "Ready."
