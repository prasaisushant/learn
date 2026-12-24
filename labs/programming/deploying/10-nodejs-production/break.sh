#!/bin/bash
# Starts the pastry service with three faults on port 8116.
cd "$(dirname "$0")" || exit 1
mkdir -p files && chmod 777 files
docker rm -f broken > /dev/null 2>&1
docker run -d --name broken -p 8116:8080 -v "$PWD/pastry.js:/app/pastry.js:ro" -v "$PWD/files:/files" -w /files \
  node:24-slim node --heapsnapshot-signal=SIGUSR2 --cpu-prof --cpu-prof-interval 10000 /app/pastry.js > /dev/null
echo "The pastry service runs in the container broken, port 8116. Its files appear in the folder files/."
