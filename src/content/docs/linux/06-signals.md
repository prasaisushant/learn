---
title: Signals
description: How signals stop, reload and interrupt programs, and why some services lose data when they restart.
sidebar:
  order: 6
---

*Tested on Ubuntu 26.04.1 LTS, Bash 5.3.9, systemd 259. Signal numbers are for x86-64.*

```story
Every evening at closing time, one order is missing.
Always the last one. Mira has begun to suspect the guests. You look into Tom's script for the evening. There stands: `pkill -9 cashdesk`.
"What does the 9 mean?" asks Lena. It means: no goodbye. The program was just about to write down the last order. You delete three characters. Since then, no order has been missing.
```

```guess
? What does the command `kill` do?
- It ends a program
+ It sends a message
- It deletes a program from the disk
! `kill` knows more than 60 different messages. A program can react to nearly all of them in its own way: many services take one as "read your settings again", and another one means "take a break". Only if the program has no answer of its own do most of them end it. The name is one of the great misunderstandings of Linux.
```

## The basics first

Imagine a colleague with headphones. You cannot talk to them. But you can tap them on the shoulder. A signal is such a tap. It carries only a number, and the colleague knows what each number means.

You need only four of them for the start:

```cards
letter | TERM, 15 | "Please finish." The program may clean up first. `kill` sends this one if you say nothing else
no | KILL, 9 | "Out, now." The program does not even hear it. The kernel removes it
terminal | INT, 2 | You press **Ctrl+C**
gear | HUP, 1 | "Your terminal is gone." Many services take it as "read your settings again"
```

This is the difference between the first two, and the reason for the missing order:

```scene
title TERM asks. KILL does not ask
a person 0,0.7 "You" "kill"
k shield 38,0.7 "Kernel"
p gear 75,0.7 "Cash desk"
f file 100,0.7 "orders"
step `kill PID` sends TERM. The kernel taps the program on the shoulder. | a>k>p "TERM" blue | hi p
step The program has prepared for this. It writes down the last order. | p>f "save" green | hi p,f
step Then it ends by itself. Nothing is lost. | | hi f
step `kill -9 PID` never reaches the program. The kernel simply removes it, in the middle of a word. | a>k "KILL" red | hi k
```

So the right order is: ask, wait some seconds, and only then use force.

:::tip[First visit?]
Read [What a signal is](#what-a-signal-is-in-plain-words), [Send signals](#send-signals) and [Exit codes](#exit-codes-who-ended-the-program). The rest is for the day when a program does not listen.
:::

## Why this matters

Every deployment of an order service loses a few orders. The code has a handler
that saves pending work on shutdown, and it passes its tests. In production a
small shell script starts the program. The shell receives the stop signal, the
program never does, and it is killed a moment later.

## Objectives

After this page you can:

- give the number and default action of the common signals from memory
- explain which signals cannot be caught, and why
- write a clean shutdown handler
- read a process's signal masks in `/proc`
- explain exactly what happens during `systemctl stop` and a Kubernetes pod stop
- diagnose a service that ignores or never receives its stop signal

## Prerequisites

- [Processes](/linux/05-processes/)

## Mental model

A signal is a small numbered message from the kernel or another process. It
carries almost no data. The receiver does one of three things with it.

```mermaid
flowchart LR
  A[kill, Ctrl+C, kernel] --> P{Pending for the process}
  P -->|blocked| W[Waits until unblocked]
  P -->|handler installed| H[Handler runs]
  P -->|ignored| N[Nothing happens]
  P -->|no choice made| D[Default action]
  A -->|SIGKILL, SIGSTOP| K[The kernel acts.<br/>The program has no say]
```

## In depth

### What a signal is, in plain words

Remember the colleague with the headphones and the tap on the shoulder. The tap says only "stop, please" or "look at your list again". It carries no text. What happens next depends on the colleague.

A signal is this tap. It is a **number** that the kernel gives to a process. It has no message with it, only its number.

Try it. The first command starts a program that does nothing for 100 seconds, in the background. The second one taps it:

```console
$ sleep 100 &
[1] 2887
$ kill 2887
$ wait 2887; echo $?
143
```

What happened:

1. `sleep 100 &` started a process with the number (PID) 2887.
2. `kill 2887` asked the kernel to send a signal to it. Without a name, `kill` sends number 15, `SIGTERM`: "please end".
3. `sleep` has no special reaction to it, so the kernel did the default thing and ended it.
4. `wait` collected the result. 143 is 128 + 15: "ended by signal 15".

So the name of the command is misleading. **`kill` does not kill. It sends a signal**, and most signals can be answered in
different ways.

### Who sends signals?

| Sender | Example |
| --- | --- |
| You, with a command | `kill`, `pkill`, `systemctl stop` |
| You, with a key | Ctrl+C. The terminal driver in the kernel sends the signal |
| The kernel, because the program did something wrong | It used memory that is not its own: `SIGSEGV` |
| The kernel, because something happened | A child ended: `SIGCHLD`. The terminal was closed: `SIGHUP` |
| The program itself | `abort()` in a C program sends `SIGABRT`. A timer sends `SIGALRM` |

A normal user can send signals only to their own processes. Root can send them to all:

```console
$ kill -9 1
bash: kill: (1) - Operation not permitted
```

### What can the receiver do?

```boxes
title Three answers to a tap on the shoulder
row
seg Default | the kernel does the usual thing, mostly: end | gray
seg Ignore | "I did not notice anything" | orange
seg Handle | run my own piece of code | green
row But not for these two
seg KILL, STOP | no choice. The kernel does it alone | red
```

For each signal, a process has one of these settings:

| Setting | In plain words | How a program chooses it |
| --- | --- | --- |
| Default | "Do what is normal for this signal." | It does nothing special |
| Ignore | "I don't want to know." | `trap '' TERM` in Bash, `SIG_IGN` in C |
| Handler | "Wake me up, I have a plan for this." | `trap 'command' TERM` in Bash, `signal.signal()` in Python |

The default action is one of five things: **end**, **end with a core dump** (a copy of the memory, for a debugger),
**stop** (pause), **continue**, or **nothing**.

Two signals allow no choice: `SIGKILL` (9) and `SIGSTOP` (19). The kernel does them itself, and the program never sees them. The
reason is simple. Without them, a broken or hostile program could refuse to be stopped.

### All signals

`kill -l` prints the list. `kill -l NUMBER` translates a number, also an exit code:

```console
$ kill -l 15
TERM
$ kill -l TERM
15
$ kill -l 143
TERM
```

**The ones that you use or see often.** Learn these by heart:

| Number | Name | Default | When you meet it |
| --- | --- | --- | --- |
| 1 | `SIGHUP` | End | The terminal was closed ("hang up"). Many services use it for "read your configuration again" |
| 2 | `SIGINT` | End | Ctrl+C |
| 3 | `SIGQUIT` | End, core dump | Ctrl+\\. A Java program prints all its threads instead |
| 9 | `SIGKILL` | End | Cannot be refused. The last resort, and what the out-of-memory killer uses |
| 10, 12 | `SIGUSR1`, `SIGUSR2` | End | Free for each program. `dd` prints its progress on `SIGUSR1`. nginx opens its logs again |
| 13 | `SIGPIPE` | End | The program wrote into a pipe that nobody reads any more |
| 15 | `SIGTERM` | End | "Please end." The normal way to stop a program |
| 17 | `SIGCHLD` | Nothing | A child ended, stopped or continued |
| 18 | `SIGCONT` | Continue | Continues a paused process. `fg` and `bg` send it |
| 19 | `SIGSTOP` | Stop | Pauses a process. Cannot be refused |
| 20 | `SIGTSTP` | Stop | Ctrl+Z. The polite form of 19, a program may handle it |

**The kernel says: this program is broken.** All of them end the program with a core dump:

| Number | Name | The program |
| --- | --- | --- |
| 4 | `SIGILL` | Ran an instruction that this CPU does not know. Often it was built for a newer CPU |
| 5 | `SIGTRAP` | Reached a stop point of a debugger |
| 6 | `SIGABRT` | Ended itself, because it found an error ("assertion failed"). systemd also sends it when a watchdog gets no sign of life |
| 7 | `SIGBUS` | Read a memory address that has nothing behind it, for example in a mapped file that became shorter |
| 8 | `SIGFPE` | Divided a whole number by zero |
| 11 | `SIGSEGV` | Used memory that does not belong to it ("segmentation fault") |
| 31 | `SIGSYS` | Used a system call that its sandbox (seccomp) forbids |

**Less common, but you will see them in lists:**

| Number | Name | Default | Meaning |
| --- | --- | --- | --- |
| 14 | `SIGALRM` | End | A timer that the program set itself |
| 21, 22 | `SIGTTIN`, `SIGTTOU` | Stop | A background job tried to read from, or write to, the terminal |
| 23 | `SIGURG` | Nothing | Urgent data on a network connection |
| 24 | `SIGXCPU` | End, core dump | Used more CPU time than `ulimit -t` allows |
| 25 | `SIGXFSZ` | End, core dump | Wrote a file larger than `ulimit -f` allows |
| 26, 27 | `SIGVTALRM`, `SIGPROF` | End | Timers for measuring programs |
| 28 | `SIGWINCH` | Nothing | The window has a new size. `vim` then draws itself again |
| 29 | `SIGIO` | End | Data is ready on a file |
| 30 | `SIGPWR` | End | Power failure |
| 16 | `SIGSTKFLT` | End | Not used any more |
| 34 to 64 | `SIGRTMIN` to `SIGRTMAX` | End | Real-time signals, free for programs. See below |

The numbers are for x86 and ARM. A few differ on other machines, so scripts should use names.

**Threads of a Java program.** `jstack PID` prints what each thread is doing. `kill -3 PID` does the same, but the list appears in the output of the Java program itself (for a service, in the journal). `nid=` is the number of the thread, the same one that `top -H -p PID` shows. New versions of Java print it as a normal number, `nid=8123`. Old ones (before 18, for example 8 and 11) print it in hexadecimal, `nid=0x1fbb`. For those, `printf '%x\n' 8123` translates: `1fbb`.

**A signal can mean something special for one program.** For nginx: `HUP` reads the configuration again, `USR1` opens the logs again, `QUIT` stops after the running requests are finished, and `TERM` stops at once.

**`free(): invalid pointer` or `double free or corruption`,** and then SIGABRT: the C library has seen that the program has damaged its own memory. The mistake was often made much earlier, in another place. Tools such as `valgrind` or AddressSanitizer find it.

### Send signals

| Command | Sends |
| --- | --- |
| `kill PID` | 15 to one process |
| `kill -HUP PID`, `kill -s HUP PID`, `kill -1 PID` | 1. Three ways to write the same |
| `kill -9 PID` | 9 |
| `kill -0 PID` | Nothing. It only checks if the process exists and if you may signal it |
| `kill %1` | 15 to job number 1 of this shell |
| `kill -- -2956` | 15 to the whole process **group** 2956 |
| `pkill NAME` | 15 to all processes with this text in the name |
| `pkill -f 'worker.py --queue a'` | The same, but searches the full command line |
| `pkill -u mia` | To all processes of a user |
| `killall NAME` | To all processes with exactly this name |
| `sudo systemctl kill -s HUP NAME` | To all processes of a service |

`pkill` can hit more than you want. `pkill -f test` also finds an editor with `test.txt`. So look first, with the same options:

```bash
pgrep -af worker.py      # shows number and command line of each match
pkill -f worker.py       # the same selection, now with a signal
```

**`timeout`** starts a command and sends `SIGTERM` when it takes too long:

```console
$ timeout 1 sleep 5; echo $?
124
```

124 means that the time was over. If the command may ignore `SIGTERM`, add `-k`: `timeout -k 5 60 COMMAND` waits 60 seconds, sends
`SIGTERM`, waits 5 more seconds, and sends `SIGKILL`.

**The right order to stop a program:**

1. `kill PID`, and wait some seconds. The program can finish its work, close files and remove its lock.
2. Still there? Look why: `ps -o pid,stat,wchan:30,cmd -p PID`. State `D` means that it waits for a disk, and `T` that it is paused.
3. Only then `kill -9 PID`. It gets no chance to clean up. Half-written files, lock files and temporary files may stay.

**Never type `kill -9 -1` to try it.** `-1` in the place of the PID means "all processes that I may reach". As a normal user, you end your whole login. As root, you end nearly the whole system.

### Exit codes: who ended the program?

```guess
? A program ended with the number 137. Nobody typed anything. Who did it?
- The program itself
- A user with the number 137
+ Probably the kernel, because the memory was full
! 137 is 128 + 9, so signal 9. If nobody typed `kill -9`, the first suspect is the kernel itself. When the memory runs out, it chooses one process and ends it. You will meet this moment again on the page [Control groups and memory](/linux/15-cgroups/).
```

When a signal ends a program, the shell shows **128 + the number**:

| Code | Calculation | Meaning |
| --- | --- | --- |
| 129 | 128 + 1 | Terminal closed |
| 130 | 128 + 2 | Ctrl+C |
| 134 | 128 + 6 | The program stopped itself because of an error |
| 137 | 128 + 9 | `kill -9`, a timeout, or the out-of-memory killer |
| 139 | 128 + 11 | Crash |
| 141 | 128 + 13 | Broken pipe. Normally harmless |
| 143 | 128 + 15 | Normal stop |
| 148 | 128 + 20 | Not ended, but paused with Ctrl+Z |

**141 in practice:** in `yes | head -1`, `head` prints one line and closes the pipe. The next write of `yes` gets `SIGPIPE`. Nothing
is wrong:

```console
$ yes | head -1; echo "${PIPESTATUS[@]}"
y
141 0
```

`PIPESTATUS` holds the exit code of each part of the pipeline. With `set -o pipefail`, such a line makes a script fail,
and this surprises many people. Two ways out: let the first program stop by itself (`head -1 FILE` in place of `cat FILE | head -1`), or accept 141 as good: `yes | head -1 || [ $? -eq 141 ]`.

A program that **handles** `SIGTERM` and then ends itself normally has code 0, not 143. So 0 after a stop is a good sign.

### Pending and blocked: signals that wait

```scene
title A paused program has a full mailbox
y person 0,0.6 "You"
m letter 50,0.6 "Mailbox" "in the kernel"
p sleep 100,0.6 "Program" "paused"
step The program is paused (`STOP`). It hears nothing. | | hi p
step You send `TERM`. The kernel puts it into the mailbox. Nothing happens, and you wonder why. | y>m "TERM" blue | hi m
step You send `CONT`: "go on". The program wakes up. | y>m>p "CONT" green | hi p
step First it opens the mailbox, finds the `TERM`, and ends. | m>p "TERM" red | hi m
```

A process can **block** a signal for a while. This is not the same as ignoring it.

- **Ignored** is like throwing a letter away.
- **Blocked** is like leaving the letter in the mailbox until you have time. The signal is **pending**.

Programs do this for short moments in which they must not be interrupted. A paused process is another case. It cannot read its mail,
so signals wait:

```console
$ sleep 100 &
$ kill -STOP 2850
$ ps -o pid,stat,cmd -p 2850
    PID STAT CMD
   2850 T    sleep 100
$ kill -TERM 2850
$ ps -o pid,stat,cmd -p 2850
    PID STAT CMD
   2850 T    sleep 100
$ grep ShdPnd /proc/2850/status
ShdPnd:	0000000000004000
$ kill -CONT 2850
$ wait 2850; echo $?
143
```

1. `STOP` paused the process. The state is `T`.
2. `TERM` arrived, but the process is still there. It cannot react.
3. `ShdPnd` shows the waiting signal. The next section explains the number 4000.
4. `CONT` woke it up. It then received the waiting `TERM` and ended.

So if a paused process does not end with `kill`, send `kill -CONT` too. `kill -9` works at once, also on a paused process.

**A mailbox with one place per signal.** What if the same signal comes three times while it is blocked? We sent `SIGUSR1` and `SIGRTMIN` three times each:

```python
# count.py
import os, signal
S = {signal.SIGUSR1, signal.SIGRTMIN}
signal.pthread_sigmask(signal.SIG_BLOCK, S)        # block both
for i in range(3):
    os.kill(os.getpid(), signal.SIGUSR1)           # send them to myself
    os.kill(os.getpid(), signal.SIGRTMIN)
while True:
    s = signal.sigtimedwait(S, 1)                  # take the next waiting signal
    if s is None: break                            # nothing is left
    print("received", signal.Signals(s.si_signo).name)
```

```console
$ python3 count.py
received SIGUSR1
received SIGRTMIN
received SIGRTMIN
received SIGRTMIN
```

For the normal signals (1 to 31), the kernel notes only "there is one". So three became one. **Never count events with normal
signals.** The real-time signals (34 to 64) wait in a queue, and all of them arrive. This matters for `SIGCHLD`:
one signal can stand for several finished children, so a good parent collects **all** of them each time.

**A parent that wants no news.** If a program sets `SIGCHLD` to "ignore" itself, the kernel throws the exit codes of its children away at once. Then there are no zombies. The price: the parent never learns how its children ended.

### Read the settings of a process

You will see a riddle like `SigIgn: 0000000000004006`. It is only a row of light switches:

```boxes
title The last digits of 4006 as switches. A 1 means: this signal is ignored
row Digit 4: signals 13 to 16
seg 0 | 16 | gray
seg 1 | 15 TERM | orange
seg 0 | 14 | gray
seg 0 | 13 | gray
row Digit 6: signals 1 to 4
seg 0 | 4 | gray
seg 1 | 3 QUIT | orange
seg 1 | 2 INT | orange
seg 0 | 1 | gray
```

`/proc/PID/status` shows what a process does with each signal:

```console
$ grep -E 'SigQ|SigPnd|ShdPnd|SigBlk|SigIgn|SigCgt' /proc/4550/status
SigQ:	0/8682
SigPnd:	0000000000000000
ShdPnd:	0000000000000000
SigBlk:	0000000000010000
SigIgn:	0000000000004006
SigCgt:	0000000000010000
```

| Line | Meaning |
| --- | --- |
| `SigQ` | Signals in the queue of this user, and the limit |
| `SigPnd` | Waiting for this one thread |
| `ShdPnd` | Waiting for the whole process (shared) |
| `SigBlk` | Blocked now |
| `SigIgn` | Ignored |
| `SigCgt` | Caught: a handler exists |

A signal in none of these lists has its default action.

**How to read the numbers.** Each number is a row of switches, one switch per signal. The number is written in hexadecimal, so that each digit stands for four
switches. Do it in three steps with `4006`:

1. Write each digit as 8 + 4 + 2 + 1. `4` is "4", `0` is nothing, `0` is nothing, `6` is "4 + 2".
2. The last digit stands for signals 1 to 4: value 1 is signal 1, value 2 is signal 2, value 4 is signal 3, value 8 is signal 4. So `6` means signals 2 and 3.
3. The digit before it stands for signals 5 to 8, the next for 9 to 12, and the first digit here for 13 to 16. There, value 4 is the third one: signal 15.

So this process ignores 2 (`INT`), 3 (`QUIT`) and 15 (`TERM`). You do not have to do this by hand. This line prints all numbers in a mask:

```console
$ python3 -c 'm=int("4006",16); print([n for n in range(1,65) if m>>(n-1)&1])'
[2, 3, 15]
```

Replace `4006` by your own value, without the zeros in front.

| Value | Signal |
| --- | --- |
| `1` | 1, HUP |
| `2` | 2, INT |
| `4` | 3, QUIT |
| `100` | 9, KILL |
| `4000` | 15, TERM |
| `10000` | 17, CHLD |

### Handle signals in a Bash script

`trap 'COMMANDS' SIGNAL` installs a handler. A complete worker:

```bash
#!/usr/bin/env bash
trap 'echo "HUP: reloading configuration"' HUP
trap 'echo "TERM: finishing current job"; sleep 1; echo "clean exit"; exit 0' TERM INT
echo "worker started, PID $$"
while true; do
  sleep 1 &
  wait $!
done
```

`sleep 1 &` starts the pause in the background, and `$!` is the PID of the program that was **last started with `&`**. `wait $!` waits for exactly this one.

```console
$ ./worker.sh &
worker started, PID 4542
$ kill -HUP 4542
HUP: reloading configuration
$ kill 4542; wait 4542; echo $?
TERM: finishing current job
clean exit
0
```

1. `HUP` ran the first trap. The loop then went on.
2. `TERM` ran the second trap. It ends with `exit 0`. **Without `exit`, the script would go on**, and you could not stop it with `TERM`.

| Form | Effect |
| --- | --- |
| `trap 'cmd' TERM INT` | Run `cmd` for both signals |
| `trap '' TERM` | Ignore |
| `trap - TERM` | Back to the default |
| `trap` | Show the traps that are set |
| `trap 'cmd' EXIT` | Run `cmd` when the script ends, for whatever reason (except `SIGKILL`) |
| `trap 'cmd' ERR` | Run `cmd` when a command fails |

`EXIT` and `ERR` are not signals. Bash offers them as extras. `EXIT` is the right place to clean up:

```bash
tmp=$(mktemp)                  # creates a file with a new name
trap 'rm -f "$tmp"' EXIT
```

**Why the worker uses `sleep 1 &` and `wait`.** Bash runs a trap only **between** two commands. This script shows the problem:

```bash
trap 'echo "got TERM"' TERM
sleep 4
echo "sleep is over"
```

We sent `TERM` after one second. The answer came three seconds later, when `sleep` had ended. With `sleep 3600`, it would take an hour. `wait`
is different: a signal interrupts it at once. So start the long command in the background, and `wait` for it.

### Handle signals in a program

The same idea in Python. Other languages have the same structure:

```python
import signal, sys, time

stop = False

def on_term(num, frame):
    global stop
    stop = True

signal.signal(signal.SIGTERM, on_term)
signal.signal(signal.SIGINT, on_term)

n = 0
while not stop:
    n += 1
    time.sleep(1)           # one job

print("finished job", n, "- closing files")
sys.exit(0)
```

```console
$ python3 worker.py &
$ kill %1
finished job 3 - closing files
```

**The handler only sets a flag.** The main loop sees the flag after the present job and ends in an orderly way. Why not do all the work in the handler?
The signal can interrupt the program **anywhere**, for example in the middle of changing a list or while it holds a lock. If the
handler then uses the same list or lock, the program breaks or hangs. In C, only a short list of functions is safe in a handler (`man 7 signal-safety`), and `printf` is not one of them.

**Interrupted system calls.** A signal also wakes a program that waits in a system call, such as `read`. The call may then return the error `EINTR`
("interrupted"). Good programs simply try again. In `strace`, you see it as `ERESTART...` or `EINTR`, and it is normal.

**A signal in the middle of a call.** A program waits in `read`, and a signal arrives. After the handler, the call ends with the error `EINTR` ("interrupted"), and the program must try again. With the flag `SA_RESTART`, the kernel does this by itself.

### Children, `exec`, and what they inherit

When a program starts another one, two things happen (see [Processes](/linux/05-processes/)). The settings travel like this:

| | After `fork` (a copy) | After `exec` (a new program) |
| --- | --- | --- |
| Ignored | Stays ignored | **Stays ignored** |
| Handler | Stays | Back to default. The old code is gone |
| Blocked | Stays blocked | Stays blocked |
| Waiting signals | Not copied | Stay |

The surprising line is the first one. If a script says `trap '' TERM`, every program that it starts also ignores `TERM`:

```bash
#!/usr/bin/env bash
# ignore.sh
trap '' TERM        # '' means: ignore
sleep 30
```

```console
$ ./ignore.sh &
$ grep SigIgn /proc/$(pgrep -nx sleep)/status
SigIgn:	0000000000004007
$ kill $(pgrep -nx sleep)
$ ps -o pid,stat,cmd -C sleep
    PID STAT CMD
  11153 S    sleep 30
```

`pgrep -nx sleep` finds the newest process with exactly this name. The `4` in `4007` is signal 15, `TERM`. We never told `sleep` to ignore anything, but it inherited it, and `kill` has no effect. (The `7` at the end stands for signals 1, 2 and 3. Our test had no terminal, and there the shell also ignores these for background jobs.)

**`nohup`** uses exactly this. It sets `SIGHUP` to "ignore" and then starts your command. That is why the command survives when the terminal closes:

```console
$ nohup sleep 200 >/dev/null 2>&1 &
$ kill -HUP 2872
$ ps -o pid,stat,cmd -p 2872
    PID STAT CMD
   2872 S    sleep 200
```

Without `nohup`, the same signal ended the process with code 129.

**Where does the output of `nohup` go?** If it would go to a terminal, `nohup` puts it into the file `nohup.out` in the current directory. If you may not write there, the file is in your home directory.

### Groups, sessions and the terminal

```scene
title Ctrl+C goes to the whole group in the foreground
t tablet 0,0.7 "Terminal" "Ctrl+C"
a gear 60,0 "cat" "foreground"
b gear 100,0 "grep" "foreground"
c gear 60,1.5 "backup &" "background"
group "Group in front" a,b green
t>a "INT" red
t>b "INT" red
```

Why does Ctrl+C stop a whole pipeline and not only its last command? The shell puts all parts of one line into a **process group**.
Look at a shell with two background jobs:

```console
$ sleep 300 | sleep 301 &
[1] 2957
$ sleep 302 &
[2] 2959
$ ps -o pid,ppid,pgid,sid,tty,stat,cmd
    PID    PPID    PGID     SID TT       STAT CMD
   2944    2941    2944    2944 pts/0    Ss   bash --norc -i
   2956    2944    2956    2944 pts/0    S    sleep 300
   2957    2944    2956    2944 pts/0    S    sleep 301
   2959    2944    2959    2944 pts/0    S    sleep 302
   2961    2944    2961    2944 pts/0    R+   ps -o pid,ppid,pgid,sid,tty,stat,cmd
```

| Column | Meaning |
| --- | --- |
| `PID`, `PPID` | Number of the process, and of its parent. All were started by the shell 2944 |
| `PGID` | The **group**. `sleep 300` and `sleep 301` are one pipeline, so both have 2956 |
| `SID` | The **session**: everything that was started from this terminal |
| `TT` | The terminal |
| `STAT` | `s` leads the session. `+` is in the foreground, so the keyboard belongs to it |

Think of a company. The session is the company, a group is a team, and a process is a person. The terminal talks to **one team at a time**, the foreground group.

- Ctrl+C sends `SIGINT` to every process of the foreground group. Background jobs do not notice it.
- `kill -- -2956`, with a minus in front of the number, sends to the whole group. The `--` says that no more options follow:

```console
$ kill -- -2956
[1]-  Terminated                 sleep 300 | sleep 301
```

- A background job that wants to read from the keyboard gets `SIGTTIN` and stops, because the keyboard belongs to another team:

```console
$ cat &
$ jobs -l
[4]+  3038 Stopped (tty input)        cat
```

- When the terminal closes, the kernel sends `SIGHUP` to the shell, and Bash passes it on to its jobs. `nohup`, `disown`, `tmux` or, best, a systemd service protect your work. The page [Terminal](/linux/22-terminal/) compares them.

`stty -a` shows which key sends which signal: `intr = ^C`, `quit = ^\`, `susp = ^Z`. A program such as `vim` turns these off while it runs.

**Ctrl+C does not stop a loop?** In `for f in *; do convert "$f"; done`, Ctrl+C goes to `convert` **and** to Bash. If `convert` handles the signal and ends normally,
Bash thinks that the program had a reason and continues with the next file. Hold Ctrl+C, or press Ctrl+Z and then `kill %1`.

**A session of its own.** `setsid ./job` starts a program in a **new** session without a terminal. The Ctrl+C and the `SIGHUP` of your terminal no longer reach it. A simple `&` does less: the job runs in the background, but it stays in the session of your terminal.

### What `systemctl stop` does

You need three words from the [next page](/linux/07-systemd/). A **service** is a program that systemd starts and watches. Its settings are in a **unit file**, in a part that begins with `[Service]`. To change one, type `sudo systemctl edit NAME`, write `[Service]` and the setting below it, save, and run `sudo systemctl restart NAME`. If this is new for you, read this section now for the idea, and do exercises 6 and 11 after the next page.
1. systemd runs `ExecStop=`, if the unit has one.
2. It sends `SIGTERM`. With the default `KillMode=control-group`, **every** process of the service gets it.
3. It waits up to `TimeoutStopSec`, 90 seconds by default.
4. It sends `SIGKILL` to all that are left.

The real values of a service:

```console
$ systemctl show ssh -p KillMode,KillSignal,TimeoutStopUSec
TimeoutStopUSec=1min 30s
KillMode=process
KillSignal=15
```

`show` uses the name `TimeoutStopUSec` for the setting `TimeoutStopSec`. SSH has `KillMode=process`: only its main process gets the signal, so your session survives a restart of the service.

| Setting | Effect |
| --- | --- |
| `KillSignal=SIGINT` | Another first signal. Some programs expect it |
| `TimeoutStopSec=6min` | More time |
| `KillMode=control-group` | First signal to all, then `SIGKILL` to all (default) |
| `KillMode=mixed` | First signal only to the main process, `SIGKILL` to all the others when it has ended |
| `KillMode=process` | Only the main process. SSH uses this, so that open sessions survive a restart of the service |
| `SendSIGHUP=yes` | Also `SIGHUP`, needed for shells |

`systemctl reload` is different. It runs `ExecReload=`, often `kill -HUP $MAINPID`.

After a stop, systemd says how it went:

```console
$ systemctl status lab-k
     Active: failed (Result: signal) since Wed 2026-12-23 02:11:39 UTC; 1s ago
$ systemctl show lab-k -p Result,ExecMainStatus
Result=signal
ExecMainStatus=10
```

`Result=signal` and `10` mean: signal 10, `SIGUSR1`, ended it. `Result=timeout` would mean that it did not react in time.

### The wrapper that swallows the signal

```scene
title The receptionist who tells nobody
s gear 0,0.6 "docker stop" "stop!"
w terminal 50,0.6 "start.sh" "the wrapper"
p gear 100,0.6 "Program" "saves orders"
step Docker wants to stop the container and taps only process number 1. That is only the small start script. | s>w "TERM" blue | hi w
step The script does not pass it on. The real program knows nothing and goes on working. | | hi p
step After 10 seconds, Docker loses its patience. | s>w>p "KILL" red | hi p
step With one word, `exec`, the script **becomes** the program. Nobody stands in between any more. | s>w>p "TERM" green | hi p
```

Many services start through a small script:

```bash
#!/bin/bash
python3 app.py
```

There are two processes. Bash waits, and Python is its child. When does `SIGTERM` go **only** to Bash?

| Case | Who gets SIGTERM | What happens |
| --- | --- | --- |
| A normal systemd service (`KillMode=control-group`) | Every process | Python gets it, too. No problem |
| systemd with `KillMode=mixed` | Only the first process | Bash ends at once, and systemd sends SIGKILL to the rest directly after it |
| systemd with `KillMode=process` | Only the first process | Bash ends, and Python simply goes on without a parent |
| `docker stop` | Only number 1 in the container | Number 1 ignores signals that it does not handle. After 10 seconds, everything is killed |
| `kill PID` by hand | Only this process | Bash ends, and Python goes on without a parent |

If `SIGTERM` goes only to Bash, Python never hears of it. It is like
telling the receptionist to go home while the office behind keeps working. Later, somebody switches off the light (`SIGKILL`).

The repair is one word:

```bash
#!/bin/bash
exec python3 app.py
```

`exec` **replaces** Bash with Python. The PID stays the same, and the signal arrives at the right program. `systemd-cgls -u NAME.service` shows all
processes of a service as a tree, so you see at once if a wrapper is in between.

If the script must stay, because it has work to do afterwards, pass the signal on:

```bash
python3 app.py &
child=$!
trap 'kill -TERM "$child"' TERM
wait "$child"      # the signal interrupts this
wait "$child"      # wait again, until the program has really ended
```

### PID 1 is special

```fact
Process number 1 is the only one that survives a `kill -9` from its own world.
The kernel protects it, because without number 1, the whole system would stop. In a container, **your** program is number 1, and suddenly it does not react to a normal stop. This surprises nearly everybody once.
```

The first process of a machine, and of every container, has the number 1. If it ended, everything would end with it. So the kernel protects it from
accidents: **a signal without a handler does nothing to PID 1**, not even the default action.

We tried it in a new **PID namespace**. In plain words: each house in a street can have its own apartment number 1. A namespace is such a house. The processes in it have their own numbers, beginning with 1, and at the same time a normal number on the machine. Containers are built like this ([Containers](/linux/24-containers/)).

`unshare` starts a program in a new namespace. `--pid` makes new process numbers, `--fork` starts the command as a child, which then gets number 1, and `--mount-proc` gives it a fitting `/proc`:

```console
$ sudo unshare --pid --fork --mount-proc bash -c 'kill -TERM 1; echo "still here"; kill -KILL 1; echo "still here too"'
still here
still here too
```

From the inside, not even `SIGKILL` works. From the outside, `SIGKILL` does.

This explains a well-known problem. A program without a `SIGTERM` handler stops normally on a server. In a container, it is PID 1, ignores `SIGTERM`, and
`docker stop` takes 10 seconds each time. The solutions are a handler in the program, or a small init program as PID 1 (`docker run --init`).

### What Kubernetes does when it stops a pod

This is only for readers who know Kubernetes or want a first look. A **pod** is a group of containers that start and stop together. A **Service** is the one address in front of several equal pods. A **readiness** check is the question "may I send you requests?", and a **`preStop` hook** is a command that runs before the stop.
1. The pod is marked as terminating. At the same time, its address is removed from the Services. This takes a moment, so requests can still arrive.
2. The `preStop` hook runs, if there is one.
3. PID 1 of each container gets `SIGTERM`.
4. After `terminationGracePeriodSeconds` (30 by default, counted from step 1), `SIGKILL` ends the container.

A good server does this on `SIGTERM`: it reports "not ready", still answers for a few seconds, takes no new connections, finishes the open requests, and ends with code 0.

### Watch signals

**Does the signal arrive?** `strace` shows it:

```console
$ sudo strace -e trace=signal -p 3143
--- SIGUSR1 {si_signo=SIGUSR1, si_code=SI_USER, si_pid=2838, si_uid=1000} ---
+++ killed by SIGUSR1 +++
```

`-p` attaches `strace` to a running process, and `-e trace=signal` shows only what has to do with signals. The process becomes slow while you watch. Ctrl+C leaves `strace`, and the process goes on.

| Part | Meaning |
| --- | --- |
| `si_signo` | The signal |
| `si_code=SI_USER` | A process sent it with `kill`. `SI_KERNEL` means that the kernel did |
| `si_pid=2838`, `si_uid=1000` | **Who** sent it: process 2838 of user 1000 |

So `strace` also answers "who stops my program?". For `SIGKILL`, use the kernel tool `bpftrace`, because the program itself never sees it. This prints every signal 9 on the machine, with
its sender:

```console
$ sudo bpftrace -e 'tracepoint:signal:signal_generate /args.sig == 9/
  { printf("%s (%d) killed %s (%d)\n", comm, pid, args.comm, args.pid); }'
Attached 1 probe
bash (14942) killed sleep (14931)
```

Read the program like this:

1. `tracepoint:signal:signal_generate` is the event: the kernel creates a signal.
2. `/args.sig == 9/` is a filter: only if the signal is number 9.
3. `{ printf(...) }` is what to do: print a line. `comm` and `pid` are the name and number of the **sender**, `args.comm` and `args.pid` of the receiver.

Install it with `sudo apt install bpftrace`. [Tracing](/linux/17-tracing/) teaches the language.

If the sender is the kernel, look for the out-of-memory killer with `sudo journalctl -k -g oom`.

### A signal does not work: the checklist

| Check | Command | If yes |
| --- | --- | --- |
| Is it a zombie (`Z`)? | `ps -o stat -p PID` | It has already ended. Its parent must collect it |
| State `D`? | The same | It waits for a disk or network storage. It reacts after that |
| Paused (`T`)? | The same | Send `CONT` too |
| Is the signal ignored or blocked? | `SigIgn`, `SigBlk` | Use another signal, and repair the program |
| Is there a handler that hangs? | `SigCgt`, then `strace -p PID` | Look what it waits for |
| Is it a wrapper, and the real program is a child? | `pstree -p PID` | `exec`, or send to the group |
| Is it PID 1 in a container? | `grep NSpid /proc/PID/status`. Two numbers, such as `11128 1`, mean: 11128 on the machine, 1 in the container | Handler or `--init` |
| Does something start it again? | `systemctl status PID` | Stop the **service** |

## Worked example

**Problem:** a service takes exactly 90 seconds to stop. Why?

1. **The number is a hint.** 90 seconds is the default of `TimeoutStopSec`. So `SIGTERM` had no effect, and `SIGKILL` ended the service.
2. **Confirm it in the log:** `journalctl -u app -n 20` (`-u` picks the service, `-n` the number of lines, see [Logs](/linux/08-logs/)) shows `State 'stop-sigterm' timed out. Killing.`
3. **Which processes are there?** `systemd-cgls -u app.service` shows only one, `python3 app.py`. So there is no wrapper.
4. **What does it do with 15?** `grep -E 'SigIgn|SigCgt' /proc/PID/status` shows `SigCgt: ...4002`. Bit value 4000 is signal 15. So a handler exists.
5. **Then the handler hangs.** `sudo strace -f -p PID` during the next stop ends with `connect(5, {sa_family=AF_INET, sin_port=htons(5432), ...`. `connect` opens a network connection, `AF_INET` means IPv4, and 5432 is the port. This is the usual port of the database PostgreSQL.
6. **Cause:** the handler saves its state in the database, and the database was stopped first.
7. **Repair:** the unit needs `After=postgresql.service`. systemd stops services in the reverse order, so the database now stops last. The handler also gets a time limit for the connection.

If step 4 had shown nothing for 15, the program would have ended at once. If it had shown 15 in `SigIgn`, we would look for the program that started it, because "ignored" is inherited.

## Demo lab

Files are in
[`labs/linux/06-signals`](https://github.com/prasaisushant/learn/tree/main/labs/linux/06-signals).

1. `./setup.sh && cd ~/lab-signals`.
2. `./worker.sh &`, then send HUP and TERM as shown above. Expected: the messages, and exit code 0.
3. `./stubborn.sh &`, then `kill %1`. Expected: it keeps running. Decode its `SigIgn`.
4. `kill -STOP %1; ps -o pid,stat,cmd -p PID`. Expected: state `T`. Then `kill -CONT %1`.
5. `kill -9 %1; wait %1; echo $?`. Expected: 137.
6. Send a signal to a paused process: `sleep 100 &`, `kill -STOP %1`, `kill %1`, and look at `ShdPnd` in its `/proc/PID/status`. Expected: `4000`. Then `kill -CONT %1`. Expected: it ends.
7. Start `sleep 300 | sleep 301 &`, find its `PGID` with `ps -o pid,pgid,cmd`, and end both with `kill -- -PGID`. Expected: `Terminated` for the whole pipeline.
8. `./teardown.sh`.

## Exercises

**Recall**

1. Give the numbers of HUP, INT, KILL, TERM and CHLD.
2. Which two signals cannot be caught?
3. What is the default action of SIGCHLD?

**Apply**

4. Write a trap that removes a temporary file however the script ends.
5. Send SIGTERM to every process of user `deploy`.
6. Make a service receive SIGINT instead of SIGTERM when it stops.

**Troubleshoot**

7. `docker stop` always takes 10 seconds. What is the likely cause?
8. Ctrl+C does not stop a script that runs a child in a loop. Why might that be?
9. A program ends with code 141 in a pipeline with `head`. Is that a fault?

**Design**

10. Describe a clean shutdown for an HTTP service behind a load balancer.
11. A job needs 5 minutes to finish safely. How do you configure systemd and Kubernetes?
12. When should a daemon reload on SIGHUP, and when should it restart?

<details>
<summary>Solutions</summary>

1. 1, 2, 9, 15, 17
2. SIGKILL and SIGSTOP
3. Ignore
4. `tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT`. It does not run after SIGKILL.
5. `sudo pkill -TERM -u deploy`
6. `KillSignal=SIGINT` in the `[Service]` section.
7. SIGTERM is not handled. Often PID 1 is a shell that does not pass it on. Docker sends SIGKILL after 10 seconds by default.
8. The child handles SIGINT and exits normally, so the loop goes on. Bash stops its own script only when the child was killed by the signal.
9. No. 141 is 128 + 13, SIGPIPE. `head` closed the pipe after it had enough.
10. Fail the readiness check, wait until traffic moves away, stop accepting, finish open requests with a time limit, close connections, exit 0.
11. `TimeoutStopSec=6min`, and `terminationGracePeriodSeconds: 360`. Better, make the job resumable, because a crash gives no grace at all.
12. Reload for changes that can be applied safely in place, after validating them. Restart when the change affects startup state or the program cannot apply it fully.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `sudo ./break.sh`.

**What the user reports:** "`lab-worker` should write `saved` to
`/run/lab-worker.state` when it stops. The code has a handler for that and it
works when I run the program by hand. As a service, the state is never saved."

Fix the service so that `sudo systemctl stop lab-worker` saves the state. Do not
change `app.py`.

<details>
<summary>Solution</summary>

`systemd-cgls -u lab-worker.service` shows two processes:

```console
├─4631 /bin/bash /opt/lab-worker/start.sh
└─4633 python3 /opt/lab-worker/app.py
```

The main process is Bash. The unit has `KillMode=mixed`, so only Bash gets
SIGTERM. Bash ends at once, and systemd sends SIGKILL to Python, which never runs
its handler.

The best fix is `exec python3 /opt/lab-worker/app.py` in `start.sh`. `exec`
replaces the shell, so Python becomes the main process. Start and stop the
service, and the file says `saved`.

Removing `KillMode=mixed` also works here, because then both processes get
SIGTERM. `exec` is still better: systemd follows the right process and sees its
real exit code. The same fix applies to container entrypoints.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which signal does `kill PID` send? Type its name.
~ SIGTERM
~ TERM
~ 15
! It asks the process to end, and the process may clean up first.

? A process ends with exit code 137. What happened?
- It ended normally
- It received SIGTERM
+ It received SIGKILL
! 137 is 128 + 9. A person, a timeout or the out-of-memory killer may have sent it.

? What does Ctrl+Z send?
- SIGINT
+ SIGTSTP
- SIGQUIT
- SIGKILL
! The process stops and can continue with `fg` or `bg`.

? How many seconds does systemd wait after SIGTERM by default? Type the number.
~ 90
~ 90s
~ 90 s
! `DefaultTimeoutStopSec` is 90 seconds. Then it sends SIGKILL.

? A process ignores SIGINT and then calls `execve`. What does the new program do with SIGINT?
+ It ignores it too
- It uses the default action
- It uses the old handler
! Ignored signals stay ignored. Handlers are reset to the default.

? What does `kill -0 PID` do?
- Ends the process at once
+ Only checks that the process exists and that you may signal it
- Restarts the process
! No signal is delivered.

? A Bash script has a trap for SIGTERM, but it reacts late. Why?
- Traps run only once a minute
- SIGTERM cannot be trapped
+ Bash first waits for the running foreground command
! Start the command in the background and use `wait`, which a signal interrupts.

? Which signal tells nginx to load its configuration again?
+ SIGHUP
- SIGSTOP
- SIGCHLD
- SIGPIPE
! Many daemons use SIGHUP for this.

? `SigCgt` in `/proc/PID/status` is `4000` (hexadecimal). Which signal does the process handle?
- SIGHUP (1)
- SIGKILL (9)
+ SIGTERM (15)
! 4000 is bit 14 counted from 0, so signal 15.

? What does `exec` in a container's entrypoint script change?
- The program runs as root
+ The program replaces the shell and receives signals directly
- The program runs in the background
! Without it, the shell is the main process and may not pass on SIGTERM.
```

## Common mistakes

- **`kill -9` as the first step.** Try SIGTERM and give it time. SIGKILL leaves temporary files, locks and half-written data.
- **Doing heavy work in a handler.** Set a flag and let the main loop finish. Few library functions are safe inside a C handler.
- **A shell wrapper without `exec`.**
- **"SIGHUP always means reload."** It is a convention. By default it terminates.

## In production

- **Containers:** in a Dockerfile use the exec form, `ENTRYPOINT ["app"]`. The shell form, `ENTRYPOINT app`, puts `sh` in front.
- **Kubernetes:** traffic can still arrive just after SIGTERM, because endpoint removal runs in parallel. A short `preStop` sleep is a common solution.
- **Cloud:** spot and preemptible machines give a short warning. The same shutdown code should handle it.

## Oral questions

1. *What is the difference between SIGTERM and SIGKILL?* Strong answer: can be handled or not, cleanup, order of use, D state delays both. ([Send signals](#send-signals))
2. *Walk me through stopping a pod.* Strong answer: terminating, endpoints in parallel, preStop, SIGTERM to PID 1, grace period, SIGKILL. ([Kubernetes](#what-kubernetes-does-when-it-stops-a-pod))
3. *Why did my handler not run?* Strong answer: wrapper shell, KillMode, PID 1 rules, SIGKILL from a timeout or OOM. ([The checklist](#a-signal-does-not-work-the-checklist))
4. *How would you prove that a process ignores SIGTERM?* Strong answer: `SigIgn` in `/proc`, decoded, or `strace -e trace=signal`. ([Read the settings](#read-the-settings-of-a-process))
5. *How do you design shutdown for a queue worker?* Strong answer: stop taking work, finish or return the current item, processing that does no harm if it runs twice (**idempotent**), time limit. ([Handle signals in a program](#handle-signals-in-a-program))

## Cheat sheet

| Task | Command |
| --- | --- |
| Polite stop, then force | `kill PID`, then `kill -KILL PID` |
| By name or user | `pkill -TERM NAME`, `pkill -u USER` |
| Whole process group | `kill -TERM -- -PGID` |
| Pause, resume | `kill -STOP PID`, `kill -CONT PID` |
| All processes of a service | `sudo systemctl kill -s HUP NAME` |
| Signal masks | `grep Sig /proc/PID/status` |
| Watch signals arrive | `sudo strace -e trace=signal -p PID` |

1 HUP, 2 INT, 3 QUIT, 9 KILL, 11 SEGV, 13 PIPE, 15 TERM, 17 CHLD, 18 CONT, 19 STOP.

## Primary sources

- [`signal(7)`](https://man7.org/linux/man-pages/man7/signal.7.html): numbers, default actions, exec behaviour
- [`kill(2)`](https://man7.org/linux/man-pages/man2/kill.2.html), [`pid_namespaces(7)`](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html): PID 1 rules
- [`systemd.kill(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html), [`systemd.service(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
- [Kubernetes: pod termination](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination)

```next
You ask first, wait, and use force only at the end. And a 137 tells you a story.
A thunderstorm. The power is off for ten minutes. Beans comes back all by itself. The website runs, the database runs. Only the orders do not. "But Tom **started** it," says Mira. Yes. That is exactly the problem.
/linux/07-systemd/ | systemd
```
