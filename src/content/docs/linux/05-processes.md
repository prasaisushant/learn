---
title: Processes
description: How Linux creates, runs and ends programs, and what states such as D and Z tell you.
sidebar:
  order: 5
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, procps-ng 4.0.4.*

## Why this matters

An alert says the load average is 60 on an 8-core server. Someone adds CPUs, and
nothing improves, because the CPUs were almost idle. Sixty processes were waiting
for a storage server that had stopped answering. Process states would have shown
it in one command.

## Objectives

After this page you can:

- explain how `fork`, `exec` and `wait` start and end a program
- explain the states R, S, D, T and Z, and what each needs from you
- explain what the load average counts
- find and remove the cause of zombie processes
- inspect any process through `/proc`

## Prerequisites

- [The shell and the command line](/linux/01-shell/)
- [Files, inodes and links](/linux/02-files/)

## Mental model

A process is a running program with its own memory, open files, user ID and
number (PID). New processes come from copying an existing one, so all of them form
a tree with PID 1 at the root.

```mermaid
stateDiagram-v2
  [*] --> R: fork
  R: R running or ready to run
  S: S sleeping, can be woken by a signal
  D: D waiting inside the kernel
  T: T stopped
  Z: Z zombie, finished but not collected
  R --> S: wait for data, a timer or a lock
  S --> R: event or signal
  R --> D: wait for disk or similar
  D --> R: operation finishes
  R --> T: SIGSTOP or Ctrl+Z
  T --> R: SIGCONT
  R --> Z: exit
  Z --> [*]: parent calls wait
```

## In depth

### Starting a program: fork, exec, wait

`strace` prints system calls. `-f` follows children, and `-e trace=process` keeps
only calls about processes.

```console
$ strace -f -e trace=process bash -c '/usr/bin/true; echo done'
execve("/usr/bin/bash", ["bash", "-c", "/usr/bin/true; echo done"], ...) = 0
clone(child_stack=NULL, flags=CLONE_CHILD_CLEARTID|CLONE_CHILD_SETTID|SIGCHLD...) = 3911
[pid  3910] wait4(-1 <unfinished ...>
[pid  3911] execve("/usr/bin/true", ["/usr/bin/true"], ...) = 0
[pid  3911] exit_group(0)               = ?
<... wait4 resumed>, [{WIFEXITED(s) && WEXITSTATUS(s) == 0}], 0, NULL) = 3911
--- SIGCHLD {si_signo=SIGCHLD, si_code=CLD_EXITED, si_pid=3911, ...} ---
done
```

1. **fork** (the `clone` call) copies the shell. Memory is shared until one side writes to it, so this is cheap.
2. **exec** replaces the copy's program with `/usr/bin/true`. The PID and open files stay. This is how redirection works: the shell opens the files between fork and exec.
3. **exit** ends the program with a status.
4. **wait** lets the parent read that status. Only then does the kernel remove the entry.

### Reading `ps`

```console
$ ps -o pid,ppid,stat,ni,pcpu,etime,cmd -p 3861
    PID    PPID STAT  NI %CPU     ELAPSED CMD
   3861    3850 R      0 92.5       00:02 python3 busy.py
```

`-o` picks columns and `-p` picks a process. `ps aux` and `ps -ef` list
everything. In `ps`, `%CPU` is an average over the life of the process. `top`
shows the last few seconds.

| State | Meaning | What to do |
| --- | --- | --- |
| `R` | Running, or ready and waiting for a CPU | Normal. Many of them mean the CPU is short |
| `S` | Sleeping until an event | Normal. Most processes are here |
| `D` | Waiting inside the kernel, usually for storage | Look at the disk or network storage |
| `T` | Stopped by a signal or a debugger | `kill -CONT` |
| `Z` | Finished, status not yet collected | Fix the parent |
| `I` | Idle kernel thread | Ignore |

Extra letters: `s` session leader, `l` multi-threaded, `+` foreground, `<` high
priority, `N` low priority.

### State D

A process in `D` does not act on signals, so even `kill -9` waits. The lab freezes
a filesystem and then writes to it:

```console
$ ps -eo pid,stat,cmd | awk '$2 ~ /^D/'
   3933 Ds   touch /mnt/lab-dstate/blocked
$ sudo kill -9 3933; ps -o pid,stat,cmd -p 3933
    PID STAT CMD
   3933 Ds   touch /mnt/lab-dstate/blocked
$ sudo cat /proc/3933/stack
[<0>] percpu_rwsem_wait+0x163/0x1d0
[<0>] mnt_want_write+0xa3/0xd0
[<0>] open_last_lookups+0x12f/0x710
```

The kernel stack names the reason: it waits for write access to a mount. When the
wait ends, the process handles the pending kill and disappears. Some kernel waits
do allow fatal signals, so `kill -9` sometimes works on a process that `ps` shows
as `D`.

### Zombies

A zombie has no memory, no open files and uses no CPU. It keeps its PID and a
small kernel record that holds the exit status.

```console
$ ps -o pid,ppid,stat,cmd --ppid 3891
    PID    PPID STAT CMD
   3893    3891 Z    [python3] <defunct>
$ kill -9 3893; ps -o pid,stat,cmd -p 3893
    PID STAT CMD
   3893 Z    [python3] <defunct>
$ kill 3891; ps -o pid,stat,cmd -p 3893
    PID STAT CMD
```

`kill -9` does nothing, because the program has already ended. Ending the parent
works: its children get a new parent (PID 1, or a closer process that asked for
the role), which collects them at once.

A few zombies are harmless. Thousands use up PIDs or a service's task limit, and
then nothing new can start.

An **orphan** is different. It is a running process whose parent ended. It is
adopted too, and it is healthy.

### Load average

```console
$ cat /proc/loadavg
2.90 2.09 2.03 3/156 4024
```

The first three numbers are averages over about 1, 5 and 15 minutes. On Linux
they count processes in `R` **and** in `D`. `3/156` is running tasks over all
tasks, and `4024` is the last PID used.

- High load and busy CPUs: too much work for the CPUs.
- High load and idle CPUs: processes stuck in `D`.

Compare the load with the number of CPUs (`nproc`).

### Priority

The nice value goes from -20 (more CPU) to 19 (less CPU). It matters only when
processes compete.

```console
$ nice -n 10 python3 busy.py &
$ ps -o pid,stat,ni,cmd -C python3
    PID STAT  NI CMD
   3861 R      0 python3 busy.py
   3883 RN    10 python3 busy.py
```

`renice` changes a running process. Raising your own priority needs root.

### `/proc/PID`

| File | Shows |
| --- | --- |
| `cmdline` | The command and its arguments, separated by zero bytes. The process can change it |
| `exe` | A link to the real program file |
| `cwd` | Its current directory |
| `environ` | The environment it started with |
| `fd/` | Its open files |
| `status` | State, parent, IDs, memory, signals |
| `limits` | Its resource limits |
| `cgroup` | Its control group, which names the systemd service |
| `stack` | Where it is inside the kernel (root only) |

### Threads

Threads are tasks that share memory and files. `ps -eLf` lists them, and
`/proc/PID/task` holds one directory each. To the scheduler, threads and processes
are the same kind of thing.

### Which program is it, and what may it use?

**The real program.** A process can choose the name that `ps` shows. The kernel knows better:

```bash
sudo readlink /proc/PID/exe      # the program file
cat /proc/PID/cgroup             # the service that it belongs to
systemctl status PID             # the same, easier to read
```

Real kernel threads have parent 2 and no program file. If the process belongs to a service, stop the
service with `sudo systemctl stop NAME`. A plain `kill` may only make systemd start it again. The
page [systemd](/linux/07-systemd/) explains services.

**Sort by memory.** `rss` is the real memory in KB, and the minus sign puts the biggest first:

```bash
ps -eo pid,rss,cmd --sort=-rss | head -6
```

**What a waiting process waits for.** `ps -eo pid,stat,wchan:30,cmd` adds `wchan`, the function in
the kernel where the process sleeps. For state D, also look for disk errors with `sudo dmesg` and at
the disk with `iostat -x 1`, which [Performance analysis](/linux/16-performance/) explains.

**Limits.** "fork: Resource temporarily unavailable" means that no new process is allowed. There are
three places to look:

| Limit | Where to see it |
| --- | --- |
| Per user | `ulimit -u` in a shell of that user |
| Per service | `systemctl show NAME -p TasksMax` |
| Whole system | `sysctl kernel.pid_max kernel.threads-max` |

Zombies count too, because each one keeps its PID.

### How the kernel shares the CPU

You have 2 CPUs and 200 processes. How does it look as if all of them run?

1. The kernel lets a process run for a few milliseconds.
2. Then it stores the registers of this process and loads those of the next one. This is a **context switch**.
3. A process that waits (for a disk, the network, a key) is not in the queue at all. Most processes wait most of the time.

There are two kinds of switches, and they tell you something:

```bash
grep ctxt /proc/PID/status
```

| Line | Means |
| --- | --- |
| `voluntary_ctxt_switches` | The process gave up the CPU itself, because it waited. Typical for a web server |
| `nonvoluntary_ctxt_switches` | The kernel took it away. If this grows fast, the process wants more CPU than it gets |

A process can be tied to certain CPUs. `taskset -c 0,1 COMMAND` starts it there, and `taskset -cp PID` shows the present
state:

```console
$ taskset -cp $$
pid 7781's current affinity list: 0,1
```

`chrt -p PID` shows the scheduling class. Nearly everything is `SCHED_OTHER`. A real-time class such as `SCHED_FIFO` always
goes first. A real-time program with an endless loop can block a CPU, so use it only when you know why.

### When a program crashes: core dumps

A program that reads memory which does not belong to it gets the signal `SIGSEGV`. The kernel ends it, and can save its
memory in a file, the **core dump**. On Ubuntu 26.04, systemd collects these files:

```console
$ ./crash
Segmentation fault         (core dumped) ./crash
$ echo $?
139
$ coredumpctl list
TIME                         PID  UID  GID SIG     COREFILE EXE                                  SIZE
Tue 2026-12-22 14:31:43 UTC 5802 1000 1000 SIGSEGV present  /usr/lib/cargo/bin/coreutils/sleep 607.5K
```

1. `139` is 128 + 11, and signal 11 is `SIGSEGV`.
2. `coredumpctl info PID` shows the command, the unit, the package and the last function calls.
3. `coredumpctl debug PID` opens the dump in the debugger `gdb`. There, `bt` prints the way to the crash:

```console
(gdb) bt
#0  0x000056bedf91e159 in save (p=0x0) at cr.c:2
#1  0x000056bedf91e191 in main () at cr.c:3
```

Read it from bottom to top: `main` called `save` with the pointer `0x0`, and line 2 of `cr.c` failed. Even if you
do not write C, this output is exactly what the developers need. The dumps are in `/var/lib/systemd/coredump/`.
They contain the memory of the program, **also passwords and keys**. Treat them as secret.

## Worked example

**Problem:** monitoring reports hundreds of dead processes.

Find who owns them. The parent is what matters:

```console
$ ps -eo ppid=,stat= | awk '$2 ~ /Z/ {print $1}' | sort | uniq -c
    246 4062
```

One process has 246 zombies. Ask systemd what it is:

```console
$ systemctl status 4062
● lab-collector.service - [systemd-run] /usr/bin/python3 /opt/lab-collector/collector.py
     Active: active (running) since Tue 2026-12-22 06:13:03 UTC; 11s ago
      Tasks: 286 (limit: 310)
```

Zombies count as tasks. The service will soon reach 310, and `fork` will fail
inside it. Restarting the service clears them now. The real fix is in the program:
it must call `wait` for its children.

## Demo lab

Files are in
[`labs/linux/05-processes`](https://github.com/prasaisushant/learn/tree/main/labs/linux/05-processes).

1. `./setup.sh && cd ~/lab-proc`.
2. `python3 busy.py &`, then `ps -o pid,stat,pcpu,cmd -p $!`. Expected: state `R`, CPU near 100. Stop it with `kill %1`.
3. `python3 zombie.py 3 &`, then `ps -o pid,stat,cmd --ppid $!`. Expected: three `Z` lines.
4. Try `kill -9` on one of them. Expected: no change. Then `kill %2` or the PID of the parent. Expected: all gone.
5. `sudo ~/learn/labs/linux/05-processes/dstate.sh start`, using your own path to the repo. Expected: a `touch` process in `D`. Read its `/proc/PID/stack`.
6. Watch `/proc/loadavg` for a minute. Expected: the load rises towards 1 while the CPU is idle.
7. `sudo .../dstate.sh stop`, then `./teardown.sh`.

## Exercises

**Recall**

1. What does each of fork, exec and wait do?
2. Which two states does the Linux load average count?
3. What does a zombie still use?

**Apply**

4. List the five processes that use the most memory.
5. Print the full command line and working directory of a PID, using only `/proc`.
6. Start a long job at the lowest priority.

**Troubleshoot**

7. Load is 40 and the CPU is 95% idle. What do you run, in order?
8. A program fails with "fork: Resource temporarily unavailable". What are the causes?
9. `ps` shows an odd command name. How do you find the real program?

**Design**

10. You run many short child programs from one service. How do you avoid zombies?
11. Which process alerts are useful, and which are noise?
12. When would you choose threads and when processes?

<details>
<summary>Solutions</summary>

1. fork copies the process, exec replaces its program, and wait collects a finished child's status.
2. R and D.
3. A PID and a small record in the kernel.
4. `ps -eo pid,rss,cmd --sort=-rss | head -6`
5. `tr '\0' ' ' < /proc/PID/cmdline; readlink /proc/PID/cwd`
6. `nice -n 19 command`
7. `ps -eo pid,stat,wchan:30,cmd | awk '$2 ~ /^D/'`, then the stack of one of them, then `iostat -x 1`, mounts and `dmesg` for storage errors.
8. The user's process limit (`ulimit -u`), the service's `TasksMax`, or the system limits `pid_max` and `threads-max`. Zombies may have used them.
9. `sudo readlink /proc/PID/exe`, and `/proc/PID/cgroup` for the service.
10. Call `wait` for every child or handle SIGCHLD. In a container, run a small init as PID 1.
11. Useful: D states that last, zombies that keep growing, tasks close to the limit. Noise: load alone, or a few zombies.
12. Threads for shared data and low cost. Processes for isolation: one crash does not end the others, and they can run as different users.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `sudo ./break.sh`.

**What the user reports:** "The server is slow. Monitoring shows hundreds of dead
processes. I looked at `top`, but the busy one is just a kernel thread."

Find both causes and stop them properly.

<details>
<summary>Solution</summary>

1. Zombies: group them by parent as in the worked example. The parent is `collector.py`, in `lab-collector.service`.
2. The "kernel thread" is a disguise. Real kernel threads have parent 2 and no program file. This one has parent 1, and `sudo ls -l /proc/PID/exe` points to Python. `/proc/PID/cgroup` names `lab-indexer.service`.

Stop them through systemd: `sudo systemctl stop lab-collector lab-indexer`. A
plain `kill` could be undone by a restart policy.

On a real server, a process pretending to be a kernel thread is a sign of an
intrusion. Keep the evidence before you stop it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which system call replaces the program but keeps the PID?
- `fork`
+ `execve`
- `wait`
- `exit`
! `fork` creates a process, and `execve` loads another program into it.

? What does `kill -9` do to a zombie?
- Removes it
- Restarts it
+ Nothing
! It has already ended. Only its parent can collect it, or PID 1 after the parent ends.

? The load average is 8 on a machine with 8 CPUs. What can you say?
- It is overloaded
- It is idle
+ Not enough: the tasks may be running, or waiting for a disk
! Linux counts R and D states. Look at which one it is.

? Type the letter of the process state that usually means waiting for storage.
~ D
! Uninterruptible sleep. The process does not react to signals in the meantime.

? A parent ends, but its child is still running. What happens to the child?
- It is killed
+ It keeps running with a new parent
- It becomes a zombie
! PID 1 adopts it, or a nearer process that asked for this role.

? Which nice value gets the most CPU time?
+ -20
- 0
- 19
! A lower value means less "nice" to others.

? Type the path that shows the real program file of process 812.
= /proc/812/exe
! A process can change its displayed name, but not this link.

? Kernel threads have the parent PID ...
- 0
- 1
+ 2
! PID 2 is `kthreadd`.

? Why does the shell fork before it runs `ls`?
- To run `ls` as root
+ Otherwise `ls` would replace the shell
- To make `ls` faster
! `execve` replaces the calling program, so the shell does it in a child.

? Does a process in state `S` add to the load average?
- Yes
+ No
! Only R and D count.
```

## Common mistakes

- **"High load means high CPU."** It also counts D.
- **Trying to kill zombies.** Fix or restart the parent.
- **Reaching for `kill -9` first.** The program cannot clean up. See [Signals](/linux/06-signals/).
- **Trusting the name in `ps`.** A process can change it.

## In production

- **Containers:** the main program is PID 1 in its namespace, so it must collect orphans and handle signals. If it cannot, add an init such as `tini` or `docker run --init`.
- **Kubernetes:** `kubectl exec` starts a new process in the same namespaces. Each pod has a PID limit, and zombies count.
- **Cloud:** stalled network disks appear as D states and a high load.

## Oral questions

1. *What happens when you run a command in a shell?* Strong answer: fork, set up redirection, exec, wait, exit status.
2. *Load is 50 and CPU is idle. Explain.* Strong answer: D state, how to list it, kernel stack, storage as the first suspect.
3. *What is a zombie and is it a problem?* Strong answer: uncollected status, harmless in small numbers, PID or task limits, fix the parent.
4. *Why can't some processes be killed?* Strong answer: D state delays signals, zombies are already dead, PID 1 is protected.
5. *Process or thread?* Strong answer: what is shared, isolation, scheduling, cost.

## Cheat sheet

| Task | Command |
| --- | --- |
| Full tree | `ps -ef --forest` or `pstree -p` |
| Top CPU, top memory | `ps -eo pid,pcpu,cmd --sort=-pcpu \| head`, `--sort=-rss` |
| Processes in D | `ps -eo pid,stat,wchan:30,cmd \| awk '$2 ~ /^D/'` |
| Zombies by parent | `ps -eo ppid=,stat= \| awk '$2 ~ /Z/ {print $1}' \| sort \| uniq -c` |
| Find by name | `pgrep -af NAME` |
| Which service owns a PID | `systemctl status PID` |
| Real program | `sudo readlink /proc/PID/exe` |

## Primary sources

- [`fork(2)`](https://man7.org/linux/man-pages/man2/fork.2.html), [`execve(2)`](https://man7.org/linux/man-pages/man2/execve.2.html), [`wait(2)`](https://man7.org/linux/man-pages/man2/wait.2.html): includes zombies and orphans
- [`ps(1)`](https://man7.org/linux/man-pages/man1/ps.1.html): state codes
- [`proc_loadavg(5)`](https://man7.org/linux/man-pages/man5/proc_loadavg.5.html), [`proc(5)`](https://man7.org/linux/man-pages/man5/proc.5.html)
- [`sched(7)`](https://man7.org/linux/man-pages/man7/sched.7.html): nice values and scheduling
