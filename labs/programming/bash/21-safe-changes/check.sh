#!/usr/bin/env bash
# Use: bash check.sh ~/bash/setkey.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
printf '# shop\nport=80\nname=old\n# end' > a.conf
chmod 640 a.conf

check "replace a value" $'changed\n# shop\nport=8080\nname=old\n# end' "$(bash "$s" a.conf port 8080 2>&1; cat a.conf)"
check "old content and rights" $'port=80\n640' "$(grep port a.conf.old 2>/dev/null; stat -c %a a.conf)"
check "new key at the end" $'changed\n# end\ncolour=blue' "$(bash "$s" a.conf colour blue 2>&1; tail -n 2 a.conf)"
value='/a|b&c\d "e" $(touch hacked)  '
bash "$s" a.conf name "$value" >/dev/null 2>&1
check "a strange value" "name=$value no" "$(grep '^name' a.conf) $([[ -e hacked ]] && echo yes || echo no)"
before=$(stat -c '%i %y' a.conf)
check "unchanged, and not touched" "unchanged yes" "$(bash "$s" a.conf port 8080 2>&1) $([[ $before == "$(stat -c '%i %y' a.conf)" ]] && echo yes || echo no)"
check "dry run" $'would change\nunchanged\nport=8080' "$(bash "$s" --dry-run a.conf port 1 2>&1; bash "$s" --dry-run a.conf port 8080 2>&1; grep port a.conf)"
printf 'port=443\nport=80\n' > b.conf
printf 'port=80\nport=443\n' > c.conf
check "a key that is there twice" $'changed\nport=80\nport=80\nchanged\nport=80\nport=80' "$(for f in b.conf c.conf; do bash "$s" "$f" port 80 2>&1; cat "$f"; done)"
rm -f b.conf* c.conf*
echo "x=1" > many.conf
for i in {1..20}; do bash "$s" many.conf "key$i" "$i" >/dev/null 2>&1 & done
wait
check "twenty at the same time" "20" "$(grep -c '^key' many.conf)"
check "nothing left behind" "a.conf a.conf.lock a.conf.old many.conf many.conf.lock many.conf.old" "$(printf '%s\n' * | paste -sd' ')"
bash "$s" none.conf a b >/dev/null 2>&1; a=$?
bash "$s" a.conf 'a b' c >/dev/null 2>&1; b=$?
bash "$s" a.conf a >/dev/null 2>&1; c=$?
check "wrong usage" "1 2 2" "$a $b $c"
finish
