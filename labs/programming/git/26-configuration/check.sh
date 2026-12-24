#!/usr/bin/env bash
# Checks the demo lab of the lesson "Configuration and attributes".
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/config-lab}"
cd "$lab" 2>/dev/null || { echo "No directory $lab. Run setup.sh first."; exit 1; }
mail() { [ "$(git -C "$1" config user.email)" = "$2" ]; }
new() { git init -q "$lab/work/check-$$" && mail "$lab/work/check-$$" lena@bluecup.example; r=$?; rm -rf "$lab/work/check-$$"; return $r; }
line() { git -C work/website ls-files --eol "$1" | grep -qE "$2"; }
clean() { [ -z "$(git -C work/website status --porcelain)" ]; }
runs() { rm -rf "/tmp/check-$$"; git clone -q work/website "/tmp/check-$$" && [ "$("/tmp/check-$$/deliver.sh")" = delivered ]; r=$?; rm -rf "/tmp/check-$$"; return $r; }
png() { [ "$(git -C work/website rev-parse HEAD:logo.png)" = "$(git -C work/website rev-list --max-parents=0 HEAD | head -1 | sed 's/$/:logo.png/' | git -C work/website cat-file --batch-check='%(objectname)')" ] && line logo.png '^i/-text .*attr/-text'; }
check "in private, the address is lena@example.com" mail private/blog lena@example.com
check "in work, it is lena@bluecup.example" mail work/website lena@bluecup.example
check "also in a new repository in work" new
check "index.html has LF in the commit" line index.html '^i/lf'
check "deliver.sh always has LF" line deliver.sh '^i/lf .*eol=lf'
check "deliver.sh runs in a fresh clone" runs
check "logo.png is binary and unchanged" png
check "everything is committed" clean
report
