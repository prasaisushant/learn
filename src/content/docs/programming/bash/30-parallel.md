---
title: Many things at once
description: Background jobs, wait and wait -n, a limit for the number of workers, xargs -P, collecting results and errors, races, and stopping all of them cleanly.
sidebar:
  label: Work in parallel
  order: 30
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
Lena adds one character to her script: `&`. Four downloads start together, and all are ready after one minute instead of four. She is proud.
The next morning, Mira has reports from three branches. "Harbour is missing," she says. "And your script says: everything ok."
"One was too slow," says Omar. "Or it failed. Nobody has asked it."
```

```guess
? Four jobs run in the background with `&`. The script calls `wait` and then looks at `$?`. One job has failed. What does `$?` say?
- The number of failed jobs
+ 0
- The exit code of the failed job
! `wait` without a number waits for all, and always says 0. So one must ask for each job by its number. This is where most parallel scripts lose their errors.
```

## The basics first

### Side by side

If four people each make one coffee, you wait for the slowest one, and not for the sum of all. This works if they do not need each other, and if each has a machine.

```bash title="side.sh"
#!/usr/bin/env bash
fetch() { sleep 1; echo "$1 ready"; }

SECONDS=0
for b in centre harbour station park; do fetch "$b"; done
echo "one after the other: $SECONDS s"

SECONDS=0
for b in centre harbour station park; do fetch "$b" & done
wait
echo "side by side: $SECONDS s"
```

```bash
./side.sh | sort
```

```text
centre ready
centre ready
harbour ready
harbour ready
one after the other: 4 s
park ready
park ready
side by side: 1 s
station ready
station ready
```

```bars
title Time for four jobs of one second
one after the other | 100 | 4 s | red
side by side | 25 | 1 s | green
```

- `&` at the end starts a job in the background. The script goes on at once.
- `wait` stops until all jobs in the background have ended.
- `SECONDS` is a clock that Bash counts by itself. We set it to 0.
- We sort the output, because the order is no longer fixed. Whoever is ready first speaks first.

### Ask each one

`$!` is the number of the job that was started last. Remember it, and ask later:

```bash title="ask-each.sh"
#!/usr/bin/env bash
fetch() { sleep 0.2; [[ $1 != harbour ]]; }

declare -A pid
for b in centre harbour station; do
  fetch "$b" &
  pid[$b]=$!
done

failed=0
for b in centre harbour station; do
  if wait "${pid[$b]}"; then
    echo "$b: ok"
  else
    echo "$b: FAILED (code $?)"
    failed=$(( failed + 1 ))
  fi
done
echo "failed: $failed"
```

```bash
./ask-each.sh
```

```text
centre: ok
harbour: FAILED (code 1)
station: ok
failed: 1
```

`wait NUMBER` waits for this one job and gives back **its** exit code. (`wait A B C` waits for all three, but returns only the code of the **last** one. So ask for each one alone, as here.) Also if the job ended long ago: Bash keeps the result until you ask.

:::tip[First visit?]
These two scripts, and `xargs -P` below. With them, you can do most of the work. The limit with `wait -n` and stopping everything cleanly are for scripts that run every night.
:::

## Why this matters

Much of what scripts do is waiting: for the network, for a disk, for another server. While one waits, others can work. Checking 200 servers takes half an hour in a line and less than a minute side by side.

But parallel work brings faults that did not exist before. They do not appear each time, and mostly not on your computer. Errors get lost, outputs are mixed, two jobs write into one file. Four rules prevent this, and the page shows them one after the other:

1. **A limit.** Never start more jobs than the machine and the other side can carry.
2. **Ask each one.** Collect the exit code of every job.
3. **An own file for each job.** What is not shared cannot be mixed.
4. **Stop all.** If the script goes, its jobs go, too.

## Objectives

After this page you can:

- run jobs side by side and collect each result
- limit the number of jobs that run at the same time
- choose between `&` with `wait` and `xargs -P`
- find and prevent races on shared files
- stop all jobs if the script is stopped or if one of them fails
- estimate whether it becomes faster at all

## Prerequisites

- [Processes and subshells](/programming/bash/28-processes/), [Clean up and signals](/programming/bash/19-clean-up-and-signals/), [Change things safely](/programming/bash/21-safe-changes/) (locks with `flock`), [File descriptors](/programming/bash/29-file-descriptors/)

## Mental model

```mermaid
flowchart LR
  L["List of jobs"] --> G{"A place free?"}
  G -->|yes| W["Start a worker with &"]
  G -->|no| N["wait -n: until one is ready"]
  N --> G
  W --> R["Own file for each result"]
  R --> C["At the end: collect, count errors"]
```

A fixed number of workers, an own file for each, and one place that collects. This picture fits almost every parallel script, and also bigger systems, as you will see in the project with the job queue.

## In depth

### When does it help?

Two kinds of work:

| Work | Example | How many at a time |
| --- | --- | --- |
| Waiting | downloads, `ssh`, `curl` | 10, 20, 50: until the other side complains |
| Calculating | compress, convert, search | About as many as there are CPU cores: `nproc` |

And a law: only the part that can be shared becomes faster. If 1 of 4 minutes must run alone, you never get below 1 minute, not even with 1000 workers. (This is **Amdahl's law**.)

### A limit

`for f in *; do work "$f" & done` with 10000 files starts 10000 processes. The memory is full, the server hangs. This is one of the classic ways to take down a machine by accident. So: a limit.

`wait -n` waits until **any one** job ends, and returns its exit code. (If there is no job left, it returns 127 at once. So count your jobs, as here. A loop `while wait -n` would end at the first job that fails, and `until wait -n` at the first one that succeeds. If all fail, `until` never ends.)

```bash title="limit.sh"
#!/usr/bin/env bash
max=3
running=0 most=0
work() { sleep "0.$(( $1 % 3 + 1 ))"; }

for i in {1..10}; do
  if (( running >= max )); then
    wait -n
    running=$(( running - 1 ))
  fi
  work "$i" &
  running=$(( running + 1 ))
  (( running > most )) && most=$running
done
wait
echo "10 jobs, at most $most at the same time"
```

```bash
./limit.sh
```

```text
10 jobs, at most 3 at the same time
```

```scene
title Three machines, ten coffees
a chart 0,0.8 "List" "10 jobs"
b person 100,0 "place 1" "job 1"
c person 100,0.8 "place 2" "job 2"
d person 100,1.6 "place 3" "job 3"
step The first three start at once. | a>b "job 1" blue ; a>c "job 2" blue ; a>d "job 3" blue | hi b,c,d
step All places are taken. `wait -n` sleeps, it costs nothing. | | hi a
step Place 2 is ready first. `wait -n` returns. | c>a "ready" green | hi c
step The next job takes the free place. Nobody waits for the slowest one. | a>c "job 4" blue | hi c
```

Starting three, waiting for all three, then the next three is simpler. But then two places are empty while the slowest one works.

**This script has a hole:** it does not look at what `wait -n` returns. If job 4 fails, nobody hears of it. For real work, you want both, the limit **and** the names of the failed jobs. This takes one more thing.

### `wait -n` with names and results

`wait -n -p who` puts the number of the finished job into the variable `who`. So you know at once which one it was, and can react:

```bash title="pool.sh"
#!/usr/bin/env bash
set -uo pipefail
work() { sleep "0.$2"; [[ $1 != b ]]; }

declare -A name
start() { work "$@" & name[$!]=$1; }

start a 3; start b 1; start c 2
while (( ${#name[@]} > 0 )); do
  wait -n -p who "${!name[@]}"
  code=$?
  echo "${name[$who]} is ready, code $code"
  unset "name[$who]"
done
```

```bash
./pool.sh
```

```text
b is ready, code 1
c is ready, code 0
a is ready, code 0
```

The array `name` is the list of those who are on the way: number as key, name as value. When it is empty, all are ready. (`-p` needs Bash 5.1 or newer.)

Now both together. This is the script to keep:

```bash title="limit-ask.sh"
#!/usr/bin/env bash
set -uo pipefail
max=3 failed=0
work() { sleep "0.$(( $1 % 3 + 1 ))"; (( $1 != 4 && $1 != 7 )); }    # 4 and 7 fail

declare -A name=()
ask_one() {                          # waits for any one job, and asks how it went
  local who code
  wait -n -p who "${!name[@]}"
  code=$?
  if (( code != 0 )); then
    echo "job ${name[$who]} FAILED, code $code"
    failed=$(( failed + 1 ))
  fi
  unset "name[$who]"
}

for i in {1..10}; do
  (( ${#name[@]} < max )) || ask_one        # all places taken? Then wait for one
  work "$i" &
  name[$!]=$i
done
while (( ${#name[@]} > 0 )); do ask_one; done
echo "$failed of 10 failed"
(( failed == 0 ))
```

```bash
./limit-ask.sh; echo "code $?"
```

```text
job 4 FAILED, code 1
job 7 FAILED, code 1
2 of 10 failed
code 1
```

(If one job takes much longer than the others, start it **first**. If it starts last, it runs alone at the end, and everybody waits for it.)

### `xargs -P`: the short way

If each job is one command, you do not need a loop:

```bash
printf '%s\n' centre harbour station park | xargs -P 4 -I{} sh -c 'sleep 0.2; echo "{} ready"' | sort
```

```text
centre ready
harbour ready
park ready
station ready
```

That works, but do you see the danger? `{}` is placed into the **text** of a program. A name such as `x; reboot` would become a command. Always hand over the value as an argument:

```bash
printf '%s\n' centre 'x; echo BAD' | xargs -P 4 -d '\n' -n 1 bash -c 'echo "[$1] ready"' _ | sort
```

```text
[centre] ready
[x; echo BAD] ready
```

| Part | Means |
| --- | --- |
| `-P 4` | At most 4 processes at a time. `-P 0`: as many as possible, so better not |
| `-n 1` | One argument per call |
| `-d '\n'` | One line = one argument. (Or `-0` together with `find -print0`) |
| `bash -c '...' _` | A small script. `_` takes the place of `$0`, so that the value is `$1` |

Your own functions are unknown to the new Bash. `export -f work` hands them over, then `xargs ... bash -c 'work "$1"' _`.

The exit code of `xargs` is 123 if any of the commands failed with 1 to 125:

```bash
printf '%s\n' 0 1 0 | xargs -P 3 -n 1 bash -c 'exit "$1"' _; echo "code $?"
```

```text
code 123
```

It tells you **that** something failed, but not what. For that, each job must write it down.

### Own file for each one

If several jobs write to the same place, long outputs get mixed. Two rules help:

1. Short lines (up to 4096 bytes) that are written **at once** into a pipe stay whole.
2. For everything else: each job writes into its own file, and one collects at the end.

```bash title="collect.sh"
#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

report() { echo "== $1"; sleep "0.$2"; echo "   size: ${#1}"; }

report centre 3 > "$tmp/centre" &
report harbour 1 > "$tmp/harbour" &
report station 2 > "$tmp/station" &
wait
cat "$tmp/centre" "$tmp/harbour" "$tmp/station"
```

```bash
./collect.sh
```

```text
== centre
   size: 6
== harbour
   size: 7
== station
   size: 7
```

The output is complete, not mixed, and in a fixed order, no matter who was ready first.

### The race

A **race** is a fault whose result depends on who is faster. The classic one: read, change, write back.

```bash title="race.sh"
#!/usr/bin/env bash
add_wrong() { local n; n=$(< count.txt); echo $(( n + 1 )) > count.txt; }
add_right() { local n; { flock 9; n=$(< count2.txt); echo $(( n + 1 )) > count2.txt; } 9> count2.lock; }

echo 0 > count.txt; echo 0 > count2.txt
for i in {1..200}; do add_wrong & done 2>/dev/null; wait
for i in {1..200}; do add_right & done; wait
(( $(< count.txt) < 200 )) && echo "without a lock: less than 200"
echo "with a lock: $(< count2.txt)"
```

```bash
./race.sh
```

```text
without a lock: less than 200
with a lock: 200
```

```scene
title Two baristas and one tally sheet
a person 0,0 "Job A" "reads, adds, writes"
b person 0,1.6 "Job B" "reads, adds, writes"
c file 100,0.8 "count.txt" "7"
step Both read at almost the same time. Both see 7. | c>a "7" blue ; c>b "7" blue | hi a,b
step A calculates 8 and writes it. | a>c "8" green | hi c
step B calculates 8, too, and writes it over the first. | b>c "8" red | hi c
step Two coffees were sold, only one was counted. No error, no message. | | hi c
```

(Why the `2>/dev/null` behind the first loop? There, a job sometimes reads the file at the moment when another one has just emptied it with `>`. It adds 1 to nothing, or to a half number, and Bash may complain. The second loop never does this.)

Three ways out, the best first:

1. **Share nothing.** Each job has its own file. No lock, no fault.
2. **Only append** short lines (`>>`), and count at the end. The system puts each single write at the end.
3. **A lock** around the whole of "read, change, write". It makes this part run one after the other again.

### Stop all of them

If somebody presses Ctrl+C or systemd stops the script, the jobs must go, too. And if one job fails, it often makes no sense to let the others finish:

```bash title="stop-all.sh"
#!/usr/bin/env bash
set -uo pipefail
pids=()
stop_all() {
  trap '' TERM INT
  (( ${#pids[@]} )) && kill "${pids[@]}" 2> /dev/null
  wait
}
trap 'stop_all; exit 143' TERM
trap 'stop_all; exit 130' INT

work() {
  trap 'kill $! 2>/dev/null; exit 143' TERM
  sleep "$2" & wait $!
  [[ $1 != bad ]]
}
work good 30 & pids+=($!)
work bad 0.2 & pids+=($!)
work slow 30 & pids+=($!)

for (( i = 0; i < 3; i++ )); do
  if ! wait -n; then
    echo "one failed, stopping the others"
    stop_all
    echo "after $SECONDS s, still running: $(jobs -r | wc -l)"
    exit 1
  fi
done
```

```bash
./stop-all.sh; echo "code $?"
```

```text
one failed, stopping the others
after 0 s, still running: 0
code 1
```

- `trap '' TERM INT` at the start of `stop_all`: from now on, both signals are ignored. Otherwise, a second Ctrl+C would interrupt the cleaning up.
- `jobs -r` lists the running jobs of this shell.
- The trap **inside** of `work` ends the `sleep`. As you know, a signal goes to one process and not to its children.
- Outside of scripts, there is a shorter way: `setsid` puts a script into its own group, and `kill -- -NUMBER` reaches the whole group. systemd does this by itself with all processes of a service.

### Try again, but politely

If 50 jobs ask a server at the same moment and all of them try again after exactly 2 seconds, they come back together. So spread them with a bit of chance (**jitter**): `sleep "$(( RANDOM % 5 + 1 ))"`. You know retries from the page about [errors](/programming/bash/18-errors/#try-again). In parallel, the jitter is no detail any more.

### GNU parallel

The program `parallel` does all this in one command: limit, output that is not mixed, a log of all exit codes (`--joblog`), going on after a stop (`--resume`). It is not installed by default (`sudo apt install parallel`), and has not been used on this page. If you find it on a server: `parallel -j 4 'gzip {}' ::: *.log` corresponds to `xargs -P 4`, and it quotes `{}` for you.

## Worked example

**Problem:** check many addresses side by side. Output in the order of the list, `ok` or `FAILED` with the time needed, a limit, and code 1 if any failed.

1. **Kind of work:** waiting. So more workers than cores are fine.
2. **Fixed order** and side by side: number the files, and collect at the end.
3. **Errors:** each job writes its result into its file. Nobody has to ask for exit codes. A missing file is an error, too: the job has died.

   ```bash title="check-all.sh"
   #!/usr/bin/env bash
   # check-all.sh [WORKERS] < list
   set -uo pipefail
   max=${1:-10}
   [[ $max =~ ^[1-9][0-9]*$ ]] || { echo "check-all: WORKERS must be a number" >&2; exit 2; }
   tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

   check() {                                   # check INDEX ADDRESS
     local start=${EPOCHREALTIME/./} status=FAILED
     timeout 3 curl -fsS -o /dev/null "$2" 2> /dev/null && status=ok
     printf '%-7s %5d ms  %s\n' "$status" $(( (${EPOCHREALTIME/./} - start) / 1000 )) "$2" > "$tmp/$1"
   }

   mapfile -t list
   for i in "${!list[@]}"; do
     (( i >= max )) && wait -n
     check "$i" "${list[i]}" < /dev/null &
   done
   wait

   bad=0
   for i in "${!list[@]}"; do
     line=$(cat "$tmp/$i" 2> /dev/null) || line="DIED              ${list[i]}"
     echo "$line"
     [[ $line == ok* ]] || bad=1
   done
   exit "$bad"
   ```

4. **Try it** with a small server and one wrong address:

   ```bash
   python3 -m http.server 8094 --bind 127.0.0.1 > /dev/null 2>&1 & sleep 1
   printf '%s\n' http://127.0.0.1:8094/ http://127.0.0.1:1/ http://127.0.0.1:8094/none > list
   ./check-all.sh 2 < list | sed 's/ [0-9]* ms/  N ms/'
   ./check-all.sh 2 < list > /dev/null; echo "code $?"
   kill %1
   ```

   ```text
   ok          N ms  http://127.0.0.1:8094/
   FAILED      N ms  http://127.0.0.1:1/
   FAILED      N ms  http://127.0.0.1:8094/none
   code 1
   ```

5. **The counting is short:** from job number `max` on, wait for one before each start. So there are never more than `max`.
6. `${EPOCHREALTIME/./}` is the time in microseconds without the dot. No process is needed for it.

## Demo lab

Files are in
[`labs/programming/bash/30-parallel`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/30-parallel), on your computer `/labs/30-parallel` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/pmap.sh`, "do this with each line, side by side": `pmap.sh [-j N] COMMAND [ARG...]`

1. It reads lines from the standard input. For each line it runs `COMMAND ARG... LINE`. The line is **one** argument, also with spaces and `;`.
2. At most N at a time (default 4).
3. The outputs appear in the order of the input, not mixed.
4. Errors of the commands go to the error channel.
5. Exit code 0 if all worked, 1 if any failed. At the end, a line on the error channel for each failed one: `pmap: failed (CODE): LINE`.
6. Wrong usage: code 2. An empty input is fine.
7. After TERM, no job goes on, also no program that a job has started, and no temporary directory is left. (`setsid`, as on the page about [processes](/programming/bash/28-processes/).)
8. The last line may lack its line break.
9. Check it: `bash /labs/30-parallel/check.sh ~/bash/pmap.sh`. Expected: `10 of 10 correct`.

<details>
<summary>Solution</summary>

```bash title="pmap.sh"
#!/usr/bin/env bash
set -uo pipefail
usage() { echo "usage: pmap.sh [-j N] COMMAND [ARG...]" >&2; exit 2; }

max=4
while getopts j: opt; do
  case $opt in
    j) max=$OPTARG ;;
    *) usage ;;
  esac
done
shift $(( OPTIND - 1 ))
(( $# > 0 )) && [[ $max =~ ^[1-9][0-9]{0,3}$ ]] || usage

tmp=$(mktemp -d) || exit 1
declare -A running=()
stop() {
  trap '' TERM INT
  (( ${#running[@]} )) && kill "${!running[@]}" 2> /dev/null
  wait
}
trap 'rm -rf "$tmp"' EXIT
trap 'stop; exit 143' TERM
trap 'stop; exit 130' INT

one() {                       # one INDEX LINE COMMAND...
  local i=$1 line=$2 child code
  shift 2
  trap 'kill -- "-$child" 2> /dev/null; exit 143' TERM
  setsid "$@" "$line" > "$tmp/$i.out" < /dev/null &
  child=$!
  wait "$child"
  code=$?
  echo "$code" > "$tmp/$i.code"
}

mapfile -t lines
for i in "${!lines[@]}"; do
  if (( ${#running[@]} >= max )); then
    wait -n -p who "${!running[@]}"
    unset "running[$who]"
  fi
  one "$i" "${lines[i]}" "$@" &
  running[$!]=1
done
wait

result=0
for i in "${!lines[@]}"; do
  cat "$tmp/$i.out"
  code=$(cat "$tmp/$i.code" 2> /dev/null) || code=died
  if [[ $code != 0 ]]; then
    echo "pmap: failed ($code): ${lines[i]}" >&2
    result=1
  fi
done
exit "$result"
```

`mapfile` also takes a last line without a line break. Each job writes its output **and** its code into its own files, so there is nothing to share and nothing to lock. A job that dies leaves no code file, and this counts as failed. `setsid` gives each command its own process group, and `kill -- "-$child"` reaches the whole group. So also a program that the command has started itself is stopped.

</details>

## Exercises

**Recall**

1. What does `wait` without arguments give back?
2. What does `wait -n` do?
3. What is a race?

**Apply**

4. Compress all `*.log` of a directory with as many processes as there are cores.
5. Run three functions side by side and end with 1 if any of them failed.
6. Measure how long 20 × `sleep 0.1` take with 1, 5 and 20 workers. Guess first.

**Troubleshoot**

7. A parallel script is slower than the one before it. Two possible reasons?
8. Sometimes, a line of the common log is torn into two pieces. Why, and what helps?
9. `xargs -P 8 myfunc` says "myfunc: No such file or directory".

**Design**

10. How many workers do you take for 300 servers that you ask through `ssh`?
11. One of 100 jobs fails. Stop all or go on?
12. When does parallel work belong into another language?

<details>
<summary>Solutions</summary>

1. 0, no matter what happened to the jobs.
2. It waits for the next job that ends, and gives back its code.
3. A fault that depends on the order in which processes happen to run.
4. `find . -name '*.log' -print0 | xargs -0 -r -P "$(nproc)" -n 1 gzip`. (`-r`: do nothing without input.)
5. Keep the numbers and ask each one: `a & p1=$!; b & p2=$!; c & p3=$!; bad=0; for p in "$p1" "$p2" "$p3"; do wait "$p" || bad=1; done; exit "$bad"`.
6. ```bash
   for p in 1 5 20; do
     s=${EPOCHREALTIME/./}
     seq 20 | xargs -P "$p" -I{} sleep 0.1
     echo "$p workers: about $(( (${EPOCHREALTIME/./} - s + 50000) / 100000 )) tenths of a second"
   done
   ```

   ```text
   1 workers: about 21 tenths of a second
   5 workers: about 4 tenths of a second
   20 workers: about 1 tenths of a second
   ```
7. The disk is the limit, and must now jump between many files. Or the jobs are so short that starting the processes takes longer than the work. Or they all wait for the same lock.
8. The line was written in several parts, or was longer than 4096 bytes in a pipe. Collect the line in a variable and write it with one `printf`, or give each job its own file.
9. `xargs` starts programs, and a function is not a program. `export -f myfunc` and `bash -c 'myfunc "$1"' _`.
10. Begin with 20. Look at the CPU and memory of your own computer and at the time. The limit is often on your side, or in a firewall, which finds many connections at once suspicious.
11. It depends on whether the others are useful alone. Checking servers: go on. Preparing the parts of one release: stop, because the release will not happen anyway.
12. If the jobs must talk to each other, if you need thousands, or if each needs its own state. Go and Python have built-in tools for that.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` should get the report of each branch and count the lines of all of them.

```bash title="broken.sh"
#!/usr/bin/env bash
set -euo pipefail
get() { sleep "0.$2"; [[ $1 != harbour ]] || return 1; echo "$1 $2" > /tmp/part; cat /tmp/part >> all.txt; }
rm -f all.txt
n=1
for b in centre harbour station park; do
  get "$b" "$n" &
  n=$(( n + 1 ))
done
wait
echo "ok: $(wc -l < all.txt) reports"
```

**What Lena reports:** "It says ok, although one is missing. And once in a hundred days, one branch is there twice and another one not at all."

<details>
<summary>Solution</summary>

1. `wait` alone says 0, and `set -e` does not see errors of jobs in the background. Ask each one.
2. All jobs use the same `/tmp/part`. If two are there at the same moment, one overwrites the other between `>` and `cat`. An own file for each solves it.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
get() { sleep "0.$2"; [[ $1 != harbour ]] || return 1; echo "$1 $2"; }
branches=(centre harbour station park)
declare -A pid
n=1
for b in "${branches[@]}"; do
  get "$b" "$n" > "$tmp/$b" &
  pid[$b]=$!
  n=$(( n + 1 ))
done
missing=()
for b in "${branches[@]}"; do
  wait "${pid[$b]}" || missing+=("$b")
done
cat "$tmp"/* > all.txt
echo "$(wc -l < all.txt) of ${#branches[@]} reports"
(( ${#missing[@]} == 0 )) || { echo "missing: ${missing[*]}" >&2; exit 1; }
```

```bash
./fixed.sh; echo "code $?"
```

```text
3 of 4 reports
missing: harbour
code 1
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the variable that holds the number of the last background job.
= $!
= "$!"
= !
! Save it at once, before the next `&`.

? `a & b & wait; echo $?`. `a` fails. What do you see?
+ 0
- 1
- 2
! `wait` without a number is always 0.

? How do you get the exit code of one certain job?
- `$?` directly after `&`
+ `wait NUMBER`
- `jobs`
! Also if the job ended before.

? What does `wait -n` wait for?
- For n seconds
+ For any one job that ends
- For no job
! The basis of each limit.

? How many workers for compressing big files?
- 1000
+ About as many as CPU cores
- Always 1
! Calculating is limited by the cores: `nproc`.

? Type the option of `xargs` that sets the number of processes.
= -P
= -P 4
= --max-procs
! `-P 0` means "no limit", which is dangerous.

? What is wrong with `xargs -I{} sh -c 'rm {}'`?
- `rm` needs `-f`
- It is too slow
+ The value becomes a part of the program text
! Use `sh -c 'rm -- "$1"' _` instead.

? Two jobs read a number, add 1 and write it back. What can happen?
+ One addition is lost
- The file is locked by itself
- An error appears
! And nobody notices. That is the bad thing about races.

? What is the best protection against races?
- `sleep 1`
+ Each job has its own file
- A faster computer
! What is not shared needs no lock.

? The script gets TERM. What about its jobs in the background?
- They always end, too
+ They go on, unless the script stops them
- They are paused
! A trap must hand the signal on.
```

## Common mistakes

- **No limit.** `&` in a loop over an unknown number of files.
- **`wait` without asking each one.** Errors disappear.
- **A common temporary file.**
- **`$!` too late.** After the second `&`, the first number is lost.
- **Jobs that read the standard input** take away the lines of the loop. `< /dev/null` for each.
- **Parallel where it is not needed.** If the whole thing takes 3 seconds, leave it simple.

## In production

- **`make -j`** is such a pool of workers, which also knows who has to wait for whom.
- **Deployments** use the limit as a protection: "at most 2 servers at the same time", so that the others go on serving. Kubernetes calls this `maxUnavailable`.
- **Too many at once** hits others: 200 servers that fetch an update at 03:00 sharp are an attack on your own mirror. This is why systemd timers have `RandomizedDelaySec`.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: patterns](/programming/go/24-patterns/) | Goroutines are thousands of times cheaper than processes, and channels hand over the results |
| [Python: threads](/programming/python/28-threads/) and [processes](/programming/python/29-processes/) | `ThreadPoolExecutor(max_workers=4)` is the limit, and an error comes back with `.result()` |

## Oral questions

1. *How do you run jobs side by side without losing errors?* Strong answer: `$!`, `wait PID` for each, or code files. ([Ask each one](#ask-each-one))
2. *How do you limit the number?* Strong answer: `wait -n` or `xargs -P`, and how to choose the number. ([A limit](#a-limit))
3. *Explain a race and three ways out.* Strong answer: read, change, write, then own files, append, lock. ([The race](#the-race))
4. *What happens to background jobs when the script is stopped?* Strong answer: they go on, trap, hand on, group. ([Stop all](#stop-all-of-them))
5. *With 100 workers, it is only 4 times faster than with one. Why?* Strong answer: a part that runs alone, or a shared limit such as disk, cores, network. ([When does it help?](#when-does-it-help))

## Cheat sheet

| Task | How |
| --- | --- |
| Start | `cmd & pid=$!` |
| Wait and ask | `wait "$pid" \|\| echo failed` |
| Any one | `wait -n`, with its number `wait -n -p who` |
| A limit | `(( i >= max )) && wait -n` before `&` |
| Without a loop | `... \| xargs -r -P 8 -d '\n' -n 1 cmd` |
| A small script for each | `xargs ... bash -c '... "$1"' _` |
| Own function | `export -f name` |
| Cores | `nproc` |
| Shared file | `{ flock 9; ...; } 9> x.lock` |
| Running jobs | `jobs -r`, only their numbers: `jobs -rp` |
| Time | `SECONDS=0 ... $SECONDS`, `${EPOCHREALTIME/./}` |

## Primary sources

- [Bash manual: Job Control Builtins](https://www.gnu.org/software/bash/manual/bash.html#Job-Control-Builtins)
- [xargs: controlling parallelism](https://www.gnu.org/software/findutils/manual/html_node/find_html/Controlling-Parallelism.html)
- [GNU parallel](https://www.gnu.org/software/parallel/)

```next
Lena is fast now, with 20 workers. Then Omar rewrites one line of the inner loop. His version needs a single worker, and is ready before Lena's twenty have started.
"More hands are the second-best idea," he says. "What is the best one?"
/programming/bash/31-performance/ | Fast scripts
```
