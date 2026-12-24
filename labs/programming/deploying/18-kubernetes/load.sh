#!/bin/bash
# load.sh start   sends 50 orders per second
# load.sh stop    ends it and prints what the guests got
cd "$(dirname "$0")"
if [ "$1" = start ]; then
  docker run -d --name load --network host -v "$PWD/load.js:/load.js:ro" node:24-slim node /load.js > /dev/null
else
  docker stop load > /dev/null
  docker logs load
  docker rm load > /dev/null
fi
