#!/usr/bin/env bash
set -euo pipefail
echo "entry: preparing"
exec /app/server.sh "$@"
