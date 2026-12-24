---
title: "Project: the last lines of friday.sh"
description: Understand an unknown script without risk, write down its behaviour as tests, find its faults, replace it, and decide whether Bash is still the right tool.
sidebar:
  label: "Project: friday.sh"
  order: 39
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3 and Bats 1.13. Time: about 3 hours.*

```story
The old server `beans` makes noises that a server should not make. On Monday, a new one arrives. Everything has been moved: the reports, the backups, the queue. One file is left.
"Just don't take it with you," says somebody. "Nobody knows what it is for."
"It is important," says Mira. "It says so on it."
Lena puts the cup down. "Then let us find out today," she says. "All 34 lines."
```

```guess
? You inherit an unknown script which has run every week for years. What do you do first?
- Write it again, cleaner
- Switch it off, and see who complains
+ Read it and write down what it does, before changing anything
! Whoever writes it again without understanding it also throws away the things that nobody has written down. And "see who complains" is sometimes right, but not as the first step, and never on the last day of the old server.
```

## The basics first

### The archaeologist's rule

Whoever digs up an old house does not begin with the excavator. They look, take photos, number each stone, and only then touch something. With an old script, it is the same:

| | |
| --- | --- |
| **1. Look,** without running it | What does it read, write, call, delete? |
| **2. Run it where nothing can happen** | A copy, invented data, no network |
| **3. Take photos** | Tests that record what it does today, right or wrong |
| **4. Make a list** | What is strange? What is a fault, and what is a purpose? |
| **5. Ask people** | Only they know what is wanted |
| **6. Replace it,** one thing at a time | With the photos next to it |

In the profession, these photos have a name: **characterization tests**. They do not say what is right. They say what **is**.

:::tip[First visit?]
Take the file from the lab folder and try to explain each line aloud before you read step 2. Everything in it was in this course. Whatever you cannot explain, the table tells you where to look.
:::

## Why this matters

Most of the scripts in your working life will not be written by you. They lie on servers, without a description, by people who have left. "Do not touch, it runs" is a natural reaction. But then, one day, the server dies, and it becomes your problem in one night instead of in one quiet afternoon.

With the method of this page, you can take over any script. It is the real final exam of this course.

## Objectives

After this project you can:

- judge an unknown script without running it
- run it in a place where it can do no harm
- write down its behaviour as tests
- tell faults from purposes, and know whom to ask
- replace it step by step, with a comparison and a way back
- decide between repairing, writing again, and another language

## Prerequisites

- The whole course. Above all [Debugging](/programming/bash/22-debugging/), [Test scripts](/programming/bash/23-testing/), and [Security](/programming/bash/32-security/)

## Mental model

```mermaid
flowchart LR
  O["Old script"] --> T["Tests: what is"]
  T --> L["List: faults and purposes"]
  L --> P["People decide"]
  P --> N["New script"]
  T --> N
  N --> S["Both side by side for some weeks"]
  S --> R["Switch, keep the old one"]
```

## Step 1: look, without running it

Four questions, before you type its name for the first time:

```bash
old=/labs/friday/friday.sh
bash -n "$old" && echo "syntax: ok"
grep -nE '\b(rm|mv|cp|dd|chmod|chown|curl|wget|ssh|mail|sudo|eval|source)\b|>' "$old" | cut -c1-70
(cd /labs/friday && shellcheck -f gcc friday.sh); echo "shellcheck: code $?"
```

```text
syntax: ok
8:say() { printf '%(%H:%M)T %s\n' -1 "$*" >&2; }
10:exec 9> "$out.lock"
13:trap 'rm -f "$tmp"' EXIT
25:printf 'Saturday special: %s. Half price!\n' "${least#*$'\t'}" > "$
31:  03-14) for c in "${x[@]}"; do printf "\\x$(printf %x "$c")"; done
34:mv "$tmp" "$out" && say "ok"
friday.sh:17:25: warning: day appears unused. Verify use (or export if used externally). [SC2034]
friday.sh:31:40: note: Don't use variables in the printf format string. Use printf '..%s..' "$foo". [SC2059]
shellcheck: code 1
```

1. **What does it change?** Only `$out`, `$out.lock` and `$tmp`. All of them come from line 7, so from the second argument.
2. **What does it delete?** Only its own temporary file.
3. **Does it talk to others?** No `curl`, no `ssh`, no `mail`.
4. **Who starts it, and who reads the result?** The script does not know this. `crontab -l`, `systemctl list-timers`, `grep -r friday /etc`, and Mira. ("The board? Yes, the screen above the counter shows a file. Always has.")

ShellCheck has two remarks. `day` is read and never used (harmless, `_` would say it better), and a variable stands in the pattern of `printf` (here on purpose, you will see in line 31). No missing quotes, no syntax error. But this does not mean that the script is **right**: ShellCheck knows the language, not the café.

Tom was kind to you: with two arguments, one can run it on data that do not matter. If a script does not offer this, use a container without a network (`docker run --rm -it --network none ...`), with a copy of the data.

## Step 2: all 34 lines

```bash
cat -n /labs/friday/friday.sh
```

```text
     1	#!/usr/bin/env bash
     2	# friday.sh - runs every Friday. Do not ask. It is important. T.
     3	set -o pipefail
     4	shopt -s nullglob
     5	
     6	src=${1:-/srv/cup/sales}
     7	out=${2:-/srv/cup/board.txt}
     8	say() { printf '%(%H:%M)T %s\n' -1 "$*" >&2; }
     9	
    10	exec 9> "$out.lock"
    11	flock -n 9 || { say "already running"; exit 75; }
    12	tmp=$(mktemp "$out.XXXXXX") || exit 1
    13	trap 'rm -f "$tmp"' EXIT
    14	
    15	declare -A n
    16	for f in "$src"/*.csv; do
    17	  while IFS=';' read -r day drink cups _; do
    18	    [[ $cups =~ ^[0-9]+$ ]] || continue
    19	    (( n[$drink] += cups ))
    20	  done < "$f"
    21	done
    22	(( ${#n[@]} )) || { say "no sales"; exit 1; }
    23	
    24	least=$(for d in "${!n[@]}"; do printf '%d\t%s\n' "${n[$d]}" "$d"; done | sort -n | head -n 1)
    25	printf 'Saturday special: %s. Half price!\n' "${least#*$'\t'}" > "$tmp"
    26	
    27	x=(69 118 101 114 121 32 100 114 105 110 107 32 100 101 115 101 114
    28	     118 101 115 32 111 110 101 32 103 111 111 100 32 100 97 121 46 32
    29	     84 46)
    30	case $(date +%m-%d) in
    31	  03-14) for c in "${x[@]}"; do printf "\\x$(printf %x "$c")"; done >> "$tmp" ;;
    32	esac
    33	
    34	mv "$tmp" "$out" && say "ok"
```

| Lines | What | Where you learned it |
| --- | --- | --- |
| 1 | Run by Bash | [First script](/programming/bash/01-first-script/) |
| 3 | A pipeline fails if any part fails | [Streams](/programming/bash/08-streams/) |
| 4 | A pattern without a hit becomes nothing | [Loops](/programming/bash/07-loops/) |
| 6, 7 | Two arguments with defaults | [Variables](/programming/bash/02-variables/), [Input](/programming/bash/04-input-and-arguments/) |
| 8 | Messages with the time, to the error channel | [Functions](/programming/bash/09-functions/) |
| 10, 11 | A lock with the door number 9. Code 75: try later | [Safe changes](/programming/bash/21-safe-changes/) |
| 12, 13 | A temporary file next to the target, tidied up at the end | [Clean up](/programming/bash/19-clean-up-and-signals/) |
| 15 | An associative array: for each drink a number | [Lists](/programming/bash/13-arrays/) |
| 16 to 21 | Read each file, line by line, check for digits, add up | [Reading data](/programming/bash/14-reading-data/), [Patterns](/programming/bash/12-patterns/), [Numbers](/programming/bash/06-numbers/) |
| 22 | Nothing in the array: stop | [Lists](/programming/bash/13-arrays/) |
| 24 | "number, tab, name" for each one, sort, take the first: the **smallest** | [Text tools](/programming/bash/15-text-tools/) |
| 25 | Cut off everything up to the tab. The name is left | [Text](/programming/bash/10-text/) |
| 27 to 29 | 37 characters, written as numbers | [Lists](/programming/bash/13-arrays/) |
| 30 to 32 | Only on 14 March: print them behind it | [Decisions](/programming/bash/05-decisions/) |
| 34 | Put the finished file in place, in one step | [Safe changes](/programming/bash/21-safe-changes/) |

So in one sentence: **each Friday, it looks for the drink that has sold least in all branches, and puts it on the Saturday board at half price.** And on one day of the year, it says something more.

Now you may look. A fake `date` in the `PATH` makes it 14 March:

```bash
mkdir -p fake
printf '#!/bin/sh\necho 03-14\n' > fake/date; chmod +x fake/date
/labs/friday/friday.sh /labs/friday/sales today.txt 2> /dev/null
PATH=$PWD/fake:$PATH /labs/friday/friday.sh /labs/friday/sales march.txt 2> /dev/null
cat today.txt; echo "-- on 14 March"; cat march.txt; echo
```

```text
Saturday special: chai latte. Half price!
-- on 14 March
Saturday special: chai latte. Half price!
Every drink deserves one good day. T.
```

*Every drink deserves one good day. T.*

Lena reads it aloud. Mira says nothing for quite a while. We will come back to this.

## Step 3: photos

Now write down what it does, as tests. `SCRIPT` says which script is tested. So the same tests can run against the old one and later against the new one:

```bash title="friday.bats"
#!/usr/bin/env bats
setup() {
  cd "$BATS_TEST_TMPDIR" || return
  mkdir in fake
  printf '#!/bin/sh\necho "${FAKE_DAY:-06-15}"\n' > fake/date
  chmod +x fake/date
  PATH=$PWD/fake:$PATH
}
sales() { printf '%s\n' "$@" > in/a.csv; }        # sales LINE...

@test "the drink with the fewest cups goes on the board" {
  sales "d;tea;5" "d;latte;3" "d;tea;1"
  run "$SCRIPT" in board
  [ "$status" -eq 0 ]
  [ "$(cat board)" = "Saturday special: latte. Half price!" ]
}
@test "all files are added up" {
  sales "d;tea;5" "d;latte;3"
  echo "d;latte;9" > in/b.csv
  run "$SCRIPT" in board
  [ "$(cat board)" = "Saturday special: tea. Half price!" ]
}
@test "equal numbers: the first one in the alphabet" {
  sales "d;tea;5" "d;latte;5"
  run "$SCRIPT" in board
  [ "$(cat board)" = "Saturday special: latte. Half price!" ]
}
@test "no sales: code 1, and the old board stays" {
  echo old > board
  run "$SCRIPT" in board
  [ "$status" -eq 1 ]
  [ "$(cat board)" = old ]
}
@test "14 March has a second line" {
  sales "d;tea;5"
  FAKE_DAY=03-14 run "$SCRIPT" in board
  [ "$(tail -n 1 board)" = "Every drink deserves one good day. T." ]
}
@test "a second one at the same time: code 75" {
  sales "d;tea;5"
  exec 7> board.lock; flock 7
  run "$SCRIPT" in board
  [ "$status" -eq 75 ]
}
```

```bash
SCRIPT=/labs/friday/friday.sh bats friday.bats
```

```text
1..6
ok 1 the drink with the fewest cups goes on the board
ok 2 all files are added up
ok 3 equal numbers: the first one in the alphabet
ok 4 no sales: code 1, and the old board stays
ok 5 14 March has a second line
ok 6 a second one at the same time: code 75
```

The third test is interesting. Nobody has ever decided that `latte` wins if both are equal. It just happens, because `sort` compares the whole line. Write it down anyway. Maybe somebody relies on it.

## Step 4: the list

During the course, you have collected faults. Seven of them can be shown on small data. (The table below has more rows: number 8 only shows if you count the files, and 9 and 10 are the special itself.)

```bash title="faults.sh"
#!/usr/bin/env bash
try() {                       # try TITLE DATA
  mkdir -p t; printf "$2" > t/a.csv; echo "(old board)" > board
  /labs/friday/friday.sh t board > /dev/null 2>&1
  printf '%-34s code %s  %s\n' "$1" "$?" "$(cat board)"
}
try "1. tea 9, latte 08"              'd;tea;9\nd;latte;08\n'
try "2. tea 3 and 9 (no line end)"    'd;latte;5\nd;tea;3\nd;tea;9'
try "3. from Windows"                 'd;tea;5\r\nd;latte;3\r\n'
try "4. a drink without a name"       'd;;1\nd;tea;5\n'
try "5. a drink called @"             'd;@;1\nd;tea;5\n'
echo "6. rights of the board:            $(rm board; /labs/friday/friday.sh t board 2> /dev/null; stat -c %a board)"
echo "(old board)" > board
(trap '' XFSZ; ulimit -f 0; /labs/friday/friday.sh t board > /dev/null 2>&1); code=$?
echo "7. no space on the disk            code $code  [$(cat board)]"
```

```bash
./faults.sh
```

```text
1. tea 9, latte 08                 code 0  Saturday special: tea. Half price!
2. tea 3 and 9 (no line end)       code 0  Saturday special: tea. Half price!
3. from Windows                    code 1  (old board)
4. a drink without a name          code 0  Saturday special: tea. Half price!
5. a drink called @                code 0  Saturday special: @. Half price!
6. rights of the board:            600
7. no space on the disk            code 0  []
```

(Number 7: `ulimit -f 0` forbids the script to write anything into files, which behaves like a full disk. `trap '' XFSZ` hands down that the signal for it is ignored, so that `printf` gets an error instead of dying.)

| | What happens | Fault or purpose? | Decision |
| --- | --- | --- | --- |
| 1 | `08` is a wrong octal number, the line is lost, latte does not appear at all | Fault | 8 is 8 |
| 2 | The last line without a line break is lost: tea has 3 instead of 12 | Fault | Read it |
| 3 | With line ends from Windows, `3\r` is no number: "no sales" | Fault, but it stops at least | Remove `\r` |
| 4, 5 | Nameless things land in the count, or on the board | Fault | Skip, and **count** what was skipped |
| 6 | Only the owner may read the board. A job from an old crontab changes it a minute later | Fault with a plaster on it | 644, and then the other job can go |
| 7 | "ok" and an empty board | The worst one: wrong, and proud of it | Check each writing |
| 8 | A missing branch is not noticed | Mira decides: board yes, but with a warning | A message in the log, if there are fewer than 4 files |
| 9 | The special is always the drink that nobody wants | **Purpose** | Stays |
| 10 | 14 March | **Purpose** | Stays. But written so that one can read it |

Two of these entries, 9 and 10, look like faults to a stranger. "It is obviously wrong, one advertises what sells well!" Whoever had written it again without asking would have removed the only thing that mattered to Tom.

And something that is **no** fault: we tried to smuggle in a command through the name of a drink, such as `a[$(touch HACKED)]`, because line 19 uses it in arithmetic. In Bash 5.3 it does not run. The name even appears on the board. But whether older versions are as careful, one should not have to know. The new script lets only real names through the door.

## Step 5: the new one

You will write it in the lab. Three pieces of advice before:

1. **Not better, but the same.** First the old behaviour, tests green. Then one fault after the other: write the test, see it fail, repair.
2. **Turn riddles into sentences.** The 37 numbers become a normal text, with a comment that says why.
3. **Keep the outside.** The same arguments, the same codes, the same file. The clock, the screen above the counter and the people do not have to learn anything.

If you want to try it before you see the solution, now is the moment: [to the lab](#demo-lab).

## Step 6: side by side

The new one is ready, and the tests are green. Do not switch yet. Real data have more fantasy than you. Let both run for some weeks, the old one as before, the new one into another file, and compare:

```bash title="compare.sh"
#!/usr/bin/env bash
# compare.sh OLD NEW SOURCE: do both come to the same result?
set -uo pipefail
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
"$1" "$3" "$tmp/old" 2> /dev/null; a=$?
"$2" "$3" "$tmp/new" 2> "$tmp/messages"; b=$?
if (( a == b && a != 0 )); then              # nothing was compared, so do not say "the same"
  echo "NO BOARD from both (code $a). The new one says:"
  sed 's/^[0-9:]* /  /' "$tmp/messages"
  exit "$a"
fi
if (( a == b )) && diff "$tmp/old" "$tmp/new"; then
  echo "the same: $(head -n 1 "$tmp/new")"
else
  echo "DIFFERENT (codes $a and $b). The new one says:"
  sed 's/^[0-9:]* /  /' "$tmp/messages"
fi
```

```bash
mkdir -p week1 week2
cp /labs/friday/sales/*.csv week1; cp /labs/friday/sales/*.csv week2
printf '2026-12-18;mint tea;17\n2026-12-18;chai latte;64' >> week2/market.csv
./compare.sh /labs/friday/friday.sh ./special.sh week1
./compare.sh /labs/friday/friday.sh ./special.sh week2
```

```text
the same: Saturday special: chai latte. Half price!
1c1
< Saturday special: chai latte. Half price!
---
> Saturday special: mint tea. Half price!
DIFFERENT (codes 0 and 0). The new one says:
  1 bad lines skipped
  ok: mint tea
```

In the second week, the market has sold 64 chai lattes more, and the last line has no line break. Tom's script does not see them. (The bad line that the new one has skipped is another one: `chai latte;closed`, from the airport. It is there every week.) The difference is not a fault of the new one. **Look at each difference, and be able to explain it.** Only then switch.

Then replace it like each release: the new one next to the old one, a link, a way back. The old one stays in Git, forever, with one sentence about what it was.

**Does really nobody call the old one any more?** Do not guess, measure. Let the old script write one line into the system log at each start:

```bash norun
logger -t friday-old "started by $USER, parent: $(ps -o args= -p "$PPID")"
```

(`$PPID` is the number of the process that has started the script, and `ps -o args=` shows its command line.) Wait longer than the longest rhythm in the house, so at least over the end of a month. If the log stays empty, rename the old script for some more weeks. If nobody shouts, delete it.

## Step 7: when is Bash the wrong tool?

"Should I have written it in Python?" asks Lena. A fair question, at the end of a Bash course.

| Bash fits if | Take another language if |
| --- | --- |
| It connects **programs**: call, check, go on | It calculates and decides a lot itself |
| Data are lines and columns | Data are nested: lists in lists, big JSON |
| It fits on two or three pages | It grows, and several people work on it |
| It must run where nothing else is installed | It needs libraries: cloud, databases, web |
| Processes start in seconds, not in milliseconds | It must do thousands of things per second |

Signs in your own code that you have reached the border:

- You simulate a structure (`"$name|$price|$branch"` in an array).
- You need numbers with decimals everywhere.
- Half of the lines are checks for strange characters.
- You are afraid of changing something.

`friday.sh`? 34 lines, columns, add up, write a file. **Bash is right.** The [queue](/programming/bash/38-project-job-queue/) with its 150 lines is at the border: right for one computer, a good exercise, and the next wish ("on two servers, please") would be the moment to change.

And also then, you do not lose anything. Exit codes, streams, signals, quoting, atomic changes: each language has them, only with other names. See [choosing a language for a task](/programming/python/31-choosing/) in the Python course.

## The good day

"14 March," says Mira. She gets up, and comes back with a frame from the wall next to the kitchen. You have saved this photo: her grandmother, in 1961, in front of the door. She turns it over. On the back, in blue ink: *14 March. Opening.*

"She told this story each year on that day," says Mira. "On the first evening, everything on the board had been sold. Coffee, cocoa, cake. Only nobody had wanted the mint tea, not one. She was so sorry for it that she wrote *Tomorrow half price* next to it. And on the next day, the whole street drank mint tea."

"And Tom?"

"Tom sat right there, with his computer, and listened. I thought he was not listening."

Lena looks at line 24 once more, `sort -n | head -n 1`, and now she sees what it does if one lets it run for years. The drink that nobody wants is cheap on Saturday, so people try it. Then it is no longer the last one. The next week, it is another one's turn. It is not advertising. It is a line in which everybody comes to the front once.

She opens the new script and writes the comment above the message. It is the best comment of the whole repository. Then she deletes `# Do not ask`.

## Exercises

**Recall**

1. What is a characterization test, and how does it differ from an ordinary one?
2. Which four questions do you ask before you run an unknown script for the first time?
3. Why do the old and the new one run side by side for some time?

**Apply**

4. Find out for the drinks in `/labs/friday/sales` how many cups the last and the second-last have. How many more must the last one sell, so that the special changes?
5. The new script warns if a file is missing. But a branch could also send an empty file. Add a warning for this.
6. Turn "Bash" into numbers like Tom, and back again. (`od -An -tu1` prints each byte as a number: `-An` leaves out the positions at the left, `-tu1` means "as numbers without a sign, one byte each".)

**Troubleshoot**

7. Your tests are green for the old and the new one, but in the first real week the results differ. What does this say about the tests?
8. The old script has a line that seems to be useless: `sleep 7`. What do you do?
9. After the switch, the board is empty on the first Friday. What do you do first?

**Design**

10. You take over 60 scripts from a colleague who leaves in two weeks. What do you do with these two weeks?
11. When is "repair" better than "write again"?
12. What do you write at the top of your scripts, so that nobody has to dig them up one day?

<details>
<summary>Solutions</summary>

1. It records what the program does, not what it should do. If it fails, it says "something is different", not "something is wrong".
2. What does it change, what does it delete, whom does it talk to, and who starts it and reads the result?
3. Because real data have cases which nobody has thought of. Each difference is explained before one switches.
4. ```bash
   awk -F';' '$3 ~ /^[0-9]+$/ { n[$2] += $3 } END { for (d in n) print n[d], d }' /labs/friday/sales/*.csv | sort -n | head -n 2
   ```

   ```text
   52 chai latte
   93 mint tea
   ```

   42 more. Then the chai latte has 94, and the mint tea with its 93 is the last one.
5. In the loop over the files, before `read_file`: `[[ -s $file ]] || say "warning: ${file##*/} is empty"`. `-s` asks whether there is something in the file.
6. ```bash
   printf 'Bash' | od -An -tu1
   for c in 66 97 115 104; do printf "\\x$(printf %x "$c")"; done; echo
   ```

   ```text
     66  97 115 104
   Bash
   ```
7. That a case is missing. Take the real data of this week, shorten them until only the difference is left, and make a test out of it.
8. Do not delete it. Ask, look into the history, look at what happens before and after it. Perhaps it waits for something that takes 6 seconds. If nobody knows: replace it by a check of what it could be waiting for, and watch.
9. Go back to the old one. The guests first. Then look at the log and the data in peace.
10. Not read all 60 yourself. Let the colleague make the list: which one, when, for whom, what happens if it does not run? Then sort by damage, go through the ten most important ones together, and write tests or at least notes. Everything that nobody can explain is switched off **while the colleague is still there**.
11. Nearly always, if the structure is all right and the faults are small. Writing again is worth it if you no longer dare to touch it even with tests, or if the task has changed.
12. What it does, for whom, when it runs, what it reads and writes, what the exit codes mean, whom to ask. And above strange places the reason.

</details>

## Demo lab

Files are in
[`labs/programming/bash/39-friday`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/39-friday). The old script and its data are in `labs/programming/bash/friday`.

Write the successor: `~/bash/special.sh [SOURCE] [BOARD]`, with the same defaults as Tom.

1. On normal data, the board is the same as Tom's, letter for letter. Also on 14 March (take the day from `date +%m-%d`), and with equal numbers.
2. The faults 1 to 8 from the list are repaired. For number 8: with fewer files than branches, a message such as `warning: only 3 of 4 branches`, and the board is written all the same. The number of branches is a setting, `BRANCHES`, with 4 as the default. Lines without a real name or without a number are skipped, and at the end a message on the error channel says how many: `3 bad lines skipped`.
3. A name begins with a letter and contains only letters, digits, spaces, `'`, `.` and `-`.
4. The board has the rights 644. If anything goes wrong, the old board stays, and the code is 1.
5. A second one at the same time ends with 75. No temporary file stays.
6. Nobody has to decode the message of 14 March.
7. Check it: `bash /labs/39-friday/check.sh ~/bash/special.sh`. Expected: `14 of 14 correct`. Then run your `friday.bats` with `SCRIPT=~/bash/special.sh`, and `compare.sh`.

<details>
<summary>Solution</summary>

```bash title="special.sh" early
#!/usr/bin/env bash
# special.sh [SOURCE] [BOARD]
#
# Every Friday: puts the drink that sold least in all branches on the
# Saturday board, at half price. Successor of Tom's friday.sh.
#
# SOURCE  directory with one CSV file per branch: day;drink;cups
# BOARD   file that the screen above the counter shows
# Codes   0 ok, 1 error (the old board stays), 75 already running
# BRANCHES in the environment: how many files we expect (4). Fewer: a warning
set -euo pipefail
shopt -s nullglob

source_dir=${1:-/srv/cup/sales}
board=${2:-/srv/cup/board.txt}
branches=${BRANCHES:-4}

say() { printf '%(%H:%M)T %s\n' -1 "$*" >&2; }
die() { say "error: $1"; exit "${2:-1}"; }

declare -A cups_of=()
bad=0

read_file() {                 # adds the numbers of one branch to cups_of
  local drink cups
  while IFS=';' read -r _ drink cups _ || [[ -n $drink ]]; do
    cups=${cups%$'\r'}                              # files from Windows
    if [[ $drink =~ ^[[:alpha:]][[:alnum:]\ .\'-]*$ && $cups =~ ^[0-9]{1,9}$ ]]; then
      cups_of[$drink]=$(( ${cups_of[$drink]:-0} + 10#$cups ))   # 10#: 08 is eight
    else
      bad=$(( bad + 1 ))
    fi
    drink=
  done < "$1"
}

least_sold() {                # with equal numbers: the first one in the alphabet
  local drink
  for drink in "${!cups_of[@]}"; do
    printf '%d\t%s\n' "${cups_of[$drink]}" "$drink"
  done | sort -n | sed -n '1s/^[0-9]*\t//p'
}

main() {
  local file files special

  [[ $branches =~ ^[1-9][0-9]?$ ]] || die "BRANCHES must be a number"

  exec 9> "$board.lock"
  flock -n 9 || die "already running" 75
  tmp=$(mktemp "$board.XXXXXX")                     # not local: the trap runs after main
  trap 'rm -f "$tmp"' EXIT

  files=("$source_dir"/*.csv)
  (( ${#files[@]} >= branches )) || say "warning: only ${#files[@]} of $branches branches"
  for file in "${files[@]}"; do read_file "$file"; done
  (( bad == 0 )) || say "$bad bad lines skipped"
  (( ${#cups_of[@]} > 0 )) || die "no sales in $source_dir"

  special=$(least_sold)
  printf 'Saturday special: %s. Half price!\n' "$special" > "$tmp" || die "cannot write"

  # The café opened on 14 March 1961. That evening, nobody had wanted the mint
  # tea. The next day it was half price, and the whole street drank it.
  # Tom hid this line here. Please leave it.
  if [[ $(date +%m-%d) == 03-14 ]]; then
    printf '%s' "Every drink deserves one good day. T." >> "$tmp" || die "cannot write"
  fi

  chmod 644 "$tmp"
  mv "$tmp" "$board"
  say "ok: $special"
}

{
  main "$@"
  exit
}
```

- `least_sold` uses `sed` instead of `head -n 1`. It reads everything to the end, so `sort` never writes into a closed pipe. With `pipefail` and very long lists, this could otherwise stop the script with 141.
- `tmp` is not `local`, on purpose. The trap runs when `main` is already over. A local variable would be gone then, and with `-u`, the script would end with code 1 after everything went well.
- `drink=` at the end of the round is there for the last line: `read` returns an error at the end, but fills the variables if there was something left.
- The one thing that stayed of the numbers is the text without a line break at the end. Tom had none, and the test says "letter for letter".

</details>

```bash
SCRIPT=$PWD/special.sh bats friday.bats
```

```text
1..6
ok 1 the drink with the fewest cups goes on the board
ok 2 all files are added up
ok 3 equal numbers: the first one in the alphabet
ok 4 no sales: code 1, and the old board stays
ok 5 14 March has a second line
ok 6 a second one at the same time: code 75
```

## Break-fix scenario

Time limit: 15 minutes. A colleague has also written a successor. It is shorter, and "of course better".

```bash title="broken.sh"
#!/usr/bin/env bash
set -euo pipefail
src=${1:-/srv/cup/sales}
out=${2:-/srv/cup/board.txt}
best=$(cat "$src"/*.csv | awk -F';' '{ n[$2] += $3 } END { for (d in n) print n[d], d }' | sort -rn | head -n 1 | cut -d' ' -f2)
echo "Saturday special: $best. Half price!" > "$out"
```

**What Mira reports:** "On Saturday, the espresso was half price. This has cost us 400 euros."

<details>
<summary>Solution</summary>

Run the photos against it:

```bash
SCRIPT=$PWD/broken.sh bats friday.bats | grep -E '^(ok|not ok)'
```

```text
not ok 1 the drink with the fewest cups goes on the board
not ok 2 all files are added up
not ok 3 equal numbers: the first one in the alphabet
ok 4 no sales: code 1, and the old board stays
not ok 5 14 March has a second line
not ok 6 a second one at the same time: code 75
```

1. `sort -rn`: the best instead of the last one. He took the purpose for a fault. Nobody asked Mira.
2. `cut -d' ' -f2` cuts "flat white" to "flat".
3. `cat` of all files joins the last line without a line break with the first line of the next file.
4. The text `closed` counts as 0 in `awk`. So a drink that was only "closed" is in the list with 0 cups. As soon as somebody repairs the sort order, exactly this drink would win.
5. It writes directly into the board, without a lock, and 14 March is gone.

The repair is `special.sh`. But the lesson is another one: the tests were there, and it took them one second to find it. He had not run them.

```bash title="fixed.sh"
#!/usr/bin/env bash
# before each change to the special: do the photos still fit?
set -euo pipefail
SCRIPT=$(realpath "$1") bats friday.bats > /dev/null || { echo "$1 does not do the same as before" >&2; exit 1; }
echo "$1 may go on"
```

```bash
./fixed.sh broken.sh || true
./fixed.sh special.sh
```

```text
broken.sh does not do the same as before
special.sh may go on
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does a characterization test record?
- What a program should do
+ What a program does today
- How fast it is
! Right or wrong comes later, and people decide it.

? What does `sort -n | head -n 1` in Tom's script find?
- The drink that sold best
+ The drink that sold least
- The first one in the alphabet
! And exactly this was his purpose.

? ShellCheck finds nothing serious in `friday.sh`. What does that mean?
- The script has no faults
+ Quotes and syntax are fine, the meaning is not checked
- ShellCheck is broken
! It cannot know that `08` or a missing line break will come.

? How do you test a script on another date without changing it?
- Change the clock of the server
+ Put a fake `date` at the front of the `PATH`
- Wait
! This works for every program that a script calls by its name.

? The old and the new script give different results on real data. What now?
- The new one is wrong
- Ignore it, it is better now
+ Find and explain the difference before switching
! It can be an old fault, a new one, or a purpose that nobody has mentioned.

? What is the most dangerous fault in the list?
- `08` stops the calculation of a line
+ "ok" and an empty board if the disk is full
- The rights of the board
! It is wrong and reports success. So nobody looks.

? A line in an old script looks useless. What do you do?
- Delete it
+ Find out why it is there
- Write "do not ask" next to it
! Perhaps it is the only thing that mattered.

? Your script puts `"$name|$price|$branch"` into an array and takes it apart again. What is it telling you?
- You need more `cut`
- Everything is fine
+ You have reached the border of Bash
! For structures, take a language that has them.

? What stays the same when a script is replaced?
+ Arguments, exit codes, and files that others rely on
- The names of the variables
- The number of lines
! Then nobody around it has to change anything.

? Type the drink that nobody wanted on the first evening.
= mint tea
= the mint tea
! Every drink deserves one good day.
```

## Common mistakes

- **Writing it again on the first day,** because the code is ugly.
- **Repairing faults during the rewrite, without writing them down.** Then nobody can explain a difference later.
- **Tests only for the good case.** The interesting ones are the empty file, the missing branch, the second start.
- **Deleting the old one** before the new one has seen a month end, a change of the year, and 14 March.

## In production

- **Strangler** is the name for this in large systems: the new one takes over one piece after the other, while the old one still runs, until nothing of it is left.
- **Shadow traffic:** real requests go to both, only the answer of the old one counts, and differences are written down. Our `compare.sh`, only bigger.
- **Bus factor:** how many people may be hit by a bus until nobody knows it any more? With `friday.sh`, it was one.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: testing](/programming/python/18-testing/) | Snapshot tests save the whole output and show the difference. The method is the same |
| [Go: testing](/programming/go/16-testing/) | The recorded outputs are called golden files |

## Oral questions

1. *You inherit an undocumented script. How do you proceed?* Strong answer: look, safe place, tests, list, people, replace, side by side. ([The archaeologist's rule](#the-archaeologists-rule))
2. *Explain `friday.sh` in two minutes.* Strong answer: purpose first, then blocks, then details. ([All 34 lines](#step-2-all-34-lines))
3. *Which fault in it is the worst one, and why?* Strong answer: success without a result, printf not checked. ([The list](#step-4-the-list))
4. *When do you leave Bash?* Strong answer: structure, size, libraries, speed; and when you stay. ([When is Bash the wrong tool?](#step-7-when-is-bash-the-wrong-tool))
5. *How do you switch from the old one to the new one without risk?* ([Side by side](#step-6-side-by-side))

## Cheat sheet

| Task | How |
| --- | --- |
| First look | `bash -n f`, `shellcheck f`, `grep -nE 'rm\|mv\|curl\|ssh\|>' f` |
| Who starts it? | `crontab -l`, `systemctl list-timers`, `grep -r name /etc` |
| Safe place | container with `--network none`, copy of the data |
| Other date | fake `date` in `PATH` |
| Same tests for both | `SCRIPT=... bats tests` |
| Full disk | `(trap '' XFSZ; ulimit -f 0; ./script)` |
| Numbers to text | `printf "\\x$(printf %x 84)"` |

## Primary sources

- [Bats documentation](https://bats-core.readthedocs.io/)
- [Google Shell Style Guide: when to use shell](https://google.github.io/styleguide/shellguide.html#s1.2-when-to-use-shell)
- Michael Feathers, *Working Effectively with Legacy Code* (the book from which the term "characterization test" comes)

```next
You began with a line that printed "Hello". Today, you have read, tested and replaced a script that nobody dared to touch. There is nothing in the drawer any more.
What is left is to show it: to somebody who asks you across a table.
/programming/bash/95-interview-questions/ | Interview questions
```
