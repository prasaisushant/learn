---
title: "Project: a job queue that loses nothing"
description: Build a queue out of files, with several workers, retries, a place for hopeless jobs, and jobs that survive a crash and a power failure.
sidebar:
  label: "Project: job queue"
  order: 38
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. A real power failure was not tested, only killed processes. Time: about 4 hours.*

```story
The light is on again. The server has started, the printer hums. Mira stands in front of the pile of slips.
"Table 4 has two," she says. "Table 7 has none. And here is half a one: *1 x flat wh*."
"What did the script do when the light went out?" asks Omar.
"It was somewhere in the middle of a loop," says Lena.
"Then the list was only in its head," says Omar. "Never keep something in your head that others must find after your death."
```

```guess
? A worker takes a job, does it, and then writes "done". The power fails between the last two. What happens after the restart?
- The job is lost
+ The job is done a second time
- Nothing, everything is clear
! It has been done, but nobody knows. There are only two honest promises: "at most once" (some get lost) or "at least once" (some come twice). "Exactly once" needs the help of the job itself. We will build "at least once", and then make coming twice harmless.
```

## The basics first

### What a queue is

In a kitchen, the waiters hang slips on a rail. The cooks take the first one, cook, and spike it on the nail. The waiters do not wait for the cooks, and if one cook is ill, another one takes the slips. A **queue** is this rail:

```cards
person | Producer | Adds jobs, and goes on at once
list | Queue | Keeps them safe, in order
gear | Worker | Takes one, does it, reports the result
letter | Dead letters | Jobs that fail again and again. For a person to look at
```

### Our rail: directories

A job is a **file**. Its state is the **directory** in which it lies. To change the state, we rename:

```tree
title The queue on the disk
folder queue
  folder tmp | being written, nobody looks at it
  folder new | waiting
  folder work | somebody is working on it
  folder done | finished
  folder dead | given up after several tries
  folder log | the output of each job
```

Why like this? Because of one sentence that you know from the last pages: **a rename happens completely or not at all.** So each job is in exactly one directory at each moment, also after a crash. And the state is not in the head of a script but on the disk, where `ls` shows it. No database, no server.

Old mail servers have stored their mails in this way since the 1990s, for the same reasons. The format is called Maildir.

:::tip[First visit?]
Read steps 1 to 3, run them, and look into the directories in between. Step 4 (the lock that notices a death) is the heart of the project. Take it slowly.
:::

## Why this matters

As soon as something takes longer or can fail, you do not want to do it "in between": sending mails, printing, converting pictures, updating other systems. Put it into a queue, and the rest of the program stays quick and quiet.

RabbitMQ, SQS, Kafka, Celery, Sidekiq: big systems with the same questions. What if a worker dies? What if a job always fails? Can it run twice? Whoever has answered them once in 150 lines of Bash reads their documentation with other eyes.

## Objectives

After this project you can:

- keep a state on the disk so that it is right after each crash
- hand out jobs to several workers without giving one away twice
- notice that a worker has died, without guessing a time
- build retries with growing pauses and an end
- write jobs that may run twice
- say when a queue out of files is enough, and when it is not

## Prerequisites

- [Clean up and locks](/programming/bash/19-clean-up-and-signals/), [Change things safely](/programming/bash/21-safe-changes/), [File descriptors](/programming/bash/29-file-descriptors/), [Work in parallel](/programming/bash/30-parallel/)

## Mental model

```mermaid
stateDiagram-v2
  [*] --> tmp: add
  tmp --> new: written completely
  new --> work: a worker takes it
  work --> done: code 0
  work --> new: failed, or the worker died
  work --> dead: failed too often
  dead --> new: retry, by a person
```

Each arrow is one `mv`. Learn this picture, the code follows from it.

## Step 1: hang up a slip

```bash title="step1.sh"
#!/usr/bin/env bash
set -euo pipefail
q=queue
mkdir -p "$q"/{tmp,new,work,done,dead,log}
add() {
  local now=${EPOCHREALTIME/[.,]/}            # microseconds since 1970
  local id=$now-$BASHPID
  printf '%s\0' "$@" > "$q/tmp/$id"           # 1. write it, where nobody looks
  sync "$q/tmp/$id"                           # 2. really onto the disk
  mv -T "$q/tmp/$id" "$q/new/$now.$id.0"      # 3. make it visible, in one step
  sync "$q/new"                               # 4. the new name, too
  echo "$id"
}
add echo "table 4:" "flat white" > /dev/null
add echo "table 7:" "tea; with milk" > /dev/null
ls queue/new | wc -l
tr '\0' '|' < "$(ls queue/new/* | head -n 1)"; echo
```

```bash
./step1.sh
```

```text
2
echo|table 4:|flat white|
```

- **`printf '%s\0'`** writes the words of the command, separated by a zero byte. This is the only character that cannot appear in an argument. So spaces, quotes and line breaks survive.
- **The name** has three parts: `TIME.ID.TRIES`. The time comes first, so the wildcard `new/*` gives the oldest one first. The number of tries is also in the name, because then it changes with the same `mv`.
- **`sync FILE`** waits until the data are really on the disk. Without it, they may stay in the memory for up to half a minute. A renamed but empty file after a power failure would be like the half slip in the story: something is there, but nobody can read it. It costs time (a few milliseconds per job), and it is the price of the promise "accepted means safe".

## Step 2: take one, and only one

Two workers look into `new` at the same time and see the same first job. Who gets it?

`mv` alone would already decide: only one can rename, for the other one the source is gone. But we also want to know later whether the worker is still **alive**. So before renaming, it takes a lock on the job file itself:

```bash title="step2.sh"
#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
q=queue
claim() {                                     # claim NAME: true if it is mine now
  { exec {fd}< "$q/new/$1"; } 2> /dev/null || return 1     # already gone
  if flock -n "$fd" && [[ -e $q/new/$1 ]]; then
    mv -T "$q/new/$1" "$q/work/$1"
    return 0
  fi
  exec {fd}<&-
  return 1
}
for f in "$q"/new/*; do
  name=${f##*/}
  claim "$name" || continue
  mapfile -t -d '' cmd < "$q/work/$name"
  "${cmd[@]}"
  mv -T "$q/work/$name" "$q/done/$name"
  exec {fd}<&-
done
```

```bash
./step2.sh & ./step2.sh & wait
echo "new: $(ls queue/new | wc -l), done: $(ls queue/done | wc -l)"
```

```text
table 4: flat white
table 7: tea; with milk
new: 0, done: 2
```

Look closely at the order, because each part has a reason:

1. Open the file under a free number. If it is gone, another one was faster.
2. Lock it. Nobody waits (`-n`).
3. **Look again** whether it is still there. Between 1 and 2, another worker could have taken it. Whoever has the lock can be sure: from now on, nobody else moves it.
4. Rename. The lock belongs to the **file**, not to the name, so it moves with it.

The braces around `exec` are necessary: `exec {fd}< file 2> /dev/null` would send the errors of the whole script to nowhere.

## Step 3: what if a job fails?

| What happens | What we do |
| --- | --- |
| Code 0 | to `done` |
| Another code, tries left | back to `new`, but with a time in the **future** |
| Another code, no tries left | to `dead`, for a person |
| It hangs | `timeout` stops it, then as above |

The pause doubles each time. With three tries, there are two pauses: 2 and 4 seconds. (With more tries, 8, 16 and so on.) If the printer is out of paper, 50 jobs do not hammer on it every second. And because the time stands at the beginning of the name, "not before" costs nothing: the worker takes the first job only if its time has come.

So one small function decides where a slip goes. Here it is alone, as a script that gets the name of the job and its exit code:

```bash title="step3.sh"
#!/usr/bin/env bash
# step3.sh NAME CODE: the job NAME in work has ended with CODE. Where does it go?
set -euo pipefail
q=queue
IFS=. read -r _ id tries <<< "$1"                  # the name is TIME.ID.TRIES
tries=$(( tries + 1 ))
if (( $2 == 0 )); then
  mv -T "$q/work/$1" "$q/done/$id"
elif (( tries >= 3 )); then
  mv -T "$q/work/$1" "$q/dead/$id"
else
  pause=$(( 2 ** tries ))                          # first 2 seconds, then 4
  when=$(( ${EPOCHREALTIME/[.,]/} + pause * 1000000 ))
  mv -T "$q/work/$1" "$q/new/$when.$id.$tries"
fi
```

We play three jobs: A fails for the first time, B has failed twice already, and C is fine.

```bash
rm -rf queue; mkdir -p queue/{new,work,done,dead}
touch queue/work/1000.jobA.0 queue/work/1000.jobB.2 queue/work/1000.jobC.0
./step3.sh 1000.jobA.0 4
./step3.sh 1000.jobB.2 4
./step3.sh 1000.jobC.0 0
find queue -type f | sort | sed 's/[0-9]\{16\}/TIME/'
```

```text
queue/dead/jobB
queue/done/jobC
queue/new/TIME.jobA.1
```

A is back in `new`, with a 1 at the end and a time in the future. B lies in `dead`. C is done. And nobody had to write into any file: the whole memory of the queue is in the names. (`EPOCHREALTIME` has a point before the microseconds, in some languages a comma. `[.,]` removes either.)

## Step 4: a worker dies

Now the most important question. In `work` lies a job. Is somebody working on it, or did its worker die?

Many systems guess: "in progress for more than 10 minutes, so probably dead". If the job really takes 11 minutes, it is run twice at the same time.

We know it better. The worker holds a **lock** on the job file. When a process dies, no matter how, the kernel closes its files, and the lock is gone. So:

```scene
title The lock knows who is alive
a gear 0,0 "Worker 1" "prints"
b gear 0,1.6 "Worker 2" "looks around"
c file 100,0.8 "work/job 7" "locked"
step Worker 1 takes job 7. It holds the lock as long as it lives. | a>c "lock" blue | hi a,c
step Worker 2 looks into `work` and tries the lock. It is taken, so all is well. | b>c "flock -n" orange | hi c
step Worker 1 is killed, or the power fails. The kernel closes everything. The lock is gone. | | hi b
step Worker 2 tries again, and gets the lock. So nobody is working on job 7. It moves it back to `new`. | b>c "flock -n" green | hi b,c
```

Try it. This worker takes the lock and then "works" for some seconds. (`8<&-` closes the file for `sleep`. Why this matters, you will see in a moment.)

```bash title="worker.sh"
#!/usr/bin/env bash
# worker.sh NAME: locks a job in work, and holds it
exec 8< "queue/work/$1"
flock -n 8 || exit 1
sleep 5 8<&-
```

And this is the look around. `flock -n FILE true` tries the lock, and lets it go at once:

```bash title="step4.sh"
#!/usr/bin/env bash
# step4.sh: for each job in work, is its worker alive?
shopt -s nullglob
for f in queue/work/*; do
  if flock -n "$f" true; then
    echo "${f##*/}: the lock is free, the worker is dead"
  else
    echo "${f##*/}: locked, somebody is working on it"
  fi
done
```

```bash
touch queue/work/1000.jobD.0
./worker.sh 1000.jobD.0 & worker=$!
sleep 0.3; ./step4.sh
kill -KILL "$worker"; wait "$worker" 2> /dev/null
./step4.sh
```

```text
1000.jobD.0: locked, somebody is working on it
1000.jobD.0: the lock is free, the worker is dead
```

KILL cannot be caught, so the worker had no chance to clean up. It did not have to. The kernel has cleaned up for it.

No waiting time, no guessing. After a restart of the computer, all locks are free, so everything in `work` goes back.

A detail that looks like a mistake: the job itself inherits the open file, and with it the lock. If only the worker dies and the job goes on, the lock is still held. This is what we want: the job is not started a second time while the first one is still running.

And the crash counts as a try. Otherwise, a job that kills its worker each time would come back forever. This is called a **poison message**.

## Step 5: the whole tool

You know all the parts now. In the tool, each step has become a function:

```tree
title Where the steps are in queue.sh
run cmd_work | the loop: look for dead workers, do one job, start again
  eye rescue | step 4: is a lock in work free? Then settle it with code 137
  gear one_job | step 2: take the oldest job, run it with timeout
    question settle | step 3: done, new again, or dead
file cmd_add | step 1: write, sync, rename
person cmd_run | starts several cmd_work side by side, and waits for them
list cmd_status | counts the files in each directory
bell cmd_retry | dead jobs get a new name in new, with 0 tries
key lock, move, now | small helpers for all of them
```

Read it in this order: `cmd_add`, `lock`, `settle`, `rescue`, `one_job`, `cmd_work`. The rest is wrapping.

```bash title="queue.sh"
#!/usr/bin/env bash
# queue.sh: a job queue in a directory. Promise: at least once.
set -euo pipefail
shopt -s nullglob

usage() {
  cat >&2 <<'END'
usage: queue.sh add COMMAND [ARG...]   add a job, print its id
       queue.sh work [-x]              do jobs (-x: end when nothing is left)
       queue.sh run N                  N workers side by side
       queue.sh status                 how many jobs are where
       queue.sh retry ID|all           bring dead jobs back
settings: QUEUE (directory), QUEUE_TRIES (3), QUEUE_PAUSE (2 s, doubles), QUEUE_LIMIT (60 s)
END
  exit 2
}
say() { echo "queue: $*" >&2; }

q=${QUEUE:-$PWD/queue}
max_tries=${QUEUE_TRIES:-3} pause=${QUEUE_PAUSE:-2} limit=${QUEUE_LIMIT:-60}
for n in "$max_tries" "$pause" "$limit"; do
  [[ $n =~ ^(0|[1-9][0-9]{0,5})$ ]] || { say "settings must be numbers, without a 0 in front"; exit 2; }
done
mkdir -p "$q"/{tmp,new,work,done,dead,log}

now() { REPLY=${EPOCHREALTIME/[.,]/}; }
move() { mv -T "$q/$1" "$q/$2" && sync "$q/${2%/*}"; }      # move FROM TO

cmd_add() {
  (( $# > 0 )) || usage
  now
  local id=$REPLY-$BASHPID
  printf '%s\0' "$@" > "$q/tmp/$id"
  sync "$q/tmp/$id"
  move "tmp/$id" "new/$REPLY.$id.0"
  echo "$id"
}

# lock DIR NAME: true if nobody else has this job. The number is then in fd
lock() {
  { exec {fd}< "$q/$1/$2"; } 2> /dev/null || return 1
  if flock -n "$fd" && [[ -e $q/$1/$2 ]]; then return 0; fi
  exec {fd}<&-
  return 1
}

# settle NAME CODE: from work to done, new or dead
settle() {
  local id tries wait_for
  IFS=. read -r _ id tries <<< "$1"
  if (( $2 == 0 )); then move "work/$1" "done/$id"; return; fi
  tries=$(( tries + 1 ))
  if (( tries >= max_tries )); then
    say "job $id has failed $tries times (last code $2), giving up"
    move "work/$1" "dead/$id"
  else
    wait_for=$(( pause * 2 ** (tries - 1) ))
    say "job $id has failed (code $2), again in $wait_for s"
    now
    move "work/$1" "new/$(( REPLY + wait_for * 1000000 )).$id.$tries"
  fi
}

# jobs in work whose lock is free: their worker is dead
rescue() {
  local f name
  for f in "$q"/work/*; do
    name=${f##*/}
    lock work "$name" || continue
    say "the worker of $name has died"
    settle "$name" 137
    exec {fd}<&-
  done
}

# one_job: do the first job whose time has come. False if there is none
one_job() {
  local f name id cmd code
  for f in "$q"/new/*; do
    name=${f##*/}
    now
    (( ${name%%.*} <= REPLY )) || return 1       # the first is in the future, so all are
    lock new "$name" || continue
    move "new/$name" "work/$name"
    IFS=. read -r _ id _ <<< "$name"
    mapfile -t -d '' cmd < "$q/work/$name"
    code=0
    QUEUE_ID=$id timeout -k 5 "$limit" "${cmd[@]}" < /dev/null >> "$q/log/$id" 2>&1 || code=$?
    settle "$name" "$code"
    exec {fd}<&-
    return 0
  done
  return 1
}

cmd_work() {
  local stop='' files
  trap 'stop=1' TERM INT                         # finish the job, then end
  while [[ -z $stop ]]; do
    rescue
    one_job && continue
    if [[ ${1:-} == -x ]]; then
      files=("$q"/new/* "$q"/work/*)
      (( ${#files[@]} > 0 )) || break
    fi
    sleep 0.2
  done
}

cmd_run() {
  [[ ${1:-} =~ ^[1-9][0-9]?$ ]] || usage
  local i p pids=()
  for (( i = 0; i < $1; i++ )); do cmd_work & pids+=($!); done
  trap 'kill -TERM "${pids[@]}" 2> /dev/null || true' TERM INT
  for p in "${pids[@]}"; do
    while kill -0 "$p" 2> /dev/null; do wait "$p" || true; done
  done
}

cmd_status() {
  local d files
  for d in new work done dead; do
    files=("$q/$d"/*)
    echo "$d ${#files[@]}"
  done
}

cmd_retry() {
  (( $# == 1 )) || usage
  local f found=''
  for f in "$q"/dead/*; do
    [[ $1 == all || $1 == "${f##*/}" ]] || continue
    now
    move "dead/${f##*/}" "new/$REPLY.${f##*/}.0"
    found=1
  done
  [[ -n $found ]] || { say "no such dead job"; exit 1; }
}

command=${1:-}
case $command in
  add | work | run | status | retry) shift; "cmd_$command" "$@" ;;
  *) usage ;;
esac
```

```bash
rm -rf queue
./queue.sh add echo "table 4:" "flat white" > /dev/null
id=$(QUEUE_PAUSE=1 ./queue.sh add bash -c 'echo "no paper" >&2; exit 4')
./queue.sh status | paste -sd' '
QUEUE_PAUSE=1 ./queue.sh work -x 2>&1 | sed "s/$id/ID/"
./queue.sh status | paste -sd' '
cat "queue/log/$id"
```

```text
new 2 work 0 done 0 dead 0
queue: job ID has failed (code 4), again in 1 s
queue: job ID has failed (code 4), again in 2 s
queue: job ID has failed 3 times (last code 4), giving up
new 0 work 0 done 1 dead 1
no paper
no paper
no paper
```

(`paste -sd' '` only puts the lines next to each other.)

**Follow one slip through the script.** `echo "table 4:" "flat white"` is added, and one worker is running. This is what happens, function by function:

| Function | What it does with our slip | Where the slip is now |
| --- | --- | --- |
| `cmd_add` | Writes the words into `tmp`, waits for the disk, moves the file | `new/TIME.ID.0` |
| `cmd_work` | Goes round in its loop: first `rescue`, then `one_job` | |
| `rescue` | Looks for slips of dead workers. There are none | |
| `one_job` | Its time has come. So take the lock, and move it | `work/TIME.ID.0` |
| `one_job` | Reads the words with `mapfile`, and runs them with `timeout` | the output goes to `log/ID` |
| `settle` | The code is 0 | `done/ID` |
| `one_job` | Closes `fd`, and so gives the lock back. The loop begins again | |

And the paper job, which fails? Only `settle` is different: back to `new/LATER.ID.1`, then `new/LATER.ID.2`, then `dead/ID`.

Now some places that are worth a second look:

- **`trap 'stop=1'`** and nothing more. While a job runs in the foreground, Bash waits with the trap until the job has ended. In [Clean up and locks](/programming/bash/19-clean-up-and-signals/), this was a problem. Here it is exactly what we want.
- **`timeout`** starts the job in a process group of its own. So Ctrl+C reaches the worker, but not the job, and it can finish.
- **`return 1` at the first job in the future:** the wildcard sorts by time.
- **`-x` also waits for `work`,** not only for `new`. A job that is still running elsewhere may fail and come back.
- **The double loop in `cmd_run`:** a signal interrupts `wait`, although the worker is still finishing its job. So it asks with `kill -0` whether the worker is still there, and waits again. (The same as in the entrypoint on the page about [containers](/programming/bash/36-containers-and-pipelines/).)
- **`move`** renames, and then writes the directory of the target to the disk. `${2%/*}` cuts `done/17` down to `done`.
- **`cmd_retry`** remembers in `found` whether anything fitted. Otherwise, a wrong ID would be silent.
- **`rescue` before each job.** This costs a look into `work`, where there are never more files than workers.

## Step 6: pull the plug

A promise that nobody has tested is a wish. So: 60 slips, 3 workers, and a "power failure" every now and then, which kills all of them with KILL.

```bash title="plug.sh"
#!/usr/bin/env bash
export QUEUE=$PWD/plug QUEUE_PAUSE=0 QUEUE_TRIES=20
rm -rf "$QUEUE" slips runs; mkdir slips
cat > print.sh <<'END'
#!/usr/bin/env bash
# prints a slip. May run twice: the same order gives the same file
# QUEUE_ID is the name of the job. queue.sh sets it before it starts us (see one_job)
echo "$1" >> runs
echo "order $1" > "slips/.$1.$QUEUE_ID"
sleep 0.15
mv "slips/.$1.$QUEUE_ID" "slips/$1"
END
chmod +x print.sh
for i in {1..60}; do ./queue.sh add ./print.sh "$i" > /dev/null; done

for failure in 1 2 3 4; do
  setsid ./queue.sh run 3 2> /dev/null & group=$!
  sleep 0.7
  kill -KILL -- "-$group" 2> /dev/null; wait "$group" 2> /dev/null
done
left=$(ls "$QUEUE/work" | wc -l)
if (( left > 0 )); then left=some; else left=none; fi     # the number is different each time
echo "after 4 failures, jobs left in work: $left"

for i in 1 2 3; do ./queue.sh work -x 2> /dev/null & done; wait
echo "slips: $(ls slips | wc -l) of 60"
(( $(wc -l < runs) > 60 )) && echo "some jobs were started more than once"
./queue.sh status | paste -sd' '
```

```bash
./plug.sh 2> /dev/null
```

```text
after 4 failures, jobs left in work: some
slips: 60 of 60
some jobs were started more than once
new 0 work 0 done 60 dead 0
```

All 60 slips are there, none is missing, none is half. And some jobs were started twice. This is not a mistake but the promise: **at least once**.

(`setsid` puts all three workers into one group, and `kill -- -NUMBER` hits the whole group. The jobs have groups of their own, because of `timeout`. So some of them survive "the power failure". In a real one they would not, but the queue does not depend on it.)

## Step 7: twice, and still right

So the job must be able to stand being done twice. This is called **idempotent**, and you know it from [Change things safely](/programming/bash/21-safe-changes/). Three ways:

| Way | Example |
| --- | --- |
| The result has a fixed name | The slip above: the same order writes the same file |
| Look first whether it is done | "Is there already an invoice with this number?" |
| Hand on the ID | Payment services take an ID (**idempotency key**) and ignore the second request with the same one |

For the third way, each job gets its ID in `$QUEUE_ID`. It stays the same at each try.

And the printer? Paper that is printed cannot be taken back. So the honest solution is on the paper: the ID of the order in small print, so that the cook sees "I have already had this one".

## Step 8: into service

```ini title="cup-queue.service"
[Unit]
Description=Job queue of the Blue Cup

[Service]
User=cup
Environment=QUEUE=/var/lib/cup/queue
ExecStart=/opt/cup/queue.sh run 4
Restart=always
KillMode=mixed
TimeoutStopSec=90

[Install]
WantedBy=multi-user.target
```

Its place is `/etc/systemd/system/`.

- `KillMode=mixed`: TERM only for the main process, so that the jobs can finish. After `TimeoutStopSec`, KILL for all that are left.
- 90 seconds are more than `QUEUE_LIMIT`, so each job has enough time.
- All programs that add jobs need the right to write in `/var/lib/cup/queue`. And whoever may write there can run commands as `cup`. A job is a command! So only this group.

This file was not started for this page, because the test machine has no systemd.

And watch it: `dead` larger than 0, or the oldest file in `new` older than ten minutes. The second one shows that the workers do not keep up, or do not run at all. Clean up as well: `find /var/lib/cup/queue/done /var/lib/cup/queue/log -type f -mtime +14 -delete`. (Do not forget `-type f`. Otherwise, `find` also deletes the directory `done` itself when it is empty and old, and then no job can be finished any more.)

## When is it enough?

| Good for | Not for |
| --- | --- |
| One computer | Several computers. `flock` and rename over a network drive are a chapter of their own |
| Some thousand jobs per hour | Thousands per second: each job costs several `sync` and processes |
| Jobs that are commands | Many receivers for the same message |
| Up to some ten thousand waiting files | Millions: `new/*` is read before each job |

Between this and RabbitMQ, there is a middle: a table in the database that you already have. (`SELECT ... FOR UPDATE SKIP LOCKED` in PostgreSQL is the same idea as our `flock -n`.)

## Exercises

**Recall**

1. Why is a job first written into `tmp`?
2. How does the queue notice that a worker has died?
3. What does "at least once" mean for the one who writes a job?

**Apply**

4. Show the age of the oldest waiting job in seconds.
5. Add a command `log ID`, which shows the output of a job.
6. Add jobs that may only start at a certain time: `add -d SECONDS COMMAND`. Which line changes?

**Troubleshoot**

7. A job starts a server in the background (`server &`) and ends with code 0. What is strange now, and is it a problem?
8. `status` shows `work 1` for three hours, although `QUEUE_LIMIT` is 60. Where do you look?
9. After a power failure, an empty file lies in `new`. Which line was left out?

**Design**

10. Important jobs should overtake the others. How?
11. The queue is full: 80,000 jobs, and more are added than done. What do you do now, and what tomorrow?
12. A worker should process jobs of the same table strictly one after the other. What makes this difficult?

<details>
<summary>Solutions</summary>

1. So that no worker sees a half-written one. The rename makes it visible in one step.
2. The lock on the job file is free, although it is in `work`.
3. It may run a second time, also after it was finished. So the result must be the same.
4. ```bash
   ./queue.sh add true > /dev/null; sleep 1
   first=$(ls queue/new | head -n 1); first=${first%%.*}
   echo "$(( (${EPOCHREALTIME/[.,]/} - first) / 1000000 )) s"
   ```

   ```text
   1 s
   ```
5. `cmd_log() { [[ ${1:-} =~ ^[0-9]+-[0-9]+$ ]] || usage; cat -- "$q/log/$1"; }`, and `log` in the `case`. The check prevents `../../etc/passwd`.
6. Only the name: `new/$(( REPLY + seconds * 1000000 )).$id.0`. The rest already works, because retries use the same thing.
7. The server has inherited the lock of the job file. The file is already in `done`, where nobody asks for the lock. So it is no problem, except that the number stays occupied. But the server is not watched by anybody. It should be a service.
8. `timeout` sends TERM, and after 5 seconds KILL. If a process hangs in the kernel (a network drive that does not answer, state `D` in `ps`), even KILL has to wait. Or the job has started another process that has inherited the lock.
9. `sync` for the file before the `mv`.
10. A second directory `urgent`, which is looked at first. Or a time from the past in the name. But both can mean that normal jobs never get their turn (**starvation**), so for example every fifth time take a normal one.
11. Now: look at what kind of jobs they are, and whether they still make sense. More workers, if the target can take it. Tomorrow: a limit for `add` ("the queue is full" is an honest answer, and it is called **backpressure**), and an alarm for the age of the oldest job.
12. If job 1 of table 4 fails and comes again in 4 seconds, job 2 must wait, but the other tables must not. So one needs a queue for each table, or a lock for each table with the question of what happens to the others. Kafka solves it with partitions.

</details>

## Demo lab

Files are in
[`labs/programming/bash/38-job-queue`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/38-job-queue), on your computer `/labs/38-job-queue` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Build your own `~/bash/queue.sh`. Do it with the picture of the states next to you, not with the code. When you are stuck, read one step again. These are the demands:

1. **`add COMMAND [ARGUMENT]...`** puts a job into the queue, and prints only its ID to the standard output. The arguments arrive in the job exactly as they were given, also with spaces, `$`, line breaks, or empty ones.
2. **`work`** does one job after the other, the oldest first, and waits for new ones. **`work -x`** ends when nothing is left to do.
3. **`status`** prints exactly four lines, in this order, a word and a number with one space between them:

   ```text norun
   new 8
   work 0
   done 0
   dead 0
   ```

4. **Several workers** at the same time: each job is done by exactly one of them.
5. **A job that fails** is tried again, after `QUEUE_PAUSE` seconds, then after twice as many, and so on, at most `QUEUE_TRIES` times altogether. Then it is `dead`. What it prints is **appended** to `$QUEUE/log/ID`, so the log shows the output of all tries.
6. **`retry ID`** brings a dead job back to `new`.
7. **A worker that was killed** (`kill -9`): the next worker does its job again, but only when the old job has really ended. Never two at the same time.
8. **A job that hangs** is stopped after `QUEUE_LIMIT` seconds, and the next job gets its turn.
9. **TERM to a worker:** it finishes the job that is running, starts no other one, and ends.
10. **Exit codes:** wrong usage 2, `retry` with an unknown ID 1.
11. The settings `QUEUE`, `QUEUE_TRIES`, `QUEUE_LIMIT` and `QUEUE_PAUSE` come from the environment.

Check it: `bash /labs/38-job-queue/check.sh ~/bash/queue.sh`. It takes about 15 seconds, uses four workers at a time, and kills one of them. Expected: `10 of 10 correct`.

## Break-fix scenario

Time limit: 15 minutes. This was the script before the power failure:

```bash title="broken.sh"
#!/usr/bin/env bash
# prints all orders in orders.txt
while read -r order; do
  n=$((n + 1))
  echo "$order" > slip-$n.txt
  sed -i 1d orders.txt
done < orders.txt
```

**What Mira reports:** "While it was running, two new orders came in. One is missing. And after the power failure, one was printed twice."

You can watch it yourself. Make a file with five orders (`printf 'order %s\n' 1 2 3 4 5 > orders.txt`), and write `sleep 2` between the `echo` and the `sed`, so that you have time. Start the script. In a second terminal, add an order (`echo "order 6" >> orders.txt`), and look at `orders.txt` and at the slips. For the power failure, stop it with `kill -9` in the middle and start it again.

<details>
<summary>Solution</summary>

1. `sed -i` creates a **new** file and renames it over the old one. The loop goes on reading the old one, which has no name any more. Whoever appends with `>>` in this moment may write into the old file, and the line is lost.
2. The state is in two places, in the loop and in the file. Between "written" and "deleted", a crash leaves a job that is done but still in the list.
3. The number `n` begins again at 1 after a restart. So the next slips overwrite the old ones.

With the queue, the producer adds a job for each order, and the script becomes one line. For old orders in a file:

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
export QUEUE=$PWD/orders-queue
while IFS= read -r order || [[ -n $order ]]; do
  ./queue.sh add bash -c 'echo "$1" > "slip-$QUEUE_ID.txt"' _ "$order" > /dev/null
done
./queue.sh work -x
```

```bash
printf 'tea 4\nflat white 7' | ./fixed.sh
cat slip-*.txt
```

```text
tea 4
flat white 7
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Why does our queue change the state of a job with `mv`?
- It is shorter than `cp`
+ It happens completely or not at all
- `mv` locks the directory
! So each job is in exactly one state, also after a crash.

? What does "at least once" promise?
+ No job is lost, but some may run twice
- Each job runs exactly once
- A job runs once or not at all
! "At most once" is the opposite: never twice, but some get lost.

? Type the command that waits until a file is really on the disk.
= sync
= sync file
! Without it, the data can still be only in memory.

? How do we notice that a worker is dead?
- It has not written for 10 minutes
- We ask it over the network
+ Its lock on the job file is free
! The kernel releases locks at each kind of death.

? What are dead letters?
- Jobs that are done
+ Jobs that were given up after several tries
- Jobs with a wrong name
! For a person to look at. They should trigger an alarm.

? Why does the pause double after each failure?
+ So that a sick target is not hammered on
- So that the log stays short
- Because `sleep` needs it
! Its name is exponential backoff.

? Type the character that separates the words in our job files (as `printf` writes it).
= \0
= '\0'
! It cannot appear in an argument.

? Two workers see the same file in `new`. What decides?
- The one with the smaller PID
+ The lock, and the look whether the file is still there
- Both do it
! Check, lock, check again.

? What is an idempotent job?
- A fast one
- One without output
+ One that gives the same result if it is run twice
! Needed for each queue that promises "at least once".

? What is the most useful number for an alarm?
- The number of all finished jobs
+ The age of the oldest waiting job
- The size of the directory
! It rises if workers are missing, too slow, or hanging.
```

## Common mistakes

- **Moving to `done` before the work.** Then a crash loses the job, and nobody notices.
- **Retry without an end.** One broken job keeps a worker busy forever.
- **Retry for hopeless errors.** "File does not exist" does not get better in 4 seconds. A second code for "do not try again" is a good extension.
- **Keeping large data in the job.** Put a path or an ID into it, not the picture.
- **Forgetting `dead`.** A directory that nobody looks at is the same as `/dev/null`.

## In production

- **systemd** itself is a small queue: `systemd-run --unit=NAME COMMAND` starts a job that is watched and logged.
- **Cloud queues** (SQS, Pub/Sub) promise "at least once", too, and lock with a time limit (**visibility timeout**) instead of a real lock, because they cannot see over the network whether you are alive.
- **`at` and `batch`** are the oldest ones: they store commands in files under `/var/spool`, very similar to here.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: a message queue](/programming/go/42-message-queue/) | A server of its own with a log on the disk, thousands of messages per second |
| [Python: databases](/programming/python/27-databases/) | The jobs are rows in a table, and the database does the locking |

## Oral questions

1. *How does your queue survive a power failure?* Strong answer: state on the disk, tmp, sync, rename, free locks after the restart. ([Our rail](#our-rail-directories))
2. *How do two workers avoid doing the same job?* Strong answer: open the file, `flock -n`, then look again whether it is still there, then `mv`; the lock belongs to the file, not to its name. ([Take one, and only one](#step-2-take-one-and-only-one))
3. *How do you notice dead workers, and what do others do?* Strong answer: lock against time limit, advantages of each. ([A worker dies](#step-4-a-worker-dies))
4. *Exactly once: is that possible?* Strong answer: not alone; at least once plus idempotent. ([Twice, and still right](#step-7-twice-and-still-right))
5. *When do you take a real message system?* Strong answer: several computers, rate, many receivers. ([When is it enough?](#when-is-it-enough))

## Cheat sheet

| Task | How |
| --- | --- |
| Store safely | write into `tmp`, `sync`, `mv -T`, `sync` the directory |
| Keep arguments | `printf '%s\0' "$@" > f`, `mapfile -t -d '' a < f` |
| Take a job | open, `flock -n`, still there?, `mv` |
| Is the owner alive? | try `flock -n` on its file |
| Growing pause | `pause * 2 ** (tries - 1)` |
| Finish, then stop | `trap 'stop=1' TERM`, job in the foreground |
| Limit | `timeout -k 5 60 cmd` |

## Primary sources

- `man 2 rename`, `man 2 flock`, `man 2 fsync`
- [Maildir, the original description](https://cr.yp.to/proto/maildir.html)
- [Amazon SQS: visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)

```next
Nothing gets lost in the café any more. One script is left that nobody has dared to touch. It has 34 lines. By now, you have met every one of them.
Lena opens `friday.sh` and scrolls to line 27. "There are still 37 numbers in here," she says. "And I would like to know what he wanted to tell us."
/programming/bash/39-project-friday/ | The last lines of friday.sh
```
