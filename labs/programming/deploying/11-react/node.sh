#!/bin/bash
# Runs a command in a Node.js container, in the folder where you are now.
# Example: ../node.sh npm ci
# IMAGE=node:24-alpine ../node.sh ... takes another image.
exec docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e NPM_CONFIG_UPDATE_NOTIFIER=false \
  -v "$PWD:/app" -w /app "${IMAGE:-node:24-slim}" "$@"
