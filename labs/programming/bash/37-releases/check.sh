#!/usr/bin/env bash
# Use: bash check.sh ~/bash/deploy.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
export CUP_ROOT=$PWD/cup CUP_RESTART=true KEEP=3
export CUP_HEALTH='grep -q good health'     # runs in the directory of the live release
pack() {                                    # pack VERSION HEALTH
  mkdir -p "src/$1"; echo "$1" > "src/$1/version"; echo "$2" > "src/$1/health"
  tar -czf "cup-$1.tar.gz" -C "src/$1" .
  sha256sum "cup-$1.tar.gz" > "cup-$1.tar.gz.sha256"
}
d() { bash "$s" "$@" 2> err; }
live() { cat cup/current/version 2>/dev/null || echo none; }
for v in 1.0.0 1.1.0 1.3.0 1.4.0 1.5.0; do pack "$v" good; done
pack 1.2.0 bad; pack 0.9.0 bad

d deploy cup-0.9.0.tar.gz > /dev/null; code=$?
check "a bad first version does not stay" "1 none" "$code $(live)"
out=$(d deploy cup-1.0.0.tar.gz); code=$?
check "first good version" "1.0.0 is live|0|1.0.0" "$out|$code|$(live)"
cp cup-1.1.0.tar.gz keep.tar.gz; echo x >> cup-1.1.0.tar.gz
d deploy cup-1.1.0.tar.gz > /dev/null; code=$?
check "wrong checksum: nothing is changed" "1 1.0.0 no" "$code $(live) $([[ -e cup/releases/1.1.0 ]] && echo yes || echo no)"
cp keep.tar.gz cup-1.1.0.tar.gz; d deploy cup-1.1.0.tar.gz > /dev/null
d deploy cup-1.2.0.tar.gz > /dev/null; code=$?
check "bad version: goes back by itself" "1 1.1.0" "$code $(live)"
out=$(d rollback); code=$?
check "rollback" "1.0.0 is live|0|1.0.0" "$out|$code|$(live)"
d deploy cup-1.0.0.tar.gz > /dev/null; code=$?
check "a version is never deployed twice" "2 1.0.0" "$code $(live)"
d deploy cup-1.3.0.tar.gz > /dev/null; d deploy cup-1.4.0.tar.gz > /dev/null; d deploy cup-1.5.0.tar.gz > /dev/null
check "list: 3 are kept, * marks the live one" $'  1.3.0\n  1.4.0\n* 1.5.0' "$(d list)"
( for i in {1..20}; do bash "$s" rollback > /dev/null 2>&1; done; touch ready ) &
bad=0; n=0
while [[ ! -e ready ]]; do v=$(< cup/current/version) || bad=$((bad + 1)); [[ $v == 1.[45].0 ]] || bad=$((bad + 1)); n=$((n + 1)); done 2>/dev/null
wait
check "visitors never see a gap during the change" "0 bad reads" "$bad bad reads"
CUP_RESTART='sleep 1' bash "$s" rollback > /dev/null 2>&1 & sleep 0.4
d rollback > /dev/null; code=$?; wait
check "two at the same time: the second one is refused" "75" "$code"
a=0; d > /dev/null || a=$?; b=0; d deploy > /dev/null || b=$?; c=0; d deploy /none/cup-9.9.9.tar.gz > /dev/null || c=$?
check "wrong usage" "2 2 2" "$a $b $c"
finish
