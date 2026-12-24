#!/bin/bash
# The server gives this service 512 MB. You may not change this file.
cd "$(dirname "$0")"
docker build -q -t task5 . > /dev/null
docker rm -f task5 > /dev/null 2>&1
docker run -d --name task5 -p 8205:8080 --memory 512m --memory-swap 512m task5 > /dev/null
sleep 4
docker ps -a --filter name=task5 --format '{{.Status}}'
