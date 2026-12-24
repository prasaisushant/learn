#!/usr/bin/env bash
# Creates ~/secret-lab: a server and your clone, with a password in the history.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/make.sh"
lab="$HOME/secret-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
make_repo
echo "Created $lab with server.git and you"
