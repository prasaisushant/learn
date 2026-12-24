#!/usr/bin/env bash
# Use: bash check.sh ~/bash/backup.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
# a fake date: always the same time, and one day more for each number in the file "day"
mkdir fake
cat > fake/date <<'E2'
#!/usr/bin/env bash
exec /usr/bin/date -d "2026-12-01 02:00:00 UTC + $(cat "$DAY") days" "$@"
E2
chmod +x fake/date
export DAY=$PWD/day PATH=$PWD/fake:$PATH TZ=UTC
echo 1 > day
b() { bash "$s" "$@"; }
versions() { b list store 2>/dev/null | wc -l; }

mkdir -p src/sub empty
echo one > "src/a b.txt"; echo two > src/sub/x; seq 100000 > src/big
b create src store >/dev/null 2>&1
check "create: code and one version" "0 1" "$? $(versions)"
echo 2 > day; echo three > src/new
b create src store >/dev/null 2>&1
check "second version: unchanged files use no space" "2 2" "$(versions) $(stat -c %h "$(find store -name big | head -n 1)")"
b create empty store >/dev/null 2>&1; code=$?
check "empty source: refused, no version" "no 2" "$( (( code )) && echo no || echo yes) $(versions)"
echo changed > "src/a b.txt"
b restore store latest back >/dev/null 2>&1
check "restore gives the old content" "0 one two three" "$? $(cat "back/a b.txt" back/sub/x back/new 2>/dev/null | paste -sd' ')"
b restore store latest back >/dev/null 2>&1; code=$?
check "restore never overwrites" "no" "$( (( code )) && echo no || echo yes)"
b verify store >/dev/null 2>&1
check "verify: all good" "0" "$?"

# stop in the middle: a slow rsync
printf '#!/usr/bin/env bash\n/usr/bin/rsync "$@"\nsleep 5\n' > fake/rsync; chmod +x fake/rsync
echo 3 > day
setsid bash "$s" create src store >/dev/null 2>&1 & pid=$!
sleep 1
rm fake/rsync; echo 4 > day
b create src store >/dev/null 2>&1; second=$?
kill -KILL -- "-$pid"; wait 2>/dev/null   # the script and everything that it has started
check "second start at the same time" "75 2" "$second $(versions)"
sleep 0.2
echo 5 > day
b create src store >/dev/null 2>&1
check "after a crash, the next one works" "0 3" "$? $(versions)"
b prune store 0 >/dev/null 2>&1; code=$?
check "prune 0 is refused" "no 3" "$( (( code )) && echo no || echo yes) $(versions)"
mkdir store/keep-me
b prune store 2 >/dev/null 2>&1
check "prune: the newest two stay, foreign things too" "2 yes" "$(versions) $([[ -d store/keep-me ]] && echo yes || echo no)"
b restore store latest back2 >/dev/null 2>&1
check "the newest one is still complete" "" "$(diff -r src back2 2>&1)"
# silent damage: another content, but the same size and the same time
f=$(find store -name x | tail -n 1); chmod u+w "$f"; t=$(stat -c %y "$f"); echo TWO > "$f"; touch -d "$t" "$f"
b verify store >/dev/null 2>&1; code=$?
check "verify finds damage" "no" "$( (( code )) && echo no || echo yes)"
echo 6 > day
b create src store >/dev/null 2>&1
b restore store latest back3 >/dev/null 2>&1
check "the next version does not take over the damage" "" "$(diff -r src back3 2>&1)"
finish
