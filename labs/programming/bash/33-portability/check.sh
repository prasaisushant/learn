#!/usr/bin/env bash
# Use: bash check.sh ~/bash/keep.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
check "first line" "#!/bin/sh" "$(head -n 1 "$s")"
if command -v shellcheck > /dev/null; then
  check "shellcheck finds nothing" "" "$(shellcheck -s sh -f gcc "$s")"
else
  check "shellcheck is installed" "yes" "no"
fi
fill() {
  rm -rf "my till"; mkdir "my till"
  touch "my till"/backup-2031-03-{08..14}.tar "my till"/backup-2030-12-31.tar \
    "my till"/{backup-2031-03-01.txt,backup-old.tar,notes}
}
for shell in dash "busybox sh" bash; do
  fill
  out=$($shell "$s" -n 3 "my till" 2>&1)
  check "$shell: the oldest are deleted" \
    "deleted backup-2030-12-31.tar deleted backup-2031-03-08.tar deleted backup-2031-03-09.tar deleted backup-2031-03-10.tar deleted backup-2031-03-11.tar | 6 left" \
    "$(tr '\n' ' ' <<< "$out")| $(ls "my till" | wc -l) left"
done
fill
check "default is 7" "deleted backup-2030-12-31.tar" "$(dash "$s" "my till" 2>&1)"
mkdir empty; touch empty/notes
check "nothing to do" "|0 |0" "$(dash "$s" empty 2>&1)|$? $(dash "$s" -n 50 "my till" 2>&1)|$?"
codes=
for args in "" "-n 0 empty" "-n x empty" "-x empty" "none" "empty empty"; do
  dash "$s" $args > /dev/null 2>&1; codes+="$? "
done
check "wrong usage" "2 2 2 2 2 2 " "$codes"
finish
