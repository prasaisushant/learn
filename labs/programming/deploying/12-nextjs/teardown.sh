#!/bin/bash
# Removes containers, images and build results of this lab. The downloaded base image stays.
cd "$(dirname "$0")" || exit 1
docker rm -f airport1 airport2 broken > /dev/null 2>&1
docker rmi -f airport airport:broken > /dev/null 2>&1
rm -rf broken airport/node_modules airport/.next
echo "Clean."
