#!/bin/bash
# Runs look.js on the newest file in the folder files/ with the given ending.
# Example: ./look.sh heapsnapshot
cd "$(dirname "$0")" || exit 1
file=$(ls -t files/*."$1" | head -1)
docker run --rm -v "$PWD:/lab:ro" -w /lab node:24-slim node look.js "$file"
