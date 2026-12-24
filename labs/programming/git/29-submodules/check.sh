#!/usr/bin/env bash
# Checks the demo lab of the lesson "Submodules and subtrees".
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/submodule-lab}"
cd "$lab" 2>/dev/null || { echo "No directory $lab. Run setup.sh first."; exit 1; }
want="$(git -C styles.git rev-parse 'v1.2.0^{commit}')"
old="$(git -C styles.git rev-parse 'v1.1.0^{commit}')"
entry() { git -C website.git ls-tree main styles | grep -q "^160000 commit $want"; }
modules() { git -C website.git show main:.gitmodules | grep -q 'path = styles'; }
first() { git -C website.git log --format=%H main -- styles | while read -r c; do git -C website.git ls-tree "$c" styles; done | grep -q "commit $old"; }
tagged() { [ "$(git -C styles.git cat-file -t v1.2.0)" = tag ] && git -C styles.git merge-base --is-ancestor v1.2.0 main; }
updated() { [ "$(git -C ben/styles rev-parse HEAD)" = "$want" ]; }
filled() { [ -s second/styles/cup.css ] && [ "$(git -C second/styles rev-parse HEAD)" = "$want" ]; }
check "the server knows the submodule styles" modules
check "an earlier commit was fixed on v1.1.0" first
check "v1.2.0 and the branch main are on the server of styles" tagged
check "the website is now fixed on v1.2.0" entry
check "Ben has v1.2.0, too" updated
check "the second clone is filled, with v1.2.0" filled
report
