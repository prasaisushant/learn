---
title: Errors
description: Make a script stop when something breaks, know the holes in set -e, check what matters yourself, and write messages that help at night.
sidebar:
  label: Errors
  order: 18
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 2 hours with the lab.*

```story
At three in the night, the disk of the server was full. `sort` said: "No space left on device." The script heard it, and went on. It copied half a file over the good one. It deleted the old data. At the end, it wrote `done` into the log.
"Every command shouted," says Lena in the morning. "And nobody listened."
"In Bash, nobody listens unless you say so," says Omar. "It is a very polite language. It lets everybody finish talking, and then it does the next thing."
```

```guess
? A script has the lines `cd /srv/old` and `rm -f ./*.log`. The directory does not exist. What happens without any protection?
- The script stops at `cd`
+ `cd` prints an error, and `rm` deletes the logs in the directory from which the script was started
- Nothing at all
! An error is only a message and a number. The next line runs, as if nothing had happened, but in the wrong place.
```

## The basics first

### What Bash does with an error

```bash title="polite.sh"
#!/usr/bin/env bash
echo "1. copy"
cp nothing.txt backup.txt
echo "2. delete the original"
echo "3. done"
```

```bash
./polite.sh
echo "exit code $?"
```

```text
1. copy
cp: cannot stat 'nothing.txt': No such file or directory
2. delete the original
3. done
exit code 0
```

The copy failed, and the script says `done` with exit code 0. For all other programs, this night was a success.

### Three ways to listen

```bash title="listen.sh"
#!/usr/bin/env bash
die() { echo "${0##*/}: $*" >&2; exit 1; }

cp nothing.txt backup.txt || die "copy failed, nothing was deleted"
echo "never printed"
```

```bash
./listen.sh
echo "exit code $?"
```

```text
cp: cannot stat 'nothing.txt': No such file or directory
listen.sh: copy failed, nothing was deleted
exit code 1
```

```cards
question | `command \|\| die "..."` | You ask one command, and say in your words what it means. The best form for everything important
run | `if ! command; then ... fi` | You want to do something else instead, or clean up, or try again
shield | `set -e` at the top | A net below the whole script: stop if a command fails that nobody asked
```

### The net: three switches

```bash title="net.sh"
#!/usr/bin/env bash
set -euo pipefail
echo "1. copy"
cp nothing.txt backup.txt
echo "2. never printed"
```

```bash
./net.sh
echo "exit code $?"
```

```text
1. copy
cp: cannot stat 'nothing.txt': No such file or directory
exit code 1
```

```boxes
title Many scripts begin with this line. Each letter catches something else
row set -euo pipefail
seg -e | stop if a command fails | red
seg -u | an unknown variable is an error | orange
seg -o pipefail | a pipeline fails if any part fails | blue
```

You know `-u` and `pipefail` already. `-e` is new: Bash ends the script at the first command that returns something other than 0. (Its long name is `errexit`, "exit on error".)

:::tip[First visit?]
Three things: `|| die "..."` behind everything important, `set -euo pipefail` at the top, and the knowledge that this net has holes. The list of holes is for the second visit, but read it before you are proud of your net.
:::

## Why this matters

Some people say: "Always write `set -e`, then your script is safe." Others say: "Never use it, it is broken." Both have seen something true.

`set -e` stops at many places where you forgot to look. This is worth a lot. But it also **does not stop** at places where you would swear that it does. Who does not know this trusts a net with holes, and this is more dangerous than no net, because one looks down no more.

## Objectives

After this page you can:

- decide for each command: stop, go on, or do something else
- use `set -euo pipefail`, and name the places where it does nothing
- write `die`, `warn` and messages that say what to do
- show the place of an error with an `ERR` trap
- repeat something that fails only sometimes

## Prerequisites

- [Functions](/programming/bash/09-functions/), [Streams and pipes](/programming/bash/08-streams/)

## Mental model

```mermaid
flowchart TD
  F["A command fails"] --> A{"Did somebody ask?<br/>if, while, and, or, !"}
  A -->|"yes"| Y["You decide.<br/>set -e keeps quiet"]
  A -->|"no"| E{"set -e?"}
  E -->|"no"| N["Next line, as if<br/>nothing had happened"]
  E -->|"yes"| X["The script ends<br/>with this code"]
```

The whole behaviour comes from one thought: `set -e` is only for errors that **nobody asked about**. As soon as a command stands behind an `if`, Bash says: "You are looking yourself." And this is true for everything inside it, too.

## In depth

### The holes in the net

Each block runs in round brackets, so that it cannot end the whole script:

```bash title="holes.sh"
#!/usr/bin/env bash
set -u
work() { false; echo "   work goes on after the error"; }

echo "1. a function behind if:"
( set -e; if work; then echo "   and reports success"; fi )

echo "2. a function before ||:"
( set -e; work || echo "   never printed" )

echo "3. local x=\$(...):"
( set -e; f() { local x=$(false); echo "   goes on"; }; f )

echo "4. inside of \$( ):"
( set -e; x=$(false; echo "goes on"); echo "   $x" )

echo "5. a command as an argument:"
( set -e; echo "   text: $(false)." )

echo "6. < <( ):"
( set -e; mapfile -t a < <(echo one; false); echo "   ${#a[@]} line, no error" )
```

```bash
./holes.sh
```

```text
1. a function behind if:
   work goes on after the error
   and reports success
2. a function before ||:
   work goes on after the error
3. local x=$(...):
   goes on
4. inside of $( ):
   goes on
5. a command as an argument:
   text: .
6. < <( ):
   1 line, no error
```

| Hole | Cure |
| --- | --- |
| 1, 2. Everything inside of `if`, `&&`, `\|\|`, `!`, `while` is "asked" | Inside of functions that matter, write `\|\| return 1` or `\|\| die` behind each important command |
| 3. `local` itself is a command, and it worked | Two lines: `local x`, then `x=$(...)` |
| 4. The child process of `$( )` does not have the switch | `shopt -s inherit_errexit`, for Bash 4.4 and newer |
| 5. Only the outer command counts | First into a variable, then use it |
| 6. Nobody asks a process substitution | Write the result into a file first, and check the command |

```scene
title The same function, called in two ways
c person 0,0.6 "Caller" "the script"
d gear 55,0.6 "deploy" "line 1, 2, 3"
r chart 100,0.6 "Result" "what happens"
step The script calls it alone: deploy. Line 1 fails. Nobody asked, so the net catches it, and the script stops. | c>d "deploy" blue ; d>r "stop at line 1" green | hi r
step Now somebody writes: if deploy. Bash thinks: "You are looking yourself." It takes the net away for everything inside. | c>d "if deploy" orange | hi d
step Line 1 fails, and lines 2 and 3 run anyway. The last line works, so deploy reports success. | d>r "success!" red | hi r
```

Number 1 is the one that hurts. You write a careful function with `set -e`, and test it. A month later, somebody writes `if deploy; then`, and in this moment, all the protection inside of `deploy` is switched off.

### And places where it stops too early

```bash title="early.sh"
#!/usr/bin/env bash
echo "1. counting:"
( set -e; n=0; (( n++ )); echo "   never" ); echo "   code $?"
echo "2. grep without a hit:"
( set -e; n=$(echo tea | grep -c cake); echo "   never" ); echo "   code $?"
echo "3. a question as the last line of a function:"
( set -e; say() { [[ -n ${DEBUG:-} ]] && echo "debug"; }; say; echo "   never" ); echo "   code $?"
echo "4. head leaves early:"
( set -eo pipefail; seq 1000000 | head -n 1; echo "   never" ); echo "   code $?"
```

```bash
./early.sh
```

```text
1. counting:
   code 1
2. grep without a hit:
   code 1
3. a question as the last line of a function:
   code 1
4. head leaves early:
1
   code 141
```

1. `(( n++ ))` returns the old value 0, and 0 means "false". Write `n=$(( n + 1 ))`.
2. `grep` returns 1 for "nothing found". This is no error, but an answer. Write `n=$(grep -c cake file) || true`. This also hides a missing file. More exact: `n=$(grep -c cake file) || (( $? == 1 )) || die "cannot read file"`. 1 is fine, 2 is a real error.
3. `[[ ]] && ...` returns 1 if the question is answered with no. With `if ...; then ...; fi`, the result is 0.
4. `seq` was ended by a signal, because `head` left. 141 is 128 + 13, and 13 is the signal for a broken pipe. Let the last program read everything: `awk 'NR == 1'`.

### So: with or without?

This is what experienced teams do, and what this course does from now on:

1. `set -euo pipefail` at the top. It is a net for what you forgot. If you write several commands into one `$( )`, add `shopt -s inherit_errexit`.
2. **In addition**, `|| die "reason"` behind each command whose failure would do damage. This works everywhere, in every function, with every switch.
3. Never delete, overwrite or publish something without a check directly before it.
4. If a failure is fine, say so: `|| true` with a comment.

If you write scripts without `-e`, also fine, as long as you do 2 and 3 with discipline. Tom did it like this. Look: `|| exit 1` behind `mktemp`, `&& say "ok"` behind `mv`. But behind `printf ... > "$tmp"`, there is nothing. If the disk is full there, an empty board goes on the wall.

### Messages for three in the night

A good message answers four questions: **who** speaks, **what** failed, **with what**, and **what now**:

```bash title="message.sh"
#!/usr/bin/env bash
die() { printf '%s: %s\n' "${0##*/}" "$*" >&2; exit 1; }
warn() { printf '%s: warning: %s\n' "${0##*/}" "$*" >&2; }

config=${1:-/etc/cup/shop.conf}
warn "no branch given, using all"
[[ -r $config ]] ||
  die "cannot read $config. Copy shop.conf.example there, or give a path as the first argument"
```

```bash
./message.sh
echo "exit code $?"
```

```text
message.sh: warning: no branch given, using all
message.sh: cannot read /etc/cup/shop.conf. Copy shop.conf.example there, or give a path as the first argument
exit code 1
```

Compare it with `Error!`. The one who reads it at night is perhaps you.

### Where was it? The `ERR` trap

`trap '...' ERR` runs something each time when `set -e` would stop (and at the same places it stays silent). With it, you print the place:

```bash title="where.sh"
#!/usr/bin/env bash
set -Eeuo pipefail
trap 'echo "error $? in ${BASH_SOURCE[0]##*/}, line $LINENO: $BASH_COMMAND" >&2' ERR

load() {
  echo "loading $1"
  grep -q port "$1"
}
echo "port=80" > a.conf
echo "name=x" > b.conf
load a.conf
load b.conf
echo "never"
```

```bash
./where.sh
echo "exit code $?"
```

```text
loading a.conf
loading b.conf
error 1 in where.sh, line 7: grep -q port "$1"
exit code 1
```

- `$BASH_COMMAND` is the command that is just running, `$LINENO` its line. `${BASH_SOURCE[0]}` is the file in which this line stands, also if it was loaded with `source`. (`$0` would always be the main script.)
- `-E` makes the trap also valid inside of functions, and in child processes such as `$( )`. Without it, the script would end inside of the function without any message. (So a fault in `x=$(...)` may be reported twice: once in the child, and once for the whole line outside.)
- The single quotes are important. The variables must be read when the error happens, not when the trap is set.
- `$1` stands there as it is written in the script, not with its value. If you need the value, `bash -x` shows it.

More about `trap` on the next page.

### Try again

Networks fail for seconds. Then one more try is right. You built this loop as a script of its own in the lab about loops. Here it is a function:

```bash title="again.sh"
#!/usr/bin/env bash
set -euo pipefail

# retry TRIES COMMAND...: waits 1, 2, 4 ... seconds between the tries
retry() {
  local tries=$1 pause=1 i code=0
  shift
  for (( i = 1; i <= tries; i++ )); do
    "$@" && return 0
    code=$?
    if (( i < tries )); then
      echo "try $i of $tries failed (code $code), next in $pause s" >&2
      sleep "$pause"
      pause=$(( pause * 2 ))
    fi
  done
  return "$code"
}

# shaky: fails two times, works from the third call on. It counts its calls in n.txt.
shaky() {
  local n
  n=$(cat n.txt)
  n=$(( n + 1 ))
  echo "$n" > n.txt
  (( n >= 3 ))
}

echo 0 > n.txt
retry 4 shaky && echo "worked at try $(< n.txt)"
retry 2 ls /none || echo "gave up with code $?"
```

```bash
./again.sh
```

```text
try 1 of 4 failed (code 1), next in 1 s
try 2 of 4 failed (code 1), next in 2 s
worked at try 3
ls: cannot access '/none': No such file or directory
try 1 of 2 failed (code 2), next in 1 s
ls: cannot access '/none': No such file or directory
gave up with code 2
```

Only repeat what may get better by waiting, and what may run twice. A wrong password does not become right.

And repeat in **one** place only. If script A tries script B three times, B tries C three times, and C asks a server three times, then the server gets 3 × 3 × 3 = 27 questions, although it is already on its knees. Mostly, the best place is the one directly at the call. All others only hand the error on.

### A time limit

A command that hangs is worse than one that fails. No exit code, no message, only silence:

```bash
timeout 2 sleep 60; echo "code $?"
```

```text
code 124
```

124 means: the time was over. `timeout` works with programs, not with functions. With `-k 5`, it sends a harder signal five seconds later, if the program does not want to go.

### Errors when writing

A full disk does not show when you open a file, but when you write into it. There is a device to practise with, on which each write fails:

```bash title="full.sh"
#!/usr/bin/env bash
set -euo pipefail
report() { echo "tea 5" && echo "cake 3"; }

if report > /dev/full; then echo "saved"; else echo "not saved"; fi
{ report > report.tmp && [[ -s report.tmp ]] && mv report.tmp report.txt; } ||
  { echo "report not written, the old one is unchanged" >&2; exit 1; }
cat report.txt
```

```bash
./full.sh
```

```text
./full.sh: line 3: echo: write error: No space left on device
not saved
tea 5
cake 3
```

The form before the last line is the important one: write into a new file, check it, and only then move it to the good name. If the command fails, the old file is still there. But remember hole number 1: `report` is "asked" here, so `set -e` sleeps inside of it. Connect its commands with `&&`, as we did. Otherwise only the last one counts, and half a report gets the good name. And the `||` behind it is necessary, although we have `set -e`: commands before `&&` are "asked", so without it, a failure would pass silently. This is what the script in the story did not do.

## Worked example

**Problem:** the script of the night. Make it honest.

```bash title="night-old.sh" norun
#!/usr/bin/env bash
cd /srv/cup/data
sort *.csv > /srv/cup/all.csv
rm *.csv
echo "done"
```

1. **Ask of each line: what if it fails?**
   - `cd` fails: `sort` and `rm` work in a wrong directory. **Damage.**
   - `sort` fails in the middle: `all.csv` is half, the old one is gone, and `rm` deletes the sources. **Damage.**
   - No CSV file there: `sort` looks for a file with the name `*.csv`.
2. **Order:** first make the new thing, check it, put it in its place. Delete last. Better: do not delete, but move.
3. **Write it:**

   ```bash title="night.sh"
   #!/usr/bin/env bash
   set -euo pipefail
   shopt -s nullglob inherit_errexit
   die() { printf '%s: %s\n' "${0##*/}" "$*" >&2; exit 1; }

   data=${1:?usage: night.sh DATADIR TARGET}
   target=${2:?usage: night.sh DATADIR TARGET}

   [[ $target == /* ]] || target=$PWD/$target      # before the cd, otherwise it would land in DATADIR
   cd -- "$data" || die "no directory $data"
   [[ $(realpath -- "$(dirname -- "$target")") != "$(pwd -P)" ]] || die "TARGET must not be in $data, nothing changed"
   files=(*.csv)
   (( ${#files[@]} > 0 )) || die "no CSV files in $data, nothing changed"

   sort -- "${files[@]}" > "$target.new" || die "cannot write $target.new, nothing deleted"
   before=$(awk 'END { print NR }' "${files[@]/#/./}")      # counts a last line without an end, too
   after=$(wc -l < "$target.new")
   [[ $before == "$after" ]] || die "$before lines went in, $after came out, nothing deleted"

   mv -- "$target.new" "$target" || die "cannot replace $target, nothing deleted"
   keep=old/$(date +%Y%m%d-%H%M%S)                  # a directory for each night: nothing is overwritten
   mkdir -p old && mkdir "$keep" || die "cannot create $data/$keep, the files are still in $data"
   mv -- "${files[@]}" "$keep/" || die "$target is complete, but some files are still in $data"
   echo "$after lines in $target"
   ```

   (The line with `realpath` compares two directories: that of the target, and the present one. `dirname` gives the directory of a path, and `pwd -P` the present one without links. If the target were in the data directory, the next run would take it for a source, and move it away.)

4. **Test the bad cases first.** They are the reason for the script:

   ```bash
   mkdir -p data empty
   echo "b;2" > data/b.csv; printf 'a;1' > data/a.csv      # one without a line break at the end
   ./night.sh "$PWD/none" "$PWD/all.csv"
   ./night.sh "$PWD/empty" "$PWD/all.csv"
   ./night.sh "$PWD/data" /none/all.csv
   ls data
   ./night.sh "$PWD/data" "$PWD/all.csv"
   cat all.csv; ls data
   ```

   ```text
   ./night.sh: line 10: cd: /home/mira/bash/none: No such file or directory
   night.sh: no directory /home/mira/bash/none
   night.sh: no CSV files in /home/mira/bash/empty, nothing changed
   ./night.sh: line 15: /none/all.csv.new: No such file or directory
   night.sh: cannot write /none/all.csv.new, nothing deleted
   a.csv
   b.csv
   2 lines in /home/mira/bash/all.csv
   a;1
   b;2
   old
   ```

   `${files[@]/#/./}` puts `./` in front of each name, because `awk` would misunderstand a name with a `=` in it.

5. **Each message says what was *not* done.** At three in the night, "nothing deleted" is the most beautiful sentence of all.

## Demo lab

Files are in
[`labs/programming/bash/18-errors`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/18-errors), on your computer `/labs/18-errors` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/publish.sh SOURCE TARGET CHECK...`. It publishes a file, but only if a check command says yes.

1. SOURCE must be a readable file that is not empty. Otherwise: message, exit code 2. The same for fewer than three arguments.
2. Copy SOURCE to `TARGET.new`. If this fails: exit code 3.
3. Run the check command with its arguments, and `TARGET.new` as the last argument. (`CHECK...` may be several words, for example `grep -q port`.)
4. If the check fails, try it again after a second, three tries in total. If it still fails: remove `TARGET.new`, leave TARGET as it was, exit code 4, and a message with the exit code of the check.
5. If it is good: keep the old TARGET as `TARGET.old` (if there is one), and move the new one into its place. Print `published TARGET`.
6. The check command may be a shell script with errors, or it may not exist. The script must handle this, too.
7. Check it: `bash /labs/18-errors/check.sh ~/bash/publish.sh`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```bash title="publish.sh"
#!/usr/bin/env bash
set -euo pipefail

die() {   # die CODE MESSAGE
  local code=$1
  shift
  printf 'publish.sh: %s\n' "$*" >&2
  exit "$code"
}

(( $# >= 3 )) || die 2 "usage: publish.sh SOURCE TARGET CHECK..."
source=$1 target=$2
shift 2
[[ -f $source && -r $source && -s $source ]] || die 2 "$source is missing or empty"

cp -- "$source" "$target.new" || die 3 "cannot write $target.new"

code=1
for try in 1 2 3; do
  if "$@" "$target.new"; then
    code=0
    break
  else
    code=$?
  fi
  if (( try < 3 )); then sleep 1; fi
done

if (( code != 0 )); then
  rm -f -- "$target.new"
  die 4 "check failed with code $code, $target was not changed"
fi

if [[ -e $target ]]; then
  cp -p -- "$target" "$target.old" || die 3 "cannot keep the old version"
fi
mv -- "$target.new" "$target" || die 3 "cannot replace $target"
echo "published $target"
```

The old version is **copied**, not moved. With `mv`, there would be a moment without any TARGET.

`code=$?` stands in the `else` branch. After `fi`, `$?` would already belong to the `if`.

</details>

## Exercises

**Recall**

1. What do the three switches in `set -euo pipefail` do?
2. At which places does `set -e` not stop?
3. Why does `local x=$(command)` hide an error?

**Apply**

4. Write a line that counts the hits of `error` in a file, and works with `set -e` even if there are none.
5. Write a function `need` that ends the script if one of the named programs is missing.
6. A script must delete a directory `$tmp`. Which two checks do you write in front of it?

**Troubleshoot**

7. A script with `set -e` ends without any message. How do you find the place?
8. A script works alone. As `if ./deploy.sh; then`, it works as well. But when the same code is a function, errors are ignored. Why the difference?
9. `set -e; count=0; ((count++))` ends the script. In a colleague's script, `count` begins with 1, and it works. Why?

**Design**

10. A script copies 200 files. File 57 fails. Stop, or go on? Name a case for each.
11. When is `|| true` right, and when is it a lie?
12. A colleague puts `2>/dev/null` behind everything, "because the log is so full". What do you suggest?

<details>
<summary>Solutions</summary>

1. Stop at errors that nobody asked about, unknown variables are an error, a pipeline fails if any part fails.
2. In conditions (`if`, `while`, `&&`, `||`, `!`) and in everything that is called there, in `$( )` without `inherit_errexit`, with `local x=$( )`, with `$( )` as an argument, in `<( )`.
3. The exit code is that of `local`, and `local` worked.
4. `n=$(grep -c error "$file") || true`. (`grep -c` prints 0 even then.)
5. ```bash title="need.sh"
   #!/usr/bin/env bash
   need() {
     local p missing=0
     for p in "$@"; do
       command -v "$p" > /dev/null || { echo "missing program: $p" >&2; missing=1; }
     done
     (( missing == 0 )) || exit 1
   }
   need bash sort teapot cupmaker
   echo "never"
   ```

   ```bash
   ./need.sh
   ```

   ```text
   missing program: teapot
   missing program: cupmaker
   ```

   It names all missing ones at once. Nobody likes to install five things one after the other.
6. That it is not empty, and that it is what you think: `[[ -n $tmp && $tmp == /tmp/report.* ]]`. The form `${tmp:?}` protects against the empty case.
7. An `ERR` trap with `$LINENO`, or `bash -x script`. Suspects: `(( ))`, `grep`, a `[[ ]] &&` at the end of a function.
8. A script is a process of its own with its own `set -e`. The `if` outside does not know what happens in it. A function runs in the same shell, and there the `if` switches off `-e` for everything inside.
9. `((count++))` gives the old value. 0 is "false" and code 1, 1 is "true" and code 0.
10. Stop, if the files belong together, such as the parts of a program. Go on, count, and end with an error code, if they are independent, such as photos of a backup.
11. Right, if the failure is an expected answer, with a comment why. A lie, if it is there because the script "always stopped here".
12. Remove the reason for the messages one by one. Expected ones: `grep -q` instead of `> /dev/null`, `mkdir -p`, `rm -f`. Errors stay in the log. A log that is full of errors is not noise, but a list of work.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.sh DIR` packs a directory, checks the archive, and removes the directory. (The letters of `tar`: `c` creates, `t` lists, `z` packs with gzip, `f` names the file.)

```bash title="broken.sh"
#!/usr/bin/env bash
set -e
pack() {
  local size=$(du -s $1 | cut -f1)
  echo "packing $size KB"
  tar czf $1.tar.gz $1 2>/dev/null
  tar tzf $1.tar.gz | head -1 > /dev/null
  rm -rf $1
}
if pack $1; then
  echo "packed and removed: $1"
fi
```

**What Lena reports:** "The disk was full. It said `packed and removed`. The archive had 0 bytes, and the directory was gone. But we have `set -e`!"

<details>
<summary>Solution</summary>

1. `pack` stands behind `if`. So `set -e` is switched off in the whole function. This is hole number 1.
2. `2>/dev/null` hides the message about the disk.
3. The check looks only at the exit code of `head`, which is always 0. No `pipefail`. And it looks only at the first line.
4. `local size=$(...)` hides errors, too.
5. `rm -rf $1` without quotes and without any check. With an empty `$1`, `tar` fails, and the rest goes on.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
die() { echo "${0##*/}: $*" >&2; exit 1; }

dir=${1:?usage: fixed.sh DIR}
dir=${dir%/}
[[ -d $dir ]] || die "no directory $dir"

tar czf "$dir.tar.gz.new" -- "$dir" || die "cannot pack $dir, nothing removed"
in=$(find "$dir" | wc -l)
out=$(tar tzf "$dir.tar.gz.new" | wc -l) || die "archive is not readable, nothing removed"
[[ $in == "$out" ]] || die "$in entries, but $out in the archive, nothing removed"
mv -- "$dir.tar.gz.new" "$dir.tar.gz" || die "cannot rename the archive, nothing removed"
rm -r -- "$dir"
echo "packed and removed: $dir ($out entries)"
```

```bash
mkdir -p photos; echo x > photos/a.jpg; echo y > "photos/b c.jpg"
./fixed.sh none
./fixed.sh photos/
ls -d photos*
```

```text
fixed.sh: no directory none
packed and removed: photos (3 entries)
photos.tar.gz
```

`tar` can also compare the content itself: `tar dzf archive` shows differences between archive and disk. For important data, take this.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A command fails in a script without any `set`. What happens?
- The script stops
+ The next line runs
- Bash asks what to do
! There is a message and an exit code. Both are easy to miss.

? Type the short option of `set` that stops at errors.
= -e
! Its long name is `errexit`.

? `set -e` is on. `if work; then`. In `work`, the first of three commands fails. What happens?
- The script stops
- `work` stops and returns 1
+ The other two commands run
! Everything that is called in a condition counts as "asked".

? Which form keeps the error of `cmd` visible?
- `local x=$(cmd)`
+ `local x; x=$(cmd)`
- `echo "$(cmd)"`
! With an assignment alone, the exit code of `$( )` counts.

? Which line is dangerous with `set -e`, if `n` is 0?
+ `(( n++ ))`
- `n=$(( n + 1 ))`
- `(( n += 1 ))`
! It gives the old value 0, which means code 1. The other two are fine here.

? What does code 124 from `timeout` mean?
- The program was not found
+ The time was over
- The disk is full
! The exit code of the program itself comes through, if it ends in time.

? What does `-E` in `set -E` do?
+ The `ERR` trap is also valid in functions
- It prints all commands
- Errors are ignored
! Without it, together with `set -e`, an error in a function ends the script without any message.

? What is the best order for replacing a file?
- Delete the old one, write the new one
- Write directly into the old one
+ Write a new file, check it, then move it
! If something fails, the old file is still there.

? `grep -c x file` finds nothing. Type its exit code.
= 1
! This is an answer, not an error. A real error, such as a missing file, is 2.

? Which failure should you repeat?
- Wrong password
- File does not exist
+ The network did not answer
! Waiting must be able to help, and the command must be allowed to run twice.
```

## Common mistakes

- **`command; if [ $? -eq 0 ]`.** Every line in between, even an `echo`, changes `$?`. Write `if command; then`.
- **`cd dir` without a check.** `cd dir || exit 1`, or work with full paths.
- **`set -e` in a file that others load with `source`.** It changes the shell of the other one. In a terminal, the window closes at the next typing mistake.
- **`die` inside of `$( )` or a pipe.** It ends only the child process.

## In production

- **CI systems** such as GitHub Actions start each step with `bash -e`, and with `pipefail` only if you write `shell: bash`. Set the switches yourself, then it does not matter where the script runs.
- **`#!/bin/bash -e`** in the first line does not work if somebody starts the script with `bash script.sh`. Use a line with `set`.
- **Alarms** look at the exit code. A script that hides errors is the most expensive kind of silence.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: errors](/programming/python/10-errors/) | The opposite: an error stops everything, unless you catch it |
| [Go: errors](/programming/go/11-errors/) | Each function returns its error as a value, and `if err != nil` is the `\|\| die` of Go |
| [Rust: errors](/programming/rust/15-errors/) | An error that nobody looks at gives a warning before the program runs |

## Oral questions

1. *What does `set -euo pipefail` do, and where are its limits?* Strong answer: three switches, "asked" commands, at least three holes. ([The holes](#the-holes-in-the-net))
2. *Would you use `set -e`?* Strong answer: yes as a net, together with explicit checks for everything that does damage. ([With or without?](#so-with-or-without))
3. *What makes a good error message?* Strong answer: who, what, with what, what now, what was not done. ([Messages](#messages-for-three-in-the-night))
4. *How do you find the line in which a long script died?* Strong answer: `ERR` trap, `-E`, `LINENO`, `bash -x`. ([The ERR trap](#where-was-it-the-err-trap))
5. *How do you replace a file so that nobody ever sees half of it?* Strong answer: new file, check, `mv` in the same file system. ([Errors when writing](#errors-when-writing))

## Cheat sheet

| Task | How |
| --- | --- |
| Net | `set -euo pipefail; shopt -s inherit_errexit` |
| Stop with a reason | `cmd \|\| die "what, with what, what now"` |
| Failure is fine | `cmd \|\| true   # why` |
| Keep the code | `if cmd; then ...; else code=$?; fi` |
| Show the place | `set -E; trap 'echo "line $LINENO: $BASH_COMMAND" >&2' ERR` |
| Time limit | `timeout 30 cmd` (124 = too late) |
| Program there? | `command -v jq > /dev/null \|\| die "jq is missing"` |
| Replace safely | `{ cmd > f.new && mv f.new f; } \|\| die "f not written, the old one is unchanged"` |
| Practise a full disk | `cmd > /dev/full` |

## Primary sources

- [Bash manual: The Set Builtin](https://www.gnu.org/software/bash/manual/bash.html#The-Set-Builtin)
- [BashFAQ 105: why does set -e not do what I expect?](https://mywiki.wooledge.org/BashFAQ/105)
- `help trap`, `man timeout`

```next
The script stops now when something breaks. It is honest.
But where it stops, it leaves everything lying around: half files, locks, a temporary directory with 4 gigabytes. And what if it is not an error at all, but Mira, who presses Ctrl+C?
/programming/bash/19-clean-up-and-signals/ | Cleaning up and signals
```
