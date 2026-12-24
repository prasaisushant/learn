#!/usr/bin/env bash
# Checks the demo lab of the lesson "Large files and large repositories".
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/large-lab}"
cd "$lab" 2>/dev/null || { echo "No directory $lab. Run setup.sh first."; exit 1; }
only() { [ -f kiosk-team/kiosk/src/file1.txt ] && [ -f kiosk-team/library/src/file1.txt ] && [ -f kiosk-team/README.md ] && [ ! -e kiosk-team/website ] && [ ! -e kiosk-team/shop ]; }
sparse() { [ "$(git -C kiosk-team config core.sparseCheckout)" = true ] && only; }
partial() { [ "$(git -C kiosk-team config remote.origin.partialclonefilter)" = blob:none ]; }
small() { [ "$(du -sk kiosk-team/.git | cut -f1)" -lt 5000 ]; }
rule() { git -C media.git show main:.gitattributes | grep -q '^\*\.mp4 .*filter=lfs'; }
pointer() { git -C media.git show main:film.mp4 | head -1 | grep -q 'git-lfs.github.com/spec/v1'; }
store() { oid="$(git -C media.git show main:film.mp4 | sed -n 's/^oid sha256://p')"; [ -n "$oid" ] && [ -f "media.git/lfs/objects/${oid:0:2}/${oid:2:2}/$oid" ]; }
check "kiosk-team has only kiosk, library and the files at the top" sparse
check "kiosk-team is a partial clone" partial
check "kiosk-team/.git is smaller than 5 MB" small
check "*.mp4 goes to LFS, also for all others" rule
check "in Git, film.mp4 is only a pointer" pointer
check "the film itself is in the LFS store of the server" store
report
