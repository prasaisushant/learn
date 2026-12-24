#!/usr/bin/env bash
# Checks the demo lab of the lesson "Secrets in the history".
source "$(dirname "$0")/../lib.sh"
lab="${1:-$HOME/secret-lab}"
cd "$lab" 2>/dev/null || { echo "No directory $lab. Run setup.sh first."; exit 1; }
server() { git --git-dir="$lab/server.git" "$@"; }
nosecret() { [ -z "$(server log --all -S winter-harbour-4711 --format=%h)" ]; }
nofile() { [ -z "$(server log --all --format=%h -- config/payment.conf)" ]; }
kept() { [ "$(server log --format=%s main | grep -cE '^(Add the menu|Sell tea|Test the payment service|Sell cocoa)$')" -eq 4 ]; }
menu() { [ "$(server show main:menu.txt | wc -l)" -eq 3 ]; }
fresh() { git -C you2 rev-parse HEAD && [ "$(git -C you2 rev-parse HEAD)" = "$(server rev-parse main)" ]; }
check "the password is in no commit that a sign leads to" nosecret
check "config/payment.conf is in no commit that a sign leads to" nofile
check "the other commits are still there" kept
check "the menu is complete" menu
check "there is a fresh clone in you2" fresh
report
