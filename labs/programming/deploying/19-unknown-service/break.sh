#!/bin/bash
# Starts a second, silent version of the unknown service.
set -e
cd "$(dirname "$0")"
docker image inspect cellar > /dev/null 2>&1 || { echo "Run ./setup.sh first."; exit 1; }
./clean.sh
docker network create --subnet 172.30.77.0/24 theatre > /dev/null
docker volume create -o type=tmpfs -o device=tmpfs -o o=size=256k,uid=1000 theatre-data > /dev/null
docker run -d --name stamps --network theatre --ip 172.30.77.20 -v theatre-data:/data cellar stamps > /dev/null
docker run --rm -v theatre-data:/data nicolaka/netshoot:v0.15 sh -c '
  touch -d "2019-12-24 23:58" /data/kasse2.lock
  dd if=/dev/zero of=/data/export-2019.tmp bs=4k > /dev/null 2>&1; true'
cp conf/broken.conf my.conf
./run.sh
echo "Broken. The settings are in my.conf, ./run.sh starts the service again."
