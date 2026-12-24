#!/bin/bash
# Removes containers, images and build results of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker rm -f guest plain broken > /dev/null 2>&1
docker rm -f guest-api api > /dev/null 2>&1
docker network rm guest-net > /dev/null 2>&1
docker rmi -f guest guest:broken > /dev/null 2>&1
rm -rf broken guest/node_modules guest/dist
echo "Clean."
