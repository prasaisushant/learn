#!/bin/bash
# Removes containers, images and build results of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker rm -f orders broken loop > /dev/null 2>&1
docker rmi -f orders orders:broken > /dev/null 2>&1
rm -rf broken orders/node_modules orders/dist
# Step 5 writes a permission into package.json. This brings the original back.
git checkout -q -- orders/package.json 2> /dev/null
echo "Clean."
