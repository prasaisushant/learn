#!/bin/bash
# Removes containers, images and files of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker compose down > /dev/null 2>&1
[ -d broken ] && docker compose -f broken/compose.yaml down --rmi local > /dev/null 2>&1
docker rm -f bare > /dev/null 2>&1
docker rmi -f station-app station-web > /dev/null 2>&1
rm -rf broken bare-app small.jpg large.jpg
echo "Clean."
