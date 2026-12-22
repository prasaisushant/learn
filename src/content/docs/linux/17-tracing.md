---
title: Tracing and kernel tuning
description: How to see what a program asks the kernel to do, and how to change kernel settings with a reason and a record.
sidebar:
  order: 17
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, strace, bpftrace.*

## Why this matters

A closed-source agent prints "startup failed" and exits. The vendor's support needs
three days. An engineer runs it once under `strace` and sees, in the last ten lines,
that it cannot read one file. A one-minute fix was hidden behind a bad error message.

## Objectives

After this page you can:

- trace the system calls of a program and find the one that explains a failure
- recognise the most common error codes
- count kernel events on a live system with bpftrace
- explain open file limits at every level
- change a kernel setting temporarily and permanently, and know when not to
- read the kernel log and list loaded modules

## Prerequisites

- [Processes](/linux/05-processes/)
- [Performance analysis](/linux/16-performance/)

## Mental model

A program can only compute by itself. For everything else, such as files, network,
memory and new processes, it asks the kernel through a **system call**. If you see the
calls and their results, you see what the program really does.

```mermaid
flowchart LR
  P[Program] -->|"openat, connect, read"| K[Kernel]
  K -->|result or error code| P
  S[strace] -.->|stops the program at each call| P
  B[bpftrace] -.->|small safe program inside the kernel| K
```

`strace` is simple but slows the program down, sometimes many times. bpftrace runs
inside the kernel and costs far less, so it suits busy systems.

## In depth

### strace

```console
$ strace -f -e trace=openat,read lab-app 2>&1 | grep -A2 app.conf
openat(AT_FDCWD, "/etc/lab-trace/app.conf", O_RDONLY|O_CLOEXEC) = 3
read(3, "limit=5\n", 8192)              = 8
read(3, "", 8192)                       = 0
```

The program opened its configuration and got descriptor 3. It read 8 bytes, and then 0
bytes, which means the end of the file.

Each line shows the call, its arguments and the result. A result of `-1` comes with
an error name.

| Option | Effect |
| --- | --- |
| `-f` | Follow child processes. Almost always needed |
| `-p PID` | Attach to a running process |
| `-e trace=file` | Only calls that use a path. Also `network`, `process`, `openat,connect` |
| `-Z` | Only calls that failed |
| `-y` | Show the file behind a descriptor |
| `-T`, `-tt` | Time spent in each call, and the time of day |
| `-c` | A summary of counts and times |
| `-o FILE` | Write to a file |
| `-s 200` | Show longer strings |

Many failed calls are normal. A program tries several places for a library or a
configuration file, and `ENOENT` is the answer for all but one. Look at the **last**
failures before the program gives up.

| Error | Meaning | First idea |
| --- | --- | --- |
| `ENOENT` | No such file or directory | Wrong path, or a missing library |
| `EACCES` | Permission denied | Modes, ACL, AppArmor or SELinux |
| `EPERM` | Operation not permitted | A missing capability |
| `EMFILE` | Too many open files in this process | `ulimit -n` |
| `ENOSPC` | No space left | Disk, inodes, or inotify watches |
| `EADDRINUSE` | Address in use | Another process has the port |
| `ECONNREFUSED` | Connection refused | Nothing listens there |
| `ETIMEDOUT` | No answer | Firewall or routing |
| `EAGAIN` | Try again | Normal for non-blocking I/O, or a limit for `fork` |

Attaching to another process needs root, or the same user and permission from Yama
(`kernel.yama.ptrace_scope`, 1 on Ubuntu: only your own children).

### A process that hangs

```bash
sudo strace -f -p PID           # which call does it sit in?
sudo ls -l /proc/PID/fd         # what is descriptor 7?
sudo cat /proc/PID/stack        # where in the kernel, for state D
```

`read(7, ` without a result, where descriptor 7 is a socket, means that it waits for
another program. `futex(...)` means that it waits for a lock inside itself.

### bpftrace

```bash
# Which programs open files, for 5 seconds
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat { @[comm] = count(); }
  interval:s:5 { exit(); }'
# Every new program, with its parent
sudo bpftrace -e 'tracepoint:sched:sched_process_exec
  { printf("%d %s\n", pid, comm); }'
# Which files are opened
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat
  { printf("%s %s\n", comm, str(args.filename)); }'
```

The pattern is `event /filter/ { action }`. `@[key] = count()` counts by key and prints
the result at the end. `sudo bpftrace -l 'tracepoint:syscalls:*open*'` lists events.

### Open file limits

| Level | Where | Error when reached |
| --- | --- | --- |
| One process, soft limit | `ulimit -n`, usually 1024 | `EMFILE` |
| One process, hard limit | `ulimit -Hn` | The soft limit cannot go higher |
| A service | `LimitNOFILE=` in the unit | `EMFILE` |
| The whole system | `fs.file-max` | `ENFILE` |

A process may raise its own soft limit up to the hard limit. `/proc/PID/limits` shows
the limits that really apply. Settings in `/etc/security/limits.conf` affect login
sessions only, **not** systemd services.

### sysctl

```bash
sysctl vm.swappiness                                         # read
sudo sysctl -w vm.swappiness=10                              # change until reboot
echo 'vm.swappiness = 10' | sudo tee /etc/sysctl.d/90-local.conf
sudo sysctl --system                                         # load all files
```

Files are read in the order of their names, and the last value wins. `sysctl --system`
prints which file sets what.

| Setting | What it does | When to change it |
| --- | --- | --- |
| `net.ipv4.ip_forward` | Forward packets | Routers and container hosts |
| `net.core.somaxconn` | Upper limit of accept queues | Full queues in `ss -ltn` |
| `net.ipv4.ip_local_port_range` | Ports for outgoing connections | Very many connections to one target |
| `vm.swappiness` | How readily the kernel swaps | Databases, after measuring |
| `vm.max_map_count` | Memory areas in one process | Elasticsearch asks for it |
| `fs.inotify.max_user_watches` | File watches for each user | `ENOSPC` from a tool that watches files |
| `kernel.panic` | Restart after a panic, in seconds | Servers without anybody nearby |

**Rules for tuning.** Measure first. Change one value. Measure again. Write down the
reason next to the setting. Remove it if nothing improved. The defaults of a current
kernel fit most servers, and old advice from the internet can make things worse.

### Kernel log and modules

- `sudo dmesg -T` shows kernel messages with readable times. `journalctl -k` shows the same and keeps older boots.
- `lsmod` lists loaded modules, `modinfo NAME` describes one, and `sudo modprobe NAME` loads one with its dependencies.
- `/etc/modules-load.d/*.conf` loads modules at boot. `/etc/modprobe.d/*.conf` sets options and blocks modules.

### Limits come from three places

| How the program was started | Who sets its open file limit |
| --- | --- |
| Login by SSH or console | `/etc/security/limits.conf`, read by PAM, the part that checks logins |
| A systemd service | `LimitNOFILE=` in the unit. `limits.conf` is **not** read |
| From a script | The script can lower it with `ulimit -n 256` |

What counts in the end is the running process: `grep 'open files' /proc/PID/limits`.

**Reading an address in strace.** A line such as
`connect(5, {sa_family=AF_INET, sin_port=htons(5432), ...}` means: connect descriptor 5 to port 5432.
`htons` only describes how the number is stored. If nothing follows, the program waits for an answer.

## Worked example

**Problem:** a program prints only "startup failed".

```bash
strace -f -Z -e trace=file lab-app 2>&1 | tail -5
```

`-Z` keeps only failures, and `tail` shows what happened just before the end. The
harmless `ENOENT` lines come first, and the last one is different:

```text
openat(AT_FDCWD, "/etc/lab-trace/app.conf", O_RDONLY|O_CLOEXEC) = -1 EACCES (Permission denied)
startup failed
+++ exited with 1 +++
```

The program found its file and may not read it. That is a complete diagnosis: file,
operation and reason. `namei -l` on the path then shows which permission is missing.

If the last failure had been `ENOENT`, the question would be which path the program
expected, and why.

## Demo lab

Files are in
[`labs/linux/17-tracing`](https://github.com/prasaisushant/learn/tree/main/labs/linux/17-tracing).

1. `sudo ./setup.sh`, then `lab-app`. Expected: `started with 5 files`.
2. Find where it reads its configuration, without looking at the code:
   `strace -f -e trace=openat lab-app 2>&1 | grep -v ENOENT | tail -8`.
   Expected: a line with `/etc/lab-trace/app.conf`, then five times `/etc/hostname`.
3. `strace -c lab-app`. Expected: a table of calls, with the number of errors.
4. Run the first bpftrace command above in one terminal and `ls -R /etc > /dev/null` in another. Expected: `ls` in the result.
5. `cat /proc/self/limits`. Find "Max open files".
6. `./teardown.sh`.

## Exercises

**Recall**

1. What is a system call?
2. What is the difference between `EACCES` and `ENOENT`?
3. Which file shows the limits of a running process?

**Apply**

4. Find every file that a command tries to open and cannot.
5. Raise the open file limit of a systemd service to 65536.
6. Set a sysctl so that it survives a reboot, and prove which file sets it.

**Troubleshoot**

7. A service logs "Too many open files", although `/etc/security/limits.conf` allows 65536. Why?
8. A process hangs. `strace -p` shows `connect(5, {... sin_port=htons(5432) ...}`, and nothing more. What is wrong?
9. A tool that watches files says "No space left on device", but the disk is half empty. Why?

**Design**

10. When would you use strace on a production system, and when not?
11. How do you manage kernel settings for 100 servers?
12. A colleague wants to copy a list of 40 sysctl values from a blog. What do you say?

<details>
<summary>Solutions</summary>

1. A request from a program to the kernel for something that it cannot do itself.
2. `EACCES`: it exists, but access is refused, or a directory in the path cannot be entered. `ENOENT`: the path, or a part of it, does not exist.
3. `/proc/PID/limits`
4. `strace -f -Z -e trace=openat COMMAND`
5. A drop-in with `[Service]` and `LimitNOFILE=65536`, then a restart.
6. A file in `/etc/sysctl.d/`, then `sudo sysctl --system`, which prints each file as it applies it.
7. That file applies to login sessions through PAM. Services take `LimitNOFILE` from systemd. Check `/proc/PID/limits`.
8. It waits for a TCP connection to port 5432, and nobody answers. A firewall drops the packets, or the host is down.
9. The limit for inotify watches is reached, and the kernel reports it as `ENOSPC`. Raise `fs.inotify.max_user_watches`.
10. For a short time, on one process, when the problem already hurts users or the instance is out of the load balancer. For busy processes use bpftrace or perf.
11. As files in configuration management, in `/etc/sysctl.d`, with a comment for each value, tested on a few servers first.
12. Ask which problem each value solves and how the effect would be measured. Take none of them without an answer.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`. Work as a normal
user, not as root.

**What the user reports:** "`lab-app` only says startup failed. The log is empty."

There are two faults. Do not read the source code. Find both with `strace`.

<details>
<summary>Solution</summary>

1. `strace -f -Z -e trace=file lab-app 2>&1 | tail -3` ends with `openat(..., "/etc/lab-trace/app.conf", ...) = -1 EACCES`. The file has mode 600 and belongs to root. Fix: `sudo chmod 644 /etc/lab-trace/app.conf`.
2. It still fails, and the last failure is now `openat(..., "/etc/hostname", ...) = -1 EMFILE (Too many open files)`. The configuration asks for 2000 files, and `/usr/local/bin/lab-app` sets `ulimit -n 256`. Lower `limit` in `app.conf`, or raise the `ulimit`, depending on what the application needs.

Running as root would have hidden the first fault.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the strace option that follows child processes.
= -f
= --follow-forks
! Without it, you may see only the wrapper script.

? A trace shows many `ENOENT` lines. Is something broken?
- Yes, each one is a missing file
+ Not necessarily, programs try several places
! Look at the last failure before the program gives up.

? Type the name of the error for "too many open files in this process".
~ EMFILE
! `ENFILE` is the limit of the whole system.

? Why is strace risky on a busy database?
- It changes the data
+ It stops the process at every system call
- It needs a restart
! Everything becomes much slower. bpftrace costs far less.

? Where do you put a sysctl setting that must survive a reboot?
- `/proc/sys`
+ A file in `/etc/sysctl.d/`
- `~/.bashrc`
! Load it with `sudo sysctl --system`.

? You raised the limit for open files in `/etc/security/limits.conf`, but the systemd service still has the old one. Why?
- A reboot is missing
+ That file does not apply to services
- The value is too high
! Use `LimitNOFILE=` in the unit.

? Which tool counts events inside the kernel at low cost?
- strace
+ bpftrace
- ps
! It runs a small checked program in the kernel.

? A process hangs in `futex`. What does it wait for?
- The disk
- The network
+ A lock held by another thread or process
! Look at the other threads.

? Which command shows kernel messages with readable times?
- `lsmod`
+ `dmesg -T`
- `uname -a`
! `journalctl -k` also works and keeps older boots.

? `kernel.yama.ptrace_scope` is 1. What can a normal user trace?
- Nothing
- All of their own processes
+ Processes that the tracer started itself
! For others you need root.
```

## Common mistakes

- **Forgetting `-f`** and seeing only the wrapper script.
- **Reading a trace from the top.** Start at the failure and go backwards.
- **Tuning without a measurement before and after.**
- **Leaving `strace` attached** to a production process.

## In production

- **Containers:** many images have no tools. Trace from the host with the PID that the host sees, or use a debug container that shares the PID namespace.
- **Kubernetes:** `kubectl debug -it POD --image=ubuntu --target=CONTAINER`. Tracing needs an extra capability (`SYS_PTRACE`). Some sysctls belong to a namespace and can be set in the pod's `securityContext`. The others belong to the node.
- **Cloud:** managed services do not let you trace. Good logs and metrics must be planned in advance.

## Oral questions

1. *A program fails without a useful message. What do you do?* Strong answer: log, exit code, strace with failures only, then the last failed call.
2. *What happens in a system call?* Strong answer: switch to kernel mode, checks, result or error, and what that costs.
3. *Compare strace and eBPF tools.* Strong answer: how they work, overhead, safety, when to use each.
4. *Walk through "too many open files".* Strong answer: which level, `/proc/PID/limits`, a leak or a real need, where to set it.
5. *How do you decide on a kernel parameter?* Strong answer: symptom, measurement, documentation, one change, measurement, record.

## Cheat sheet

| Task | Command |
| --- | --- |
| Only failed calls | `strace -f -Z COMMAND` |
| Files used by a command | `strace -f -e trace=file COMMAND` |
| Attach | `sudo strace -f -p PID` |
| Where time goes | `strace -c -f COMMAND` |
| Limits of a process | `cat /proc/PID/limits` |
| Number of open files | `sudo ls /proc/PID/fd \| wc -l` |
| All sysctl files | `sudo sysctl --system` |
| Kernel log | `sudo dmesg -T`, `journalctl -k` |

## Primary sources

- [`strace(1)`](https://man7.org/linux/man-pages/man1/strace.1.html), [`syscalls(2)`](https://man7.org/linux/man-pages/man2/syscalls.2.html), [`errno(3)`](https://man7.org/linux/man-pages/man3/errno.3.html)
- [Kernel documentation: sysctl](https://docs.kernel.org/admin-guide/sysctl/index.html) and [Yama](https://docs.kernel.org/admin-guide/LSM/Yama.html)
- [bpftrace documentation](https://github.com/bpftrace/bpftrace/tree/master/docs)
- [`getrlimit(2)`](https://man7.org/linux/man-pages/man2/getrlimit.2.html), `man 5 sysctl.d`
