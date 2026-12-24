---
title: Fast scripts
description: Measure first, find the slow line, avoid thousands of processes, let awk and sort do the big work, and know when a script is fast enough.
sidebar:
  label: Performance
  order: 31
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. All times were measured on one machine and will differ on yours. The relations between them stay similar. Time: about 80 minutes with the lab.*

```story
The yearly report runs for eleven minutes. "Bash is slow," says Lena. "I will write it again in Go."
"How long does the slow line take?" asks Omar.
"Which slow line?"
"See," says Omar, "that is the question."
```

```guess
? A loop of 1000 rounds runs for 3.2 seconds. In each round, there is `name=$(basename "$f")`. You replace it by `name=${f##*/}`. How long does it take now?
- About 3 seconds
- About 1 second
+ About 0.002 seconds
! The first one makes a new process in each round, and starts a program in it. The second one is a change of text inside of Bash. Few lines in your life will bring more than this one.
```

## The basics first

### What costs time

Imagine a kitchen. Taking a cup from the shelf in front of you takes a second. Sending someone to the shop for a cup takes ten minutes. Bash can do both, and in the script both look the same:

| Line | What happens | Time for 1000 |
| --- | --- | --- |
| `x=${f##*/}` | Taken from the shelf | about 0.002 s |
| `x=$(func)` with your own function | A copy of Bash is made | about 0.5 s |
| `x=$(basename "$f")` | A copy of Bash is made, and a program is started | about 3 s |

So the first rule is: **not the number of lines counts, but the number of processes.** And a process is only a problem if it is started thousands of times, so in a loop.

### Measure

```bash title="slow.sh"
#!/usr/bin/env bash
for (( i = 1; i <= 500; i++ )); do
  echo "2031-03-14,tea,$i"
done > sales.csv
sum=0
while read -r line; do
  n=$(echo "$line" | cut -d, -f3)
  sum=$(( sum + n ))
done < sales.csv
echo "sum: $sum"
```

```bash title="Example run"
time ./slow.sh
```

```text
sum: 125250

real	0m1.928s
user	0m1.409s
sys	0m0.692s
```

| Line | Means |
| --- | --- |
| `real` | The time on the clock on the wall |
| `user` | The CPU worked this long for your programs |
| `sys` | The CPU worked this long for the system: opening files, starting processes |

A lot of `sys` in a script is the fingerprint of too many processes. If `real` is much bigger than `user` and `sys` together, the script **waits**: for the network, the disk, or a `sleep`. Then faster code brings nothing, but parallel work does.

### Three ways to do better

```bash title="faster.sh"
#!/usr/bin/env bash
# 1. let read split the line
sum=0
while IFS=, read -r _ _ n; do sum=$(( sum + n )); done < sales.csv
echo "read:  $sum"

# 2. one program for the whole file
awk -F, '{ sum += $3 } END { print "awk:  ", sum }' sales.csv
```

```bash
./slow.sh && ./faster.sh
```

```text
sum: 125250
read:  125250
awk:   125250
```

Same result, without the 1500 processes of the first one. (Three in each of the 500 rounds: a copy of the shell for `$( )`, one for `echo`, and one that becomes `cut`.)

:::tip[First visit?]
Take home two sentences. No `$( )` and no pipe inside of a big loop. And if a file has more than some thousand lines, give it to `awk`, `sort` or `grep` as a whole. The rest is for the day on which this is not enough.
:::

## Why this matters

A script that runs for one second is run often. A script that runs for eleven minutes is run at night, and its faults are found in the morning. Speed changes how people work with it.

And there is the other side: most scripts are fast enough. If you spend an hour to save two seconds of a script that runs once a day, you need five years to get the hour back. So this page is as much about **not** making things faster.

## Objectives

After this page you can:

- measure a script and read `real`, `user` and `sys`
- find the line that needs most of the time
- replace processes in loops by built-in means
- choose between Bash, `awk` and another language by the size of the data
- recognise loops whose time explodes when the data grow
- decide when to stop

## Prerequisites

- [Processes and subshells](/programming/bash/28-processes/), [Text tools in scripts](/programming/bash/15-text-tools/), [Text in variables](/programming/bash/10-text/)

## Mental model

```mermaid
flowchart TD
  A["It is too slow"] --> B["Measure: how long, and where?"]
  B --> C{"real much bigger than user + sys?"}
  C -->|yes| D["It waits: parallel, fewer requests"]
  C -->|no| E{"Processes in a loop?"}
  E -->|yes| F["Built-in means, or one awk for all"]
  E -->|no| G["Loop in a loop? Use an associative array"]
  F --> H["Measure again. Fast enough? STOP"]
  G --> H
  D --> H
```

## In depth

### Find the slow part

`SECONDS` or `EPOCHREALTIME` around single parts is the simplest way:

```bash title="parts.sh"
#!/usr/bin/env bash
lap() {
  local now=${EPOCHREALTIME/./}
  printf '%6d ms  %s\n' $(( (now - last) / 1000 )) "$1" >&2
  last=${EPOCHREALTIME/./}
}
last=${EPOCHREALTIME/./}
seq 100000 > numbers;            lap "create"
sort -rn numbers > sorted;       lap "sort"
for i in {1..300}; do : "$(date)"; done; lap "300 dates"
```

```bash title="Example run"
./parts.sh
```

```text
     5 ms  create
    21 ms  sort
  1126 ms  300 dates
```

And if you do not know where to look, let each line write its time. You know `PS4` from the page about debugging:

```bash title="Example run"
PS4='+ $EPOCHREALTIME line $LINENO: ' bash -x ./faster.sh 2> trace > /dev/null
awk '{ t = $2 + 0; if (last) cost[line] += t - last; last = t; line = $4 }
     END { for (l in cost) printf "%7.1f ms  line %s\n", cost[l] * 1000, l }' trace | sort -rn | head -n 2
```

```text
    6.6 ms  line 4:
    0.1 ms  line 3:
```

Each line of the trace begins with the time. The program calculates the difference to the next one, and adds it up per line. So line 4 is the expensive one, the loop. (The last line of the script has no next one, so its time is missing here.) The trace itself costs time, too: use it to compare lines, not as a stopwatch.

### Count the processes

```bash title="Example run"
strace -f -c -e trace=execve,clone ./slow.sh 2>&1 | grep -E 'calls|execve|clone'
```

```text
% time     seconds  usecs/call     calls    errors syscall
 78.49    0.127761          85      1500           clone
 21.51    0.035013          69       505         3 execve
```

You need only two of the columns: `calls` (how often) and `syscall` (what). The others are the share of the time, the seconds, the microseconds for each call, and how many calls have failed.

`-f` follows the children, `-c` counts instead of listing. `clone` makes a new process, `execve` starts a program in it. (The 3 errors are only the search for `bash` in several directories.) 1500 new processes for 500 lines: three for each `$( ... | ... )`. Behind this number stands the slowness.

### The table of replacements

| Instead of | Write |
| --- | --- |
| `$(basename "$f")` | `${f##*/}` |
| `$(dirname "$f")` | `${f%/*}` |
| `$(echo "$x" \| tr a-z A-Z)` | `${x^^}` |
| `$(echo "$x" \| sed 's/a/b/g')` | `${x//a/b}` |
| `$(echo "$l" \| cut -d, -f2)` | `IFS=, read -r _ b _ <<< "$l"`, or split it at once in the loop |
| `$(expr $a + 1)` | `$(( a + 1 ))` |
| `$(cat file)` | `$(< file)`, or `mapfile` |
| `$(date +%F)` | `printf -v d '%(%F)T' -1` |
| `$(date -d "@$s" +%F)`, seconds into a date | `printf -v d '%(%F)T' "$s"`. For a whole file, `strftime("%F", $1)` in `gawk` |
| `$(seq 1 100)` | `{1..100}` or `for (( ))` |
| `if echo "$x" \| grep -q abc` | `if [[ $x == *abc* ]]` |
| `cat f \| grep x` | `grep x f` |
| `grep x f \| wc -l` | `grep -c x f` |

`${f%/*}` is not exactly `dirname`: for a name without a slash it gives the name itself, `dirname` gives `.`.

### Functions without a subshell

`$(func)` copies the shell, also if the function is only one line. Three ways around it, with the time for 2000 calls:

| Way | Time |
| --- | --- |
| `x=$(func)` | 1067 ms |
| `x=${ func; }` (Bash 5.3 and newer) | 25 ms |
| the function writes into a variable, `x=$REPLY` | 5 ms |

Put next to what you have seen before, this is the price list of Bash. It is worth more than all rules:

```bars
title What one thing costs, in thousandths of a second
a program: $(basename "$f") | 100 | 3.2 ms | red
a copy of the shell: $(func) | 17 | 0.53 ms | orange
a function without a copy: ${ func; } | 1 | 0.012 ms | green
a change of text: ${f##*/} | 1 | 0.002 ms | green
```

```bash title="reply.sh"
#!/usr/bin/env bash
initials() {                 # the result is in REPLY
  local first=${1%% *} last=${1##* }
  REPLY="${first:0:1}${last:0:1}"
}
initials "Mira Castell"; echo "$REPLY"
x=${ echo "without a copy"; }; echo "$x"
```

```bash
./reply.sh
```

```text
MC
without a copy
```

Outside of big loops, take the readable way, `$( )`.

### Bash, awk, or a program?

Adding up 100000 lines of sales, by drink:

```bars
title Time for 100000 lines
while read in Bash | 100 | 537 ms | red
awk | 5 | 27 ms | green
only counting with grep -c | 1 | 2 ms | blue
```

With 1000 lines, Bash needs 5 ms, and nobody notices the difference. With 10 million lines, it is almost a minute against 3 seconds. A rule of thumb: up to some thousand lines, take what is easier to read. Above, one `awk`.

Why is `while read` so slow, although it starts no process? Because Bash must interpret each round of the loop again: read, split, compare, add. This costs about 5 microseconds a line. `awk` translates its program once, and then only runs it.

From a **pipe**, something else comes on top: `read` fetches one character at a time, because it must not take anything that belongs to the next command. (In a file, it can jump back, so it reads in blocks.) If you need all lines anyway, `mapfile` is the fast way: 100000 lines in 18 ms.

### Open files once

```bash title="Example run"
time for (( i = 0; i < 20000; i++ )); do echo "$i" >> a.txt; done
time for (( i = 0; i < 20000; i++ )); do echo "$i"; done > b.txt
```

```text
real	0m0.129s
...
real	0m0.045s
```

The first one opens and closes the file 20000 times. On a network drive, the difference is not a factor of 3 but of 100.

The same thought for `find`: `-exec cmd {} \;` starts the program once per file, `-exec cmd {} +` once for many files. For 300 files and `stat`: 1101 ms against 11 ms.

### Loops that explode

Some code is fast in the test and dead in real life. The reason is a loop inside of a loop:

```bash title="explode.sh"
#!/usr/bin/env bash
seen_list=()
is_new_slow() {
  local s
  for s in "${seen_list[@]}"; do [[ $s == "$1" ]] && return 1; done
  seen_list+=("$1")
}
declare -A seen
is_new_fast() { [[ -v seen[$1] ]] && return 1; seen[$1]=1; }

for kind in slow fast; do
  for n in 250 500 1000; do
    seen_list=(); seen=()
    s=${EPOCHREALTIME/./}
    for (( i = 0; i < n; i++ )); do "is_new_$kind" "$i"; done
    printf '%s %5d: %5d ms\n' "$kind" "$n" $(( (${EPOCHREALTIME/./} - s) / 1000 ))
  done
done
```

```bash title="Example run"
./explode.sh
```

```text
slow   250:    39 ms
slow   500:   170 ms
slow  1000:   690 ms
fast   250:     1 ms
fast   500:     3 ms
fast  1000:     6 ms
```

Twice the data, four times the time. For the list, each new name is compared with all names before it. With 100000 names, this takes hours. The associative array looks at exactly one place, no matter how many there are.

```scene
title Searching a list, or knowing the shelf
a person 0,0.8 "Is it new?" "order 7341"
b list 100,0 "List" "7340 entries"
c box 100,1.6 "Associative array" "one shelf each"
step With the list, you compare with the first, the second, the third ... | a>b "compare 7340 times" red | hi b
step With the array, the name itself says where to look. | a>c "look once" green | hi c
step With 10 times as many orders, the left way takes 100 times as long, the right one 10 times. | | hi c
```

This growth has a name and a notation, and it is worth its own lesson: [how work grows](/programming/dsa/02-big-o/). The second classic is text that is built up as `s="${s}x"`: each round copies the whole text again. 20000 pieces: 3578 ms. With `s+="x"`: 68 ms.

### Fewer questions to others

In many scripts, the time is not in your code at all:

- `ssh web1 cmd1; ssh web1 cmd2; ssh web1 cmd3` greets three times. One connection with three commands is three times faster. (More about this on the page about many servers.)
- 100 calls of an API for 100 items, although it can deliver all in one answer.
- `apt-get update` in each of five scripts that run one after the other.

Ask for more at once, and keep what you have.

### Small things that hardly matter

`[[ ]]` is a bit faster than `[ ]` (148 against 215 ms for 100000 tests). `LC_ALL=C` makes `sort` and `grep` faster with old versions and big files, but it changes the order. On our machine, it was 14 against 16 ms for 100000 lines, so nothing. Do not decide by such numbers. Write what is clear.

## Worked example

**Problem:** the script that Lena blames, with 2000 orders. Per branch: the number of orders and the sum.

```bash title="year-slow.sh"
#!/usr/bin/env bash
for branch in $(cat orders.csv | cut -d, -f2 | sort | uniq); do
  count=0; sum=0
  while read -r line; do
    b=$(echo "$line" | cut -d, -f2)
    if [ "$b" = "$branch" ]; then
      count=$(expr $count + 1)
      sum=$(expr $sum + "$(echo "$line" | cut -d, -f3)")
    fi
  done < orders.csv
  echo "$branch $count $sum"
done
```

1. **Measure with a smaller piece.** 40 lines of data, so that you do not wait. `awk` makes them up for us: `split` cuts a text at its spaces, and puts the four names into the list `b`. `i % 4 + 1` runs through 1, 2, 3, 4, and picks one name after the other. `i % 9 + 1` is an amount from 1 to 9.

   ```bash
   awk 'BEGIN { split("centre harbour park station", b); for (i = 1; i <= 2000; i++) print i "," b[i % 4 + 1] "," i % 9 + 1 }' > orders-all.csv
   head -n 40 orders-all.csv > orders.csv
   ./year-slow.sh
   ```

   ```text
   centre 10 50
   harbour 10 47
   park 10 48
   station 10 49
   ```

   It needed 1.13 s for 40 lines here. So 2000 lines take almost a minute, and the 23000 lines of a year 11 minutes. This is Lena's number.

2. **Look for processes in the loop:** three for each `$(echo | cut)`, and all lines are read again for each branch.
3. **First change:** split with `read`, calculate with `(( ))`. **Second change:** go through the file only once, with a drawer for each branch.

   ```bash title="year.sh"
   #!/usr/bin/env bash
   set -euo pipefail
   declare -A count sum
   while IFS=, read -r _ branch amount; do
     count[$branch]=$(( ${count[$branch]:-0} + 1 ))
     sum[$branch]=$(( ${sum[$branch]:-0} + amount ))
   done < "$1"
   for branch in "${!count[@]}"; do
     echo "$branch ${count[$branch]} ${sum[$branch]}"
   done | sort
   ```

4. **Is it still right?** The most important step. Compare the results:

   ```bash
   diff <(./year-slow.sh) <(./year.sh orders.csv) && echo "same result"
   ./year.sh orders-all.csv
   ```

   ```text
   same result
   centre 500 2504
   harbour 500 2498
   park 500 2494
   station 500 2499
   ```

5. **Measure again:** all 2000 lines in about 0.03 s. For a year, less than half a second. `awk` would be 10 times faster still, and nobody would notice. **Stop.**

"And Go?" asks Omar. Lena has already gone for a coffee.

## Demo lab

Files are in
[`labs/programming/bash/31-performance`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/31-performance), on your computer `/labs/31-performance` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

The script `slow-visits.sh` reads the log of the web server. For each address it prints how many visits there were, the last page, and whether it is a machine of the café (`10.`) or a guest. It is correct, but terribly slow.

1. Look at it, and run it with the 300 lines of `visits.log`: `time bash slow-visits.sh visits.log`.
2. Say which processes are started per line. (The answer is in the solution.)
3. Write `~/bash/visits.sh FILE` with **exactly** the same output. Bash or `awk`, as you like.
4. Check it: `bash /labs/31-performance/check.sh ~/bash/visits.sh`. Expected: `5 of 5 correct`. The check also measures a file with 50000 lines, for which you have 5 seconds. The slow one would need about five months.

<details>
<summary>Solution</summary>

```bash title="visits.sh"
#!/usr/bin/env bash
set -euo pipefail
(( $# == 1 )) || { echo "usage: visits.sh FILE" >&2; exit 2; }
[[ -r $1 ]] || { echo "visits: cannot read $1" >&2; exit 1; }

awk '
  NF >= 2 { count[$1]++; last[$1] = $2 }
  END {
    for (a in count) {
      kind = (a ~ /^10\./) ? "cafe" : "guest"
      print a, count[a], tolower(last[a]), kind
    }
  }' "$1" | LC_ALL=C sort
```

- **What the slow one starts** for each line of the log: a copy of the shell with `echo` and `cut`. If the address fits, also `expr`, and another copy with `echo`, `cut` and `tr`. For each address, once `echo` and `grep`. And all this from the beginning for **each** address.
- One process for the counting, one for sorting, no matter how many lines there are.
- The slow script starts from the beginning for each address: a loop in a loop.
- `LC_ALL=C sort` fixes the order, so that it is the same on each computer. The slow script does it in the same way.

The check with the small file came first for a reason: a fast script with a wrong result is the worst of all.

</details>

## Exercises

**Recall**

1. What do `real`, `user` and `sys` mean?
2. What is expensive in `$(basename "$f")`?
3. When is `awk` better than `while read`?

**Apply**

4. Replace: `ext=$(echo "$f" | awk -F. '{ print $NF }')`.
5. Replace: `if [ $(echo "$line" | grep -c ERROR) -gt 0 ]`.
6. Write the current time into `now` without a process.

**Troubleshoot**

7. `real 60 s, user 0.4 s, sys 0.3 s`. Does `awk` help?
8. A script needs 1 s for 1000 files, 4 s for 2000 and 16 s for 4000. What do you look for?
9. After "making it faster", the sum is different. What did you leave out?

**Design**

10. A script runs once a month for 4 minutes at night. Do you make it faster?
11. When is the time for another language?
12. How do you prevent a script from becoming slow again?

<details>
<summary>Solutions</summary>

1. The clock on the wall, the CPU time of the programs, the CPU time of the system.
2. A copy of the shell, and the start of a program with all its libraries.
3. For big files, and if the work is "columns, conditions, sums".
4. `ext=${f##*.}`
5. `if [[ $line == *ERROR* ]]`. And if this is in a loop over a file: one `grep ERROR file` before the loop.
6. `printf -v now '%(%F %T)T' -1`
7. No. It waits. Look at what it waits for: `strace -f -r` (`-r` prints how much time has passed since the last call), or the lines with `curl`, `ssh`, `sleep`.
8. Twice the data, four times the time: a loop in a loop, often hidden: a `grep` over the whole file for each line, or the search in a list.
9. The comparison of both outputs with `diff`, before and after each change. Best as a test.
10. No. Unless it blocks something, or it grows quickly. An hour of work and new faults cost more.
11. If the structure no longer fits (nested data, many calculations), if you need more speed than `awk` gives, or if the script starts thousands of requests at the same time. Not only because "Bash is slow".
12. A test with a big, generated file and a generous limit: `timeout 5 ./script big.csv`.

</details>

## Break-fix scenario

Time limit: 10 minutes. `broken.sh` renames photos. With 20 photos it was fine. With 5000, Lena stopped it after a minute.

```bash title="broken.sh"
#!/usr/bin/env bash
for i in $(seq 1 $(ls *.JPG | wc -l)); do
  f=$(ls *.JPG | head -n 1)
  new=$(echo $f | sed 's/.JPG/.jpg/' | tr ' ' '_')
  mv "$f" "$new"
  echo "$(date +%H:%M) $new" >> rename.log
done
```

**What Lena reports:** "It becomes faster the longer it runs. As if it had less and less to do."

<details>
<summary>Solution</summary>

Her observation is the solution. In each round, `ls` lists and sorts **all** files that are left, only to take the first one. So this is a loop in a loop. In addition, there are about eight processes per round. And a hidden fault: `.JPG` in `sed` means "any character, then JPG".

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
for f in *.JPG; do
  new=${f%.JPG}.jpg
  new=${new// /_}
  [[ ! -e $new ]] || { echo "skipped, $new is already there: $f" >&2; continue; }
  mv -n -- "$f" "$new"
  printf '%(%H:%M)T %s\n' -1 "$new"
done >> rename.log
```

```bash
mkdir photos && cd photos
touch "cafe one.JPG" "MYJPGS.JPG" table.JPG
../fixed.sh; ls
```

```text
MYJPGS.jpg
cafe_one.jpg
rename.log
table.jpg
```

One process per file is left, the `mv`. For 5000 files, this is some seconds.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What costs most in a typical slow script?
- The number of its lines
+ Processes that are started in a loop
- Comments
! Each one costs about 1 to 3 ms. A thousand times, this is seconds.

? Type the expansion that gives the file name of `$f` without its directory.
= ${f##*/}
= "${f##*/}"
! No process, unlike `basename`.

? `real 30 s`, `user 0.2 s`, `sys 0.1 s`. What does the script do?
- It calculates
+ It waits
- It starts too many processes
! Then only fewer or parallel requests help.

? Twice as many lines, four times the time. What is it?
+ A loop in a loop
- A slow disk
- Normal
! With an associative array, it grows only twofold.

? Type the word that reads all lines of a file into an array at once.
= mapfile
= readarray
! 100000 lines in about 20 ms.

? Which one opens the file only once?
- `for ...; do echo "$i" >> f; done`
+ `for ...; do echo "$i"; done > f`
- Both
! The redirection of the whole loop.

? `find ... -exec cmd {} +` does what?
- Runs `cmd` once per file
+ Runs `cmd` with many files at once
- Adds the sizes
! `\;` is the slow one.

? What comes before making something faster?
- Another language
- A faster computer
+ Measuring
! Otherwise, you improve a line that needs one percent of the time.

? What comes directly after it?
+ Comparing the results of old and new
- Writing it on the website
- Deleting the old one
! Faster and wrong is worse than slow.

? A script with 200 lines of data runs for 0.05 s. What do you do?
- `awk`
- Go
+ Nothing
! Fast enough is a result, too.
```

## Common mistakes

- **Making things faster without measuring.**
- **`cat file | while read`:** an additional process, a subshell, and reading one character at a time.
- **`awk` once per line** instead of once per file. It is not the tool that is slow, but the starting.
- **Unreadable tricks** for a gain of a millisecond.
- **Measuring once.** The first run reads from the disk, the second from memory. Run it three times.

## In production

- **CI pipelines:** check the time of each step. Typical is a script that installs the same packages five times.
- **Monitoring checks** that run every 10 seconds on 1000 machines: here, each process counts, because it is started 8 million times per day.
- **`/etc/profile.d`** and `.bashrc`: each `$( )` there delays every new terminal. `time bash -i -c exit` shows by how much.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: performance](/programming/python/34-performance/) | A profiler shows the slow function. The rule "measure first" is the same |
| [Go: benchmarks](/programming/go/17-benchmarks-and-fuzzing/) | Benchmarks belong to the language and run together with the tests |

## Oral questions

1. *A script is slow. How do you proceed?* Strong answer: measure, wait or calculate, processes in loops, growth, compare, stop. ([Mental model](#mental-model))
2. *Why is `$( )` in a loop expensive?* Strong answer: fork, exec, numbers. ([What costs time](#what-costs-time))
3. *What do you read from `real`, `user` and `sys`?* ([Measure](#measure))
4. *When do you use `awk` instead of a loop?* Strong answer: size, columns, one process for all. ([Bash, awk, or a program?](#bash-awk-or-a-program))
5. *It was fast in the test and hangs with real data. Why?* Strong answer: quadratic growth, example, associative array. ([Loops that explode](#loops-that-explode))

## Cheat sheet

| Task | How |
| --- | --- |
| Measure | `time cmd` |
| Parts | `SECONDS=0`, `${EPOCHREALTIME/./}` |
| Time of each line | `PS4='+ $EPOCHREALTIME $LINENO: ' bash -x script` |
| Count processes | `strace -f -c -e trace=execve,clone script` |
| Read all lines | `mapfile -t a < file` |
| Seen before? | `[[ -v seen[$x] ]]` |
| Function result without a copy | `REPLY=...`, or `${ func; }` from Bash 5.3 |
| Output of a loop | `done > file` |
| Many files at once | `find ... -exec cmd {} +` |

## Primary sources

- [Bash manual: Command Substitution](https://www.gnu.org/software/bash/manual/bash.html#Command-Substitution)
- [Bash FAQ 001: reading a file line by line](https://mywiki.wooledge.org/BashFAQ/001)
- `man time`, `man strace`

```next
The report is fast now, so Mira wants it on a small web page: guests type the name of a drink, and a script looks it up.
On the first evening, a guest types something that is not a drink. The script does exactly what it is told. The next morning, the prices are gone.
/programming/bash/32-security/ | Scripts under attack
```
