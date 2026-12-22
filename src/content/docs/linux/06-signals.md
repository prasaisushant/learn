---
title: Signals
description: How signals stop, reload and interrupt programs, and why some services lose data when they restart.
sidebar:
  order: 6
---

*Tested on Ubuntu 26.04.1 LTS, Bash 5.3.9, systemd 259. Signal numbers are for x86-64.*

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

### Signals to know by heart

| Number | Name | Default action | Typical use |
| --- | --- | --- | --- |
| 1 | SIGHUP | Terminate | Terminal closed. Many daemons reload their configuration |
| 2 | SIGINT | Terminate | Ctrl+C |
| 3 | SIGQUIT | Terminate with core dump | Ctrl+\\ |
| 9 | SIGKILL | Terminate | Cannot be caught, blocked or ignored |
| 10, 12 | SIGUSR1, SIGUSR2 | Terminate | Free for the program to use |
| 11 | SIGSEGV | Terminate with core dump | Invalid memory access |
| 13 | SIGPIPE | Terminate | Wrote to a pipe that nobody reads |
| 15 | SIGTERM | Terminate | Polite request to stop. The default of `kill` |
| 17 | SIGCHLD | Ignore | A child stopped or ended |
| 18 | SIGCONT | Continue | Resume a stopped process |
| 19 | SIGSTOP | Stop | Cannot be caught, blocked or ignored |
| 20 | SIGTSTP | Stop | Ctrl+Z |

SIGKILL and SIGSTOP are reserved so that an administrator can always control a
process. The price is that the program gets no chance to clean up.

`kill -l` lists all of them. You need the same user ID as the process, or root.
`kill -0 PID` sends nothing and only checks that you could.

### Handling signals in Bash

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

Bash runs a trap only after the current foreground command ends. With a plain
`sleep 3600`, the trap would wait up to an hour. `wait` returns at once when a
signal arrives, which is why the loop puts `sleep` in the background.

A process ended by a signal shows 128 plus the number: 143 for SIGTERM and 137 for
SIGKILL.

### Reading the masks

`stubborn.sh` contains `trap '' TERM`, which ignores SIGTERM.

```console
$ grep Sig /proc/4550/status
SigPnd:	0000000000000000
SigBlk:	0000000000010000
SigIgn:	0000000000004006
SigCgt:	0000000000010000
```

The values are hexadecimal bit masks, and signal n is bit n-1. In `SigIgn`,
`4006` is bits 14, 2 and 1, so signals 15, 3 and 2 are ignored: SIGTERM through
the trap, and the other two because a shell without job control starts background
jobs that way. `SigCgt` lists signals that have a handler.

After `execve`, handlers return to the default, because the old code is gone.
Ignored signals stay ignored.

### Groups, sessions and the terminal

A pipeline runs as one process group. Ctrl+C sends SIGINT to every process in the
foreground group, not only to one. `kill -- -PGID`, with a minus sign, does the
same by hand.

When a terminal closes, the kernel sends SIGHUP. `nohup`, `tmux`, or better a
systemd service keeps work alive.

### What `systemctl stop` does

1. systemd sends SIGTERM. With the default `KillMode=control-group`, every process in the service gets it.
2. It waits up to `TimeoutStopSec`. The default is 90 seconds.
3. It sends SIGKILL to whatever is left.

With `KillMode=mixed`, only the main process gets SIGTERM. When it exits, the rest
get SIGKILL. `KillSignal=` changes the first signal.

### What Kubernetes does

1. The pod is marked as terminating, and its address is removed from Services. This happens in parallel with the next steps.
2. The `preStop` hook runs, if there is one.
3. The container's PID 1 gets SIGTERM.
4. After `terminationGracePeriodSeconds`, 30 by default and counted from the start, SIGKILL ends the container.

### PID 1 is special

The kernel does not apply the default action to PID 1 of a PID namespace for
signals sent from inside it. If the program has no SIGTERM handler, SIGTERM does
nothing to it, even when it comes from the host. SIGKILL from outside the
namespace still works.

### Signals in daily work

**Send a signal by name or user.** `kill` needs a PID. `pkill` finds the processes for you, and
`pgrep -a` with the same conditions shows first who would be hit:

```bash
pgrep -a -u deploy
sudo pkill -TERM -u deploy
```

**Clean up when a script ends.** `EXIT` is not a real signal, but `trap` accepts it. The command runs
whenever the script ends, also after an error or Ctrl+C:

```bash
tmp=$(mktemp)                  # creates a file with a new name
trap 'rm -f "$tmp"' EXIT
```

It does not run after SIGKILL, because nothing in the process runs after that.

**The wrapper that swallows the signal.** Many services start through a small script:

```bash
#!/bin/bash
python3 app.py
```

The script waits, and Python is its child. SIGTERM may reach only Bash, and Python never hears of it.
In a container, Bash is then PID 1, Docker waits 10 seconds, and sends SIGKILL. The solution is one
word:

```bash
#!/bin/bash
exec python3 app.py
```

`exec` **replaces** Bash with Python. The PID stays the same, and the signal arrives at the right
program. `systemd-cgls -u NAME.service` shows all processes of a service as a tree, so you can see
whether a wrapper is in between.

**Settings for stopping a service:** `KillSignal=SIGINT` changes the first signal,
`TimeoutStopSec=6min` gives it more time, and `KillMode=mixed` sends the first signal only to the main
process.

**Exit code 141.** In `long_command | head`, `head` closes the pipe when it has enough. The next write
of `long_command` gets SIGPIPE, number 13. 128 + 13 is 141, and this is no fault.

## Worked example

**Problem:** a service takes exactly 90 seconds to stop. Why?

The time matches the default `TimeoutStopSec`, so SIGTERM had no effect and
SIGKILL ended it. The log confirms it:

```bash
journalctl -u app -n 20
```

Look for "State 'stop-sigterm' timed out. Killing." Then find out why:

1. Is the process blocked in state `D`? `systemctl status app`, then `ps -o stat,wchan -p PID`.
2. Does it ignore SIGTERM? Check `SigIgn` in `/proc/PID/status`.
3. Does it have a handler that is still working? If `SigCgt` includes SIGTERM (bit 14, `4000`), use `strace -p PID` or the application log to see what it waits for.

Raising the timeout is right only in case 3, when the work is real.

## Demo lab

Files are in
[`labs/linux/06-signals`](https://github.com/prasaisushant/learn/tree/main/labs/linux/06-signals).

1. `./setup.sh && cd ~/lab-signals`.
2. `./worker.sh &`, then send HUP and TERM as shown above. Expected: the messages, and exit code 0.
3. `./stubborn.sh &`, then `kill %1`. Expected: it keeps running. Decode its `SigIgn`.
4. `kill -STOP %1; ps -o pid,stat,cmd -p PID`. Expected: state `T`. Then `kill -CONT %1`.
5. `kill -9 %1; wait %1; echo $?`. Expected: 137.
6. `./teardown.sh`.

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

1. *What is the difference between SIGTERM and SIGKILL?* Strong answer: can be handled or not, cleanup, order of use, D state delays both.
2. *Walk me through stopping a pod.* Strong answer: terminating, endpoints in parallel, preStop, SIGTERM to PID 1, grace period, SIGKILL.
3. *Why did my handler not run?* Strong answer: wrapper shell, KillMode, PID 1 rules, SIGKILL from a timeout or OOM.
4. *How would you prove that a process ignores SIGTERM?* Strong answer: `SigIgn` in `/proc`, decoded, or `strace -e trace=signal`.
5. *How do you design shutdown for a queue worker?* Strong answer: stop taking work, finish or return the current item, idempotent processing, time limit.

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
