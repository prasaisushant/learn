#!/bin/bash
# Runs a diagnostic tool next to the container "desk".
# Example: ./tools.sh dotnet-stack report -p 1
# --pid: sees the processes of that container. The volume desk-tmp holds the socket the tools need.
exec docker run --rm --pid container:desk -v desk-tmp:/tmp --user 1654 -e HOME=/tmp/home dotnet-tools "$@"
