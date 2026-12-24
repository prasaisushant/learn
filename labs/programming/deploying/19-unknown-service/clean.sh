#!/bin/bash
# Removes the containers, the network and the data of this lab, and keeps the images.
docker rm -f cellar stamps > /dev/null 2>&1
docker volume rm theatre-data > /dev/null 2>&1
docker network rm theatre > /dev/null 2>&1
true
