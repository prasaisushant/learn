---
title: Structure and style
description: Divide scripts into functions and files, share code in a library, find it from everywhere, and let tools take care of the form.
sidebar:
  label: Structure and style
  order: 24
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3, ShellCheck 0.11 and shfmt 3.12. Time: about 90 minutes with the lab.*

```story
Three scripts, three functions with the name `die`. The first one prints to the wrong channel. The second one forgets the exit code. The third one is right, but nobody knows this.
Lena repairs the first two by copying the third one into them. "Now they are the same," she says.
"Today," says Omar. "In a month, you improve one of them. Which one?"
Tom had an answer for this problem, too: he put everything into one single file, 34 lines, and wrote at the top: *Do not ask.*
```

```guess
? A script begins with `source lib.sh`. You start it from another directory. What happens?
- It finds `lib.sh` next to the script
+ `lib.sh: No such file or directory`, or it loads a wrong one
- Bash searches the whole disk
! A name without a directory is searched in `PATH`, and then in the directory where **you** stand, not where the script is. A script must find out by itself where it lives.
```

## The basics first

### A script has a face

People know where to look, if all your scripts have the same order:

```bash title="template.sh"
#!/usr/bin/env bash
#
# template.sh: one sentence that says what it is for.
# Needs: awk, jq

set -euo pipefail
shopt -s inherit_errexit nullglob

# ---- settings ----
readonly PROG=${0##*/}
readonly MAX_AGE=30        # days

# ---- helpers ----
log() { printf '%s: %s\n' "$PROG" "$*" >&2; }
die() { log "$*"; exit 1; }

usage() {
  cat <<END
Usage: $PROG [-h] DIR
END
}

# ---- the work ----

# count_old DIR: prints the number of files older than MAX_AGE days
count_old() {
  local dir=$1
  find "$dir" -type f -mtime "+$MAX_AGE" -printf . | wc -c
}

main() {
  if [[ ${1:-} == -h ]]; then usage; exit 0; fi
  (( $# == 1 )) || { usage >&2; exit 2; }
  [[ -d $1 ]] || die "no such directory: $1"
  local n
  n=$(count_old "$1")          # a line of its own, so that an error stops the script
  echo "$n old files"
}

{
  main "$@"
  exit
}
```

```bash
touch -d '40 days ago' ancient.txt
./template.sh .
```

```text
1 old files
```

```tree
title Read it from the bottom to the top
list { main "$@"; exit } | the last block. Everything begins here
  question main | reads the arguments, checks, calls the others. A table of contents
    gear count_old | does one thing, and knows nothing about options
    bell log, die, usage | small helpers
  lock settings | what one may want to change
  shield set, shopt | the switches
```

**Why `main`?** Bash reads a script piece by piece, while it runs. If somebody changes the file at this moment (an update, for example), Bash goes on reading in the middle of the new text. With the last block of this template, everything has been read before the work begins, and Bash never looks into the file again.

**Why the `exit` behind it?** Without it, Bash comes back from `main` and wants to read the next line. If the file has become longer in the meantime, there **is** a next line, and Bash runs it.

**Why the curly brackets?** Bash reads a block up to its closing bracket before it starts anything in it. So when `main` begins, the `exit` has been read, too. (You will also see `main "$@"; exit` on one line. It has the same effect. But `shfmt`, which you meet below, cuts it into two lines, and then the protection is gone.) `exit` without a number keeps the code of `main`.

### Three rules for functions

1. **One thing.** If you need "and" to describe it, make two.
2. **In through arguments, out through the standard output or the exit code.** Not through global variables, if possible.
3. **Everything inside is `local`.**

:::tip[First visit?]
Copy the template, and use it for each script with more than 20 lines. Let `shfmt` and ShellCheck do the rest. You need the part about libraries as soon as you copy a function for the second time.
:::

## Why this matters

A script is written once and read a hundred times, mostly by somebody in a hurry. The question is never "does Bash understand it?", but "does the colleague understand it, at night, on the phone?".

And style is not a matter of taste that a team must discuss each week. Let a tool decide, once. Then talk about the content.

## Objectives

After this page you can:

- give scripts a clear order with `main` and functions
- put shared functions into a library, and load it safely
- find the place of a script, also behind a symbolic link
- format with `shfmt`, and use ShellCheck for several files
- recognize when a script has become too large

## Prerequisites

- [Functions](/programming/bash/09-functions/), [Testing](/programming/bash/23-testing/)

## Mental model

```mermaid
flowchart TD
  B["bin/cup<br/>the door: options, choice"] --> C1["lib/cmd-price.sh"]
  B --> C2["lib/cmd-slug.sh"]
  B --> L["lib/common.sh<br/>log, die, need"]
  C1 -.->|"uses"| L
  C2 -.->|"uses"| L
  T["test/"] -.->|"loads single files"| C1
```

The arrows go in one direction only. The library knows nothing about the commands, and the commands know nothing about each other. So you can change one part, and hold only this one in your head.

## In depth

### Find your own place

A tool with several files gets a small directory: `bin` for what people start, `lib` for what the scripts share.

```tree
title The files of the tool
box tool | the directory of the tool
  folder bin | commands
    file where | a script that must find common.sh
  folder lib | shared functions
    file common.sh | log and die
```

```bash
mkdir -p tool/bin tool/lib
```

```bash title="tool/bin/where"
#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$(realpath -- "${BASH_SOURCE[0]}")")" && pwd)
source "$here/../lib/common.sh"
log "I live in ${here#"$PWD"/}"
```

```bash title="tool/lib/common.sh"
# common.sh: helpers for all scripts of this tool. Only for source.
log() { printf '%s: %s\n' "${0##*/}" "$*" >&2; }
die() { log "$*"; exit 1; }
```

```bash
ln -s tool/bin/where w
./w
( cd / && ~/bash/w )
```

```text
w: I live in tool/bin
w: I live in /home/mira/bash/tool/bin
```

(The round brackets keep the `cd` in a copy of the shell. Your terminal stays in `~/bash`.)

Take the long line apart, from the inside to the outside:

| Piece | Gives |
| --- | --- |
| `${BASH_SOURCE[0]}` | The name of this file, as it was called. It also works in a file that was loaded with `source`, where `$0` would be the caller |
| `realpath` | The real path, without symbolic links. So a link from `/usr/local/bin` works |
| `dirname` | The directory of it |
| `cd ... && pwd` | A clean, full path. The `cd` happens in `$( )`, so your own directory does not change |

### A library that behaves

A file for `source` runs in the shell of somebody else. It must be a polite guest:

- **It defines functions, and does nothing else.** No output, no `cd`, no `set -e`.
- **No line `#!`** is necessary, but a comment that says how to use it. For ShellCheck: `# shellcheck shell=bash` as the first line.
- **Names with a prefix**, if it is large: `cup_log` instead of `log`. In Bash, there is only one room for all functions. The last definition wins, silently. Names such as `test` and `install` are already taken by commands.
- **Loading it twice does no harm.** If it has `readonly` variables, it would: the second time is an error. A guard at the top:

```bash title="guard.sh"
# shellcheck shell=bash
[[ -n ${_GUARD_SH:-} ]] && return 0
readonly _GUARD_SH=1
echo "loaded"
```

```bash
source ./guard.sh; source ./guard.sh
```

```text
loaded
```

`return` outside of a function is allowed in a file that was loaded with `source`: it stops reading the file.

**Library or copy?** A library makes a script depend on a second file. A single file can be copied to a server and works. For five scripts of a team in one repository: library. For one script that must run alone everywhere: put the ten lines of helpers into it. Some tools glue both together when they build a release: first the line `#!/usr/bin/env bash`, then the libraries, then the main part without its `source` lines. (In this order, because `#!` works only in the first line of the file.)

### Names

| Thing | Form | Example |
| --- | --- | --- |
| Local and normal variables | small letters | `file`, `old_count` |
| Constants, environment | capital letters | `MAX_AGE`, `CUP_URL` |
| Functions | verb and thing | `read_branch`, `is_open` |
| Questions | `is_`, `has_` | `if is_open harbour; then` |
| Files | with `.sh` for libraries; commands may have no ending | `common.sh`, `cup` |

Never use capital letters for your own normal variables. `PATH`, `USER`, `HOME`, `SECONDS`, `LINES` and many others already mean something. A script with `PATH=/srv/data` finds no `ls` any more.

A command without `.sh` in its name can be written new in Python one day, and nobody who calls it must change anything.

### Comments

```bash title="comments.sh" norun
# bad: says what one can see
i=$(( i + 1 ))   # add one to i

# good: says why
sleep 2   # the till needs up to 1.5 s to release the file, see ticket 418

# good: the contract of a function
# read_price DRINK: prints the price in cents. Returns 1 if it is unknown.
```

Code says **what**. Comments say **why**, and what one must not do. Tom's comment "Do not ask" is the opposite of a comment: he knew that there was a question.

### Form: let `shfmt` do it

```bash title="ugly.sh"
#!/usr/bin/env bash
greet () {
        if [ -n "$1" ] ; then echo "hello $1" ; fi
case $1 in Omar) echo "coffee?";; *)
echo "tea?";; esac
}
greet "$@"   |   cat
```

Install it once with `sudo apt install shfmt`. Then ask it what it would change:

```bash
shfmt -i 2 -ci -d ugly.sh | tail -n +4
```

```text
@@ -1,7 +1,9 @@
 #!/usr/bin/env bash
-greet () {
-        if [ -n "$1" ] ; then echo "hello $1" ; fi
-case $1 in Omar) echo "coffee?";; *)
-echo "tea?";; esac
+greet() {
+  if [ -n "$1" ]; then echo "hello $1"; fi
+  case $1 in Omar) echo "coffee?" ;; *)
+    echo "tea?"
+    ;;
+  esac
 }
-greet "$@"   |   cat
+greet "$@" | cat
```

- `-d` shows the difference, `-w` changes the file. `-i 2` means two spaces per level, `-ci` indents the branches of `case`.
- In a pipeline, `shfmt -d .` fails if something is not in form. Nobody has to talk about spaces in a review any more. (The scripts of this course are written a little tighter, to save lines. So `shfmt -d` finds something in them, too. Run `shfmt -w` once over your copy of the template.)
- Put the settings into a file `.editorconfig`, then everybody has the same, and also the editor knows them:

```ini title=".editorconfig" norun
[*.sh]
indent_style = space
indent_size = 2
switch_case_indent = true

[[shell]]
indent_style = space
indent_size = 2
switch_case_indent = true
```

(Editors understand the first part, `[*.sh]`. The second part, `[[shell]]`, is understood only by `shfmt`: all shell scripts, also commands without the ending `.sh`.)

### ShellCheck for several files

ShellCheck does not follow `source` by itself. Tell it where the file is:

```bash title="tool/bin/hello"
#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$(realpath -- "${BASH_SOURCE[0]}")")" && pwd)
# shellcheck source=../lib/common.sh
source "$here/../lib/common.sh"
log "hello"
```

```bash
shellcheck -x -P SCRIPTDIR tool/bin/hello && echo "clean"
```

```text
clean
```

`-x` allows it to follow, and `-P SCRIPTDIR` says that paths begin at the directory of the script. Both can stand in a file `.shellcheckrc` in your repository: `external-sources=true` and `source-path=SCRIPTDIR`.

### Long lines

```bash title="long.sh" norun
# one option per line, in an array: room for comments, and nothing is forgotten
args=(
  --archive
  --delete              # the copy must not keep removed files
  --exclude '*.tmp'
)
rsync "${args[@]}" "$from/" "$to/"

# pipelines: the | at the end of the line. No backslash is needed
grep -v '^#' "$file" |
  sort -u |
  head -n 5
```

A backslash at the end of a line works as well, but a single invisible space behind it breaks it.

### When is it too large?

Signs that Bash is no longer the right tool:

- more than about 300 lines, or more than two levels of `if` and loops in most functions
- data that are nested, or arrays of arrays with tricks in the keys
- calculating with decimals or dates at several places
- you need `eval`
- half of the lines are protection against special cases of Bash

Then keep the outside (name, options, exit codes, tests), and write the inside in Python or Go. If you have tests like in the last page, you even know when you are done.

## Worked example

**Problem:** the script from the story, with everything in one line of thought:

```bash title="before.sh"
#!/bin/bash
DIR=$1
cd $DIR
for f in *.csv; do
if [ -s $f ]; then
n=$(wc -l < $f)
if [ $n -gt 2 ]; then
echo "$f: $n" ; T=$((T+n))
else echo "$f is small" ; fi ; fi ; done
echo total $T
```

1. **Tests first.** Two directories with small files, save the output (golden master).
2. **ShellCheck and `shfmt`.** ShellCheck shows every missing quote. (`shellcheck -f diff before.sh | patch before.sh` even puts many of them in. `patch` reads a list of differences and changes the file. So make a copy first.) `shfmt` repairs the form. Neither needs any thinking.
3. **Look for the sentences.** "For each file: skip empty ones, count the lines, small or not." The question "how many lines?" is one function, "what to say about a file?" is another.
4. **Turn `if` pyramids around.** Say goodbye early: `[[ -s $f ]] || continue`. The normal case then stands at the left margin.

   ```bash title="after.sh"
   #!/usr/bin/env bash
   # after.sh DIR: lines per CSV file, and the total of all files that are not small
   set -euo pipefail
   shopt -s nullglob

   readonly SMALL=2

   count_lines() { wc -l < "$1"; }

   main() {
     local dir=${1:?usage: after.sh DIR}
     local f n total=0
     [[ -d $dir ]] || { echo "after.sh: no such directory: $dir" >&2; exit 1; }
     for f in "$dir"/*.csv; do
       [[ -s $f ]] || continue
       n=$(count_lines "$f")
       if (( n <= SMALL )); then
         echo "${f##*/} is small"
         continue
       fi
       echo "${f##*/}: $n"
       total=$(( total + n ))
     done
     echo "total $total"
   }

   {
     main "$@"
     exit
   }
   ```

   ```bash
   mkdir -p t; seq 5 > t/a.csv; seq 2 > "t/b b.csv"; : > t/c.csv
   ./after.sh t
   ```

   ```text
   a.csv: 5
   b b.csv is small
   total 5
   ```

5. **Compare with the old one.** The same directory, the old script:

   ```bash
   bash before.sh t
   ```

   ```text
   a.csv: 5
   before.sh: line 5: [: b: binary operator expected
   total 5
   ```

   For names without a space, both print the same, with one exception: if no file is large enough, the old one prints `total` with nothing behind it, and the new one `total 0`. Rebuilding without changing the behaviour is called **refactoring**. But for `b b.csv`, the new script behaves **differently**: the quotes from step 2 have repaired a fault. This is good, and it is not refactoring. Say it openly, and make two commits: first the repair, then the rebuilding. Never mix either of them with a new feature.

### When you read the script of somebody else

Someday, a colleague asks: "Can you look at my script?" This is called a **review**. ShellCheck and `shfmt` have already spoken about quotes and form, so you look for what they cannot see:

| Sort | Examples | Say it like this |
| --- | --- | --- |
| **Must change** | Data can be lost, foreign text can become a command, a wrong result looks like a good one | "If `$dir` is empty, line 12 deletes `/*`. `${dir:?}` would stop it." |
| **Suggestion** | A better name, a shorter way, a missing comment | "Suggestion: `old_files` instead of `x`." |

Keep the two sorts apart, and write the word in front. Otherwise, ten remarks about names hide the one about the lost data. Name the risk and a proposal, and speak about the code, never about the person.

## Demo lab

Files are in
[`labs/programming/bash/24-structure`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/24-structure), on your computer `/labs/24-structure` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Build a small tool out of several files, in the directory `~/bash/cup`:

```text title="Example run"
cup/
  bin/cup            the command
  lib/common.sh      log, die
  lib/cmd-price.sh   cmd_price
  lib/cmd-slug.sh    cmd_slug
```

1. `cup price N` prints N times 320. Everything that is not a number: a message on the error channel, code 1, and nothing on the standard output.
2. `cup slug TEXT` makes small letters, and one minus out of each group of other characters, none at the beginning and end: `Flat White (large)` becomes `flat-white-large`.
3. `bin/cup` loads `lib/cmd-NAME.sh` for the command NAME, and calls `cmd_NAME`. A new command is only a new file. Check the name before: only small letters.
4. `cup --help` lists all commands, by looking into `lib`. Unknown command: code 2.
5. It must work from every directory, and through a symbolic link.
6. The files in `lib` only define functions. `die` exists only once. ShellCheck finds nothing.
7. Check it: `bash /labs/24-structure/check.sh ~/bash/cup`. Expected: `11 of 11 correct`.

<details>
<summary>Solution</summary>

```bash title="cup/bin/cup"
#!/usr/bin/env bash
# cup COMMAND [ARGUMENTS]: small helpers for the café
set -euo pipefail
shopt -s inherit_errexit nullglob

lib=$(cd -- "$(dirname -- "$(realpath -- "${BASH_SOURCE[0]}")")/../lib" && pwd)
# shellcheck source=../lib/common.sh
source "$lib/common.sh"

usage() {
  local f name
  echo "Usage: cup COMMAND [ARGUMENTS]"
  echo "Commands:"
  for f in "$lib"/cmd-*.sh; do
    name=${f##*/cmd-}
    echo "  ${name%.sh}"
  done
}

main() {
  local name=${1:-}
  case $name in
    -h | --help) usage; exit 0 ;;
    "") usage >&2; exit 2 ;;
  esac
  shift
  if [[ ! $name =~ ^[a-z]+$ || ! -f $lib/cmd-$name.sh ]]; then
    log "unknown command: $name. Try 'cup --help'"
    exit 2
  fi
  # shellcheck source=/dev/null
  source "$lib/cmd-$name.sh"
  "cmd_$name" "$@"
}

{
  main "$@"
  exit
}
```

```bash title="cup/lib/common.sh"
# shellcheck shell=bash
# Helpers for all commands of cup. Only for source.
log() { printf 'cup: %s\n' "$*" >&2; }
die() {
  log "$*"
  exit 1
}
```

```bash title="cup/lib/cmd-price.sh"
# shellcheck shell=bash
# cmd_price N: price of N cups
cmd_price() {
  local n=${1:-}
  [[ $n =~ ^[0-9]{1,6}$ ]] || die "price needs a number, not '$n'"
  echo "$(( 10#$n * 320 ))"
}
```

```bash title="cup/lib/cmd-slug.sh"
# shellcheck shell=bash
# cmd_slug TEXT: a form of TEXT that is good for file names
cmd_slug() {
  local s=${1:-}
  shopt -s extglob
  s=${s,,}
  s=${s//+([!a-z0-9])/-}
  s=${s#-}
  s=${s%-}
  echo "$s"
}
```

`# shellcheck source=/dev/null` says: "do not look for this file, its name is known only while running".

</details>

## Exercises

**Recall**

1. Why is the last block with `main "$@"` and `exit` more than decoration?
2. What must a file for `source` not do?
3. Why should your own variables have small letters?

**Apply**

4. Write the line that finds the directory of a script, from memory, and explain each part.
5. Turn this around so that it needs no `else`: `if [[ -f $f ]]; then if [[ -s $f ]]; then work "$f"; fi; else die "no $f"; fi`
6. Write a check for a pipeline: all scripts are in form, and ShellCheck is silent.

**Troubleshoot**

7. After `source lib.sh`, the terminal closes at the first typing mistake. What stands in `lib.sh`?
8. A script uses `USER=$1`. What could go wrong?
9. A function `test()` in a library breaks scripts that have never called it. Why?

**Design**

10. Ten scripts use `lib.sh`. You want to change the behaviour of `die`. How do you do this without a bad night?
11. A colleague wants 100 percent comments, one per line. What do you suggest?
12. Which three rules would you write down for your team? Only three.

<details>
<summary>Solutions</summary>

1. Bash reads the file while running. With `main "$@"` and `exit` in one block at the end, everything was read before the work begins, and nothing is read afterwards, so a change of the file does not disturb. And functions can be used in any order.
2. Print, change the directory, set options such as `set -e`, call `exit` while loading.
3. Many names in capital letters belong to the shell or the system, `PATH` above all.
4. `here=$(cd -- "$(dirname -- "$(realpath -- "${BASH_SOURCE[0]}")")" && pwd)`. The name of the file, its real path, its directory, clean.
5. As the first lines of a function `handle FILE`:

   ```bash title="early.sh" norun
   [[ -f $f ]] || die "no $f"
   [[ -s $f ]] || return 0        # in a loop, outside of a function: continue
   work "$f"
   ```

6. `shfmt -d -i 2 -ci . && shfmt -f . | xargs -d '\n' shellcheck -x -P SCRIPTDIR`. `shfmt -f .` lists all shell scripts below this directory. It also finds commands without an ending, such as `bin/cup`, by their first line. (A search for `*.sh` would miss them.) `-x` follows `source`, and `-P SCRIPTDIR` searches the libraries from the directory of the script.
7. `set -e`. It is valid for the shell that loaded the file, here the terminal.
8. `USER` is the name of the logged-in user, and child processes read it. `git`, `ssh` and others may behave differently.
9. Functions win over built-in commands. So everybody who loads the library and writes `test -f x` now calls your function, not the built-in `test`. (`[ -f x ]` still works. Its name is `[`, not `test`.)
10. Tests for all ten first. Or a new function next to the old one, and move the scripts one after the other. Look at who relies on the exit code.
11. A comment only where the "why" is not visible. Better names instead of comments. One sentence above each function and at the top of each file.
12. For example: quotes around every variable; ShellCheck is silent before anything is merged; nothing is deleted without a check directly before it.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` should print a greeting with a helper from a library next to it.

```bash title="broken.sh"
#!/usr/bin/env bash
source helpers.sh
PATH=$1
NAME=${PATH##*/}
say "file $NAME"
ls -l $PATH
```

```bash title="helpers.sh"
set -e
cd /tmp
say() { echo "[$(date +%H)h] $1"; }
```

**What Lena reports:** "From my home directory, it says that `helpers.sh` does not exist. From its own directory, it says `date: command not found` or `ls: command not found`. And a relative path never works."

<details>
<summary>Solution</summary>

1. `source helpers.sh` searches where you stand. Find the place of the script first.
2. `PATH` is the list of directories for commands. After the assignment, Bash finds no program any more. Small letters.
3. The library does `cd /tmp`, so relative paths from the caller lead nowhere. And it switches on `set -e` for everybody.
4. Missing quotes.

```bash title="lib-helpers.sh"
# shellcheck shell=bash
# say TEXT: prints TEXT with a sign in front. Only for source.
say() { echo "[cup] $1"; }
```

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$(realpath -- "${BASH_SOURCE[0]}")")" && pwd)
# shellcheck source=lib-helpers.sh
source "$here/lib-helpers.sh"

file=${1:?usage: fixed.sh FILE}
say "file ${file##*/}"
wc -l < "$file"
```

```bash
seq 3 > "/tmp/my list"; ( cd /tmp && ~/bash/fixed.sh "my list" )
```

```text
[cup] file my list
3
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Where does Bash look for `source lib.sh`?
- Next to the script
+ In `PATH`, then in the current directory
- In `/usr/lib`
! So a script must find out its own directory.

? Which variable has the name of the file, also inside a loaded file?
- `$0`
+ `${BASH_SOURCE[0]}`
- `$PWD`
! `$0` is the program that was started first.

? Why `realpath` in the line that finds the directory?
+ Because of symbolic links
- Because of spaces
- To check the rights
! Otherwise, you get the directory of the link.

? What may a library do when it is loaded?
- Print its version
- Change to its directory
+ Define functions
! Everything else surprises the one who loads it.

? Type the option of `shfmt` that changes the file.
= -w
! `-d` only shows the difference.

? What should a comment say?
- What the command does
+ Why it is there
- Who wrote it
! The command itself says what. Git knows who.

? You name a variable `PATH`. What happens?
+ Commands are not found any more
- Nothing
- Bash refuses it
! It is the list of directories for commands.

? What does a last block with `main "$@"` and `exit` protect against?
- Wrong arguments
+ A change of the file while it is running
- Being loaded with `source`
! Everything has been read before the work starts, and `exit` stops Bash from reading on afterwards.

? Two files define a function `log`. Which one counts?
- The first
+ The one that was loaded last
- Bash reports an error
! Silently. This is why large libraries use a prefix.

? What does refactoring mean?
- Adding functions
- Making it faster
+ Changing the structure, not the behaviour
! With tests, you can prove it.
```

## Common mistakes

- **A script that changes its own `$0`-directory:** `cd "$(dirname "$0")"` at the beginning makes all relative paths of the user wrong.
- **`function name {`** and `name() {` mixed. Choose one. `name() {` also works in `sh`.
- **Global variables as messages** between functions, over three files. Nobody finds out who set them.
- **Too early a library.** For two scripts with five common lines, a copy is fine.

## In production

- **Google and GitLab** have published their shell style guides. Take one, and note only your exceptions.
- **`pre-commit`** is a tool that runs `shfmt` and ShellCheck before each commit. The faults never even reach the pipeline. Behind it is a simple idea of Git: if there is an executable file `.git/hooks/pre-commit`, Git runs it before each commit, and an exit code other than 0 refuses the commit. (`git diff --cached --name-only --diff-filter=ACM -z -- '*.sh'` lists the scripts that are in this commit.) Such a file exists only on your computer, and `git commit --no-verify` skips it. So the pipeline must check as well.
- **A `README`** with three things: what it is for, how to start it, how to test it. For each repository, also for the small one.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: modules](/programming/python/11-modules-and-packages/) and [style](/programming/python/20-style-and-checks/) | Each file has a room of its own for names. The same `__main__` trick |
| [Go: packages](/programming/go/13-packages-and-modules/) | `gofmt` has only one form, and nobody argues |
| [Rust: modules](/programming/rust/23-modules/) | What is not marked `pub` cannot be used from outside |

## Oral questions

1. *How is a good script built?* Strong answer: head, switches, settings, helpers, functions, `main "$@"`, and why. ([A script has a face](#a-script-has-a-face))
2. *How does a script find its library?* Strong answer: the line with `BASH_SOURCE` and `realpath`, why not `source lib.sh`. ([Find your own place](#find-your-own-place))
3. *Library or copy?* Strong answer: dependency against sameness, one repository, single file for servers. ([A library that behaves](#a-library-that-behaves))
4. *How do you bring a team to one style?* Strong answer: tools decide, in the pipeline, exceptions with a reason. ([Form](#form-let-shfmt-do-it))
5. *When do you leave Bash?* Strong answer: size, nested data, `eval`, special cases; keep the outside and the tests. ([When is it too large?](#when-is-it-too-large))

## Cheat sheet

| Task | How |
| --- | --- |
| Own directory | `here=$(cd -- "$(dirname -- "$(realpath -- "${BASH_SOURCE[0]}")")" && pwd)` |
| Load | `source "$here/../lib/common.sh"` |
| Only once | `[[ -n ${_X_SH:-} ]] && return 0; readonly _X_SH=1` |
| Start | `{`, `main "$@"`, `exit`, `}` as the last four lines |
| Early goodbye | `[[ -s $f ]] \|\| continue` |
| Form | `shfmt -i 2 -ci -w file` |
| Check with libraries | `shellcheck -x -P SCRIPTDIR bin/tool` |
| Exception | `# shellcheck disable=SC2086  # reason` |

## Primary sources

- [Google Shell Style Guide](https://google.github.io/styleguide/shellguide.html)
- [shfmt](https://github.com/mvdan/sh)
- [ShellCheck: directives](https://www.shellcheck.net/wiki/Directive)

```next
One `die`, one place, one form. Lena is content, and she puts the script into the clock of the server, so that it runs each night at two.
On the next morning, there is no report. By hand, it works. At night, nothing. Not even a message. What is different in the dark?
/programming/bash/25-unattended/ | Scripts that run alone
```
