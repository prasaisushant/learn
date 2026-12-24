#!/bin/bash
# Downloads the images and creates two volumes in which Maven and Gradle keep their downloads.
set -e
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in eclipse-temurin:25-jdk eclipse-temurin:25-jre eclipse-temurin:17-jre maven:3.9-eclipse-temurin-25 gradle:9-jdk25; do
  docker pull -q "$image"
done
docker volume create lab-m2 > /dev/null
docker volume create lab-gradle > /dev/null
echo "Ready."
