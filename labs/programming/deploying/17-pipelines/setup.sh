#!/bin/bash
# Starts a private registry on port 8170, and makes a Git repository in work/.
set -e
cd "$(dirname "$0")"
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
docker buildx version > /dev/null 2>&1 || { echo "The command docker buildx is missing. On Ubuntu: sudo apt install docker-buildx"; exit 1; }
for image in registry:3 node:24-slim aquasec/trivy:0.77.0 moby/buildkit:buildx-stable-1; do docker pull -q "$image"; done
docker rm -fv registry > /dev/null 2>&1 || true
docker run -d --name registry -p 127.0.0.1:8170:5000 registry:3 > /dev/null
sleep 2
docker tag node:24-slim localhost:8170/base/node:24-slim
docker push -q localhost:8170/base/node:24-slim
if [ ! -d work ]; then
  cp -r start work
  git -C work init -q -b main
  git -C work config user.name "Blue Cup"
  git -C work config user.email "bluecup@example.com"
  git -C work add .
  git -C work commit -q -m "Price service"
fi
echo "Ready. The repository is in work/."
