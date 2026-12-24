#!/bin/bash
# Downloads the images and creates a volume in which NuGet keeps its downloads.
set -e
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
for image in sdk:10.0 aspnet:10.0 runtime:10.0 aspnet:10.0-noble-chiseled; do
  docker pull -q "mcr.microsoft.com/dotnet/$image"
done
docker pull -q debian:13-slim
docker volume create lab-nuget > /dev/null
echo "Ready."
