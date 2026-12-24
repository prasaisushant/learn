#!/bin/bash
# Removes containers, volumes and build results of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker rm -f orders broken > /dev/null 2>&1
docker rmi -f orders orders:broken > /dev/null 2>&1
docker run --rm -v "$PWD:/lab" eclipse-temurin:25-jre rm -rf /lab/orders/target /lab/orders/dependency-reduced-pom.xml /lab/orders/build /lab/orders/.gradle /lab/broken /lab/hello/Hello.class
docker volume rm lab-m2 lab-gradle > /dev/null 2>&1
echo "Clean."
