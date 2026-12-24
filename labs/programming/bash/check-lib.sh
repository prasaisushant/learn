# check-lib.sh: small helpers for the check scripts of the labs.
# Use: . "$(dirname "$0")/../check-lib.sh"
passed=0
total=0

# check "what is tested" "expected" "what came out"
check() {
  total=$((total + 1))
  if [[ $2 == "$3" ]]; then
    passed=$((passed + 1))
    echo "ok       $1"
  else
    echo "WRONG    $1"
    printf '  expected: %q\n  got:      %q\n' "$2" "$3"
  fi
}

# need FILE: stops if the script of the reader is not there
need() {
  if [[ ! -f ${1:-} ]]; then
    echo "Usage: bash check.sh PATH_TO_YOUR_SCRIPT" >&2
    exit 2
  fi
}

finish() {
  echo "$passed of $total correct"
  [[ $passed == "$total" ]]
}

# workdir: a fresh temporary directory for the test. The system cleans /tmp by itself.
workdir() {
  cd "$(mktemp -d /tmp/check.XXXXXX)" || exit 2
}
