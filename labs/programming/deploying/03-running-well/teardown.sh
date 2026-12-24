#!/bin/bash
# Removes the containers and images of this lab. The downloaded base images stay.
docker rm -f till till2 broken busy > /dev/null 2>&1
docker rmi -f till till:broken > /dev/null 2>&1
echo "Clean."
