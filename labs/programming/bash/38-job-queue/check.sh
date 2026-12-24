#!/usr/bin/env bash
# Use: bash check.sh ~/bash/queue.sh       (takes about 15 seconds)
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
export QUEUE_PAUSE=0 QUEUE_TRIES=3 QUEUE_LIMIT=20
new_queue() { n=$((n + 1)); export QUEUE=$PWD/q$n; }
q() { bash "$s" "$@"; }
st() { q status 2>&1 | paste -sd' '; }
cat > once.sh <<'E2'
#!/usr/bin/env bash
sleep "0.0$((RANDOM % 5))"; echo "$1" >> ran
E2

new_queue
q add bash -c 'printf "[%s]" "$@" > args' _ 'a  b' '$HOME;x' $'two\nlines' '' > /dev/null
q work -x; check "arguments arrive exactly" $'[a  b][$HOME;x][two\nlines][]' "$(cat args)"
new_queue
for i in {1..8}; do q add bash -c "echo $i >> order" > /dev/null; done
check "status before" "new 8 work 0 done 0 dead 0" "$(st)"
q work -x; check "in order, status after" "1 2 3 4 5 6 7 8 | new 0 work 0 done 8 dead 0" "$(paste -sd' ' order) | $(st)"

new_queue
for i in {1..40}; do q add bash ./once.sh "$i" > /dev/null; done
for i in 1 2 3 4; do q work -x & done; wait
check "4 workers: each job exactly once" "40 40" "$(wc -l < ran) $(sort -u ran | wc -l)"

new_queue
id=$(q add bash -c 'echo try >> tries; echo "no paper" >&2; exit 4')
q work -x
check "3 tries, then dead, with a log" "3 | new 0 work 0 done 0 dead 1 | 3" "$(wc -l < tries) | $(st) | $(grep -c 'no paper' "$QUEUE/log/$id")"
q retry "$id" > /dev/null; check "retry brings it back" "new 1 work 0 done 0 dead 0" "$(st)"

new_queue
q add bash -c 'echo start >> crash; [[ $(wc -l < crash) -gt 1 ]] || sleep 1; echo end >> crash' > /dev/null
bash "$s" work -x & w=$!; sleep 0.5
{ kill -KILL "$w"; wait "$w"; } 2>/dev/null
q work -x; sleep 0.2
check "worker killed: the job runs again, never twice at a time" "start end start end | new 0 work 0 done 1 dead 0" "$(paste -sd' ' crash) | $(st)"

new_queue
q add sleep 30 > /dev/null; q add touch after > /dev/null
from=$SECONDS; QUEUE_LIMIT=1 QUEUE_TRIES=1 q work -x
check "a job that hangs is stopped" "yes yes" "$( ((SECONDS - from < 6)) && echo yes || echo no) $([[ -e after ]] && echo yes || echo no)"

new_queue
q add bash -c 'sleep 1; echo finished > last' > /dev/null; q add touch never > /dev/null
bash "$s" work & w=$!; sleep 0.5; kill -TERM "$w"; wait "$w"
check "TERM: finishes the job, starts no other" "finished no | new 1 work 0 done 1 dead 0" "$(cat last) $([[ -e never ]] && echo yes || echo no) | $(st)"

a=0; q > /dev/null 2>&1 || a=$?; b=0; q add > /dev/null 2>&1 || b=$?; c=0; q retry nothing-there > /dev/null 2>&1 || c=$?
check "wrong usage 2, unknown job 1" "2 2 1" "$a $b $c"
finish
