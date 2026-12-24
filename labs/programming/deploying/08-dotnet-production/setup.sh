#!/bin/bash
# Builds the reservation desk, the image with the diagnostic tools, and a volume for the keys.
set -e
cd "$(dirname "$0")"
docker compose version > /dev/null || { echo "Docker Compose does not answer. Is Docker running?"; exit 1; }
docker pull -q mcr.microsoft.com/dotnet/sdk:10.0
docker pull -q mcr.microsoft.com/dotnet/aspnet:10.0
docker pull -q nginx:1.30
docker build -q -t desk desk
docker build -q -t dotnet-tools - < tools.Dockerfile
# The program runs as user 1654, so the folder must belong to this user.
docker volume create desk-keys > /dev/null
docker run --rm -v desk-keys:/keys --user 0 --entrypoint chown desk 1654 /keys
echo "Ready."
