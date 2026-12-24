#!/usr/bin/env bash
# Use: bash check.sh ~/bash/retry.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
export RETRY_PAUSE=0.1

# works at the call number $1
cat > third.sh <<'END'
n=$(cat n 2>/dev/null || echo 0); n=$((n + 1)); echo "$n" > n
((n >= $1)) || exit 7
echo "made it"
END

check "no arguments" "2" "$(bash "$s" >/dev/null 2>&1; echo $?)"
check "works at once, nothing extra" "hello" "$(bash "$s" 3 echo hello 2>&1)"
check "works at try 3" $'try 1 failed\ntry 2 failed\nmade it' "$(bash "$s" 5 bash third.sh 3 2>&1)"
echo 0 > n
check "gives up with the code of the command" "7" "$(bash "$s" 2 bash third.sh 9 >/dev/null 2>&1; echo $?)"
check "exactly 2 tries" "2" "$(cat n)"
echo x > "a b"
check "arguments with spaces" "x" "$(bash "$s" 1 cat "a b" 2>&1)"
start=$EPOCHREALTIME
RETRY_PAUSE=2 bash "$s" 1 false 2>/dev/null
check "no pause after the last try" "yes" "$( (( (${EPOCHREALTIME/./} - ${start/./}) < 1500000 )) && echo yes || echo no)"
finish
