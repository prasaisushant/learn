#!/bin/bash
# tools.sh COMMAND...   Runs a command in a box of tools that sees the processes and the network of "cellar".
docker run --rm -i --pid container:cellar --network container:cellar --cap-add SYS_PTRACE \
  -v theatre-data:/data nicolaka/netshoot:v0.15 "$@"
