---
title: Performance analysis
description: A method for finding which resource limits a Linux server, using tools that are on every machine.
sidebar:
  order: 16
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, procps-ng 4.0.4, sysstat. Numbers in the examples come from a small test machine and will differ on yours.*

```story
Four seconds. Count them slowly: one, two, three, four.
That is how long each payment takes, and there are thirty people in the queue. The CPU is at 3%. "We need a faster computer," says Mira. That would cost 2,000, and it would not change **anything**.
You ask three questions. After 60 seconds, you know who it is. It is somebody in this room, and that person has no idea.
```

```guess
? The CPU is at 3%, and everything is slow. What is the most likely reason?
- The CPU is too weak
+ The programs are **waiting** for something else
- The display is wrong
! A cook who is waiting for the oven is not working. And still your meal does not come. A low CPU with a slow program does not say "everything is fine". It says: "Look for what they are waiting for." (Careful with numbers such as 12%: on a machine with 8 CPUs, this can be **one** CPU that is completely full. `mpstat -P ALL` shows it.)
```

## The basics first

A server is a kitchen. Four things can hold it up:

```cards
gear | CPU | The cooks: too few hands
chip | Memory | The worktop: no space to put things down
disk | Disk | The store room: everybody runs there
cable | Network | The waiters: the food is ready, and nobody takes it out
```

For each of them, you ask the same three questions. This is the whole method of the professionals, and it is called **USE**:

```scene
title Three questions, in this order
a clock 0,0.6 "1 Busy?" "how much"
b person 50,0.6 "2 Queue?" "who is waiting"
c bad 100,0.6 "3 Errors?" "what fails"
step Is the resource busy? **Busy alone is not bad.** A full café is a good café. | | hi a
step Is somebody waiting? This is what your users feel. | a>b "and then" orange | hi b
step Does something fail? Errors are quick to find, and they are often the whole answer. | b>c "and then" red | hi c
```

One command answers half of it. Remember only five of its columns:

```boxes
title vmstat 1 5: where to look first
row
seg r | runs, or waits for a CPU | blue
seg b | waits for the disk | orange
seg si so | memory is short | red
seg wa | idle, waits for the disk | orange
```

Compare `r` with the number of your CPUs (`nproc`): 2 on 2 CPUs is fine, 8 on 2 CPUs means a queue.

:::tip[First visit?]
Read [Where to begin](#where-to-begin) and [vmstat](#vmstat-every-column). Then you will find the reason in most cases. perf, percentiles and flame graphs are for later.
:::

## Why this matters

"The server is slow." One engineer restarts services. Another adds memory. A third
spends five minutes on a checklist and finds that a debug setting makes one process
write and sync thousands of tiny blocks a second. The third engineer was not faster
at typing. They had a method.

## Objectives

After this page you can:

- apply the USE method to CPU, memory, disk and network
- read every column of `vmstat`, `mpstat`, `pidstat`, `iostat`, `sar` and `free`, and say what it proves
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

### Where to begin

A computer has four things that can run out: **CPU, memory, disk and network**. Nearly each "it is slow" is one of them, or it is waiting for another machine.

Back to the kitchen. If the food is late, are there too few cooks? Is the worktop full, so that they run to the store room all the time? Or do the cooks stand around because the delivery has not arrived? Hiring more cooks helps only in the first case.

These commands answer it in about a minute:

| Command | Question |
| --- | --- |
| `uptime` | Is the load rising or falling? |
| `sudo dmesg -T \| tail` | Were programs killed for memory? Are there disk or network errors? |
| `vmstat 1 5` | CPU, memory, swap and disk at a glance |
| `mpstat -P ALL 1 3` | Is one CPU full while others are idle? |
| `pidstat 1 3` | Which processes use the CPU? |
| `iostat -xz 1 3` | Which disk is busy, and how slow is it? |
| `free -m` | Is `available` low? |
| `sar -n DEV 1 3` | How much network traffic? |
| `ss -s` | How many connections? |

**The two numbers at the end** are the same in most of these tools: the pause in seconds, and how many reports. `vmstat 1 5` means "every second, five times". Without the second number, it runs until Ctrl+C. The **first** report of `vmstat` and `iostat` is the average since the start of the machine, so ignore it.

Install the tools **before** you need them. On a server with a problem, you may not be able to:

| Tools | Ubuntu | Red Hat |
| --- | --- | --- |
| `mpstat`, `pidstat`, `iostat`, `sar` | `sysstat` | `sysstat` |
| `perf` | `linux-perf` | `perf` |
| `bpftrace` | `bpftrace` | `bpftrace` |

### vmstat: every column

A machine with 2 CPUs under heavy load:

```console
$ vmstat 1 4
procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
 4  0      0 2502368  15168 300656    0    0  1332    99 1787    5 47 31 20  2  0  0
 4  0      0 2502368  15168 300696    0    0     0     0 2079 1089 99  1  0  0  0  0
 4  0      0 2502368  15168 300696    0    0     0     0 2079 1067 100  0  0  0  0  0
 4  0      0 2502368  15168 300696    0    0     0     0 2080 1075 99  1  0  0  0  0
```

The names above the columns are groups:

| Group | Column | Meaning | Worry when |
| --- | --- | --- | --- |
| `procs` | `r` | Tasks that run or wait for a CPU **now** | It stays above the number of CPUs |
| | `b` | Tasks in state D, blocked, usually by a disk | It is not 0 for a long time |
| `memory` (KB) | `swpd` | Memory that was moved to swap | It grows |
| | `free` | Completely unused memory | Do not worry. A small number is normal |
| | `buff` | Copies of filesystem structures | |
| | `cache` | Copies of files. The kernel gives them back when programs need memory | |
| `swap` (KB/s) | `si` | Read back from swap ("swap in") | Both are above 0 again and again: too little memory |
| | `so` | Written to swap ("swap out") | |
| `io` (KB/s) | `bi` | Read from disks ("blocks in") | Compare with the normal value |
| | `bo` | Written to disks ("blocks out") | |
| `system` | `in` | Interrupts per second. Hardware asked for attention, or the clock ticked | A sudden jump |
| | `cs` | Context switches per second: how often a CPU changed to another task | Many times higher than normal |
| `cpu` (%) | `us` | Time in programs | |
| | `sy` | Time in the kernel | Above about 20 to 30: many system calls, network packets or new processes |
| | `id` | Idle | |
| | `wa` | Idle, while a task waited for a disk | High: look at the disk |
| | `st` | Stolen by the host of the virtual machine | Above a few percent |
| | `gu` | Time for virtual machines that run **on** this machine | |

The six CPU numbers together are 100. They are an average over **all** CPUs, so one full CPU of eight shows only as 12%.

**Read this example:** `r` is 4, and the machine has 2 CPUs, so two tasks always wait. `us` is 99 and `id` 0: programs use everything. No swap, no disk. So the CPU is the bottleneck, and nothing else.

`vmstat -w` makes the columns wider, `-S M` shows megabytes, and `-t` adds the time.

### CPU: which one, and who?

**mpstat shows each CPU.**

```console
$ mpstat -P ALL 1 1
02:07:40     CPU    %usr   %nice    %sys %iowait    %irq   %soft  %steal  %guest  %gnice   %idle
02:07:41     all    7.25    0.00    7.25    0.00    0.00    0.00    0.00    0.00    0.00   85.49
02:07:41       0    7.22    0.00    6.19    0.00    0.00    0.00    0.00    0.00    0.00   86.60
02:07:41       1    7.29    0.00    8.33    0.00    0.00    0.00    0.00    0.00    0.00   84.38
```

| Column | Meaning |
| --- | --- |
| `CPU` | `all` is the average, then one line for each |
| `%usr`, `%nice` | Programs with normal priority, and with low priority |
| `%sys` | Kernel |
| `%iowait` | `wa` in vmstat |
| `%irq`, `%soft` | Hardware interrupts, and the work that follows them. High `%soft` on **one** CPU: all network packets land on it |
| `%steal` | `st` |
| `%guest`, `%gnice` | Virtual machines on this host |
| `%idle` | |

If one CPU is at 100% and the others sleep, a program uses only one thread. More CPUs do not help. A faster CPU, or a program that can split its work, does.

**pidstat shows the processes.** `top` shows them too, but pidstat prints lines that you can keep:

```console
$ pidstat 1 1
02:07:41      UID       PID    %usr %system  %guest   %wait    %CPU   CPU  Command
02:07:42        0       644    0.88    0.00    0.00    0.00    0.88     1  multipathd
02:07:42     1000      2213    1.77    3.54    0.00    0.00    5.31     1  pidstat
02:07:42     1000      2215    6.19    2.65    0.00    0.00    8.85     0  sleep
```

| Column | Meaning |
| --- | --- |
| `%usr`, `%system`, `%guest` | Where it used the CPU |
| `%wait` | Time that it **wanted** to run, but had to queue for a CPU. High: the CPU is short. This has nothing to do with disks |
| `%CPU` | The sum of its use. 100 is one CPU |
| `CPU` | On which CPU it ran last |

**Is one process short of CPU?** Here is a program that calculates all the time, on a machine that has enough CPU:

```console
$ pidstat -p 6292 1 2
02:35:04      UID       PID    %usr %system  %guest   %wait    %CPU   CPU  Command
02:35:05     1000      6292   99.02    0.98    0.00    0.00  100.00     0  python3
02:35:06     1000      6292  100.00    0.00    0.00    1.00  100.00     1  python3
```

100% on one CPU, and `%wait` is near 0. So it gets all that it can use, and it uses only one thread.

More reports: `-d` for the disk, `-r` for memory, `-w` for context switches, `-t` for threads, and `-p PID` for one process.

**One CPU does all the network work.** `mpstat -P ALL 1` shows one CPU with a high `%soft`, and the others sleep. `cat /proc/interrupts` shows the same: all numbers of the card grow in one column. Spread it:

- **More queues in the card** (this is called RSS): `ethtool -l eth0` shows them, and `sudo ethtool -L eth0 combined 4` sets them.
- **`irqbalance`**: a service that moves the interrupts to different CPUs. By hand, it is the file `/proc/irq/NUMBER/smp_affinity`.
- **RPS**: the kernel spreads the packets in software, if the card has only one queue.

**100% busy, but slow.** Perhaps the CPU has a low clock: because of a setting that saves power, or because it is too hot. `lscpu -e` shows the current speed of each CPU, and `cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor` shows the rule. `performance` means fast, and `powersave` depends on the driver. In a virtual machine these files are often missing.

**Too many changes from task to task?** The column `cs` of `vmstat` counts them for the machine. `pidstat -w` shows them for each process:

```console
$ pidstat -w 1 1
16:53:23      UID       PID   cswch/s nvcswch/s  Command
16:53:24        0        12      4.84      1.61  kworker/u8:0-events_power_efficient
16:53:24        0        14      0.81      0.00  ksoftirqd/0
16:53:24        0        15     83.87      0.00  rcu_preempt
```

| Column | Meaning |
| --- | --- |
| `cswch/s` | **Voluntary**: the process had to wait for something, and gave the CPU back. This is normal for services |
| `nvcswch/s` | **Not voluntary**: the process wanted to go on, but its time was over. Many of these mean that too many programs want the same CPU |

There is no fixed limit. Compare with a normal day.

**The graphics card.** It calculates pictures, and today also AI. `lspci | grep -iE 'vga|3d'` shows which one is there. For cards of NVIDIA, `nvidia-smi` prints the driver, the temperature, the memory and the processes, and `nvtop` is like `top` for all makers. On Ubuntu, `sudo ubuntu-drivers install` finds the right driver. *Our machine has no such card.*

### Disk: iostat

```story
`b` is 6. Six programs are waiting for the disk. `iostat` says: 180 ms per write. Normal are 2.
`pidstat -U -d 1` gives you the name: `rsync`, user `lena`.
Every Saturday at 3 pm, Lena copies the photos of the week onto beans. 40 GB, exactly when the queue is longest. She goes pale. You stop the copy and move the job to the evening. Payment: **0.3 seconds**. Cost: nothing.
```

`vmstat` tells you that the disk is involved. `iostat` tells you which one, and how slow it is. In this test, a program writes small blocks and waits for each one:

```console
$ iostat -xz 1 2
Device            r/s     rkB/s   rrqm/s  %rrqm r_await rareq-sz     w/s     wkB/s   wrqm/s  %wrqm w_await wareq-sz     d/s     dkB/s   drqm/s  %drqm d_await dareq-sz     f/s f_await  aqu-sz  %util
vda              0.00      0.00     0.00   0.00    0.00     0.00  513.00   4796.00   687.00  57.25    1.03     9.35    1.00      4.00     0.00   0.00    1.00     4.00  341.00    0.83    0.81  54.50
```

`-x` shows all columns, and `-z` leaves out disks without work. It looks frightening, but it is the same six columns three times (read, write, discard), and two columns for flush:

| First letter | Kind of operation |
| --- | --- |
| `r` | Read |
| `w` | Write |
| `d` | Discard: the filesystem tells an SSD that blocks are free |
| `f` | Flush: "write everything really to the disk now" |

| Column | Meaning |
| --- | --- |
| `r/s`, `w/s`, `d/s`, `f/s` | Operations per second (IOPS) |
| `rkB/s`, `wkB/s` | KB per second (throughput) |
| `rrqm/s`, `%rrqm`, `wrqm/s`, `%wrqm` | Neighbouring requests that the kernel joined into one |
| **`r_await`, `w_await`, `f_await`** | **Average milliseconds for one operation, with the time in the queue. This is the most important value** |
| `rareq-sz`, `wareq-sz` | Average size of one operation in KB. 4 is small and random, and 512 or more is a long file |
| `aqu-sz` | Average number of operations that are waiting or in progress |
| `%util` | Part of the time in which at least one operation was in progress |

**Read this example:** 513 writes and 341 flushes per second, but only 4796 kB/s, so about 5 MB/s. Many tiny writes with a flush each. One write takes 1.03 ms. The disk is not full (`aqu-sz` 0.81), but the program can never be faster than one block at a time.

**What is a good `await`?**

| Disk | Normal |
| --- | --- |
| Local NVMe | 0.02 to 0.2 ms |
| Local SSD (SATA) | 0.1 to 1 ms |
| Cloud network disk | 0.5 to 5 ms |
| Spinning disk | 5 to 15 ms |

These are rough values. Your own value from last week is better.

**The trap `%util`.** A till with one cashier is full at 100%. But an SSD is like a shop with 64 tills. "At least one till is busy" says nothing about whether the shop is full. So 100% is a problem only on a single spinning disk. On an SSD, look at `await` and `aqu-sz`.

**Two limits, and you can reach either.** Every disk and every cloud volume has a limit for operations per second **and** for MB per second. 3000 writes of 4 KB are only 12 MB/s, but a small cloud volume is already full.

**Who does it?**

```console
$ sudo pidstat -d 1 2
02:34:27      UID       PID   kB_rd/s   kB_wr/s kB_ccwr/s iodelay  Command
02:34:28     1000      6278      0.00    692.86      0.00       0  dd
02:34:29     1000      6278      0.00    728.00      0.00       0  dd
```

| Column | Meaning |
| --- | --- |
| `kB_rd/s`, `kB_wr/s` | Read and written |
| `kB_ccwr/s` | Writes that were cancelled, because the file was deleted before they reached the disk |
| `iodelay` | How long the process waited for the disk, in clock ticks (usually 1/100 of a second) |

**Why some programs write so slowly.** Normally a write goes to memory first, and the kernel stores it
later. A program can demand that each write is on the disk before it continues, for example
`dd oflag=dsync`, or a database after each transaction. Then a thousand small writes mean a thousand waits.

**Who decides the order? The I/O scheduler.** Many programs want something from the disk at the same time. The **I/O scheduler** of the kernel is like a lift: it can sort the wishes, so that it does not drive up and down for each person. The one in brackets is active:

```console
$ cat /sys/block/vda/queue/scheduler
[none] mq-deadline
$ echo mq-deadline | sudo tee /sys/block/vda/queue/scheduler
mq-deadline
$ cat /sys/block/vda/queue/scheduler
none [mq-deadline]
```

`vda` is the name of the disk. We looked, changed it from `none` to `mq-deadline`, and looked again. `cat /sys/block/vda/queue/rotational` prints `1` for a disk that says it turns, and `0` for an SSD. Virtual disks often say `1`, although it is not true.

| Scheduler | What it does | Good for |
| --- | --- | --- |
| `none` | Nothing. Passes everything on at once | NVMe: the drive works on many things at the same time and has no arm to move. Sorting only costs CPU time. Also virtual disks, because the host sorts |
| `mq-deadline` | Sorts, but nobody waits longer than a limit | Spinning disks and SATA SSDs, servers |
| `bfq` | Shares the disk fairly between programs | Slow disks with a person in front of them |

The change is gone after a reboot. A `udev` rule sets it for good. Do not expect wonders: measure before and after.

**How fast is the disk?** A colleague tests with `dd` and is proud of the number. This is the usual line, and the result is often a dream number such as 3 GB/s:

```bash
dd if=/dev/zero of=/tmp/test bs=1M count=1000
```

Why is this number worth nothing?

1. **It measures the memory.** The writes go into the page cache first, and `dd` ends before they are on the disk.
2. `/tmp` is a filesystem **in memory** on Ubuntu 26.04. The disk is not even used.
3. It writes only **zeros**. Some disks and filesystems compress them to nothing.
4. It is one long file with one writer. A database reads and writes small blocks in random places, many at the same time.
5. One second is too short. Many disks and cloud volumes are fast at the beginning and slow down later.

With `oflag=direct`, `dd` goes around the page cache, and with `conv=fsync` it waits for the disk at the end. That repairs only point 1. The right tool is **fio** (`sudo apt install fio`), because you describe the work that you really have:

```console
$ fio --name=t --filename=/var/tmp/t1 --size=300M --rw=randread --bs=4k --iodepth=16 \
      --ioengine=libaio --direct=1 --runtime=10 --time_based --group_reporting
  read: IOPS=6226, BW=24.3MiB/s (25.5MB/s)(243MiB/10001msec)
     lat (usec): min=349, max=16025, avg=2529.29, stdev=492.43
    clat percentiles (usec):
     | 50.00th=[ 2311], 95.00th=[ 3228], 99.00th=[ 4015], 99.90th=[ 5997]
...
```

| Option | Meaning |
| --- | --- |
| `--rw=randread` | Read in random places. Also `randwrite`, `randrw` (both), `read` and `write` (one after the other) |
| `--bs=4k` | Size of one block. 4k to 16k for databases, 1M for backups |
| `--iodepth=16` | How many requests are on the way at the same time |
| `--ioengine=libaio` | How they are sent. This one can send many without waiting |
| `--direct=1` | Go around the page cache |
| `--size=300M` | Size of the test file. For a real test, take more than the machine has memory |
| `--runtime=10 --time_based` | Run for 10 seconds, also if the file is finished. For a real test, take several minutes |
| `--group_reporting` | One result for all workers together |

The result (shortened): 6226 operations per second (**IOPS**) are only 24 MiB/s, because each one has 4 KB. `lat` is the time for one operation: 2.5 ms on average, and 99% were faster than 4 ms (`4015` microseconds). Check it with Little's law, which comes below: 16 on the way ÷ 0.0025 s = 6400 per second. That fits. Do not run such a test on a busy production disk, and never with a **device** as the file name of a write test: it would destroy everything on it.

**Live, like `top`:** `sudo iotop -o` shows which process reads and writes right now. `-o` hides all others. (Package `iotop-c`.)

**What can the disk do, and how is it set?** `hdparm` asks SATA disks:

| Command | Effect |
| --- | --- |
| `sudo hdparm -I /dev/sda` | Model, speeds and abilities |
| `sudo hdparm -tT /dev/sda` | A quick test of reading: `-T` from the cache, `-t` from the disk |
| `sudo hdparm -W /dev/sda` | Is the write cache of the disk on? `-W 0` switches it off: slower, but safer without a battery |
| `sudo hdparm -S 120 /dev/sda` | Sleep after 10 minutes (120 times 5 seconds) |

These settings are gone after a restart. `/etc/hdparm.conf` keeps them on Debian and Ubuntu. Leave the options with `--security` alone: they can erase or lock the disk. For SAS disks, `sdparm --get=WCE /dev/sda` shows the write cache (*write cache enable*), and `sudo sdparm --set=WCE=1 --save /dev/sda` switches it on for ever. *Our disks are virtual, so we did not run this.*

**Do not add up `sda` and `dm-0`.** `dm-0` is a volume that lies **on** `sda`. The same write is counted once for each of them. `lsblk` shows what lies on what. The line `dm-0` still helps you to see **which** volume makes the work.

**Two traps in tests with `fio`:**

- `--ioengine=psync` sends one request and waits for it. So `--iodepth=32` has no effect. For a real queue, use `libaio` or `io_uring`, together with `--direct=1`.
- Blocks that have never been written are answered with zeros, without a look at the disk. So write the whole test area once before you measure reading. And a new SSD is faster at the beginning than later. Measure when the number stands still.

### Memory

In plain words: the kernel uses all free memory as a cache for files. Free memory is wasted memory. So a small number at `free` is no problem. The problem begins when programs need more than there is.

```console
$ free -m
               total        used        free      shared  buff/cache   available
Mem:            2966         425        1854           5         865        2540
Swap:              0           0           0
```

| Column | Meaning |
| --- | --- |
| `total` | All memory |
| `used` | Used by programs and the kernel |
| `free` | Not used for anything |
| `shared` | Files in memory, for example in `/dev/shm` |
| `buff/cache` | Copies of files |
| **`available`** | **What programs can still get without swapping. Look at this one** |

The signs of a real shortage, from early to late:

1. `available` is below about 10%.
2. `si` and `so` in `vmstat` are above 0 all the time. The machine moves memory between RAM and disk, and everything becomes slow.
3. `/proc/pressure/memory` rises.
4. The kernel kills a process: `sudo dmesg -T | grep -i 'killed process'`.

The pages [Memory](/linux/23-memory/) and [Control groups](/linux/15-cgroups/) go deeper.

### Network

**How much traffic?**

```console
$ sar -n DEV 1 1
02:07:45        IFACE   rxpck/s   txpck/s    rxkB/s    txkB/s   rxcmp/s   txcmp/s  rxmcst/s   %ifutil
02:07:46           lo      0.00      0.00      0.00      0.00      0.00      0.00      0.00      0.00
02:07:46         ens3      0.00      0.00      0.00      0.00      0.00      0.00      0.00      0.00
```

| Column | Meaning |
| --- | --- |
| `IFACE` | Interface |
| `rxpck/s`, `txpck/s` | Packets received and sent per second |
| `rxkB/s`, `txkB/s` | KB per second. **Times 8 is kilobits:** 125,000 kB/s is 1 Gbit/s |
| `rxcmp/s`, `txcmp/s` | Compressed packets. Nearly always 0 |
| `rxmcst/s` | Multicast packets |
| `%ifutil` | Part of the speed of the card that is used. 0 if the speed is not known |

**How many connections?**

```console
$ ss -s
Total: 229
TCP:   20 (estab 2, closed 0, orphaned 0, timewait 0)

Transport Total     IP        IPv6
RAW	  1         0         1
UDP	  18        11        7
TCP	  20        12        8
INET	  39        23        16
FRAG	  0         0         0
```

`Total` counts all sockets, also local ones. In the `TCP` line, `estab` is open connections, `closed` finished ones, `orphaned` connections without a program, and `timewait` connections that ended a short time ago. The table counts by type and by IPv4 and IPv6. `INET` is the sum, and `FRAG` counts packets that are put together from pieces.

**Are packets lost?** A lost packet must be sent again, and this costs much time:

```console
$ nstat -az TcpRetransSegs
#kernel
TcpRetransSegs                  0                  0.0
```

The columns are the name, the number, and the rate per second. With `-a`, the number is the total **since the start of the machine**. Without `-a`, it is only what was added since you last called `nstat`. `-z` also shows zeros.

How bad is a number? Compare it with everything that was sent:

```bash
nstat -az TcpRetransSegs TcpOutSegs
```

Divide the first by the second. 200 repeated out of 100,000 sent are 0.2%, and this is fine. More than about 1% is bad. If the problem is happening now, do not use `-a`: call `nstat` once, wait 10 seconds, and call it again.

`ss -ti` shows the same for each connection. `-i` adds the internal values of TCP, `-o` the timers, and `-n` prints numbers:

```console
$ ss -tino state established
0      0          10.0.2.15:22       10.0.2.2:58822 timer:(keepalive,118min,0)
	 cubic rto:205 rtt:4.015/3.264 mss:1460 cwnd:10 bytes_sent:4082 bytes_acked:4082 ...
```

| Field | Meaning |
| --- | --- |
| The first two numbers | `Recv-Q` and `Send-Q`: bytes that wait. A big `Recv-Q`: **our** program is too slow. A big `Send-Q`: the network or the other side is |
| `rtt:4.015/3.264` | Time for the way there and back in ms, and how much it varies |
| `rto` | After so many ms without an answer, send again |
| `mss` | Largest piece in bytes |
| `cwnd` | How many pieces may be on the way at once. After a loss it becomes smaller |
| `timer:(keepalive,118min,0)` | A clock is running: its kind, the time left, and how often it has already ended without an answer. `keepalive` asks "are you still there?" on a quiet connection. `on` waits for a confirmation, and it is a bad sign if its last number grows |
| `cubic` | The method that decides how fast to send. `cubic` is the default, and `bbr` is another one |
| `bytes_sent`, `bytes_acked` | Sent, and confirmed by the other side. The difference is still on the way |
| `retrans:0/5` | Repeated now / in total. The field is missing if there were none |

`ip -s link` shows `errors` and `dropped` of a card. They should not grow.

**The connection dies when nobody speaks.** Many firewalls forget a silent connection after some minutes. **Keepalive** is a small "Are you still there?". But only programs that ask for it (`SO_KEEPALIVE`) use it, and the first question comes after **two hours**:

| Setting | Default | Meaning |
| --- | --- | --- |
| `net.ipv4.tcp_keepalive_time` | 7200 | Seconds of silence before the first question |
| `net.ipv4.tcp_keepalive_intvl` | 75 | Seconds between two questions |
| `net.ipv4.tcp_keepalive_probes` | 9 | After so many without an answer, the connection is dead |

Set the first one below the limit of the firewall, for example 300. Or tell the connection pool of the program to close quiet connections itself.

**Which program uses the line?** `ss` shows connections, but not how much runs through them. Three tools show it live: `sudo nethogs ens3` for each **process**, `sudo iftop -i ens3` for each **pair of machines**, and `sudo iptraf-ng` with a menu.

### Pressure: one number for "someone waits"

```bars
title Two servers, both with 95% CPU. Only one of them has a problem
Server A: CPU busy | 95 | 95% | blue
Server A: somebody waits | 2 | 2% | green
Server B: CPU busy | 95 | 95% | blue
Server B: somebody waits | 60 | 60% | red
```

All the tools above show how **busy** something is. Users feel only how long they **wait**. The kernel measures this directly:

```console
$ cat /proc/pressure/cpu
some avg10=82.80 avg60=50.54 avg300=35.71 total=658911780
full avg10=0.00 avg60=0.00 avg300=0.00 total=0
```

| Part | Meaning |
| --- | --- |
| `some` | Part of the time in which **at least one** task had to wait |
| `full` | Part of the time in which **all** active tasks waited at the same time. Nothing useful was done |
| `avg10`, `avg60`, `avg300` | In percent, over the last 10, 60 and 300 seconds |
| `total` | All waiting time since the start, in microseconds |

There are three files: `cpu`, `io` and `memory`. Here, in the last 10 seconds a task waited for the CPU during 82.8% of the time.

Each service has its own files. So you can ask who suffers most. `sort -t '=' -k2 -rn` cuts the lines at `=` and sorts by the second part, the 10-second average:

```bash
grep -H some /sys/fs/cgroup/system.slice/*/io.pressure | sort -t '=' -k2 -rn | head
```

`-H` prints the name of the file before each line. Without it, you would not see which service a number belongs to.

Pressure is a better alarm than "CPU above 90%".

### Load average

The load counts tasks that run, wait for a CPU, or hang in state D. How it is calculated, how to read it, and how to find the reason step by step is on the page [Processes](/linux/05-processes/#load-average-what-it-is). In short: high load with a busy CPU means too much work, and high load with an idle CPU means that tasks hang, usually on storage.

### Work that you cannot see in top

```guess
? `top` shows no guilty program, but the CPU is at 90%. How can this be?
- top is broken
+ Thousands of very short programs, each gone before top looks
- The kernel hides it from you
! `top` takes a photo every few seconds. Whoever runs through the picture in between is on no photo. You need a film, not a photo: `execsnoop` or `bpftrace` writes down **every** start.
```

`top` takes a picture every few seconds. A script that starts a short program in a
loop never shows up, because each one is gone before the next picture. Signs are a
busy CPU without a guilty process, high `sy`, and PIDs that grow fast:

```console
$ grep '^processes' /proc/stat; sleep 5; grep '^processes' /proc/stat
processes 11305
processes 11361
```

This number counts all processes ever started. Here 56 new ones came in 5 seconds. Who starts them?

```console
$ sudo bpftrace -e 'tracepoint:sched:sched_process_exec
    { @[comm, curtask->real_parent->comm] = count(); } interval:s:4 { exit(); }'
@[apt-config, update-motd-upd]: 2
@[sh, unattended-upgr]: 2
@[true, lab-poll]: 37
```

bpftrace runs a small program at an event in the kernel. Read the line like this:

1. `tracepoint:sched:sched_process_exec`: each time a program is started,
2. `@[comm, curtask->real_parent->comm] = count()`: count, separately for each pair of name and name of the parent,
3. `interval:s:4 { exit(); }`: stop after 4 seconds and print the counters.

So `lab-poll` started `true` 37 times. The test machine is slow. On normal hardware, the same loop starts thousands of processes each second. The page [Tracing](/linux/17-tracing/) explains bpftrace.

### Where is the CPU time spent? perf

You know which program uses the CPU. **What** does it do there? `perf` stops 99 times a second for a moment and notes which function is running. A function that is in half of the notes uses half of the time.

In plain words: you look through the kitchen door 99 times a second and write down what the cook is doing.

```console
$ sudo perf record -F 99 -g -p PID -- sleep 6
$ sudo perf report --stdio --no-children -g none
# Samples: 599  of event 'task-clock:ppp'
# Overhead  Command  Shared Object      Symbol
    65.44%  python3  python3.14         [.] _PyEval_EvalFrameDefault
     4.84%  python3  python3.14         [.] _Py_Dealloc
     3.51%  python3  python3.14         [.] 0x000000000022a200
     1.67%  python3  python3.14         [.] PyFloat_FromDouble
     1.34%  python3  libc.so.6          [.] __errno_location
```

| Option | Meaning |
| --- | --- |
| `-F 99` | Look 99 times a second. An odd number, so that it does not run in step with things that happen 100 times a second |
| `-g` | Also note who called the function |
| `-p PID` | Only this process. `-a` is the whole machine |
| `-- sleep 6` | For 6 seconds |
| `report --stdio` | Print text. Without it, an interactive screen opens |
| `--no-children` | Count only the time in the function **itself**. Without it, a function also gets the time of all functions that it called |
| `-g none` | Do not print who called whom |

The line `Samples: 599 of event 'task-clock:ppp'` says how many times `perf` looked, and which clock woke it up.

| Column | Meaning |
| --- | --- |
| `Overhead` | Part of the samples, so of the CPU time |
| `Command` | Process |
| `Shared Object` | The program or library with this function. `[kernel.kallsyms]` is the kernel |
| `Symbol` | The function. `[.]` is in a program, `[k]` in the kernel |

599 samples in 6 seconds at 99 per second: the process was busy the whole time. 65% of them are in `_PyEval_EvalFrameDefault`. This function of Python runs Python code. So the time is in the script itself, and not in the kernel or a library.

`sudo perf top` shows it live. Hexadecimal numbers in place of names mean that the program has no symbols. In virtual machines the hardware counters of the CPU may be missing. Then `perf` uses a timer, as here.

**Who calls the busy function?** This is what `-g` recorded. We ran a small Python program in which `outer()` calls `inner()` many times, and printed the report with the callers:

```console
$ sudo perf record -F 99 -g -- python3 -X perf /tmp/pp.py
$ sudo perf report --stdio --no-children -g caller
    61.59%  python3  python3.14            [.] _PyEval_EvalFrameDefault
            |
            ---_start
               __libc_start_main
               ...
                --61.36%--Py_RunMain
                          ...
                          py::<module>:/tmp/pp.py
                          ...
                          py::outer:/tmp/pp.py
                          ...
                          py::inner:/tmp/pp.py
                          _PyEval_EvalFrameDefault
                          |
                          |--54.33%--0x6e50c9
                          |          |--53.63%--py::inner.<locals>.<genexpr>:/tmp/pp.py
                          ...
```

The first line is the busy function, as before. Below it stands the way that led there, from the start of the program (`_start`) to the busy place. `-g caller` chooses this direction. A number such as `53.63%` is the share of the samples that took this way.

Leave out everything that belongs to Python itself, and read only the lines with `py::`: the file `pp.py` called `outer`, this one called `inner`, and the time is spent in the calculation inside `inner` (`<genexpr>`). Now you know which line of **your** code to look at. `python3 -X perf` tells Python to show these names. Compiled programs need symbols for it, which are often in packages with `-dbgsym` in the name.

**A flame graph** draws the same data as a picture. Each box is a function, and the box below it is its caller. **The wider a box, the more CPU time.** Look for wide boxes at the top. The scripts for it are free:

```bash
git clone https://github.com/brendangregg/FlameGraph
sudo perf record -F 99 -a -g -- sleep 30
sudo perf script | ./FlameGraph/stackcollapse-perf.pl | ./FlameGraph/flamegraph.pl > cpu.svg
```

`perf script` prints every sample as text. The first script counts equal ones, and the second draws the picture. Open `cpu.svg` in a browser and click on a box to enlarge it.

**Is the CPU really calculating?** `perf stat COMMAND` counts the finished instructions for each tick of the clock (`insn per cycle`, IPC). A low number (below about 1) at 100% CPU means: it mostly waits for the **memory**. A faster clock hardly helps then. Better is data that lies close together.

**Before and after.** `perf diff old.data new.data` compares two recordings and shows which function takes more time now.

**A normal user may see little.** `kernel.perf_event_paranoid` decides it (4 on our Ubuntu 26.04: nearly nothing). The reason: such data can tell something about the kernel and about other people. Use `sudo`, or set a lower number with `sysctl` for a short time.

### Waiting is invisible in a CPU profile

`perf` shows where a program **uses** the CPU. Many slow programs do the opposite: they wait. For a disk, a lock, or a database. Then
the CPU is idle, and the profile shows nothing special.

| Question | Tool |
| --- | --- |
| Does the process use the CPU or wait? | `pidstat -p PID 1`. Low `%CPU` with slow answers means that it waits |
| What does each thread wait for? | `sudo cat /proc/PID/task/*/wchan`, or `ps -Lo tid,stat,wchan:30 -p PID` |
| Which system call takes long? | `sudo strace -f -T -p PID`. `-T` prints the time of each call |
| How long do the calls take in total, with waiting? | `sudo strace -c -w -f -p PID`, stop with Ctrl+C |

```console
$ sudo timeout 5 strace -c -f -p 1142
% time     seconds  usecs/call     calls    errors syscall
------ ----------- ----------- --------- --------- ----------------
 45.91    0.038420        1239        31           clock_nanosleep
 30.34    0.025391       12695         2           pselect6
 18.86    0.015785         686        23           ppoll
  4.88    0.004082         177        23        23 read
```

| Column | Meaning |
| --- | --- |
| `% time`, `seconds` | Time of the CPU in this call, as a part of all calls and in seconds. `-w` counts the real time with the waiting |
| `usecs/call` | Microseconds for one call |
| `calls` | How often |
| `errors` | How many of them failed. Here each `read` failed, because there was nothing to read yet |
| `syscall` | The name |

This program (fail2ban) sleeps and waits. It has no performance problem.

`futex` means that it waits for a lock of another thread, `epoll_wait` for the next request, and `read` or `recvfrom` on a socket for
the answer of another service.

**Very many `futex` calls** are a pattern of their own. In plain words: twenty cooks need the same knife, and most of the time they ask "is it free?". The threads fight for one **lock**. `strace -c` shows hundreds of thousands of `futex` calls, or `perf top` shows functions with `spin_lock` in the name. More threads or more CPUs make it **worse**. Tell the developers: use fewer threads, hold the lock for a shorter time, or split it, so that not everything needs the same one.

strace makes a program much slower. On a busy production server, use it only for a few seconds.

### Latency, throughput and the queue

```bars
title How long you wait when the till gets fuller (in job lengths)
50% busy | 5 | 1 | green
80% busy | 21 | 4 | orange
90% busy | 47 | 9 | orange
95% busy | 100 | 19 | red
```

```fact
From 90% to 95% sounds like nothing. The waiting time **doubles**.
This is why your supermarket opens a second till although the first one "still has some air". And it is why nobody runs an important server at 95%.
```

Three numbers describe each part of a system:

- **Latency:** how long one job takes.
- **Throughput:** how many jobs are done per second.
- **Utilisation:** how busy it is.

They are connected. Near 100% use, the waiting time grows very fast. You know this from a motorway: with 50% traffic everybody drives freely. With 95%, one car that brakes stops everybody.

| Busy | Waiting time compared with the work itself |
| --- | --- |
| 50% | about 1 × |
| 80% | about 4 × |
| 90% | about 9 × |
| 95% | about 19 × |

The formula is busy ÷ (1 − busy), for example 0.8 ÷ 0.2 = 4. This is a simple model with one queue, and random arrival of jobs. But the form of the curve is real. So a server with 90% use is not "well used". It has no
reserve, and a small peak makes it slow.

**Percentiles.** Sort 100 requests by their time. The 50th is p50, the 99th is p99. "p99 is 200 ms" means that 99 of 100 are faster than 200 ms. An average hides the slow ones: 99 requests with 10 ms and one with 5 seconds have an average of 60 ms, which nobody ever saw.

**Little's law: how many jobs are in the house?** In a café, 2 guests arrive per minute, and each stays 10 minutes. So 20 guests sit there. This works for every system:

```text
jobs in progress = throughput × time per job
```

An example: 400 requests per second, and each takes 0.25 seconds. Then 400 × 0.25 = **100** requests are in progress at each moment. With 100 workers, all of them are busy.

Turn it around, and you get the limit: **workers ÷ time per job**. 100 ÷ 0.25 s = 400 requests per second. Now the database gets slower, and each request takes 0.5 seconds: 100 ÷ 0.5 = only **200** per second. But still 400 arrive. So 200 more wait after each second, and the queue grows until requests fail with a timeout. Nothing in the web server itself has changed. More workers help only if the database can do more at once. Otherwise they only move the queue.

**64 threads, but only 15 times faster?** A part of each job cannot be shared. This is **Amdahl's law**:

`speedup = 1 / (s + (1 - s) / N)`

`s` is the part that only one can do, and `N` is the number of workers. With `s` = 5% and 64 threads, you get 1 / (0.05 + 0.95 / 64) = 15.4. And with endlessly many threads, never more than 20. Ten cooks do not help if there is only one oven.

**One slow friend stops everybody.** The shop asks a payment service, and this one is slow today. Each worker waits for it. Soon **all** workers wait, and even the pages without payment do not open any more. Protection:

- a short time limit for every question to somebody else
- separate workers for this service
- after several failures, do not ask for a while (a **circuit breaker**, like a fuse)
- an older answer from a cache, if that is good enough

**Everybody tries again at the same moment.** A server was away for a second. Now 5000 clients repeat their question at once, it falls over again, and so on (*retry storm*). Good programs wait longer after each failure (1, 2, 4, 8 seconds), and add a random piece, so that they do not come together. The name is *exponential backoff with jitter*. And after some tries, they give up.

**Never take the average of percentiles.** Server A has a p99 of 100 ms with a million requests, and server B one of 900 ms with ten. The average, 500 ms, describes nobody. Put all single times together, and then calculate the p99 of the whole.

### Compare with normal

A number means little alone. Is 8 ms of write latency bad? It is if it was 0.5 ms
last week. `sar` can collect values in the background and show them later:

```bash
sudo systemctl enable --now sysstat          # collect every 10 minutes
sar -u                                       # CPU of today
sar -q -f /var/log/sysstat/sa22              # load on the 22nd
sar -d -s 02:00:00 -e 04:00:00               # disks between 2 and 4 o'clock
```

`-u` is CPU, `-r` memory, `-q` load and queue, `-d` disks, `-n DEV` network, `-W` swap. `-s` and `-e` are start and end.

**When will it be full?** A graph of yesterday does not answer this, but a small calculation does. Write down once a week how much is used (`df -h`, `sar -r`). An example: four weeks ago, 300 GB were used, and today it is 356 GB. That is 56 GB in 28 days, so 2 GB each day. The disk has 500 GB, so 144 GB are free. 144 / 2 = **72 days**. Order the new disk now, not at 95%. Many companies act at 80%. But look at the reason as well. Perhaps nobody deletes old logs.

**A black box for the whole machine: `atop`.** "At 3 o'clock everything was slow." `sar` shows numbers, but not **which process** it was. `atop` (package `atop`) runs as a service and saves the complete list of processes every 10 minutes:

```bash
atop                                         # now, like top
sudo atop -r /var/log/atop/atop_20261223     # open the file of a day
sudo atop -r /var/log/atop/atop_20261223 -b 03:00
```

In a file, `t` goes one step forward, and `T` one back. `-b` is the time to begin.

**Settings for a purpose: `tuned`.** A database server, a laptop and a virtual machine want different settings of the kernel. You could set twenty values by hand. `tuned` has ready packs of them, the **profiles**. On Red Hat, it is normally there already. On Ubuntu, install the package `tuned`. We ran this in our virtual machine:

```console
$ tuned-adm active
Current active profile: virtual-guest
$ tuned-adm recommend
virtual-guest
$ sysctl vm.dirty_ratio vm.swappiness
vm.dirty_ratio = 30
vm.swappiness = 30
$ sudo tuned-adm profile throughput-performance
$ sysctl vm.dirty_ratio vm.swappiness
vm.dirty_ratio = 40
vm.swappiness = 10
$ sudo tuned-adm verify
Verification succeeded, current system settings match the preset profile.
See TuneD log file ('/var/log/tuned/tuned.log') for details.
```

tuned had noticed by itself that this is a virtual machine. After the change, the kernel really had other values.

| Command | Effect |
| --- | --- |
| `tuned-adm list` | All profiles, each with one line of explanation |
| `tuned-adm active` | Which one counts now? |
| `tuned-adm recommend` | Which one fits this machine? |
| `sudo tuned-adm profile NAME` | Take this one, now and after each start |
| `sudo tuned-adm verify` | Are all values still as the profile wants them? |
| `sudo tuned-adm off` | Take no profile |

| Profile | For |
| --- | --- |
| `balanced` | A bit of everything |
| `throughput-performance` | Servers that must do as much as possible |
| `latency-performance` | Short waiting times. Needs more power |
| `virtual-guest`, `virtual-host` | Inside a virtual machine, or the machine below it |
| `powersave` | Save power |

`tuned` must keep running (`systemctl is-enabled tuned`). Your own values in `/etc/sysctl.d` win: `tuned` applies them again after its profile (`reapply_sysctl = 1` in `/etc/tuned/tuned-main.conf`). But it does replace the values that the distribution brings, and those that you set only with `sysctl -w`. So if a value surprises you, ask `tuned-adm active`. Your own profile is a directory in `/etc/tuned/profiles/`, with a file `tuned.conf`. It can begin with `include=throughput-performance` in the part `[main]`, and then you write only what is different. (On older versions, the directory is directly in `/etc/tuned/`.)

### A load test that you can trust

1. Use requests like the real ones, with real sizes and a mix.
2. Create the load from another machine. Otherwise the test itself uses the CPU.
3. Warm up the service first. An empty cache is slow.
4. Change only one thing between two tests.
5. Repeat each test at least three times.
6. Report percentiles and errors, not only the average.

## Worked example

**Problem:** an API answers in 900 ms. It normally takes 50 ms.

1. **Scope.** All requests or one endpoint? One server or all? Since when? Say it is one server, since 14:00.
2. **Overview.** `vmstat 1 5`: `r` is 1, `b` is 3, `id` is 60 and `wa` is 35. The CPU is not short, but something waits for a disk.
3. **Disk.** `iostat -xz 1 3`: `w_await` is 45 ms, and normal is 1 ms. `wkB/s` is 180,000. The disk answers slowly, because it has very much to write.
4. **Who?** `sudo pidstat -d 1 3`: a backup process writes 180 MB/s.
5. **Prove it.** Pause the backup with `kill -STOP PID`. If the latency returns to normal, the cause is proven and not only likely. Continue it with `kill -CONT`.
6. **Fix.** Limit the backup, or move it to another time or disk. For a limit, write `IOWriteBandwidthMax=/dev/vda 20M` below `[Service]` in its unit. You must name the device and the limit. The kernel then shows it in the file `io.max` of the [control group](/linux/15-cgroups/). Measure again afterwards, because writes through the page cache are not always slowed down. `IOWeight=10` is another way.

Write down: "Writes took 45 ms because the backup used all disk throughput. With the
backup paused, API latency was 52 ms."

*(The numbers in this example are invented to show the method.)*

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

? What do the two numbers in `vmstat 2 5` mean?
- 2 CPUs, 5 columns
+ Every 2 seconds, 5 reports
- Start at report 2 and end at report 5
! The first report is an average since the start of the machine.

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

1. *A server is slow. What do you do in the first five minutes?* Strong answer: scope, recent changes, errors, then each resource with a named command, and evidence before action. ([Where to begin](#where-to-begin))
2. *Load is high. CPU problem?* Strong answer: load counts D states, compare with the number of CPUs, look at `r` and `id`, then at state D. ([The load is high](/linux/05-processes/#the-load-is-high-find-the-reason))
3. *How do you find a disk bottleneck?* Strong answer: latency against a baseline, queue, process, cloud limits, and the limits of `%util`. ([Disk: iostat](#disk-iostat))
4. *Explain a performance problem that you solved.* Strong answer: symptom in numbers, hypothesis, test, result in numbers. ([Worked example](#worked-example))
5. *What is the difference between utilisation and saturation?* Strong answer: busy against waiting, with an example of each. ([Latency, throughput and the queue](#latency-throughput-and-the-queue))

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

```next
You have saved 2,000 with one question: who is **waiting**? Not: who is working?
On Monday, a program hangs that sends the orders to the supplier. No error. No log. No CPU. It just sits there. The supplier says: "Works here." There is a tool with which you can hear what a program is whispering.
/linux/17-tracing/ | Tracing and kernel tuning
```
