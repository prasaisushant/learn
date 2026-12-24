#!/usr/bin/env bash
# Use: bash check.sh ~/bash/checks.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")

# all FUNCTION VALUE...: prints one digit per value, 0 for yes
all() {
  bash -c 'source "$1"; f=$2; shift 2; r=""
    for x in "$@"; do "$f" "$x" </dev/null; r+=$?; done; echo "$r"' _ "$s" "$@" 2>&1
}

check "is_order, right ones" "00" "$(all is_order BC-2026-0417 BC-2000-0000)"
check "is_order, wrong ones" "1111111" "$(all is_order BC-2026-O417 xBC-2026-0417 BC-2026-04170 BC-1999-0001 bc-2026-0417 "" $'BC-2026-0417\nx')"
check "is_email, right ones" "000" "$(all is_email lena@cup.example l.m+x_1@a-b.co.uk 7@a.bc)"
check "is_email, wrong ones" "1111111" "$(all is_email lena @cup.example lena@cup lena@cup.e "le na@cup.example" "lena@cup.example;ls" lena@@cup.example)"
check "is_ipv4, right ones" "0000" "$(all is_ipv4 10.0.5.17 0.0.0.0 255.255.255.255 10.0.0.08)"
check "is_ipv4, wrong ones" "111111" "$(all is_ipv4 256.1.1.1 1.2.3 1.2.3.4.5 a.b.c.d 1.2.3.4x "1 2 3 4")"
check "is_time, right ones" "0000" "$(all is_time 00:00 09:59 19:30 23:59)"
check "is_time, wrong ones" "111111" "$(all is_time 24:00 9:30 12:60 1230 12:300 "")"
finish
