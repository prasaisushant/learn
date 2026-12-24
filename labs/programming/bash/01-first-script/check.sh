#!/usr/bin/env bash
# Use: bash check.sh ~/bash/opening.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
check "first line is for Bash" "#!/usr/bin/env bash" "$(head -n 1 "$1")"
check "may be run" "yes" "$([[ -x $1 ]] && echo yes || echo no)"
expected="Blue Cup is open
$(whoami)
Have fun"
check "output with bash" "$expected" "$(bash "$1" 2>&1)"
check "output with its own first line" "$expected" "$("$(realpath "$1")" 2>&1)"
finish
