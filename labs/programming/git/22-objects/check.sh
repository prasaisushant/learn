#!/usr/bin/env bash
# Checks the demo lab of the lesson "Blobs, trees and commits".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/by-hand}" 2>/dev/null || { echo "No directory ${1:-$HOME/by-hand}. Create it first."; exit 1; }
menu() { [ "$(git show main:menu.txt)" = "Coffee 3.70" ]; }
folder() { [ "$(git cat-file -t main:drinks)" = tree ] && [ "$(git show main:drinks/tea.txt)" = "Tea 3.10" ]; }
two() { [ "$(git rev-list --count main)" -eq 2 ]; }
parent() { [ "$(git show main~1:menu.txt)" = "Coffee 3.50" ]; }
once() { [ "$(git rev-parse main~1:drinks/tea.txt)" = "$(git rev-parse main:drinks/tea.txt)" ]; }
reflog() { ! git reflog HEAD 2>/dev/null | grep -q 'commit'; }
check "menu.txt in main has the new price" menu
check "main has a folder drinks with tea.txt" folder
check "main has two commits" two
check "the first commit has the old price" parent
check "both commits use the same blob for the tea" once
check "git commit was not used" reflog
report
