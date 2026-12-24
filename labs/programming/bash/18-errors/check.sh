#!/usr/bin/env bash
# Use: bash check.sh ~/bash/publish.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
echo "port=80" > "my new.conf"
echo "name=x" > bad.conf
: > empty.conf
# a check that works only at the third try
printf '#!/usr/bin/env bash\necho x >> tries\n(( $(wc -l < tries) >= 3 ))\n' > third.sh
printf '#!/usr/bin/env bash\nexit 7\n' > seven.sh
chmod +x third.sh seven.sh

check "first time" $'published live.conf\n0' "$(bash "$s" "my new.conf" live.conf grep -q port 2>/dev/null; echo $?)"
echo "port=81" > second.conf
bash "$s" second.conf live.conf grep -q port >/dev/null 2>&1
check "new and old version" "port=81 port=80" "$(cat live.conf live.conf.old 2>/dev/null | paste -sd' ')"
bash "$s" bad.conf live.conf grep -q port >/dev/null 2>&1
check "check fails: code, nothing changed" "4 port=81 port=80" "$? $(cat live.conf live.conf.old | paste -sd' ')"
check "check fails: no rest" "no" "$([[ -e live.conf.new ]] && echo yes || echo no)"
check "message has the code of the check" "yes" "$(bash "$s" bad.conf live.conf ./seven.sh 2>&1 | grep -qw 7 && echo yes || echo no)"
bash "$s" second.conf other.conf ./third.sh >/dev/null 2>&1
check "third try is good" "0 port=81" "$? $(cat other.conf 2>/dev/null)"
bash "$s" empty.conf live.conf true >/dev/null 2>&1; a=$?
bash "$s" none.conf live.conf true >/dev/null 2>&1; b=$?
bash "$s" second.conf live.conf >/dev/null 2>&1; c=$?
check "empty, missing, no check command" "2 2 2" "$a $b $c"
bash "$s" second.conf none/live.conf true >/dev/null 2>&1
check "target cannot be written" "3" "$?"
bash "$s" second.conf live.conf no-such-command >/dev/null 2>&1
check "check command does not exist" "4" "$?"
finish
