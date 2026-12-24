#!/bin/bash
# Removes what this lab created. The images stay.
cd "$(dirname "$0")" || exit 1
docker rm -f stamps stock scale > /dev/null 2>&1
docker run --rm -v "$PWD:/lab" debian:13-slim rm -rf /lab/box-2/target /lab/box-3/scale
echo "Clean."
