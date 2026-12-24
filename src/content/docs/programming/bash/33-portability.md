---
title: Other shells and other systems
description: What differs between Bash, sh, dash and BusyBox, old Bash and macOS, how to write a script that runs everywhere, and when not to try.
sidebar:
  label: Other shells and systems
  order: 33
---

*Tested with Bash 5.3, 4.4 and 3.2, dash, and BusyBox 1.37 (Ubuntu 26.04 LTS and Alpine 3.22). Statements about the tools of macOS come from their documentation and were not tested here. Time: about 80 minutes with the lab.*

```story
Mira's cousin Ada runs `friday.sh` on her Mac. "declare: -A: invalid option", says the Mac. But then it goes on, and prints a report. In this report, every drink was sold equally often.
"An error message is annoying," says Omar. "A wrong number without one is worse. Look, what is the first line of the script?"
```

```guess
? A script begins with `#!/bin/sh`. On Fedora it works, on Ubuntu it says `[[: not found`. Why?
- Ubuntu has an old Bash
- The file has the wrong rights
+ `sh` is a different program on each of them
! On Fedora, `sh` is Bash in a special mode. On Ubuntu and Debian, it is `dash`: smaller, faster, and without the extras of Bash. The first line is a promise about the language of the script.
```

## The basics first

### A family of languages

"Shell" is not one language, but a family. They share the basics, as Spanish and Portuguese do. One understands a lot, until a word is missing.

| Shell | Where you meet it | Knows |
| --- | --- | --- |
| **POSIX sh** | Not a program, but a standard: what every `sh` must be able to do | The basics |
| **dash** | `/bin/sh` on Debian and Ubuntu | Almost only the standard, very fast |
| **BusyBox ash** | Alpine containers, routers, small devices | The standard and a few extras |
| **Bash** | Default on most Linux servers | A lot more: arrays, `[[ ]]`, `<( )` |
| **Bash 3.2** | macOS, frozen in 2007 | The Bash of that time |
| **zsh** | Default in the terminal of macOS | Similar to Bash, but different in details |

POSIX is a standard for systems of the Unix family. "Portable" means: runs unchanged on different systems.

### The first line decides

```bash title="which.sh"
#!/bin/sh
if [ -n "${BASH_VERSION:-}" ]; then
  echo "I am run by Bash"
else
  echo "I am run by another shell"
fi
```

```bash
./which.sh
bash which.sh
sh which.sh
```

```text
I am run by another shell
I am run by Bash
I am run by another shell
```

- `./which.sh` obeys the first line: `/bin/sh`.
- `bash which.sh` ignores it. For Bash, the line is only a comment.
- So: `sh myscript.sh` runs a Bash script with the **wrong** language, no matter what the first line says. This is one of the most frequent causes of "Syntax error" in forums.

```bash title="bashism.sh"
#!/usr/bin/env bash
drinks=(tea latte)
echo "${drinks[1]}"
```

```bash
./bashism.sh
sh bashism.sh
```

```text
latte
bashism.sh: 2: Syntax error: "(" unexpected
```

Something that only Bash understands is called a **bashism**. It is not a fault, as long as the first line says `bash`.

:::tip[First visit?]
Remember the two honest ways. Either `#!/usr/bin/env bash`, and Bash must be there. Or `#!/bin/sh`, and then check with `shellcheck` and run it with `dash`. The mix of both is the problem. The tables below are for looking things up.
:::

## Why this matters

You write your scripts on Ubuntu. Then one of them must run in an Alpine container, because this is only 8 MB large. Or in the installer of a package, which uses `sh`. Or on the laptop of a colleague, and that is a Mac.

These errors are especially nasty, because "it works on my machine" is true. And as in Ada's case, not each of them reports itself.

## Objectives

After this page you can:

- say which shell runs a script, and why
- recognise the most frequent bashisms, and replace them
- write a script for each `sh`, and test it with three shells
- check the version of Bash at the start
- work around the differences of the tools (`sed -i`, `date`, `stat`)
- decide whether portability is worth it

## Prerequisites

- [Decisions](/programming/bash/05-decisions/), [Lists of values](/programming/bash/13-arrays/), [Test scripts](/programming/bash/23-testing/)

## Mental model

```mermaid
flowchart TD
  Q["Where must it run?"] --> A["Only on my servers"]
  Q --> B["Small containers, installers, start of the system"]
  Q --> C["Also on Macs of colleagues"]
  A --> A1["Bash, use everything"]
  B --> B1["#!/bin/sh, only POSIX, test with dash and BusyBox"]
  C --> C1["Bash, but check the version, or install a new one there"]
```

There are always **two** layers that can differ: the shell itself, and the programs that it calls. Many people think only of the first one.

```boxes
title The same script on three computers
row Ubuntu
seg sh is dash | the shell | blue | 2
seg GNU tools, or uutils | sed, date, grep | green | 3
row Alpine
seg sh is BusyBox | the shell | purple | 2
seg BusyBox tools | the same names, fewer options | orange | 3
row Mac
seg bash 3.2, from 2007 | the shell | red | 2
seg BSD tools | the same names, other options | orange | 3
```

## In depth

### Bashisms and their replacement

| Bash | In each `sh` |
| --- | --- |
| `[[ $a == "$b" ]]` | `[ "$a" = "$b" ]` (one `=`, always quotes) |
| `[[ $a == *.csv ]]` | `case $a in *.csv) ... ;; esac` |
| `[[ $n =~ ^[0-9]+$ ]]` | `case $n in ''\|*[!0-9]*) echo "no number" ;; esac` |
| `[[ -v x ]]` | `[ -n "${x+set}" ]` |
| `(( i++ ))`, `(( a > b ))` | `i=$((i + 1))`, `[ "$a" -gt "$b" ]` |
| `for (( i=0; i<5; i++ ))`, `{1..5}` | `i=0; while [ "$i" -lt 5 ]; do ...; i=$((i + 1)); done`, or `seq` |
| `a=(x y)`, `"${a[@]}"` | `set -- x y`, `"$@"` (only one list) |
| `${x//a/b}`, `${x:0:3}`, `${x^^}` | `printf '%s\n' "$x" \| sed 's/a/b/g'`, `cut -c1-3`, `tr '[:lower:]' '[:upper:]'` |
| `cmd <<< "$x"` | `printf '%s\n' "$x" \| cmd`, or a here-document |
| `cmd1 <(cmd2)` | temporary file, or a named pipe |
| `&> f` | `> f 2>&1` |
| `function f {` | `f() {` |
| `source f` | `. ./f`, with the path. For a bare name, `sh` searches only in the `PATH`, as for a command |
| `$'a\tb'` | `printf 'a\tb'` |
| `read -p`, `read -a`, `read -d` | `printf` before it, only `read -r` |
| `trap ... ERR`, `DEBUG` | only `EXIT` and signals |
| `trap ... SIGTERM` | `trap ... TERM`, without `SIG`. dash refuses the long name, and then there is **no** trap |
| `$(( i++ ))`, `$(( 2 ** 3 ))` | `$((i + 1))`, `$((2 * 2 * 2))` |
| `echo -e`, `echo -n` | `printf` |
| `printf -v x ...`, `printf '%q'` | `x=$(printf ...)`. There is no replacement for `%q` |

What the standard **does** have: `${x:-default}`, `${x#start}`, `${x%end}`, `$(( ))`, `$( )`, `getopts`, `case`, functions, here-documents. Since the version of 2024 also `set -o pipefail`, `$'...'` and `read -d`. But not every installed `sh` knows them already. On Ubuntu 26.04, dash knows `pipefail`, but not `$'...'`.

`local` is not in the standard, but dash, BusyBox and Bash know it.

### Quiet differences

An error message is the friendly case. These here say nothing:

```bash
cat > quiet.sh <<'END'
echo "a\tb"
echo {1..3}
echo -e "x"
echo hi &> out.txt; sleep 0.1; echo "file: [$(cat out.txt)]"
END
echo "-- bash"; bash quiet.sh
echo "-- dash"; dash quiet.sh
```

```text
-- bash
a\tb
1 2 3
x
file: [hi]
-- dash
a	b
{1..3}
-e x
hi
file: []
```

- `echo` treats `\t` differently. So: `printf`.
- `{1..3}` is ordinary text for dash.
- `cmd &> file` means in `sh`: "`cmd` in the background (`&`), and then create an empty `file`".

And the double round brackets? `sh` does not know `(( ))`. It reads two single brackets: a subshell in a subshell, and in it a **command**:

```bash
dash -c 'i=1; (( i++ )); echo "i is $i"'
dash -c 'a=5; b=3; (( a > b )) || echo "a is not larger"; [ -e b ] && echo "there is a new file b"'
```

```text
dash: 1: i++: not found
i is 1
dash: 1: a: not found
a is not larger
there is a new file b
```

The first one searches a program `i++`. The second one is worse. Follow the text `a > b` in both shells:

```scene
title The same line, read by two shells
l letter 0,0.8 "(( a > b ))" "one line"
b yes 50,0 "bash" "is 5 larger than 3?"
d bad 50,1.6 "sh (dash)" "run a, write to b"
f file 100,1.6 "file b" "your notes"
step Bash knows the double brackets. It calculates, and the answer is yes. | l>b "a question" green | hi b
step `sh` does not know them. It sees brackets, and in them a **command**: the program `a`. | l>d "a command" red | hi d
step And `>` means what it always means: write into a file. So the file `b` is emptied first. | d>f "> empties it" red | hi f
step Then it looks for a program `a`, and does not find one. Your file is empty, for a comparison. | | hi d,f
```

So the comparison is wrong, **and** a file with the name `b` is created or emptied. In `sh`, write `[ "$a" -gt "$b" ]` and `i=$((i + 1))`.

### Options of `[ ]`

With `[ $a == x ]`, two bashisms are in one line: `==`, and no quotes. In `[ ]`, an empty `$a` without quotes vanishes, and `[ = x ]` is a syntax error. Always write `[ "$a" = "x" ]`. 
In old scripts, you find `-a` and `-o` inside of the brackets: `[ "$a" = x -a "$b" = y ]`. Here, `-a` means **and**, `-o` means **or**. Bash and `sh` can misunderstand them if a value looks like a sign, and they are being removed from the standard. Write two questions instead:

```bash
dash -c 'a=x; b=y; if [ "$a" = x ] && [ "$b" = y ]; then echo "both fit"; fi'
```

```text
both fit
```

### A list without arrays

`sh` has exactly one list: the arguments `"$@"`. With `set --`, you can fill it anew:

```bash title="list.sh"
#!/bin/sh
set -eu
set -- *.csv                    # the list is now all CSV files
[ -e "$1" ] || { echo "no files"; exit 0; }   # there is no nullglob
echo "$# files, the first one is $1"
set -- "$@" "one more.csv"      # append
for f in "$@"; do echo "- $f"; done
```

```bash
touch a.csv "b c.csv"
dash list.sh
```

```text
2 files, the first one is a.csv
- a.csv
- b c.csv
- one more.csv
```

A function has its own `"$@"`, so with functions you get a second list. The list outside stays as it is:

```bash title="second.sh"
#!/bin/sh
show() {
  set -- "$@" "from the function"      # changes only the list of the function
  echo "inside: $# entries, the last one is $3"
}
set -- tea cake
show "$@"
echo "outside: still $# entries"
```

```bash
dash second.sh
```

```text
inside: 3 entries, the last one is from the function
outside: still 2 entries
```

If you need more than that, this is a sign: take Bash or another language.

Reading in columns with `IFS=, read -r a b c` also works in every `sh`. And `awk` is everywhere, and it does have arrays.

### Which Bash has what?

A test with real old versions. "wrong" means: no stop, but a wrong result.

| Feature | 3.2 (macOS) | 4.4 | since |
| --- | --- | --- | --- |
| `declare -A` | error **and wrong** | yes | 4.0 |
| `mapfile` | no | yes | 4.0 |
| `${x^^}`, `${x,,}` | no | yes | 4.0 |
| `&>> f`, `\|&`, `coproc`, `globstar` | no | yes | 4.0 |
| `{01..03}` | **wrong**: `1 2 3` | yes | 4.0 |
| `exec {fd}> f` | no | yes | 4.1 |
| `printf '%(%F)T'`, `[[ -v x ]]`, `lastpipe` | no | yes | 4.2 |
| `${a[-1]}` | no, it is empty | yes | 4.2 |
| `local -n`, `wait -n` | no | yes | 4.3 |
| `"${a[@]}"` with an empty array and `set -u` | error | yes | 4.4 |
| `${x@Q}`, `inherit_errexit` | no | yes | 4.4 |
| `EPOCHREALTIME` | **empty** | **empty** | 5.0 |
| `SRANDOM` | **empty** | **empty** | 5.1 |
| `wait -n -p` | no | no | 5.1 |
| `${ cmd; }` | no | no | 5.3 |

Two notes to this table:

- **An empty array under `set -u`**, in a Bash before 4.4. There is a well-known emergency form. It means: "if `a` has something, then all of it, each in quotes, otherwise nothing".

  ```bash norun
  rsync ${options[@]+"${options[@]}"} "$from/" "$to/"
  ```

- **The last part of a pipe** may run in your own shell or in a copy. Bash and dash take a copy, zsh and ksh (an older relative of Bash) do not. The standard allows both, so do not rely on either.

  ```bash
  n=0; echo tea | read -r n; echo "n is $n"
  ```

  ```text
  n is 0
  ```

  In zsh, the same line prints `n is tea`.

And here is the riddle of Ada's report:

```bash title="Example run"
sudo docker run --rm bash:3.2 bash -c 'declare -A n; n[tea]=3; n[latte]=8; echo "tea: ${n[tea]}, latte: ${n[latte]}"'
```

```text
bash: line 0: declare: -A: invalid option
declare: usage: declare [-afFirtx] [-p] [name[=value] ...]
tea: 8, latte: 8
```

`declare -A` fails, and Bash goes on. For an ordinary array, `tea` is a calculation with an unknown variable, so 0. And `latte` is also 0. Both drinks are in drawer 0. The last one wins.

`docker run --rm bash:3.2` starts a container with this old Bash. This is the simplest way to test old versions. (See the [Linux pages about containers](/linux/24-containers/).)

### Say clearly what you need

If you use new features, check at the start, in words that the old version understands, too:

```bash title="need.sh"
#!/usr/bin/env bash
if [ "${BASH_VERSINFO:-0}" -lt 4 ]; then
  echo "need.sh: needs Bash 4 or newer, this is ${BASH_VERSION:-another shell}" >&2
  echo "On a Mac: brew install bash" >&2
  exit 1
fi
declare -A n=([tea]=3)
echo "tea: ${n[tea]}"
```

```bash
./need.sh
dash need.sh || echo "code $?"
```

```text
tea: 3
need.sh: needs Bash 4 or newer, this is another shell
On a Mac: brew install bash
code 1
```

`BASH_VERSINFO` is an array, and without a number you get its first field: 5. The second field is the number after the point. If you need at least 4.4, compare both:

```bash
if (( BASH_VERSINFO[0] > 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] >= 4) )); then echo "4.4 or newer"; fi
```

```text
4.4 or newer
```

(Not as text: there, `5.10` would come before `5.9`.) dash says it cleanly here, because it reads a script piece by piece and `exit` comes before the line that it cannot read.

With `#!/usr/bin/env bash`, the newly installed Bash is found on a Mac. With `#!/bin/bash`, the old one would be used forever.

And Ada? She starts the report again. This time, there is no table with two equal numbers, but one clear sentence: "needs Bash 4 or newer". She types `brew install bash`, and one minute later, tea is 3 and latte is 8. The script did not become better at counting. It became better at saying no.

### The other layer: the programs

The same names, different programs. On Linux you mostly find **GNU** tools (or, on Ubuntu 26.04, `uutils` with the same options), in Alpine **BusyBox**, on macOS **BSD** tools.

| Task | GNU | BusyBox | BSD, macOS | Everywhere |
| --- | --- | --- | --- | --- |
| Change in a file | `sed -i 's/a/b/' f` | the same | `sed -i '' 's/a/b/' f` | `sed ... f > new && mv new f` |
| Calculate with dates | `date -d '+1 day'` | not in this form | `date -v+1d` | seconds: `$(( $(date +%s) + 86400 ))` |
| Seconds back into a date | `date -d "@$s" +%F` | the same | `date -r "$s" +%F` | not in the standard |
| Size of a file | `stat -c %s f` | the same | `stat -f %z f` | `wc -c < f` |
| Digits in patterns | `grep -P '\d'` | no `-P` | no `-P` | `grep -E '[0-9]'` |
| Real path | `realpath`, `readlink -f` | the same | `readlink -f` since macOS 12.3, `realpath` since 13 | `cd -- "$dir" && pwd -P` |
| Fields of `find` | `-printf` | no | no | `-exec ... {} +` |
| Lock | `flock` | `flock` | not there | `mkdir lock` |

- The trick with `date` in the last column ignores summer time. For days, this can be wrong by an hour.
- `mkdir lock` works as a lock because only one can create the directory, and all others get an error. But it has a price: after a `kill -9` or a power failure, it **stays**, and somebody must remove it. A lock of `flock` disappears with its process. So remove the directory in a trap, and take `flock` where it exists.
- One more silent trap with time: a zone that is written wrongly gives no error. `TZ=Europe/Belin date` prints the time in UTC. Check that the file exists: `[ -e /usr/share/zoneinfo/Europe/Berlin ]`.

Look at it in a real Alpine:

```bash title="Example run"
sudo docker run --rm alpine:3.22 sh -c 'date -d "2031-03-14 + 1 day" +%F; date -d 2031-03-14 +%s; echo a1 | grep -P "\d"' 2>&1 | head -n 3
```

```text
date: invalid date '2031-03-14 + 1 day'
1931212800
grep: unrecognized option: P
```

If your script needs a certain program, check at the start, as you know it: `command -v flock > /dev/null || die "needs flock"`. `command -v` belongs to the standard, `which` does not.

### Ask for the feature, not for the system

```bash title="feature.sh"
#!/bin/sh
# today + 1 day, no matter which date is installed
if date -d '1 day' +%F > /dev/null 2>&1; then
  tomorrow() { date -d '1 day' +%F; }
elif date -v+1d +%F > /dev/null 2>&1; then
  tomorrow() { date -v+1d +%F; }
else
  tomorrow() { echo "no date that can calculate" >&2; return 1; }
fi
tomorrow | sed 's/[0-9]/N/g'      # hides the digits, so that your output looks like ours
```

```bash
dash feature.sh; busybox sh feature.sh
```

(`busybox sh` is the small shell of Alpine and of many routers. If the command is missing: `sudo apt install busybox`. The lab needs it, too.)

```text
NNNN-NN-NN
NNNN-NN-NN
```

`case $(uname -s) in Linux) ... ;; Darwin) ... ;; esac` asks for the system (Darwin is macOS). But a Mac can have GNU tools, and a Linux can have BusyBox. Whoever tries the feature itself is always right.

### Check it automatically

```bash
cat > check-me.sh <<'END'
#!/bin/sh
name=$1
if [[ $name == tea ]]; then
  echo "${name^^}"
fi
END
shellcheck -f gcc check-me.sh
```

```text
check-me.sh:3:4: warning: In POSIX sh, [[ ]] is undefined. [SC3010]
check-me.sh:3:13: warning: In POSIX sh, == in place of = is undefined. [SC3014]
check-me.sh:4:9: warning: In POSIX sh, case modification is undefined. [SC3059]
```

ShellCheck reads the first line. With `#!/bin/sh`, it reports each bashism (codes beginning with SC3). Then run your tests with several shells:

```bash
for shell in dash "busybox sh" "bash --posix"; do
  echo "== $shell"; $shell list.sh
done
```

```text
== dash
2 files, the first one is a.csv
- a.csv
- b c.csv
- one more.csv
== busybox sh
2 files, the first one is a.csv
- a.csv
- b c.csv
- one more.csv
== bash --posix
2 files, the first one is a.csv
- a.csv
- b c.csv
- one more.csv
```

All three say the same. This is what you want to see.

(`$shell` without quotes here on purpose: the two words are to be split. `bash --posix` is Bash in its standard mode, similar to what Fedora starts as `sh`. It still accepts most bashisms, so it does not replace the test with dash.)

### When not to try

Portability costs: without arrays, `[[ ]]` and `pipefail`, scripts become longer and more fragile. So the honest question is: **who will run this?** For your own servers with Ubuntu, "portable" is effort without a gain. For an installer that strangers download, it is the point of the whole thing.

Often there is a third way: bring Bash along. `apk add bash` in the container image, `brew install bash` on the Mac. One line instead of a hundred workarounds.

## Worked example

**Problem:** a check whether a container is healthy. It must run in Alpine, with nothing but BusyBox: is the process there, is the disk less than 90 percent full, was the file `heartbeat` touched in the last 2 minutes?

1. **Which shell?** `#!/bin/sh`, because there is no Bash in there.
2. **Age of a file** without `stat` and `date -d`: `find -mmin -2` prints the name if it was changed in the last 2 minutes. BusyBox knows this, too.
3. **Disk:** `df -P` is the standard format with fixed columns, so that `awk` works everywhere.
4. **No arrays:** count the problems and print each one directly.

   ```bash title="healthy.sh"
   #!/bin/sh
   set -u
   problems=0
   bad() { printf 'bad: %s\n' "$1" >&2; problems=$((problems + 1)); }

   dir=${1:-.}
   [ -n "$(find "$dir/heartbeat" -mmin -2 2> /dev/null)" ] || bad "no fresh heartbeat"

   used=$(df -P "$dir" | awk 'NR == 2 { sub("%", "", $5); print $5 }')
   case $used in
     '' | *[!0-9]*) bad "cannot read the disk" ;;
     *) [ "$used" -lt 90 ] || bad "disk is $used percent full" ;;
   esac

   [ "$problems" -eq 0 ] && echo "healthy"
   exit "$((problems > 0))"
   ```

   In the `awk` line, `NR == 2` skips the header of `df`, `sub("%", "", $5)` replaces the `%` in column 5 by nothing, and what is left is a number. `$((problems > 0))` is 1 if it is true, otherwise 0. So the script ends with 1 if there was at least one problem.

5. **Test with three shells, good and bad:**

   ```bash
   mkdir -p app
   for shell in dash "busybox sh" bash; do
     rm -f app/heartbeat; $shell healthy.sh app; echo "$shell: code $?"
     touch app/heartbeat; $shell healthy.sh app; echo "$shell: code $?"
   done
   shellcheck healthy.sh && echo "shellcheck: clean"
   ```

   ```text
   bad: no fresh heartbeat
   dash: code 1
   healthy
   dash: code 0
   bad: no fresh heartbeat
   busybox sh: code 1
   healthy
   busybox sh: code 0
   bad: no fresh heartbeat
   bash: code 1
   healthy
   bash: code 0
   shellcheck: clean
   ```

6. `case` with `*[!0-9]*` is the check for digits in every `sh`: "contains something that is not a digit".

(In this test, only the shell is BusyBox, `find` and `df` are those of Ubuntu. A run in Alpine itself gave the same result.)

## Demo lab

Files are in
[`labs/programming/bash/33-portability`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/33-portability), on your computer `/labs/33-portability` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

The till has a tiny Linux without Bash. On it, there is a directory with backups: `backup-2031-03-14.tar` and so on. Write `~/bash/keep.sh [-n COUNT] DIR`, for **every** `sh`:

1. The newest COUNT backups stay (default 7), and older ones are deleted. The date is in the name.
2. Only names of the form `backup-YYYY-MM-DD.tar` count. Everything else is not touched.
3. For each deleted file, print `deleted NAME` (without the directory), the oldest one first.
4. If there are not enough backups, or none, nothing happens, code 0.
5. Wrong usage: code 2. COUNT must be at least 1. DIR may contain spaces.
6. First line `#!/bin/sh`, and `shellcheck` finds nothing.
7. Check it: `bash /labs/33-portability/check.sh ~/bash/keep.sh`. It runs with dash, BusyBox and Bash. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```bash title="keep.sh"
#!/bin/sh
set -eu
usage() { echo "usage: keep.sh [-n COUNT] DIR" >&2; exit 2; }

count=7
while getopts n: opt; do
  case $opt in
    n) count=$OPTARG ;;
    *) usage ;;
  esac
done
shift $((OPTIND - 1))
[ "$#" -eq 1 ] && [ -d "$1" ] || usage
case $count in
  '' | *[!0-9]* | 0* | ?????*) usage ;;
esac

cd -- "$1"
d='[0-9]'
# shellcheck disable=SC2086
# (the patterns in $d must be expanded)
set -- backup-$d$d$d$d-$d$d-$d$d.tar
[ -e "$1" ] || exit 0

while [ "$#" -gt "$count" ]; do
  rm -- "$1"
  echo "deleted $1"
  shift
done
```

- The `case` refuses four kinds of COUNT: `''` nothing at all, `*[!0-9]*` something that is not a digit in it, `0*` a zero in front (and so also `0` itself), and `?????*` five characters or more, which is too large. Each `?` stands for one character.
- `set -- PATTERN` puts all names into the only list of `sh`, already sorted. With a date in the form year-month-day, "sorted by letters" is "sorted by age".
- `shift` takes the first one away. So the list shrinks until COUNT are left.
- `[ -e "$1" ]` recognises that the pattern has matched nothing.

</details>

## Exercises

**Recall**

1. What is `/bin/sh` on Ubuntu, on Alpine, and on Fedora?
2. What happens with the first line if you start `sh script.sh`?
3. What is a bashism?

**Apply**

4. Rewrite for `sh`: `if [[ $f == *.log && -s $f ]]; then`.
5. Rewrite for `sh`: `for i in {1..10}; do`.
6. Rewrite for `sh`: `read -r first _ <<< "$line"`.

**Troubleshoot**

7. In a Dockerfile, `RUN source ./env && [[ -n $X ]]` fails on a Debian image. Why?
8. `sed -i 's/a/b/' f` on a Mac: "invalid command code f". What is the reason?
9. In the pipeline, a script fails with `sh: 3: Syntax error: redirection unexpected`. What do you look at?

**Design**

10. A script for an Alpine container needs an associative array. What are your options?
11. How do you make sure that a script stays portable?
12. The first line `#!/bin/bash` or `#!/usr/bin/env bash`?

<details>
<summary>Solutions</summary>

1. dash, BusyBox ash, Bash in its `sh` mode.
2. It is ignored, and `sh` runs the file.
3. Something that Bash knows and the standard for `sh` does not.
4. `case $f in *.log) if [ -s "$f" ]; then ...; fi ;; esac`
5. `for i in $(seq 10); do`, or `i=1; while [ "$i" -le 10 ]; do ...; i=$((i + 1)); done`
6. `first=${line%% *}`. Or a here-document: `read -r first _ <<END`, then `$line`, then `END`, each on its own line.
7. `RUN` uses `/bin/sh`, which is dash there. It knows neither `source` nor `[[`. Write `. ./env && [ -n "$X" ]`, or put `SHELL ["/bin/bash", "-c"]` before it.
8. The `-i` of BSD `sed` needs a value, the ending for a backup copy. It took `s/a/b/` for this value, and `f` for the command. Portable: write into a new file and `mv`.
9. At the way the script is started (`sh script`), and at line 3, which probably contains `<<<`. Start it with `bash`, or change the line. (`<( )` would give another message: `"(" unexpected`.)
10. Do this part in `awk`, which has such arrays. Install Bash in the image (`apk add bash`). Or another language.
11. `shellcheck` with `#!/bin/sh`, and the tests with dash and BusyBox in the pipeline, for each change.
12. `env` finds the first Bash in the `PATH`, also on a Mac or on NixOS. `/bin/bash` is fixed, so for scripts with special rights it is one uncertainty less. Both are fine, but be consistent.

</details>

## Break-fix scenario

Time limit: 10 minutes. `broken.sh` is the start script of a container. It was tested on Lena's laptop with `bash broken.sh`.

```bash title="broken.sh"
#!/bin/sh
MODE=${1:-test}
if [ $MODE == "prod" ]; then
  source ./prod.env
fi
LEVEL=${LEVEL:-info}
echo -e "mode:\t$MODE"
echo "level: ${LEVEL^^}"
[[ $MODE != "prod" ]] || echo "careful, this is production"
```

**What Lena reports:** "In the container, it does not even get to the end. And first it says something about an 'unexpected operator'."

<details>
<summary>Solution</summary>

Run it with the shell of the container:

```bash
echo 'LEVEL=warn' > prod.env
dash broken.sh prod
```

```text
broken.sh: 3: [: prod: unexpected operator
-e mode:	prod
broken.sh: 8: Bad substitution
```

`==`, no quotes, `source`, `echo -e`, `^^`, `[[ ]]`: six in eight lines. Notice that the script went on after the first failed test, without the settings of `prod.env`.

```bash title="fixed.sh"
#!/bin/sh
set -eu
mode=${1:-test}
if [ "$mode" = "prod" ]; then
  . ./prod.env
fi
level=${LEVEL:-info}
printf 'mode:\t%s\n' "$mode"
printf 'level: %s\n' "$level" | tr '[:lower:]' '[:upper:]'
if [ "$mode" = "prod" ]; then echo "careful, this is production"; fi
```

```bash
dash fixed.sh prod
busybox sh fixed.sh
```

```text
mode:	prod
LEVEL: WARN
careful, this is production
mode:	test
LEVEL: INFO
```

(The word `LEVEL` is now written in capital letters, too, because `tr` gets the whole line. If this is a problem: `level=$(printf '%s' "$level" | tr ...)` before.)

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is `/bin/sh` on Ubuntu?
- Bash
+ dash
- BusyBox
! Small and fast, without the extras of Bash.

? Which one works in every `sh`?
- `[[ $a == b ]]`
+ `[ "$a" = b ]`
- `(( a == b ))`
! One `=` and quotes.

? `sh script.sh`, and the first line is `#!/usr/bin/env bash`. Who runs it?
+ `sh`
- Bash
- Both
! The first line only counts when the file itself is started.

? Type the portable form of `source ./env`.
= . ./env
! The dot is the original, `source` is the nice name in Bash.

? What does `cmd &> f` do in dash?
- It writes both outputs into `f`
- An error message
+ It starts `cmd` in the background and creates an empty `f`
! Nothing tells you about it. Write `> f 2>&1`.

? Which list does `sh` have?
- Arrays
+ Only the arguments, `"$@"`
- None
! `set -- a b c` fills it.

? Which Bash does macOS bring along?
- 5.3
- 4.4
+ 3.2
! Without `declare -A` and `mapfile`. A new one can be installed.

? Type the command that finds bashisms in a script with `#!/bin/sh`.
= shellcheck
= shellcheck script.sh
! It reads the first line and checks for this language.

? How do you change a text in a file on GNU and on BSD in the same way?
- `sed -i`
+ `sed ... f > new && mv new f`
- It is not possible
! `-i` is no part of the standard, and its forms do not fit together.

? A script runs only on your Ubuntu servers. Which language?
+ Bash
- POSIX sh, to be safe
- Both, with a switch
! Portability without a reason costs clarity.
```

## Common mistakes

- **`#!/bin/sh` out of habit,** and then `[[ ]]` in line 3.
- **Tested only with `bash script.sh`,** which hides the wrong first line.
- **Portable shell, unportable tools:** a clean `sh` script with `grep -P`.
- **`which`** to look for a program. `command -v` is built in and standard.
- **`#!/bin/sh -e`.** `sh script` does not see the `-e`. Write `set -e` into the script.

## In production

- **Dockerfile:** `RUN`, `CMD` as a text and `HEALTHCHECK CMD` use `/bin/sh` of the image. `SHELL ["/bin/bash", "-o", "pipefail", "-c"]` changes this.
- **Pipelines:** GitHub Actions uses Bash for `run`, GitLab takes Bash if the image has it, and otherwise `sh`. So the same step can change its language with the image.
- **Debian packages:** their install scripts run as `sh`. There is a program for them that searches for bashisms, `checkbashisms`.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: packages](/programming/go/13-packages-and-modules/) | One binary per system, compiled on your computer. No shell and no version is needed there |
| [Python: environments](/programming/python/17-environments/) | Here, too, "which version is installed?" is the question, and `requires-python` states the need |

## Oral questions

1. *What is the difference between `sh` and `bash`?* Strong answer: standard and program, dash on Debian, examples of bashisms, first line. ([A family of languages](#a-family-of-languages))
2. *A script works on Fedora and fails on Ubuntu. What do you check?* Strong answer: first line, way of starting, `sh` differs, ShellCheck. ([The first line decides](#the-first-line-decides))
3. *How do you work without arrays?* Strong answer: `set --`, functions, `awk`. ([A list without arrays](#a-list-without-arrays))
4. *What must you think of for macOS?* Strong answer: Bash 3.2, zsh, BSD tools, check for the version. ([Which Bash has what?](#which-bash-has-what))
5. *When do you write portable scripts?* Strong answer: who runs it, costs, bring Bash along. ([When not to try](#when-not-to-try))

## Cheat sheet

| Task | Portable |
| --- | --- |
| Compare | `[ "$a" = "$b" ]` |
| Pattern | `case $x in *.csv) ... ;; esac` |
| Only digits? | `case $n in ''\|*[!0-9]*) no ;; esac` |
| Count | `i=$((i + 1))` |
| List | `set -- a b; for x in "$@"` |
| Both outputs | `> f 2>&1` |
| Tabs | `printf 'a\tb\n'` |
| Load a file | `. ./file` |
| Is there a program? | `command -v x > /dev/null 2>&1` |
| Check | `shellcheck x.sh`, `dash x.sh`, `busybox sh x.sh` |
| Old versions | `docker run --rm -v "$PWD:/w" -w /w bash:3.2 bash x.sh` |

## Primary sources

- [POSIX: Shell Command Language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html)
- [Bash manual: Major Differences From The Bourne Shell](https://www.gnu.org/software/bash/manual/bash.html#Major-Differences-From-The-Bourne-Shell)
- [Ubuntu wiki: Dash as /bin/sh](https://wiki.ubuntu.com/DashAsBinSh)

```next
You now know how the machine works under the cover. From here on, you use it for the big things: many servers, containers, releases.
But first something for yourself. Omar types `cup re`, presses a key, and the rest of the word appears. "Your scripts can do that, too," he says.
/programming/bash/34-own-commands/ | Commands for your team
```
