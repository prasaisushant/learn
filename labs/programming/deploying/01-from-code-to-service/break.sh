#!/bin/bash
# Starts the stock service in the wrong way. Run it after the steps of the lab.
cd "$(dirname "$0")" || exit 1
[ -f box-2/target/stock.jar ] || { echo "Build box-2 first (step 4 of the lab)."; exit 1; }
docker rm -f stock > /dev/null 2>&1
docker run -d --name stock -p 8082:8080 -e PORT=8O80 -v "$PWD/box-2/target:/app:ro" \
  eclipse-temurin:21-jre java -jar /app/stock.jar > /dev/null
echo "stock was started on port 8082. Now look at it."
