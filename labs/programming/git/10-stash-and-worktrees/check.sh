#!/usr/bin/env bash
# Checks the demo lab of the lesson "Stash and worktrees".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/stash-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/stash-lab}. Run setup.sh first."; exit 1; }
hours() { git show main:hours.txt | grep -qx 'Airport 4-23'; }
release() { git show release:hours.txt | grep -qx 'Airport 4-23' && ! git show release:menu.txt | grep -q Pumpkin; }
work() { [ "$(git branch --show-current)" = autumn ] && grep -qx 'Apple tea 3.30' menu.txt && [ "$(git status --porcelain menu.txt)" = " M menu.txt" ]; }
ideas() { [ "$(git status --porcelain ideas.txt)" = "?? ideas.txt" ]; }
empty() { [ -z "$(git stash list)" ]; }
one_tree() { [ "$(git worktree list | wc -l)" -eq 1 ]; }
check "main has the new hours of the airport" hours
check "release has them too, and no pumpkin soup" release
check "the unfinished menu is back on autumn, not committed" work
check "ideas.txt is back and untracked" ideas
check "the stash is empty" empty
check "no second worktree is left" one_tree
report
