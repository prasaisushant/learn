#!/bin/bash
# Removes the containers and the image of this lab. The downloaded base images stay.
docker rm -f trouble broken > /dev/null 2>&1
docker rmi -f trouble > /dev/null 2>&1
rm -f "$(dirname "$0")"/*.hprof
echo "Clean."
