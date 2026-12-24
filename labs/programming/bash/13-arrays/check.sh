#!/usr/bin/env bash
# Use: bash check.sh ~/bash/shelf.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
in=$'+ 5 oat milk\n+ 08 tea\n- 2 oat milk\n- 8 tea\n+ 1 cake'

check "stock, in alphabetical order" $'cake: 1\noat milk: 3\ntea: 0' "$(bash "$s" 2>&1 <<< "$in")"
check "not enough: message" "not enough: tea" "$(bash "$s" 2>&1 >/dev/null <<< $'+ 1 tea\n- 2 tea')"
check "not enough: stock unchanged" "tea: 1" "$(bash "$s" 2>/dev/null <<< $'+ 1 tea\n- 2 tea')"
check "other lines are ignored" $'line 1 ignored\nline 3 ignored' "$(bash "$s" 2>&1 >/dev/null <<< $'hello\n+ 1 tea\n+ x tea')"
check "with arguments" $'tea: 0\ncola: unknown\noat milk: 3' "$(bash "$s" tea cola "oat milk" 2>&1 <<< "$in")"
check "strange name" "* a  b: 2" "$(bash "$s" 2>&1 <<< "+ 2 * a  b")"
finish
