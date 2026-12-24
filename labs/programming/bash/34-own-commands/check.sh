#!/usr/bin/env bash
# Use: bash check.sh ~/bash/till-completion.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
printf 'tea;280\nflat white;420\nfilter;250\nthyme tea;300\n' > menu.csv
printf 'mocha;500\n' > other.csv
touch march.csv notes.txt
# tab WORD...: load the file in a new Bash, press Tab after the last word
tab() {
  bash -c 'source "$1" || exit; shift
    read -r _ _ f _ < <(complete -p till 2>&1 | sed "s/-o [a-z]*//g")
    COMP_WORDS=("$@") COMP_CWORD=$(( $# - 1 )); COMP_LINE=$* COMP_POINT=${#COMP_LINE}
    "$f" till "${COMP_WORDS[COMP_CWORD]}" "${COMP_WORDS[COMP_CWORD-1]}"
    (( ${#COMPREPLY[@]} == 0 )) || printf "%s\n" "${COMPREPLY[@]}" | LC_ALL=C sort' _ "$s" "$@" 2>&1 | paste -sd'|'
}
check "commands" "close|open|print|sell + print" "$(tab till "") + $(tab till p)"
check "drinks" 'filter|flat\ white + tea|thyme\ tea' "$(tab till sell f) + $(tab till sell t)"
check "a word that is already protected" 'flat\ white' "$(tab till sell 'flat\ w')"
check "TILL_MENU" "mocha" "$(TILL_MENU=other.csv tab till sell "")"
check "missing menu: silent" "" "$(TILL_MENU=/none tab till sell "")"
check "options and branches" "--branch|--copies + harbour + " "$(tab till print --) + $(tab till print --branch h) + $(tab till print --copies "")"
check "only CSV files" "march.csv|menu.csv" "$(tab till print m)"
: > "old menu.csv"
if [[ $(bash -c 'source "$1"; complete -p till' _ "$s" 2>/dev/null) == *filenames* ]]; then want='old menu.csv'; else want='old\ menu.csv'; fi
check "a file name with a space" "$want" "$(tab till print ol)"
check "nothing after open" "" "$(tab till open "")"
left=$(bash -c 'source "$1"; read -r _ _ f _ < <(complete -p till | sed "s/-o [a-z]*//g")
  COMP_WORDS=(a) COMP_CWORD=0 COMPREPLY=() before= after= w=
  before=$(compgen -v | sort)
  for w in "till " "till sell f" "till print --branch h" "till print m"; do
    IFS=" " read -r -a COMP_WORDS <<< "$w"; COMP_CWORD=$(( ${#COMP_WORDS[@]} - 1 )); (( COMP_CWORD > 0 )) || { COMP_WORDS+=(""); COMP_CWORD=1; }
    "$f"
  done
  after=$(compgen -v | sort)
  comm -13 <(echo "$before") <(echo "$after")' _ "$s" 2>&1 | grep -vxE 'BASH_.*|FUNCNAME|MAPFILE|REPLY|PIPESTATUS|_')
check "no variables left behind" "" "$left"
finish
