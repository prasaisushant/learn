#!/bin/bash
# Runs a command in a container with the compiler, in the folder where you are now.
# IMAGE=debian:12-slim ../gcc.sh ./scale 250 takes another image.
exec docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/src" -w /src "${IMAGE:-gcc:15}" "$@"
