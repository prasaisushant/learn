---
title: Tracing and kernel tuning
description: How to see what a program asks the kernel to do, and how to change kernel settings with a reason and a record.
sidebar:
  order: 17
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, strace, bpftrace.*

```story
The program says nothing. So you listen at the wall.
`order-sync` has been hanging since eight o'clock. No message, no log. The supplier: "Works here."
You type one short command. A single line appears, and stays: it is trying to reach an address that begins with 192.168. That is no server of the supplier. That is an address in **Tom's old living room**. He had tested it there two years ago and left it in the settings as a second address. This morning, the first one failed.
```

```guess
? A program says only: "startup failed". What is the quickest way to the real reason?
- Install it again
- Read the source code
+ Listen to what it asks the kernel just before
! It wants to open a file, and the kernel says no. The programmer has only not passed this on to you. But whatever it asks the kernel **cannot be hidden**. There you read: which file, and why not. (Only a mistake in its own calculation stays invisible here.)
```

## The basics first

You know: a program must ask the kernel for everything. `strace` stands beside it and writes down every question and every answer:

```scene
title strace stands at the counter and listens
p gear 0,0 "Program" "says nothing"
k shield 100,0 "Kernel"
s eye 50,1.2 "strace" "writes along"
step The program asks: "Open the file app.conf, please." | p>k "open app.conf" blue | hi p
step The kernel answers: "You may not." | k>p "no: EACCES" red | hi k
step The program says to you only: "startup failed". Thank you very much. | | hi p
step But strace has heard both, and writes it down. **The answer is in the last lines.** | p>s "question" gray ; k>s "answer" gray | hi s
```

You need only three ways to use it:

```bash
strace -f ./program             # start it and listen
sudo strace -f -p 1234          # listen to a program that is running (PID 1234)
strace -Z ./program             # show only what fails
```

And three answers explain most of the cases:

```cards
file | ENOENT | It does not exist. Wrong path?
lock | EACCES | It exists, but you may not
phone | ECONNREFUSED | The machine is there, but nobody is at this port
```

:::tip[First visit?]
Read [your first trace](#strace-read-your-first-trace) and [A process that hangs](#a-process-that-hangs). With these two, you solve cases on which others give up. bpftrace and kernel modules are the top floor.
:::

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

### System calls in plain words

A program is like a guest in a restaurant. The guest may think and talk at the table, but may not enter the kitchen. To get food, the guest calls the waiter: "One soup, please." The waiter comes back with the soup, or with "We have none."

- The guest is the **program**.
- The kitchen is the hardware: disks, network, memory.
- The waiter is the **kernel**.
- An order is a **system call**.
- "We have none" is an **error code**.

If a guest leaves the restaurant angry and says only "it was bad", you do not know why. But if you had listened to all orders, you would know. **`strace` listens to the orders.**


**What does a call cost?** The CPU must change from the program to the kernel and back, and the kernel checks each request. One simple call needs well under a microsecond. That is nothing for one call, but a program that reads a file byte by byte makes a million calls for one megabyte. This is why good programs read large pieces at once. A call that must wait for a disk or a network takes much longer, because of the waiting and not because of the change. [How Linux fits together](/linux/21-how-linux-works/) explains the two modes of the CPU.

### strace: read your first trace

```boxes
title Read a line backwards: first the answer, then the question
row
seg openat | 3 the question | blue
seg "/etc/app.conf" | 2 which file | orange | 1.4
seg = -1 EACCES | 1 the answer | red | 1.4
```

The smallest useful example is `cat` with one short file. `strace` prints 148 lines, and these are the last ones:

```console
$ strace cat /etc/hostname
...
openat(AT_FDCWD, "/etc/hostname", O_RDONLY|O_CLOEXEC) = 3
fstat(3, {st_mode=S_IFREG|0644, st_size=4, ...}) = 0
fstat(1, {st_mode=S_IFIFO|0600, st_size=0, ...}) = 0
pipe2([4, 5], O_CLOEXEC)                = 0
fcntl(4, F_SETPIPE_SZ, 1048576)         = 1048576
fcntl(1, F_SETPIPE_SZ, 1048576)         = 1048576
fadvise64(3, 0, 0, POSIX_FADV_SEQUENTIAL) = 0
splice(3, NULL, 5, NULL, 1048576, 0)    = 4
splice(4, NULL, 1, NULL, 4, 0)          = 4
splice(3, NULL, 5, NULL, 1048576, 0)    = 0
close(3)                                = 0
sigaltstack({ss_sp=NULL, ss_flags=SS_DISABLE, ss_size=8192}, NULL) = 0
munmap(0x7d5876e40000, 12288)           = 0
exit_group(0)                           = ?
+++ exited with 0 +++
```

Each line has the form `name(arguments) = result`. The line numbers below count from the first line that you see here:

| Line | In words |
| --- | --- |
| 1 `openat(..., "/etc/hostname", O_RDONLY...) = 3` | "Open this file, only for reading." Answer: "It is number 3." From now on, the program says 3 and not the name. `AT_FDCWD` means: relative paths start in the current directory |
| 2 `fstat(3, ...)` | "What is number 3?" A normal file (`S_IFREG`) with mode 0644 and 4 bytes |
| 3 `fstat(1, ...)` | "What is my output?" A pipe (`S_IFIFO`), because we sent the output to another program |
| 4 `pipe2([4, 5])` | "Give me a pipe." It gets the numbers 4 and 5 |
| 5, 6 `fcntl(... F_SETPIPE_SZ ...)` | "Make the pipes larger, 1 MB" |
| 7 `fadvise64` | "I will read this file from start to end", so that the kernel can read ahead |
| 8 `splice(3, NULL, 5, ...) = 4` | "Move data from 3 to 5." 4 bytes were moved: `lab` and the line end |
| 9 `splice(4, NULL, 1, ...) = 4` | From the pipe to the output. Now you see `lab` |
| 10 `splice(3, ...) = 0` | Once more. **0 means: the end of the file** |
| 11 `close(3)` | "I do not need number 3 any more." |
| 12, 13 `sigaltstack`, `munmap` | Give back memory |
| 14 `exit_group(0)` | End with exit code 0 |

Other programs, and older versions of `cat`, use `read(3, "lab\n", 131072) = 4` and `write(1, "lab\n", 4) = 4` for lines 8 and 9. This is the form that you will see most often: number, data, and the amount.

**The first 130 lines are always similar.** Each program loads its libraries (`libc.so.6`) and prepares its memory. You can skip that part. The interesting part begins with the first file name that you know.

A result of `-1` comes with an error name:

```console
$ strace -Z ls /nope
...
ioctl(1, TCGETS2, 0x7ffcb89176d0)       = -1 ENOTTY (Inappropriate ioctl for device)
statx(AT_FDCWD, "/nope", AT_STATX_SYNC_AS_STAT, STATX_ALL, 0x7ffcb8916ea0) = -1 ENOENT (No such file or directory)
statx(AT_FDCWD, "/nope", AT_STATX_SYNC_AS_STAT|AT_SYMLINK_NOFOLLOW, STATX_ALL, 0x7ffcb8916df0) = -1 ENOENT (No such file or directory)
ls: cannot access '/nope': No such file or directory
+++ exited with 2 +++
```

Three things in this output look strange:

- `ioctl ... ENOTTY` is harmless. `ls` asks "is my output a terminal, and how wide is it?" The answer was "not a terminal", because we sent the output to a file. You will see this in most traces.
- `AT_FDCWD` stands for "start from the current directory".
- The other words in capital letters, such as `AT_STATX_SYNC_AS_STAT`, are options with a name, and `0x7ffc...` is a place in memory. You do not need them. Read the file name and the result.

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
| `-s 200` | Show longer strings. Without it, strace cuts after 32 characters |

Many failed calls are normal. A program tries several places for a library or a
configuration file, and `ENOENT` is the answer for all but one. Look at the **last**
failures before the program gives up.

**The calls that you will meet:**

| Call | In words |
| --- | --- |
| `execve` | Start this program |
| `openat` | Open this file. The result is a number, the file descriptor |
| `read`, `write`, `close` | Use the number |
| `fstat`, `newfstatat`, `statx` | What is this file? Size, owner, mode |
| `mmap`, `brk` | Give me memory, or show me a file as memory |
| `clone`, `fork`, `wait4` | Create a child, wait for it |
| `socket`, `connect` | Open a network connection |
| `bind`, `listen`, `accept4` | Be a server |
| `sendto`, `recvfrom` | Send and receive |
| `poll`, `epoll_wait`, `select` | Wait until one of these files has something for me |
| `futex` | Wait for a lock |
| `exit_group` | The end |

`man 2 openat` explains each of them. Section 2 of the manual is for system calls.

**Which errors mean what:**

| Error | Meaning | First idea |
| --- | --- | --- |
| `ENOENT` | No such file or directory | Wrong path, or a missing library |
| `EACCES` | Permission denied | Modes, ACL, AppArmor or SELinux |
| `EPERM` | Operation not permitted | A missing capability |
| `EMFILE` | Too many open files in this process | `ulimit -n` |
| `ENOSPC` | No space left | Disk, inodes, or inotify watches. **inotify** is a service of the kernel: a program says "tell me when this file changes". Each such order is a watch, and each user may have only a limited number |
| `EADDRINUSE` | Address in use | Another process has the port |
| `ECONNREFUSED` | Connection refused | Nothing listens there |
| `ETIMEDOUT` | No answer | Firewall or routing |
| `EPIPE` | Nobody reads any more | The other end of the pipe has closed |
| `EINTR` | Interrupted by a signal | Normal, the program tries again |
| `EAGAIN` | Try again | There is no data yet, and the program did not want to wait for it (**non-blocking I/O**: the program does other work and asks again later). Normal. For `fork`, it means that a limit was reached |

Attaching to another process needs root, or the same user and permission from Yama
(`kernel.yama.ptrace_scope`, 1 on Ubuntu: only your own children).

:::caution
strace stops the program two times for each call. A busy database can become 10 to 100 times slower. On production, use it for a few seconds, with a filter such as `-e trace=connect`, or use bpftrace.
:::

**Four things that surprise people:**

- **`EINPROGRESS`** after `connect` is no error. The program does not want to wait. It says "begin", and later it asks with `poll` whether the connection is ready. If `poll` returns 0, the time was over and nobody answered.
- **The lowest free number.** `open` always gives the lowest number that is free. If a program closes 1 and then opens a file, this file becomes number 1, its standard output. Redirections in the shell work like this.
- **`passwd` fails under strace.** If a normal user watches a set-UID program, the kernel ignores the special right. Otherwise you could steal the secrets of root. Watch it as root: `sudo strace -u mia passwd`.
- **strace has a price.** It uses the system call `ptrace`, as debuggers such as `gdb` do. With `ptrace`, one process may stop another one and look inside. The kernel stops the program **twice** for each call, at the beginning and at the end. A server in a cluster can miss its regular "I am alive" because of this, and the others throw it out. Be careful in production.

**`EPIPE` in a network service.** The other side has hung up before the answer was written. Some are normal, because people close their browser. Many mean that the clients lose their patience: your answers come too late.

### strace: where is the time?

```console
$ strace -tt -T -e trace=openat,read,write cat /etc/hostname
...
03:10:00.830953 read(3, "# Common strings shared across a"..., 4113) = 4113 <0.000441>
03:10:00.833844 read(3, "", 32)         = 0 <0.000336>
03:10:00.860446 openat(AT_FDCWD, "/usr/share/coreutils/locales/cat/en-US.ftl", O_RDONLY|O_CLOEXEC) = -1 ENOENT (No such file or directory) <0.000551>
03:10:00.909750 openat(AT_FDCWD, "/etc/hostname", O_RDONLY|O_CLOEXEC) = 3 <0.000755>
lab
03:10:00.949020 +++ exited with 0 +++
```

`-tt` prints the time of day at the start of each line, and `-T` the duration in `<...>` at the end, in seconds. A line with `<5.002>` is where your program waited five seconds.

`-c` counts instead:

```console
$ strace -c ls /etc > /dev/null
% time     seconds  usecs/call     calls    errors syscall
------ ----------- ----------- --------- --------- ------------------
 21.55    0.022808         712        32           mmap
 13.49    0.014281        7140         2           munmap
  9.52    0.010081       10081         1           execve
  8.00    0.008471         705        12         1 openat
  6.88    0.007279         454        16           read
  6.62    0.007004         778         9           mprotect
  6.32    0.006689         608        11           close
...
```

| Column | Meaning |
| --- | --- |
| `% time` | The share of the time **in the kernel**, not of the whole time |
| `seconds` | The same in seconds |
| `usecs/call` | Average for one call, in microseconds |
| `calls` | How many |
| `errors` | How many of them failed |
| `syscall` | Which one |

100 000 `read` calls with 1 byte each are a typical finding: the program reads without a buffer.

**`time` as a first question.** Before you use strace, run `time COMMAND`. `real` is the time on the clock, `user` is the CPU time in the program, and `sys` is the CPU time in the kernel for it.

- `real` much bigger than the other two: the program **waits**.
- `sys` much bigger than `user`: it makes very many system calls, for example it writes each byte alone.

### A process that hangs

```scene
title "It hangs" nearly always means: it is waiting for somebody
p sleep 0,0.9 "Program" "asleep"
n server 100,0 "Another server" "connect, read"
l lock 100,0.95 "A lock" "futex, flock"
d disk 100,1.9 "A disk" "state D"
step It waits for an answer from the network. `ss -tnp` tells you from whom. | p>n "hello?" blue | hi n
step It waits for a lock that another program is holding. | p>l "please" orange | hi l
step It waits for a disk that does not answer. Not even `kill -9` helps here. | p>d "data?" red | hi d
```

It uses no CPU, prints nothing, and does not end. It waits for something. For what?

```bash
sudo strace -f -p PID           # which call does it sit in?
sudo ls -l /proc/PID/fd         # what is descriptor 7?
sudo cat /proc/PID/stack        # where in the kernel, for state D
```

| strace shows only | It waits for | Next step |
| --- | --- | --- |
| `read(7, ` | Data from descriptor 7 | `ls -l /proc/PID/fd/7`: a file, a pipe, or a socket? |
| `read(0, ` | **Your keyboard** | It asks a question that you do not see. Common in scripts. Use the option of **that program** that answers "yes", such as `apt install -y`, or give it an empty input with `< /dev/null` |
| `connect(5, {... sin_port=htons(5432) ...` | An answer of a server | Firewall, routing |
| `futex(` | A lock inside the program | A deadlock. This is for the developers |
| `wait4(` | Its child | Look at the child: `pstree -p PID` |
| `epoll_wait(`, `poll(` | The next request | Often **no fault at all**: a server without work |
| `flock(`, `fcntl(... F_SETLKW` | A lock on a file | `lslocks` shows who has it |
| Nothing, not even when it starts | State D, in the kernel | `/proc/PID/stack`, `dmesg` |

**Reading an address in strace.** A line such as
`connect(5, {sa_family=AF_INET, sin_port=htons(5432), ...}` means: connect descriptor 5 to port 5432.
`htons` only describes how the number is stored. If nothing follows, the program waits for an answer.

An example with `sleep`:

```console
$ sudo cat /proc/1669/stack
[<0>] hrtimer_nanosleep+0x8b/0x110
[<0>] common_nsleep+0x34/0x70
[<0>] __x64_sys_clock_nanosleep+0xee/0x190
[<0>] x64_sys_call+0x2375/0x2390
[<0>] do_syscall_64+0x105/0x580
[<0>] entry_SYSCALL_64_after_hwframe+0x76/0x7e
```

Read a stack from top to bottom: the first line is where it is now, and the lines below say how it got there. You do not need to know these functions. Words such as `nfs`, `ext4`, `tcp` or `nanosleep` in them are the hint: here it just sleeps.

If it is a socket, `sudo ss -tnp | grep pid=PID` shows the other side.

### `/proc/PID`: everything about one process

Each process has a directory with its data. Most tools only read it and print it nicely. So it also helps you in a small container without tools:

| File | Contains |
| --- | --- |
| `cmdline` | The complete command, with zero bytes between the words: `tr '\0' ' ' < cmdline` |
| `environ` | Its environment at the start, the same way |
| `cwd`, `exe`, `root` | Links to its directory, its program, and its `/` |
| `fd/` | Its open files, one link each |
| `fdinfo/3` | The position in the file. Look two times: does it move? |
| `status` | State, users, memory, threads, signals |
| `limits` | Its limits |
| `maps` | Its memory areas and libraries. `(deleted)` after a library means: updated, but not yet restarted |
| `mounts`, `ns/`, `cgroup` | What it sees, and to which group it belongs |
| `io` | Bytes that it has read and written |
| `stack`, `wchan`, `syscall` | Where it waits in the kernel |
| `oom_score` | How likely it is to be killed first |

`lsof` shows the open files with more detail:

```console
$ lsof -p 1669
COMMAND  PID    USER  FD   TYPE DEVICE SIZE/OFF   NODE NAME
sleep   1669 student cwd    DIR  253,1     4096 250881 /home/student
sleep   1669 student rtd    DIR  253,1     4096      2 /
sleep   1669 student txt    REG  253,1 11807104   4421 /usr/lib/cargo/bin/coreutils/sleep
sleep   1669 student mem    REG  253,1  2190608   5422 /usr/lib/x86_64-linux-gnu/libc.so.6
sleep   1669 student   0r   CHR    1,3      0t0      5 /dev/null
sleep   1669 student   1w  FIFO   0,16      0t0  16652 pipe
sleep   1669 student   2w  FIFO   0,16      0t0  16653 pipe
```

| Column | Meaning |
| --- | --- |
| `COMMAND`, `PID`, `USER` | The process |
| `FD` | `cwd` current directory, `rtd` root directory, `txt` program code, `mem` library, or a number with `r` (read), `w` (write), `u` (both) |
| `TYPE` | `REG` file, `DIR` directory, `CHR` character device, `FIFO` pipe, `IPv4`, `unix` |
| `DEVICE` | Numbers of the disk |
| `SIZE/OFF` | Size, or position in the file |
| `NODE` | Inode, or the protocol for a socket |
| `NAME` | The file, or the two ends of the connection |

`sudo lsof FILE` asks the other way round: who has this file open? `sudo lsof -i :443` does the same for a port, and `sudo lsof +L1` finds deleted files that are still open.

**Two writers, one file.** Each `open` has its own place in the file. If two programs open the same log, each writes at its own place, over the lines of the other. With `O_APPEND` (this is what `>>` does), each write goes to the present end. So logs are always opened this way.

**How much did it read?** `sudo cat /proc/PID/io`:

| Line | Counts |
| --- | --- |
| `rchar`, `wchar` | All bytes that the program read and wrote, also from the cache and from pipes |
| `read_bytes`, `write_bytes` | Only what really came from the disk or went there |

If `rchar` is huge and `read_bytes` is small, the cache does good work.

**In `lslocks`**, `WRITE` is an exclusive lock and `READ` a shared one. A star, `WRITE*`, means: this process is still **waiting** for it.

**Read `maps`.** The columns are explained on the [memory page](/linux/23-memory/#every-line-of-procmeminfo-that-you-need). One pattern is worth knowing: `rwxp` **without** a file. This is memory that can be written and executed. Attackers like it. But programs that build code while they run, such as Java or a browser, need it too.

### bpftrace: watch the whole system

```boxes
title One line of bpftrace is one sentence
row
seg event | whenever this happens ... | blue
seg /filter/ | ... and this is true ... | orange
seg { action } | ... do that | green
```

`strace` watches one program and slows it down. **eBPF** is another way: you give the kernel a tiny program, and it runs at a certain event, for all processes. Before it starts, the kernel checks that it is safe: it cannot crash, and it ends. This is why it can be used on a busy server. `bpftrace` is a short language for it.

Every program has the form **`event /filter/ { action }`**. Which programs open files, and how often?

```console
$ sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat { @[comm] = count(); } interval:s:4 { exit(); }'
Attached 2 probes
@[bpftrace]: 1
@[bash]: 6
@[cat]: 36
@[ls]: 37
@[sleep]: 44
```

A **probe** is a place in the kernel or in a program where you attach your own small program. "Attached 2 probes" means that both parts of our line, the event and the timer, are active.

| Part | Meaning |
| --- | --- |
| `tracepoint:syscalls:sys_enter_openat` | The event: any process calls `openat` |
| `@[comm]` | A table. The key is `comm`, the name of the program |
| `count()` | Add one |
| `interval:s:4 { exit(); }` | After 4 seconds, stop |
| The result | bpftrace prints all tables at the end, with the largest number last |

Every new program. This finds a cron job or a script that starts something for a fraction of a second, too short for `top`:

```console
$ sudo bpftrace -e 'tracepoint:sched:sched_process_exec { printf("%-6d %-12s %s\n", pid, comm, str(args.filename)); } interval:s:2 { exit(); }'
Attached 2 probes
2026   cat          /usr/bin/cat
2027   ls           /usr/bin/ls
2028   sleep        /usr/bin/sleep
2029   cat          /usr/bin/cat
2030   ls           /usr/bin/ls
2031   sleep        /usr/bin/sleep
```

In `%-6d` and `%-12s`, the number is the width of the column, and `-` puts the text on the left side of it.

`printf` prints a line: `%d` is a number, `%s` a text, and `\n` a new line. `args.filename` is a value of this event, and `str()` turns an address into text.

How long do reads take? This one measures the time between start and end of each call. It is one long line, so read it in four parts first:

1. **When a `read` starts:** `@s[tid] = nsecs` writes down the time, in a list with one place for each thread (`tid`).
2. **When a `read` ends:** if there is a start time for this thread, take the time now minus the start time, divide by 1000 to get microseconds, and put it into the histogram `@us`. Then delete the start time.
3. **After 3 seconds:** `exit()`.
4. **At the very end** (`END`): `clear(@s)` empties the list of start times, so that it is not printed.

```console
$ sudo bpftrace -e 'tracepoint:syscalls:sys_enter_read { @s[tid] = nsecs; } tracepoint:syscalls:sys_exit_read /@s[tid]/ { @us = hist((nsecs-@s[tid])/1000); delete(@s, tid); } interval:s:3 { exit(); } END { clear(@s); }'
Attached 4 probes
@us:
[8, 16)                1 |@                                                   |
[16, 32)               7 |@@@@@@@@                                            |
[32, 64)              18 |@@@@@@@@@@@@@@@@@@@@@@                              |
[64, 128)             42 |@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@|
[128, 256)            25 |@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@                      |
[256, 512)            24 |@@@@@@@@@@@@@@@@@@@@@@@@@@@@@                       |
[512, 1K)              2 |@@                                                  |
[1K, 2K)               3 |@@@                                                 |
[2K, 4K)               1 |@                                                   |
[4K, 8K)               0 |                                                    |
[8K, 16K)              0 |                                                    |
[16K, 32K)             0 |                                                    |
[32K, 64K)             1 |@                                                   |
```

| Part | Meaning |
| --- | --- |
| `@s[tid] = nsecs` | At the start, note the time for this thread |
| `/@s[tid]/` | A filter: only if we have seen the start |
| `hist(...)` | A histogram. Each line is a range, and each `@` stands for calls |
| `[64, 128)` | From 64 up to, but not including, 128 microseconds. `K` is 1024 here, because each range is twice as large as the one before |

A histogram shows what an average hides: most reads need 64 to 512 microseconds, and one needed more than 32 milliseconds. It had to wait for something.

`sudo bpftrace -l 'tracepoint:syscalls:*open*'` lists events. `sudo bpftrace -lv EVENT` shows its `args`. The package `bpfcc-tools` contains finished tools: `sudo execsnoop-bpfcc` (new programs), `opensnoop-bpfcc` (opened files), `tcpconnect-bpfcc` (outgoing connections), `biolatency-bpfcc` (times of the disk).

**Kinds of probes.** So far we used tracepoints and a timer. There are more:

| Probe | Where it sits | Use it when |
| --- | --- | --- |
| `tracepoint:...` | A place that the kernel developers have prepared | First choice, because it stays the same in new kernels |
| `kprobe:FUNCTION`, `kretprobe:FUNCTION` | The start or the end of any function inside the kernel | There is no tracepoint. It can break with a new kernel |
| `uprobe:PROGRAM:FUNCTION` | The start of a function in a normal program or library | You want to look into an application |
| `profile:hz:99` | 99 times each second on each CPU | Where is CPU time spent? |

`kstack` and `ustack` are the list of functions that led to this place, in the kernel or in the program. `@[kstack] = count()` therefore answers "who calls this so often?".

If a container or a cloud machine refuses with `Operation not permitted`, it lacks the capability `CAP_BPF`.

**Who writes how much?** At the end of a system call, `args.ret` is its result. For `write`, this is the number of bytes, or a negative error:

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_exit_write /args.ret > 0/ { @[comm] = sum(args.ret); }'
```

`/args.ret > 0/` is a filter: only calls that worked. `sum()` adds up the bytes for each program name (`comm`). Stop it with Ctrl+C, and it prints the list.

**Be careful on a busy server.** Let the kernel count (`count()`, `hist()`), and print only the result. A line for each event can mean 200,000 lines per second. This costs much CPU time, and events get lost. Filter early, and stop after some seconds.

**Two hills in a histogram** mean two kinds of work, for example answers from the cache and answers from the real disk. The average lies in the valley between them, and describes no real request.

**More ready tools of the collection `bcc`:**

| Tool | Shows |
| --- | --- |
| `tcpretrans` | Each network packet that must be sent again |
| `biosnoop` | Each request to a disk, with its time |
| `runqlat` | How long programs wait for a CPU |

**eBPF is not only for watching.** Cilium and XDP use it for fast networks, and Falco and Tetragon for security: they see, or prevent, suspicious actions.

### Open file limits

*For services and logins, the limit comes from another place than your shell: see [Limits come from three places](#limits-come-from-three-places).*

```guess
? A web server works perfectly. On the day of the big sale, it suddenly says: `Too many open files`. But it has only ten files. What else does it count?
- Deleted files
+ Every visitor
- The files of all other programs
! For Linux, a connection is a file, too. 1024 is a common soft limit, so with a bit more than 1000 visitors, it is over. This is a fault that you **never** see in a test, and always on the best day of the year.
```

Why are there limits? A program with a bug that opens files and never closes them would use up a table that everybody needs. So each process has a maximum.

| Level | Where | Error when reached |
| --- | --- | --- |
| One process, soft limit | `ulimit -n`, usually 1024 | `EMFILE` |
| One process, hard limit | `ulimit -Hn` | The soft limit cannot go higher |
| A service | `LimitNOFILE=` in the unit | `EMFILE` |
| The whole system | `fs.file-max` | `ENFILE` |

The **soft** limit is the one that counts. A process may raise its own soft limit up to the **hard** limit. Only root can raise the hard one.

`ulimit -a` shows all limits of your shell:

```console
$ ulimit -a
real-time non-blocking time  (microseconds, -R) unlimited
core file size              (blocks, -c) unlimited
data seg size               (kbytes, -d) unlimited
scheduling priority                 (-e) 0
file size                   (blocks, -f) unlimited
pending signals                     (-i) 8682
max locked memory           (kbytes, -l) 8192
max memory size             (kbytes, -m) unlimited
open files                          (-n) 1024
pipe size                (512 bytes, -p) 8
POSIX message queues         (bytes, -q) 819200
real-time priority                  (-r) 0
stack size                  (kbytes, -s) 8192
cpu time                   (seconds, -t) unlimited
max user processes                  (-u) 8682
virtual memory              (kbytes, -v) unlimited
file locks                          (-x) unlimited
```

| Line | Limits |
| --- | --- |
| `core file size` | Size of a core dump, the memory of a crashed program as a file. 0 means none |
| `data seg size`, `virtual memory` | Memory of one process |
| `file size` | The largest file that it can write |
| `max locked memory` | Memory that the program may lock, so that it is never swapped |
| **`open files`** | File descriptors, also sockets and pipes |
| `stack size` | Memory for function calls. Endless recursion ends here |
| `cpu time` | Seconds of CPU time, then it is killed |
| **`max user processes`** | Processes and threads **of this user**, not of this shell. When reached: `fork: Resource temporarily unavailable` |
| `scheduling priority`, `real-time priority` | How far a normal user may raise the priority. 0 means not at all |
| `pending signals` | Signals that wait for delivery, for this user |
| `max memory size` | Has no effect on Linux today. Limit memory with a [control group](/linux/15-cgroups/) |
| `pipe size` | Not a limit that you can change here, only information |
| `POSIX message queues` | Memory for one kind of message between programs. Rarely used |
| `file locks` | Has no effect on Linux today |

The letter in the brackets is the option: `ulimit -u` shows only that one. In `/proc/PID/limits`, you see the limits that really apply to a running process, with a column for the soft and one for the hard limit.

**Leak or real need?** Count twice with some minutes between: `sudo ls /proc/PID/fd | wc -l`. If the number only grows, the program forgets to close, and a higher limit only delays the problem. If it goes up and down with the traffic, raise the limit.

**The whole machine.** The limits above are for one process. There is also a count for everything together:

```console
$ cat /proc/sys/fs/file-nr
1621    0       9223372036854775807
```

The first number is what is open now, and the last is the limit. The middle one is always 0 today. Here the limit is so high that nobody will reach it.

**Locked memory.** Some programs (databases, Elasticsearch, Vault) want to forbid that their memory goes into the swap. The limit for this is `LimitMEMLOCK=` in the unit.

**Who reads `/etc/security/limits.conf`?** The PAM module `pam_limits.so`, in a `session` line. This is why the file counts only for logins, and not for services of systemd.

**The stack of a service.** Each thread has a stack for its function calls. The limit is usually 8 MiB. If a program calls itself too deep, it ends with `SIGSEGV`. For a service, set `LimitSTACK=16M` in the unit. This helps for a while. Often the program calls itself without end, and then a larger stack only hides it until the memory is full. The real repair is in the program: a loop instead of calls, or a limit for the depth.

**The highest limit for one process** is `fs.nr_open`. Also root cannot go higher. The kernel begins with 1048576, but systemd raises it at the start. (We saw 2147483584.) `fs.file-max` is the total for the whole machine.

**`Too many open files`, but `lsof` shows only few?** It can also come from watching directories. `fs.inotify.max_user_instances` (128 on our machine) limits how many watchers one user may have. Raise it in a file in `/etc/sysctl.d/`.

**Old programs with `select()`** can only handle numbers below 1024, whatever limit you set. The program must be changed (`poll` or `epoll`), or you start several of them.

**nginx has its own limit.** `worker_processes auto` starts one worker for each CPU. `worker_connections` is the largest number of connections for **one** worker. If nginx passes requests on to another server, each visitor needs two. When you raise it, also raise `worker_rlimit_nofile`.

### sysctl: settings of the kernel

The kernel has more than 1000 settings. Each one is a file below `/proc/sys`, and `sysctl` is a comfortable way to read and write them. A point in the name is a directory: `vm.swappiness` is `/proc/sys/vm/swappiness`.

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
| `kernel.panic` | Restart after a [kernel panic](/linux/10-boot/), in seconds. 0 means to stand still | Servers without anybody nearby |

**Rules for tuning.** Measure first. Change one value. Measure again. Write down the
reason next to the setting. Remove it if nothing improved. The defaults of a current
kernel fit most servers, and old advice from the internet can make things worse.

**Which files are read?**

| Command | Reads |
| --- | --- |
| `sudo sysctl -p` | **Only** `/etc/sysctl.conf`. On Ubuntu 26.04 this file does not even exist, so you get `No such file or directory` |
| `sudo sysctl -p FILE` | Only this file |
| `sudo sysctl --system` | All directories, like at the start of the machine |

So if you wrote a file into `/etc/sysctl.d`, `sysctl -p` does not see it. Use `--system`.

**The same name replaces.** If `/etc/sysctl.d` and `/usr/lib/sysctl.d` both have a file `50-default.conf`, only the one in `/etc` is read, and the other one not at all. This rule is the same for units of systemd and for tmpfiles.d.

**What after an error in the kernel?** `kernel.panic_on_oops = 1` turns an error that the kernel would survive into a full stop. With `kernel.panic = 10`, the machine restarts after 10 seconds. The gain: nothing goes on with a damaged kernel. The price: more restarts, perhaps again and again.

**Who changed this file?** `inotifywait -m DIR` (package `inotify-tools`) reports at once **what** happens in a directory. It never says **who** did it. For that, use an [audit rule](/linux/26-hardening/#8-record-what-happens) or bpftrace.

**The file is ignored, without a message.** In `/etc/sysctl.d`, only names that end in `.conf` are read. A file `90-tuning` does nothing. The same is true for `/etc/modules-load.d` and `/etc/modprobe.d`.

**Panic instead of the OOM killer.** With `vm.panic_on_oom = 1`, the kernel does not choose a victim when the whole machine has no memory left. It panics. With `kernel.panic = 10`, it restarts after 10 seconds. This is useful in a cluster, where another server takes over at once. If only one group reaches its limit (`MemoryMax=`), nothing panics.

**`cannot stat /proc/sys/...: No such file or directory`.** The running kernel does not have this setting. There are three usual reasons: a typing error, a module that is not loaded yet (such as `nf_conntrack`), or an old guide. The famous `net.ipv4.tcp_tw_recycle` no longer exists since kernel 4.12, because it broke connections of people behind the same router. Delete such lines.

**`somaxconn` alone may change nothing.** How many finished connections may wait for the program? The **smaller** of two numbers counts: `net.core.somaxconn`, and the number that the program itself gives to `listen()`. So also look for `backlog` in its configuration.

### Kernel log and modules

`sudo dmesg -T` shows kernel messages with readable times. `journalctl -k` shows the same and keeps older boots. Search it for the words `error`, `fail`, `I/O`, `segfault`, `oom` and `link`.

A message such as this one is written when a program crashes:

```text
app[4211]: segfault at 0 ip 00005581c0f2a13b sp 00007ffd2e0c1f40 error 4 in app[5581c0f2a000+1000]
```

| Part | Meaning |
| --- | --- |
| `app[4211]` | The program and its PID |
| `segfault at 0` | It wanted to use the address 0. A very small address is typical when a pointer was never set |
| `ip 0000...` | "Instruction pointer": where in the code it happened |
| `sp 0000...` | "Stack pointer": where its stack was. Only for developers |
| `error 4` | How it wanted to use the address. 4: reading, 6: writing (both from a normal program). 20 or 21: it tried to run something that is not code |
| `in app[START+SIZE]` | The file with the code. A library here, such as `libssl.so.3`, does not mean that the library is guilty. It may have received a wrong value |

`ip` minus `START` is the place inside this part of the file. Developers can turn it into a line of the source code.

After a **kernel panic**, `dmesg` is empty, because it starts new with each boot. Some machines keep the last messages in a small memory of the firmware. systemd copies them to `/var/lib/systemd/pstore/` at the next boot. For more, there is kdump. See the [boot page](/linux/10-boot/).

`coredumpctl list` shows stored crashes, and `coredumpctl info` the last one with its stack.

**Old messages are missing in `dmesg`.** The kernel keeps its messages in a ring of a fixed size. When it is full, the newest overwrites the oldest. The journal copies them in time: `journalctl -k -b` shows all since the boot.

### Kernel modules

```scene
title The kernel fetches a tool only when it needs it
d disk 0,0.6 "USB stick" "plugged in"
k shield 50,0.6 "Kernel" "I do not know this"
m tool 100,0.6 "Module" "usb-storage"
step A new device: "Hello, I am a USB stick." | d>k "hello" blue | hi d
step The kernel looks in the tool cupboard and fetches the right module. | k>m "fetch" orange ; m>k "loaded" green | hi m
step Now both understand each other. | k>d "welcome" green | hi k
```

**In plain words:** the kernel is a workshop. It does not keep every tool on the table. A **module** is a tool from the cupboard: the kernel loads it when it is needed, and it can be put back. Most modules are drivers. `lsmod` shows what is loaded:

```console
$ lsmod
Module                  Size  Used by
ppdev                  24576  0
qrtr                   53248  2
kvm_amd               262144  0
ccp                   192512  1 kvm_amd
```

`Size` is in bytes. `Used by` is the number of users, and then the modules that need it. If it is not 0, you cannot remove the module.

```console
$ modinfo dm_crypt
filename:       /lib/modules/7.0.0-48-generic/kernel/drivers/md/dm-crypt.ko.zst
license:        GPL
description:    device-mapper target for transparent encryption / decryption
depends:        
name:           dm_crypt
vermagic:       7.0.0-48-generic SMP preempt mod_unload modversions 
...
```

`filename` is the file, `depends` the modules that it needs, and `alias` the hardware for which it is loaded by itself. `vermagic` is the kernel for which it was built.

- `sudo modprobe NAME` loads one with its dependencies, and `sudo modprobe -r NAME` removes it.
- `/etc/modules-load.d/*.conf` loads modules at boot. `/etc/modprobe.d/*.conf` sets options and blocks modules, see below.
- `lspci -k` shows for each device which driver it uses.

**Block a module for good.** For example, nobody should use USB sticks on a server. There are two lines, and they are not equally strong. We tried them with the harmless module `dummy`:

```console
$ echo 'blacklist dummy' | sudo tee /etc/modprobe.d/lab.conf
$ sudo modprobe dummy; lsmod | grep ^dummy
dummy                  16384  0
$ sudo modprobe -r dummy
$ echo 'install dummy /bin/false' | sudo tee /etc/modprobe.d/lab.conf
$ sudo modprobe dummy; lsmod | grep ^dummy
modprobe: ERROR: Error running install command '/bin/false' for module dummy: retcode 1
modprobe: ERROR: could not insert 'dummy': Invalid argument
```

- **`blacklist NAME`** stops only the **automatic** loading, when the kernel sees a device and looks for a driver. Somebody can still load it by hand, and so can another module that needs it.
- **`install NAME /bin/false`** says: "to load this module, run this command instead". `/bin/false` does nothing and fails. So `modprobe` can no longer load it.

For USB storage, write both lines with `usb-storage`, and build the [initramfs](/linux/10-boot/#the-initramfs) again, because a copy of these files is in it. If the module is already loaded, remove it with `sudo modprobe -r usb-storage`. Root can still go around this with `insmod`. It stops mistakes and normal users, not an attacker with root.

**Settings of a module.** `modinfo -p` lists them with an explanation, and the values in use are files:

```console
$ modinfo -p loop
max_loop:Maximum number of loop devices
max_part:Maximum number of partitions per loop device (int)
hw_queue_depth:Queue depth for each hardware queue. Default: 128
$ cat /sys/module/loop/parameters/max_loop
8
```

To change one for good, write `options loop max_loop=16` into a file `/etc/modprobe.d/loop.conf`. It counts the next time the module is loaded. If the module is needed early in the boot, build the initramfs again.

**A driver that is not part of the kernel.** A module fits only one kernel version (`vermagic`). After a kernel update, a driver that you built yourself would be missing, and with it perhaps your network card. **DKMS** solves this: it keeps the source code and builds the module again for each new kernel. Packages whose name ends in `-dkms` use it.

We built a very small module this way. It needs two files in `/usr/src/labmod-1.0/`, besides the code itself: a `Makefile`, and this `dkms.conf`:

```text
PACKAGE_NAME="labmod"
PACKAGE_VERSION="1.0"
BUILT_MODULE_NAME[0]="labmod"
DEST_MODULE_LOCATION[0]="/updates/dkms"
AUTOINSTALL="yes"
```

`AUTOINSTALL="yes"` means: build it again for each new kernel.

```console
$ sudo dkms add labmod/1.0
$ sudo dkms install labmod/1.0
...
Signing key: /var/lib/shim-signed/mok/MOK.priv
Public certificate (MOK): /var/lib/shim-signed/mok/MOK.der
...
Building module(s)............................. done.
Signing module /var/lib/dkms/labmod/1.0/build/labmod.ko
Installing /lib/modules/7.0.0-48-generic/updates/dkms/labmod.ko.zst
Running depmod......................... done.
$ dkms status
labmod/1.0, 7.0.0-48-generic, x86_64: installed
$ sudo modprobe labmod
$ sudo dmesg | tail -3
[ 2646.851274] labmod: loading out-of-tree module taints kernel.
[ 2646.853777] labmod: module verification failed: signature and/or required key missing - tainting kernel
[ 2646.870642] labmod: hello
```

What happened?

1. `add` registers the source code, and `install` builds, signs and installs the module. `depmod` updates the list of modules for `modprobe`.
2. Ubuntu created a key and signed the module with it. The kernel does not know this key, so it wrote `verification failed`. Our machine has no Secure Boot, so the module was loaded anyway.
3. With Secure Boot, the same module is **refused**: `Key was rejected by service`. Then the machine must learn the key with `mokutil --import`. (Not the firmware itself keeps this key, but `shim`, the first small program of the boot.) The steps are on the [boot page](/linux/10-boot/).
4. The kernel is now **tainted**. This is only a mark: "something foreign is in here". `cat /proc/sys/kernel/tainted` shows a number, and 0 means clean. Support teams ask for it.

`modinfo labmod` shows who signed it (`signer:`). When a driver is missing after an update, look at `dkms status` first. If the new kernel is not in the list, the build failed, often because the package `linux-headers-generic` is not installed. The log is `/var/lib/dkms/NAME/VERSION/build/make.log`. `sudo dkms remove labmod/1.0 --all` removes everything.

**Never use force.** `Invalid module format` means that the module was built for another kernel. `modprobe --force` loads it anyway. But inside the kernel, everything can change from version to version. A module that puts its hand in the wrong place can crash the machine or destroy data. Build it again for this kernel.

**A user can load modules.** Not directly. But if a program opens a connection of a rare kind, for example `sctp` or `rds`, the kernel loads the module for it by itself. Hardly anybody uses this code, so faults in it stay hidden for a long time, and some of them made a user root. So block what you do not need, in a file in `/etc/modprobe.d/`:

```text
install rds /bin/false
```

"To load `rds`, run `/bin/false`." This always fails.

**An option for a driver that is built in.** Some drivers are not modules but a part of the kernel. For them, `/etc/modprobe.d` does nothing. Write the option on the line of the kernel, with the name in front: `nvme_core.io_timeout=60`.

**`Module ... not found` on Red Hat.** Rare modules are in a package of their own: `sudo dnf install kernel-modules-extra`.

**`modprobe` or `insmod`?** `insmod` is the simple tool. It needs the full path of the file, and it does not look for other modules that are needed first. We tried it with a module that needs others:

```console
$ sudo insmod /lib/modules/7.0.0-48-generic/kernel/fs/btrfs/btrfs.ko.zst
insmod: ERROR: could not insert module ...: Unknown symbol in module
```

`Unknown symbol` means: this module calls functions from another one that is not there. `modprobe btrfs` loads the others first. In the same way, `rmmod NAME` removes exactly one module, and `modprobe -r NAME` also those that nobody needs any more. If you have copied a new `.ko` file into the directory, run `sudo depmod -a`, so that `modprobe` knows it.

**Build a module: the headers must fit exactly.** `/lib/modules/VERSION/build: No such file or directory` means that they are missing. On Ubuntu: `sudo apt install linux-headers-$(uname -r)`. On Red Hat: `sudo dnf install kernel-devel-$(uname -r)`.

**DKMS works in three steps:** `dkms add` makes the source known, `dkms build` builds it for one kernel, and `dkms install` copies the module to `/lib/modules`. `install` also does the step before if it is missing.

### Build your own kernel

*You will hardly ever need this. The distribution builds the kernel for you and brings the security repairs. But it shows how a kernel is made, and some exams ask for it. We did not run this part, because it takes hours on our small machine.*

**In plain words:** the source of the kernel is a very large box of bricks. A file with the name `.config` says for each brick: build it in, make a module out of it, or leave it out. Then `make` builds.

**Before you begin,** look at two things. The build needs about 30 GB of free space (`df -h . /boot`). And **with Secure Boot, your own kernel does not start**, because nobody has signed it (`bad shim signature`). `mokutil --sb-state` says whether it is on. The ways out are on the [boot page](/linux/10-boot/): sign the kernel with your own key, or switch Secure Boot off.

```bash
sudo apt install build-essential flex bison bc libssl-dev libelf-dev libncurses-dev
tar -xf linux-7.0.5.tar.xz                   # from kernel.org
cd linux-7.0.5
cp /boot/config-$(uname -r) .config          # begin with the settings of your present kernel
scripts/config --set-str SYSTEM_TRUSTED_KEYS ""      # these two name files that only Ubuntu has
scripts/config --set-str SYSTEM_REVOCATION_KEYS ""   # without this, make stops at canonical-certs.pem
make olddefconfig                            # new questions get their default answer
make menuconfig                              # change something in a menu
make -j$(nproc)                              # build, with all CPUs
sudo make INSTALL_MOD_STRIP=1 modules_install   # copy the modules to /lib/modules/VERSION
sudo make install                            # copy the kernel to /boot, build the initramfs, write the GRUB menu
sudo reboot
```

`INSTALL_MOD_STRIP=1` leaves out the data for debugging. Without it, the modules take several GB, and the initramfs can fill `/boot`.

In `make menuconfig`, there is a sign in front of each line. `[*]` or `<*>` (in the file: `=y`) means built in. `<M>` (`=m`) means a module. Empty means left out. Built in is needed for things without which the system cannot find its disk, if you use no initramfs.

| Command | What it does |
| --- | --- |
| `make menuconfig` | A menu in the terminal. `xconfig` and `gconfig` are the same with windows |
| `make oldconfig` | Asks only about what is new since your `.config` |
| `make olddefconfig` | The same, but takes the default everywhere |
| `make localmodconfig` | Only the modules that are loaded now. Much faster to build. But the printer that is not plugged in today is missing |
| `make config` | Asks about everything, thousands of questions. Nobody does this |
| `make clean` | Deletes the results, keeps `.config` |
| `make mrproper` | Deletes `.config` as well. Save it before |
| `make bindeb-pkg`, `make binrpm-pkg` | Builds normal packages. You can install them with `apt` or `dnf`, and also **remove** them cleanly |

**The way back.** Leave the old kernel installed. If the new one does not start, choose the old one in the GRUB menu. To remove a kernel that you built yourself, delete its files in `/boot` and its directory in `/lib/modules/`, and then run `sudo update-grub`.

A repair for the source comes as a [patch](/linux/04-packages/#build-a-program-from-its-source): `xz -dc patch.xz | patch -p1`. The source is often in `/usr/src/linux-VERSION`, with a link `/usr/src/linux` to it. In its directory `Documentation`, and on `docs.kernel.org`, all parameters are explained.

### Limits come from three places

| How the program was started | Who sets its open file limit |
| --- | --- |
| Login by SSH or console | `/etc/security/limits.conf`, read by PAM, the part that checks logins |
| A systemd service | `LimitNOFILE=` in the unit. `limits.conf` is **not** read |
| From a script | The script can lower it with `ulimit -n 256` |

What counts in the end is the running process: `grep 'open files' /proc/PID/limits`.

**The format of `limits.conf`.** Each line has four columns: who, which kind, what, how much.

```text
# /etc/security/limits.d/90-app.conf
app       soft    nofile    4096
app       hard    nofile    65536
```

`app` is a user, `@app` would be a group, and `*` is everybody except root. `soft` is the value that counts now, and the user may raise it up to `hard`. `nofile` is the number of open files, and `nproc` the number of processes. It counts from the next login. Test it with `ulimit -Sn` and `ulimit -Hn`.

**Change it while the program runs.** Without a restart:

```bash
sudo prlimit --pid 2031 --nofile=8192:16384      # soft : hard
prlimit --pid 2031 --nofile                      # check it
```

This is good for tonight. Write it into the unit as well, or it is gone after the next restart.

**More about `limits.conf`:**

- `-` in the second column sets the soft and the hard limit together: `render - nofile 65536`.
- The files in `/etc/security/limits.d/` are read **after** it, in the order of their names. But a line for a user beats one for a group (`@app`), and this beats `*`, wherever they stand. Only among lines of the same kind does the last one win. (We tried it: `* hard nofile 65536` in a later file did not change the 4096 of a line for the user.)
- `render - nice -5` allows this user a nice value down to -5. It counts from the next login on.

**Lock memory without root.** A database wants to keep its memory out of the swap, and hits the limit `memlock`. For a service, there are two ways: `LimitMEMLOCK=infinity`, or `AmbientCapabilities=CAP_IPC_LOCK`.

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

### More practice: read the output

1. `strace` ends with `openat(AT_FDCWD, "/etc/app/key.pem", O_RDONLY) = -1 EACCES (Permission denied)`. What is your next command?
2. `ls -l /proc/PID/fd` shows `0 -> /dev/pts/3`, and strace shows `read(0, `. What does the program want?

<details>
<summary>Solutions</summary>

1. `namei -l /etc/app/key.pem`, to see the permissions of the file and of each directory. Then look for a denial of AppArmor or SELinux.
2. It waits for input from your keyboard.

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

1. *A program fails without a useful message. What do you do?* Strong answer: log, exit code, strace with failures only, then the last failed call. ([strace](#strace-read-your-first-trace))
2. *What happens in a system call?* Strong answer: switch to kernel mode, checks, result or error, and what that costs. ([System calls in plain words](#system-calls-in-plain-words))
3. *Compare strace and eBPF tools.* Strong answer: how they work, overhead, safety, when to use each. ([bpftrace](#bpftrace-watch-the-whole-system))
4. *Walk through "too many open files".* Strong answer: which level, `/proc/PID/limits`, a leak or a real need, where to set it. ([Open file limits](#open-file-limits))
5. *How do you decide on a kernel parameter?* Strong answer: symptom, measurement, documentation, one change, measurement, record. ([sysctl](#sysctl-settings-of-the-kernel))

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

```next
You can hear what a program does not say. You will not need the sentence "no idea, there is nothing in the log" any more.
You know the parts, the tools and the traps. Only one thing is missing, and it is what really makes a professional: knowing **what to do first** when everybody is looking at you. The phone rings. It is 3:20 in the morning.
/linux/18-troubleshooting/ | Troubleshooting method
```
