#!/usr/bin/env bash
# The container deletes itself at exit. This stops one that is still running.
docker rm -f lab-redhat 2>/dev/null || true
echo "Removed the lab container"
