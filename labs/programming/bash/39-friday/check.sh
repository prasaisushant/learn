#!/usr/bin/env bash
# Use: bash check.sh ~/bash/special.sh
here=$(cd "$(dirname "$0")" && pwd)
. "$here/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
old=$(realpath "$here/../friday/friday.sh") sales=$(realpath "$here/../friday/sales")
mkdir path
printf '#!/bin/sh\necho "${FAKE_DAY:-06-15}"\n' > path/date; chmod +x path/date
PATH=$PWD/path:$PATH
t() { # t NAME LINES...: run on one file with these lines, print code and board
  local d=$1; shift
  mkdir -p "$d"; printf "$1" > "$d/a.csv"; echo before > "$d.txt"
  bash "$s" "$d" "$d.txt" 2> "$d.err"; echo "$?|$(cat "$d.txt")"
}
bash "$old" "$sales" old.txt 2>/dev/null; bash "$s" "$sales" new.txt 2>/dev/null
check "a normal Friday: the same as Tom" "$(cat old.txt)" "$(cat new.txt)"
FAKE_DAY=03-14 bash "$old" "$sales" old.txt 2>/dev/null; FAKE_DAY=03-14 bash "$s" "$sales" new.txt 2>/dev/null
check "14 March: the same as Tom" "$(cat old.txt)" "$(cat new.txt)"
check "equal numbers: by the alphabet" "0|Saturday special: latte. Half price!" "$(t tie 'd;tea;5\nd;latte;5\n')"
check "08 is eight" "0|Saturday special: latte. Half price!" "$(t oct 'd;tea;9\nd;latte;08\n')"
check "last line without a line break" "0|Saturday special: latte. Half price!" "$(t last 'd;latte;5\nd;tea;3\nd;tea;9')"
check "files from Windows" "0|Saturday special: latte. Half price!" "$(t crlf 'd;tea;5\r\nd;latte;3\r\n')"
check "bad lines are skipped and counted" "0|Saturday special: tea. Half price! + 3" \
  "$(t bad 'd;;1\nd;@;2\nd;latte;closed\nd;tea;5\n') + $(grep -oE '[0-9]+ bad' bad.err | grep -oE '[0-9]+')"
mkdir three; for b in a b c; do printf 'd;tea;5\nd;latte;3\n' > "three/$b.csv"; done
bash "$s" three three.txt > /dev/null 2> three.err; code=$?
check "a missing branch: a warning, and the board all the same" "0 yes Saturday special: latte. Half price!" \
  "$code $(grep -qi warning three.err && echo yes || echo no) $(cat three.txt)"
BRANCHES=3 bash "$s" three three.txt > /dev/null 2> three.err
check "BRANCHES=3: no warning" "no" "$(grep -qi warning three.err && echo yes || echo no)"
check "no sales: the old board stays" "1|before" "$(t none 'd;tea;closed\n')"
rm -f new.txt; bash "$s" "$sales" new.txt 2>/dev/null
check "everybody may read the board" "644" "$(stat -c %a new.txt)"
echo before > full.txt
(trap '' XFSZ; ulimit -f 0; bash "$s" "$sales" full.txt > /dev/null 2>&1); code=$?
check "disk full: the old board stays, code 1" "1|before" "$code|$(cat full.txt)"
exec 7> new.txt.lock; flock 7
bash "$s" "$sales" new.txt > /dev/null 2>&1 7>&-; code=$?
exec 7>&-
check "a second one at the same time" "75" "$code"
check "nothing left behind" "0" "$(find . -maxdepth 1 -name 'new.txt.*' ! -name '*.lock' | wc -l)"
finish
