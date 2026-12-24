#!/usr/bin/env bash
# Checks the demo lab of the lesson "Good commits".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/one-hour}" 2>/dev/null || { echo "No directory ${1:-$HOME/one-hour}. Run setup.sh first."; exit 1; }
adding() { git log -1 --format=%H -G"$1" -- report.sh; }
base=$(git rev-list --max-parents=0 HEAD)
four() { [ "$(git rev-list --count HEAD)" -eq 4 ]; }
apart() { [ "$(for p in 'one branch' 'exit 2' 'Average'; do adding "$p"; done | sort -u | grep -vc "$base")" -eq 3 ]; }
together() { [ "$(adding Average)" = "$(git log -1 --format=%H -- README.md)" ]; }
subjects() { ! git log --format=%s "$base..HEAD" | grep -qvE '^[A-Z].{0,58}[^.]$'; }
body() { [ -n "$(git log -1 --format=%b "$(adding 'exit 2')")" ]; }
runs() { local c; for c in $(git rev-list "$base..HEAD"); do git show "$c:report.sh" | bash -n || return 1; done; }
clean() { [ -z "$(git status --porcelain)" ]; }
check "three new commits" four
check "the three changes of report.sh are in three commits" apart
check "the README belongs to the average" together
check "subjects: capital letter, no full stop, at most 60 characters" subjects
check "the commit with 'exit 2' explains why" body
check "report.sh is valid in every commit" runs
check "nothing is left" clean
report
