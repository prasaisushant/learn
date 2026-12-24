---
title: File descriptors
description: Open files under your own numbers, separate results from messages, swap and save channels, and connect processes with named pipes and coprocesses.
sidebar:
  label: File descriptors
  order: 29
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
"I need the result of this command in a variable," says Lena. "But I also want to see its progress on the screen. And its errors in a file. All three. At the same time."
Omar looks at the ceiling. He counts with his fingers: one, two, three. "You have ten fingers," he says, "and until now, you have used three of them."
```

```guess
? What is a file descriptor?
- A description of the content of a file
- The name of a file with its path
+ A number under which a process has something open
! Like the number of a cloakroom ticket: the process shows the number, and the system knows what hangs there. It can be a file, a pipe, a terminal, or a connection to another computer.
```

## The basics first

### Each process has a small table

A **file descriptor** (short: fd) is a number in a table that belongs to one process. You know three lines of it since the page about streams. Look at the whole table:

```bash title="table.sh"
#!/usr/bin/env bash
exec 3> three.txt
exec 4< /etc/hostname
ls -l /proc/$$/fd | awk 'NR > 1 { print $9, $10, $11 }' | grep -E '^[34] '
```

```bash
./table.sh
```

```text
3 -> /home/mira/bash/three.txt
4 -> /etc/hostname
```

(In the output of `ls -l`, column 9 is the name, then come the arrow and the target. Normally, you should not cut the output of `ls`, because names may contain spaces. Here, the names are only numbers.)

```tree
title The table of our script
terminal 0 | standard input
terminal 1 | standard output
terminal 2 | errors
file 3 | three.txt, for writing
file 4 | /etc/hostname, for reading
```

`/proc/PID/fd` shows the table of each process. (`$$` is your own number.) If a disk is "busy", or a deleted file still uses space, you find the reason here.

### `exec` with a redirection: open and close

With a command behind it, a redirection is valid for this command only. With `exec` alone, it is valid **for the rest of the script**:

| You write | Does |
| --- | --- |
| `exec 3> file` | Opens a file for writing under the number 3. (`>>` to append) |
| `exec 4< file` | Opens for reading |
| `echo x >&3` | Writes to number 3 |
| `read -r x <&4` | Reads from number 4 |
| `exec 3>&-`, `exec 4<&-` | Closes |
| `exec 5>&1` | 5 becomes a copy of 1: the same place |

```bash title="log3.sh"
#!/usr/bin/env bash
exec 3> run.log
echo "to the screen"
echo "to the log" >&3
echo "to the log, too" >&3
exec 3>&-
echo "--"
cat run.log
```

```bash
./log3.sh
```

```text
to the screen
--
to the log
to the log, too
```

The file was opened **once**. So the second line stands below the first, although there is no `>>`. With `echo ... > run.log` twice, each one would begin again with an empty file. This is also much faster in a loop.

Use the numbers 3 to 9. (Bash needs higher ones for itself.) Or let Bash choose: `exec {log}> run.log` puts a free number into the variable `log`, and you write `>&"$log"`.

:::tip[First visit?]
The table, `exec 3> file` with `>&3`, and `exec > >(tee ...)` for a log. The swapping trick is a good puzzle for a rainy day. Named pipes are for the moment in which two scripts must talk.
:::

## Why this matters

A numbered channel solves problems for which people otherwise write temporary files: a loop that reads a list while a command inside also wants to read; a function that returns a value and talks to the user; a script whose complete output goes into a log and to the screen.

And you will meet it when you search for faults. "No space left on device", although `df` shows free space after deleting the log? Some process still has the deleted file open under a number.

## Objectives

After this page you can:

- open, use, copy and close your own channels
- send result, progress and errors to three different places
- log everything that a script says, without changing its lines
- connect two processes with a named pipe
- say why the order of redirections matters, with the table in mind

## Prerequisites

- [Streams and pipes](/programming/bash/08-streams/), [Processes and subshells](/programming/bash/28-processes/)

## Mental model

```mermaid
flowchart LR
  subgraph P["Table of the process"]
    A["1"]
    B["2"]
    C["3"]
  end
  A --> T["Terminal"]
  B --> F["errors.log"]
  C --> T
```

A redirection changes **one line of the table**. `2>&1` means: "write into line 2 what stands in line 1 **now**." It copies the arrow, it does not tie the two lines together. That is the whole secret of the order.

## In depth

### Redirections as changes of the table

`cmd > file 2>&1` and `cmd 2>&1 > file`, step by step:

| | after the first | after the second |
| --- | --- | --- |
| `> file 2>&1` | 1 = file, 2 = screen | 1 = file, 2 = **file** |
| `2>&1 > file` | 1 = screen, 2 = screen | 1 = file, 2 = **screen** |

**Why not simply `> file 2> file`?** Because this opens the file twice. Each opening has its own place in the file, and both begin at the top. So the errors write over the results, and you get a mixture of both. With `2>&1`, there is one opening, and one place that both share.

And with a third line, you can **swap** two of them, as you swap two glasses with the help of an empty one:

```bash title="swap.sh"
#!/usr/bin/env bash
noisy() { echo "result"; echo "problem" >&2; }
noisy 3>&1 1>&2 2>&3 3>&- | sed 's/^/through the pipe: /'
```

```bash
./swap.sh
```

```text
result
through the pipe: problem
```

Bash works from left to right. Before the first change, 1 leads into the pipe, and 2 leads to the screen:

| Step | 1 | 2 | 3 |
| --- | --- | --- | --- |
| Before | pipe | screen | closed |
| `3>&1`: 3 becomes what 1 is | pipe | screen | **pipe** |
| `1>&2`: 1 becomes what 2 is | **screen** | screen | pipe |
| `2>&3`: 2 becomes what 3 is | screen | **pipe** | pipe |
| `3>&-`: close the empty glass | screen | pipe | **closed** |

Compare the first row with the last one: 1 and 2 have changed places. Now the **problem** went through the pipe, and the result did not. Use this if you want to filter only the errors.

### Result, progress, errors

Now Lena's problem. A function has a result for a variable, and progress for the person:

```bash title="three-ways.sh"
#!/usr/bin/env bash
set -euo pipefail
exec 3>&1                      # 3 = where the normal output goes now

count_all() {
  local i
  for i in 1 2 3; do
    echo "working on part $i ..." >&3
  done
  echo "small problem in part 2" >&2
  echo 42
}

answer=$(count_all 2> errors.log)
echo "the answer is $answer"
echo "errors: $(< errors.log)"
```

```bash
./three-ways.sh
```

```text
working on part 1 ...
working on part 2 ...
working on part 3 ...
the answer is 42
errors: small problem in part 2
```

```scene
title Inside of $( ), the 1 leads into the variable. The 3 still leads to the screen
a gear 0,0.8 "count_all" "inside of $( )"
b box 100,0 "answer" "the variable"
c terminal 100,0.9 "Screen" "saved as 3"
d file 100,1.8 "errors.log" "a file"
step Before the call, we copy the way to the screen: `exec 3>&1`. | | hi c
step In `$( )`, Bash turns the 1 around, into the variable. The 3 is not changed. | a>b "42" green | hi a,b
step Progress goes to 3, so the person sees it at once. | a>c "part 1 ..." blue | hi c
step Errors go to 2, and the caller has sent them into a file. | a>d "problem" red | hi d
```

(In simple cases, the error channel is enough for progress, as `curl` and `rsync` do it. You need the 3 only if you must separate the two.)

### Everything into a log

One line at the beginning, and every command after it is logged, also those that you did not write:

```bash title="logall.sh"
#!/usr/bin/env bash
exec 5>&1                                   # remember the screen
exec > >(while IFS= read -r line; do printf '%(%T)T %s\n' -1 "$line"; done > all.log) 2>&1
logger_pid=$!
echo "hello"
ls /none
echo "only for the screen" >&5
exec >&- 2>&-                               # close, so that the reader sees the end
wait "$logger_pid"
sed 's/^[0-9:]*/TIME/' all.log >&5
```

```bash
./logall.sh
```

```text
only for the screen
TIME hello
TIME ls: cannot access '/none': No such file or directory
```

`> >( ... )` is a `>` followed by a process substitution: the output goes into another process, which can add the time, filter or multiply it. For "screen **and** file": `exec > >(tee -a all.log) 2>&1`.

The trap: this other process runs on its own. When your script ends, it may still be writing. Then the last lines come late, after your prompt, or get lost. So close the channels and `wait` for it, as in the last lines. If you only need a file, `exec >> all.log 2>&1` is simpler and has no such problem.

### Save and restore

```bash title="quiet.sh"
#!/usr/bin/env bash
exec 6>&1 1> /dev/null       # save the 1, then send it to nowhere
echo "nobody sees this"
exec 1>&6 6>&-               # bring it back, close the copy
echo "back again"
{ echo "the short way"; } > /dev/null
echo "end"
```

```bash
./quiet.sh
```

```text
back again
end
```

For a few lines, a block `{ ...; } > file` is better. Bash restores the table by itself after it.

### Read from two files, or a file and a person

You have seen this on the page about reading data. Now you see why it works:

```bash title="ask.sh"
#!/usr/bin/env bash
while read -r host <&3; do
  read -r -p "restart $host? " answer
  echo "$host: $answer"
done 3< hosts.txt
```

```bash
printf 'web1\nweb2\n' > hosts.txt
printf 'yes\nno\n' | ./ask.sh
```

```text
web1: yes
web2: no
```

The list comes through 3, the answers through 0. If both came through 0, `read` would take a host as an answer. (`read -p` prints its question only if a person sits at a terminal. Here, the answers come from a pipe, so it is silent.)

### Reading and writing with one number

`exec 3<> file` opens for both. But there is only **one** position in the file, as there is only one finger in a book:

```bash title="finger.sh"
#!/usr/bin/env bash
exec 3<> book.txt
echo "first line" >&3
read -r x <&3 || echo "nothing to read: the finger is behind the line"
exec 3>&-
exec 3< book.txt; read -r x <&3; echo "after opening again: $x"
```

```bash
./finger.sh
```

```text
nothing to read: the finger is behind the line
after opening again: first line
```

For files, `<>` is rarely useful. For pipes and network connections, it is.

### Named pipes: two scripts, one tube

In the café, the kitchen has a tube in the wall. At the counter, somebody puts a slip in, and in the kitchen, somebody takes it out. The two never meet, they only know the tube.

A **named pipe** (FIFO) is a pipe with a name in a directory. One script writes, another one reads, and no data ever touch the disk:

```bash title="fifo.sh"
#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkfifo "$tmp/tube"

worker() {
  local job
  while read -r job; do echo "worker does: $job"; done < "$tmp/tube"
  echo "worker: nobody is writing any more, going home"
}
worker &

exec 3> "$tmp/tube"
echo "coffee for table 4" >&3
echo "clean the grinder" >&3
exec 3>&-
wait
```

```bash
./fifo.sh
```

```text
worker does: coffee for table 4
worker does: clean the grinder
worker: nobody is writing any more, going home
```

```scene
title fifo.sh: the tube, and the two at its ends
w person 0,0.6 "the script" "writes"
t pipe 50,0.6 "tube" "a name in a directory"
k gear 100,0.6 "worker" "reads"
step The worker wants to open the tube for reading. Nobody is at the other end, so it **waits**. | k>t "open" orange | hi k
step The script opens the tube for writing. Now both sides are there, and both may go on. | w>t "open" green | hi w,k
step The slips go through, one after the other, in the same order. | w>t "coffee" blue ; t>k "coffee" blue | hi t
step The script closes its end. It was the last writer, so the worker sees the end of the input, and goes home. | w>t "close" red ; t>k "the end" red | hi k
```

- Opening **waits** until both sides are there. A writer without a reader hangs, and this is the most frequent surprise.
- The reader gets the end of the input when the **last** writer closes. So we open the pipe once with `exec 3>`, and not anew for each `echo`.

The same rule explains a script that seems to hang in `$( )`. The brackets are a pipe, too, and they read until the last writer closes. A program in the background inherits the writing end:

```bash title="hang.sh"
#!/usr/bin/env bash
start_wrong() { sleep 2 & echo "started"; }
start_right() { sleep 2 > /dev/null 2>&1 & echo "started"; }

SECONDS=0; text=$(start_wrong); echo "wrong: $text after $SECONDS seconds"
SECONDS=0; text=$(start_right); echo "right: $text after $SECONDS seconds"
```

```bash
./hang.sh
```

```text
wrong: started after 2 seconds
right: started after 0 seconds
```

`sleep` never writes anything. But it holds the output open, so the brackets wait for it. If you start a server in a function that is called with `$( )`, send its output somewhere else.

One more fact about all pipes, with a name or without: a pipe holds about 64 KB. If the reader is slow, the writer waits. This is a brake that costs nothing.

### Coprocesses: a conversation

`coproc` starts a program in the background, with two pipes to it, one for each direction:

```bash title="talk.sh"
#!/usr/bin/env bash
coproc CALC { bc; }
ask() {
  echo "scale=2; $1" >&"${CALC[1]}"
  read -r answer <&"${CALC[0]}"
}
ask "10 / 4";  echo "10 / 4 = $answer"
ask "2.5 * 3"; echo "2.5 * 3 = $answer"
```

```bash
./talk.sh
```

```text
10 / 4 = 2.50
2.5 * 3 = 7.5
```

`${CALC[1]}` is the number to write to, `${CALC[0]}` the one to read from. `bc` starts only once, and answers as often as you like. It works only with programs that answer at once and do not collect their output first. Otherwise, both wait for each other forever (a **deadlock**).

Some programs answer only at the end of their input, for example `sort`. For them, close your writing end, then read. But there is a trap: as soon as the program has ended, Bash also closes **your** reading end, sometimes before you have read. So make a copy of the reading end first:

```bash title="sorted.sh"
#!/usr/bin/env bash
coproc S { sort; }
exec {in}<&"${S[0]}"            # our own copy, Bash does not touch it
printf 'tea\ncake\n' >&"${S[1]}"
exec {S[1]}>&-                  # the end of the input: now sort can answer
sleep 0.2                       # sort has ended, and the copy is still open
cat <&"$in"
```

```bash
./sorted.sh
```

```text
cake
tea
```

This is a rare tool. If the conversation becomes longer than this, take Python.

### A connection to another computer

Bash can open a network connection as a file, without any other program:

```bash title="port.sh"
#!/usr/bin/env bash
# port.sh HOST PORT: is something listening?
if timeout 2 bash -c 'exec 3<> "/dev/tcp/$1/$2"' _ "$1" "$2" 2>/dev/null; then
  echo "$1:$2 is open"
else
  echo "$1:$2 is closed"
  exit 1
fi
```

```bash
python3 -m http.server 8095 --bind 127.0.0.1 > /dev/null 2>&1 & sleep 1
./port.sh 127.0.0.1 8095; ./port.sh 127.0.0.1 1
kill $!
```

```text
127.0.0.1:8095 is open
127.0.0.1:1 is closed
```

(`python3 -m http.server 8095` is a small web server that comes with Python. It is here only so that something listens on port 8095. `--bind 127.0.0.1` lets only this computer in.)

`/dev/tcp/...` does not exist on the disk. Bash knows the name and opens a connection instead. In small containers without `curl` and `nc`, this has saved many people. It exists only in Bash, not in `sh`.

### Who has this file open?

Three questions from real life, and one answer:

```bash title="deleted.sh"
#!/usr/bin/env bash
exec 3> big.log
echo "still here" >&3
rm big.log
ls -l /proc/$$/fd | awk '{ print $9, $10, $11, $12 }' | grep '^3 ' | sed 's#/home.*/#.../#'
cat /proc/$$/fd/3
```

```bash
./deleted.sh
```

```text
3 -> .../big.log (deleted)
still here
```

1. **"I deleted the log, but the disk is still full."** The name is gone, but a process has the file open. The space becomes free when it closes it. `lsof +L1` shows all such files.
2. **"I deleted the wrong file, and the program is still running."** Copy it back out of `/proc/PID/fd/NUMBER`, before the program ends.
3. **"The lock is held, but by whom?"** `fuser -v file` or `lsof file`.

## Worked example

**Problem:** a function `step "text" command ...` for an installation script. The screen shows only `text ... ok` or `text ... FAILED`. The whole output of the commands goes into a log. If something fails, the last lines of the log appear on the screen.

1. **Three targets:** screen for people, log for details, and the exit code for the script.
2. **Save the screen as 3**, open the log as 4. Then each command only needs `>&4 2>&1`.

   ```bash title="install.sh"
   #!/usr/bin/env bash
   set -uo pipefail
   exec 3>&1 4> install.log

   step() {
     local text=$1 before code
     shift
     printf '%s ... ' "$text" >&3
     before=$(wc -l < install.log)
     echo "### $text: ${*@Q}" >&4
     "$@" >&4 2>&1 < /dev/null
     code=$?
     if (( code == 0 )); then
       echo "ok" >&3
     else
       echo "FAILED (code $code)" >&3
       tail -n "+$(( before + 2 ))" install.log | tail -n 5 | sed 's/^/    /' >&3
     fi
     return "$code"
   }

   step "create directory" mkdir -p app &&
     step "copy the program" cp /bin/true app/ &&
     step "read the settings" ls /etc/cup.conf &&
     step "start" ./app/true
   echo "result: $?" >&3
   ```

3. **Try it:**

   ```bash
   ./install.sh
   echo "--"; cat install.log
   ```

   ```text
   create directory ... ok
   copy the program ... ok
   read the settings ... FAILED (code 2)
       ls: cannot access '/etc/cup.conf': No such file or directory
   result: 2
   --
   ### create directory: 'mkdir' '-p' 'app'
   ### copy the program: 'cp' '/bin/true' 'app/'
   ### read the settings: 'ls' '/etc/cup.conf'
   ls: cannot access '/etc/cup.conf': No such file or directory
   ```

4. **Why `>&4 2>&1` in this order?** First 1 goes to the log, then 2 becomes a copy of it.
5. **Why `< /dev/null`?** A command that asks a question would wait forever, and nobody would see the question, because it is in the log.
6. **Why `before + 2`?** We want to show only what **this** command has said. `before` is the number of lines that the log had already, for example 4. Line 5 is our own title with `###`. So the output of the command begins in line 6, and this is `before + 2`. `tail -n +6` prints everything from line 6 on.

## Demo lab

Files are in
[`labs/programming/bash/29-file-descriptors`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/29-file-descriptors), on your computer `/labs/29-file-descriptors` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/split.sh OUTFILE ERRFILE COMMAND...`:

1. The standard output of the command goes to your standard output **and** into OUTFILE.
2. The errors go to your error channel **and** into ERRFILE.
3. Both stay separate. Nothing of one may appear in the other.
4. The exit code is that of the command.
5. When `split.sh` ends, both files are complete. (This is the difficult one.)
6. The command can read from the standard input.
7. Files are written new each time. Wrong usage: code 2.
8. Check it: `bash /labs/29-file-descriptors/check.sh ~/bash/split.sh`. Expected: `7 of 7 correct`.

This is the hardest lab of the course. Do not begin with everything at once. Three steps lead to it: two smaller scripts, each of which works by itself, and a table. Open them one after the other, and try to write the next one before you look.

<details>
<summary>First step: only the results</summary>

Forget the errors. The results go to the screen and into a file, and the exit code is that of the command. You know everything for this from the page about streams:

```bash title="split1.sh"
#!/usr/bin/env bash
out=$1; shift
"$@" | tee -- "$out"
exit "${PIPESTATUS[0]}"
```

```bash
./split1.sh o.txt bash -c 'echo good; echo bad >&2; exit 3' 2>/dev/null; echo "code $?"; cat o.txt
```

```text
good
code 3
good
```

</details>

<details>
<summary>Second step: only the errors</summary>

A pipe takes only number 1. So how do the errors get into it? Turn the two: the errors go to 1, into the pipe. And the results must go past the pipe. For this, we save the real output **before** the pipe, under the number 3:

```bash title="split2.sh"
#!/usr/bin/env bash
err=$1; shift
exec 3>&1                             # 3 is now the real output
"$@" 2>&1 >&3 | tee -- "$err" >&2     # errors into the pipe, results to 3
exit "${PIPESTATUS[0]}"
```

```bash
./split2.sh e.txt bash -c 'echo good; echo bad >&2; exit 3' 2>/dev/null; echo "code $?"; cat e.txt
```

```text
good
code 3
bad
```

Read `2>&1 >&3` from left to right. First, 2 becomes what 1 is now: the pipe. Then 1 becomes the real output.

</details>

<details>
<summary>Third step: how do both fit together?</summary>

We need two pipes, one for each stream. Put the first pipe into curly brackets, and the second pipe behind the brackets. The errors must get **past** the inner pipe into the outer one. For this, they need a number of their own, 4.

| Who | 1 leads to | 2 leads to | 3 is | 4 is |
| --- | --- | --- | --- | --- |
| The script, after `exec 3>&1` | the real output | the real errors | the real output | |
| The block `{ ... } 4>&1`, in front of the outer pipe | the outer pipe | the real errors | the real output | the outer pipe |
| The command in the block, with `2>&4` | the inner pipe | the outer pipe | closed | closed |
| The inner `tee "$out" >&3` | the real output | the real errors | closed | closed |
| The outer `tee "$err" >&2` | the real errors | the real errors | closed | |

Now try to write the line from this table.

</details>

<details>
<summary>Solution</summary>

```bash title="split.sh"
#!/usr/bin/env bash
set -u
(( $# >= 3 )) || { echo "usage: split.sh OUTFILE ERRFILE COMMAND..." >&2; exit 2; }
out=$1 err=$2
shift 2

exec 3>&1
{
  { "$@" 2>&4 4>&- 3>&- | tee -- "$out" >&3 3>&- 4>&-
    exit "${PIPESTATUS[0]}"
  } 4>&1 | tee -- "$err" >&2 3>&-
  exit "${PIPESTATUS[0]}"
}
```

Here is the way of the two streams:

```scene
title One command, two streams, four targets
c gear 0,1.1 "command" "writes to 1 and 2"
t eye 45,0.2 "tee OUTFILE" "first pipe"
u eye 45,2 "tee ERRFILE" "second pipe"
f file 100,0 "OUTFILE" "results"
s terminal 100,1.1 "your outputs" "1 and 2"
g file 100,2.2 "ERRFILE" "errors"
step The results go through the first pipe to the first `tee`. | c>t "1" green | hi c,t
step It writes them into the file, and also to the real output, which we have saved as number 3. | t>f "copy" green ; t>s "3" green | hi t,f,s
step The errors take number 4, past the first pipe, into the second one. | c>u "2, by way of 4" orange | hi c,u
step The second `tee` writes them into its file, and to the real error channel. | u>g "copy" orange ; u>s "2" orange | hi u,g,s
```

Read the lines from the inside:

- The outermost brackets, with their own `exit`, have nothing to do with the streams. They are the last block from the [page about structure](/programming/bash/24-structure-and-style/): Bash reads everything before it starts. The block from the table is the inner one.

- The command writes its results into the first pipe, to `tee "$out"`. This one writes to 3, the real output.
- Its errors go to 4. Outside of the inner brackets, 4 is a copy of the 1 of this block, and this leads into the second pipe, to `tee "$err"`, which writes to the real error channel.
- `PIPESTATUS[0]` is the code of the first part of a pipe. It is handed on twice.
- `exit` in the inner brackets does not end the script. The brackets are one side of a pipe, and each side of a pipe is a subshell. So `exit` ends only this copy, and its code becomes the `PIPESTATUS[0]` of the outer pipe.
- A pipeline ends only when **all** its parts have ended. So both `tee` are done, and the files are complete. With `> >(tee ...)`, one would have to wait for them separately.
- The `3>&-` and `4>&-` close the numbers for programs that do not need them.

</details>

## Exercises

**Recall**

1. What is the difference between `cmd > f` and `exec > f`?
2. What does `exec 3>&-` do?
3. Why does `2>&1` before `> file` not send the errors into the file?

**Apply**

4. Open a file once, and write the numbers 1 to 1000 into it with a loop. How many times was the file opened?
5. Let a function ask a question on the terminal, although its input and output are redirected.
6. Send only the errors of a command to `grep -v warning`, and leave the results alone.

**Troubleshoot**

7. A script hangs at `echo start > tube`. Why?
8. After `rm` of a log with 20 GB, `df` shows no change. What now, without a restart of the server?
9. A script opens a file in each round with `exec {fd}< "$f"`. After about 1000 rounds: `Too many open files`. What is missing?

**Design**

10. When do you use a file, a pipe, a named pipe?
11. A program writes progress and results both to the standard output. What do you tell the author?
12. Should each script log to a file by itself?

<details>
<summary>Solutions</summary>

1. The first is valid for one command, the second for the rest of the script.
2. It closes number 3.
3. `2>&1` copies where 1 leads **at this moment**, which is the screen. The later change of 1 does not touch 2.
4. ```bash
   { for (( i = 1; i <= 1000; i++ )); do echo "$i"; done; } > numbers.txt
   wc -l < numbers.txt
   ```

   ```text
   1000
   ```

   Once.
5. `/dev/tty` is always the terminal: `read -r -p "Really? " answer < /dev/tty 2> /dev/tty`.
6. `cmd 2> >(grep -v warning >&2)`, or with swapping: `{ cmd 2>&1 >&3 3>&- | grep -v warning >&2; } 3>&1`.
7. A named pipe waits until somebody opens it for reading.
8. Find the process (`lsof +L1`), and let it open its log again: often `systemctl reload` or the signal USR1 or HUP. In an emergency, empty the file through the process: `: > /proc/PID/fd/NUMBER`.
9. `exec {fd}<&-` at the end of the round. The limit is shown by `ulimit -n`.
10. A pipe, if one program follows the other. A file, if the data are needed twice, must survive, or if you want to look at them. A named pipe, if two programs that were not started together must be connected. And a socket or a queue, if they are on two computers.
11. Results to 1, everything for people to 2. Otherwise nobody can use the program in a pipe.
12. Mostly no. Let it write to 1 and 2, and let the one who starts it decide: systemd, `cron`, a container, a person. A log file is one more thing that must be rotated and can fill the disk.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` should print a total for a caller, show messages on the screen, and log errors. To try it, make two files, and also name one that does not exist: `seq 3 > a.txt; seq 2 > b.txt; ./broken.sh a.txt none.txt b.txt; cat work.log`.

```bash title="broken.sh"
#!/usr/bin/env bash
exec 2>&1 > work.log
total() {
  for f in "$@"; do
    echo "reading $f"
    n=$(wc -l < "$f")
    sum=$((sum + n))
  done
  echo $sum
}
result=$(total "$@")
echo "Total: $result"
```

**What Lena reports:** "On the screen: nothing. But errors appear on the screen, not in the log. And in the log, there is this:"

```text
Total: reading a.txt
reading none.txt
reading b.txt
5
```

<details>
<summary>Solution</summary>

1. `2>&1 > work.log`: the wrong order. Errors go to the screen, and everything else into the log. Only `2> work.log` was wanted.
2. In `$( )`, all outputs of the function belong to the result. Messages for people need another channel.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
exec 3>&1 2> work.log
total() {
  local f n sum=0
  for f in "$@"; do
    echo "reading $f" >&3
    n=$(wc -l < "$f") || continue
    sum=$(( sum + n ))
  done
  echo "$sum"
}
result=$(total "$@")
echo "Total: $result"
```

```bash
seq 3 > a.txt; seq 2 > b.txt
./fixed.sh a.txt none.txt b.txt; echo "--"; cat work.log
```

```text
reading a.txt
reading none.txt
reading b.txt
Total: 5
--
./fixed.sh: line 8: none.txt: No such file or directory
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `exec 3> log` do?
- It runs the program `3`
+ It opens `log` under the number 3 for the rest of the script
- It writes 3 into `log`
! Then `echo x >&3` writes into it.

? Type the redirection that closes number 3.
= 3>&-
= 3<&-
= exec 3>&-
= exec 3<&-
! Both directions are the same for closing.

? `cmd 2>&1 > f`. Where do the errors go?
+ To the screen
- Into `f`
- Nowhere
! 2 was copied before 1 was changed.

? Where do you see the open files of process 77?
- `/etc/77`
+ `/proc/77/fd`
- `/dev/77`
! Or with `lsof -p 77`.

? A function in `$( )` should show progress. Where to?
- Standard output
+ A saved channel, or the error channel
- `/dev/null`
! The standard output is the result.

? `echo a > f` twice, or `exec 3> f` and twice `echo a >&3`. What is the difference in `f`?
- None
+ One line in the first case, two lines in the second
- Two lines in the first case, one line in the second
! Each `>` begins with an empty file.

? What happens if you open a named pipe for writing and nobody reads?
- An error
- The data are stored on the disk
+ It waits
! Opening is a meeting: both sides must come.

? A deleted file still uses space. Why?
+ A process has it open
- The disk is slow
- It is in the trash
! The content goes when the last name and the last number are gone.

? What does `exec > >(tee log)` need at the end of a script?
- Nothing
+ Closing the channel and waiting for `tee`
- A `sync`
! Otherwise, the last lines may be missing.

? Which numbers do you use for your own channels?
- 0 to 2
+ 3 to 9
- 100 and more
! 0 to 2 have their meaning, high ones belong to Bash.
```

## Common mistakes

- **`exec > log` in the terminal.** Then you see nothing any more. `exec > /dev/tty` brings it back.
- **A space:** `echo x > &3` is a syntax error, `echo x 3> f` opens number 3 and writes to 1.
- **`>&3` without opening it before:** `3: Bad file descriptor`.
- **Leaving locks and pipes open for children.** A server that inherits number 9 holds the lock forever. `9>&-`.

## In production

- **Containers** log to 1 and 2, and nothing else. The platform collects them. Some images link their log file to `/dev/stdout` for this reason.
- **`logrotate`** renames the file, but the program goes on writing into the renamed one, because it has the number and not the name. This is why it must be told to open it again.
- **systemd** can open a socket before a service starts, and hands it over as number 3 (`LISTEN_FDS`). Now you know why it is just this number.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: files](/programming/go/28-files-and-json/) | An open file is a value, `f.Fd()` shows the number, and `defer f.Close()` closes it |
| [Python: files](/programming/python/09-files-and-paths/) | `with open(...)` closes the number at the end of the block |

## Oral questions

1. *What is a file descriptor?* Strong answer: table per process, numbers, what can stand behind them, inherited. ([The table](#each-process-has-a-small-table))
2. *Explain `2>&1`, and why the order matters.* Strong answer: copy of the arrow at this moment. ([Changes of the table](#redirections-as-changes-of-the-table))
3. *A function must return a value and show progress. How?* Strong answer: `exec 3>&1` before, or the error channel. ([Result, progress, errors](#result-progress-errors))
4. *The disk is full, although the log was deleted.* Strong answer: open file, `lsof +L1`, reopen or empty through `/proc`. ([Who has this file open?](#who-has-this-file-open))
5. *What is a named pipe good for?* Strong answer: two independent processes, no disk, waiting at both ends. ([Named pipes](#named-pipes-two-scripts-one-tube))

## Cheat sheet

| Task | How |
| --- | --- |
| Open, write, close | `exec 3> f`, `echo x >&3`, `exec 3>&-` |
| Free number | `exec {log}>> f`, `>&"$log"`, `exec {log}>&-` |
| Remember the screen | `exec 3>&1` |
| Swap 1 and 2 | `3>&1 1>&2 2>&3 3>&-` |
| Everything into a file | `exec >> all.log 2>&1` |
| Screen and file | `exec > >(tee -a all.log) 2>&1` |
| Errors through a filter | `cmd 2> >(grep -v x >&2)` |
| Always the terminal | `/dev/tty` |
| Named pipe | `mkfifo tube` |
| Is the port open? | `: < /dev/tcp/host/port` |
| Open files of a process | `ls -l /proc/PID/fd` |

## Primary sources

- [Bash manual: Redirections](https://www.gnu.org/software/bash/manual/bash.html#Redirections) and [Coprocesses](https://www.gnu.org/software/bash/manual/bash.html#Coprocesses)
- `man 7 fifo`, `man 7 pipe`, `man 5 proc`

```next
Ten fingers, and each one can hold something. Now your hands are free for more than one thing at a time.
Four branches send their files, each one needs a minute. One after the other, that is four minutes. "Why one after the other?" asks Mira. "I have four baristas, too."
/programming/bash/30-parallel/ | Many things at once
```
