#!/bin/bash
# Removes everything that this lab has made.
cd "$(dirname "$0")"
./clean.sh
docker rmi -f cellar > /dev/null 2>&1
rm -f my.conf kasse2
echo "Clean."
