#!/usr/bin/env bash
# Checks the demo lab of the lesson "Ignoring, moving and deleting files".
source "$(dirname "$0")/../lib.sh"
cd "${1:-$HOME/reports}" 2>/dev/null || { echo "No directory ${1:-$HOME/reports}. Run setup.sh first."; exit 1; }
tracked() { git ls-files --error-unmatch "$1"; }
not_tracked() { ! git ls-files --error-unmatch "$1"; }
ignored() { git check-ignore -q --no-index "$1"; }
not_ignored() { ! git check-ignore -q --no-index "$1"; }
clean() { [ -z "$(git status --porcelain)" ]; }
password() { not_tracked settings.env && [ -f settings.env ] && ignored settings.env; }
logs() { ignored today.log && ignored branches/harbour.log && not_tracked today.log; }
keep() { tracked important.log && not_ignored important.log; }
build() { ignored build/report.html && [ -f build/report.html ]; }
renamed() { tracked summary.sh && not_tracked sumary.sh; }
check "settings.env is ignored, not tracked, and still on the disk" password
check "all other .log files are ignored" logs
check "important.log is tracked" keep
check "build/ is ignored" build
check "sumary.sh is now called summary.sh" renamed
check ".gitignore is committed, and nothing is left" eval 'tracked .gitignore && clean'
report
