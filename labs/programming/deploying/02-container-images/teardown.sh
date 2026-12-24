#!/bin/bash
# Removes the containers and images of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker rm -f menu scale scale-wrong broken > /dev/null 2>&1
docker rmi -f menu:simple menu:good menu:broken menu:secret scale:wrong scale:static > /dev/null 2>&1
rm -rf broken secret
echo "Clean."
