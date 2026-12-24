#!/bin/bash
# Starts the service on port 8096 and lets some guests do something.
cd "$(dirname "$0")" || exit 1
docker image inspect trouble > /dev/null 2>&1 || { echo "Run ./setup.sh first."; exit 1; }
docker rm -f broken > /dev/null 2>&1
docker run -d --name broken -m 512m -p 8096:8080 trouble > /dev/null
sleep 2
# Ten guests ask the slow supplier again and again, for about half an hour, or until the container is gone.
for i in 1 2 3 4 5 6 7 8 9 10; do
  (for n in $(seq 25); do curl -s -m 900 http://localhost:8096/supplier || break; done) &
done > /dev/null 2>&1
disown -a
echo "The service 'broken' runs on port 8096. Ask it: curl -m 5 http://localhost:8096/"
