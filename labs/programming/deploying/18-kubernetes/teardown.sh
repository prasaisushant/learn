#!/bin/bash
# Removes everything that this lab has made.
docker rm -f load > /dev/null 2>&1
docker rm -fv cluster > /dev/null 2>&1
docker rmi -f ginger:1 ginger:2 ginger:3 > /dev/null 2>&1
echo "Clean."
