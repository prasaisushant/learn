#!/usr/bin/env bash
# Use: bash check.sh ~/bash/sign.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
unset branch closes note
h=$(uname -n)

check "defaults" "Blue Cup station, open until 18:00
Printed by $h" "$(bash "$s" 2>&1)"
check "other branch" "Blue Cup airport, open until 18:00
Printed by $h" "$(branch=airport bash "$s" 2>&1)"
check "branch with a space, other time" "Blue Cup old town, open until 22:00
Printed by $h" "$(branch="old town" closes=22:00 bash "$s" 2>&1)"
check "with a note" "Blue Cup station, open until 18:00
Printed by $h
Note: No milk today" "$(note="No milk today" bash "$s" 2>&1)"
check "empty note" "Blue Cup station, open until 18:00
Printed by $h" "$(note="" bash "$s" 2>&1)"
finish
