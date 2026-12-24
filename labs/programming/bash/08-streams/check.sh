#!/usr/bin/env bash
# Use: bash check.sh ~/bash/menu-card.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
good=$'espresso;250\nflat white;420\ntea;5\n'
mixed=$'espresso;250\ntea;?\ncake;390\n'

check "good input, results" $'<ul>\n<li>espresso: 2.50</li>\n<li>flat white: 4.20</li>\n<li>tea: 0.05</li>\n</ul>' "$(printf '%s' "$good" | bash "$s" 2>/dev/null)"
check "good input, messages" "3 drinks, 0 problems" "$(printf '%s' "$good" | bash "$s" 2>&1 >/dev/null)"
check "good input, exit code" "0" "$(printf '%s' "$good" | bash "$s" >/dev/null 2>&1; echo $?)"
check "one bad line, results" $'<ul>\n<li>espresso: 2.50</li>\n<li>cake: 3.90</li>\n</ul>' "$(printf '%s' "$mixed" | bash "$s" 2>/dev/null)"
check "one bad line, messages" $'line 2: bad price: ?\n2 drinks, 1 problems' "$(printf '%s' "$mixed" | bash "$s" 2>&1 >/dev/null)"
check "one bad line, exit code" "1" "$(printf '%s' "$mixed" | bash "$s" >/dev/null 2>&1; echo $?)"
out=$(printf '%s' "$good" | bash "$s" -o "the page.html" 2>/dev/null)
check "-o FILE" "[] 5 lines" "[$out] $(wc -l < "the page.html" 2>/dev/null) lines"
finish
