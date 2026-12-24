#!/usr/bin/env bash
# Use: bash check.sh ~/bash/job2.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
mkdir jobs
export JOB_DIR=$PWD/jobs JOB_ALARM=$PWD/alarm.sh OUT=$PWD/alarms
cat > alarm.sh <<'E2'
#!/usr/bin/env bash
echo "$1" >> "$OUT"
cat > "$OUT.input"
E2
printf '#!/usr/bin/env bash\nexit 9\n' > badalarm.sh
chmod +x alarm.sh badalarm.sh
: > alarms

bash "$s" a true >/dev/null 2>&1
check "good job: code, no alarm, sign of life" "0 [] yes" "$? [$(< alarms)] $([[ -e jobs/a.ok ]] && echo yes || echo no)"
bash "$s" a bash -c 'echo reason; exit 3' >/dev/null 2>&1
check "bad job: code and alarm" "3 [a failed, code 3]" "$? [$(< alarms)]"
check "alarm gets the log" "yes" "$(grep -q reason alarms.input && echo yes || echo no)"
bash "$s" a false >/dev/null 2>&1; bash "$s" a false >/dev/null 2>&1
check "still bad: no second alarm" "1" "$(wc -l < alarms)"
bash "$s" a true >/dev/null 2>&1; bash "$s" a true >/dev/null 2>&1
check "good again: one message" $'a failed, code 3\na is good again' "$(< alarms)"
JOB_ALARM=$PWD/badalarm.sh bash "$s" b bash -c 'exit 4' >/dev/null 2>&1
check "alarm fails: code of the job" "4" "$?"
: > alarms
bash "$s" b bash -c 'exit 4' >/dev/null 2>&1
check "the lost alarm is sent at the next failure" "b failed, code 4" "$(< alarms)"
JOB_TIMEOUT=1 bash "$s" c sleep 20 >/dev/null 2>&1
check "time limit" "124" "$?"
: > alarms
bash "$s" d sleep 1.5 >/dev/null 2>&1 & sleep 0.5
bash "$s" d true >/dev/null 2>&1
check "still running: 75, no alarm" "75 []" "$? [$(< alarms)]"
wait
PATH=$PWD:$PATH bash "$s" e bash -c 'echo "path=$PATH"' >/dev/null 2>&1
check "the job gets a clean PATH" "path=/usr/local/bin:/usr/bin:/bin" "$(grep -h '^path=' jobs/e.log)"
JOB_DIR=$PWD/none bash "$s" f true >/dev/null 2>&1; a=$?
bash "$s" f >/dev/null 2>&1
check "wrong usage" "2 2" "$a $?"
finish
