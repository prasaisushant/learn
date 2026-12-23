---
title: Control groups and memory
description: How Linux limits CPU and memory for a service or container, and what really happens when memory runs out.
sidebar:
  order: 15
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, systemd 259, cgroup v2.*

## Why this matters

A Java service in a container is killed every few hours. The application log ends
in the middle of a line and shows no error. The team raises the heap size, and now
it is killed more often. The kernel ended it for passing the container's memory
limit, and a larger heap only reached the limit sooner.

## Objectives

After this page you can:

- explain what a control group is, and find the group of any process
- set CPU, memory and task limits on a service
- explain the difference between `memory.high` and `memory.max`
- prove from logs and counters that the out-of-memory killer acted
- read `free` correctly, including the page cache
- explain how container limits map to cgroups

## Prerequisites

- [systemd services](/linux/07-systemd/)
- [Processes](/linux/05-processes/)

## Mental model

A cgroup is a directory of processes with limits and counters. Groups form a tree,
and **every level** applies its limit. The tightest one wins.

```mermaid
flowchart TD
  R["/ root"] --> S["system.slice<br/>services"]
  R --> U["user.slice<br/>login sessions"]
  S --> A["app.service<br/>memory.max = 300M"]
  R --> L["batch.slice<br/>memory.max = 80M"]
  L --> B["api.service<br/>memory.max = 300M<br/>can really use 80M"]
```

## In depth

### Control groups in plain words

Several families share a house with one water tank. If one family lets the water run all day, the others have none. So the owner installs a meter and a valve for each flat.
A **control group** (cgroup) is this: a meter and a valve for a group of processes. The meter tells you who uses how much. The valve limits it.

| Before cgroups | With cgroups |
| --- | --- |
| Limits for one process (`ulimit`). A program with 50 processes gets 50 times the limit | One limit for all processes of a service together |
| `ps` shows processes. Which belong to the shop? | The group is the service |
| A process can leave its parent and hide | A child always stays in the group of its parent |

You already use them. systemd puts each service, and each login, into its own group. Docker and Kubernetes do the same with each container. `memory: 300Mi` in Kubernetes is nothing else than one number in one of these files.


### Finding the group

The kernel shows the groups as directories below `/sys/fs/cgroup`. A directory is a group, and the files in it are meters and valves. Ubuntu 26.04 supports only cgroup v2, one tree for all resources.

```console
$ stat -fc %T /sys/fs/cgroup
cgroup2fs
```

Old systems with version 1 print `tmpfs`, and have one tree for each resource.

We start a service with four limits, and look at its group:

```console
$ sudo systemd-run --unit=lx -p MemoryMax=100M -p MemoryHigh=80M -p CPUQuota=20% -p TasksMax=50 python3 busy.py
Running as unit: lx.service; invocation ID: b3456171071445a6b843201e728d0d8f
$ cat /proc/12587/cgroup
0::/system.slice/lx.service
$ cd /sys/fs/cgroup/system.slice/lx.service
$ cat cgroup.procs
12587
```

`0::` is the sign of version 2, and then comes the path below `/sys/fs/cgroup`. `busy.py` stands for a small program that needs 40 MB and all the CPU that it can get.

`systemd-cgls` prints the whole tree with its processes:

```console
$ systemd-cgls
CGroup /:
-.slice
├─user.slice
│ └─user-1000.slice
│   ├─user@1000.service …
│   │ └─init.scope
│   │   ├─6691 /usr/lib/systemd/systemd --user
│   └─session-59.scope
│     ├─12164 sshd-session: student [priv]
...
```

| Part | Contains |
| --- | --- |
| `system.slice` | All services |
| `user.slice` | One slice for each user, and in it one scope for each login |
| `machine.slice` | Virtual machines and some containers |
| `init.scope` | systemd itself |

### Files that matter

| File | Content |
| --- | --- |
| `cgroup.procs` | Processes in this group |
| `cgroup.controllers` | Which resources can be limited here: `cpu memory pids io` |
| `memory.current`, `memory.peak` | Use now, and the highest value so far, in bytes |
| `memory.max`, `memory.high` | Hard limit, soft limit. `max` means no limit |
| `memory.events` | Counters, including `oom_kill` |
| `memory.stat` | What the memory is: `anon`, `file` and more |
| `cpu.max` | Quota and period in microseconds |
| `cpu.stat` | CPU time and throttling |
| `cpu.weight` | Share when CPU is scarce. Default 100 |
| `pids.max`, `pids.current` | Limit and number of tasks. This stops a program that starts endless children |
| `cpu.pressure`, `memory.pressure`, `io.pressure` | Time lost while waiting, [explained here](/linux/23-memory/#is-this-server-short-of-memory) |
| `cgroup.freeze` | `1` stops all processes of the group, and `0` lets them go on |

Our four limits are now four numbers in files:

| systemd setting | cgroup file | Its content |
| --- | --- | --- |
| `MemoryMax=100M` | `memory.max` | `104857600` |
| `MemoryHigh=80M` | `memory.high` | `83886080` |
| `CPUQuota=20%` | `cpu.max` | `20000 100000` |
| `TasksMax=50` | `pids.max` | `50` |
| `CPUWeight=50` | `cpu.weight` | `50` |

Change limits through systemd, not by writing to these files. systemd would write its own values again.

**`memory.stat`: what is the memory?**

```console
$ head -3 memory.stat
anon 45121536
file 0
kernel 208896
```

| Line | Meaning |
| --- | --- |
| `anon` | Data of the programs. **This is what counts for a limit** |
| `file` | Cached files. Can be given back |
| `kernel` | What the kernel needs for this group, including `kernel_stack` and `pagetables` |
| `sock` | Network buffers |
| `shmem` | Shared memory and tmpfs files that this group has written |

**`memory.events`: did something happen?**

```console
$ cat memory.events
low 0
high 0
max 0
oom 0
oom_kill 0
oom_group_kill 0
```

| Counter | Grows when |
| --- | --- |
| `low` | The group had to give back memory although it was below its protection (`MemoryLow=`) |
| `high` | It passed `memory.high` and was slowed down |
| `max` | It reached `memory.max`, and the kernel had to clean up |
| `oom` | Cleaning up was not enough |
| `oom_kill` | So many processes were killed |

If `max` grows and `oom_kill` does not, the service lives at its limit. It works, but it is slow, because the kernel throws its cache away all the time.

### CPU: weight and quota

**Weight** is a share of the cake when all are hungry. **Quota** is a fixed portion, even if the rest of the cake is thrown away.

An example with weight: A has 100, and B has 50. Both want all of the CPU. Then A gets two thirds and B one third. If B sleeps, A gets everything. So weight never wastes CPU.

**Quota** is a fixed ceiling, even on an idle machine:

```console
$ cat cpu.max
20000 100000
$ cat cpu.stat
usage_usec 1511664
user_usec 1201604
system_usec 310060
nr_periods 75
nr_throttled 74
throttled_usec 5548811
```

(Lines with 0 are left out.) `20000 100000` means: 20,000 of every 100,000 microseconds, so 20 of 100 milliseconds. 200% would be `200000 100000`: two full CPUs.

| Line | Meaning |
| --- | --- |
| `usage_usec` | CPU time used, in microseconds: 1.5 seconds |
| `user_usec`, `system_usec` | How much of it in the program, and how much in the kernel |
| `nr_periods` | How many periods of 100 ms the group was active |
| **`nr_throttled`** | In how many of them it used up its quota and had to stop. Here 74 of 75 |
| `throttled_usec` | How long it stood still: 5.5 seconds |

When the quota is used up, **all**
threads of the group wait for the next period. Now calculate for a web server with 8 threads and a quota of 100% (one CPU):

1. A request arrives, and 8 threads work at the same time.
2. Together they use 100 ms of CPU time in 12.5 ms.
3. The quota is empty. All stand still for 87.5 ms.
4. The user waits 100 ms for something that needed 12.5 ms. And the graph says "CPU 40%", because the average over a minute is low.

`nr_throttled` in `cpu.stat` shows it. A percentage of `nr_throttled` / `nr_periods` above about 5% is worth a look. The solution is a higher quota, fewer threads, or only a weight.

### Memory: what counts

A group is charged for the memory its processes allocate (`anon`), the files it has
read or written that are still cached (`file`), and some kernel memory. The kernel
can drop clean cache at any time. It cannot drop `anon` memory without swap.

This explains a frequent worry: "The container is at 95% of its limit!" If most of it is `file`, the program has only read files. When it needs memory, the cache goes. Look at `anon` in `memory.stat`, or at the *working set* in Kubernetes, which leaves out the old part of the cache.

There are two limits, like the yellow and the red light:

- **`memory.high`** (yellow): above this, the kernel slows the group down and reclaims memory hard. Nothing is killed. The service becomes slow, and you have time to react.
- **`memory.max`** (red): if reclaim cannot keep the group below this, the out-of-memory (OOM) killer ends a process **in this group**. Others are not touched.

A good practice is to set `MemoryHigh` about 10 to 20% below `MemoryMax`, and an alert on the counter `high` in `memory.events`.

### Reading `free`

```console
$ free -m
               total        used        free      shared  buff/cache   available
Mem:            2966         523        1273           4        1350        2443
Swap:              0           0           0
```

| Column | Meaning |
| --- | --- |
| `total` | All memory, in MB because of `-m`. `-h` chooses a good unit |
| `used` | What cannot be given back at once |
| `free` | Memory that nothing uses. A low value is normal |
| `shared` | Files in memory (tmpfs) and shared memory |
| `buff/cache` | Mostly file cache that can be given back |
| **`available`** | How much new programs could get without swapping. **Watch this one** |

In a container, `free` shows the numbers of the **host**, not your limit. The [Memory page](/linux/23-memory/) explains each number in depth.

### The OOM killer

Linux promises more memory than it has, because programs rarely use all they ask
for. When memory really runs out, the kernel chooses a process with a high
`oom_score`, which mainly follows its memory use, and sends SIGKILL. There is no
warning and no handler.

`OOMScoreAdjust=` in a unit (`-1000` to `1000`) shifts the choice. `-1000` protects
a process fully, which only moves the damage elsewhere.

```console
$ systemctl status lab-mem
     Active: failed (Result: oom-kill) since Tue 2026-12-22 06:29:28 UTC; 9s ago
   Main PID: 9914 (code=killed, signal=KILL)
   Mem peak: 100M
$ sudo journalctl -k -g oom
kernel: oom-kill:constraint=CONSTRAINT_MEMCG,...,oom_memcg=/system.slice/lab-mem.service,...
kernel: Memory cgroup out of memory: Killed process 9914 (python3) total-vm:121508kB, anon-rss:102092kB, ...
```

**How to read the kernel message:**

| Part | Meaning |
| --- | --- |
| `python3 invoked oom-killer` | This process asked for memory at the wrong moment. **It is not always the one that is killed, and not always the guilty one** |
| `Tasks state` and the table below it | All candidates, with `rss` in pages. Multiply by 4 for KB |
| `constraint=` | Which limit: see below |
| `oom_memcg=` | The group whose limit was reached |
| `task_memcg=`, `task=`, `pid=` | The group, name and number of the victim |
| `total-vm:121508kB` | Reserved memory. Not important |
| **`anon-rss:102092kB`** | Its own data in memory. This is what counted |
| `file-rss`, `shmem-rss` | Files and shared memory |
| `oom_score_adj:0` | A correction by `OOMScoreAdjust=` |

- Result `oom-kill`: systemd saw that the kernel did it. The service log also says "The kernel OOM killer killed some processes in this unit."
- `constraint=CONSTRAINT_MEMCG`: a cgroup limit was reached. `CONSTRAINT_NONE` means that the whole machine ran out.

### Swap

Swap lets the kernel move rarely used `anon` memory to disk. A small amount helps to
absorb peaks. Constant movement (`si` and `so` in `vmstat`) means that the machine is
too small. `MemorySwapMax=0` keeps a service out of swap.

### Change limits while a service runs

```bash
sudo systemctl set-property NAME CPUQuota=150%          # one and a half CPUs, at once
sudo systemctl set-property --runtime NAME MemoryMax=400M   # only until the next reboot
systemd-cgtop -m                                        # groups sorted by memory
systemctl show NAME -p MemoryCurrent                    # one value
```

For a single command, `systemd-run` creates a temporary service with limits. `-p` sets a property:

```bash
sudo systemd-run -p CPUWeight=10 -p IOWeight=10 -p MemoryMax=500M /usr/local/bin/backup
```

`IOWeight` is for the disk what `CPUWeight` is for the CPU: the share under competition. The default
is 100, so 10 lets others go first.

**The smallest limit in the tree wins.** A service lies inside a slice, and that may lie inside another.
In the name, a dash means one level: `lab-batch.slice` is inside `lab.slice`. A service with 300 MB in
a slice with 80 MB is killed at 80 MB. `systemctl status NAME` shows the path after `CGroup:`. Read
`memory.max` at every level of it.

## Worked example

**Problem:** a service disappears from time to time. Was it the OOM killer?

1. `systemctl show app -p Result,NRestarts`. `Result=oom-kill` answers it. If the service has already restarted, the result is reset, so search `journalctl -u app -g 'OOM killer'`. An exit code of 137 is only a hint, because any SIGKILL gives the same code.
2. `journalctl -k -g 'oom-kill|Out of memory'`. Read `constraint=` and the cgroup path.
3. `cat /sys/fs/cgroup/system.slice/app.service/memory.events`. `oom_kill` counts the kills since the group was created.
4. Which limit? Walk **up** the tree and read `memory.max` at every level. The log line names the group whose limit was hit, in `oom_memcg=`.
5. Is it a leak or simply too little? Plot `memory.current` over time. A line that always rises is a leak. A flat line just above the limit means that the limit is too low.

## Demo lab

Files are in
[`labs/linux/15-cgroups`](https://github.com/prasaisushant/learn/tree/main/labs/linux/15-cgroups).

1. `sudo ./setup.sh`.
2. Start a program that wants 200 MB in a group limited to 100 MB:

   ```bash
   sudo systemd-run --unit=lab-mem -p MemoryMax=100M -p MemorySwapMax=0 \
     python3 /opt/lab-cg/eat.py 200
   ```

3. After a few seconds: `systemctl status lab-mem` and `journalctl -u lab-mem -n 6`.
   Expected: it stops at about "using 80 MB" or "using 90 MB", with result `oom-kill`. Python itself needs the rest.
4. `sudo journalctl -k -g oom-kill -n 1`. Expected: `CONSTRAINT_MEMCG`. Then `sudo systemctl reset-failed lab-mem`.
5. Limit CPU: `sudo systemd-run --unit=lab-cpu -p CPUQuota=20% python3 /opt/lab-cg/spin.py`.
   Expected: `top` shows about 20%, and `nr_throttled` in its `cpu.stat` rises.
6. `./teardown.sh`.

## Exercises

**Recall**

1. What is the difference between `memory.high` and `memory.max`?
2. What is the difference between CPU weight and CPU quota?
3. Which column of `free` tells you whether memory is short?

**Apply**

4. Limit a running service to 1.5 CPUs without a restart.
5. Show the five services that use the most memory.
6. Run a one-time backup with low CPU priority and at most 500 MB of memory.

**Troubleshoot**

7. A service has `MemoryMax=300M` but is killed at 80 MB. How?
8. Response times are bad and CPU use is only 30%. What do you check in cgroups?
9. `memory.current` is at the limit, but the service is fine. Is that a problem?

**Design**

10. How do you choose a memory limit for a new service?
11. Would you set a CPU quota on a latency-sensitive API?
12. How do you keep a node usable when an application uses too much memory?

<details>
<summary>Solutions</summary>

1. `high` slows and reclaims. `max` leads to an OOM kill if reclaim is not enough.
2. Weight divides CPU under competition. Quota is a ceiling at all times.
3. `available`
4. `sudo systemctl set-property NAME CPUQuota=150%`
5. `systemd-cgtop -m`, or `systemctl show '*.service' -p Id,MemoryCurrent` sorted.
6. `sudo systemd-run -p CPUWeight=10 -p IOWeight=10 -p MemoryMax=500M /usr/local/bin/backup`
7. A parent slice has a lower limit. Read `memory.max` at each level.
8. `nr_throttled` and `throttled_usec` in `cpu.stat`, and `cpu.pressure`.
9. Not always. Much of it can be file cache that is reclaimed when needed. Look at `anon` in `memory.stat`, and at `memory.pressure`.
10. Measure the peak under real load, add a margin, set `high` a little below `max`, alert on `memory.events`, and review it.
11. Usually no. Give it a weight or a request, and leave out the quota, because throttling adds delay. Use a quota where fairness or cost requires a ceiling.
12. Put limits on all applications, reserve memory for system services, protect SSH and the agent with a lower OOM score, and alert on memory pressure early.

</details>

### More practice: read the output

1. `cpu.stat` shows `nr_periods 1000` and `nr_throttled 400`. What does it mean for users?
2. `memory.events` shows `max 5312` and `oom_kill 0`. Is all well?

<details>
<summary>Solutions</summary>

1. In 40% of the periods, the group had to stand still, up to about 100 ms each time. Response times jump. Raise or remove the quota.
2. Not really. The group reaches its limit all the time, and the kernel throws the cache away again and again. It works, but slowly.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "`lab-api` restarts every few seconds. It needs about 130
MB and I gave it `MemoryMax=300M`, so it can't be memory."

<details>
<summary>Solution</summary>

`journalctl -u lab-api -g 'OOM killer'` proves that it is memory. `systemctl status
lab-api` shows why its own limit does not matter:

```console
     Memory: 13.4M (max: 300M, available: 66.5M, peak: 23.4M)
     CGroup: /lab.slice/lab-batch.slice/lab-api.service
```

Only 66.5 MB are available below a maximum of 300 MB, so a parent group is tighter. The
kernel log agrees: `oom_memcg=/lab.slice/lab-batch.slice`.

`cat /sys/fs/cgroup/lab.slice/lab-batch.slice/memory.max` prints 83886080, which is 80
MB. Every service in the slice shares it. `lab-batch.slice` is inside `lab.slice`,
because a dash in a slice name means a level in the tree.

Raise it in `/etc/systemd/system/lab-batch.slice`, or move the service out of the
slice, then `sudo systemctl daemon-reload`. To try it first:
`sudo systemctl set-property --runtime lab-batch.slice MemoryMax=400M`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Where is the cgroup v2 tree mounted? Type the path.
= /sys/fs/cgroup
= /sys/fs/cgroup/
! Each directory is a group, and its files are the settings and counters.

? Which file counts the OOM kills of a group?
- `memory.max`
- `memory.current`
+ `memory.events`
! Look at the field `oom_kill`.

? A child group allows 300 MB, and its parent 80 MB. How much can the child use?
- 300 MB
+ 80 MB at most
- 380 MB
! Every level applies, so the tightest one wins.

? A container ended with exit code 137. Is this proof of an OOM kill?
- Yes
+ No
! It proves SIGKILL, but not who sent it. Check `OOMKilled` or the kernel log.

? What does `CPUQuota=200%` mean?
- Twice the priority
+ At most two full CPUs
- Two seconds of CPU in total
! 100% is one CPU.

? `free` shows little free memory. Which column tells you whether this is a problem? Type its name.
~ available
! Linux uses free memory as file cache and gives it back when needed.

? Which signal does the OOM killer send?
- SIGTERM
+ SIGKILL
- SIGABRT
! The process cannot clean up.

? The kernel log shows `CONSTRAINT_MEMCG`. What does it tell you?
- The whole machine ran out of memory
+ The limit of a cgroup was reached
- The swap is full
! `CONSTRAINT_NONE` would mean the whole machine.

? When does `CPUWeight` have no effect?
+ When there is idle CPU time
- When all CPUs are busy
- On virtual machines
! A weight is a share, and it only matters when groups compete.

? How do you test a limit on a service without a permanent change?
- `systemctl edit`
+ `systemctl set-property --runtime`
- `systemctl mask`
! The change is gone after a reboot.
```

## Common mistakes

- **Reading `free` and starting to "clean the cache".** The cache makes the machine faster.
- **Setting the heap equal to the container limit.** Threads, libraries and buffers need memory as well.
- **Looking only at average CPU** and missing throttling.
- **Protecting everything from the OOM killer.**

## In production

- **Containers:** `docker run --memory` and `--cpus` write `memory.max` and `cpu.max`. Tools such as `free` inside a container still show the memory of the host.
- **Kubernetes:** a CPU **request** becomes a weight and a CPU **limit** becomes a quota. A memory **limit** becomes `memory.max`, and a memory request is mainly used for scheduling. `OOMKilled` in the pod status is the same kernel event.
- **Cloud:** serverless containers have the same limits, set by the size you pay for.

## Oral questions

1. *What is a container, in terms of the kernel?* Strong answer: namespaces for the view, cgroups for the limits, plus capabilities and seccomp, and no separate kernel. ([In plain words](#control-groups-in-plain-words))
2. *A pod is OOMKilled. How do you investigate?* Strong answer: limit against use over time, anon against cache, leak or size, runtime settings, node or cgroup. ([The OOM killer](#the-oom-killer))
3. *Why can a CPU limit make a service slow while CPU is free?* Strong answer: quota per period, many threads, throttling counters. ([Weight and quota](#cpu-weight-and-quota))
4. *How does Linux decide what to kill?* Strong answer: overcommit, `oom_score`, adjustment, cgroup against global. ([The OOM killer](#the-oom-killer))
5. *What does "available" mean in `free`?* Strong answer: an estimate that includes cache that can be reclaimed. ([Reading free](#reading-free))

## Cheat sheet

| Task | Command |
| --- | --- |
| Group of a process | `cat /proc/PID/cgroup` |
| Tree | `systemd-cgls` |
| Live use by group | `systemd-cgtop` |
| Limits of a service | `systemctl show NAME -p MemoryMax,CPUQuotaPerSecUSec,TasksMax` |
| Why it stopped | `systemctl show NAME -p Result` |
| Kernel OOM messages | `sudo journalctl -k -g 'oom-kill'` |
| Change now | `sudo systemctl set-property NAME MemoryMax=512M` |
| Temporary unit | `sudo systemd-run -p MemoryMax=100M COMMAND` |

## Primary sources

- [Kernel documentation: Control Group v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)
- [`systemd.resource-control(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)
- [`proc_pid_oom_score_adj(5)`](https://man7.org/linux/man-pages/man5/proc_pid_oom_score_adj.5.html), [`free(1)`](https://man7.org/linux/man-pages/man1/free.1.html)
- [Kubernetes: resource management for pods and containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
