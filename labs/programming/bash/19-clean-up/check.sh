#!/usr/bin/env bash
# Use: bash check.sh ~/bash/with-flag.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
there() { [[ -e $1 ]] && echo there || echo gone; }

check "success: flag during the command" "yes" "$(bash "$s" a.flag bash -c '[[ -s a.flag ]] && echo yes' 2>&1)"
check "success: flag is gone" "gone" "$(there a.flag)"
bash "$s" a.flag bash -c 'exit 7' >/dev/null 2>&1
check "error: code of the command, flag is gone" "7 gone" "$? $(there a.flag)"
echo other > b.flag
bash "$s" b.flag true >/dev/null 2>&1
check "flag exists: code 75, file unchanged" "75 other" "$? $(cat b.flag 2>/dev/null)"

# stop SIGNAL: starts the script with a long command, sends the signal, measures
stop() {
  local pid code t
  setsid bash "$s" c.flag sleep 3$2 >/dev/null 2>&1 &
  pid=$!
  sleep 0.5
  number=$(cat c.flag 2>/dev/null)
  t=$SECONDS
  kill -s "$1" "$pid"
  wait "$pid" 2>/dev/null
  code=$?
  sleep 0.3
  fast=no; (( SECONDS - t <= 1 )) && fast=yes
  left=$(pgrep -fc "^sleep 3$2\$")
  result="$code $(there c.flag)"
  [[ $number == "$pid" ]] && same=yes || same=no
}
stop TERM 11.7
check "TERM: code, flag is gone" "143 gone" "$result"
check "TERM: fast, command is stopped" "yes 0" "$fast $left"
check "flag contains the process number" "yes" "$same"
# In the background, a shell ignores INT. So this test starts it through python.
python3 - "$s" <<'E2'
import signal, subprocess, sys, time
signal.signal(signal.SIGINT, signal.SIG_DFL)
p = subprocess.Popen(["bash", sys.argv[1], "d.flag", "sleep", "31.9"], stderr=subprocess.DEVNULL)
time.sleep(0.5)
p.send_signal(signal.SIGINT)
try:
    code = p.wait(3)
except subprocess.TimeoutExpired:
    p.kill()
    code = "too slow"
open("int.txt", "w").write(str(code))
E2
check "INT: code, flag is gone" "130 gone" "$(cat int.txt) $(there d.flag)"
bash "$s" x.flag >/dev/null 2>&1
check "too few arguments" "2" "$?"
finish
