#!/usr/bin/env bash
# Creates a project with three faults for the break-fix scenario.
set -euo pipefail
directory=${1:?Usage: ./break.sh DIRECTORY}
if [ -e "$directory" ]; then
    echo "$directory exists already. Delete it first, or choose another name." >&2
    exit 1
fi
"$(dirname "$0")/setup.sh" "$directory.before"
cd "$directory.before"
python3 -m venv .venv
echo 'humanize==4.99.0' > requirements.txt
cat > humanize.py <<'PY'
# Notes about humanize
# naturalsize makes 1.5 MB out of 1500000
PY
cd - > /dev/null
mv "$directory.before" "$directory"
echo "created the project in $directory"
