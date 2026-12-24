#!/usr/bin/env bash
# Use: bash check.sh ~/bash/within.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
cat > stubborn.sh <<'E2'
#!/usr/bin/env bash
trap '' TERM
for i in {1..50}; do sleep 0.2; done
E2
left() { sleep 0.3; pgrep -fc "$1"; }

check "output and code" $'hello\n3' "$(bash "$s" 5 bash -c 'echo hello; exit 3' 2>&1; echo $?)"
start=$SECONDS
bash "$s" 5 true >/dev/null 2>&1
check "does not wait longer than necessary" "yes" "$( (( SECONDS - start <= 1 )) && echo yes || echo no)"
err=$(bash "$s" 1 sleep 21.7 2>&1 >/dev/null); code=$?
check "too slow: code and message" "124 yes" "$code $([[ $err == *"too slow"* ]] && echo yes || echo no)"
check "nothing is left" "0" "$(left '^sleep 21.7')"
bash "$s" 1 bash ./stubborn.sh >/dev/null 2>&1
check "ignores TERM: KILL" "137" "$?"
bash "$s" 20 sleep 22.7 >/dev/null 2>&1 & pid=$!
sleep 0.5; kill "$pid"; wait "$pid" 2>/dev/null
check "TERM for within.sh itself" "143 0" "$? $(left '^sleep 22.7')"
bash "$s" 1 bash -c 'sleep 23.7; true' >/dev/null 2>&1; code=$?
check "nothing is left of what the command has started" "124 0" "$code $(left '^sleep 23.7')"
start=$SECONDS
bash "$s" 20 bash ./stubborn.sh >/dev/null 2>&1 & pid=$!
sleep 0.5; kill "$pid"; wait "$pid" 2>/dev/null; code=$?
check "TERM for within.sh, and the command ignores it" "143 yes 0" "$code $( (( SECONDS - start <= 4 )) && echo yes || echo no) $(left stubborn.sh)"
check "standard input" "2" "$(printf 'a\nb\n' | bash "$s" 5 wc -l 2>&1 | tr -d ' ')"
bash "$s" x true >/dev/null 2>&1; a=$?
bash "$s" 3 >/dev/null 2>&1
check "wrong usage" "2 2" "$a $?"
bash "$s" 5 bash -c 'sleep 24.7 > /dev/null 2>&1 & exit 4' >/dev/null 2>&1; code=$?
check "a command that ends in time leaves nothing in the background" "4 0" "$code $(left '^sleep 24.7')"
finish
