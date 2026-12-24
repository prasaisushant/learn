#!/bin/bash
# Sends 100 print orders to the container "desk" at the same moment, in the background.
for i in $(seq 1 100); do
  curl -s -o /dev/null http://localhost:8105/print &
done > /dev/null 2>&1
echo "100 print orders sent."
