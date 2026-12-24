#!/bin/bash
# Removes images and results of this lab. The downloaded base images stay.
cd "$(dirname "$0")" || exit 1
docker rmi -f scale scale:broken scale-gdb > /dev/null 2>&1
rm -rf broken scale/*.o scale/*.so scale/scale scale/scale-static scale/scale-test scale/label scale/core*
echo "Clean."
