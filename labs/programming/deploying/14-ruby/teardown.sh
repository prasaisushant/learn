#!/bin/bash
# Removes containers and images of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker rm -f booking broken > /dev/null 2>&1
docker rmi -f booking booking:broken > /dev/null 2>&1
rm -rf broken
echo "Clean."
