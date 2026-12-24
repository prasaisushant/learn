---
title: Decisions
description: Exit codes, if, the difference between [ ] and [[ ]], tests for files, texts and numbers, case, and the short forms && and ||.
sidebar:
  label: Decisions
  order: 5
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
"If more than 100 cups are left, do not order." Lena writes it almost as she says it: `if [ $cups > 100 ]; then`.
No error. But the script never orders again, even with 3 cups. And in her directory lies a new, empty file. Its name is `100`.
She asked a question, and Bash heard an order. To see why, you must know what `if` really asks. It is not what you think.
```

```guess
? `if grep -q espresso menu.txt; then echo yes; fi`. What does `if` look at?
- At the text that `grep` prints
+ At the exit code of `grep`
- At the number of lines found
! `if` runs a command and looks only at one thing: did it end with 0? There are no brackets here, and none are missing.
```

## The basics first

### Every command says whether it worked

When a command ends, it gives back a number, the **exit code**. `0` means "all good". Everything else means "not good". You find it in `$?`:

```bash title="codes.sh"
#!/usr/bin/env bash
printf 'espresso\nchai latte\n' > menu.txt
grep -q espresso menu.txt
echo "espresso: $?"
grep -q cola menu.txt
echo "cola: $?"
```

```bash
./codes.sh
```

```text
espresso: 0
cola: 1
```

`grep` searches a text in a file. `-q` (quiet) means: print nothing, just tell me by the exit code.

Why is 0 good, and not 1? Because there is only one way to succeed, and many ways to fail. So the failures get the numbers.

### `if` asks: did it work?

```bash title="menu.sh"
#!/usr/bin/env bash
if grep -q "$1" menu.txt; then
  echo "Yes, we have $1"
else
  echo "Sorry, no $1"
fi
```

```bash
./menu.sh espresso
./menu.sh cola
```

```text
Yes, we have espresso
Sorry, no cola
```

Read it aloud: "**If** this command works, **then** do this, **else** do that. **Fi**nished." `fi` is `if` written backwards. The two spaces at the beginning of a line are only for your eyes. What ends the block is `else` or `fi`.

```scene
title if runs a command and looks at its exit code
i question 0,0.6 "if" "asks"
c gear 50,0.6 "grep -q cola" "a command"
t yes 100,0 "then" "code 0"
e no 100,1.2 "else" "any other code"
step `if` starts the command after it. Any command is allowed. | i>c "run" blue | hi c
step The command ends with a number. | c>i "1" orange | hi i
step Not 0, so the way goes to `else`. | i>e "failed" red | hi e
```

### A command that compares: `[[ ]]`

But what about "if the branch is harbour"? For this, there is a command that compares, and answers with an exit code. Its name is `[[`:

```bash title="branch.sh"
#!/usr/bin/env bash
branch=$1
if [[ $branch == "harbour" ]]; then
  echo "Open until 20:00"
elif [[ $branch == "airport" ]]; then
  echo "Open until 23:00"
else
  echo "Open until 18:00"
fi
```

```bash
./branch.sh harbour
./branch.sh airport
./branch.sh market
```

```text
Open until 20:00
Open until 23:00
Open until 18:00
```

`elif` means "else if". Bash asks from top to bottom, takes the first fitting one, and skips the rest.

`[[` is a word like `grep`. So it needs **spaces** around it: `[[ $a == b ]]`. With `[[$a==b]]`, you get `command not found`.

### Numbers have their own signs

```bash title="cups.sh"
#!/usr/bin/env bash
cups=$1
if (( cups < 100 )); then
  echo "Order more cups"
else
  echo "Enough cups: $cups"
fi
```

```bash
./cups.sh 30
./cups.sh 250
```

```text
Order more cups
Enough cups: 250
```

```cards
letter | `[[ ]]` | For **texts and files**. "Is this the word harbour? Does this file exist?"
chart | `(( ))` | For **numbers**. Here you write `<`, `>`, `==` as in mathematics, and need no `$`
gear | nothing | For **commands**: `if grep ...`, `if mkdir ...`, `if ping ...`
```

:::tip[First visit?]
Take these three with you: `[[ ]]` for texts and files, `(( ))` for numbers, and any command directly after `if`. And look at the table of file tests. The old form `[ ]` is there so that you can read the scripts of others.
:::

## Why this matters

A script for certificates contained `if [ $days < 14 ]`. For a year, nobody noticed that `<` in single brackets does not compare. It means "read from a file with the name 14". There was no such file, so the test failed, and the script said "certificate is fine". One Sunday, the web shop was down, because the certificate had ended.

A wrong condition makes no noise. It simply takes the other way. This is why you test every `if` in **both** directions.

## Objectives

After this page you can:

- explain exit codes, and use any command as a condition
- choose between `[[ ]]`, `(( ))`, `[ ]` and a plain command
- test files, texts and numbers, and combine tests
- use `case` for one value with many possibilities
- explain why `a && b || c` is not the same as `if`

## Prerequisites

- [Arguments and input](/programming/bash/04-input-and-arguments/)

## Mental model

```mermaid
flowchart LR
  C["Any command:<br/>grep, mkdir, test, your own script"] --> X{"Exit code"}
  X -->|"0"| T["then"]
  X -->|"1 to 255"| E["else"]
```

In most languages, `if` wants something that is true or false. In Bash, there is no true and false. There is only "worked" and "did not work". `[[ ]]` and `(( ))` are commands that turn a comparison into an exit code.

## In depth

### Tests for texts

| Test | True if |
| --- | --- |
| `[[ $a == b ]]` | The texts are equal |
| `[[ $a != b ]]` | They are different |
| `[[ $a == b* ]]` | `a` fits the pattern: begins with b |
| `[[ $a =~ ^[0-9]+$ ]]` | `a` fits a regular expression (a page of its own) |
| `[[ -z $a ]]` | It is empty (**z**ero length) |
| `[[ -n $a ]]` | It is **n**ot empty |
| `[[ $a < b ]]` | It comes earlier in the alphabet |

On the right side of `==`, quotes make a difference:

```bash title="pattern.sh"
#!/usr/bin/env bash
file="report.csv"
[[ $file == *.csv ]] && echo "1: ends in .csv"
[[ $file == "*.csv" ]] || echo "2: is not the text *.csv"
```

(`a && b` means: do b only if a worked. `a || b` means: do b only if a failed. More about it [further down](#short-forms--and-).)

```bash
./pattern.sh
```

```text
1: ends in .csv
2: is not the text *.csv
```

Without quotes, `*.csv` is a **pattern**. In quotes, it is the literal text with a star. If the right side is a variable, put it in quotes, unless you want a pattern: `[[ $a == "$b" ]]`.

The alphabet trap: `[[ 9 < 10 ]]` is **false**, because the character `9` comes after `1`. For numbers, use `(( ))`.

### Tests for numbers

Inside `(( ))` you write as in mathematics: `<`, `<=`, `>`, `>=`, `==`, `!=`. And `&&`, `||`, `!` for "and", "or", "not". Spaces are optional here, and variables need no `$`.

One thing from mathematics does **not** work: `7 <= hour <= 18`. Bash calculates `7 <= hour` first, and the result is 1 (yes) or 0 (no). Then it asks whether 1 or 0 is at most 18. This is always true, and there is no message. Write two questions: `hour >= 7 && hour <= 18`.

:::caution[One `=` is not a question]
In `(( ))`, a single `=` **stores** a value. `if (( guests = 0 ))` does not ask whether there are 0 guests. It sends all guests away: `guests` is 0 afterwards. And because the result is 0, the answer is always "no". There is no error message. For the question, write `==`.
:::

```bash title="numbers.sh"
#!/usr/bin/env bash
hour=$1
if (( hour >= 7 && hour < 18 )); then
  echo "open"
else
  echo "closed"
fi
```

```bash
./numbers.sh 9
./numbers.sh 18
```

```text
open
closed
```

In `[[ ]]` there are letters for numbers: `-eq` (equal), `-ne` (not equal), `-lt` (less than), `-le` (less or equal), `-gt` (greater than), `-ge` (greater or equal). So `[[ $# -ne 2 ]]` and `(( $# != 2 ))` do the same.

:::caution[A result of 0 counts as "no"]
`(( x ))` fails if the result of the calculation is 0. That is handy: `if (( errors )); then` means "if there are any errors". But together with `set -e` it becomes a trap, which waits for you on the page about errors.
:::

### Tests for files

| Test | True if |
| --- | --- |
| `-e` | It **e**xists, whatever it is |
| `-f` | It is a normal **f**ile |
| `-d` | It is a **d**irectory |
| `-s` | It exists and is not empty (has a **s**ize) |
| `-r`, `-w`, `-x` | You may **r**ead it, **w**rite it, run it (e**x**ecute) |
| `-L` | It is a symbolic **l**ink |
| `a -nt b`, `a -ot b` | a is **n**ewer **t**han b, **o**lder **t**han b. A file that does not exist counts as older |

```bash title="files.sh"
#!/usr/bin/env bash
f=$1
if [[ ! -e $f ]]; then
  echo "$f: does not exist"
elif [[ -d $f ]]; then
  echo "$f: a directory"
elif [[ ! -s $f ]]; then
  echo "$f: an empty file"
else
  echo "$f: a file with content"
fi
```

```bash
touch empty.txt
./files.sh nothing
./files.sh /etc
./files.sh empty.txt
./files.sh menu.txt
./files.sh /etc/hostname
```

```text
nothing: does not exist
/etc: a directory
empty.txt: an empty file
menu.txt: a file with content
/etc/hostname: a file with content
```

`!` turns the answer around: "if it does **not** exist". (`menu.txt` is from the first example.)

:::note[A link that points to nothing]
For such a link, `-e` says "does not exist", although `ls` shows the link. Ask with `-L`.
:::

### Combine tests

```bash title="combine.sh"
#!/usr/bin/env bash
user=$1 hour=$2
if [[ $user == "lena" || $user == "mira" ]] && (( hour < 22 )); then
  echo "Come in, $user"
else
  echo "Not now, $user"
fi
```

```bash
./combine.sh lena 10
./combine.sh lena 23
./combine.sh tom 10
```

```text
Come in, lena
Not now, lena
Not now, tom
```

- Inside `[[ ]]`, use `&&` and `||`, and round brackets to group.
- Between two commands, `&&` and `||` do the same: here, one is `[[ ]]`, the other `(( ))`.

**Mix them only with brackets.** Between two commands, `&&` and `||` have the same rank, and Bash goes from left to right. Inside `[[ ]]` and `(( ))`, it is as in mathematics with times and plus: `&&` binds stronger than `||`. Nobody wants to remember this. So show what you mean: `[[ ( $day == sat || $day == sun ) && $hour -gt 9 ]]`.

Bash is lazy: if the first part of `&&` failed, the second is **not run**. This protects you: `[[ -f $f ]] && (( $(wc -l < "$f") > 100 ))` never reads a file that does not exist.

### The old form: `[ ]`

You will see it in many scripts. `[` is an ordinary command, and `test` is its other name. It knows nothing about the shell language, so all rules of quoting hold, and `<` and `>` are redirections:

```bash title="old.sh"
#!/usr/bin/env bash
cups=3
if [ $cups > 100 ]; then echo "1: more than 100?!"; fi
ls 100
name=""
if [ $name == "lena" ]; then echo "2"; fi
if [[ $name == "lena" ]]; then echo "3"; else echo "3: works, not lena"; fi
```

```bash
./old.sh
```

```text
1: more than 100?!
100
./old.sh: line 6: [: ==: unary operator expected
3: works, not lena
```

```boxes
title How Bash reads [ $cups > 100 ]
row You mean
seg $cups > 100 | is 3 more than 100? | blue | 3
row Bash reads
seg [ 3 ] | is "3" a text that is not empty? yes | green | 2
seg > 100 | write the output into the file 100 | red | 2
```

1. `[ $cups > 100 ]` ran the test `[ 3 ]` and wrote its output, which is nothing, into the file `100`. This is Lena's fault from the story.
2. `[ $name == "lena" ]` became `[ == lena ]`, because an empty value without quotes disappears.
3. `[[ ]]` has none of these problems.

| | `[ ]` | `[[ ]]` |
| --- | --- | --- |
| What it is | An ordinary command, also in `sh` | A word of the language: it has an exit code like a command, but Bash itself reads what is inside |
| Quotes around variables | Necessary | Not necessary on the left side |
| `<`, `>` | Redirections | Comparison of texts |
| Patterns, `=~` | No | Yes |
| And, or | `[ a ] && [ b ]` | `[[ a && b ]]` |

**Rule:** in Bash scripts, always `[[ ]]`. In scripts for `sh`, you have only `[ ]`, and then every variable gets quotes.

### One value, many cases: `case`

```bash title="service.sh"
#!/usr/bin/env bash
case ${1:-} in
  start|on)
    echo "Machine is heating up"
    ;;
  stop|off)
    echo "Machine is cooling down"
    ;;
  clean-*)
    echo "Cleaning part: ${1#clean-}"
    ;;
  [0-9]*)
    echo "Making $1 cups"
    ;;
  "")
    echo "Usage: service.sh start|stop|clean-PART|NUMBER" >&2
    exit 2
    ;;
  *)
    echo "Unknown order: $1" >&2
    exit 2
    ;;
esac
```

```bash
./service.sh on
./service.sh clean-filter
./service.sh 12
./service.sh dance
```

```text
Machine is heating up
Cleaning part: filter
Making 12 cups
Unknown order: dance
```

- Each branch begins with a pattern and `)`, and ends with `;;`. `esac` is `case` backwards.
- `|` means "or". The patterns look the same as for file names: `*` any text, `?` one character, `[0-9]` one digit. One thing is different: here, and in `[[ ]]`, the star also goes over a `/`. So `reports/*` fits `reports/2026/may.csv`, too. In a file pattern, it stops at the `/`.
- The first fitting pattern wins. So `*` ("everything else") must be the last one.
- `${1#clean-}` removes `clean-` from the beginning. It is explained on the page about text.

In line 30 of `friday.sh`, Tom compares the date in this way: `case $(date +%m-%d) in 03-14) ...`. So something happens only on 14 March. What? Be patient.

### Short forms: `&&` and `||`

```bash title="short.sh"
#!/usr/bin/env bash
mkdir -p data && echo "1: directory is there"
grep -q cola menu.txt || echo "2: no cola today"
cd /does/not/exist 2>/dev/null || { echo "3: cannot go there" >&2; exit 1; }
echo "4: never printed"
```

```bash
./short.sh
```

```text
1: directory is there
2: no cola today
3: cannot go there
```

- `a && b`: do b **only if** a worked.
- `a || b`: do b **only if** a failed. "Do this, or else ..."
- `2>/dev/null` throws the error message of `cd` away, because we print our own. The page about streams explains it.
- `{ ...; }` groups several commands. The spaces and the last semicolon are necessary.

The third line is worth learning by heart. After every `cd` in a script, somebody must ask whether it worked. Otherwise the next commands run in the wrong directory.

What you should **not** write is `a && b || c` as a short `if`:

```bash title="andor.sh"
#!/usr/bin/env bash
true && false || echo "surprise"
if true; then false; else echo "never"; fi
```

```bash
./andor.sh
```

```text
surprise
```

`true` and `false` are commands that do nothing but succeed and fail. In the first line, `a` worked, `b` failed, and so `c` ran **as well**. With `if`, exactly one of the two runs.

### Look at the exit code yourself

`$?` changes after **every** command, also after `echo`. Save it, if you need it twice:

```bash title="grepcode.sh"
#!/usr/bin/env bash
grep -q espresso "$1" 2>/dev/null
code=$?
case $code in
  0) echo "found" ;;
  1) echo "not in the file" ;;
  *) echo "could not look, code $code" ;;
esac
```

```bash
./grepcode.sh menu.txt
./grepcode.sh empty.txt
./grepcode.sh nofile.txt
```

```text
found
not in the file
could not look, code 2
```

"Not found" and "could not look" are two very different answers. A script that treats both as "no" is the alarm that never rings.

**`!` hides the code.** `!` turns the exit code around, too: a failure becomes 0. So after `if ! cp a b`, the real code of `cp` is lost. If you need it, use the `else` part:

```bash title="keepcode.sh"
#!/usr/bin/env bash
if ! grep -q tea nofile.txt 2>/dev/null; then echo "with !: code $?"; fi
if grep -q tea nofile.txt 2>/dev/null; then :; else echo "with else: code $?"; fi
```

```bash
./keepcode.sh
```

```text
with !: code 0
with else: code 2
```

(`:` is a command that does nothing. A block may not be empty.)

**`exit` without a number** ends the script with the code of the last command. If this is an `echo`, the script reports 0, whatever happened before. So save the code first, and end with `exit "$code"`.

A few codes are the same everywhere:

| Code | Meaning |
| --- | --- |
| 0 | Worked |
| 1 | General failure, or "no" |
| 2 | Wrong use (by custom) |
| 126 | Found, but may not be run |
| 127 | Command not found |
| 128 + n | Ended by signal n, for example 130 after Ctrl+C, 137 after `kill -9` |

```try
exit
```

## Worked example

**Problem:** before the script for the evening makes a backup, it checks that the target is usable: the directory exists, we may write to it, and at least 100 MB are free.

1. **Write the questions in words**, the strictest first: is there an argument? Is it a directory? May I write? Is there space?
2. **Treat the problems first and leave.** Then no `if` is inside another one.
3. **Find the command for the space.** `df --output=avail -m DIR` prints a heading and the free space in MB. `tail -n 1` takes the last line. Try it at the prompt.

   ```bash title="target-ok.sh"
   #!/usr/bin/env bash
   set -u
   if [[ $# -lt 1 ]]; then
     echo "Usage: target-ok.sh DIRECTORY [MB]" >&2
     exit 2
   fi
   dir=$1
   need=${2:-100}

   if [[ ! -d $dir ]]; then
     echo "not a directory: $dir" >&2
     exit 1
   fi
   if [[ ! -w $dir ]]; then
     echo "may not write to: $dir" >&2
     exit 1
   fi
   free=$(df --output=avail -m "$dir" | tail -n 1)
   if (( free < need )); then
     echo "only $free MB free in $dir, need $need" >&2
     exit 1
   fi
   echo "ok: $dir"
   ```

4. **Test every way**, not only the good one:

   ```bash
   ./target-ok.sh ~/bash
   ./target-ok.sh /nowhere
   ./target-ok.sh /etc
   ./target-ok.sh ~/bash 99999999 2>&1 | sed 's/only [0-9 ]*MB/only N MB/'
   ```

   ```text
   ok: /home/mira/bash
   not a directory: /nowhere
   may not write to: /etc
   only N MB free in /home/mira/bash, need 99999999
   ```

   (The `sed` at the end replaces the number, because it is different on each machine.)

5. **Use it.** The script answers with its exit code. So the evening script can say: `./target-ok.sh /srv/backup || exit 1`.

## Demo lab

Files are in
[`labs/programming/bash/05-decisions`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/05-decisions), on your computer `/labs/05-decisions` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/ticket.sh AGE [DAY]`. It prints the price of a coffee tasting.

1. Without an argument: `Usage: ticket.sh AGE [DAY]` to the error channel, code 2.
2. If the age is not a whole number: `not an age: ...` to the error channel, code 2. An age such as `08` is fine, but Bash stumbles over the zero. Write `age=$(( 10#$age ))` directly after this check. The next page explains it.
3. Below 16: `no entry`, and the exit code is 1.
4. From 65 on: `5`. All others: `8`.
5. If the day is `Monday` or `monday`, everybody with entry pays `3`.
6. Check it: `bash /labs/05-decisions/check.sh ~/bash/ticket.sh`. Expected: `11 of 11 correct`.

<details>
<summary>Solution</summary>

```bash title="ticket.sh"
#!/usr/bin/env bash
set -u
if [[ $# -lt 1 ]]; then
  echo "Usage: ticket.sh AGE [DAY]" >&2
  exit 2
fi
age=$1
day=${2:-}

if [[ -z $age || $age == *[!0-9]* ]]; then
  echo "not an age: $age" >&2
  exit 2
fi
age=$(( 10#$age ))      # 08 is an ordinary 8, see the next page
if (( age < 16 )); then
  echo "no entry"
  exit 1
fi

if [[ $day == [Mm]onday ]]; then
  echo 3
elif (( age >= 65 )); then
  echo 5
else
  echo 8
fi
```

</details>

## Exercises

**Recall**

1. What does `if` look at?
2. When do you take `[[ ]]`, when `(( ))`, when neither?
3. What do `-z`, `-d` and `-s` test?

**Apply**

4. Print `weekend` or `workday`. `date +%u` gives the number of the day, 1 for Monday to 7 for Sunday.
5. Write `ext.sh FILE`, which prints `picture` for `.jpg` and `.png`, `text` for `.txt` and `.md`, and `unknown` otherwise.
6. In one line: create the directory `logs`, and only if this fails, print `no logs` and end the script with 1.

**Troubleshoot**

7. `if [[ $n > 10 ]]` says that 9 is larger than 10. Why?
8. `if [ -f $file ]` is true, although `file` is empty. How can this be?
9. `if ping -c 1 beans = 0; then` gives a strange error. What did the author mean?

**Design**

10. A check script can find: good, bad, and "I could not check". Which exit codes do you give, and why must the last two differ?
11. Rewrite so that nothing is nested: "If the file exists, then if it is not empty, then if it ends in .csv, read it."
12. When is `case` better than `elif`? Name two reasons.

<details>
<summary>Solutions</summary>

1. Only at the exit code of the command after it.
2. Texts and files; numbers; the exit code of a normal command.
3. Is the text empty? Is it a directory? Does the file exist, and is it not empty?
4. ```bash title="weekend.sh"
   #!/usr/bin/env bash
   if (( $(date +%u) >= 6 )); then echo "weekend"; else echo "workday"; fi
   ```

5. ```bash title="ext.sh"
   #!/usr/bin/env bash
   case ${1:-} in
     *.jpg|*.png) echo "picture" ;;
     *.txt|*.md)  echo "text" ;;
     *)           echo "unknown" ;;
   esac
   ```

6. `mkdir -p logs || { echo "no logs" >&2; exit 1; }`
7. In `[[ ]]`, `>` compares by the alphabet, and `9` comes after `1`. Use `(( n > 10 ))`.
8. Without quotes, `[ -f ]` is left. This is a test with one word, "is the text `-f` not empty?", and the answer is yes. With `[[ -f $file ]]` it is right.
9. They wanted to compare the exit code with 0. But `if` does this by itself: `if ping -c 1 beans; then`.
10. 0, 1, and for example 2 or 3. "Bad" wakes up the person for the service, "could not check" the person for the check. If both are the same, a broken check looks like a broken service, or worse, like a healthy one.
11. `[[ -s $f ]] || exit 1`, then `[[ $f == *.csv ]] || exit 1`, then read it. `-s` contains "exists" already.
12. If one value is compared with many patterns: you write the value only once, and several patterns share one branch with `|`. The reader sees at once that all branches ask about the same thing.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh CUPS DAY` decides whether cups are ordered. More than 100 left: no. On Sunday: never, because the supplier is closed.

```bash title="broken.sh"
#!/usr/bin/env bash
cups=$1
day=$2
if [ $cups > 100 ]; then
  echo "enough"
elif [[ $day="Sunday" ]]; then
  echo "closed today"
else
  echo "order" && cp order.txt /srv/supplier/ 2>/dev/null || echo "order failed"
fi
```

**What Lena reports:** "It always says `enough`. After I repaired this, it always says `closed today`. And after I repaired this, too, it says `order` **and** `order failed`."

<details>
<summary>Solution</summary>

1. `>` in `[ ]` is a redirection. Use `(( cups > 100 ))`. Delete the file `100`.
2. `$day="Sunday"` without spaces is one single text, `Monday=Sunday`, and a text that is not empty is "true". Write `[[ $day == "Sunday" ]]`.
3. `a && b || c`: the `echo` worked, but the `cp` failed, and then `c` runs, too. Use `if`, and copy first: only somebody who really ordered may say `order`. (In `fixed.sh`, the copying is left out.)

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
cups=$1
day=$2
if (( cups > 100 )); then
  echo "enough"
elif [[ $day == "Sunday" ]]; then
  echo "closed today"
else
  echo "order"
fi
```

```bash
./fixed.sh 250 Monday
./fixed.sh 30 Sunday
./fixed.sh 30 Monday
```

```text
enough
closed today
order
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which exit code means that a command worked?
- 1
+ 0
- 200
! There is one way to succeed and many to fail.

? What does `if` look at?
+ The exit code of a command
- The output of a command
- Whether a variable is `true`
! `[[ ]]` and `(( ))` are also just commands with an exit code.

? You compare two numbers. What do you write?
- `[ $a > $b ]`
- `[[ $a > $b ]]`
+ `(( a > b ))`
! The first writes a file, the second compares by the alphabet.

? Type the word that ends a `case`.
= esac
! `case` backwards, as `fi` is `if` backwards.

? What does `[[ -s $f ]]` ask?
- Is it a symbolic link?
+ Does the file exist, and is it not empty?
- May I run it?
! s for size.

? `[[ $f == "*.csv" ]]` is false for `a.csv`. Why?
+ In quotes, the star is a normal character
- `==` cannot use patterns
- A space is missing
! Without the quotes, it is a pattern.

? What does `cd "$d" || exit 1` do?
- It always ends the script
+ It ends the script if `cd` fails
- It ends the script if `cd` works
! `||` runs the second command only after a failure.

? In `case`, where does the pattern `*` belong?
- First
+ Last
- It does not matter
! The first fitting pattern wins, and `*` fits everything.

? Type the exit code that Bash gives for a command that it cannot find.
= 127
! 126 means found, but not allowed to run.

? What is wrong with `[[$x == 1]]`?
- Numbers are not allowed
+ The space after `[[` is missing
- `==` must be `=`
! `[[` is a word of its own.
```

## Common mistakes

- **`=` without spaces in a test.** `[[ $a=b ]]` is always true.
- **Testing `$?` too late.** The `echo` between has already overwritten it.
- **`if [[ $(command) ]]`** asks whether the command **printed** something, not whether it worked.
- **No `else` for the unexpected.** An unknown value should be an error, not silence.

## In production

- **Health checks** in Docker and Kubernetes are commands, too, and only the exit code counts. `test -f /tmp/ready` is a complete readiness check. (Not `[[ ]]`, because no Bash reads the line there, unless you write `bash -c '...'`.)
- **CI systems** mark a step red if the exit code is not 0. If your script finds an error and ends with 0, the pipeline stays green.
- **Monitoring** tools in the style of Nagios use 0 for OK, 1 for warning, 2 for critical, and 3 for unknown.

## The same idea in other languages

<details>
<summary>Compare with Python, Go and Rust (skip this on the first visit)</summary>

| Language | What is different |
| --- | --- |
| [Python: decisions and loops](/programming/python/05-decisions-and-loops/) | `if` wants a value that is true or false. There, 0 counts as false. In Bash, exit code 0 is the good case |
| [Go: decisions and loops](/programming/go/03-decisions-and-loops/) | Only real true or false values are allowed, and `switch` is the `case` |
| [Rust: decisions and loops](/programming/rust/05-decisions-and-loops/) | `match` must handle every case. In Bash, you must think of the `*)` yourself |

</details>

## Oral questions

1. *What is the difference between `[ ]` and `[[ ]]`?* Strong answer: a command against part of the language; quotes, patterns, `<`; portability to `sh`. ([The old form](#the-old-form--))
2. *What does `if grep -q x file` test?* Strong answer: the exit code; 0, 1 and 2 of `grep` mean three different things. ([Look at the exit code yourself](#look-at-the-exit-code-yourself))
3. *Is `a && b || c` a short if?* Strong answer: no, c also runs if b fails; an example. ([Short forms](#short-forms--and-))
4. *How do you compare numbers, and what goes wrong?* Strong answer: `(( ))`, the alphabet in `[[ ]]`, the file in `[ ]`. ([Tests for numbers](#tests-for-numbers))
5. *Which exit codes do you give your own scripts?* Strong answer: 0, 1, 2 for wrong use, a separate one for "could not check", none above 125. ([Look at the exit code yourself](#look-at-the-exit-code-yourself))

## Cheat sheet

| Task | How |
| --- | --- |
| Did it work? | `if command; then ... else ... fi` |
| Texts | `[[ $a == "$b" ]]`, `[[ $a == *.txt ]]` |
| Empty, not empty | `[[ -z $a ]]`, `[[ -n $a ]]` |
| Numbers | `(( a >= 5 && a < 10 ))` |
| File, directory, not empty | `[[ -f $x ]]`, `[[ -d $x ]]`, `[[ -s $x ]]` |
| Not | `[[ ! -e $x ]]`, `if ! command` |
| Many cases | `case $x in a\|b) ... ;; *) ... ;; esac` |
| Or stop | `cd "$d" \|\| exit 1` |
| Last exit code | `code=$?`, directly after the command |

## Primary sources

- [Bash manual: Conditional constructs](https://www.gnu.org/software/bash/manual/bash.html#Conditional-Constructs)
- [Bash manual: Conditional expressions](https://www.gnu.org/software/bash/manual/bash.html#Bash-Conditional-Expressions)
- [Bash manual: Exit status](https://www.gnu.org/software/bash/manual/bash.html#Exit-Status)
- `help test`, `help case`

```next
Your scripts decide, and you know what `if` really asks. The file with the name `100` is gone.
At closing time, Lena counts the cups of four branches: 212, 95, 130 and 08. She lets Bash add them. "`08: value too great for base`," it answers. Since when is eight too large?
/programming/bash/06-numbers/ | Numbers
```
