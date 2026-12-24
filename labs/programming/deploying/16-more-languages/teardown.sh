#!/bin/bash
# Removes containers and images of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker rm -f stamps prices broken > /dev/null 2>&1
docker rmi -f stamps receipts stamps:broken receipts:broken > /dev/null 2>&1
rm -rf broken
echo "Clean."
