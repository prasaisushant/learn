#!/bin/bash
# Removes containers, images, volume and build results of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker rm -f till-net broken > /dev/null 2>&1
docker rmi -f till-net till-net:chiseled till-net:broken > /dev/null 2>&1
docker run --rm -v "$PWD:/lab" debian:13-slim rm -rf /lab/out /lab/till/bin /lab/till/obj /lab/broken
docker volume rm lab-nuget > /dev/null 2>&1
echo "Clean."
