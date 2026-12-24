#!/usr/bin/env bash
# Creates a small project without an environment.
set -euo pipefail
directory=${1:?Usage: ./setup.sh DIRECTORY}
if [ -e "$directory" ]; then
    echo "$directory exists already. Delete it first, or choose another name." >&2
    exit 1
fi
mkdir -p "$directory"
cat > "$directory/size.py" <<'PY'
"""Print a number of bytes in a readable form."""
import sys

import humanize

print(humanize.naturalsize(int(sys.argv[1])))
PY
echo "created size.py in $directory"
