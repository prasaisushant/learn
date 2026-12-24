---
title: "Project: sales report"
description: Build a complete tool from an empty file. It reads the sales of all branches, finds every faulty line, prints a table, and is checked by its own tests.
sidebar:
  label: "Project: sales report"
  order: 17
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 3 hours.*

```story
"One table," says Mira. "On the left the drinks, on top the branches. And if something is missing, I want to know it before I believe the numbers."
Lena opens an empty file. For sixteen pages, somebody gave her the first line. Now the cursor blinks, and nothing happens.
Omar puts a pencil next to the keyboard. "Do not type yet. First draw the table. Then write down three things that will go wrong."
```

```guess
? You write a program of 100 lines. When do you run it for the first time?
- When it is finished
- After the first half
+ After about five lines
! If you run it after five lines, a fault is in these five lines. After 100 lines, it can be anywhere. Small steps are not for beginners only. It is how experts are fast.
```

## The basics first

### What we build

```text title="Example run"
drink       harbour  market  station  total
chai latte       12       9       31     52
espresso         95     130      212    437
total           107     139      243    489
```

One command, `sales-report.sh DIR`. The directory has one CSV file for each branch, with the name of the branch, and in it lines such as `2026-12-18;espresso;95`.

```scene
title Four parts, and each one can be built and tested alone
a folder 0,0.6 "DIR" "one file per branch"
b eye 34,0.6 "Read" "check each line"
c box 68,0.6 "Memory" "branch and drink"
d list 100,0.6 "Print" "table or CSV"
step Look for the files, and compare them with the list of branches. | a>b "harbour.csv" blue | hi a
step Read line by line. A bad line gets a message with file, number and reason. | b>c "harbour, espresso, 95" green | hi b
step Collect the sums under a key of two parts. | | hi c
step Print. Only this part knows how the table looks. | c>d "all sums" green | hi d
```

### What can go wrong?

This list is the real plan. Write it **before** the program:

```cards
file | A branch is missing | Somebody forgot to send the file. The table must not look complete
bad | A line is broken | `closed` instead of a number, a missing column, an empty name
question | The end of the file | No line break after the last line, or a Windows line end
chart | Strange numbers | `08`, a minus, a number with a dot
person | Strange names | Two words, letters such as é
clock | It is used by a program | So results and messages must not be mixed
```

### The rules for the outside

| What | Decision |
| --- | --- |
| Arguments | `DIR`, and optionally `table` (normal) or `csv` |
| Standard output | Only the report |
| Form `table` | First line: `drink`, the branches, `total`. Then one line for each drink, and at the end a line `total`, whose last number is the sum of everything |
| Form `csv` | First line `drink;branch;cups`, then one line for each drink and branch, for example `chai latte;harbour;12`, sorted by drink. No sum |
| Order of the branches | As the names of their files, sorted by the star |
| Not sold | A drink that a branch did not sell stands there with `0`, in both forms |
| A good line | A date `YYYY-MM-DD`, a name, a whole number, and nothing behind it. Empty lines are skipped without a message |
| `branches.txt` in `DIR` | If it exists: one name per line. A name without a file `NAME.csv` is a problem |
| Error channel | One line for each problem: `file:line: reason` |
| Exit code 0 | Report complete, no problem |
| Exit code 1 | Report printed, but there were problems |
| Exit code 2 | No report: wrong usage, no directory, no usable line |

Three exit codes, because the one who calls the script has three different things to do: use it, ask somebody, or stop.

## Why this matters

You know all the pieces: quotes, loops, arrays, patterns, reading. A project is the first time that they must work **together**. It is also the kind of task that you get in an interview: "Here are some files, make a report." Most people write the loop first. The good ones ask first what a broken line should do.

## Objectives

After this page you can:

- plan a script from the outside to the inside, before the first line
- build it in small steps that run after each step
- check data completely, and name a reason for each refused line
- write a small test script, and use it while you change things

## Prerequisites

- All pages from [First script](/programming/bash/01-first-script/) to [JSON and web services](/programming/bash/16-json-and-apis/)

## Mental model

```mermaid
flowchart LR
  P["Plan: outside,<br/>problems, exit codes"] --> S["Smallest version<br/>that runs"]
  S --> T["Test"]
  T --> A["Add one thing"]
  A --> T
  T --> D["Done when each problem<br/>of the list has a test"]
```

## Step 0: something to work with

Make your own test data, with the faults in it. Never begin with real files:

```bash title="make-data.sh"
#!/usr/bin/env bash
# Makes the test data in the directory ./week
mkdir -p week
printf '%s\n' '2026-12-18;espresso;95' '2026-12-18;chai latte;12' '2026-12-19;espresso;08' > week/harbour.csv
printf '2026-12-18;espresso;130\r\n2026-12-18;chai latte;9\r\n' > week/market.csv
printf '2026-12-18;espresso;212\n\n2026-12-18;chai latte;closed\n18.12.;crème brûlée;4\n2026-12-18;crème brûlée;7' > week/station.csv
printf 'station\nharbour\nmarket\nairport\n' > week/branches.txt
```

```bash
./make-data.sh
head week/*
```

(With several files, `head` prints the name of each file between two arrows.)

```text
==> week/branches.txt <==
station
harbour
market
airport

==> week/harbour.csv <==
2026-12-18;espresso;95
2026-12-18;chai latte;12
2026-12-19;espresso;08

==> week/market.csv <==
2026-12-18;espresso;130
2026-12-18;chai latte;9

==> week/station.csv <==
2026-12-18;espresso;212

2026-12-18;chai latte;closed
18.12.;crème brûlée;4
2026-12-18;crème brûlée;7
```

Each file has one special thing in it: `08`, a Windows line end (you do not see it), and in `station.csv` an empty line, a word instead of a number, a wrong date, and no line break at the end. And `branches.txt` names a fourth branch, for which there is no file.

## Step 1: the smallest version

It reads the files, and prints what it understands. Nothing more:

```bash title="step1.sh"
#!/usr/bin/env bash
set -u
shopt -s nullglob
dir=${1:?usage: step1.sh DIR}

for file in "$dir"/*.csv; do
  branch=${file##*/}
  branch=${branch%.csv}
  while IFS= read -r line || [[ -n $line ]]; do
    echo "$branch [$line]"
  done < "$file"
done
```

```bash
./step1.sh week | cat -A
```

```text
harbour [2026-12-18;espresso;95]$
harbour [2026-12-18;chai latte;12]$
harbour [2026-12-19;espresso;08]$
market [2026-12-18;espresso;130^M]$
market [2026-12-18;chai latte;9^M]$
station [2026-12-18;espresso;212]$
station []$
station [2026-12-18;chai latte;closed]$
station [18.12.;crM-CM-(me brM-CM-;lM-CM-)e;4]$
station [2026-12-18;crM-CM-(me brM-CM-;lM-CM-)e;7]$
```

`cat -A` shows the invisible: `^M` is the Windows line end, and `M-CM-(` is how it writes the `è`. All lines are there, also the last one. This step took two minutes, and three problems of the list are visible already.

## Step 2: check, with a reason

Now the heart. What is a good line? Exactly three columns, a date, a name, a whole number.

```bash title="step2.sh"
#!/usr/bin/env bash
set -u
shopt -s nullglob
dir=${1:?usage: step2.sh DIR}

# check_line LINE: sets day, drink, n. If the line is bad, sets reason and returns 1.
check_line() {
  IFS=';' read -r day drink n _ <<< "$1"
  reason=""
  if [[ ! $day =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
    reason="not a date: ${day@Q}"
  elif [[ -z $drink ]]; then
    reason="no name of a drink"
  elif [[ ! $n =~ ^[0-9]{1,9}$ ]]; then
    reason="not a number: ${n@Q}"
  elif [[ $1 == *\;*\;*\;* ]]; then
    reason="too many columns"
  else
    n=$(( 10#$n ))
  fi
  [[ -z $reason ]]
}

for file in "$dir"/*.csv; do
  nr=0
  while IFS= read -r line || [[ -n $line ]]; do
    nr=$(( nr + 1 ))
    line=${line%$'\r'}
    [[ -n $line ]] || continue
    if check_line "$line"; then
      echo "$drink|$n"
    else
      echo "$file:$nr: $reason" >&2
    fi
  done < "$file"
done
```

```bash
./step2.sh week
```

```text
espresso|95
chai latte|12
espresso|8
espresso|130
chai latte|9
espresso|212
week/station.csv:3: not a number: 'closed'
week/station.csv:4: not a date: '18.12.'
crème brûlée|7
```

- `check_line` answers with its exit code, and puts the parts into variables. It does not use `$( )`, because this would start a process for each line, and the variables would be lost.
- `{1,9}`: at most nine digits. A number with 30 digits would be a wrong number after the calculation, without a message.
- `08` became 8.

## Step 3: remember

The key has two parts. And in a second dictionary, we remember the name of each drink that we meet. Only its keys matter. The value 1 means nothing:

```bash title="step3.sh"
#!/usr/bin/env bash
declare -A cups=() drinks=()
add() {   # add BRANCH DRINK NUMBER
  local key="$1;$2"
  cups[$key]=$(( ${cups[$key]:-0} + $3 ))
  drinks[$2]=1
}
add harbour espresso 95
add harbour espresso 8
add market "chai latte" 9
for key in "${!cups[@]}"; do echo "$key -> ${cups[$key]}"; done | sort
```

```bash
./step3.sh
```

```text
harbour;espresso -> 103
market;chai latte -> 9
```

A small file with three calls is the fastest way to test an idea. The `;` is a good separator for the key, because it cannot be inside a value: the file uses it itself.

## Step 4: print a table

How wide is a column? As wide as its longest entry. And there is a trap:

```bash title="step4.sh"
#!/usr/bin/env bash
printf '%-14s|\n' "espresso" "crème brûlée"
echo "--"
pad_right() { printf '%s%*s' "$2" "$(( $1 - ${#2} ))" ""; }
for x in "espresso" "crème brûlée"; do
  pad_right 14 "$x"; echo "|"
done
```

```bash
./step4.sh
```

```text
espresso      |
crème brûlée|
--
espresso      |
crème brûlée  |
```

`printf` counts **bytes**, and `è` has two of them. `${#x}` counts letters. So we calculate the missing spaces ourselves: `%*s` takes its width from the arguments, and prints an empty text with this width, which means only spaces. Numbers have no such problem, so they get a simple `%*d`.

## Step 5: the table, with invented numbers

The table needs three parts, and each part goes over all branches:

```boxes
title Which loop prints what?
row Header
seg drink | pad_right | gray | 2
seg a, b | for each branch | blue | 3
seg total | | gray
row Each drink
seg tea | for each drink | green | 2
seg 5, 12 | in it: for each branch | blue | 3
seg 17 | sum of the line | orange
row Last line
seg total | | gray | 2
seg 5, 14 | for each branch: its sum | blue | 3
seg 19 | sum of everything | red
```

Build it alone, with four numbers that you can add in your head:

```bash title="step5.sh"
#!/usr/bin/env bash
set -u
declare -A cups=(["a;tea"]=5 ["harbour;tea"]=12 ["harbour;cake"]=2)
branches=(a harbour)
names=(cake tea)

pad_right() { printf '%s%*s' "$2" "$(( $1 - ${#2} ))" ""; }
pad_left() { printf '%*s%s' "$(( $1 - ${#2} ))" "" "$2"; }
width() { if (( ${#1} > 5 )); then REPLY=${#1}; else REPLY=5; fi; }   # at least 5, result in REPLY

declare -A total=()
all=0

pad_right 8 drink                                     # the header
for b in "${branches[@]}"; do width "$b"; printf '  '; pad_left "$REPLY" "$b"; done
printf '  %6s\n' total

for d in "${names[@]}"; do                            # one line for each drink
  sum=0
  pad_right 8 "$d"
  for b in "${branches[@]}"; do
    n=${cups["$b;$d"]:-0}                             # nothing sold: 0
    width "$b"; printf '  %*d' "$REPLY" "$n"
    sum=$(( sum + n ))
    total[$b]=$(( ${total[$b]:-0} + n ))
  done
  printf '  %6d\n' "$sum"
  all=$(( all + sum ))
done

pad_right 8 total                                     # the last line
for b in "${branches[@]}"; do width "$b"; printf '  %*d' "$REPLY" "${total[$b]}"; done
printf '  %6d\n' "$all"
```

```bash
./step5.sh
```

```text
drink         a  harbour   total
cake          0        2       2
tea           5       12      17
total         5       14      19
```

- A column is as wide as the name of its branch, but at least 5. `width` finds this number, and leaves it in `REPLY`, a variable that people use for such results. So no child process is needed.
- `pad_left` is the brother of `pad_right`: first the spaces, then the text.
- While the inner loop prints a line, it collects two sums: `sum` for this line, and `total[$b]` for the column.

## Step 6: the whole script

Now put the pieces together. Most of it you know: `check_line` and `read_branch` are the loop of step 2, and `print_table` is step 5 with a first column that fits the longest drink. These small parts are new:

| New | What it does |
| --- | --- |
| `die`, `problem` | Two kinds of messages. `die` ends the script with code 2. `problem` only counts, and the script goes on |
| `check_missing` | Reads `branches.txt`, and asks for each name whether there is a file |
| `print_csv` | The second form: two loops, one line for each pair of drink and branch |
| `"print_$form"` | Calls `print_table` or `print_csv`. This is safe, because we have checked before that `form` is one of these two words |
| The last block | If `problems` is not 0, the exit code is 1 |

```bash title="sales-report.sh"
#!/usr/bin/env bash
# sales-report.sh DIR [table|csv]
# Adds up the sales of all branches. DIR has one file BRANCH.csv for each
# branch (day;drink;cups), and maybe branches.txt with all names we expect.
# Exit code: 0 complete, 1 report with problems, 2 no report.
set -u
shopt -s nullglob

problems=0
branches=()
declare -A cups=() drinks=()

die() { echo "sales-report: $*" >&2; exit 2; }
problem() { echo "$*" >&2; problems=$(( problems + 1 )); }

# check_line LINE: sets day, drink, n. If the line is bad, sets reason and returns 1.
check_line() {
  IFS=';' read -r day drink n _ <<< "$1"
  reason=""
  if [[ ! $day =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
    reason="not a date: ${day@Q}"
  elif [[ -z $drink ]]; then
    reason="no name of a drink"
  elif [[ ! $n =~ ^[0-9]{1,9}$ ]]; then
    reason="not a number: ${n@Q}"
  elif [[ $1 == *\;*\;*\;* ]]; then
    reason="too many columns"
  else
    n=$(( 10#$n ))
  fi
  [[ -z $reason ]]
}

# read_branch FILE BRANCH: adds all good lines to cups and drinks
read_branch() {
  local file=$1 branch=$2 line key nr=0
  local day drink n reason
  while IFS= read -r line || [[ -n $line ]]; do
    nr=$(( nr + 1 ))
    line=${line%$'\r'}
    [[ -n $line ]] || continue
    if check_line "$line"; then
      key="$branch;$drink"
      cups[$key]=$(( ${cups[$key]:-0} + n ))
      drinks[$drink]=1
    else
      problem "$file:$nr: $reason"
    fi
  done < "$file"
}

# check_missing DIR: is there a file for each name in branches.txt?
check_missing() {
  local name
  [[ -f $1/branches.txt ]] || return 0
  while read -r name || [[ -n $name ]]; do
    name=${name%$'\r'}
    if [[ -n $name && ! -f $1/$name.csv ]]; then
      problem "$1/branches.txt: no file for $name"
    fi
  done < "$1/branches.txt"
}

pad_right() { printf '%s%*s' "$2" "$(( $1 - ${#2} ))" ""; }
pad_left() { printf '%*s%s' "$(( $1 - ${#2} ))" "" "$2"; }
width() { if (( ${#1} > 5 )); then REPLY=${#1}; else REPLY=5; fi; }

print_table() {
  local d b n sum all=0 wide=5
  local -A total=()
  for d in "${names[@]}"; do (( ${#d} > wide )) && wide=${#d}; done

  pad_right "$wide" drink
  for b in "${branches[@]}"; do width "$b"; printf '  '; pad_left "$REPLY" "$b"; done
  printf '  %6s\n' total

  for d in "${names[@]}"; do
    sum=0
    pad_right "$wide" "$d"
    for b in "${branches[@]}"; do
      n=${cups["$b;$d"]:-0}
      width "$b"; printf '  %*d' "$REPLY" "$n"
      sum=$(( sum + n ))
      total[$b]=$(( ${total[$b]:-0} + n ))
    done
    printf '  %6d\n' "$sum"
    all=$(( all + sum ))
  done

  pad_right "$wide" total
  for b in "${branches[@]}"; do width "$b"; printf '  %*d' "$REPLY" "${total[$b]}"; done
  printf '  %6d\n' "$all"
}

print_csv() {
  local d b
  echo "drink;branch;cups"
  for d in "${names[@]}"; do
    for b in "${branches[@]}"; do echo "$d;$b;${cups["$b;$d"]:-0}"; done
  done
}

# ---- here it begins ----
(( $# == 1 || $# == 2 )) || die "usage: sales-report.sh DIR [table|csv]"
dir=${1%/} form=${2:-table}
[[ $form == table || $form == csv ]] || die "unknown form: $form"
[[ -d $dir ]] || die "no such directory: $dir"

for file in "$dir"/*.csv; do
  branch=${file##*/}
  branch=${branch%.csv}
  branches+=("$branch")
  if [[ -r $file ]]; then read_branch "$file" "$branch"; else problem "$file: cannot read"; fi
done
check_missing "$dir"
(( ${#drinks[@]} > 0 )) || die "no usable line in $dir"

mapfile -t names < <(printf '%s\n' "${!drinks[@]}" | sort)
"print_$form"

if (( problems > 0 )); then
  echo "sales-report: $problems problems, the report is not complete" >&2
  exit 1
fi
```

```bash
./sales-report.sh week
echo "exit code $?"
```

```text
week/station.csv:3: not a number: 'closed'
week/station.csv:4: not a date: '18.12.'
week/branches.txt: no file for airport
drink         harbour  market  station   total
chai latte         12       9        0      21
crème brûlée        0       0        7       7
espresso          103     130      212     445
total             115     139      219     473
sales-report: 3 problems, the report is not complete
exit code 1
```

Read the script from the bottom to the top. The last part is a summary of the whole thing. Some details:

- `"print_$form"` starts `print_table` or `print_csv`. This is safe only because `form` was checked before.
- `read_branch` declares `day`, `drink`, `n` and `reason` as local. `check_line` sets them. In Bash, a function that is called sees the local variables of its caller.
- The messages come from the program, the numbers from the report. Try `2>/dev/null` and `>/dev/null` to see each alone.

## Step 7: is it right?

A table looks right very quickly. Count again **with another tool**, that does not share the thinking of your script:

```bash
awk -F';' '$1 ~ /^2026-/ { sum += $3 } END { print sum }' week/*.csv
./sales-report.sh week 2>/dev/null | awk 'END { print $NF }'
```

```text
473
473
```

(`$1 ~ /^2026-/` asks whether column 1 fits the pattern between the slashes. For `awk`, a text such as `closed` counts as 0.) Then a small test script. It has one function, `is`, and one line for each problem on our list:

```bash title="test.sh"
#!/usr/bin/env bash
# test.sh: tests sales-report.sh. Each test makes its own small directory.
tool=$PWD/sales-report.sh
good=0 bad=0
cd "$(mktemp -d)" || exit 1

is() {   # is WHAT EXPECTED GOT
  if [[ $2 == "$3" ]]; then
    good=$(( good + 1 ))
  else
    bad=$(( bad + 1 ))
    printf 'WRONG: %s\n  expected %q\n  got      %q\n' "$1" "$2" "$3"
  fi
}
one() { printf '%b' "$2" > "$1.csv"; }  # one BRANCH CONTENT. %b makes line breaks from \n
sum() { "$tool" . 2>/dev/null | awk 'END { print $NF }'; }

one a '2026-01-01;tea;08\n2026-01-02;tea;2'
is "08 and no line break at the end" 10 "$(sum)"
one a '2026-01-01;tea;5\r\n'
is "Windows line end" 5 "$(sum)"
one a '2026-01-01;tea;5\n2026-01-01;tea;-3\n'
is "a minus is refused" "./a.csv:2: not a number: '-3'" "$("$tool" . 2>&1 >/dev/null | head -n 1)"
"$tool" . > /dev/null 2>&1
is "problems give code 1" 1 $?
one a '2026-01-01;tea;5\n'; printf 'a\nb\n' > branches.txt
is "missing branch" "./branches.txt: no file for b" "$("$tool" . 2>&1 >/dev/null | head -n 1)"
rm branches.txt; one a '2026-01-01;crème brûlée;5\n'
is "strange name, and only the report on the output" $'drink;branch;cups\ncrème brûlée;a;5' "$("$tool" . csv)"
one a 'nothing\n'
"$tool" . > /dev/null 2>&1
is "no usable line gives code 2" 2 $?

echo "$good good, $bad bad"
(( bad == 0 ))
```

```bash
./test.sh
```

```text
7 good, 0 bad
```

Now you may change the script without fear. Break something on purpose, for example remove `10#`, and look at what the tests say. A test that never fails, no matter what you do, tests nothing.

## The Monday report

Mira gets her table, and above it three messages. She reads them first. "The airport did not send anything," she says and takes the phone. That is the moment for which you wrote the script.

And she asks: "Can Tom's script do this, too? Tell me that a branch is missing?" Lena looks at line 16. `for f in "$src"/*.csv`. Whatever is there. What is not there, nobody misses.

## Exercises

**Recall**

1. Why does this script have three exit codes?
2. Why does `check_line` not print its result, but set variables?
3. What is a test that never fails good for?

**Apply**

4. Extend the script: with the environment variable `ONLY_DAY=2026-12-18`, it counts only this day.
5. Print the CSV form and make a list of the sums per drink from it, with `awk`.
6. Add a test for the CSV form to `test.sh`.

**Troubleshoot**

7. A branch has the name `old town`. Which places in the script would break without quotes?
8. A colleague writes `problem "..." | tee log`. The number of problems stays 0. Why?
9. The table is shifted for `crème brûlée` when the script runs from `cron`, but not by hand. What is different there?

**Design**

10. The files grow to 5 million lines each. What do you change, and what stays?
11. Mira wants to ignore broken lines "if there are only a few". What do you answer, and how would you build it?
12. Two people send the same file twice, `market.csv` and `market (1).csv`. How could the script notice it?

<details>
<summary>Solutions</summary>

1. The caller has three different reactions: use the report, use it with care, or stop.
2. With `$( )`, it would be a child process: slow for each line, and its variables would be lost.
3. For nothing. You must have seen it fail once.
4. In `read_branch`, after the check: `[[ -z ${ONLY_DAY:-} || $day == "$ONLY_DAY" ]] || continue`. And a check of the variable itself at the beginning.
5. ```bash
   ./sales-report.sh week csv 2>/dev/null |
     awk -F';' 'NR > 1 { s[$1] += $3 } END { for (d in s) print s[d], d }' | sort -rn
   ```

   ```text
   445 espresso
   21 chai latte
   7 crème brûlée
   ```

6. `is "csv" $'drink;branch;cups\ntea;a;5' "$("$tool" . csv 2>/dev/null)"`, after a line `one a '2026-01-01;tea;5\n'`.
7. `read_branch $file $branch`, `for b in ${branches[@]}`, `done < $file` (Bash refuses this one with "ambiguous redirect"), and the arguments of `printf`.
8. Each part of a pipe runs in a child process. `problems` was counted there, and was lost.
9. The language settings. In `cron`, there is often no `LANG`, so `${#x}` counts bytes, too. `export LC_ALL=C.UTF-8` in the script.
10. The reading and adding goes into one `awk` that prints sums and messages. The plan, the exit codes, the table and the tests stay. This is why the parts were separated.
11. "Few" is a number, so ask her for it. For example: up to 1 percent of the lines gives code 0, but the message always appears. Never without a message.
12. Compare the content: `sha256sum *.csv | sort | uniq -w 64 -D` shows files with the same checksum (`-w 64` compares only the first 64 characters, `-D` prints all duplicates). Or refuse all files that are not in `branches.txt`.

</details>

## Demo lab

Files are in
[`labs/programming/bash/17-sales-report`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/17-sales-report), on your computer `/labs/17-sales-report` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Close this page and write the script again, from the table "The rules for the outside". Look only if you are stuck for more than ten minutes. Yours may look completely different inside.

1. Write `~/bash/sales-report.sh`.
2. Check it: `bash /labs/17-sales-report/check.sh ~/bash/sales-report.sh`. Expected: `10 of 10 correct`.

The check looks at the numbers, at the exit codes, and at whether the messages contain `file:line:`. It does not look at spaces in the table, and not at your words.

## Break-fix scenario

Time limit: 20 minutes. A colleague made the script "faster". It is `broken.sh`, and it should print the sum for each branch.

```bash title="broken.sh"
#!/usr/bin/env bash
declare -A sum
for f in $1/*.csv; do
  b=$(basename $f .csv)
  grep -v closed $f | while IFS=';' read -r day drink n; do
    sum[$b]=$(( sum[$b] + n ))
  done
  echo "$b: ${sum[$b]}" 2>/dev/null
done
exit 0
```

**What Lena reports:** "For every branch, there is a name and then nothing. There are also strange messages, but nobody saw them, because the exit code is 0."

```bash
./broken.sh week > b.log 2>&1; echo "code $?"
cat -v b.log
```

```text
code 0
./broken.sh: line 6: 08: value too great for base (error token is "08")
harbour: 
./broken.sh: line 6: 130^M: arithmetic syntax error: invalid arithmetic operator (error token is "^M")
market: 
station:
```

(`cat -v` makes invisible characters visible.)

<details>
<summary>Solution</summary>

1. The loop stands behind a pipe, so `sum` is lost with the child process.
2. `08` is read as an octal number. `10#`.
3. The Windows line end is in `n`. This is the message about the market: `^M` is the visible form of `\r`. `10#` alone does not help here, the `\r` must be cut off first.
4. `$1` and `$f` have no quotes.
5. The last line of a file without a line break: here `grep` repairs it by accident, because it adds the missing one. If somebody removes the `grep`, the fault comes back.
6. `exit 0` hides everything, and `2>/dev/null` stands where no error can happen.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
shopt -s nullglob
bad=0
for f in "$1"/*.csv; do
  b=${f##*/}
  b=${b%.csv}
  sum=0
  while IFS=';' read -r _ _ n || [[ -n $n ]]; do
    n=${n%$'\r'}
    if [[ $n =~ ^[0-9]+$ ]]; then
      sum=$(( sum + 10#$n ))
    elif [[ -n $n ]]; then
      echo "$f: not a number: ${n@Q}" >&2
      bad=$(( bad + 1 ))
    fi
  done < "$f"
  echo "$b: $sum"
done
(( bad == 0 ))
```

```bash
./fixed.sh week; echo "exit code $?"
```

```text
harbour: 115
market: 139
week/station.csv: not a number: 'closed'
station: 223
exit code 1
```

(The station has 4 more than in our report, because this short version does not check the date.)

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do you write first in a project?
- The loop
+ What comes in, what goes out, and what can go wrong
- The tests for the colours
! The outside decides about the inside.

? A line is broken. What does a good report do?
- It skips the line silently
+ It names file, line and reason, and changes the exit code
- It ends at once in every case
! The reader must be able to find and judge it.

? Where do messages about problems go?
- To the standard output, below the table
+ To the error channel
- Only into a file
! So the report can be used by another program.

? `printf '%-10s'` with the text `crème`. What goes wrong?
+ It counts bytes, so one space is missing
- It cuts the text
- It prints a question mark
! `è` has two bytes.

? Type the form that prints N spaces with `printf`, if N is an argument.
= %*s
! `printf '%*s' 5 ""` prints five spaces.

? Why is `10#` in front of a number from a file?
+ `08` would be an error otherwise
- It makes ten digits
- It rounds
! A leading zero means octal for Bash.

? How do you find out if your sums are right?
- Run the script twice
+ Calculate once with another tool
- Look at the table for a long time
! The same script makes the same fault twice.

? A script knows only the files that are there. What does it need to notice a missing one?
- More memory
+ A list of what should be there
- The option `nullglob`
! Without an expectation, nothing can be missing.

? `"print_$form"` starts a function by its name. When is this safe?
+ When `form` was checked against a fixed list
- Always
- When it stands in quotes
! Otherwise, somebody else chooses what runs.

? You removed `10#`, and all tests are still good. What does this tell you?
- `10#` was not necessary
+ A test is missing
- The tests are too slow
! Every rule in the script should have a test that fails without it.
```

## Common mistakes

- **Everything in one loop.** Reading, checking, adding and printing mixed. Then every change touches everything.
- **Testing only with good data.** It proves that good data are good.
- **Messages for the author.** `error in line 47` helps only you. `station.csv:3: not a number: 'closed'` helps the one who can repair it.
- **Building too much.** Colours, options and a configuration file for a report that one person reads.

## In production

- **Reports are contracts.** As soon as somebody reads the CSV form with a program, you may not change its columns any more. Add new ones only at the end.
- **"Not complete" is information.** Many monitoring systems show a third state besides good and bad. Your exit code 1 is this state.
- **The next step** would be a table in a database, and a query. Bash is good until about here.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: disk report](/programming/go/15-project-disk-report/) | The same way to work: smallest version, steps, tests |
| [Rust: log analyser](/programming/rust/27-project-log-analyser/) | Bad lines are values of their own type, and the compiler makes you handle them |

## Oral questions

1. *Tell me how you begin with a new script.* Strong answer: outside, problems, test data, smallest version. ([What can go wrong?](#what-can-go-wrong))
2. *What do you do with broken input?* Strong answer: reason, place, counter, exit code, never silent, stop or go on as a decision. ([Step 2](#step-2-check-with-a-reason))
3. *How do you know that a sum is right?* Strong answer: small data that you can calculate in your head, a second tool. ([Step 7](#step-7-is-it-right))
4. *How do you test a shell script without any tools?* Strong answer: a function that compares, own directory, one test per problem, exit code. ([Step 7](#step-7-is-it-right))
5. *What would you change for a thousand times more data?* Strong answer: reading in one process, the rest stays; then a database. ([Exercises](#exercises))

## Cheat sheet

| Task | How |
| --- | --- |
| Reason in a variable | `reason="..."`, then `[[ -z $reason ]]` as the last line |
| Counter that is safe | `n=$(( n + 1 ))` |
| Key with two parts | `m["$a;$b"]` |
| Column with letters such as é | `printf '%s%*s' "$x" "$(( w - ${#x} ))" ""` |
| Message | `file:line: reason` on the error channel |
| Function by name | `"print_$form"`, after a check |
| Compare two results | A second tool, for example `awk` |

## Primary sources

- [GNU coding standards: format of error messages](https://www.gnu.org/prep/standards/html_node/Errors.html)
- [Bash manual](https://www.gnu.org/software/bash/manual/bash.html)

```next
A tool of your own, with tests. Mira hangs the first table on the wall.
Then comes the night in which the disk is full. The script writes half a file, copies the half over the good one, and says `done`. Every single command had shouted for help. Nobody stopped.
/programming/bash/18-errors/ | Errors
```
