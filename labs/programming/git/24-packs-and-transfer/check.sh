#!/usr/bin/env bash
# Checks the demo lab of the lesson "Packs, garbage collection and transfer".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/packs-lab}" 2>/dev/null || { echo "No directory ${1:-$HOME/packs-lab}. Run setup.sh first."; exit 1; }
answer() { grep "^$1:" answers.txt | head -1 | cut -d: -f2- | sed 's/^ *//'; }
path() { [ "$(answer file)" = media/party-video.mp4 ]; }
subject() { [ "$(git -C full log -1 --format=%s "$(answer added)")" = "Save the video of the party" ]; }
second() { [ "$(answer second)" = poster.png ]; }
number() { [ "$(answer commits)" = 10 ]; }
full() { [ "$(git -C full rev-list --count HEAD)" -eq 44 ]; }
shallow() { [ "$(git -C shallow rev-parse --is-shallow-repository)" = true ] && [ "$(git -C shallow rev-list --count HEAD)" -eq 1 ]; }
partial() { [ "$(git -C partial config remote.origin.partialclonefilter)" = blob:none ] && [ "$(git -C partial rev-list --count HEAD)" -eq 44 ]; }
small() { [ "$(du -sk partial/.git | cut -f1)" -lt 5000 ]; }
grown() { [ "$(git -C grown rev-parse --is-shallow-repository)" = false ] && [ "$(git -C grown rev-list --count HEAD)" -eq 44 ]; }
check "full is a complete clone" full
check "file: the largest file in the history" path
check "added: the commit that brought it" subject
check "second: the second largest file" second
check "commits: in how many commits the video is part of the state" number
check "shallow has only the last commit" shallow
check "partial has all commits, but was cloned without old contents" partial
check "partial is small" small
check "grown was shallow and is complete now" grown
report
