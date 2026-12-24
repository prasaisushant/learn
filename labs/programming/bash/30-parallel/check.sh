#!/usr/bin/env bash
# Use: bash check.sh ~/bash/pmap.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
export TMPDIR=$PWD/tmp; mkdir tmp
cat > job.sh <<'E2'
#!/usr/bin/env bash
echo "start $1"; sleep "$1"; echo "end $1"
[[ $1 != 0.1 ]] || { echo "trouble" >&2; exit 7; }
E2
cat > count.sh <<'E2'
#!/usr/bin/env bash
{ flock 9; n=$(( $(cat now 2>/dev/null || echo 0) + 1 )); echo "$n" > now; echo "$n" >> seen; } 9> lk
sleep 0.2
{ flock 9; echo $(( $(cat now) - 1 )) > now; } 9> lk
E2
check "one argument per line" $'<a b>\n<x; echo BAD>\n<*>' "$(printf '%s\n' 'a b' 'x; echo BAD' '*' | bash "$s" printf '<%s>\n' 2>&1)"
check "order of the input, not mixed" $'start 0.4\nend 0.4\nstart 0.2\nend 0.2\nstart 0.3\nend 0.3' "$(printf '0.4\n0.2\n0.3\n' | bash "$s" bash ./job.sh 2>/dev/null)"
printf '0.2\n0.1\n' | bash "$s" bash ./job.sh > /dev/null 2> err; code=$?
check "a failed one: code and message" "1|trouble|pmap: failed (7): 0.1" "$code|$(grep -x trouble err)|$(grep '^pmap' err)"
seq 9 | bash "$s" -j 3 bash ./count.sh > /dev/null 2>&1
check "at most 3 at a time, and really 3" "3" "$(sort -n seen 2>/dev/null | tail -n 1)"
check "nothing to do" "|0" "$(bash "$s" echo < /dev/null 2>&1)|$?"
a=0; bash "$s" < /dev/null > /dev/null 2>&1 || a=$?
b=0; bash "$s" -j 0 echo < /dev/null > /dev/null 2>&1 || b=$?
c=0; bash "$s" -j x echo < /dev/null > /dev/null 2>&1 || c=$?
check "wrong usage" "2 2 2" "$a $b $c"
check "last line without a line break" $'a\nb' "$(printf 'a\nb' | bash "$s" echo 2>&1)"
check "no temporary files left" "0" "$(ls -A tmp | wc -l)"
printf '%s\n' 987 986 | bash "$s" sleep > /dev/null 2>&1 & pid=$!
sleep 0.6; kill -TERM "$pid" 2>/dev/null
wait "$pid" 2>/dev/null; sleep 0.3
check "after TERM: no job, no directory" "0 0" "$(pgrep -fc '^sleep 98[67]$') $(ls -A tmp | wc -l)"
pkill -f '^sleep 98[67]$'
echo 985 | bash "$s" bash -c 'sleep "$1"; true' _ > /dev/null 2>&1 & pid=$!
sleep 0.6; kill -TERM "$pid" 2>/dev/null
wait "$pid" 2>/dev/null; sleep 0.3
check "after TERM: also nothing that a job has started" "0" "$(pgrep -fc '^sleep 985$')"
pkill -f '^sleep 985$'
finish
