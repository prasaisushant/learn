#!/bin/bash
# Starts the unknown service of the theatre café. Do not look into secret/ before the end.
set -e
cd "$(dirname "$0")"
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in gcc:15 nicolaka/netshoot:v0.15; do docker pull -q "$image"; done
docker build -q -t cellar . > /dev/null
./clean.sh
docker network create --subnet 172.30.77.0/24 theatre > /dev/null
docker volume create theatre-data > /dev/null
docker run --rm -v theatre-data:/data nicolaka/netshoot:v0.15 chown 1000 /data
docker run -d --name stamps --network theatre --ip 172.30.77.20 cellar stamps > /dev/null
cp conf/theatre.conf my.conf
./run.sh
echo "Ready. Something runs in the container 'cellar', on port 8190."
