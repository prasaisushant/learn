#!/bin/bash
# Runs look.js on a file in the folder files/ with the given ending.
# Example: ./look.sh heapsnapshot      the newest file
#          ./look.sh heapsnapshot 2    the one before
cd "$(dirname "$0")" || exit 1
file=$(ls -t files/*."$1" | sed -n "${2:-1}p")
docker run --rm -v "$PWD:/lab:ro" -w /lab node:24-slim node look.js "$file"
