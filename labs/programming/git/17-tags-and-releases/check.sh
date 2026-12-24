#!/usr/bin/env bash
# Checks the demo lab of the lesson "Tags and releases".
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/release-lab}"
cd "$lab/you" 2>/dev/null || { echo "No directory $lab/you. Run setup.sh first."; exit 1; }
server() { git --git-dir="$lab/server.git" "$@"; }
annotated() { [ "$(server cat-file -t "refs/tags/$1")" = tag ]; }
at() { [ "$(server log -1 --format=%s "$1")" = "$2" ]; }
minor() { annotated v1.1.0 && at v1.1.0 "docs: explain the options"; }
text() { server tag -l --format='%(contents)' v1.1.0 | grep -q -- '--no-prices'; }
patch() { annotated v1.0.1 && server show v1.0.1:app.txt | grep -q 'empty line' && ! server show v1.0.1:app.txt | grep -q 'no-prices'; }
major() { annotated v2.0.0 && [ -z "$(server show v2.0.0:menu.txt | grep '\.')" ]; }
archive() { tar -tzf "$lab/menu-1.1.0.tar.gz" | grep -qx 'menu-1.1.0/menu.txt'; }
none() { [ "$(server tag | sort | tr '\n' ' ')" = "v1.0.0 v1.0.1 v1.1.0 v2.0.0 " ]; }
check "v1.1.0 is an annotated tag on the right commit" minor
check "its message mentions the new option" text
check "v1.0.1 has only the fix, not the new option" patch
check "v2.0.0 has prices in cents" major
check "menu-1.1.0.tar.gz has the right content" archive
check "the server has exactly the four tags" none
report
