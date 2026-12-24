---
title: Debugging
description: Find faults with a method instead of staring. Trace a script with set -x, print a call stack, halve the problem, and let ShellCheck find the rest.
sidebar:
  label: Debugging
  order: 22
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3 and ShellCheck 0.11. Time: about 90 minutes with the lab.*

```story
52 chai lattes were sold. The script says 40.
Lena has been reading the same twenty lines for half an hour. "It is right," she says. "Every line is right."
"No," says Omar. "You read what you wanted to write. Stop reading. Make it *talk*."
He types two characters more into the command line, and the script begins to tell its whole life.
```

```guess
? You have a script of 200 lines, and somewhere a value becomes wrong. You check the value in the middle, at line 100. How many such checks do you need at most until you know the line?
- About 100
- About 20
+ About 8
! Each check cuts the rest in half: 200, 100, 50, 25, 13, 7, 4, 2, 1. Halving beats reading, always.
```

## The basics first

### Four steps, always the same

```cards
run | 1. Make it happen again | One command that shows the fault each time. Without it, you will never know whether you repaired it
box | 2. Make it small | Fewer data, fewer lines. Often the fault is obvious then
question | 3. Ask where it is still right | Look at a value in the middle. Good? Then the fault is behind it. Halve again
yes | 4. Repair, and keep the command | The command from step 1 becomes a test. The fault cannot come back unnoticed
```

Most people begin with step 4: they change something and look. Sometimes it works. Then nobody knows why, and this is not a repair.

### Let the script talk: `bash -x`

Here is Lena's script, and the data:

```bash title="count.sh"
#!/usr/bin/env bash
# count.sh DRINK FILE...: cups of one drink, files with a header line
drink=$1
shift
sum=0
for f in "$@"; do
  n=$(tail -n +2 "$f" | awk -F';' -v d="$drink" '$1 == d { s += $2 } END { print s + 0 }')
  sum=$(( sum + n ))
done
echo "$drink: $sum"
```

```bash
mkdir -p d
printf 'drink;cups\nespresso;130\nchai latte;9\n' > d/market.csv
printf 'chai latte;12\nespresso;95\n' > d/harbour.csv
printf 'drink;cups\nchai latte;31\n' > d/station.csv
./count.sh "chai latte" d/*.csv
```

```text
chai latte: 40
```

9 + 12 + 31 is 52. Now with `bash -x`:

```bash
bash -x ./count.sh "chai latte" d/*.csv
```

```text title="Example run"
+ drink='chai latte'
+ shift
+ sum=0
+ for f in "$@"
++ awk '-F;' -v 'd=chai latte' '$1 == d { s += $2 } END { print s + 0 }'
++ tail -n +2 d/harbour.csv
+ n=0
+ sum=0
+ for f in "$@"
++ tail -n +2 d/market.csv
++ awk '-F;' -v 'd=chai latte' '$1 == d { s += $2 } END { print s + 0 }'
+ n=9
+ sum=9
+ for f in "$@"
++ tail -n +2 d/station.csv
++ awk '-F;' -v 'd=chai latte' '$1 == d { s += $2 } END { print s + 0 }'
+ n=31
+ sum=40
+ echo 'chai latte: 40'
chai latte: 40
```

Before Bash runs a command, it prints it, **after** all replacements, with a `+` in front. `++` is one level deeper, inside of `$( )`. The quotes are not yours: Bash sets its own ones, so that you see where each argument begins and ends. Do not read everything. Look for the first line that surprises you: `n=0` for the harbour. The file has a chai latte, and the answer is 0.

A trace shows the **commands**, not the data that flow through a pipe. So start the first half of the pipe by hand, with the values from the trace:

```bash
tail -n +2 d/harbour.csv
cat d/harbour.csv
```

```text
espresso;95
chai latte;12
espresso;95
```

```scene
title Halve: up to where is it still right?
a file 0,0.6 "harbour.csv" "12 chai lattes"
b gear 34,0.6 "tail -n +2" "from line 2 on"
c gear 68,0.6 "awk" "adds"
d chart 100,0.6 "sum" "40"
step The end is wrong: 40 instead of 52. So we ask in the middle. | c>d "0" red | hi d
step What does `awk` get? Look at the output of `tail`: only the espresso. So the fault is before `awk`. | b>c "espresso, 95" red | hi b
step And the file itself? It is good, but it has no header line. `tail` throws away a real line. | a>b "chai latte, 12" green | hi a
```

The harbour sends its file without a header. The script is right, and the assumption "each file has a header" is wrong. That is why reading did not help. **Most silent faults sit in the assumptions, not in the lines.**

Now step 4, the repair. Do we need `tail` at all? A header line has `drink` in its first column, and nobody asks for a drink with this name. `awk` leaves it out by itself. So the repair makes the script shorter:

```bash title="count2.sh"
#!/usr/bin/env bash
# count2.sh DRINK FILE...: cups of one drink. Files may have a header line, or none
drink=$1
shift
sum=0
for f in "$@"; do
  n=$(awk -F';' -v d="$drink" '$1 == d { s += $2 } END { print s + 0 }' "$f")
  sum=$(( sum + n ))
done
echo "$drink: $sum"
```

```bash
./count2.sh "chai latte" d/*.csv
```

```text
chai latte: 52
```

52. The same command as in step 1, and now the right answer. On the [next page](/programming/bash/23-testing/), it becomes a test.

:::tip[First visit?]
The four steps, `bash -x script`, `declare -p name` for a look into a variable, and `shellcheck script`. With these, you find nine faults out of ten.
:::

## Why this matters

Writing scripts takes hours. Finding faults in them takes days, over the years. The difference between a beginner and an expert is nowhere as large as here. The expert does not know more tricks. The expert **guesses less**.

## Objectives

After this page you can:

- find a fault by halving, instead of reading everything
- trace a whole script or only a part of it, with file and line in front
- look into variables exactly, including invisible characters
- print how a script got to a place (a call stack)
- use ShellCheck, and judge its messages

## Prerequisites

- [Errors](/programming/bash/18-errors/), [Functions](/programming/bash/09-functions/)

## Mental model

```mermaid
flowchart LR
  E["What I expect"] --> D{"The same?"}
  R["What it really does"] --> D
  D -->|"yes"| N["Go on behind this place"]
  D -->|"no"| V["Go before this place"]
  N --> F["Found: the first place<br/>where both are different"]
  V --> F
```

Debugging means: find the **first** place where your picture and the reality are different. Everything after it is only a consequence.

## In depth

### A better trace

A long trace without line numbers is a desert. The variable `PS4` is the text in front of each line:

```bash title="trace.sh"
#!/usr/bin/env bash
PS4='+ ${BASH_SOURCE[0]##*/}:$LINENO ${FUNCNAME[0]:-main}: '
double() {
  local n=$1
  echo $(( n * 2 ))
}
a=5
set -x
b=$(double "$a")
{ set +x; } 2>/dev/null
echo "b is $b"
```

```bash
./trace.sh
```

```text
++ trace.sh:9 main: double 5
++ trace.sh:4 double: local n=5
++ trace.sh:5 double: echo 10
+ trace.sh:9 main: b=10
b is 10
```

Take the text apart, from the left to the right:

- `${BASH_SOURCE[0]##*/}` is the name of the script file, without its directory.
- `$LINENO` is the number of the line that is just running.
- `${FUNCNAME[0]:-main}` is the name of the function that is just running. Outside of functions there is none, and then `:-main` puts the word `main` there.
- The **single** quotes are necessary. With double quotes, Bash would fill in the values once, in the line `PS4=`, and you would read the same number in front of every line.

- `set -x` switches the trace on, `set +x` off. So you trace only the ten interesting lines.
- `{ set +x; } 2>/dev/null` hides the trace of the switch itself. This is only for beauty.
- The first character of `PS4` is repeated for each level.
- `$EPOCHREALTIME` in `PS4` shows the time of each step. Good for the question "where does it wait?".

Without changing the script: `PS4='+ $LINENO: ' bash -x ./script.sh`.

The trace goes to the error channel, mixed with real messages. To put it into a file of its own, open one more channel. You know such a number from the lock (`exec 9>`):

- `exec 7> trace.log` opens the file under the number 7. Any free number from 3 to 9 is fine.
- `BASH_XTRACEFD=7` tells Bash: write the trace to number 7. Without this variable, it takes 2, the error channel.

```bash title="tofile.sh"
#!/usr/bin/env bash
exec 7> trace.log
BASH_XTRACEFD=7
set -x
echo "only the result"
ls /none
```

```bash
./tofile.sh
echo "--"; cat trace.log
```

```text
only the result
ls: cannot access '/none': No such file or directory
--
+ echo 'only the result'
+ ls /none
```

:::danger[A trace shows secrets]
`set -x` prints passwords and tokens in clear text. In CI logs, half the company can read them. Switch it off before such lines, and never leave it on in production.
:::

### Look into a variable, exactly

`echo "$x"` lies to you. It shows neither spaces at the end nor a `\r`:

```bash title="look.sh"
#!/usr/bin/env bash
x=$'tea \r'
echo "echo: $x|"
echo "exact: ${x@Q}, ${#x} characters"
declare -p x
declare -A price=([tea]=320)
declare -p price
printf '%s' "$x" | od -c | head -n 1
```

```bash
./look.sh | cat -v
```

```text
echo: tea ^M|
exact: $'tea \r', 5 characters
declare -- x=$'tea \r'
declare -A price=([tea]="320" )
0000000   t   e   a      \r
```

| Tool | Shows |
| --- | --- |
| `declare -p x` | Kind, value and special characters, also arrays |
| `${x@Q}` | The value in quotes, for your own messages |
| `${#x}` | The length. "7 characters? I see only 5!" |
| `od -c`, `cat -A` | Every single character of a file or pipe. (The first column of `od`, `0000000`, only says at which position the line begins) |
| `declare -f name` | The text of a function that is loaded now |

### Look into a pipeline

Put `tee /dev/stderr` between two parts. It copies everything to the error channel, and lets it through:

```bash
printf 'b\na\nb\n' | sort | tee /dev/stderr | uniq -c
```

```text title="Example run"
a
b
b
      1 a
      2 b
```

For long data, `tee /tmp/step2.txt`, and look at it in peace.

### Who called me? A stack

In a script with many functions, "error in line 12" is not enough. You want the way there. Each call of a function lies on top of the one before, like plates. This is the **stack**:

```boxes
title The stack in the moment of the error: FUNCNAME, and the line in which each one was
row on top, place 0
seg stack | our helper itself | gray | 3
row place 1
seg read_price | line 12: grep finds nothing | red | 3
row place 2
seg order | line 13: called read_price | orange | 3
row place 3
seg report | line 14: called order | blue | 3
row at the bottom
seg main | line 16: called report | green | 3
```

```bash title="stack.sh"
#!/usr/bin/env bash
set -Eeuo pipefail
stack() {
  local code=$? i
  echo "error $code: $BASH_COMMAND" >&2
  for (( i = 1; i < ${#FUNCNAME[@]}; i++ )); do
    echo "  in ${FUNCNAME[i]} (${BASH_SOURCE[i]##*/}:${BASH_LINENO[i-1]})" >&2
  done
}
trap stack ERR

read_price() { grep "^$1;" prices.csv; }
order() { read_price "$1" | cut -d';' -f2; }
report() { order tea; order cola; }
echo "tea;320" > prices.csv
report
```

```bash
./stack.sh; echo "code $?"
```

```text
320
error 1: grep "^$1;" prices.csv
  in read_price (stack.sh:12)
  in order (stack.sh:13)
  in report (stack.sh:14)
  in main (stack.sh:16)
error 1: cut -d';' -f2
  in order (stack.sh:13)
  in report (stack.sh:14)
  in main (stack.sh:16)
code 1
```

Bash keeps three arrays: `FUNCNAME` (names, the innermost first), `BASH_SOURCE` (files), and `BASH_LINENO` (the lines from which they were called). The loop begins at 1, because place 0 is `stack` itself. And why `BASH_LINENO[i-1]`? `BASH_LINENO[0]` is the line from which place 0 was called, so it is a line **in** place 1. The line always belongs to the function one step further down.

Read the output from the bottom to the top, like a story: `report` called `order`, there it broke. (Bash gives the outermost level, outside of all functions, the name `main`.)

**You see it more than once,** because the error passes through several levels: first the child process of the pipe, then the functions. **Trust the first block.** There, `grep` failed. The second block blames `cut`, but `cut` did nothing wrong: with `pipefail`, the whole pipe has failed, and `$BASH_COMMAND` then holds only the last command of it.

Put this function into your library. It has saved many nights.

### Before it runs: `bash -n` and ShellCheck

`bash -n script` reads the script and runs nothing. It finds missing quotes and `fi`, and nothing else.

**ShellCheck** reads like an experienced colleague:

```bash title="smelly.sh"
#!/usr/bin/env bash
cd $1
for f in $(ls *.csv); do
  if [ $f = "all.csv" ]; then
    echo "$f found"
  fi
done
```

```bash
shellcheck -f gcc smelly.sh
```

```text
smelly.sh:2:1: warning: Use 'cd ... || exit' or 'cd ... || return' in case cd fails. [SC2164]
smelly.sh:2:4: note: Double quote to prevent globbing and word splitting. [SC2086]
smelly.sh:3:10: error: Iterating over ls output is fragile. Use globs. [SC2045]
smelly.sh:3:15: note: Use ./*glob* or -- *glob* so names with dashes won't become options. [SC2035]
smelly.sh:4:8: note: Double quote to prevent globbing and word splitting. [SC2086]
```

- `-f gcc` prints one line per finding: file, line, column, message, number. Without it, you get a longer form with the line itself and suggestions.
- Each number has a page, for example [SC2086](https://www.shellcheck.net/wiki/SC2086), with the reason and the right form. Reading these pages is a good course of its own.
- Is this one line a real exception? Then write a comment above it, **with the reason**: `# shellcheck disable=SC2086  # OPTS holds several options, they must be split`. It is valid only for the next command, not for the whole file.
- Install it in your editor. Then you see the wave under the word while you type.

ShellCheck knows the language, but not your intention. The missing header line from above, it cannot find.

### Step by step

A trap for `DEBUG` runs before every command. With `read` in it, you get a small debugger:

```bash title="step.sh" norun
#!/usr/bin/env bash
trap 'read -r -p "line $LINENO: $BASH_COMMAND ? " _ < /dev/tty' DEBUG
a=1
b=$(( a + 1 ))
echo "$b"
```

It stops before each command, and goes on after Enter. (`/dev/tty` is the terminal, also if the input of the script is something else. We did not run this one here, because it waits for a person.) For a single stop, write `read -r -p "a is $a, go on? "` at the place itself.

### It works by hand, but not at night

Then it is not the script that is different, but its surroundings:

| Difference | Question to ask |
| --- | --- |
| Other `PATH` | `command -v jq` inside of the script |
| Other directory | Print `$PWD` |
| Other user | Print `$(id -un)`, look at the rights |
| No terminal, no `HOME` or `LANG` | Print `env \| sort`, and compare both with `diff` |
| Other shell | `echo "$BASH_VERSION"`. It is empty in `sh` |

You can reproduce it by hand with an empty environment:

```bash
env -i PATH=/usr/bin:/bin bash -c 'env | sort'
```

```text
PATH=/usr/bin:/bin
PWD=/home/mira/bash
SHLVL=1
_=/usr/bin/env
```

`env -i` starts a program without any variables. We gave it only `PATH`. The other three were made by the new Bash itself when it started: `PWD` (the directory), `SHLVL` (shell level: how many shells are nested in each other, here 1), and `_` (the command that was started last). `env -i ... ./script.sh` shows most of the faults of the night in the light of the day. The page about scripts that run alone goes on from here.

### Below Bash: `strace`

If a command says "No such file", but not **which** file: `strace -f -e trace=openat ./script.sh` prints each attempt to open a file, also those of child processes. The Linux page about [tracing](/linux/17-tracing/) explains it.

### The faults that say nothing

A list for the moment in which you have no idea:

1. A variable is empty, because its name is written wrongly. (`set -u`)
2. A variable was set in a pipe or in `( )`, and is gone.
3. Invisible characters: `\r`, spaces at the end, a non-breaking space copied from a web page.
4. An old version runs. (`type -a name`, and `hash -r` after installing a new one.)
5. A function has the same name as a command, or a global variable was overwritten, because `local` is missing.
6. `=` with a pattern, `<` as text: `[[ 10 < 9 ]]` is true.
7. A file without a last line break, or with a header, or without one.

## Worked example

**Problem:** "The script sometimes makes a file with the name `-`." No more information.

1. **Make it happen again.** "Sometimes" means: it depends on something that you do not know yet. We play with the input.

   ```bash title="save.sh"
   #!/usr/bin/env bash
   while read -r name amount; do
     clean=${name//[!a-z]/-}
     echo "$amount" >> "out/$clean"
   done
   ```

   ```bash
   mkdir -p out
   printf 'tea 5\ncake 3\n' | ./save.sh; ls out
   ```

   ```text
   cake
   tea
   ```

   Not with these data.

2. **Real data.** Take a copy of the real file. This one has 8 lines. In real life, it is 8,000, and you do not want to read them:

   ```bash
   printf '%s\n' 'tea 5' 'cake 3' 'soup 2' 'cola 4' 'juice 1' 'Þ 7' 'milk 6' 'cocoa 2' > real.txt
   rm -f out/*; ./save.sh < real.txt; ls out | tr '\n' ' '
   ```

   ```text
   - cake cocoa cola juice milk soup tea
   ```

   There it is, the file `-`. Now **halve**. The first half:

   ```bash
   rm -f out/*; head -n 4 real.txt | ./save.sh; ls out | tr '\n' ' '
   ```

   ```text
   cake cola soup tea
   ```

   No `-`. So the fault is in the second half, lines 5 to 8. Halve again. Lines 5 and 6:

   ```bash
   rm -f out/*; head -n 6 real.txt | tail -n 2 | ./save.sh; ls out | tr '\n' ' '
   ```

   ```text
   - juice
   ```

   It is in here. Two lines are left, and one question more finds it:

   ```boxes
   title Eight lines, three questions
   row Is it in 1 to 4? No
   seg 1 to 4 | | gray | 4
   seg 5 to 8 | here | red | 4
   row Is it in 5 and 6? Yes
   seg 1 to 4 | | gray | 4
   seg 5, 6 | here | red | 2
   seg 7, 8 | | gray | 2
   row Is it 5? No, so it is 6
   seg 1 to 4 | | gray | 4
   seg 5 | | gray
   seg 6 | here | red
   seg 7, 8 | | gray | 2
   ```

   For 8,000 lines, 13 questions are enough.

   ```bash
   rm -f out/*; printf 'Þ 7\n' | ./save.sh; ls out
   ```

   ```text
   -
   ```

3. **The first place where picture and reality differ:**

   ```bash
   printf 'Þ 7\n' | bash -x ./save.sh 2>&1 | grep clean=
   ```

   ```text
   + clean=-
   ```

   `Þ` is not in `a-z`, so it becomes `-`. "Each name has at least one normal letter" was the assumption.

4. **Repair the reason, not the symptom.** Not "if the name is `-`, then skip it". The drinks `Þ` and `Æ` would both be `-`, and mixed. Different names must stay different. In a file name, only `/` is forbidden, and `.` and `..` have a meaning of their own. So we do not replace anything. We refuse the few names that cannot work, and say so:

   ```bash title="save2.sh"
   #!/usr/bin/env bash
   code=0
   while read -r name amount; do
     if [[ -z $name || $name == */* || $name == .* ]]; then
       echo "not a name for a file: ${name@Q}" >&2
       code=1
       continue
     fi
     echo "$amount" >> "out/$name"
   done
   exit "$code"
   ```

   ```bash
   rm -f out/*; printf 'Þ 7\nÆ 1\ntea 5\na/b 2\n' | ./save2.sh; echo "code $?"; ls out
   ```

   ```text
   not a name for a file: 'a/b'
   code 1
   tea
   Æ
   Þ
   ```
5. **Keep it.** The line `Þ 7` goes into the test data.

## Demo lab

Files are in
[`labs/programming/bash/22-debugging`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/22-debugging), on your computer `/labs/22-debugging` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

This time, you do not write a script. You find **six faults** in one that somebody else wrote. `till-report.sh DIR` reads the files `*.till` with lines such as `09:12 tea 320` and prints a report.

1. Copy it: `cp till-report.sh ~/bash/`, and run it with the data in `tills/`. The right report is in `expected.txt`.
2. Find the faults, one after the other. For each one, write one sentence: "I thought ..., but in reality ...".
3. Repair them in your copy. Do not write it new: in real life, the script has 900 lines.
4. Check it: `bash /labs/22-debugging/check.sh ~/bash/till-report.sh`. Expected: `6 of 6 correct`. The check has other data than the folder.

<details>
<summary>Hints, from small to large</summary>

1. The numbers are too small: which files are read, and which lines?
2. The second till contains the first one. Where does `total` begin at 0?
3. One till stops everything with a strange message. What do you see with `cat -A`?
4. The order of the times is strange at 9 and 10 o'clock.
5. One file "does not exist", although you see it. What is special in its name? And what if the **directory** has such a name?
6. Compare `250` and `0250`. You know this one from the page about numbers.

</details>

<details>
<summary>Solution</summary>

```bash title="till-report.sh"
#!/usr/bin/env bash
# till-report.sh DIR: report of all tills in DIR
set -u
shopt -s nullglob

# sum_file FILE: sets total, count and first
sum_file() {
  local time drink price
  total=0 count=0 first=""
  while read -r time drink price || [[ -n $time ]]; do
    price=${price%$'\r'}
    [[ -n $time ]] || continue
    total=$(( total + 10#$price ))
    count=$(( count + 1 ))
    if [[ -z $first ]] || (( 10#${time/:/} < 10#${first/:/} )); then first=$time; fi
    drinks[$drink]=$(( ${drinks[$drink]:-0} + 1 ))
  done < "$1"
}

declare -A drinks=()
all=0
for f in "$1"/*.till; do
  sum_file "$f"
  name=${f##*/}
  name=${name%.till}
  if (( count > 0 )); then
    echo "$name: $count sales, total $total, average $(( total / count )), first $first"
  else
    echo "$name: 0 sales"
  fi
  all=$(( all + total ))
done
echo "all: $all"
for d in "${!drinks[@]}"; do echo "$d ${drinks[$d]}"; done | sort
```

1. *I thought `read` returns 0 for each line, but in reality* the last line without a line break is lost.
2. *I thought `total` begins at 0 for each file, but in reality* it was set only once, before the loop. So the second file contained the first one.
3. *I thought `tea` is `tea`, but in reality* one till writes Windows line ends. The `\r` was in the last column, and made the price invalid.
4. *I thought `[[ 9:30 < 10:15 ]]` compares times, but in reality* it compares texts. `9` comes after `1`.
5. *I thought `$f` is one word, but in reality* one till has a space in its name, and `$f` had no quotes.
6. *I thought `0250` is 250, but in reality* Bash reads it as an octal number: 168. No message at all.

</details>

## Exercises

**Recall**

1. What does `bash -x` print, before or after the replacements?
2. Name the four steps of debugging.
3. What does `bash -n` find, and what not?

**Apply**

4. Trace a script, and write only the trace into a file, without changing the script. (`BASH_XTRACEFD` can come from outside.)
5. Write a function `dbg` that prints name and exact value of a variable on the error channel, but only if `DEBUG=1`.
6. Print for each line of a trace the time since the start.

**Troubleshoot**

7. A script says `command not found: ^M`. What is it, and how do you prove it?
8. With `echo` in front of the command, everything looks right. Without the `echo`, it does something else. How is this possible?
9. A fault disappears as soon as you switch on `set -x`. What kind of fault is this probably?

**Design**

10. You take over a script with 900 lines and without tests. It has a fault. What are your first three actions?
11. When do you stop searching, and write the part again?
12. A colleague asks you for help: "It does not work." Which four things do you ask for?

<details>
<summary>Solutions</summary>

1. After them. This is what makes it so useful: you see what the command really gets.
2. Make it happen again, make it small, halve, repair and keep the test.
3. Mistakes of the grammar, such as a missing `done`. Not wrong names, not wrong logic, not missing quotes around variables.
4. ```bash
   BASH_XTRACEFD=7 bash -x ./count.sh tea d/market.csv 7> t.log
   wc -l < t.log
   ```

   ```text
   tea: 0
   9
   ```

5. ```bash title="dbg.sh"
   #!/usr/bin/env bash
   dbg() { [[ ${DEBUG:-0} == 1 ]] && declare -p "$@" >&2; return 0; }
   list=(a "b c")
   dbg list
   echo "done"
   ```

   ```bash
   DEBUG=1 ./dbg.sh; ./dbg.sh
   ```

   ```text
   declare -a list=([0]="a" [1]="b c")
   done
   done
   ```

6. `PS4='+ $SECONDS '`, or `$EPOCHREALTIME` for parts of a second.
7. A Windows line end. `cat -A script | head`: the lines end with `^M$`. Repair: `sed -i 's/\r$//' script`.
8. `echo` shows the words with single spaces between them. It hides where one argument ends. Use `printf '[%s]\n'` or `${*@Q}`. And `>` and `|` in the line work on `echo` instead of the command.
9. A race: two things run at the same time, and the trace changes the speed. Look for `&`, missing `wait`, and files without a lock.
10. Copy it into a test directory with test data. Make the fault happen with one command. Run ShellCheck, but do not yet "clean up": first the fault, then beauty.
11. When you understand what it should do, have tests for it, and the new part is smaller than the explanation of the old one. Not because the old one is ugly.
12. The exact command, the complete message, what they expected instead, and what has changed since it last worked.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.sh` prints the largest number of its arguments. Do not read it first. Run it, and halve.

```bash title="broken.sh"
#!/usr/bin/env bash
max=0
bigger() {
  max=$1
  [[ $2 > $max ]] && max=$2
  echo $max
}
for n in "$@"; do
  max=$(bigger $max $n)
done
echo "largest: $max"
```

**What Lena reports:** "For 3 7 5 it is right. For 3 10 9 it says 9. For -5 -2 it says 0. For no numbers at all, also 0."

<details>
<summary>Solution</summary>

1. Smallest case: `./broken.sh 10 9`. With `bash -x`, you see `[[ 9 > 10 ]]`, and then `max=9`. In `[[ ]]`, `>` compares as text. `(( ))`.
2. `-5 -2`: the start value 0 is an assumption, "all numbers are positive". Begin with the first argument.
3. No arguments: this is wrong usage, not 0.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
(( $# > 0 )) || { echo "usage: fixed.sh NUMBER..." >&2; exit 2; }
max=$1
for n in "$@"; do
  [[ $n =~ ^(0|-?[1-9][0-9]*)$ ]] || { echo "no number: $n" >&2; exit 2; }
  if (( n > max )); then max=$n; fi
done
echo "largest: $max"
```

```bash
./fixed.sh 3 10 9; ./fixed.sh -5 -2; ./fixed.sh; echo "code $?"
```

```text
largest: 10
largest: -2
usage: fixed.sh NUMBER...
code 2
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the first step when you look for a fault?
- Change something and try again
+ Find a command that shows the fault each time
- Read the script from the top
! Otherwise, you cannot know if you repaired it.

? Type the option of `bash` that prints each command before it runs.
= -x
! Inside of a script: `set -x`.

? What do two plus signs `++` in a trace mean?
- The command ran twice
+ It ran one level deeper, for example in `$( )`
- It was very fast
! The first character of `PS4` is repeated.

? What does `declare -p x` show?
+ The exact value with its kind
- Where `x` was set
- The type of the file `x`
! Also for arrays, and with special characters visible.

? 1000 lines, one becomes wrong. About how many checks by halving?
- 500
- 100
+ 10
! 2 times 2 times 2, ten times, is 1024.

? What can ShellCheck not find?
- A variable without quotes
+ That your file has no header line
- `$(ls)` in a loop
! It knows the language, not your data.

? Why is `set -x` dangerous in production?
- It makes the script stop
+ It writes secrets into the log
- It changes the exit code
! Every value is printed, also passwords.

? Which variable is the text in front of each trace line?
- `PS1`
- `PS2`
+ `PS4`
! With `$LINENO` in it, you get line numbers.

? A script works by hand, but not in `cron`. What do you check first?
+ `PATH`, directory, user and environment
- The spelling of the comments
- The size of the script
! `env -i` shows such faults by hand.

? `echo "$x"` looks right, the comparison fails. What do you do?
- Compare again
+ Look at the exact value, for example with `${x@Q}`
- Use `=` instead of `==`
! Invisible characters: a space at the end, a `\r`.
```

## Common mistakes

- **Several changes at once.** If it works then, you do not know why. One change, one test.
- **Removing the message instead of the fault.** `2>/dev/null` is not a repair.
- **Leaving `echo "here"` lines behind.** Look at the difference before you save: `git diff`.
- **"This cannot be."** It is. Your picture is wrong at one place. The sooner you believe it, the sooner you find it.

## In production

- **Never debug on the living system**, if a copy is possible. Take the data, and repeat the fault somewhere else.
- **A switch such as `DEBUG=1`** in each larger script. It is there when you need it at night.
- **CI:** in GitHub Actions, `ACTIONS_STEP_DEBUG` shows more, and a `set -x` in the step shows the most. Look at who can read the log.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: debugging](/programming/python/19-debugging/) | A real debugger, and a stack with every error, for free |
| [Go: debugging](/programming/go/19-debugging/) | A debugger, and tools that find races |

## Oral questions

1. *A script prints a wrong result, without an error. What do you do?* Strong answer: reproduce, shrink, halve, first difference; an example. ([Four steps](#four-steps-always-the-same))
2. *How do you trace only one part of a script, with line numbers?* Strong answer: `set -x`, `set +x`, `PS4`, `BASH_XTRACEFD`, secrets. ([A better trace](#a-better-trace))
3. *It works in the terminal, not at night. Why?* Strong answer: five differences, `env -i`. ([Not at night](#it-works-by-hand-but-not-at-night))
4. *What does ShellCheck do for you, and what not?* Strong answer: language against intention, exceptions with a reason, in CI. ([Before it runs](#before-it-runs-bash--n-and-shellcheck))
5. *How do you see invisible characters?* Strong answer: `cat -A`, `declare -p`, `@Q`, the length. ([Look into a variable](#look-into-a-variable-exactly))

## Cheat sheet

| Task | How |
| --- | --- |
| Trace all | `bash -x ./s.sh` |
| Trace a part | `set -x` ... `set +x` |
| With place | `PS4='+ ${BASH_SOURCE[0]##*/}:$LINENO: '` |
| Into a file | `exec 7> t.log; BASH_XTRACEFD=7` |
| Exact value | `declare -p x`, `echo "${x@Q}"` |
| Between two pipes | `\| tee /dev/stderr \|` |
| Grammar | `bash -n s.sh` |
| Colleague | `shellcheck s.sh` |
| As at night | `env -i PATH=/usr/bin:/bin ./s.sh` |
| Which program? | `type -a name` |

## Primary sources

- [Bash manual: Bash variables](https://www.gnu.org/software/bash/manual/bash.html#Bash-Variables) (`PS4`, `BASH_XTRACEFD`, `FUNCNAME`)
- [ShellCheck wiki](https://www.shellcheck.net/wiki/)

```next
52. The number is right, and the fault is on Lena's list: "I thought each file has a header."
"And how do you know that it does not come back?" asks Omar. "I remember it." He laughs. "In a year? And your colleague?" There is a way to write such a sentence down so that the computer remembers it, and complains when somebody forgets.
/programming/bash/23-testing/ | Testing
```
