---
title: Performance analysis
description: A method for finding which resource limits a Linux server, using tools that are on every machine.
sidebar:
  order: 16
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, procps-ng 4.0.4, sysstat. Numbers in the examples come from a small test machine and will differ on yours.*

## Why this matters

"The server is slow." One engineer restarts services. Another adds memory. A third
spends five minutes on a checklist and finds that a debug setting makes one process
write and sync thousands of tiny blocks a second. The third engineer was not faster
at typing. They had a method.

## Objectives

After this page you can:

- apply the USE method to CPU, memory, disk and network
- read `uptime`, `vmstat`, `iostat` and pressure files and say what they prove
- tell a CPU shortage from a storage wait
- find load caused by processes that live for only a few milliseconds
- profile where a process spends its CPU time
- state a finding with evidence, not with a guess

## Prerequisites

- [Processes](/linux/05-processes/)
- [Control groups and memory](/linux/15-cgroups/)

## Mental model

For every resource ask three questions. This is the **USE method** by Brendan Gregg:

- **Utilisation:** how busy is it?
- **Saturation:** is work waiting for it?
- **Errors:** does it fail?

```mermaid
flowchart TD
  A[Slow for whom, since when,<br/>how much?] --> B{Look at each resource}
  B --> C[CPU]
  B --> D[Memory]
  B --> E[Disk]
  B --> F[Network]
  C --> G{Saturated or failing?}
  D --> G
  E --> G
  F --> G
  G -->|yes| H[Which process? Which code?]
  G -->|no| I[Look outside this host:<br/>locks, DNS, database, another service]
```

A resource can be 100% busy with nobody waiting. That is good use. Waiting is what
users feel.

## In depth

### The first minute

| Command | Question |
| --- | --- |
| `uptime` | Is the load rising or falling? |
| `sudo dmesg -T \| tail` | OOM kills, disk or network errors? |
| `vmstat 1 5` | CPU, memory, swap and wait at a glance |
| `mpstat -P ALL 1 3` | Is one CPU full while others are idle? |
| `pidstat 1 3` | Which processes use CPU over time? |
| `iostat -xz 1 3` | Which disk is busy, and how slow is it? |
| `free -m` | Is `available` low? |
| `sar -n DEV 1 3` | How much network traffic? |
| `ss -s` | How many connections? |

The first report of `vmstat` and `iostat` is an average since boot. Ignore it.

### CPU

A machine with 2 CPUs under heavy load (first data line removed):

```console
$ vmstat 1 4
procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
10  0      0 1377416  47920 1283324    0    0     0     0 2086 1204 71 29  0  0  0  0
15  0      0 1377416  47920 1283300    0    0     0   252 2074 1398 63 37  0  0  0  0
20  0      0 1376424  47920 1283296    0    0     0     0 2046 1746 69 31  0  0  0  0
```

- `r`: tasks running or waiting for a CPU. More than the number of CPUs, over time, means saturation.
- `us`, `sy`: time in programs and in the kernel. `id` is idle.
- `st`: time taken by the hypervisor. A high value means that the host of your VM is overloaded.
- `cs`: context switches each second.

High `sy` means many system calls, much network traffic, or many new processes.

### Disk

```console
$ vmstat 1 4
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
 2  0      0 1182100  48412 1493952    0    0     0     0 2084  437 41 60  0  0  0  0
 4  0      0 1369292  48420 1301800    0    0     0 204800 1413  634 39 56  1  4  0  0
```

- `bi`, `bo`: KB read from and written to disks each second. 200 MB were written in the second line.

- `b`: tasks blocked, usually on a disk.
- `wa`: the CPU was idle **while** something waited for a disk. It is a kind of idle time, so a busy CPU can hide it.

```console
$ iostat -xz 1 2
Device            r/s     rkB/s   r_await     w/s     wkB/s   w_await wareq-sz
vda              0.00      0.00      0.00   49.50 202772.28     10.70  4096.00
```

This output is shortened. The real one has more columns, among them `aqu-sz` and `%util`.

- `r/s`, `w/s`: operations per second.
- `r_await`, `w_await`: average milliseconds for each operation, with waiting time. This is the number to compare: about 0.1 to 1 ms for local flash storage, a few ms for network disks, and more for spinning disks.
- `aqu-sz`: average number of operations in flight.
- `%util`: time with at least one operation in progress. For flash storage and arrays that work in parallel, 100% does **not** mean that the device is full.

`sudo pidstat -d 1` shows which process reads and writes.

### Memory

A shortage appears as swapping (`si`, `so` in `vmstat`), as constant reclaim, and
finally as OOM kills. Low `free` alone means nothing. See
[Control groups and memory](/linux/15-cgroups/).

### Pressure: one number for "someone waits"

```console
$ cat /proc/pressure/cpu
some avg10=82.80 avg60=50.54 avg300=35.71 total=658911780
full avg10=0.00 avg60=0.00 avg300=0.00 total=0
```

`some` is the share of time in which at least one task waited for the resource.
`full` is the share in which all of them waited at once. The averages cover 10, 60
and 300 seconds, in percent. Each cgroup has the same files, so you can ask which
**service** suffers. Pressure is a better alarm signal than utilisation.

### Network

- `ss -ti` shows retransmissions, round-trip time and window for each connection.
- `nstat -az TcpRetransSegs` counts retransmitted segments.
- `ip -s link` shows drops and errors on an interface.

### Work that you cannot see in top

`top` takes a picture every few seconds. A script that starts a short program in a
loop never shows up, because each one is gone before the next picture. Signs are a
busy CPU without a guilty process, high `sy`, and PIDs that grow fast:

```console
$ grep '^processes' /proc/stat; sleep 5; grep '^processes' /proc/stat
processes 11305
processes 11361
$ sudo bpftrace -e 'tracepoint:sched:sched_process_exec
    { @[comm, curtask->real_parent->comm] = count(); } interval:s:4 { exit(); }'
@[apt-config, update-motd-upd]: 2
@[sh, unattended-upgr]: 2
@[true, lab-poll]: 37
```

The test machine is a slow emulated one. On normal hardware the same loop starts
hundreds or thousands of processes each second.

bpftrace attaches to a kernel event and counts it. Here it shows what is executed,
and by which program.

### Where is the CPU time spent?

`perf` samples the running code many times a second:

```bash
sudo perf top                                   # live, whole system
sudo perf record -F 99 -g -p PID -- sleep 30    # sample one process
sudo perf report                                # read the result
```

`-F 99` samples 99 times a second and `-g` records call chains. In a virtual machine
the hardware counters may be missing, and perf then uses a timer. A flame graph
draws the same data as a picture.

### Compare with a baseline

A number means little alone. Is 8 ms of write latency bad? It is if it was 0.5 ms
last week. Record normal values with monitoring, or with `sar`, which sysstat can
collect in the background.

### From a slow disk to the service

`pidstat` shows one process or all, again and again. The last two numbers are the pause in seconds and
the number of reports:

```bash
pidstat -p PID 1 10       # the CPU use of one process, 10 times
sudo pidstat -d 1 3       # who reads and writes the disk
systemctl status PID      # the service that a process belongs to
```

Which service waits most for the disk? Every group has its own pressure file. `sort -t '=' -k2 -rn` cuts
the lines at `=` and sorts by the second part, the 10-second average:

```bash
grep -H some /sys/fs/cgroup/system.slice/*/io.pressure | sort -t '=' -k2 -rn | head
```

**Why some programs write so slowly.** Normally a write goes to memory first, and the kernel stores it
later. A program can demand that each write is on the disk before it continues, for example
`dd oflag=dsync`. Then a thousand small writes mean a thousand waits.

**A load test that you can trust:** use realistic requests, create the load from another machine, warm
the service up, change one thing at a time, and repeat. Look at percentiles. "99% of requests are faster
than 200 ms" says more than an average, because an average hides the slow ones.

### Waiting is invisible in a CPU profile

`perf` shows where a program **uses** the CPU. Many slow programs do the opposite: they wait. For a disk, a lock, or a database. Then
the CPU is idle, and the profile shows nothing special.

| Question | Tool |
| --- | --- |
| Does the process use the CPU or wait? | `pidstat -p PID 1`. Low `%CPU` with slow answers means that it waits |
| What does each thread wait for? | `sudo cat /proc/PID/task/*/wchan`, or `ps -Lo tid,stat,wchan:30 -p PID` |
| Which system call takes long? | `sudo strace -f -T -p PID`. `-T` prints the time of each call |
| How long do the calls take in total? | `sudo strace -c -f -p PID`, stop with Ctrl+C |

`futex` means that it waits for a lock of another thread, `epoll_wait` for the next request, and `read` or `recvfrom` on a socket for
the answer of another service.

### Latency, throughput and the queue

Three numbers describe each part of a system: how long one job takes, how many jobs per second it does, and how busy it is. They are
connected. Near 100% use, the waiting time grows very fast:

| Busy | Waiting time compared with the work itself |
| --- | --- |
| 50% | about 1 × |
| 80% | about 4 × |
| 90% | about 9 × |
| 95% | about 19 × |

This is a simple model with one queue, and random arrival of jobs. But the form of the curve is real. So a server with 90% use is not "well used". It has no
reserve, and a small peak makes it slow. Also look at the slowest requests (the 99th percentile), and not at the average. An average of 50 ms can hide
that one of 100 users waits for 5 seconds.

More about memory, the page cache and NUMA is on the page [Memory](/linux/23-memory/).

## Worked example

**Problem:** an API answers in 900 ms. It normally takes 50 ms.

1. **Scope.** All requests or one endpoint? One server or all? Since when? Say it is one server, since 14:00.
2. **CPU.** `vmstat 1 5`: `r` is 1, `id` is 60 and `wa` is 35. The CPU is not short, but something waits for a disk.
3. **Disk.** `iostat -xz 1 3`: `w_await` is 45 ms with 200 small writes a second. The disk answers slowly.
4. **Who?** `sudo pidstat -d 1 3`: a backup process writes 180 MB/s.
5. **Prove it.** Pause the backup with `kill -STOP PID`. If the latency returns to normal, the cause is proven and not only likely. Continue it with `kill -CONT`.
6. **Fix.** Give the backup less I/O weight (`IOWeight=10`), or move it to another time or disk.

Write down: "Writes took 45 ms because the backup used all disk throughput. With the
backup paused, API latency was 52 ms."

## Demo lab

Files are in
[`labs/linux/16-performance`](https://github.com/prasaisushant/learn/tree/main/labs/linux/16-performance).

1. Record a baseline: `uptime; vmstat 1 5; iostat -xz 1 2`.
2. `sudo ./load.sh cpu`. Expected: `r` rises to about twice your number of CPUs and `id` falls to 0. Read `/proc/pressure/cpu`. Stop with `sudo ./load.sh stop`.
3. `sudo ./load.sh disk`. Expected: `bo` jumps, `iostat` shows large writes, and `pidstat -d` names `dd`. Stop it.
4. `sudo ./load.sh memory`. Expected: the machine as a whole is fine, but
   `/sys/fs/cgroup/system.slice/lab-load-memory.service/memory.pressure` rises. Stop it.
5. For each load, write one sentence with a resource, a number and a process.

## Exercises

**Recall**

1. What do the letters in USE mean?
2. Why do you ignore the first line of `vmstat 1`?
3. What is the difference between `some` and `full` in a pressure file?

**Apply**

4. Show the CPU use of one process each second for 10 seconds.
5. Find which service has the highest I/O pressure.
6. Record a 30-second CPU profile of a running process.

**Troubleshoot**

7. An 8-CPU machine shows 12% CPU use, but the program is slow and one CPU is at 100%. What is happening?
8. CPU is 90% busy, but `top` shows no process above 2%. What do you do?
9. `%util` is 100% and `w_await` is 0.3 ms on an NVMe disk. Is the disk the problem?

**Design**

10. Which four graphs would you put on the first dashboard of a server?
11. How do you load-test a service so that the result can be trusted?
12. When do you stop tuning and buy a larger machine?

<details>
<summary>Solutions</summary>

1. Utilisation, saturation, errors.
2. It is an average since boot.
3. `some`: at least one task waited. `full`: all tasks that were not idle waited at the same time.
4. `pidstat -p PID 1 10`
5. Read `io.pressure` for each group: `grep -H some /sys/fs/cgroup/system.slice/*/io.pressure | sort -t '=' -k2 -rn | head`
6. `sudo perf record -F 99 -g -p PID -- sleep 30`
7. The program, or its busy part, uses a single thread. More CPUs do not help. A faster CPU or parallel code does.
8. Suspect short-lived processes. Count `sched_process_exec` with bpftrace, or watch how fast `processes` in `/proc/stat` grows.
9. Probably not. It is always in use but answers fast, and such disks work in parallel.
10. CPU use with CPU pressure, memory available, disk latency, and network throughput with errors. For a service, add latency, traffic, errors and saturation.
11. Realistic requests and data, a separate machine that creates the load, warm-up, several runs, one change at a time, and percentiles, not averages.
12. When a resource is saturated by useful work, and the cost of more tuning is higher than the cost of the machine.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh`.

**What the user reports:** "Everything on the server feels slow. I looked at `top`,
but no process explains it."

There are two independent causes. Name each one with evidence, then stop it.

<details>
<summary>Solution</summary>

1. **Disk.** `iostat -xz 1 3` shows many small writes, and `sudo pidstat -d 1 3` shows `dd`. Its parent is `lab-cache-warm`, which writes 4 KB blocks and waits for each one to be stored (`oflag=dsync`). Stop it with `sudo systemctl stop lab-cache-warm`.
2. **Short processes.** `grep processes /proc/stat` twice, five seconds apart, shows many new processes. The bpftrace line above shows `true` started by `lab-poll`, a loop without a pause. Stop it with `sudo systemctl stop lab-poll`.

To go from a process to its service, use `systemctl status PID` or `/proc/PID/cgroup`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which `vmstat` column counts tasks that run or wait for a CPU? Type the letter.
= r
! Compare it with the number of CPUs.

? What does the CPU do during `wa` time?
- It copies data to the disk
+ It is idle while a disk operation is pending
- It waits for memory
! A busy CPU can hide it.

? The column `st` is high in a VM. What does it mean?
- The VM swaps
- A process is stopped
+ The hypervisor gives CPU time to other machines
! The host is overloaded, or your credit is used up.

? Which `iostat` value shows best how slow a disk is?
- `w/s`
+ `r_await` and `w_await`
- `rkB/s`
! They are the average milliseconds for each operation.

? An SSD shows 100% `%util`. Is it at its limit?
- Yes
+ Not necessarily
! It only means that at least one operation was always in progress. SSDs work on many at once.

? Which file shows that tasks lose time because memory is short?
- `/proc/meminfo`
+ `/proc/pressure/memory`
- `/proc/swaps`
! Pressure measures waiting and not use.

? The CPU is busy, but no process in `top` explains it. What is a likely cause?
- `top` is broken
+ Many processes that live for a very short time
- A zombie process
! They end between two pictures of `top`. Watch new processes with bpftrace.

? What does `-g` add to `perf record`?
- A graph on the screen
- Graphics card data
+ Call chains
! You see which code called the busy function.

? You suspect one process. How do you test it without killing it?
+ Pause it with SIGSTOP, measure, and continue with SIGCONT
- Change its name
- Attach `less` to it
! If the problem stops while it is paused, you have proof. Think about its users first.

? Why is an average dangerous when you look at response times?
- It is hard to calculate
+ It hides a few very slow requests
- It is always too high
! Use percentiles, such as p95 and p99.
```

## Common mistakes

- **Changing several things at once.** Then you do not know what helped.
- **Tuning kernel settings from a blog post** before you measured anything.
- **Looking only at the host** when the time is lost in a database call.
- **Stopping at the first odd number.** Prove that it causes the symptom.

## In production

- **Containers:** tools inside show the numbers of the whole host. Use the cgroup files or `docker stats`.
- **Kubernetes:** compare `kubectl top pod` with requests and limits, and look for throttling before you add replicas.
- **Cloud:** disks and machines have limits for operations and throughput, and some have burst credits. A sudden slowdown after a good start often means that the credits are used up.

## Oral questions

1. *A server is slow. What do you do in the first five minutes?* Strong answer: scope, recent changes, errors, then each resource with a named command, and evidence before action.
2. *Load is high. CPU problem?* Strong answer: load counts D states, compare `r` and `b`, then pressure files.
3. *How do you find a disk bottleneck?* Strong answer: latency against a baseline, queue, process, cloud limits, and the limits of `%util`.
4. *Explain a performance problem that you solved.* Strong answer: symptom in numbers, hypothesis, test, result in numbers.
5. *What is the difference between utilisation and saturation?* Strong answer: busy against waiting, with an example of each.

## Cheat sheet

| Resource | Utilisation | Saturation | Errors |
| --- | --- | --- | --- |
| CPU | `mpstat 1` | `vmstat 1` column `r`, `/proc/pressure/cpu` | `dmesg` |
| Memory | `free -m` | `vmstat 1` columns `si`, `so`, `/proc/pressure/memory` | OOM in `journalctl -k` |
| Disk | `iostat -xz 1` | `await`, `aqu-sz`, `/proc/pressure/io` | `dmesg` |
| Network | `sar -n DEV 1` | `ss -ti`, `nstat` | `ip -s link` |

## Primary sources

- [The USE Method](https://www.brendangregg.com/usemethod.html) and [Linux performance](https://www.brendangregg.com/linuxperf.html), by Brendan Gregg
- [Kernel documentation: pressure stall information](https://docs.kernel.org/accounting/psi.html)
- [`vmstat(8)`](https://man7.org/linux/man-pages/man8/vmstat.8.html), [`iostat(1)`](https://man7.org/linux/man-pages/man1/iostat.1.html), [`pidstat(1)`](https://man7.org/linux/man-pages/man1/pidstat.1.html)
- [bpftrace documentation](https://github.com/bpftrace/bpftrace/tree/master/docs)
