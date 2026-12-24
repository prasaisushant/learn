---
title: Cheat sheet
description: The whole Bash course on one page, sorted by what you want to do, with a script template and a table of traps.
sidebar:
  label: Cheat sheet
  order: 99
---

*For Bash 5.3 on Ubuntu 26.04 LTS. Words in capital letters are placeholders. Each heading links to the lesson.*

```cards
shield | Quotes | `"$x"`, `"$@"`, `"${list[@]}"`. When in doubt, always with quotes
eye | ShellCheck | `shellcheck SCRIPT` before every first run. It finds most of the traps on this page
bolt | Careful | `eval`, `rm -r "$x"` with an empty value, `source` on foreign files, foreign values in `(( ))`
```

## A template to copy

```bash title="template.sh"
#!/usr/bin/env bash
# What this script does, in one sentence.
set -euo pipefail

usage() { echo "usage: ${0##*/} [-n] [-o FILE] INPUT"; }
log() { printf '%(%F %T)T %s\n' -1 "$*" >&2; }
die() { log "error: $1"; exit "${2:-1}"; }

main() {
  local dry='' out=''
  while (( $# > 0 )); do
    case $1 in
      -h | --help) usage; exit 0 ;;
      -n | --dry-run) dry=yes; shift ;;
      -o | --output) (( $# > 1 )) || die "$1 needs a value" 2; out=$2; shift 2 ;;
      --) shift; break ;;
      -*) usage >&2; die "unknown option: $1" 2 ;;
      *) break ;;
    esac
  done
  (( $# == 1 )) || { usage >&2; exit 2; }
  [[ -r $1 ]] || die "cannot read: $1" 2

  tmp=$(mktemp -d)                      # global, so that the trap can see it
  trap 'rm -rf "$tmp"' EXIT

  if [[ -n $dry ]]; then log "would write to ${out:-the standard output}"; return; fi
  sort -- "$1" > "$tmp/sorted"
  if [[ -n $out ]]; then cat "$tmp/sorted" > "$out"; else cat "$tmp/sorted"; fi
}

{
  main "$@"
  exit
}
```

More: [Structure and style](/programming/bash/24-structure-and-style/), [Options](/programming/bash/20-options/), [Errors](/programming/bash/18-errors/).

## [Variables and defaults](/programming/bash/02-variables/)

| Task | Bash |
| --- | --- |
| Set, use | `x=5`, `"$x"`, `"${x}text"` |
| Output of a command | `x=$(CMD)`, a file: `x=$(<FILE)` |
| Default if empty or missing | `${x:-DEFAULT}`, and store it: `${x:=DEFAULT}` |
| Stop if empty or missing | `${x:?MESSAGE}` |
| Something only if it is set | `${x:+--opt "$x"}` |
| Constant | `readonly X=5` |
| For child processes | `export X`, for one command: `X=5 CMD` |
| What is really in it? | `declare -p x` |

## [Arguments](/programming/bash/04-input-and-arguments/)

| Sign | Meaning |
| --- | --- |
| `$1`, `${10}` | First, tenth argument |
| `$#` | Number of arguments |
| `"$@"` | All, each one whole |
| `"$*"` | All in one text, for messages |
| `$0` | Name of the script |
| `$?` | Code of the last command |
| `$$`, `$BASHPID` | Number of the main shell, of this (sub)shell |
| `$!` | Number of the last background job |
| `shift` | Remove the first one |

## [Tests](/programming/bash/05-decisions/)

| Question | Test |
| --- | --- |
| Empty, not empty | `[[ -z $x ]]`, `[[ -n $x ]]` |
| Equal, different | `[[ $x == "$y" ]]`, `[[ $x != "$y" ]]` |
| Begins with, contains | `[[ $x == abc* ]]`, `[[ $x == *abc* ]]` |
| Fits a regular expression | `[[ $x =~ ^[0-9]+$ ]]`, parts in `BASH_REMATCH` |
| Compare numbers | `(( a < b ))`, `(( a == b ))` |
| Exists, file, directory, link | `-e`, `-f`, `-d`, `-L` |
| Not empty, readable, executable | `-s`, `-r`, `-x` |
| Newer than | `[[ A -nt B ]]` |
| Is a command there? | `command -v NAME > /dev/null` |
| Is the variable set? | `[[ -v x ]]` |
| Is it a terminal? | `[[ -t 0 ]]` (input), `[[ -t 1 ]]` (output) |

| Exit code | Meaning |
| --- | --- |
| 0 | Worked |
| 1, 2 | Failed, wrong use |
| 75 | Not now, try later (by custom, for example if the lock is taken) |
| 124 | `timeout` stopped it |
| 126, 127 | Not executable, not found |
| 130, 137, 143 | Ctrl+C, KILL, TERM (128 + number of the signal) |
| 255 | SSH itself failed |

## [Texts](/programming/bash/10-text/)

For `f=/srv/cafe/menu.tar.gz`:

| Task | Bash | Result |
| --- | --- | --- |
| Only the name | `${f##*/}` | `menu.tar.gz` |
| Only the directory | `${f%/*}` | `/srv/cafe` |
| Without the last ending | `${f%.*}` | `/srv/cafe/menu.tar` |
| Only the last ending | `${f##*.}` | `gz` |
| Replace first, all | `${f/a/A}`, `${f//a/A}` | `/srv/cAfe/menu.tar.gz`, `/srv/cAfe/menu.tAr.gz` |
| Part from position 5, 4 long | `${f:5:4}` | `cafe` |
| The last 2 characters | `${f: -2}` | `gz` |
| Length | `${#f}` | `21` |
| Large, small | `${f^^}`, `${f,,}` | |
| Safe to print or to send | `${f@Q}` | `'/srv/cafe/menu.tar.gz'` |

## [Regular expressions](/programming/bash/12-patterns/)

| Sign | Means |
| --- | --- |
| `^`, `$` | Beginning, end |
| `.`, `[abc]`, `[^abc]` | Any character, one of these, none of these |
| `*`, `+`, `?`, `{2,4}` | 0 or more, 1 or more, 0 or 1, 2 to 4 times |
| `( )`, <code>&#124;</code> | Group, or |
| In Bash | `re='^([a-z]+)=(.*)$'; [[ $x =~ $re ]]`, then `${BASH_REMATCH[1]}` |

## [Files and wildcards](/programming/bash/11-files-and-wildcards/)

| Task | Bash |
| --- | --- |
| No hit gives nothing | `shopt -s nullglob` |
| Also in all subdirectories | `shopt -s globstar`, then `**/*.csv` |
| Hidden files, too | `shopt -s dotglob` |
| Write out a list | `{1..5}`, `file{,.bak}` |
| At least 31 days old | `find DIR -type f -mtime +30` |
| Do something with all | `find DIR -name '*.tmp' -exec rm -- {} +` |
| Any name, safely | `mapfile -d '' -t a < <(find DIR -type f -print0)` |

## [Functions](/programming/bash/09-functions/)

| Task | Bash |
| --- | --- |
| Define, call | `greet() { echo "Hello $1"; }`, `greet Omar` |
| A variable only for the function | `local x` |
| Give back a text | `echo "$x"`, and outside `y=$(f)` |
| Give back yes or no | `return 0`, `return 1` |
| Fill a variable of the caller | `local -n _ref=$1; _ref=value` |
| Look at it | `declare -f NAME` |

## [Numbers](/programming/bash/06-numbers/)

| Task | Bash |
| --- | --- |
| Calculate | `n=$(( n + 1 ))` |
| Divide, rest | `$(( 7 / 2 ))` is 3, `$(( 7 % 2 ))` is 1 |
| Leading zeros | `$(( 10#$x ))` |
| Decimals | `awk -v a="$a" 'BEGIN { printf "%.2f", a / 3 }'` |
| Cents as euros | `printf '%d.%02d\n' $(( c / 100 )) $(( c % 100 ))` |
| Check a foreign number first | `[[ $n =~ ^[0-9]{1,9}$ ]]` |

## [Lists](/programming/bash/13-arrays/)

| Task | Bash |
| --- | --- |
| Create, add | `a=(x "y z")`, `a+=(NEW)` |
| All, number, last one | `"${a[@]}"`, `${#a[@]}`, `${a[-1]}` |
| Part: from 1, 2 long | `"${a[@]:1:2}"` |
| Lines into a list | `mapfile -t a < FILE` |
| Names instead of numbers | `declare -A m=([tea]=280)`, `${m[tea]}` |
| All names of it | `"${!m[@]}"` |
| Is the name there? | `[[ -v m[tea] ]]` |
| Join with commas | `(IFS=,; echo "${a[*]}")` |

## [Loops](/programming/bash/07-loops/) and [reading](/programming/bash/14-reading-data/)

```bash norun
for f in ./*.txt; do [[ -e $f ]] || continue; echo "$f"; done      # files
for (( i = 1; i <= n; i++ )); do echo "$i"; done                   # numbers
while IFS= read -r line || [[ -n $line ]]; do echo "$line"; done < FILE
while IFS=, read -r name price; do echo "$name"; done < FILE.csv   # simple columns
while IFS= read -r -d '' f; do echo "$f"; done < <(find . -type f -print0)
until CMD; do sleep 1; done                                        # add a limit
```

## [Streams](/programming/bash/08-streams/)

| Task | Bash |
| --- | --- |
| Output into a file, add to it | `> FILE`, `>> FILE` |
| Errors into a file | `2> FILE` |
| Both | `> FILE 2>&1`, short `&> FILE` |
| Message on the error channel | `echo TEXT >&2` |
| Throw away | `> /dev/null` |
| Text as input | `<<< "$x"`, several lines `<<'END'` |
| Output as a file | `diff <(CMD1) <(CMD2)` |
| See and save | <code>CMD &#124; tee FILE</code> |
| Codes of all parts of a pipeline | `"${PIPESTATUS[@]}"` |
| Everything from here on into a log | `exec >> LOG 2>&1` |

## [Errors](/programming/bash/18-errors/) and [cleaning up](/programming/bash/19-clean-up-and-signals/)

| Task | Bash |
| --- | --- |
| The net | `set -euo pipefail` |
| Important command | <code>CMD &#124;&#124; die "MESSAGE"</code> |
| Failure is allowed | <code>CMD &#124;&#124; true</code>, better: `if CMD; then` |
| Always at the end | `trap 'rm -rf "$tmp"' EXIT` |
| Where was the error? | `set -E; trap 'echo "line $LINENO: $BASH_COMMAND" >&2' ERR` (`-E`: also inside of functions) |
| Time limit | `timeout 10 CMD` |
| React to TERM at once | `CMD & wait $!`, with a trap that hands TERM on |

## [Change files safely](/programming/bash/21-safe-changes/)

```bash title="safe-change.sh"
#!/usr/bin/env bash
set -euo pipefail
file=$(realpath -- "$1")                                    # a full path, and not a link
exec 9> "$file.lock"
flock -n 9 || { echo "already running" >&2; exit 75; }     # only one at a time
tmp=$(mktemp "$file.XXXXXX")                                # same directory
trap 'rm -f "$tmp"' EXIT
sort -u -- "$file" > "$tmp"                                 # your change
[[ -s $tmp ]] || { echo "result is empty, stopping" >&2; exit 1; }
chmod --reference="$file" "$tmp"
mv -f -- "$tmp" "$file"                                     # one step
```

| Safe to run twice | Instead of |
| --- | --- |
| `mkdir -p DIR` | `mkdir DIR` |
| `rm -f FILE` | `rm FILE` |
| <code>grep -qxF LINE FILE &#124;&#124; echo LINE >> FILE</code> | `echo LINE >> FILE` |
| `ln -sfn NEW x.tmp && mv -T x.tmp current` | `ln -s NEW current` |

## [Text tools](/programming/bash/15-text-tools/) and [JSON](/programming/bash/16-json-and-apis/)

| Task | Command |
| --- | --- |
| Count and sort by number | <code>sort &#124; uniq -c &#124; sort -rn &#124; head</code> |
| Sum of column 2 | `awk '{ s += $2 } END { print s }' FILE` |
| Lines where column 3 is ERROR | `awk '$3 == "ERROR"' FILE` |
| Replace in each line | `sed 's/OLD/NEW/g' FILE` |
| Lines 5 to 9 | `sed -n '5,9p' FILE` |
| Only the fitting part | `grep -oE 'PATTERN' FILE` |
| One field from JSON | `jq -r '.name' FILE` |
| A list as columns | <code>jq -r '.[] &#124; [.id, .name] &#124; @tsv' FILE</code> |
| Build JSON | `jq -n --arg n "$name" '{name: $n}'` |
| Ask a service | `curl -fsS --max-time 10 URL` |

## [Processes](/programming/bash/28-processes/), [parallel](/programming/bash/30-parallel/), [servers](/programming/bash/35-many-servers/)

| Task | Command |
| --- | --- |
| In the background, then wait | `CMD & pid=$!`, `wait "$pid"` |
| At most 4 at a time | <code>find DIR -type f -print0 &#124; xargs -0 -P 4 -n 1 CMD</code> |
| Change of directory only here | `( cd DIR && CMD )` |
| Replace the shell by the program | `exec CMD "$@"` |
| Ask before you stop it | `kill -0 "$pid"` (is it there?), `kill "$pid"` |
| Script on another computer | `ssh HOST bash -s -- ARG < SCRIPT` |
| A value for the other shell | `ssh HOST "ls -- ${f@Q}"` |
| SSH in a loop | `ssh -n -o BatchMode=yes -o ConnectTimeout=5 HOST CMD` |

## [Own channels](/programming/bash/29-file-descriptors/)

| Task | Bash |
| --- | --- |
| Open for writing, write, close | `exec 3> FILE`, `echo x >&3`, `exec 3>&-` |
| Let Bash choose the number | `exec {fd}> FILE`, `echo x >&"$fd"` |
| Swap output and errors | `CMD 3>&1 1>&2 2>&3 3>&-` |
| See all numbers of a process | `ls -l /proc/PID/fd` |

## [At night](/programming/bash/25-unattended/)

| Task | How |
| --- | --- |
| At 02:30 on weekdays | crontab: `30 2 * * 1-5 /usr/local/bin/job.sh` |
| The same with systemd | `OnCalendar=Mon..Fri 02:30` in `NAME.timer`, which starts `NAME.service` |
| Switch on, look | `systemctl enable --now NAME.timer`, `systemctl list-timers` |
| Into the system log | <code>CMD 2>&1 &#124; logger -t NAME</code> |
| At the top of the script | Own `PATH`, `LC_ALL`, `umask`, `cd /` |
| Try it before the night | `env -i HOME="$HOME" PATH=/usr/bin:/bin ./job.sh` |

## [Options](/programming/bash/20-options/), [tests](/programming/bash/23-testing/), [releases](/programming/bash/37-releases/)

| Task | How |
| --- | --- |
| Short options | `while getopts ':n:v' opt; do case $opt in ... esac; done; shift $(( OPTIND - 1 ))` |
| A test | `@test "says hello" { run -0 ./hi.sh; [ "$output" = "hello" ]; }`, above it the line `bats_require_minimum_version 1.5.0`, start with `bats FILE` |
| Switch the version in one step | `ln -sfn releases/NEW next && mv -T next current` |

## [Find a fault](/programming/bash/22-debugging/)

| Task | Command |
| --- | --- |
| Known traps | `shellcheck SCRIPT` |
| Only check the grammar | `bash -n SCRIPT` |
| Show every line | `bash -x SCRIPT`, for a part `set -x`, `set +x` |
| With file and line | `PS4='+ ${BASH_SOURCE}:${LINENO}: '` |
| As in `cron` | `env -i HOME="$HOME" PATH=/usr/bin:/bin sh -c 'CMD'` |
| Windows line ends? | `file SCRIPT`, remove: `sed -i 's/\r$//' SCRIPT` |
| Below Bash | `strace -f -e trace=execve,openat CMD` |

## Traps

| It says | It should say | Why |
| --- | --- | --- |
| `rm $f` | `rm -- "$f"` | Spaces, wildcards, names with a minus |
| `x = 5` | `x=5` | With spaces, `x` is a command |
| `[ $x == a ]` | `[[ $x == a ]]` | Breaks with an empty value |
| `[[ $a > $b ]]` for numbers | `(( a > b ))` | Compares as text |
| `local x=$(CMD)` | `local x; x=$(CMD)` | Hides the exit code |
| `for f in $(ls)` | `for f in ./*` | Splits names |
| <code>CMD &#124; while read x</code> | `while read -r x; do ...; done < <(CMD)` | Variables are lost in the subshell |
| `sort f > f` | `sort -o f f` | `f` is emptied first |
| `cd DIR; rm *` | `cd DIR && rm ./*` | Deletes in the wrong place |
| `(( i++ ))` with `set -e` | `i=$(( i + 1 ))` | Code 1 if `i` was 0 |
| `CMD 2>&1 > f` | `CMD > f 2>&1` | Order |
| <code>A && B &#124;&#124; C</code> | `if A; then B; else C; fi` | `C` also runs if `B` fails |
| `[[ $n -gt 5 ]]` with a foreign `n` | First `[[ $n =~ ^[0-9]{1,9}$ ]]` | Can run commands |
| `bash -c "CMD $x"` | `bash -c 'CMD "$1"' _ "$x"` | The value becomes code |

## Which tool?

| Situation | Take |
| --- | --- |
| Connect programs, call, check, go on | Bash |
| Must run on any small system, in Alpine | `sh`, checked with ShellCheck. See [Portability](/programming/bash/33-portability/) |
| Data with structure, libraries, many people | [Python](/programming/python/) or [Go](/programming/go/) |
| A state on many servers | Ansible |
| Restart, timer, log for a program | systemd |

This is the end of the course. The way back to all lessons: [Bash overview](/programming/bash/).
