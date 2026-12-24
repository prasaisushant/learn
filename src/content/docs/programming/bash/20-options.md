---
title: Options and settings
description: Give a script short and long options, a proper --help, settings from a file and from the environment, and clear answers to wrong usage.
sidebar:
  label: Options and settings
  order: 20
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
"`./report.sh week csv yes 3`," says the note on Lena's screen. It is the command for the Monday report. Mira reads it aloud.
"What is `yes`?" "With colours." "And the 3?" Lena opens the script. "The number of ... wait. The number of tries. No. Of columns."
She wrote the script herself. It was three weeks ago.
"A 3 is not an answer," says Mira. "It is a riddle."
```

```guess
? `rm -rf --help`. What happens?
- It deletes a file with the name `--help`
+ It prints the help and deletes nothing
- It asks if you are sure
! Good commands look at all options first. If one of them asks for help, nothing else happens. Your script should be such a command.
```

## The basics first

### Names instead of places

Compare:

```text title="Example run"
./report.sh week csv yes 3
./report.sh --form csv --colour --tries 3 week
```

The second line is longer, and nobody has to ask. The order does not matter, and what you do not need, you leave out.

```boxes
title The parts of a command line
row
seg report.sh | the command | gray
seg --form csv | an option with a value | blue | 2
seg --colour | a switch, yes or no | green
seg week | an argument: what to work on | orange
```

- **Short**: `-o out.txt`. One letter, for people who type it each day.
- **Long**: `--form csv` or `--form=csv`. For scripts, notes and documentation.
- `--` means: "The options end here." Everything behind it is an argument, also if it begins with a minus.

### The loop that reads them

```bash title="opts.sh"
#!/usr/bin/env bash
set -euo pipefail

form=table
colour=no
while (( $# > 0 )); do
  case $1 in
    --form)   form=$2; shift 2 ;;
    --colour) colour=yes; shift ;;
    *)        break ;;
  esac
done
echo "form=$form colour=$colour, arguments: $*"
```

```bash
./opts.sh --form csv --colour week
./opts.sh week
```

```text
form=csv colour=yes, arguments: week
form=table colour=no, arguments: week
```

```scene
title The loop takes one option after the other from the front
a list 0,0.6 "Arguments" "--form csv --colour week"
b question 50,0.6 "case" "what is $1?"
c box 100,0.6 "Variables" "form, colour"
step `$1` is `--form`. The value stands in `$2`. | a>b "--form csv" blue | hi b
step The value is stored, and `shift 2` throws both words away. | b>c "form=csv" green | hi c
step Now `$1` is `--colour`. This one has no value, so `shift` throws away one word. | b>c "colour=yes" green | hi c
step `$1` is `week`. This is no option. `break` ends the loop, and `week` stays in `$1`. | a>b "week" orange | hi a
```

You know all parts: `while`, `case`, `shift`. Only the combination is new.

### Help

```bash title="help.sh"
#!/usr/bin/env bash
usage() {
  cat <<'END'
Usage: help.sh [OPTIONS] DIR

Adds up the sales of all branches in DIR.

      --form FORM   table or csv (default: table)
  -c, --colour      print the names in colour
  -h, --help        show this text

Example:
  help.sh --form csv week > week.csv
END
}
case ${1:-} in
  -h | --help) usage; exit 0 ;;
  "")          usage >&2; exit 2 ;;
esac
```

```bash
./help.sh --help | head -n 3
./help.sh 2>/dev/null; echo "code $?"
```

```text
Usage: help.sh [OPTIONS] DIR

Adds up the sales of all branches in DIR.
code 2
```

Somebody who **asks** for help gets it on the standard output with code 0, so `| less` and `| grep` work. Somebody who made a **mistake** gets it on the error channel with code 2.

:::tip[First visit?]
Copy the complete loop from "The whole thing" below into your notes, and use it for all your scripts. It handles nearly everything that people expect. (Only glued letters such as `-vn3` are missing.) Read the settings file part when your script has more than five options.
:::

## Why this matters

`./deploy.sh prod no yes`: one swapped word, and the test version runs in production. Arguments without names are a trap for other people, and for you in a month.

And there is a second reason. A script with options can grow. `--dry-run` is one line more, and all old calls still work. With places, each new argument breaks something.

## Objectives

After this page you can:

- read short and long options, with and without values
- answer wrong usage clearly, with exit code 2
- write a help text that answers questions
- read settings from a file without running it
- decide who wins: option, environment, file or default

## Prerequisites

- [Arguments and input](/programming/bash/04-input-and-arguments/), [Decisions](/programming/bash/05-decisions/)

## Mental model

```mermaid
flowchart BT
  D["Default in the script"] --> F["Settings file"]
  F --> E["Environment variable"]
  E --> O["Option on the command line"]
  O --> V["The value that counts"]
```

The one who is **closest to this one call** wins. The author of the script is the farthest away, the person who is typing now is the closest. Nearly all commands on Linux do it in this order, so everybody expects it.

## In depth

### The whole thing

One sign in it is new: `;;&` at the end of a branch of `case`. With `;;`, `case` is finished. With `;;&`, it goes on and tests the **following** branches, too:

```bash title="more.sh"
#!/usr/bin/env bash
case $1 in
  tea | coffee) echo "hot" ;;&
  tea)          echo "from a pot" ;;
  coffee)       echo "from a machine" ;;
esac
```

```bash
./more.sh tea
```

```text
hot
from a pot
```

So one branch can hold what is the same for several options, here: "is there a value at all?"

```bash title="full.sh"
#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'END'
Usage: full.sh [OPTIONS] FILE...

  -o, --output FILE   write to FILE (default: standard output)
  -n, --number N      number of lines, 1 or more (default: 10)
  -v, --verbose       tell more, can be given twice
  -h, --help          show this text
END
}
bad_usage() {
  echo "full.sh: $*" >&2
  echo "Try 'full.sh --help'." >&2
  exit 2
}

output=- number=10 verbose=0      # output=- means: the standard output
args=()
while (( $# > 0 )); do
  case $1 in
    --verbose=* | --help=*) bad_usage "${1%%=*} takes no value" ;;
    --*=*)                      # --number=3 becomes --number 3
      set -- "${1%%=*}" "${1#*=}" "${@:2}"
      continue ;;
    -o | --output | -n | --number)
      (( $# >= 2 )) || bad_usage "$1 needs a value" ;;&
    -o | --output)  output=$2; shift ;;
    -n | --number)  number=$2; shift ;;
    -v | --verbose) verbose=$(( verbose + 1 )) ;;
    -h | --help)    usage; exit 0 ;;
    --)             shift; args+=("$@"); break ;;
    -?*)            bad_usage "unknown option: $1" ;;
    *)              args+=("$1") ;;
  esac
  shift
done

[[ $number =~ ^[1-9][0-9]{0,8}$ ]] || bad_usage "--number must be 1 or more, not '$number'"
(( ${#args[@]} > 0 )) || bad_usage "no FILE given"

echo "output=$output number=$number verbose=$verbose"
printf 'file: %s\n' "${args[@]}"
```

```bash
./full.sh -v --number=3 "my file" -v -- -odd-name
./full.sh --numbr 3 x; echo "code $?"
./full.sh --number; echo "code $?"
./full.sh -n zero x; echo "code $?"
```

```text
output=- number=3 verbose=2
file: my file
file: -odd-name
full.sh: unknown option: --numbr
Try 'full.sh --help'.
code 2
full.sh: --number needs a value
Try 'full.sh --help'.
code 2
full.sh: --number must be 1 or more, not 'zero'
Try 'full.sh --help'.
code 2
```

Line by line, what is new:

- `--*=*`: the form with an equals sign. `set -- ...` replaces all arguments: first the part before the `=`, then the part after it, then the rest from place 2. `continue` starts again with the new list.
- `;;&` goes on testing the following branches. So the check "is there a value at all?" stands at one place for all options that need one. Without it, `$2` would be missing, and `set -u` would print a message that no user understands.
- `*)` collects arguments, and the loop goes on. So options may also stand **behind** the arguments: `full.sh x -v`.
- `--)` ends the options. The rest are arguments.
- `-?*` is a minus with something behind it. A minus **alone** is an argument. Many commands understand it as "standard input", or, for an output, as "standard output". This is why `output` begins with `-`.
- After the loop, all values are checked. An option is an input from outside like every other.

What it does **not** do: short options in one word, such as `-vn3`. For this, there is `getopts`.

### `getopts`: short options, built in

```bash title="short.sh"
#!/usr/bin/env bash
set -euo pipefail
number=10 verbose=0
while getopts ':n:vh' opt; do
  case $opt in
    n) number=$OPTARG ;;
    v) verbose=$(( verbose + 1 )) ;;
    h) echo "usage: short.sh [-v] [-n N] FILE..."; exit 0 ;;
    :) echo "short.sh: -$OPTARG needs a value" >&2; exit 2 ;;
    \?) echo "short.sh: unknown option -$OPTARG" >&2; exit 2 ;;
  esac
done
shift $(( OPTIND - 1 ))
echo "number=$number verbose=$verbose files: $*"
```

```bash
./short.sh -vvn3 a b
./short.sh -n; echo "code $?"
./short.sh -x; echo "code $?"
./short.sh a -v
```

```text
number=3 verbose=2 files: a b
short.sh: -n needs a value
code 2
short.sh: unknown option -x
code 2
number=10 verbose=0 files: a -v
```

| Piece | Meaning |
| --- | --- |
| `':n:vh'` | The list of letters. A colon **behind** a letter: this one needs a value |
| The colon at the **beginning** | "I print the messages myself." If a value is missing, `getopts` then puts the sign `:` into `opt`, and for an unknown letter the sign `?` |
| `\?` in the `case` | With the backslash, it is really the sign `?`. Without it, it would be the pattern "any one character", and would also fit `n` and `v` |
| `while getopts` | When no option is left, `getopts` fails, and the loop ends |
| `$opt`, `$OPTARG` | The letter, and its value |
| `$OPTIND` | The place of the next word. `shift $(( OPTIND - 1 ))` leaves only the arguments |

**An option takes the next word, whatever it is.** With `-n -v`, somebody forgot the number. But `getopts` does not complain: `-v` becomes the value of `-n`, and the option `-v` is lost. The message about a missing value comes only if no word is left. So check the value yourself: is it a number, is it one of the allowed words? If a value may never begin with a minus, refuse `-*`. (Your own loop with `case` has the same trap.)

`getopts` remembers its place in `OPTIND`, and never sets it back. In a script with one loop, this does not matter. But in a **function** that is called twice, the second call begins where the first one stopped, and finds no options. So such a function begins with `local OPTIND=1 opt`.

`getopts` knows no long options, and stops at the first argument: in the last call, `-v` stayed a file. In exchange, it works in every `sh`.

There is also a program `getopt` (without `s`). The version on Linux knows long options, but the one on macOS does not. The loop above needs no extra program, only Bash 4 or newer, because of `;;&`.

| You need | Take |
| --- | --- |
| Long options, a script for a team | The loop with `case` |
| Only a few letters, or pure `sh` | `getopts` |
| Subcommands, 30 options | Python with `argparse`, or Go |

### Subcommands

`git commit`, `docker run`: the first word chooses what to do. It is one more `case`:

```bash title="cup.sh"
#!/usr/bin/env bash
set -euo pipefail
cmd_open()  { echo "open $1"; }
cmd_close() { echo "close $1, reason: ${2:-none}"; }

name=${1:-}
[[ -n $name ]] && shift
case $name in
  open | close) "cmd_$name" "$@" ;;
  *) echo "usage: cup.sh open BRANCH | close BRANCH [REASON]" >&2; exit 2 ;;
esac
```

```bash
./cup.sh open harbour
./cup.sh close market "it rains"
./cup.sh; echo "code $?"
```

```text
open harbour
close market, reason: it rains
usage: cup.sh open BRANCH | close BRANCH [REASON]
code 2
```

### Settings from a file

Many scripts do `source settings.conf`. It is short, and it has a price: `source` **runs** the file. A typing mistake such as `name=blue cup` tries to start `cup`. And everybody who may write the file may run commands as you.

A file with settings should only contain settings. So read it, and accept only names that you know:

```bash title="conf.sh"
#!/usr/bin/env bash
set -euo pipefail
die() { echo "conf.sh: $*" >&2; exit 2; }

declare -A conf=([branch]=station [port]=8080 [name]="Blue Cup")

read_conf() {   # read_conf FILE
  local line key value end nr=0
  while IFS= read -r line || [[ -n $line ]]; do
    nr=$(( nr + 1 ))
    [[ $line =~ ^[[:space:]]*(#|$) ]] && continue
    [[ $line =~ ^[[:space:]]*([a-z_]+)[[:space:]]*=[[:space:]]*(.*)$ ]] ||
      die "$1:$nr: not NAME=VALUE: $line"
    key=${BASH_REMATCH[1]}
    value=${BASH_REMATCH[2]}
    end=${value##*[![:space:]]}          # the spaces after the last real character
    value=${value%"$end"}                # cut them away
    [[ -n ${conf[$key]+x} ]] || die "$1:$nr: unknown name: $key"
    conf[$key]=$value
  done < "$1"
}

if [[ -n ${1:-} ]]; then read_conf "$1"; fi
for k in branch name port; do echo "$k = [${conf[$k]}]"; done
```

```bash
printf '# our shop\nport = 9000  \nname=Tea $(date) & more\n' > good.conf
printf 'port=1\nprot=2\n' > typo.conf
./conf.sh good.conf
./conf.sh typo.conf; echo "code $?"
```

```text
branch = [station]
name = [Tea $(date) & more]
port = [9000]
conf.sh: typo.conf:2: unknown name: prot
code 2
```

- The array `conf` has all defaults, and at the same time it is the list of the allowed names. `prot` is noticed, and is not ignored silently for a year.
- `$(date)` stays a text. Nothing was run.
- `(#|$)` after the spaces means: a comment, or the end of the line, so an empty one. Such lines are left out.
- The long pattern takes a line apart. The two pairs of round brackets are what we want to have:

```boxes
title The pattern, and the line "  port = 9000"
row pattern
seg ^[[:space:]]* | spaces, or none | gray | 2
seg ([a-z_]+) | group 1 | blue | 2
seg spaces = spaces | each [[:space:]] with a star | gray | 3
seg (.*)$ | group 2: all the rest | green | 2
row line
seg (2 spaces) | thrown away | gray | 2
seg port | BASH_REMATCH[1] | blue | 2
seg = | thrown away | gray | 3
seg 9000 | BASH_REMATCH[2] | green | 2
```
- Spaces at the end are cut in two steps. `[![:space:]]` is "one character that is no space", so `##*[![:space:]]` throws away everything up to the last real character. What stays are the spaces at the end:

```boxes
title value = "9000  "
row ${value##*[![:space:]]}
seg 9000 | cut away from the front | gray | 4
seg two spaces | stay, and go into end | orange | 2
row ${value%"$end"}
seg 9000 | stays | green | 4
seg two spaces | cut away from the back | gray | 2
```

`source` is fine for files that belong to the program itself, such as a `lib.sh`. For files that people edit, read them.

### All four levels together

```bash title="levels.sh"
#!/usr/bin/env bash
set -euo pipefail
port_opt=""
if [[ ${1:-} == --port ]]; then port_opt=${2:?--port needs a value}; fi

port_file=$(sed -n 's/^port *= *//p' levels.conf 2>/dev/null) || true
port=${port_opt:-${CUP_PORT:-${port_file:-8080}}}
echo "port $port"
```

```bash
./levels.sh
echo "port = 9000" > levels.conf
./levels.sh
CUP_PORT=9100 ./levels.sh
CUP_PORT=9100 ./levels.sh --port 9200
```

```text
port 8080
port 9000
port 9100
port 9200
```

(`sed -n 's/A/B/p'` prints only the lines in which it replaced something: `-n` switches off the normal output, and the `p` at the end prints the changed line.)

One line decides, and you read it from left to right: option, environment, file, default. Give environment variables a prefix such as `CUP_`, so that they do not meet others.

For this, the option must be stored **separately** and not written into `port` at once. The path of the settings file itself may be an option (`--config`), and the file can only be read after all options are known.

### Options that every good script has

| Option | Why |
| --- | --- |
| `-h`, `--help` | The first thing that people try |
| `-n`, `--dry-run` | Shows what would happen. The next page builds it. (`-n` has a second usual meaning, a number, as in `head -n 5`. A script can have only one of the two) |
| `-v`, `--verbose` and `-q`, `--quiet` | More or less talk |
| `-f`, `--force` | Skips a safety check, and never as a default |
| `--version` | For reports about faults |

Do not invent your own meaning for well-known letters. `-f` that means "fast" will cost somebody a file.

## Worked example

**Problem:** the riddle from the story: `report.sh week csv yes 3`. Give it options, and do not break the note on the screen yet.

1. **Name the four things:** directory (argument), form, colour, tries.
2. **What is the most frequent call?** `report.sh week`. So all others need a default.
3. **Old calls:** exactly four arguments without a minus is the old form. We translate it, and say so.

   ```bash title="report.sh"
   #!/usr/bin/env bash
   set -euo pipefail
   bad_usage() { echo "report.sh: $*" >&2; exit 2; }

   # the old form: four words, and no minus in any of them (all four glued together)
   if (( $# == 4 )) && [[ "$1$2$3$4" != *-* ]]; then
     new=(--form "$2" --tries "$4")
     if [[ $3 == yes ]]; then new+=(--colour); fi
     new+=("$1")
     echo "report.sh: old form, please write: report.sh $(printf '%q ' "${new[@]}")" >&2
     set -- "${new[@]}"
   fi

   form=table tries=1 colour=no dir=""
   while (( $# > 0 )); do
     case $1 in
       --form | --tries) (( $# >= 2 )) || bad_usage "$1 needs a value" ;;&
       --form)   form=$2; shift ;;
       --tries)  tries=$2; shift ;;
       --colour) colour=yes ;;
       -*)       bad_usage "unknown option: $1" ;;
       *)        [[ -z $dir ]] || bad_usage "only one DIR, please"; dir=$1 ;;
     esac
     shift
   done
   [[ -n $dir ]] || bad_usage "no DIR given"
   [[ $form =~ ^(table|csv)$ ]] || bad_usage "--form must be table or csv, not '$form'"
   [[ $tries =~ ^[1-9]$ ]] || bad_usage "--tries must be 1 to 9, not '$tries'"
   echo "dir=$dir form=$form colour=$colour tries=$tries"
   ```

4. **Try it:**

   ```bash
   ./report.sh week csv yes 3
   ./report.sh --form csv week
   ./report.sh --form pdf week; echo "code $?"
   ```

   ```text
   report.sh: old form, please write: report.sh --form csv --tries 3 --colour week 
   dir=week form=csv colour=yes tries=3
   dir=week form=csv colour=no tries=1
   report.sh: --form must be table or csv, not 'pdf'
   code 2
   ```

5. **Why the array `new`?** The word `--colour` is there or not there. With `new+=(--colour)`, the list gets one word more, or none. A variable in quotes would leave an empty argument behind. Then `set -- "${new[@]}"` puts the list in the place of the arguments, as if somebody had typed the new form. From here on, the script knows only one form.

   And `printf '%q '` prints each word in such a way that you can copy it into the shell. The limit of this translation: a directory with a minus in its name, such as `my-week`, is not recognized as the old form. The user then gets `only one DIR, please`, and no wrong report.

## Demo lab

Files are in
[`labs/programming/bash/20-options`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/20-options), on your computer `/labs/20-options` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/label.sh [OPTIONS] NAME...`. It prints one line for each name: `NAME size=SIZE copies=N border=yes|no`.

1. `-s`, `--size SIZE`: `small` (default), `medium` or `large`.
2. `-n`, `--copies N`: 1 to 99, default 1.
3. `-b`, `--border`: a switch.
4. `-c`, `--config FILE`: a file with `size` and `copies` as `name = value`, comments and empty lines allowed. An unknown name is an error, and the message contains this name. Nothing in the file may be run.
5. The environment variables `LABEL_SIZE` and `LABEL_COPIES`. The order is: option, environment, file, default.
6. Both forms `--size large` and `--size=large`, options also behind names, and `--`.
7. `--help` with code 0. All wrong usage: message, code 2.
8. Check it: `bash /labs/20-options/check.sh ~/bash/label.sh`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```bash title="label.sh"
#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'END'
Usage: label.sh [OPTIONS] NAME...

  -s, --size SIZE    small, medium or large (default: small)
  -n, --copies N     1 to 99 (default: 1)
  -b, --border       print a border
  -c, --config FILE  read size and copies from FILE
  -h, --help         show this text

LABEL_SIZE and LABEL_COPIES in the environment win over the file,
options win over both.
END
}
bad_usage() { echo "label.sh: $*" >&2; exit 2; }

declare -A file=([size]="" [copies]="")
read_conf() {
  local line key nr=0
  [[ -r $1 ]] || bad_usage "cannot read $1"
  while IFS= read -r line || [[ -n $line ]]; do
    nr=$(( nr + 1 ))
    if [[ $line =~ ^[[:space:]]*(#|$) ]]; then continue; fi
    [[ $line =~ ^[[:space:]]*([a-z]+)[[:space:]]*=[[:space:]]*([^[:space:]]*)[[:space:]]*$ ]] ||
      bad_usage "$1:$nr: not NAME=VALUE: $line"
    key=${BASH_REMATCH[1]}
    [[ -n ${file[$key]+x} ]] || bad_usage "$1:$nr: unknown name: $key"
    file[$key]=${BASH_REMATCH[2]}
  done < "$1"
}

size="" copies="" border=no config=""
names=()
while (( $# > 0 )); do
  case $1 in
    --border=* | --help=*) bad_usage "${1%%=*} takes no value" ;;
    --*=*) set -- "${1%%=*}" "${1#*=}" "${@:2}"; continue ;;
    -s | --size | -n | --copies | -c | --config)
      (( $# >= 2 )) && [[ -n $2 ]] || bad_usage "$1 needs a value" ;;&
    -s | --size)   size=$2; shift ;;
    -n | --copies) copies=$2; shift ;;
    -c | --config) config=$2; shift ;;
    -b | --border) border=yes ;;
    -h | --help)   usage; exit 0 ;;
    --)            shift; names+=("$@"); break ;;
    -?*)           bad_usage "unknown option: $1" ;;
    *)             names+=("$1") ;;
  esac
  shift
done

if [[ -n $config ]]; then read_conf "$config"; fi
size=${size:-${LABEL_SIZE:-${file[size]:-small}}}
copies=${copies:-${LABEL_COPIES:-${file[copies]:-1}}}

[[ $size =~ ^(small|medium|large)$ ]] || bad_usage "unknown size: '$size'"
[[ $copies =~ ^[1-9][0-9]?$ ]] || bad_usage "copies must be 1 to 99, not '$copies'"
(( ${#names[@]} > 0 )) || bad_usage "no NAME given. Try --help"

for name in "${names[@]}"; do
  echo "$name size=$size copies=$copies border=$border"
done
```

</details>

## Exercises

**Recall**

1. What does `--` mean on a command line?
2. In which order do default, file, environment and option win?
3. What do the two kinds of colons in `getopts ':n:v'` mean?

**Apply**

4. Add `--no-colour` to `opts.sh`, so that the last one of the two wins.
5. Write an option `--exclude NAME` that may be given several times.
6. Print the help text from the comments at the top of the script, so that both are always the same. (Hint: `sed -n '2,/^$/p'` prints from line 2 to the first empty line.)

**Troubleshoot**

7. `./x.sh --output` hangs forever in a loop. The branch is `--output) output=$2; shift 2 ;;`, without `set -e`. Why?
8. `./short.sh file -v` ignores `-v`. Why?
9. A script does `source ~/.cup.conf`. Since yesterday, it says `Cup: command not found`. What stands in the file?

**Design**

10. A script has `--delete` as an option. What do you add?
11. Should a password be an option? And an environment variable?
12. Your script has 14 options now. What are the signs that it should be two scripts?

<details>
<summary>Solutions</summary>

1. The options end here. Everything behind it is an argument, also with a minus.
2. Default, then file, then environment, then option. The last one counts most.
3. The first one switches off the messages of `getopts`. The one behind `n` says that `-n` needs a value.
4. `--no-colour) colour=no; shift ;;`. The loop goes from left to right, so the last one wins by itself.
5. An array: `--exclude) exclude+=("$2"); shift 2 ;;`
6. ```bash title="selfhelp.sh"
   #!/usr/bin/env bash
   # Usage: selfhelp.sh [-h] NAME
   #
   # Says hello to NAME.

   usage() { sed -n '2,/^$/p' "$0" | sed -E 's/^# ?//'; }
   if [[ ${1:-} == -h ]]; then usage; exit 0; fi
   echo "Hello $1"
   ```

   ```bash
   ./selfhelp.sh -h
   ```

   ```text
   Usage: selfhelp.sh [-h] NAME

   Says hello to NAME.
   ```

7. There is only one argument left, so `shift 2` fails and removes **nothing**. `$1` stays `--output`, and the loop begins again. Check `$#` before.
8. `getopts` stops at the first word that is not an option.
9. Something such as `name=Blue Cup` without quotes. `source` runs the line: "set `name=Blue` and start the command `Cup`".
10. The normal case shows only what would be deleted. A question for people, `--yes` for programs. A limit such as "never more than 10 without `--force`".
11. Not as an option: `ps` and the history show it. Environment is better, but child processes and some logs see it, too. A file with 600, or its path as an option, is best.
12. Options that forbid each other, options that are only valid together with a certain other one, and a help text that needs the word "or" for the purpose. Subcommands are a good middle way.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh [-n N] [--loud] NAME` greets somebody N times.

```bash title="broken.sh"
#!/usr/bin/env bash
n=1
for arg in $*; do
  case $arg in
    -n) n=$2 ;;
    --loud) loud=1 ;;
    -h|--help) echo "help yourself" ;;
    *) name=$arg ;;
  esac
done
for i in $(seq $n); do
  [ $loud ] && echo "HELLO ${name^^}" || echo "hello $name"
done
```

**What Lena reports:** "`--loud -n 2 Omar` prints only an error of `seq`, and nobody is greeted. `-n 2` alone greets somebody with the name 2. `Anna Maria` becomes Maria. `--luod` greets a person called `--luod`. And after `--help`, it says hello anyway."

<details>
<summary>Solution</summary>

1. `$2` is always the second argument of the script, no matter where `-n` stands. Here, `$2` is `-n` itself, and `seq -n` is nonsense. The loop needs `shift`.
2. The value of `-n` comes around again as an argument, and becomes the name.
3. `$*` without quotes cuts names.
4. Unknown options are not refused, and a missing name is not noticed.
5. `--help` without `exit`.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
usage() { echo "usage: fixed.sh [-n N] [--loud] NAME"; }
bad_usage() { echo "fixed.sh: $*" >&2; usage >&2; exit 2; }

n=1 loud=no name=""
while (( $# > 0 )); do
  case $1 in
    -n) (( $# >= 2 )) || bad_usage "-n needs a value"; n=$2; shift ;;
    --loud) loud=yes ;;
    -h | --help) usage; exit 0 ;;
    -?*) bad_usage "unknown option: $1" ;;
    *) [[ -z $name ]] || bad_usage "only one NAME"; name=$1 ;;
  esac
  shift
done
[[ -n $name ]] || bad_usage "no NAME given"
[[ $n =~ ^[1-9][0-9]?$ ]] || bad_usage "-n must be 1 to 99"

text="hello $name"
if [[ $loud == yes ]]; then text=${text^^}; fi
for (( i = 0; i < n; i++ )); do echo "$text"; done
```

```bash
./fixed.sh --loud -n 2 "Anna Maria"
./fixed.sh --luod Omar; echo "code $?"
```

```text
HELLO ANNA MARIA
HELLO ANNA MARIA
fixed.sh: unknown option: --luod
usage: fixed.sh [-n N] [--loud] NAME
code 2
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type what ends the options on a command line.
= --
! `rm -- -odd` removes a file with the name `-odd`.

? Where does the text for `--help` go, and with which code?
+ Standard output, code 0
- Error channel, code 2
- Standard output, code 1
! Somebody asked for it, so it is a normal result.

? Which exit code is usual for wrong usage?
- 0
- 1
+ 2
! Bash itself, `grep` and `ls` do it like this. (Others, such as `cp`, use 1 for everything.)

? What does `getopts 'a:b'` say about `-a`?
+ It needs a value
- It is not allowed
- It may stand several times
! The colon behind the letter.

? What can `getopts` not do?
- Join short options, such as `-vn3`
+ Long options, such as `--number`
- Read values
! For long options, write the loop with `case`.

? An option is given, and a variable in the environment, too. Which one counts?
+ The option
- The variable in the environment
- The one that was set first
! It is closest to this one call.

? What is the problem with `source settings.conf`?
- It is slow
- It can read only one value
+ It runs everything that stands in the file
! Good for your own libraries, not for files that people edit.

? What does `shift 2` do if only one argument is left?
- It removes this one
+ It removes nothing and fails
- It ends the script
! So the loop would never end. Check the number before.

? A user writes `--siez 3`. What should a script do?
- Take the default
- Take it as a file name
+ Stop with a message that names the option
! Silence would let the user believe that it worked.

? `--force` stands in your script. What should it be by default?
+ Off
- On
- On in the night
! It skips a protection. This must be a decision each time.
```

## Common mistakes

- **Help that lies.** The text says `default: 10`, and the code says 5. Print the values from the variables, or read the help in the tests.
- **Checking values too late.** First all checks, then the first change.
- **`-v 3` and `-v`** as the same option, once with and once without a value. Nobody can read this, neither human nor loop.
- **`eval` to read options.** You see it in old examples with `getopt`. The loop does not need it.

## In production

- **Containers** get their settings from the environment, because there is no file and nobody types. Print at the start which values are used, but never the secrets.
- **In other scripts and in CI**, always write the long form. `--recursive --force` can be read by people who do not know the command.
- **Completion:** with Tab, the shell can suggest your options. The page about commands for your team shows how.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: command-line tools](/programming/python/22-command-line-tools/) | `argparse` writes help, checks and messages by itself |
| [Go: command-line tools](/programming/go/27-command-line-tools/) | The package `flag`, and one file without any dependencies as the result |
| [Rust: input and programs](/programming/rust/06-input-and-programs/) | First by hand, as here. Later, the library `clap` makes it from a type |

## Oral questions

1. *How do you read options in a Bash script?* Strong answer: loop, `case`, `shift`; `=` form, `--`, unknown ones; when `getopts`. ([The whole thing](#the-whole-thing))
2. *Where do settings come from, and who wins?* Strong answer: four levels, with a reason. ([Mental model](#mental-model))
3. *Why not `source` for a settings file?* Strong answer: runs code, typing mistakes, rights; a list of known names. ([Settings from a file](#settings-from-a-file))
4. *What belongs into a good help text?* Strong answer: one line of usage, purpose, options with defaults, an example, exit codes. ([Help](#help))
5. *What does a script do with an option that it does not know?* Strong answer: stop before doing anything, name it, code 2. ([Quiz](#quiz))

## Cheat sheet

| Task | How |
| --- | --- |
| Loop | `while (( $# > 0 )); do case $1 in ... esac; shift; done` |
| Option with a value | `-n \| --number) number=$2; shift ;;` |
| Is there a value? | `(( $# >= 2 )) \|\| bad_usage "$1 needs a value"` |
| `--name=value` | `set -- "${1%%=*}" "${1#*=}" "${@:2}"; continue` |
| Rest are arguments | `--) shift; args+=("$@"); break ;;` |
| Unknown | `-?*) bad_usage "unknown option: $1" ;;` |
| Short ones only | `while getopts ':n:v' opt; do` ... `shift $(( OPTIND - 1 ))` |
| Who wins | `x=${opt:-${CUP_X:-${file:-default}}}` |

## Primary sources

- [GNU: command-line interfaces](https://www.gnu.org/prep/standards/html_node/Command_002dLine-Interfaces.html)
- [POSIX: utility conventions](https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap12.html)
- `help getopts`, `man 1 getopt`

```next
Mira can use the script now, and it even speaks to her when she makes a mistake.
On Friday at 17:00, two people start it at the same time: Mira by hand, and the clock of the server. Both write the same file. Tom has two strange lines for this case, with a number 9 in them. Why 9?
/programming/bash/21-safe-changes/ | Safe changes
```
