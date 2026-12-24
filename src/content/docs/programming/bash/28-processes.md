---
title: Processes and subshells
description: What happens when a command starts, why variables get lost, what a child inherits, and how to work with background jobs.
sidebar:
  label: Processes and subshells
  order: 28
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
"Bash cannot do much," says Omar. Lena protests. "It copies, it sorts, it ..." "No," he says. "`cp` copies. `sort` sorts. Bash is the host of a party who knows whom to call."
"And how does it call them?" He grins. "It clones itself. The clone puts on a mask, does the work, and dies. For every single `ls` that you have ever typed."
Lena looks at the terminal for a while. "Then where," she asks slowly, "is the `count` that I set in the loop last month?" "With the clone," says Omar.
```

```guess
? `x=1; ( x=2 ); echo $x`. What comes out?
+ `1`
- `2`
- Nothing
! The round brackets start a copy of the shell. It has its own `x`, changes it, and ends. Your `x` has never been touched.
```

## The basics first

### Copy, then change: `fork` and `exec`

A **process** is a running program with its own memory and a number, the PID. Linux makes new processes in two steps, and both have a name:

1. **fork**: the process makes a complete copy of itself, with all variables and open files.
2. **exec**: the copy throws its program away and loads another one. The number and the open files stay.

```scene
title What happens at "ls > list.txt"
a terminal 0,0.8 "Bash" "PID 100"
b terminal 50,0.8 "Copy of Bash" "PID 101"
c file 100,0 "list.txt" "opened"
d gear 100,1.7 "ls" "PID 101"
step You press Enter. Bash makes a copy of itself (fork). | a>b "copy" blue | hi a,b
step The copy opens the file for `>`. Only the copy. This is why your own terminal still prints to the screen afterwards. | b>c "open" orange | hi b,c
step Now the copy becomes `ls` (exec). The number stays, and the open file, too. | b>d "becomes" purple | hi d
step `ls` writes and ends. Bash was waiting, and gets the exit code. | d>a "code 0" green | hi a
```

We can watch it. `strace` writes down what a program asks the system for:

```bash
strace -f -e trace=clone,execve bash -c 'ls > /dev/null; true' 2>&1 | grep -E 'clone|execve' | cut -d, -f1
```

```text title="Example run"
execve("/usr/bin/bash"
clone(child_stack=NULL
[pid  1013] execve("/usr/bin/ls"
```

Look only at the three names in front. (`cut` keeps the text before the first comma. The rest would be details for the system.) `execve` is exec: a process becomes another program. `clone` is the modern name of the system call for fork. So: first Bash starts, then it copies itself, then the copy, number 1013, becomes `ls`.

**Built-in commands** (`echo`, `cd`, `read`, `[[ ]]`, `printf`) need neither. Bash does them itself. This makes them fast. And `cd` **must** be built in: a copy that changes its directory would be of no use to you.

### Subshells: copies without a mask

Sometimes the copy does not become another program, but goes on as Bash. This is a **subshell**. It appears here:

| You write | Subshell? |
| --- | --- |
| `( commands )` | yes |
| `$( commands )` | yes |
| `a \| b \| c` | each part |
| `commands &` | yes |
| `<( commands )` | yes |
| `{ commands; }` | **no** |
| `if`, `while`, functions | no, unless they stand in one of the above |

```bash title="lost.sh"
#!/usr/bin/env bash
x=1
( x=2; cd /; echo "inside: x=$x in $PWD" )
echo "outside: x=$x in ${PWD##*/}"
n=0
printf 'a\nb\n' | while read -r _; do n=$(( n + 1 )); done
echo "after the pipe: n=$n"
{ n=5; }
echo "after curly brackets: n=$n"
```

```bash
./lost.sh
```

```text
inside: x=2 in /
outside: x=1 in bash
after the pipe: n=0
after curly brackets: n=5
```

A subshell gets **copies** of everything, and gives **nothing** back, except for output and the exit code. Like a guest who gets a photocopy of your notebook: whatever they write into it, your notebook does not change.

:::tip[First visit?]
The table with the subshells, and the sentence "gets everything, gives nothing back". Then the environment. Job control is for the moment in which you start something with `&`.
:::

## Why this matters

`cat list | while read ...; do count=...; done` is perhaps the most asked question about Bash on the internet. People find a trick that helps, without knowing why. With the picture of the copy, you do not need the trick. You see where a copy is made.

The same picture also explains why `exit` in a pipe does not end your script, why `export` does not work backwards, why `cd` in a script does not move your terminal, and why a loop with `$( )` is slow.

## Objectives

After this page you can:

- describe what happens between Enter and the first output
- find the subshells in a script, and get results out of them
- say what a child process inherits, and what not
- use `exec` to replace a shell
- start, watch and end background jobs

## Prerequisites

- [Streams and pipes](/programming/bash/08-streams/), [Cleaning up and signals](/programming/bash/19-clean-up-and-signals/)
- Helpful: the Linux page about [processes](/linux/05-processes/)

## Mental model

```mermaid
flowchart TD
  P["Your shell<br/>x=1, export Y=2"] -->|"fork"| S["Subshell<br/>copy of everything"]
  S -->|"exec"| C["Program<br/>only the environment: Y=2"]
  S -.->|"output, exit code"| P
  C -.->|"output, exit code"| P
```

Downwards goes much, upwards only two things. The subshell knows all variables. The program after `exec` knows only the exported ones, because its memory is new.

## In depth

### How to get results out

| Way | When |
| --- | --- |
| `x=$( ... )` | One text |
| `< <( ... )` instead of a pipe | The loop then runs in **your** shell, and the producer in the copy |
| `mapfile -t a < <( ... )` | Many lines |
| The exit code | Yes or no |
| A file | Large results, or from the background |
| `x=${ ...; }` (since Bash 5.3) | Output without a subshell: also variables that are set inside stay |

```bash title="keep.sh"
#!/usr/bin/env bash
n=0
while read -r _; do n=$(( n + 1 )); done < <(printf 'a\nb\n')
echo "1: n=$n"
get() { calls=$(( calls + 1 )); echo "result $calls"; }
calls=0
a=$(get); a=$(get)
echo "2: $a, calls=$calls"
b=${ get; }; b=${ get; }
echo "3: $b, calls=$calls"
```

```bash
./keep.sh
```

```text
1: n=2
2: result 1, calls=0
3: result 2, calls=2
```

`${ command; }` is new. (A space after the bracket, a semicolon before the end, as with `{ }`.) It runs in your own shell, and only its output is caught. In scripts for older servers, you cannot use it yet.

There is also `shopt -s lastpipe`: then the **last** part of a pipe runs in your shell. It works only in scripts, not in the terminal. (The reason: the terminal has **job control**, the thing with Ctrl+Z and `fg`. It wants to stop and continue a whole pipe, and your own shell cannot be a part of that. In scripts, job control is off. More about it [below](#background-jobs).)

### Numbers: `$$`, `$BASHPID`, `$!`

```bash title="numbers.sh"
#!/usr/bin/env bash
compare() {
  if [[ $$ == "$BASHPID" ]]; then echo "$1: the same"; else echo "$1: different"; fi
}
compare "script, \$\$ and BASHPID"
( compare "subshell, \$\$ and BASHPID" )
sleep 0.1 &
if (( $! > 0 )); then echo "the last one in the background has a number, too"; fi
```

```bash
./numbers.sh
```

```text
script, $$ and BASHPID: the same
subshell, $$ and BASHPID: different
the last one in the background has a number, too
```

- `$$` is the number of the **script**, also inside of a subshell. Good for a lock file or a log.
- `$BASHPID` is the number of the process that is really running now.
- `$!` is the number of the last one that you sent into the background. `$PPID` is the parent.

### What a child inherits

| | Subshell | Other program, also another script |
| --- | --- | --- |
| Normal variables | yes | no |
| Exported variables | yes | yes |
| Arrays, functions, `shopt` | yes | no |
| Current directory, `umask` | yes | yes |
| Open files | yes | yes |
| Traps | no (reset). Only with `set -E`, the `ERR` trap comes along | no. But ignored signals stay ignored |
| Limits (`ulimit`), user, rights | yes | yes |

The **environment** is a list of `NAME=text` that each program gets at its start. `export` puts a variable on this list:

```bash title="env.sh"
#!/usr/bin/env bash
secret=1
export public=2
bash -c 'echo "child: secret=[$secret] public=[$public]"'
only_now=3 bash -c 'echo "child: only_now=[$only_now]"'
echo "me: only_now=[${only_now:-}]"
env -u public bash -c 'echo "child: public=[$public]"'
```

```bash
./env.sh
```

```text
child: secret=[] public=[2]
child: only_now=[3]
me: only_now=[]
child: public=[]
```

- `NAME=value command` sets it only for this one command.
- A child cannot change anything in the environment of the parent. There is no way back. This is why `export PATH=...` in a script does not help your terminal, and why `source` exists: it runs the file in **your** shell, without any copy.
- `declare -x` or `env` show the list. Everything that runs as your user can read it, in `/proc/PID/environ`. So it is not a safe.

### `exec`: no way back

`exec program` replaces the shell itself, without a copy. The lines after it never run:

```bash title="replace.sh"
#!/usr/bin/env bash
echo "before: $$"
exec bash -c 'echo "after:  $$"'
echo "never"
```

```bash
./replace.sh
```

```text title="Example run"
before: 1207
after:  1207
```

The same number. It is still the same process, only the program in it is another one.

It is used at the end of start scripts: prepare the settings, then `exec` the real server. The server then gets the signals directly, and no sleeping Bash stands in between. The page about containers is built on this.

(`exec` without a program but with a redirection, such as `exec 9> file`, is something else: it changes the open files of your own shell. That is the next page.)

### Background jobs

```bash title="jobs.sh"
#!/usr/bin/env bash
sleep 0.4 & slow=$!
( sleep 0.1; exit 3 ) & quick=$!

wait "$quick"; echo "quick ended with code $?"
wait "$slow"; echo "slow ended with code $?"
wait 99999; echo "unknown: code $?"
```

```bash
./jobs.sh
```

```text
quick ended with code 3
slow ended with code 0
./jobs.sh: line 7: wait: pid 99999 is not a child of this shell
unknown: code 127
```

- `&` starts a copy, and Bash does not wait.
- The process 99999 is not a child of this script. So `wait` complains and returns 127.
- `wait PID` waits for one, and returns **its** exit code. `wait` without a number waits for all, and returns 0, no matter what happened. So collect the numbers.
- `kill -0 NUMBER` sends **no** signal. It only asks "is this process still there?", and answers with its exit code. So a loop can look at a child again and again: `while kill -0 "$pid" 2>/dev/null; do sleep 0.1; done`.
- `wait -n` waits until **any** one has finished. The page about parallel work uses it.

In the terminal, there are also **jobs**: Ctrl+Z stops a program, `bg` lets it go on in the background, `fg` brings it back, `jobs` shows the list, and `kill %1` ends job 1. In scripts, this **job control** is switched off, and `%1` often works only by luck. Use the numbers from `$!`.

### Zombies and orphans

- **Zombie:** a child has ended, but the parent has not asked for the exit code. Only the entry in the table is left. In `ps`, it has the status `Z`. Bash collects its own children by itself. If you see many zombies, a **program** forgets to do it, or runs in a container as number 1 without this duty.
- **Orphan:** the parent has ended, and the child goes on. It gets a new parent, normally process number 1. This is how `nohup long-program &` survives. It is also how your script leaves things behind if you do not stop its children.

If you close the terminal, all its jobs get the signal `HUP`. `nohup command &` or `disown` protect against it. For anything important, `tmux` or a systemd service is better.

**Numbers are given out again.** Some scripts write their number into a file, a **PID file**, so that another script can stop them later. After a crash or a restart, the file is still there, but the number may now belong to a completely different program. `kill -0` says "yes, it is there", and your script stops somebody else. Look at the command line first, with `ps -o args= -p "$pid"`. Or use a tool that does not need such a file: systemd, or `flock`.

### What does a copy cost?

Between one and a few milliseconds. This sounds like nothing:

```bash title="cost.sh" norun
#!/usr/bin/env bash
TIMEFORMAT='%R s'
exec 2>&1
x="report.csv"
echo -n "1000 times \$(basename): "; time for (( i = 0; i < 1000; i++ )); do y=$(basename "$x" .csv); done
echo -n "1000 times \${x%.csv}:   "; time for (( i = 0; i < 1000; i++ )); do y=${x%.csv}; done
```

```bash norun
./cost.sh
```

```text title="Example run"
1000 times $(basename): 3.224 s
1000 times ${x%.csv}:   0.002 s
```

One is nothing, a thousand are visible, a million are a coffee break. The page about speed comes back to this.

## Worked example

**Problem:** check a list of services. Count the bad ones, and end with an error if there are any. This is the first try:

```bash title="check1.sh"
#!/usr/bin/env bash
bad=0
printf 'web ok\ndb bad\nmail bad\n' | while read -r name state; do
  if [[ $state != ok ]]; then
    echo "$name is $state"
    bad=$(( bad + 1 ))
  fi
done
echo "$bad bad"
exit $(( bad > 0 ))
```

```bash
./check1.sh; echo "code $?"
```

```text
db is bad
mail is bad
0 bad
code 0
```

1. **Draw the copies.** The pipe has two parts: `printf` and the whole `while` loop. The loop is a subshell. `bad` is counted there, up to 2, and dies with it.
2. **Which part needs the variable?** The loop. So the loop must stay in our shell, and the producer becomes the copy.
3. **Turn it around:** `done < <( ... )`.

   ```bash title="check2.sh"
   #!/usr/bin/env bash
   set -euo pipefail
   services() { printf 'web ok\ndb bad\nmail bad\n'; }
   bad=0
   while read -r name state; do
     if [[ $state != ok ]]; then
       echo "$name is $state"
       bad=$(( bad + 1 ))
     fi
   done < <(services)
   wait "$!" || { echo "the list is not complete" >&2; exit 2; }
   echo "$bad bad"
   exit $(( bad > 0 ))
   ```

   ```bash
   ./check2.sh; echo "code $?"
   ```

   ```text
   db is bad
   mail is bad
   2 bad
   code 1
   ```

4. **And if `services` fails?** Nobody asks a `<( )` for its exit code. After it, `$!` is its number, so `wait "$!"` tells us. (Bash 4.4 and newer.)

## Demo lab

Files are in
[`labs/programming/bash/28-processes`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/28-processes), on your computer `/labs/28-processes` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/within.sh SECONDS COMMAND...`: your own small `timeout`, without using `timeout`. (Do not write `kill 0` in it. This is a signal to your **own** whole group, and the script that has called you is usually in the same group. It would be hit, too.)

1. It runs the command, and passes on its output and its exit code.
2. If the command is not done after SECONDS: send TERM, exit code 124, message `too slow` on the error channel. (A hint: ask with `kill -0` in a loop whether the command is still there, with a short `sleep` between the questions.)
3. If it is still there one second after TERM, send KILL. The exit code is then 137.
4. If `within.sh` itself gets TERM, the command is stopped, too, and the exit code is 143.
5. Nothing may be left behind: not the command, not the programs that the command has started, and no `sleep` of yours. (A hint: `setsid COMMAND` starts a command in a **process group** of its own. The number of the group is the PID of the command, and `kill -- -NUMBER`, with a minus, sends a signal to the whole group.)
6. The command can read from the standard input. (A hint: Bash gives commands in the background an empty input. `< /dev/stdin` brings it back.)
7. Wrong usage: code 2.
8. Check it: `bash /labs/28-processes/check.sh ~/bash/within.sh`. Expected: `11 of 11 correct`.

<details>
<summary>Solution</summary>

```bash title="within.sh"
#!/usr/bin/env bash
set -u
[[ $# -ge 2 && $1 =~ ^[0-9]+$ ]] || { echo "usage: within.sh SECONDS COMMAND..." >&2; exit 2; }
limit=$1
shift

setsid "$@" < /dev/stdin &
child=$!

# look again and again, instead of a second background process: so nothing can be left behind
alive() { kill -0 "$child" 2>/dev/null; }

# stop: TERM for the whole group, at most two seconds later KILL. Code 1 if KILL was necessary
stop() {
  local end=$(( SECONDS + 2 )) hard=0
  kill -- "-$child" 2>/dev/null
  while alive && (( SECONDS < end )); do sleep 0.05; done
  if alive; then hard=1; fi
  kill -KILL -- "-$child" 2>/dev/null
  wait "$child" 2>/dev/null
  return "$hard"
}
trap 'stop; exit 143' TERM
trap 'stop; exit 130' INT

end=$(( SECONDS + limit ))
while alive && (( SECONDS < end )); do sleep 0.05; done

if alive; then
  echo "within.sh: too slow" >&2
  if stop; then exit 124; else exit 137; fi
fi
wait "$child"
code=$?
kill -KILL -- "-$child" 2>/dev/null      # what the command has left in the background
exit "$code"
```

- `setsid` puts the command and everything that it starts into one group. `kill -- "-$child"` reaches all of them. Without this, `within.sh 1 bash -c 'sleep 60; true'` would stop only the `bash`, and the `sleep` would go on alone.
- KILL is sent to the group in every case. If all have ended after TERM, nobody is there to receive it, and `2>/dev/null` hides the message about that.
- `SECONDS + 2`: the counter knows only whole seconds. If it is about to jump, `+ 1` could be over after a moment. With `+ 2`, the command has between one and two seconds.
- `kill -0` sends no signal. It only asks: "is this process there, and may I send it something?"
- The script looks every 0.05 seconds. This is simple, and a signal never has to wait longer than that for its trap.
- `SECONDS` counts whole seconds, so the limit may be up to one second shorter. `EPOCHREALTIME` would be exact.
- The last `wait` gives the exit code of the command. We keep it, tidy up the group once more, and hand it on. This matters if the command ends in time, but leaves a program in the background.

</details>

## Exercises

**Recall**

1. What do fork and exec do?
2. Which of these make a subshell: `( )`, `{ }`, `$( )`, a function, a pipe, `&`?
3. What can come back from a child process?

**Apply**

4. Run a command in another directory, without changing your own.
5. Start three commands at the same time, and print the exit code of each.
6. Show the environment of a running process with the number `$p`, one variable per line.

**Troubleshoot**

7. `echo hello | read x; echo "$x"` prints an empty line. Why? Give two solutions.
8. A script contains `cd /srv/cup`. After running it, you are still in your home directory. Is it broken?
9. `die() { echo "$1" >&2; exit 1; }`, and `x=$(load || die "no data")`. The message comes, but the script goes on. Why?

**Design**

10. When would you use `( )` on purpose?
11. A script starts a server as its last line. What do you gain with `exec`?
12. Why does Bash make a copy first, and not start the new program directly?

<details>
<summary>Solutions</summary>

1. fork copies the running process. exec replaces its program by another one, and keeps number and open files.
2. `( )`, `$( )`, each part of a pipe, `&`. Not `{ }` and not a function.
3. Its output and its exit code. (And what it did to files.)
4. `( cd /srv && ls )`
5. ```bash title="three.sh"
   #!/usr/bin/env bash
   pids=()
   for code in 0 4 2; do ( sleep 0.1; exit "$code" ) & pids+=("$!"); done
   for p in "${pids[@]}"; do
     if wait "$p"; then echo "ok"; else echo "code $?"; fi
   done
   ```

   ```bash
   ./three.sh
   ```

   ```text
   ok
   code 4
   code 2
   ```

6. `tr '\0' '\n' < "/proc/$p/environ"`. The entries are separated by zero bytes. It shows the state at the start of the process.
7. `read` runs in a subshell. `read -r x < <(echo hello)`, or `x=$(echo hello)`, or `shopt -s lastpipe` in a script.
8. No. The script is a process of its own with its own directory.
9. `exit` ends only the subshell of `$( )`. Outside: `x=$(load) || die "no data"`.
10. For a change that must not leave a trace: `cd`, `set`, `umask`, `IFS`, `export` for a few lines. Then nobody has to restore anything.
11. The server gets the number of the script, so systemd and Docker reach it directly with signals, its exit code is the real one, and no useless Bash stays in the memory.
12. In the moment between copy and start, the copy can prepare everything for the new program: open files, change the directory, set the environment. This is how `>` works, without `ls` knowing about it.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` should load settings, then start three workers, and report which one failed.

```bash title="broken.sh"
#!/usr/bin/env bash
cat <<'END' | while IFS='=' read -r k v; do export "$k=$v"; done
WORKERS=3
END
bash -c 'export READY=yes'
for i in $(seq $WORKERS); do
  (sleep 0.$i; [ $i != 2 ]) &
done
wait
echo "ready: $READY, workers: $WORKERS, code: $?"
```

**What Lena reports:** "`ready: , workers: , code: 0`. It started, hm, nothing?"

<details>
<summary>Solution</summary>

1. The `export` in the loop happens in a subshell of the pipe. `WORKERS` stays empty, `seq` gets nothing, no worker starts.
2. `bash -c 'export ...'` changes the environment of a child that ends at once.
3. `wait` without numbers always returns 0. And `$?` in the `echo` would be that of the `wait`.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
while IFS='=' read -r k v; do
  [[ $k == WORKERS && $v =~ ^[1-9]$ ]] && export "$k=$v"
done <<'END'
WORKERS=3
END
export READY=yes

pids=()
for (( i = 1; i <= WORKERS; i++ )); do
  ( sleep "0.$i"; (( i != 2 )) ) &
  pids+=("$!")
done
bad=0
for i in "${!pids[@]}"; do
  wait "${pids[i]}" || { echo "worker $(( i + 1 )) failed with code $?"; bad=1; }
done
echo "ready: $READY, workers: $WORKERS, bad: $bad"
```

```bash
./fixed.sh
```

```text
worker 2 failed with code 1
ready: yes, workers: 3, bad: 1
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does fork do?
- It loads a new program
+ It copies the running process
- It ends a process
! The copy then becomes the new program with exec.

? Which one is **no** subshell?
- `( cd /tmp )`
+ `{ cd /tmp; }`
- `$( cd /tmp )`
! Curly brackets run in your own shell.

? `echo 5 | read n; echo $n`. What comes out?
- `5`
+ An empty line
- An error
! `read` ran in a copy that is already gone.

? What does another program get from your variables?
- All of them
+ Only the exported ones
- None
! They stand in its environment.

? Type the variable with the number of the last background process.
= $!
! Save it at once. The next `&` overwrites it.

? What does `wait` without numbers return if one child failed?
+ `0`
- `1`
- The code of the child
! Use `wait PID` for each one.

? Why is `cd` built into Bash?
- Because it is used often
+ A child could not change the directory of the shell
- To save memory
! Each process has its own directory.

? What happens after `exec sleep 5` in a script?
- The next line runs after 5 seconds
- The next line runs at once
+ No further line runs
! The shell has become `sleep`.

? `(exit 3); echo $?`. Type the output.
= 3
! `exit` ended only the subshell, and its code came back.

? Why is a loop with `$(basename "$f")` slow?
+ Each round starts new processes
- `basename` reads the file
- `$( )` waits a second
! `${f##*/}` needs none.
```

## Common mistakes

- **`export` for everything.** Only for what other programs must know.
- **`sudo cd /root`.** `cd` is no program, and if it were, it would not help you.
- **`$$` in subshells for names of files.** All subshells have the same `$$`. `mktemp`.
- **`&` without `wait`.** The script ends, and the rest goes on without supervision.

## In production

- **Start scripts** of services end with `exec "$@"`. If you see a Bash above a server in the process list (`ps f`), somebody forgot it.
- **Limits:** each user may have only a certain number of processes (`ulimit -u`, or `TasksMax` in systemd). A loop with `&` and without a brake reaches it, and then the whole server says `fork: retry: Resource temporarily unavailable`.
- **Memory:** a fork of a Bash with a 500 MB variable copies only a table at first (copy on write). It is still slower. Large data do not belong in variables.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: processes](/programming/python/29-processes/) | Values can come back from a child, because the library packs and unpacks them |
| [Go: goroutines](/programming/go/20-goroutines/) | Thousands at the same time in one process, with the **same** variables. The opposite problem: nobody has a copy |
| [Rust: stack and heap](/programming/rust/07-stack-and-heap/) | Shows what the memory of a single process looks like from the inside |

## Oral questions

1. *What happens when you type `ls > x` and press Enter?* Strong answer: steps of the line, fork, open the file in the copy, exec, wait, exit code. ([Copy, then change](#copy-then-change-fork-and-exec))
2. *Why is a variable empty after `cmd | while read`?* Strong answer: subshell, copy, two solutions. ([Worked example](#worked-example))
3. *What is the difference between `source x.sh`, `./x.sh`, `. x.sh` and `exec ./x.sh`?* Strong answer: same shell, child, the same as the first, replace. ([What a child inherits](#what-a-child-inherits), [exec](#exec-no-way-back))
4. *What is a zombie, and what do you do about it?* Strong answer: ended, not collected; the parent must do it; it needs no memory. ([Zombies](#zombies-and-orphans))
5. *What does `export` do?* Strong answer: a list of texts for children, copies, only downwards, readable. ([What a child inherits](#what-a-child-inherits))

## Cheat sheet

| Task | How |
| --- | --- |
| Without a trace | `( cd dir && cmd )` |
| Loop that keeps variables | `while read ...; do ...; done < <(cmd)` |
| Code of `<( )` | `wait "$!"` directly after it |
| Only for one command | `NAME=value cmd` |
| Remove for one command | `env -u NAME cmd` |
| Become another program | `exec cmd` |
| Background and code | `cmd & p=$!; ...; wait "$p"` |
| Is it alive? | `kill -0 "$p" 2>/dev/null` |
| Tree | `pstree -p "$$"`, `ps f` |
| Environment of a process | `tr '\0' '\n' < /proc/PID/environ` |

## Primary sources

- [Bash manual: Command execution environment](https://www.gnu.org/software/bash/manual/bash.html#Command-Execution-Environment)
- `man 2 fork`, `man 2 execve`, `man 7 environ`

```next
The copy inherits all open files. That is how `>` works, and how a lock survives.
Open files have numbers: 0, 1, 2. And Tom's 9. You have used 3 and 7 yourself, a little like a magic word. Behind them is a small table with which you can build things that no beginner has ever seen.
/programming/bash/29-file-descriptors/ | File descriptors
```
