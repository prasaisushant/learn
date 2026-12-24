#!/usr/bin/env bash
# Checks the demo lab of the lesson "Submodules and subtrees".
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/submodule-lab}"
cd "$lab" 2>/dev/null || { echo "No directory $lab. Run setup.sh first."; exit 1; }
want="$(git -C styles.git rev-parse 'v1.1.0^{commit}')"
entry() { git -C website.git ls-tree main styles | grep -q "^160000 commit $want"; }
modules() { git -C website.git show main:.gitmodules | grep -q 'path = styles'; }
first() { git -C website.git log --format=%H main -- styles | wc -l | grep -qE '^ *[2-9]'; }
filled() { [ -s second/styles/cup.css ] && [ "$(git -C second/styles rev-parse HEAD)" = "$want" ]; }
check "the server knows the submodule styles" modules
check "it is fixed on v1.1.0" entry
check "there was a commit with another version before" first
check "the second clone is filled, with v1.1.0" filled
report
