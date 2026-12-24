---
title: Processes
description: How Linux creates, runs and ends programs, and what states such as D and Z tell you.
sidebar:
  order: 5
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, procps-ng 4.0.4.*

```story
Saturday, 11 o'clock. The queue reaches the door.
The cash desk needs ten seconds for each coffee. "The computer is too slow, buy a new one!" shouts somebody from the queue. You look at beans. The load is 9. That is much. The CPU is doing: **nothing**. 97% bored.
A computer that is overloaded and bored at the same time? You have the queue in front of you, and suddenly you understand it. The barista is not slow. The barista is waiting for the milk.
```

```guess
? The load is 9, and the CPU is almost idle. What are the nine processes doing?
- They are working very slowly
+ They are waiting, usually for the disk or the network storage
- They are broken and must be ended
! In Linux, the load counts not only who works. It also counts who waits for the disk. More CPUs would not make a single coffee faster. Most people learn this only after the new server has arrived.
```

## The basics first

A **program** is a recipe in a book. A **process** is somebody who cooks it right now. Every process has a number, the **PID**, and every process has a parent. So all of them together are a family tree:

```tree
title Everybody has a parent. At the top stands number 1
gear systemd, PID 1 | the first one. The kernel starts it
  gear sshd | waits for visitors
    terminal bash | your shell
      run ps | the command that you have just typed
  gear nginx | the web server
    run nginx worker | serves the guests
  clock cron | the alarm clock
```

### What is it doing right now?

A process is nearly always in one of these states. One letter tells you which one:

```cards
run | R, running | Works, or stands in the queue for the CPU
sleep | S, sleeping | Waits for something, for example for a guest. That is normal: most processes sleep nearly all the time
disk | D, waiting for the disk | Waits so deeply that nobody can wake it
bad | Z, zombie | Has already ended. Only its name still stands in the list
```

You can look at it yourself. The column `STAT` shows the letter:

```bash
ps -eo pid,stat,cmd | head -20
```

### The load is a queue

Imagine a shop with two tills. The load says how many customers are at the tills and in the queue together. With **two** tills, a load of 2 is perfect. With one till, half of the people are waiting. So always divide by the number of CPUs.

There is a third group. Some customers stand at an **empty shelf** and wait for a delivery. They need no till, but the load counts them, too. In Linux, these are processes that wait for a disk (state D). So a load of 9 with empty tills is possible: nine people at the shelf.

```try
load
```

:::tip[First visit?]
Read [ps](#ps-a-photo-of-the-processes), [States](#states-what-is-it-doing) and [The load is high](#the-load-is-high-find-the-reason). With these three, you can find out within one minute why a machine is slow.
:::

## Why this matters

An alert says the load average is 60 on an 8-core server. Someone adds CPUs, and
nothing improves, because the CPUs were almost idle. Sixty processes were waiting
for a storage server that had stopped answering. Process states would have shown
it in one command.

## Objectives

After this page you can:

- explain how `fork`, `exec` and `wait` start and end a program
- explain the states R, S, D, T and Z, and what each needs from you
- explain how the load average is calculated, read it, and find out step by step why it is high
- read every line and column of `ps`, `top` and `htop`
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

### Program and process

A **program** is a file, like a recipe in a book. A **process** is the program while it runs, like the cooking. You can cook the same recipe three times at once, and each time you have your own pot. So `ls` in two terminals means two processes and one program.

Each process has its own:

- number, the **PID**
- memory. Another process cannot touch it by accident. Root, and a debugger of the same user, can read it, and two processes can agree to share a part
- list of open files
- user, group and current directory
- parent, the process that started it (**PPID**)

### Starting a program: fork, exec, wait

```scene
title How a shell starts ls: first a copy, then a new brain
s terminal 0,0.5 "Shell" "PID 100"
c terminal 60,0.5 "Copy" "PID 101"
l gear 100,0.5 "ls" "PID 101"
step **fork:** the shell makes a copy of itself. Now there are two shells. | s>c "copy" blue | hi c
step **exec:** the copy throws its own program away and loads `ls` in its place. The number stays the same. | c>l "becomes ls" orange | hi l
step **wait:** the first shell sleeps and waits for its child. | | hi s
step `ls` is finished and says goodbye with a number: 0. The shell wakes up and shows you the prompt again. | l>c>s "exit 0" green | hi s
```

Linux starts a program in two steps, which looks strange at first. First a process makes a **copy of itself**. Then the copy **becomes** another program.

In plain words: a baker cannot create a cook out of nothing. The baker is copied, and the copy puts on the clothes of a cook and takes the cook's recipe book.

`strace` prints what a program asks the kernel for. `-f` follows children too, and `-e trace=process` keeps only calls about processes.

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

1. **fork** (the `clone` line) copies the shell. The number after `=` is the PID of the child, 3911. Copying is cheap, because both use the same memory until one of them writes to it.
2. **wait** (`wait4`): the parent, 3910, sleeps until a child ends. `<unfinished ...>` means that the call has not returned yet.
3. **exec** (`execve`) replaces the program in the child with `/usr/bin/true`. The PID and the open files stay.
4. **exit** (`exit_group(0)`): the program ends with status 0.
5. The parent's `wait4` returns and gives it the status: `WIFEXITED` says that it ended normally, and `WEXITSTATUS` is the exit code. `SIGCHLD` is the signal "a child has ended". Only now does the kernel remove the entry of the child.

Between fork and exec, the shell can prepare things for the child. This is how `ls > out.txt` works: the child opens `out.txt` as its output, and then becomes `ls`. `ls` knows nothing about it.

**One call, two answers.** `fork()` is called once and returns twice, because afterwards there are two processes. Each gets a different answer, and so it knows who it is:

| Who | Answer |
| --- | --- |
| The child | 0 |
| The parent | The process ID of the child |
| The parent, if it failed | -1. There are too many processes, or no memory |

**What do the two share?** Under `fork` there is a more general system call, `clone`. Its flags say what parent and child have in common: `CLONE_VM` the memory, `CLONE_FILES` the open files, and `CLONE_THREAD` "you belong to the same process". With all of them (and one or two more), the child is a **thread**. A plain fork shares none of these. In `strace` you often see the newest form, `clone3`.

### ps: a photo of the processes

`ps` alone shows only the processes of your terminal. There are two common ways to see all. They come from two old Unix families, so one has a dash and the other does not.

```console
$ ps aux
USER         PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
root           1  5.5  0.5  25136 16600 ?        Ss   02:00   0:25 /usr/lib/systemd/systemd --switched-root --system
root           2  0.0  0.0      0     0 ?        S    02:00   0:00 [kthreadd]
```

`a` means all users, `u` this list of columns, and `x` also processes without a terminal.

**What is a kernel thread?** The names in square brackets are not programs. They are work that the kernel does for itself, and it lets this work take turns like normal processes. `kworker` does small jobs that were put off, `migration` moves tasks between CPUs. PID 2, `kthreadd`, starts them all. They have no memory of their own (`VSZ` and `RSS` are 0), no command line, and no program file:

```console
$ sudo ls -l /proc/2/exe
ls: cannot access '/proc/2/exe': No such file or directory
$ ps --ppid 2 -o user= | sort | uniq -c
    104 root
```

The second command counts the owners of all children of PID 2: every one runs as **root**. So a "kernel thread" that belongs to `www-data`, has another parent, or has a program file is not one. It is a program with a false name.

| Column | Meaning |
| --- | --- |
| `USER` | Who it runs as |
| `PID` | Its number |
| `%CPU` | CPU time divided by its life time. So it is an **average since the start**, not "now". For now, use `top` |
| `%MEM` | `RSS` as a part of the whole memory |
| `VSZ` | Virtual size in KB: all addresses that it reserved. Often huge, and rarely important |
| `RSS` | "Resident set size" in KB: what is really in memory. Shared libraries are counted in every process |
| `TTY` | Its terminal. `?` means none, so it is a service. `pts/0` is an SSH or window session |
| `STAT` | The state. See the next section |
| `START` | When it started, or the date |
| `TIME` | CPU time that it used in total, minutes:seconds. A service can run for a month and have 0:25 |
| `COMMAND` | The command line. `[...]` in brackets: no command line, usually a kernel thread |

```console
$ ps -ef
UID          PID    PPID  C STIME TTY          TIME CMD
root           1       0  5 02:00 ?        00:00:25 /usr/lib/systemd/systemd --switched-root --system
```

`-e` is every process, and `-f` the full format. New here are `PPID` (the parent) and `C` (CPU use in percent, rounded). `--forest` draws the tree.

**Your own columns with `-o`.** This is the best way in scripts and when you search for something:

```bash
ps -eo pid,ppid,user,stat,ni,pcpu,rss,etime,cmd --sort=-pcpu | head
```

| Name | Column |
| --- | --- |
| `pid`, `ppid`, `user` | |
| `stat` | State |
| `ni` | Nice value, see [Priority](#priority-nice) |
| `pcpu`, `rss`, `vsz` | As above |
| `etime` | Time since the start, `days-hours:minutes:seconds` |
| `lstart` | Start with the complete date |
| `wchan:30` | Where in the kernel it sleeps, 30 characters wide |
| `psr` | On which CPU it ran last |
| `nlwp` | Number of threads |
| `cgroup:50` | Its control group, so its service |
| `comm`, `cmd` | Short name, complete command |

`--sort=-rss` sorts by memory. The minus sign puts the biggest first. `-p PID` picks one process, `-C NAME` a name, `-u USER` a user, and `--ppid PID` the children of a process. An `=` after a name (`pid=`) leaves out the heading, for scripts.

To find a process by name, use `pgrep -af nginx`. `-a` shows the command line, and `-f` searches in all of it.

### States: what is it doing?

| State | Meaning | What to do |
| --- | --- | --- |
| `R` | **Running**, or ready and waiting for a free CPU | Normal. Many of them for a long time: too little CPU |
| `S` | **Sleeping** until something happens: data, a timer, a key | Normal. Nearly all processes are here |
| `D` | **Disk sleep**: waits inside the kernel and cannot be disturbed | Normal for milliseconds. If it stays, look at the disk or network storage |
| `T` | **Stopped** by a signal, for example Ctrl+Z. | `kill -CONT` |
| `t` | Stopped by a debugger or by strace | `kill -CONT` does not help. `TracerPid` in `/proc/PID/status` names the process that holds it. End that one |
| `Z` | **Zombie**: finished, but the parent has not collected the status | Fix the parent |
| `I` | Idle kernel thread | Ignore |

In plain words: R is working or standing in the queue for a desk. S is waiting for the phone to ring. D has gone into the cellar to fetch something, and nobody can call them back before they return.

The letters after it:

| Letter | Meaning |
| --- | --- |
| `s` | Session leader, for example a login shell or the main process of a service |
| `l` | Has several threads |
| `+` | In the foreground of a terminal |
| `<` | Higher priority than normal (nice value below 0) |
| `N` | Lower priority than normal (nice value above 0) |
| `L` | Has memory that may not be swapped out |

So `Ss` is a sleeping main process, and `R+` runs in front of you.

### State D, and why kill -9 does not help

A process in `D` does not react to signals, so even `kill -9` waits. The lab freezes a filesystem and then writes to it:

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

`awk '$2 ~ /^D/'` prints lines whose second column begins with D. The kernel stack shows where it waits. Read it from bottom to top: it wanted to open a file, therefore it "wants to write to the mount", and there it waits for a lock. The names are functions of the kernel. The numbers after `+` are the position in the function, and you can ignore them.

When the wait ends, the process handles the waiting signal and disappears. Some waits allow deadly signals. Many waits for a network filesystem are like this. So try `kill -9` **once**. If the process stays, stop trying and repair what it waits for.

**What you do:** not kill the process, but repair what it waits for: the disk, the NFS server (a directory that another server lends over the network), or the iSCSI connection (a disk of another server, used over the network).

**The message `task NAME:2031 blocked for more than 120 seconds`.** The kernel looks regularly for tasks that are in state D for a long time. It writes them into its log, and that is all: nothing is killed. The limit is in `kernel.hung_task_timeout_secs`. So do not look at the program in the message. Look at what it waits for: the disk (`iostat`, errors in `dmesg`) or a network filesystem.

### Zombies

```guess
? In the list stands a zombie. You send it `kill -9`, the strongest signal of all. What happens?
- It disappears
+ Nothing
- The computer becomes faster
! You cannot kill what is already dead. A zombie uses no CPU and no memory. It is only a line in a list that its parent has not collected yet. The question is not "how do I kill it?" but "why does the parent not look after it?"
```

```scene
title A zombie is a parcel that nobody collects
c bad 0,0.5 "Child" "has ended"
k letter 50,0.5 "Kernel" "keeps the note"
p person 100,0.5 "Parent" "should ask"
step The child ends. Its last word is a number, the exit status. | c>k "exit 1" red | hi c
step The kernel keeps this number in the list of processes, until the parent asks. **This is the zombie.** | | hi k
step The parent asks with `wait`. The line disappears. This normally takes no time at all. | p>k "wait" blue ; k>p "exit 1" green | hi p
step But if the parent never asks, the lines become more and more, until no new process can start. | | hi k
```

A process ends. Its exit status must wait somewhere until the parent asks for it. So the kernel keeps a small entry: the zombie. It has no memory, no open files, and uses no CPU.

In plain words: a parcel lies at the post office. The sender is gone. It stays in the list until someone signs for it.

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

1. `<defunct>` is the word of `ps` for a zombie.
2. `kill -9` does nothing, because the program has already ended.
3. Ending the **parent** works. Its children get a new parent (PID 1, or a closer process that asked for this role), which collects them at once.

A few zombies are harmless. Thousands use up PIDs or a service's task limit, and then nothing new can start.

An **orphan** is something else: a **running** process whose parent ended. It gets a new parent too, and it is healthy.

### Load average: what it is

```console
$ uptime
 02:29:25 up 30 min,  1 user,  load average: 4.01, 2.18, 1.84
```

The time, how long the machine has been running, how many users are logged in, and three numbers. They answer: **how many processes wanted to work, on average, in the last 1, 5 and 15 minutes?**

Back to the shop with 2 tills. If nobody stands at the empty shelf, you can read it like this:

- Load 1: one till is free.
- Load 2: both tills are busy, and nobody waits. This is 100%.
- Load 4: two are served, and two wait.

So the number means nothing without the number of CPUs. `nproc` prints it. **Divide: load ÷ CPUs.** Load 4 on 2 CPUs is 2.0, so there are two tasks for each CPU. If all of them want to calculate, that is twice too much. But they may also wait for a disk, see below. Load 4 on 16 CPUs is 0.25, and the machine is nearly idle.

| Load ÷ CPUs | Rule of thumb |
| --- | --- |
| Below 0.7 | Room for more |
| About 1 | Full. New work must begin to wait |
| Above 1, for a long time | Something waits. Find out for what |

**Linux counts two states: R and D.** R wants a CPU. D waits inside the kernel, mostly for a disk. So the load is not only about the CPU. This is different from other Unix systems, and it is the reason for the most common mistake.

**The three numbers together show the direction:**

| Load | Meaning |
| --- | --- |
| `4.0, 2.2, 1.8` | Rising. It began a short time ago |
| `4.0, 4.0, 4.0` | It has been like this for at least 15 minutes |
| `0.5, 3.0, 4.0` | It is over. You are too late, look at the logs |

The file behind it:

```console
$ cat /proc/loadavg
0.55 0.98 1.45 1/173 5388
```

The three averages, then `1/173`: 1 task wants to run now, out of 173 that exist (threads count too). The last number is the newest PID.

```bars
title 4 programs want the CPU, and the machine has 2. What the three numbers show after one minute
Truth | 100 | 4 | red
1 minute | 63 | 2.5 | orange
5 minutes | 18 | 0.7 | blue
15 minutes | 6 | 0.3 | gray
```

### Load average: how it is calculated

It is not a simple average. The kernel does not remember the last minute. Every 5 seconds it counts the tasks in R and D, and mixes this number into the old value:

```text
new = old × 0.92 + active × 0.08        (1 minute)
new = old × 0.983 + active × 0.017      (5 minutes)
new = old × 0.9945 + active × 0.0055    (15 minutes)
```

So the old value fades slowly, and the new one comes in slowly. The factor for 1 minute is e^(-5/60) = 0.92, because 5 seconds of 60 have passed.

**Calculate it once by hand.** The machine is idle (0), and then 4 processes start that need the CPU all the time:

| After | Calculation | 1-minute load |
| --- | --- | --- |
| 5 s | 0 × 0.92 + 4 × 0.08 | 0.32 |
| 10 s | 0.32 × 0.92 + 4 × 0.08 | 0.61 |
| 15 s | 0.61 × 0.92 + 4 × 0.08 | 0.88 |
| 60 s | after 12 such steps | 2.53 |
| 5 min | after 60 steps | 3.97 |

After one minute, the "1-minute average" shows only 63% of the truth, not 100%. After the work ends, it needs just as long to fall.

We measured it on a machine with 2 CPUs. Four endless loops started at second 0:

| Second | 1 min | 5 min | 15 min | What happens |
| --- | --- | --- | --- | --- |
| 0 | 0.59 | 0.98 | 1.45 | Before the start |
| 5 | 0.94 | 1.04 | 1.47 | All CPUs are already 100% busy |
| 15 | 1.57 | 1.18 | 1.51 | |
| 30 | 2.40 | 1.38 | 1.57 | |
| 60 | 3.37 | 1.71 | 1.67 | |
| 120 | 4.01 | 2.18 | 1.84 | |
| 178 | 4.51 | 2.66 | 2.03 | The loops end now |
| 208 | 2.77 | 2.44 | 1.98 | 30 seconds later, the CPU has long been idle |
| 238 | 1.68 | 2.21 | 1.91 | |

Three things to learn from this:

1. **The first minutes lie.** At second 5 the CPUs were already 100% busy, and the load was below 1. And 30 seconds after the end, the load was still 2.77, although nothing was running.
2. The 1-minute value reacts fast, and the 15-minute value hardly moves.
3. The numbers are a little above 4, because the measuring script itself also wants the CPU.

So for "what is happening **now**", do not use the load. Use `vmstat 1` or `top`.

### The load is high: find the reason

```scene
title Two roads. One question decides which one is yours
l bell 0,0.7 "Load is high" "9 on 4 CPUs"
q question 45,0.7 "CPU busy?" "vmstat 1"
b chip 100,0 "Yes: who?" "top"
w disk 100,1.4 "No: who waits?" "state D"
l>q
q>b "busy" orange
q>w "bored" blue
```

Always ask the same questions, in this order.

**Step 1: compare with the CPUs.** `nproc; uptime`. Is load ÷ CPUs above 1?

**Step 2: is the CPU busy or idle?** This question divides everything:

```console
$ vmstat 1 4
procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
 1  0      0 1978212  76820 731648    0    0   415    64 1175    2 37 12 50  1  0  0
 0  0      0 1978212  76820 731648    0    0     0     0  217  107  1  1 98  0  0  0
 0  0      0 1978212  76820 731648    0    0     0     0  200   88  0  1 99  0  0  0
 0  0      0 1978212  76820 731648    0    0     0     0  250  115  1  1 98  0  0  0
$ uptime
 02:33:12 up 33 min,  1 user,  load average: 5.63, 3.23, 2.29
```

`vmstat 1 4` prints one line per second, four times. The first line is the average since the start of the machine, so ignore it. You need only four columns now:

- `r`: tasks that want a CPU (state R)
- `b`: tasks that wait for a disk operation. It does **not** count every task in state D
- `id`: percent of CPU time that was idle
- `wa`: idle, while at least one task waited for a disk

The table explains all columns, to look them up. More is on the [Performance page](/linux/16-performance/).

| Column | Meaning |
| --- | --- |
| `r` | Tasks that run or want to run now. More than your CPUs, for a long time: the CPU is short |
| `b` | Tasks that wait for a disk operation |
| `us`, `sy`, `id`, `wa`, `st` | CPU time in percent: programs, kernel, idle, idle while a disk works, taken away by the host |
| The rest | `swpd` to `cache`: memory in KB. `si`, `so`: swap in and out, where swap is a part of the disk that helps out when memory is short. `bi`, `bo`: blocks from and to disks. `in`, `cs`: **interrupts** (a device says "I have something for you") and **context switches** (the CPU changes from one task to another) per second. `gu`: time for guests of this machine. [Performance](/linux/16-performance/) explains them |

Now read your four columns like this:

| You see | The reason | Go to |
| --- | --- | --- |
| `r` higher than the CPUs, `id` near 0 | **Too much work for the CPUs** | Step 3 |
| `id` high, and `ps` shows tasks in `D` | **Tasks hang in state D**: disk, NFS, a lock in the kernel | Step 4 |
| `id` high, no D states, `r` small | The load is falling and it is over, or many short processes come and go | `uptime` again, `pidstat 1` |
| `st` high | The host of the virtual machine gives you too little CPU | The cloud provider |

The machine above is the trap from the beginning of this page: **the load is 5.63 on 2 CPUs, and the CPU is 98% idle.** Several processes wait for a frozen filesystem (the list in step 4 is shortened). More CPUs would not help.

Look closely: even `b` and `wa` are 0. The kernel counts a task there only if it waits for a real disk operation. Our tasks wait for a lock, and tasks that wait for a dead NFS server are often not counted either. So `vmstat` alone can miss it. **Always check with `ps`** (step 4).

**Step 3, the CPU is busy: who is it?**

```bash
ps -eo pid,stat,ni,pcpu,cmd --sort=-pcpu | head        # or: top, then P
```

Then ask why this program works so much. Is it more requests than usual, an endless loop, or a job that somebody started?

**Step 4, the CPU is idle: who hangs, and where?**

```console
$ ps -eo pid,stat,cmd | awk 'NR==1 || $2 ~ /^D/'
    PID STAT CMD
   5697 Ds   touch /mnt/lab-dstate/blocked
   5745 D    touch /mnt/lab-dstate/x1
   5747 D    touch /mnt/lab-dstate/x3
   5748 D    touch /mnt/lab-dstate/x6
```

`NR==1 ||` keeps the heading. All of them use the same directory, so this is where to search. If the command does not tell you enough, ask where in the kernel they sleep. As root, `ps` can show this in the column `WCHAN` (for a normal user it prints `-`):

```bash
sudo ps -eo pid,stat,wchan:30,cmd | awk 'NR==1 || $2 ~ /^D/'
```

| `WCHAN` contains | It waits for |
| --- | --- |
| `io_schedule`, `folio_wait`, `blk_` | A local disk |
| `nfs`, `rpc_wait` | A network filesystem |
| `rwsem`, `mutex` | A lock that another task holds |
| `jbd2`, `ext4`, `xfs` | The journal of a filesystem |

Next, look at the storage:

| Command | Look for |
| --- | --- |
| `iostat -xz 1 3` | A slow disk. `-x` shows all columns, `-z` leaves out disks without work, `1 3` means every second, three times. Ignore the first report |
| `sudo dmesg -T \| tail` | Disk errors. `-T` prints a readable time |
| `findmnt -t nfs,nfs4` | Network mounts. `-t` selects the type of the filesystem |
| `sudo cat /proc/PID/stack` | The exact place in the kernel |

`iostat` is in the package `sysstat`. In its long line, three columns decide: `r_await` and `w_await` are the milliseconds for one read or write (an SSD needs about 1, a hard disk about 10), `aqu-sz` is how many operations wait in the queue, and `%util` is how much of the time the disk was busy. [Performance](/linux/16-performance/#disk-iostat) explains the rest.

**Step 5: confirm with pressure.** The kernel also measures directly how much time tasks lose by waiting:

```console
$ cat /proc/pressure/cpu
some avg10=0.72 avg60=10.98 avg300=30.27 total=597655599
full avg10=0.00 avg60=0.00 avg300=0.00 total=0
$ cat /proc/pressure/io
some avg10=0.01 avg60=2.57 avg300=1.64 total=36943910
full avg10=0.01 avg60=2.47 avg300=1.57 total=22238038
```

`avg10`, `avg60` and `avg300` are averages over 10, 60 and 300 seconds, and `total` is all waiting time since the start in microseconds. `some avg10=0.72` means that in the last 10 seconds, at least one task had to wait for a CPU during 0.72% of the time. So the CPU is not the problem, whatever the load says. `avg300=30.27` still shows our CPU test from a few minutes ago. `full` means that **all** active tasks waited at the same time. These numbers are often better than the load, because they are in percent and they separate CPU, disk (`io`) and memory. A frozen filesystem as in our lab does not count as `io` pressure, because the tasks wait for a lock and not for a disk.

### top: a film instead of a photo

```boxes
title The third line of top: what does the CPU spend its time on?
row
seg us | your programs | blue
seg sy | the kernel | orange
seg ni | nice programs | gray
seg id | bored | green
seg wa | waits for the disk | red
seg st | stolen by the host | purple
```

`top` shows the processes again every 3 seconds. Here with the four loops:

```console
top - 02:28:17 up 28 min,  1 user,  load average: 2.53, 1.42, 1.58
Tasks: 153 total,   5 running, 148 sleeping,   0 stopped,   0 zombie
%Cpu(s): 98.0 us,  2.0 sy,  0.0 ni,  0.0 id,  0.0 wa,  0.0 hi,  0.0 si,  0.0 st
MiB Mem :   2966.4 total,   2025.5 free,    401.6 used,    700.9 buff/cache
MiB Swap:      0.0 total,      0.0 free,      0.0 used.   2564.8 avail Mem

    PID USER      PR  NI    VIRT    RES    SHR S  %CPU  %MEM     TIME+ COMMAND
   5398 student   20   0    7944   3748   3488 R  51.9   0.1   0:15.03 bash
   5395 student   20   0    7944   3756   3496 R  49.4   0.1   0:14.93 bash
```

**Line 1** is `uptime`. **Line 2** counts the processes by state. **Line 3** is the CPU time in percent, over all CPUs together:

| Value | Time spent |
| --- | --- |
| `us` | In normal programs |
| `sy` | In the kernel: files, network, starting processes |
| `ni` | In programs with low priority (nice above 0) |
| `id` | Idle |
| `wa` | Idle, while a disk had to answer |
| `hi`, `si` | Handling interrupts, for example many network packets |
| `st` | Stolen: the virtual machine wanted to run, and the host did not let it |

**Lines 4 and 5** are the memory. `free` is unused, `buff/cache` holds copies of files and can be given back, and `avail Mem` is what programs can still get. **Look only at `avail Mem`.** The page [Memory](/linux/23-memory/) explains why a small `free` is normal.

**The columns:**

| Column | Meaning |
| --- | --- |
| `PR` | The priority inside the kernel. 20 + nice. `rt` or a negative number: real time |
| `NI` | The nice value |
| `VIRT`, `RES`, `SHR` | Reserved, really in memory, and the part of `RES` that may be shared. In KB |
| `S` | State |
| `%CPU` | Since the last refresh. **100 is one CPU.** So 400 is possible with 4 threads on 4 CPUs |
| `%MEM` | `RES` as a part of all memory |
| `TIME+` | CPU time in total, with hundredths of a second |

Here each loop gets about 50%, because four of them share 2 CPUs. A process at 50% can therefore be a process that wants 100%.

**The keys:**

| Key | Effect |
| --- | --- |
| `P`, `M`, `T` | Sort by CPU, memory, total time (capital letters) |
| `1` | One line for each CPU. This shows a single program that fills one CPU while the others sleep |
| `H` | Show threads |
| `c` | Complete command line |
| `V` | Tree |
| `u` | Only one user |
| `k`, `r` | Send a signal, change the nice value |
| `d` | Another interval in seconds |
| `e`, `E` | Units of the memory in the list, in the header |
| `f` | Choose columns |
| `W` | Save the settings |
| `h`, `q` | Help, quit |

For scripts and tickets, `top` can print plain text:

```bash
top -bn2 -d 2 | awk '/^top -/{n++} n==2' | head -20
```

`-b` prints plain text, `-n2` takes two pictures, and `-d 2` waits 2 seconds between them. **Use only the second one.** The first shows averages since the start. The `awk` part counts the lines that begin with `top -`, and prints from the second one on.

`top -u mia` starts with the processes of one user, and `top -p 2031` with only this one.

### htop

`htop` (`sudo apt install htop`) shows the same with colours, and you can scroll and use the mouse:

```console
    0[||||||                                    10.7%] Tasks: 39, 31 thr, 107 kthr; 2 running
    1[|||                                        3.9%] Load average: 4.17 3.25 2.35
  Mem[|||||||||||||||||||                  248M/2.90G] Uptime: 00:33:58
  Swp[                                          0K/0K]
  [Main] [I/O]
    PID USER       PRI  NI  VIRT   RES   SHR S  CPU%▽MEM%   TIME+  Command
   6177 student     20   0 12524  3436  3028 R   6.8  0.1  0:00.07 tmux capture-pane -p -t h
   6157 student     20   0  8844  4656  3788 R   3.9  0.2  0:00.74 htop -d 10
      1 root        20   0 26056 17400 11876 S   0.0  0.6  1:29.19 /usr/lib/systemd/systemd --switched-root --
    622 root        19  -1 97.7M 17712 16040 S   0.0  0.6  0:15.25 /usr/lib/systemd/systemd-journald
    644 root       -11   0  272M  9616  7544 S   0.0  0.3  0:01.31 /usr/sbin/multipathd -d -s
    652 root        20   0  272M  9616     0 S   0.0  0.3  0:00.00 /usr/sbin/multipathd -d -s
```

| Part | Meaning |
| --- | --- |
| `0[||||||  10.7%]` | One bar for each CPU. Green is normal programs, red the kernel, blue low priority |
| `Mem[...]` | Green is really used, blue buffers, yellow or brown the file cache |
| `Swp[...]` | Swap |
| `Tasks: 39, 31 thr, 107 kthr; 2 running` | Processes, threads, kernel threads, and how many want the CPU |
| `[Main] [I/O]` | Two views. The Tab key changes to the disk view |
| `▽` | The list is sorted by this column |

The columns are the same as in `top`. Keys: F3 searches, F4 filters, F5 shows the tree, F6 selects the column to sort by, F9 sends a signal, F7 and F8 change the nice value, `t` is the tree, `H` hides the threads, and Space marks several processes. htop lists **threads as separate lines** at first. Look at `multipathd` above: in the full list there are 8 lines with the same 9616 KB (here shortened). This is one process with 8 threads, and it uses the memory only once. Press `H`.

### Priority: nice

```fact
The number means how **nice** a process is to the others.
A process with nice 19 lets everybody go first. This is why a **high** number means a **low** priority. Only root may be impolite and go below 0.
```

When several processes want the same CPU, the kernel shares it. The **nice** value changes the shares. It goes from -20 (gets more) to 19 (gets less). "Nice" is meant literally: a high value is friendly to the others.

```console
$ ps -o pid,ni,pri,cls,psr,stat,pcpu,time,cmd -p 6180,6181,6182
    PID  NI PRI CLS PSR STAT %CPU     TIME CMD
   6180  10   9  TS   1 RN   12.5 00:00:01 bash -c while :; do :; done
   6181   0  19  TS   1 R    91.4 00:00:09 bash -c while :; do :; done
   6182   0  19  TS   1 R    92.4 00:00:09 bash -c while :; do :; done
```

`CLS` is the scheduling class (`TS` is the normal one), and `PSR` the CPU. `PRI` is the priority in another scale, where a higher number is better. Look at `NI`, which is easier. The process with nice 10 gets much less, because the others compete with it. Without competition, it would get 100%.

| Command | Effect |
| --- | --- |
| `nice -n 10 COMMAND` | Start with nice 10 |
| `renice -n 5 -p PID` | Change a running process |
| `Nice=10` in a systemd unit | The same for a service |

A normal user can only make a process nicer. Going below 0, or back down, needs root. Each step changes the share by a factor of about 1.25, so ten steps make about 9. For the disk there is `ionice -c 3 COMMAND`: use the disk only when nobody else does. It works only with some I/O schedulers.

`nice COMMAND` without a number starts it with the nice value **10**.

**The same for services.** For the CPU there is `Nice=10` in the unit. For the disk, `IOSchedulingClass=idle` does the same as `ionice -c 3`: the service gets the disk only when nobody else wants it. `IOSchedulingPriority=` is the number inside a class.

**Not allowed, but it runs.** Only root may ask for a number below 0. If a normal user tries, there is a warning, and the command still starts, with the normal value:

```console
$ nice -n -5 echo ran
nice: warning: setpriority: Permission denied
ran
```

**Children take the value of their parent** at the moment when they are started. So `nice -n 15 make` is enough for all its compilers. But `renice -p PID` changes only this one process. Children that already run keep their value. `renice -g NUMBER` changes a whole process group, and `renice -u USER` all processes of a user.

### How the kernel shares the CPU

You have 2 CPUs and 200 processes. How does it look as if all of them run?

1. The kernel lets a process run for a few milliseconds.
2. Then it stores the registers of this process (a few very fast memory places inside the CPU, with the numbers that it is working on) and loads those of the next one. This is a **context switch**.
3. A process that waits (for a disk, the network, a key) is not in the queue at all. Most processes wait most of the time.

**Who is next?** Think of a referee with a notebook. For each task, it writes down how much CPU time the task has had. The task that got **less than its fair share** goes next. The nice value changes how fast the time is counted: for a task with a high nice value, one real second counts as several, so its turn comes less often. The scheduler that does this is called **EEVDF** (before kernel 6.6 it was CFS). Two consequences:

- A task that wakes up after a long wait has had little time, so it goes soon. This is why your shell answers quickly, even next to an endless loop.
- With enough free CPUs, nobody waits, and nice changes nothing.

There are two kinds of switches, and they tell you something:

```console
$ grep ctxt /proc/PID/status           # an endless loop
voluntary_ctxt_switches:	0
nonvoluntary_ctxt_switches:	659
$ grep ctxt /proc/$$/status            # the shell
voluntary_ctxt_switches:	9
nonvoluntary_ctxt_switches:	41
```

| Line | Means |
| --- | --- |
| `voluntary_ctxt_switches` | The process gave up the CPU itself, because it had to wait. Typical for a web server or a shell |
| `nonvoluntary_ctxt_switches` | The kernel took it away. If this grows fast, the process wants more CPU than it gets |

The first process here is one of the endless loops. It never waits, so nearly all its switches are nonvoluntary. The second is the shell that started it.

A process can be tied to certain CPUs. `taskset -c 0,1 COMMAND` starts it there, and `taskset -cp PID` shows the present
state:

```console
$ taskset -cp $$
pid 7781's current affinity list: 0,1
```

`$$` is the PID of your shell.

To change a program that is already running, give the list and the PID. `ps` shows on which CPU it was last (`PSR`):

```console
$ taskset -cp 1 3909
pid 3909's current affinity list: 0,1
pid 3909's new affinity list: 1
```

On a larger machine, `taskset -cp 2,3 4000` ties process 4000 to the CPUs 2 and 3. **A trap:** this moves only **one** thread, the main one. If the program has several [threads](#threads), use `taskset -acp 2,3 4000`. `-a` means all threads. `-c` means that you write CPU numbers as a list, and `-p` that you mean a running process. Without `sudo`, it works only for your own processes. For a service, write `CPUAffinity=2 3` below `[Service]` in its unit. (`AllowedCPUs=` does something similar with the [control group](/linux/15-cgroups/), and the service cannot leave it.)

- **A good reason:** a program with very short answer times keeps its data in the cache of one CPU, and other programs get the other CPUs.
- **The risk:** a tied program must wait when its CPUs are busy, although others have nothing to do. The scheduler can no longer help. So measure before and after, and leave normal services alone.

**Scheduling classes.** The fair referee is only for normal tasks. The column `CLS` shows the class:

```console
$ sudo chrt -r 10 sleep 5 &
$ ps -o pid,cls,rtprio,ni,cmd -C sleep
    PID CLS RTPRIO  NI CMD
  10826  RR     10   - sleep 5
```

| `CLS` | Name | Meaning | Start with |
| --- | --- | --- | --- |
| `TS` | `SCHED_OTHER` | Normal. The nice value counts. Nearly everything | |
| `B` | `SCHED_BATCH` | Normal, for long calculations that nobody watches | `chrt -b 0 COMMAND` |
| `IDL` | `SCHED_IDLE` | Only when nobody else wants the CPU | `chrt -i 0 COMMAND` |
| `FF` | `SCHED_FIFO` | Real time: goes before all normal tasks and runs until it waits | `sudo chrt -f 10 COMMAND` |
| `RR` | `SCHED_RR` | Real time, but tasks with the same priority take turns | `sudo chrt -r 10 COMMAND` |
| `DLN` | `SCHED_DEADLINE` | "I need so much time in each period" | |

`RTPRIO` is the real-time priority, 1 to 99, and higher wins. `chrt -p PID` shows the class of a running process. A real-time program with an endless loop can block a CPU, so use it only when you know why.

**How many CPUs may I use?** Children inherit the CPU list of their parent. `nproc` counts only the allowed ones, while `/proc/cpuinfo` always shows all:

```console
$ taskset -c 0 sh -c 'nproc; taskset -p $$'
1
pid 2623's current affinity mask: 1
```

A program that asks for `nproc` starts the right number of threads.

**The mask.** Without `-c`, `taskset` shows a number in which each bit is one CPU. Bit 0 is CPU 0, with the value 1. Bit 1 is CPU 1, with the value 2. Bit 2 is CPU 2, with the value 4. So a mask of `5` is 4 + 1: CPU 2 and CPU 0.

**A safety rope for real-time tasks.** A real-time task that never ends could block the whole machine. So by default, all of them together get at most 0.95 of each second: `kernel.sched_rt_runtime_us = 950000`. In the rest, you can log in and stop it.

**Why is a change of tasks expensive?** A system call is only a short visit in the kernel, and the same process goes on. At a **context switch**, another process comes. Its registers and its memory table must be loaded. Then the caches of the CPU are full of data that the new one does not need. It works slowly until they are filled again.

### Threads

```boxes
title Two processes are two houses. Two threads are two people in one house
row Process A: one house
seg thread 1 | cooks | blue
seg thread 2 | reads | blue
seg shared memory | one fridge for both | orange
row Process B: another house
seg thread 1 | sleeps | green
seg own memory | its own fridge | orange
```

A process can do several things at once with **threads**. In plain words: processes are separate kitchens, and threads are several cooks in the same kitchen. They share the fridge (memory) and the tools (open files). This is fast, but one cook who sets fire to the kitchen ends the work of all.

```console
$ ps -L -p "$(pidof rsyslogd)" -o pid,tid,nlwp,comm
    PID     TID NLWP COMMAND
   1217    1217    4 rsyslogd
   1217    1283    4 in:imuxsock
   1217    1284    4 in:imklog
   1217    1286    4 rs:main Q:Reg
```

`-L` prints one line for each thread, and `-p` selects the process. `PID` is the process and is the same in all lines. `TID` is the number of the thread, and `NLWP` how many threads the process has: 4. The first thread always has the same number as the process. A program can give each thread its own name, which you see in the last column. Here `in:` marks threads that receive messages, and `rs:` one that writes them.

`ps -eLf` lists the threads of all processes. There the number of the thread is called `LWP`. `/proc/PID/task` has one directory for each. For the kernel, threads and processes are the same kind of thing, a **task**. So threads count in the load and in task limits.

**What do threads share, and what is their own?**

| Shared by all threads | Own for each thread |
| --- | --- |
| Memory, program code | The **stack**: the list of functions that it is in, with their variables |
| Open files, current directory | The registers of the CPU, so also the place in the program where it is now |
| User and rights, signal handlers | Which signals it blocks, its number (`TID`), its nice value |

Why does one bad thread end all? An error such as a **segmentation fault** (the program touched memory that is not its own, see [core dumps](#when-a-program-crashes-core-dumps)) sends a [signal](/linux/06-signals/), and the default action of the signal ends the **process**, not the thread. This makes sense: the memory is shared, so nobody knows what the broken thread has destroyed for the others.

**See threads in the tree.** `pstree -p` prints the number behind each name. Names in braces, such as `{sshd}(812)`, are **threads** of the process in front of them, not processes of their own. `-T` hides them. A line such as `3*[{tokio}]` means three equal ones.

### /proc/PID: everything about one process

The kernel shows each process as a directory. `ps` and `top` only read these files.

| File | Shows |
| --- | --- |
| `cmdline` | The command and its arguments, separated by zero bytes. `tr '\0' ' ' < cmdline` makes it readable. The process can change it |
| `exe` | A link to the real program file. `(deleted)` after it: the file was replaced, for example by an update |
| `cwd` | Its current directory |
| `environ` | The variables that it started with |
| `fd/` | Its open files. 0 is input, 1 output, 2 errors |
| `status` | State, parent, user, memory (`VmRSS`), threads, signals |
| `limits` | Its limits |
| `cgroup` | Its control group, which names the systemd service |
| `io` | Bytes that it read and wrote |
| `stack`, `wchan` | Where it is inside the kernel (root only) |

**The limits:**

```console
$ cat /proc/$$/limits
Limit                     Soft Limit           Hard Limit           Units
Max processes             8682                 8682                 processes
Max open files            1024                 524288               files
```

The **soft** limit applies now, and the process can raise it by itself up to the **hard** limit. "Too many open files" means that the soft limit of open files is reached. For a service, set `LimitNOFILE=` in its unit.

**Who can read what?** Everybody can see the **arguments** of every process with `ps`. The **environment** (`/proc/PID/environ`) can be read only by the same user and by root. So a password in the environment is better hidden than one in the command line. But it is not a safe: every child inherits it, and it can turn up in error reports. A file that only the service may read is better.

In `/proc/PID/status`, `VmHWM` is the largest amount of real memory that the process has ever used (*high water mark*). It answers "was it larger at night?", even if it is small now.

### Which program is it really?

A process can choose the name that `ps` shows. The kernel knows better:

```bash
sudo readlink /proc/PID/exe      # the program file
cat /proc/PID/cgroup             # the service that it belongs to
systemctl status PID             # the same, easier to read
```

Real kernel threads have parent 2 and no program file. If the process belongs to a service, stop the
service with `sudo systemctl stop NAME`. A plain `kill` may only make systemd start it again. The
page [systemd](/linux/07-systemd/) explains services.

### No new process is possible

"fork: Resource temporarily unavailable" means that no new process is allowed. There are
three places to look:

| Limit | Where to see it | How to raise it |
| --- | --- | --- |
| Per user | `ulimit -u` in a shell of that user | A line `mia soft nproc 20000` in `/etc/security/limits.conf` ([the format](/linux/17-tracing/#limits-come-from-three-places)), then log in again. The four words: who, `soft` or `hard` limit, what (`nproc` is the number of processes), how many |
| Per service | `systemctl show NAME -p TasksMax` | `TasksMax=8000` in the unit |
| Whole system | `sysctl kernel.pid_max kernel.threads-max` | `sudo sysctl -w kernel.pid_max=4194304`. To keep it, a line in a file in `/etc/sysctl.d/` |

`sysctl` reads and changes settings of the kernel. `-w` writes a new value, which is gone after a restart.

`ps -L -u mia | wc -l` counts the tasks of a user, threads included. Before you raise a limit, find out **who** makes so many. Often a program is broken, and a higher limit only delays the problem.

Zombies count too, because each one keeps its PID. Missing memory can cause the same message.

### When a program crashes: core dumps

A program that reads memory which does not belong to it gets the signal `SIGSEGV`. The kernel ends it, and can save its
memory in a file, the **core dump**. It is like a photo of the kitchen at the moment of the accident. On Ubuntu 26.04, systemd collects these files:

(To see it, we send this signal to a harmless `sleep` by hand.)

```console
$ sleep 100 & kill -SEGV $!; wait $!
Segmentation fault         (core dumped) sleep 100
$ echo $?
139
$ coredumpctl list | tail -1
Wed 2026-12-23 03:57:06 UTC 10865 1000 1000 SIGSEGV present  /usr/lib/cargo/bin/coreutils/sleep 564.9K
```

1. `139` is 128 + 11, and signal 11 is `SIGSEGV`.
2. In the list: when, which process, which user and group, the signal, whether the file still exists (`present`, or `missing` after cleaning), the program, and the size.
3. `coredumpctl info PID` shows the command, the unit, the package and the last function calls.
4. `coredumpctl debug PID` opens the dump in the debugger `gdb`. There, `bt` (backtrace) prints the way to the crash:

```console
(gdb) bt
#0  0x000056bedf91e159 in save (p=0x0) at cr.c:2
#1  0x000056bedf91e191 in main () at cr.c:3
```

Read it from bottom to top: `main` called `save` with the pointer `0x0`, and line 2 of `cr.c` failed. The long number is the address in memory. Even if you
do not write C, this output is exactly what the developers need. The dumps are in `/var/lib/systemd/coredump/`.
They contain the memory of the program, **also passwords and keys**. Treat them as secret.

**No dump was saved?** For a service, `LimitCORE=infinity` below `[Service]` allows it. The largest size and the total space are set in `/etc/systemd/coredump.conf` (`ProcessSizeMax=`, `MaxUse=`). For function names and line numbers in `bt`, the debugger needs the **debug symbols** of the program. They are usually in a separate package.

`ltrace COMMAND` is a relative of `strace`: it shows the calls to **libraries**, not to the kernel. It is useful when a program compares or reads something and then ends without a message.

**Who gets the dump?** `/proc/sys/kernel/core_pattern` decides:

```console
$ cat /proc/sys/kernel/core_pattern
|/usr/lib/systemd/systemd-coredump %P %u %g %s %t %c %h %d %F
```

A `|` at the beginning means: hand the dump to this program. The signs with `%` are facts about the crash, such as `%P` for the process ID and `%s` for the signal. Without the `|`, it is a file name. With the simple name `core`, the file lands in the current directory of the process. For a service this is `/`, where it may not write, and then no dump is saved at all.

**A dump of a living process.** `sudo gcore 2031` (package `gdb`) writes the memory of a running program to a file. The program stands still during this time and then goes on. Check the free space first. And protect the file: everything in the memory is in it, also passwords.

**Programs with special rights.** A set-UID program holds secrets that its user must not see. `fs.suid_dumpable` says what happens to its dumps: `0` means none is written. `2` means only root can read it. systemd-coredump sets it to `2`.

**Write your own pattern.** With `kernel.core_pattern = /var/crash/core.%e.%p.%t`, the name contains the program (`%e`), the process ID (`%p`) and the time in seconds (`%t`). The kernel does not create the directory. And the user of the crashed program must be allowed to write there.

**In a container**, such a path means a file **inside** the container. When the container is deleted, the dump is gone. With a `|`, the dump goes to a program of the host. The pattern is **one** setting for the whole kernel. A container cannot have its own, and the value of the host counts for all.

**`truncated` in the list.** The picture of the memory was cut off, because it was larger than `ProcessSizeMax=` or `ExternalSizeMax=` in `/etc/systemd/coredump.conf`, or because the disk was full. It says nearly nothing. Raise the limit, and wait for the next crash.

**They need much space.** You may delete the files in `/var/lib/systemd/coredump` with `rm`. Keep one for the search. In the same configuration file, `MaxUse=` limits all of them together, `KeepFree=` is the space that must stay free, and `Storage=none` keeps only the line in the log.

## Worked example

**Problem:** monitoring reports hundreds of dead processes.

Find who owns them. The parent is what matters:

```console
$ ps -eo ppid=,stat= | awk '$2 ~ /Z/ {print $1}' | sort | uniq -c
    246 4062
```

1. `ps -eo ppid=,stat=` prints the parent and the state of each process, without a heading.
2. `awk` keeps the zombies and prints the parent.
3. `sort | uniq -c` counts equal lines: 246 zombies belong to process 4062.

Ask systemd what it is:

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
6. Start five more: `for i in 1 2 3 4 5; do (sudo touch /mnt/lab-dstate/x$i &); done`. Now run `watch -n 5 cat /proc/loadavg` for two minutes, and `vmstat 1 4` in a second terminal. Expected: the load rises towards 6, and `id` stays above 90. This is high load with an idle CPU. Find the guilty processes with the steps from [The load is high](#the-load-is-high-find-the-reason).
7. `sudo .../dstate.sh stop`, and watch the load fall.
8. `./teardown.sh`.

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
7. `sudo ps -eo pid,stat,wchan:30,cmd | awk '$2 ~ /^D/'`, then the stack of one of them, then `iostat -x 1`, mounts and `dmesg` for storage errors.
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
? The load is `8.1, 3.0, 1.2` on a machine with 4 CPUs. What do you read from it?
- It was busy, and it is over now
+ It began a few minutes ago. About 8 tasks run or wait, that is 2 for each CPU
- Everything is normal
! The first number is the newest. 8.1 ÷ 4 is about 2. Check next if the tasks are in R or D.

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

? The load is 20, and `vmstat 1` shows `id` at 97. What do you look at next?
- The program that uses the most CPU
+ Processes in state D, and what they wait for
- The nice values
! An idle CPU cannot be the reason. `sudo ps -eo pid,stat,wchan:30,cmd` shows the D states.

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

1. *What happens when you run a command in a shell?* Strong answer: fork, set up redirection, exec, wait, exit status. ([fork, exec, wait](#starting-a-program-fork-exec-wait))
2. *Load is 50 and CPU is idle. Explain.* Strong answer: D state, how to list it, kernel stack, storage as the first suspect. ([The load is high](#the-load-is-high-find-the-reason))
3. *What is a zombie and is it a problem?* Strong answer: uncollected status, harmless in small numbers, PID or task limits, fix the parent. ([Zombies](#zombies))
4. *Why can't some processes be killed?* Strong answer: D state delays signals, zombies are already dead, PID 1 is protected. ([State D](#state-d-and-why-kill--9-does-not-help), [PID 1](/linux/06-signals/#pid-1-is-special))
5. *Process or thread?* Strong answer: what is shared, isolation, scheduling, cost. ([Threads](#threads))

## Cheat sheet

| Task | Command |
| --- | --- |
| Full tree | `ps -ef --forest` or `pstree -p` |
| Top CPU, top memory | `ps -eo pid,pcpu,cmd --sort=-pcpu \| head`, `--sort=-rss` |
| Load and number of CPUs | `uptime; nproc` |
| Is the CPU busy? | `vmstat 1 4`, columns `r` and `id` |
| Two pictures of top for a ticket | `top -bn2 -d 2` |
| Processes in D | `sudo ps -eo pid,stat,wchan:30,cmd \| awk '$2 ~ /^D/'` |
| Zombies by parent | `ps -eo ppid=,stat= \| awk '$2 ~ /Z/ {print $1}' \| sort \| uniq -c` |
| Find by name | `pgrep -af NAME` |
| Which service owns a PID | `systemctl status PID` |
| Real program | `sudo readlink /proc/PID/exe` |

## Primary sources

- [`fork(2)`](https://man7.org/linux/man-pages/man2/fork.2.html), [`execve(2)`](https://man7.org/linux/man-pages/man2/execve.2.html), [`wait(2)`](https://man7.org/linux/man-pages/man2/wait.2.html): includes zombies and orphans
- [`ps(1)`](https://man7.org/linux/man-pages/man1/ps.1.html): state codes
- [`proc_loadavg(5)`](https://man7.org/linux/man-pages/man5/proc_loadavg.5.html), [`proc(5)`](https://man7.org/linux/man-pages/man5/proc.5.html)
- [`sched(7)`](https://man7.org/linux/man-pages/man7/sched.7.html): nice values and scheduling

```next
"High load" is no longer a number for you. It is a question: who is waiting, and for what? On beans, nine processes stood in state D and waited for one slow disk. No new computer was needed.
Every evening, a script of Tom's stops the cash desk, and every time the last order disappears. When you stop it by hand with `kill`, this never happens. The same program, the same second. What does it do in the short moment before its end, and why can it not do so with Tom's script?
/linux/06-signals/ | Signals
```
