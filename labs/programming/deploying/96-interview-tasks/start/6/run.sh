#!/bin/bash
# Builds the cash desk new and starts it on port 8206.
cd "$(dirname "$0")"
docker build -q -t task6 . > /dev/null
docker rm -f task6 > /dev/null 2>&1
docker run -d --name task6 -p 8206:3000 task6 > /dev/null
sleep 1
docker ps -a --filter name=task6 --format '{{.Status}}'
