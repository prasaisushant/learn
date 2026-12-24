#!/bin/bash
# Removes containers, network, volume and build results of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker rm -f stock broken db tomcat > /dev/null 2>&1
docker rmi -f stock > /dev/null 2>&1
docker run --rm -v "$PWD:/lab" eclipse-temurin:25-jre rm -rf /lab/legacy/target /lab/stock/target
rm -f broken.env
docker network rm cafe > /dev/null 2>&1
docker volume rm lab-m2 > /dev/null 2>&1
echo "Clean."
