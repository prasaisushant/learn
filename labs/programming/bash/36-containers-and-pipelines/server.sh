#!/usr/bin/env bash
# a tiny "server": works until it is told to stop
trap 'echo "server: finishing the last order"; sleep 0.3; echo "server: closed"; exit 0' TERM
echo "server: open, I am PID $$, settings: $*"
while true; do sleep 0.2; done
