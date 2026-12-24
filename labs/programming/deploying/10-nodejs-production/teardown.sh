#!/bin/bash
# Removes containers and diagnostic files of this lab. The downloaded base image stays.
cd "$(dirname "$0")" || exit 1
docker rm -f kitchen broken > /dev/null 2>&1
docker run --rm -v "$PWD:/lab" node:24-slim rm -rf /lab/files
echo "Clean."
