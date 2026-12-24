#!/usr/bin/env bash
# Checks the demo lab of the lesson "What is Git?".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/recipes}" 2>/dev/null || { echo "No directory ${1:-$HOME/recipes}"; exit 1; }
own_repository() { [ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ]; }
three_commits() { [ "$(git rev-list --count HEAD)" -ge 3 ]; }
two_files() { git cat-file -e HEAD:tea.txt && git cat-file -e HEAD:cake.txt; }
changed_tea() { [ "$(git rev-list --count HEAD -- tea.txt)" -ge 2 ]; }
clean() { [ -z "$(git status --porcelain)" ]; }
check "the directory is a repository of its own" own_repository
check "there are at least three commits" three_commits
check "tea.txt and cake.txt are in the last commit" two_files
check "tea.txt was changed after its first commit" changed_tea
check "nothing is left uncommitted" clean
report
