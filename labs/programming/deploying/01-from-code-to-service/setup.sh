#!/bin/bash
# Downloads the images for this lab, so that the steps do not have to wait.
set -e
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in node:24-slim maven:3.9-eclipse-temurin-25 eclipse-temurin:25-jre gcc:15 debian:13-slim; do
  docker pull -q "$image"
done
echo "Ready."
