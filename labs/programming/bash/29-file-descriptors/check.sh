#!/usr/bin/env bash
# Use: bash check.sh ~/bash/split.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
cat > both.sh <<'E2'
#!/usr/bin/env bash
echo "good 1"; echo "bad 1" >&2; echo "good 2"; echo "bad 2" >&2
exit 5
E2
echo old > o; echo old > e
bash "$s" o e bash ./both.sh > seen.out 2> seen.err; code=$?
check "standard output: screen and file" $'good 1\ngood 2|good 1\ngood 2' "$(cat seen.out)|$(cat o)"
check "errors: screen and file" $'bad 1\nbad 2|bad 1\nbad 2' "$(cat seen.err)|$(cat e)"
check "exit code of the command" "5" "$code"
wrong=0
for i in {1..10}; do
  bash "$s" "o $i" "e $i" bash -c 'seq 20000; seq 20000 >&2' > /dev/null 2>&1
  [[ $(tail -n 1 "o $i") == 20000 && $(tail -n 1 "e $i") == 20000 ]] || wrong=$((wrong + 1))
done
check "files are complete at the end" "0 times wrong" "$wrong times wrong"
check "standard input" "3" "$(printf 'a\nb\nc\n' | bash "$s" o e wc -l 2>&1 | tr -d ' ')"
check "command with spaces in its arguments" "[a b]" "$(bash "$s" o e printf '[%s]' "a b" 2>&1)"
bash "$s" o e >/dev/null 2>&1
check "wrong usage" "2" "$?"
finish
