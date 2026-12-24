---
title: How Linux uses memory
description: Virtual and real memory, the page cache, swap, huge pages and NUMA, and how to find out where the memory went.
sidebar:
  label: Memory
  order: 14.8
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, on a machine with 3 GB of memory.*

```story
"Only 180 MB free!" Mira already has the credit card in her hand.
You take a look at the counter in the café. Not one free place: cups, spoons, milk, sugar, everything within reach. "Is the counter too small?" you ask. "No," says Mira. "It is **practical**. If I need space, I put something away."
You turn the laptop around. "Beans does the same." Mira puts the card away. She has just understood the page cache.
```

```guess
? A server with 8 GB of memory shows: free 180 MB, available 5.9 GB. How is it?
- Critical. It needs more memory at once
+ Very well
- One cannot say
! `free` is what nobody uses at all. `available` is what programs could get immediately. The difference is filled with copies of files that make everything faster. Look at the **last** column, never at the first.
```

## The basics first

Your memory is a desk. The disk is the shelf in the cellar. What lies on the desk is quick to reach. So a good worker leaves things lying there:

```boxes
title The desk of beans: 8 GB
row
seg Programs, 2.1 GB | cannot simply be put away | blue | 2.4
seg File cache, 5.7 GB | can be put away at once | green | 5.7
seg 0.18 | free | gray | 0.7
```

What happens when a new program needs space?

```scene
title The cache makes room by itself
p gear 0,0.7 "Program" "needs 1 GB"
k shield 50,0.7 "Kernel"
c list 100,0 "File cache" "5.7 GB"
d disk 100,1.4 "Disk"
step A program needs 1 GB. Only 180 MB are free. | p>k "1 GB, please" blue | hi p
step The kernel throws away copies of files that nobody has used for a long time. The originals are still on the disk. | k>c "make room" orange | hi c
step It gives the space to the program. Nobody has noticed anything. | k>p "here" green | hi p
step Only when almost **no** cache is left does it become serious. Then the kernel looks for other ways. | c>d "nothing left" red | hi k
```

### Three warnings that are real

```cards
chart | available is small | Less than about a tenth: look at it
disk | Swap is moving | `si` and `so` in `vmstat` are not 0 for a long time
bell | The kernel has ended somebody | `journalctl -k -g "Out of memory"`
```

:::tip[First visit?]
Now you can read `free -h` better than most people. Read [Memory in plain words](#memory-in-plain-words) and [The page cache](#the-page-cache), and then go on. The rest is for the day when memory disappears and nobody knows where.
:::

## Why this matters

Monitoring says that a server uses 95% of its memory. Somebody orders more. A week later the new memory is
at 95% too, because Linux fills free memory with file data on purpose. On another server, 20 GB are really
missing, and no process in `top` explains them. Both cases are easy when you know which kinds of memory
exist and which command shows each kind.

## Objectives

After this page you can:

- explain why a program can have 2 GB of memory and use only 250 MB
- read `VSZ`, `RSS` and `PSS` correctly
- say whether a server is really short of memory
- explain what happens to data between `write` and the disk
- find memory that belongs to no process
- decide about swap, huge pages and overcommit

## Prerequisites

- [Processes](/linux/05-processes/)
- [Files and links](/linux/02-files/)

## Mental model

Every program lives in its own **virtual** memory. It sees addresses that look like one large, private
area. The kernel divides memory into pieces of 4096 bytes, called **pages**, and keeps a table that says
which virtual page is in which real page.

```mermaid
flowchart LR
  subgraph A[Program A sees]
    a1[page 1]
    a2[page 2]
    a3[page 3]
  end
  subgraph B[Program B sees]
    b1[page 1]
    b2[page 2]
  end
  subgraph R[Real memory]
    r1[A's data]
    r2[libc, shared]
    r3[B's data]
  end
  a1 --> r1
  a2 --> r2
  b1 --> r2
  b2 --> r3
  a3 -.->|not used yet| N[nothing]
```

Three things follow from this picture:

1. A program cannot see the memory of another one. Its table does not contain it.
2. Two programs can **share** a real page, for example the code of libc.
3. A page can exist in the table without any real memory behind it.

## In depth

### Memory in plain words

Back to the desk (the memory, RAM) and the shelf in the cellar (the disk): you can only read what lies **on the desk**, and every walk to the cellar takes time. Now with the correct names:

| At the desk | In Linux | Name |
| --- | --- | --- |
| Your own notes, which exist only here | Data of programs | **Anonymous** memory |
| Copies of books from the cellar, in case you need them again | Files that were read | **Page cache** |
| A copy in which you have written something | Changed, not yet saved | **Dirty** page |
| A box in the cellar for your own old notes | Space on the disk for memory | **Swap** |
| The desk is full, and somebody throws your notes away | | **OOM killer** |

An empty desk is no advantage. It is good when many books lie there, because you can put them back at any time without losing anything. So a server with "95% used memory" can be completely healthy.
The question is always: **how much of it can be put back?** This number is called `available`.


The examples use the small program from the [demo lab](#demo-lab). It reserves memory and then uses a part
of it.

**Two technical names.** The plan of a process, "this page is in that place", is its **page table**. The part of the CPU that looks things up in it is the **MMU** (memory management unit).

**Count the page faults of one program:**

```console
$ ps -o min_flt,maj_flt,comm -p 1
 MINFL  MAJFL COMMAND
 26687     27 systemd
```

`MINFL` are the cheap ones: a page only had to be given. `MAJFL` are the expensive ones: something had to be read from the disk. `pidstat -r 1` shows them each second, and `/usr/bin/time -v COMMAND` counts them for one command.

**New pages are always empty.** Before the kernel gives a page to a program, it fills it with zeros. Otherwise the program could read the old secrets of another one. This costs time. So a program that takes and returns big pieces all the time should keep and reuse them. If you cannot change the program, two things can help: tell its memory manager to keep what was freed (with glibc, the variable `MALLOC_TRIM_THRESHOLD_`), or use huge pages, so that one fault brings 2 MB instead of 4 KB.

### Reserved is not used

```scene
title A program books a table for ten, and two people come
p gear 0,0.6 "Program" "wants 200 MB"
v list 50,0.6 "Promise" "VSZ"
r chip 100,0.6 "Real memory" "RSS"
step The program asks for 200 MB. The kernel says yes, and only makes a note. **No memory has been used yet.** | p>v "200 MB?" blue ; v>p "yes" green | hi v
step The program writes into the first page. Only now does the kernel fetch a real one. | p>v>r "page 1" orange | hi r
step It writes 100 MB. So 100 MB are really used. The rest is still only a promise. | p>v>r "100 MB" orange | hi r
```

```bars
title The same program, two numbers
VSZ, promised | 100 | 224 MB | gray
RSS, really used | 50 | 112 MB | blue
```

```console
$ python3 /opt/lab-mem/hold.py 200 100 &
reserved 200 MB, used 100 MB
$ ps -o pid,vsz,rss,cmd -C python3
    PID    VSZ   RSS CMD
   7115 223892 112280 python3 /opt/lab-mem/hold.py 200 100
```

What happened:

1. The program asked for 200 MB. The kernel only wrote this into the table and said "yes".
2. The program wrote to the first 100 MB. Each time it touched a new page, the CPU found nothing behind it and called the kernel. This is a **page fault**.
3. The kernel gave it a real page, and the program continued without noticing.

| Column | Meaning |
| --- | --- |
| `VSZ` | Everything in the table, in KB. It can be huge and says little |
| `RSS` | What is in real memory now, in KB. Shared pages count in **every** program |

`VSZ` is 224 MB, but `RSS` is only 112 MB: the 100 MB that were used, plus Python itself.

### RSS counts shared memory twice

```boxes
title Three guests share one pizza. Who has eaten how much?
row RSS: everybody says "a whole pizza"
seg guest 1 | 1 pizza | red
seg guest 2 | 1 pizza | red
seg guest 3 | 1 pizza | red
row PSS: divided fairly
seg guest 1 | 1/3 | green
seg guest 2 | 1/3 | green
seg guest 3 | 1/3 | green
```

A web server with 20 worker processes shows 20 times 80 MB. That is not 1600 MB, because the workers share
most of it. The correct number is **PSS**. It divides each shared page by the number of programs that use it.

```console
$ sudo grep -E '^(Rss|Pss|Shared_Clean|Private_Dirty)' /proc/7115/smaps_rollup
Rss:              112280 kB
Pss:              106665 kB
Pss_Dirty:        105524 kB
Pss_Anon:         105524 kB
Pss_File:           1141 kB
Pss_Shmem:             0 kB
Shared_Clean:       6704 kB
Private_Dirty:    105524 kB
```

The calculation of PSS: a page that only you use counts 4 KB. A page that four programs share counts 1 KB for each of them.

| Line | Meaning |
| --- | --- |
| `Rss` | All pages in real memory |
| `Pss` | The fair share |
| `Pss_Dirty` | The part of it that was changed |
| `Pss_Anon`, `Pss_File`, `Pss_Shmem` | The share by kind: own data, files, shared memory |
| `Shared_Clean` | Used by others too, and unchanged: libraries |
| `Private_Dirty` | Only this process, and changed |
| `Private_Clean` | Only this process, and unchanged. `Private_Clean` + `Private_Dirty` is everything that belongs to it alone |
| `Shared_Dirty` | Used by others too, and changed. Typical after `fork`, when the children still use the data of the parent |

You can add PSS values. `Private_Dirty` is roughly what you get back when this one program ends.

**Copy on write** is the reason for much of the sharing. After `fork`, parent and child use the same real
pages. The kernel copies a page only when one of them writes to it. That is why `fork` is fast, even for a
large program.

### The kinds of memory

Every page belongs to one of these kinds. The difference that matters is: **can the kernel take it back?**

| Kind | What it is | Can the kernel take it back? |
| --- | --- | --- |
| Anonymous | Data of programs, without a file behind it | Only by moving it to swap |
| File, clean | A copy of file data that is also on the disk | Yes, at once |
| File, dirty | Changed file data, not yet on the disk | Yes, after writing it |
| Shared memory, tmpfs | Files in `/dev/shm`, `/tmp` and `/run` | Only by moving it to swap |
| Kernel | Tables, network buffers, caches for names and inodes | Partly |

### Every line of `/proc/meminfo` that you need

`free` takes its numbers from this file. These are the lines of our test machine, in KB:

```console
$ cat /proc/meminfo
MemTotal:        3037612 kB
MemFree:         1762408 kB
MemAvailable:    2574116 kB
Buffers:          103588 kB
Cached:           819324 kB
SwapCached:            0 kB
Active(anon):     111520 kB
Inactive(anon):        0 kB
Active(file):     552476 kB
Inactive(file):   357076 kB
Mlocked:            9716 kB
SwapTotal:             0 kB
SwapFree:              0 kB
Dirty:               288 kB
Writeback:             0 kB
AnonPages:        111972 kB
Mapped:            88224 kB
Shmem:              5936 kB
Slab:             139908 kB
SReclaimable:      75944 kB
SUnreclaim:        63964 kB
KernelStack:        3200 kB
PageTables:         5300 kB
CommitLimit:     1518804 kB
Committed_AS:     488864 kB
HugePages_Total:       0
Hugepagesize:       2048 kB
...
```

| Line | Meaning |
| --- | --- |
| `MemTotal` | All memory that the kernel can use. A little less than you bought |
| `MemFree` | Really empty. Small on a healthy server |
| **`MemAvailable`** | How much new programs can get without swap. The kernel estimates it from the free memory and the cache that it can give back |
| `Buffers` | Cache for the structure of the disks, such as directories of ext4 |
| `Cached` | Contents of files, and **also** `Shmem` |
| `Active`, `Inactive` | Used recently, or not. The kernel takes from `Inactive` first. `(anon)` is program data, `(file)` is file data |
| `Mlocked` | A program does not allow this memory to be swapped |
| `Dirty` | Must still be written to the disk |
| `Writeback` | Is being written at this moment |
| **`AnonPages`** | The data of all programs. Cannot be given back without swap |
| `Mapped` | Files that programs use as memory, such as libraries |
| **`Shmem`** | Shared memory and files in tmpfs. Cannot be given back either |
| `Slab` | Memory of the kernel for its small objects |
| `SReclaimable`, `SUnreclaim` | The part of `Slab` that can be given back, and the part that cannot. If `SUnreclaim` grows for days, the kernel or a driver has a leak |
| `KernelStack`, `PageTables` | Grow with the number of threads, and with the size of the programs |
| `CommitLimit`, `Committed_AS` | See [Overcommit](#overcommit-more-promises-than-memory) |
| `HugePages_Total`, `Hugepagesize` | See [Huge pages](#huge-pages) |

**Check the sum.** Where are the 3037 MB? (Here we divide the KB by 1000. `free -m` divides by 1024 and shows 2966 for the same memory. Use one way for the whole sum, or some MB seem to be missing.)

- Free: 1762 MB
- File cache: `Buffers` + `Cached` = 923 MB
- Programs: `AnonPages` = 112 MB
- Kernel: `Slab` + `KernelStack` + `PageTables` = 148 MB

Together 2945 MB. The rest belongs to the kernel in other places. If your sum has a gap of several gigabytes, look at [Memory without a process](#memory-without-a-process).

`sudo slabtop -o` shows what the kernel itself uses:

```console
$ sudo slabtop -o
  OBJS ACTIVE  USE OBJ SIZE  SLABS OBJ/SLAB CACHE SIZE NAME
 72156  72156 100%    0.19K   3436       21     13744K dentry
 52845  52620  99%    0.10K   1355       39      5420K buffer_head
 25024  24463  97%    0.67K   1088       23     17408K proc_inode_cache
```

`OBJS` is the number of objects, `ACTIVE` how many are in use, `USE` the same as a percentage, `OBJ SIZE` the size of one, and `SLABS` and `OBJ/SLAB` how they are packed. **`CACHE SIZE` is the memory that this line uses.**
`dentry` are names of files, and `..._inode_cache` are inodes. They are large after a
program has looked at millions of files. This is normal, and they can be given back.

**The memory map of one process.** `/proc/PID/maps` lists the pieces of its memory:

```console
$ head -2 /proc/self/maps
572de3d5d000-572de3e51000 r--p 00000000 fd:01 4421    /usr/lib/cargo/bin/coreutils/head
572de3e51000-572de4321000 r-xp 000f4000 fd:01 4421    /usr/lib/cargo/bin/coreutils/head
```

| Column | Meaning |
| --- | --- |
| `572de3d5d000-...` | From which address to which |
| `r-xp` | May be read, written, executed. The last letter: `p` is private, so a change is seen only by this process. `s` is shared |
| `000f4000` | From which place in the file |
| `fd:01` | The device with the file |
| `4421` | The inode of the file. 0 means that there is no file |
| The rest | The file, or a word such as `[heap]` and `[stack]` |

### The page cache

When a program reads a file, the kernel keeps the data in free memory. The next read comes from there. We
empty the cache first and then read a file of 200 MB twice:

```console
$ sync; echo 3 | sudo tee /proc/sys/vm/drop_caches
$ time -p cat /var/tmp/big > /dev/null
real 0.99
$ time -p cat /var/tmp/big > /dev/null
real 0.12
$ free -m
               total        used        free      shared  buff/cache   available
Mem:            2966         443        2315           4         358        2522
```

The number 3 means "throw away everything that can be read again": 1 is only the page cache, 2 the names and inodes of files, and 3 both. `sync` comes first, because changed data cannot be thrown away before it is on the disk. Do this only for tests. It makes the machine slower, not faster. `time -p` prints the times in a short form.

1. The first read came from the disk.
2. The second read came from memory and was eight times faster.
3. The file is now in `buff/cache`: 200 of the 358 MB belong to it. `available` still counts them, because this memory can be given back at once.

(The columns do not add up to `total`: `used` is `total` minus `available`, so a part of the cache is counted in both.)

So "memory is 95% full" is good news when most of it is cache. **Look at `available`**, not at `free`. Never
empty the cache on a server to "free memory". It only makes the next reads slow.

**What does `time` say?** It shows three times:

```console
$ time sleep 1

real    0m1.140s
user    0m0.091s
sys     0m0.047s
```

| Line | Meaning |
| --- | --- |
| `real` | The time on the clock on the wall |
| `user` | The time in which a CPU worked on the program itself |
| `sys` | The time in which a CPU worked for it **in the kernel**, for example to read files |

Now compare. If `real` is much bigger than `user` + `sys`, the program was **waiting**: for the disk, the network, or simply for `sleep`. If `user` + `sys` is bigger than `real`, several CPUs worked at the same time.

**The memory for names.** The kernel also remembers names of files and inodes. `vm.vfs_cache_pressure` (100 by default) says how willingly it gives this memory back. A higher number means sooner.

**Databases go around the cache.** They often have a cache of their own. To avoid keeping everything twice, they read with `O_DIRECT`, past the page cache. Then you must set the size of their cache yourself, for example `innodb_buffer_pool_size` for MySQL. The kernel does not do it for you.

**Reading ahead.** If a program reads a file from the beginning to the end, the kernel notices this. It loads the next pieces before anybody asks. This is **readahead**. It is good for backups and films. For a database that jumps here and there, it loads things that nobody wants.

```console
$ cat /sys/block/vda/queue/read_ahead_kb
8192
$ sudo blockdev --getra /dev/vda
16384
```

Both numbers say the same: 8,192 KiB are 16,384 sectors of 512 bytes. `vda` is the disk of our virtual machine. `sudo blockdev --setra 256 /dev/vda` changes the value until the next restart. Many systems have 128 KiB as the default. Measure before and after a change.

### What happens when you write

```scene
title "Finished" does not mean "on the disk"
p gear 0,0.6 "Program" "save!"
c list 50,0.6 "Cache" "in memory"
d disk 100,0.6 "Disk"
step The program saves. The kernel puts the data into memory and says at once: "Done." | p>c "write" blue ; c>p "done" green | hi c
step Some seconds later, it carries the data to the disk, in peace and quiet. | c>d "later" gray | hi d
step If the power fails **in between**, it is gone, although it said "done". | | hi c
step Whoever must be sure says `fsync`, and waits until the disk has confirmed it. | p>c>d "fsync" orange | hi p,d
```

A write also goes to memory first:

```mermaid
flowchart LR
  P[Program calls write] --> C["Page cache<br/>the page is now dirty"]
  C -->|a few seconds later| D[Disk]
  P -.->|fsync waits until the data is here| D
```

1. `write` copies the data into the cache and returns. The program continues at once.
2. The kernel writes dirty pages to the disk in the background, normally within about 30 seconds.
3. If the power fails in between, these last seconds are lost. A program that cannot accept this calls `fsync` and waits.

Two settings control the amount. At `vm.dirty_background_ratio` (10% of the available memory) the kernel
starts to write. At `vm.dirty_ratio` (20%) it makes the programs wait.

This explains a common mystery: copying a large file is very fast, and then suddenly everything stands still.
The limit was reached, and now all writers wait for the disk. `grep -E 'Dirty|Writeback:' /proc/meminfo`
shows it. On machines with very much memory and slow disks, smaller limits
(`vm.dirty_bytes`, `vm.dirty_background_bytes`) make the pauses shorter.

**How much can be lost in a power cut?** Two numbers decide:

| Setting | Value | Meaning |
| --- | --- | --- |
| `vm.dirty_writeback_centisecs` | 500 | The writer wakes up every 5 seconds |
| `vm.dirty_expire_centisecs` | 3000 | It writes what has been dirty for more than 30 seconds |

So without `fsync`, the last 30 to 35 seconds can be missing.

**Percent or bytes.** The limits exist twice: `vm.dirty_ratio` in percent and `vm.dirty_bytes` in bytes. Only one counts. If you set the one, the other shows 0.

**How do databases stay fast, although they use `fsync` for every order?** With two tricks. They first write only a short line at the end of one file, the **write-ahead log**, because writing in a row is fast. And they collect several orders and confirm them together with one `fsync`.

**The price of smaller limits.** Example values for a server with much memory: `vm.dirty_background_bytes` 256 MB, and `vm.dirty_bytes` 1 GB. Now the pauses are shorter. But the memory catches short bursts less well. Programs must wait for the disk earlier, and copying a large file **looks** slower.

### Memory without a process

```guess
? All programs together use 300 MB. But 700 MB are used. Where are the other 400?
- That is a fault in the calculation
+ For example in files in `/tmp`
- In the graphics card
! On a modern Ubuntu, `/tmp` does not lie on the disk. It lies **in memory**. A file of 400 MB there takes away 400 MB from your programs, until somebody deletes it. No process in `top` will ever tell you.
```

You add up all programs and get 300 MB. But 700 MB are used. The usual suspect is a file in memory:

```console
$ df -h /dev/shm
Filesystem      Size  Used Avail Use% Mounted on
tmpfs           1.5G  400M  1.1G  27% /dev/shm
$ grep -E 'Shmem:|AnonPages' /proc/meminfo
AnonPages:        359936 kB
Shmem:            414812 kB
```

A **tmpfs** is a filesystem that lives in memory. On Ubuntu 26.04, `/tmp` is one too. A file there uses
memory until somebody deletes it, even after the program that wrote it has ended. In `free`, it is in the
columns `shared` **and** `buff/cache`, but it can **not** be given back like the other cache.

Check these places in this order:

1. `df -h -t tmpfs` for files in memory.
2. `sudo slabtop -o` for the kernel.
3. `grep HugePages_Total /proc/meminfo` for reserved huge pages.
4. In a virtual machine, `Balloon` in `/proc/meminfo`: the host has taken memory back.

### Swap

```scene
title Swap is a box in the cellar, for notes that nobody needs now
m chip 0,0.6 "Memory" "the desk"
s disk 100,0.6 "Swap" "a box in the cellar"
m -- s
step Something has not been used for days. It goes into the cellar, and there is more space on the desk. **That is good.** | m>s "once" green | hi s
step The desk is much too small. Down, up, down, up. Nobody works any more, everybody is only carrying things. **That is bad.** | m>s "all the time" red ; s>m "all the time" red | hi m,s
```

Swap is space on a disk for anonymous pages that nobody has used for a long time. A server without swap has
no place for them. Then the kernel can only remove file pages, also the code of running programs, and must
read them again a moment later. The machine becomes very slow **before** the out-of-memory killer acts.

```console
$ sudo fallocate -l 256M /swapfile
$ sudo chmod 600 /swapfile
$ sudo mkswap /swapfile
$ sudo swapon /swapfile
$ swapon --show
NAME      TYPE SIZE USED PRIO
/swapfile file 256M   0B   -1
```

| Command | What it does |
| --- | --- |
| `fallocate -l 256M` | Creates a file of this size |
| `chmod 600` | Only root may read it, because it will contain memory of all programs |
| `mkswap` | Writes the header for swap |
| `swapon` | Starts to use it. `swapoff` stops: it needs enough free memory for everything in it |

In `swapon --show`, `TYPE` is `file` or `partition`, `USED` is how much is in it, and `PRIO` is the priority. If there are several, the higher number is filled first.

How much swap? There is no exact rule. 2 to 4 GB are enough on most servers. It is a place for things that nobody needs, not a replacement for memory. A laptop that should hibernate needs as much as it has memory.

For the next boot, add `/swapfile none swap sw 0 0` to `/etc/fstab`.

- Swap that is **used** is no problem. Swap that is **moving** is one: look at `si` and `so` in `vmstat 1`. `si` ("swap in") is how many KB per second come back from swap into memory, and `so` ("swap out") how many KB go out. We gave a program less memory than it needs:

  ```console
  $ vmstat 1 4
  procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
   r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
   1  0 156696 646140  42544 1982312    5   27   883  1043 1742    4 49 28 23  0  0  0
   1  0 156696 647084  42544 1982312 17664 17128 17664 17128 4918 1458 10 48 39  3  0  0
   1  0 156696 647084  42544 1982312 13696 14080 13696 14080 4455 1108  4 46 48  2  0  0
   1  0 156696 647084  42544 1982312 15264 14604 15264 14604 4683 1250  4 43 49  4  0  0
  ```

  `swpd` says that 156 MB are in swap. That alone would be fine. But 13 to 17 MB per second go in **and** out, in every line. The machine carries the same pages back and forth all the time. (Ignore the first line. It is the average since the start.)
- `vm.swappiness` (0 to 200, default 60) says how readily the kernel swaps programs rather than dropping file data. It is not a percentage of memory.
- **zram** and **zswap** compress memory. In plain words: you do not carry the winter clothes to the cellar, you press them into a vacuum bag and keep them in the room.

  | | What it is | Needs a disk? |
  | --- | --- | --- |
  | **zram** | A swap device that is **in memory** itself. What goes there is compressed, often to a third | No. When it is full, it is full |
  | **zswap** | A compressed waiting room **in front of** your normal swap. Only what does not fit goes on to the disk | Yes, it needs real swap behind it |

  Both are much faster than a disk. They help on machines with little memory or a slow disk, such as small cloud machines and laptops. The price is CPU time for the compression, and the compressed pages still need some memory. They do not help when the programs really use all their memory all the time.

**Who is in the swap?** Each process says it in its status file:

```bash
grep VmSwap /proc/[0-9]*/status | sort -k2 -n | tail -5
```

This lists the five with the most. `top` can show a column `SWAP`.

**`thrashing`.** This is the name of the state in which the machine only carries pages in and out and does no real work any more. Everything takes minutes. More swap does not help here. Less work or more memory does.

**What does the number in `vm.swappiness` mean?** It compares two ways to get space: move pages of programs into the swap, or throw away cached files.

| Value | Meaning |
| --- | --- |
| 0 | Avoid swap as long as possible. It is **not** off |
| 60 | The default: rather throw away files |
| 100 | Both cost the same |
| above 100 (up to 200) | Prefer swap. Good for zram, because it is faster than any disk |

**Several swap areas.** The one with the higher priority is filled first. If two have the **same** priority, the kernel uses them in turn, and this is faster with two disks. `swapon -p 10 /dev/sdb2` sets it, or `pri=10` in `/etc/fstab`.

**Rules for a swap file.** It must have no holes, because the kernel writes directly to its blocks. So create it with `fallocate` or `dd`, never with `truncate`. `fallocate` reserves real blocks at once. `truncate` only writes down a size. A file is practically as fast as a partition.

**Hibernation** writes the whole memory into the swap and switches the machine off. At the next start, the kernel must know where it is: `resume=UUID=...` on its line.

**When is no swap better?** When a quick end is better than a slow machine, for example in a cluster where another server takes over. Or when secrets must never reach a disk.

**zram by hand.** This is swap in the memory, but compressed:

```console
$ sudo modprobe zram
$ sudo zramctl --find --size 256M --algorithm zstd
/dev/zram0
$ sudo mkswap /dev/zram0
$ sudo swapon -p 100 /dev/zram0
$ zramctl
NAME       ALGORITHM DISKSIZE DATA COMPR TOTAL STREAMS MOUNTPOINT
/dev/zram0 zstd          256M   4K   58B   20K         [SWAP]
```

| Column | Meaning |
| --- | --- |
| `DISKSIZE` | So much may go in, **before** compression. Nothing is reserved |
| `DATA` | So much is in it now |
| `COMPR` | So much is left after compression |
| `TOTAL` | So much memory it really costs |

`DATA` divided by `TOTAL` tells you whether it is worth it. To have it at every start, use `systemd-zram-generator` with the file `/etc/systemd/zram-generator.conf`. In a power cut, you lose nothing more than with swap on a disk: swap is worthless after a restart anyway. Only hibernation is impossible.

**`kswapd0` needs a lot of CPU.** It is a thread of the kernel. When little memory is free, it makes room in the background: it throws away cache and moves pages to the swap. If it works for minutes, the memory is too small for what is running. It cannot be killed, and it is not the culprit. It only cleans up. Look for the program that takes the memory.

**Sleep or hibernate?** With **suspend**, everything is off except the memory. The machine is awake in a second. But if the power fails, the content is lost. With **hibernate**, the memory is written to the swap, and the machine is really off. This takes longer, and the swap must be large enough.

**The boot waits: `Gave up waiting for suspend/resume device`.** The initramfs looks for the swap of the last hibernation, and this partition no longer exists. The old UUID can be in two places. Correct both, then build the initramfs again (`sudo update-initramfs -u`):

- `RESUME=` in `/etc/initramfs-tools/conf.d/resume` (on systems with initramfs-tools). `RESUME=none` switches it off.
- `resume=` in the line of the kernel, in `/etc/default/grub`. After that, run `sudo update-grub`.

**Which method for zram?** `lz4` is faster. `zstd` usually makes the data smaller. If memory is very short, take `zstd`, and if the CPU is weak, `lz4`.

**A partition or a logical volume as swap.** A file is the easiest way. But you will also meet the two others, and in the exams for administrators you must add swap **without** switching off the swap that is already there.

*A partition.* Make it with `fdisk`, with the type `swap`. (The way is on the [storage page](/linux/09-storage/#partitions).) Then:

```console
$ sudo mkswap /dev/loop0p1
Setting up swapspace version 1, size = 100 MiB (104853504 bytes)
no label, UUID=ca259f8b-6b7b-4df0-ba58-28286eec449e
```

Write a line with this UUID into `/etc/fstab`. There is no directory, so the second word is `none`:

```text
UUID=ca259f8b-6b7b-4df0-ba58-28286eec449e  none  swap  defaults  0  0
```

Now switch on everything that is in the file, and look:

```console
$ sudo systemctl daemon-reload
$ sudo swapon -a
$ swapon --show
NAME         TYPE      SIZE USED PRIO
/dev/loop0p1 partition 100M   0B   -1
```

`swapon -a` leaves swap alone that is already on. So nothing is interrupted.

*A logical volume.* Only the first step is different: `sudo lvcreate -L 1G -n swap vg1`. After that, `sudo mkswap /dev/vg1/swap`, a line in `/etc/fstab` with `/dev/vg1/swap` or the UUID, and `sudo swapon -a`. In `swapon --show`, it has a name such as `/dev/dm-0`.

`mkswap` destroys what is on the device. Look twice at the name.

**Switch on zswap.** Now: `echo 1 | sudo tee /sys/module/zswap/parameters/enabled`. For each start: `zswap.enabled=1` on the line of the kernel. `max_pool_percent` (20) says how much of the memory the compressed pages may use at most.

**Change the size of zram.** While it is in use, you get `Device or resource busy`. So: `sudo swapoff /dev/zram0`, then `sudo zramctl --reset /dev/zram0`, then make it anew with the new size. If a file does it at each start (`/etc/systemd/zram-generator.conf`), it looks like this:

```ini
[zram0]
zram-size = min(ram / 2, 4096)
compression-algorithm = zstd
swap-priority = 100
```

The size is in MB: half of the memory, but at most 4 GB. A high priority means that this swap is used before the one on the disk.

**A swap file on Btrfs** has special needs, because the kernel writes directly to fixed places on the disk: no copy-on-write, no compression, no holes, and no snapshots of its subvolume. One command does everything right: `sudo btrfs filesystem mkswapfile --size 4g /swap/swapfile`. *We did not run it.*

**Java and swap do not like each other.** From time to time, Java cleans up its memory (*garbage collection*). For this, it walks through **all** of it. Pages that lie in the swap must all come back, and meanwhile the program stands still. So keep such programs out of the swap: `MemorySwapMax=0` in the unit.

**The program stops for seconds, although there is enough memory.** This can also be the garbage collection: many of these programs stop all threads for it. The log proves it. Start Java with `-Xlog:gc`, or watch it with `jstat -gcutil PID 1000`. If the times fit, change the size of its memory or the kind of the collector.

### Overcommit: more promises than memory

```fact
Linux is an airline: it sells more seats than the plane has.
This nearly always goes well, because some passengers never come. And if all of them come? Then somebody has to get off. In Linux, this has a rather dark name: the **OOM killer**.
```

Programs reserve much more than they use. So the kernel promises more memory than it has. This is called
**overcommit**. It works well until too many programs use what they were promised. Then the
[OOM killer](/linux/15-cgroups/#the-oom-killer) ends one of them.

| `vm.overcommit_memory` | The kernel |
| --- | --- |
| 0 (default) | Refuses only a single request that is larger than **all** memory plus swap |
| 1 | Always says yes. Redis asks for this, see below |
| 2 | Never promises more than swap plus a part of the memory (`CommitLimit`). Programs get an error early |

**Why does `fork` need a promise?** Redis has 10 GB of data and wants to save it to the disk while it goes on working. So it makes a copy of itself with `fork`, and the copy writes the data. The copy costs almost nothing at first: both use the **same** pages, and the kernel copies a page only when one of them changes it (**copy-on-write**). But the kernel must think of the worst case: both change everything. Then they need 20 GB. So it counts the 10 GB a second time as a promise. We tried it with a program that had 800 MB on our machine with 3 GB. More than 2 GB were free:

| Mode | `fork` |
| --- | --- |
| 0 | `fork worked` |
| 2 | `[Errno 12] Cannot allocate memory`, because the second 800 MB passed the `CommitLimit` |

So on a current kernel, this error usually means that mode 2 is set, or that a limit of the [control group](/linux/15-cgroups/) or the container was reached. Older kernels were stricter in mode 0, and there it happened too. This is why Redis still prints its warning and asks for mode 1. With mode 1, the kernel always says yes. The risk is real, but small: if Redis changes very much during the backup, the memory can really run out.

We tried mode 2 on our test machine. 2.4 GB were available, and a program asked for 2 GB, without using them yet:

```console
$ sudo sysctl vm.overcommit_memory=2
vm.overcommit_memory = 2
$ python3 -c 'import mmap; mmap.mmap(-1, 2*1024**3)' 2>&1 | tail -1
OSError: [Errno 12] Cannot allocate memory
$ grep Commit /proc/meminfo
CommitLimit:     1518808 kB
Committed_AS:     413336 kB
$ sudo sysctl vm.overcommit_memory=0
vm.overcommit_memory = 0
```

The Python line asks for 2 GB (`2*1024**3` bytes) and does nothing with them. The last command goes back to the default. Do not forget it after a test.

Where does the limit of 1518 MB come from? `vm.overcommit_ratio` is 50 by default. So `CommitLimit` is all swap (none here) plus 50% of the 3037 MB.

`Committed_AS` is the sum of all promises. The request would have passed `CommitLimit`, so the kernel refused it
although the memory was free. Some database guides recommend this mode. Use it only after a test with your real programs.

**An exact limit.** `vm.overcommit_ratio` is a percentage. On a very large server, one percent is already a lot. `vm.overcommit_kbytes` sets the same part as an exact number in KiB. 240 GiB are `251658240`. If one of the two is set, the other one becomes 0.

**What is counted in `Committed_AS`?** Private memory that may be written counts completely, whether it is used or not. Shared memory without a file also counts. Files that are only read, such as programs and libraries, do not count, because they can be read again from the disk at any time.

### Huge pages

With 4 KB pages, a database with 64 GB needs 16 million table entries. The CPU keeps only a few thousand of
them ready, in the **TLB**, and must look up the others in memory. Larger pages of 2 MB need 512 times fewer
entries.

| Kind | How it works | Use |
| --- | --- | --- |
| Transparent huge pages | The kernel uses them by itself. `/sys/kernel/mm/transparent_hugepage/enabled` shows `always`, `madvise` or `never` | Ubuntu uses `madvise`: only programs that ask for it |
| Reserved huge pages | You set aside a number with `vm.nr_hugepages` | Databases such as PostgreSQL or Oracle, virtual machines |

Reserved huge pages are gone for all other programs, even when nobody uses them. A wrong number here is a
typical reason for "missing" memory. Some databases recommend turning transparent huge pages off, because
building them can cause short pauses. Follow the documentation of the program.

**Reserve huge pages,** step by step. PostgreSQL shall have 2 GB of them:

1. Calculate: 2 GB are 2048 MB, and one page has 2 MB. So you need 1024 pages, and some more for safety.
2. Set it: `sudo sysctl -w vm.nr_hugepages=1050`. For every boot, write the line into a file in `/etc/sysctl.d/`. Early at boot is best, because later the kernel may not find enough free areas of 2 MB.
3. Check what you got. We asked for 64 on our machine:

```console
$ grep -E '^HugePages|^Hugepagesize' /proc/meminfo
HugePages_Total:      64
HugePages_Free:       64
HugePages_Rsvd:        0
HugePages_Surp:        0
Hugepagesize:       2048 kB
```

| Line | Meaning |
| --- | --- |
| `HugePages_Total` | How many exist. Fewer than you asked for means that there was no room |
| `HugePages_Free` | How many nobody uses at the moment |
| `HugePages_Rsvd` | Promised to a program, but not used yet. They are still counted as free |
| `HugePages_Surp` | Extra pages above your number, if this is allowed |

Here `Free` equals `Total`: nobody uses them, and 128 MB are lost for all others. If it looks like this on your server while the database runs, the database does not use them.

**`HugePages_Total` stays below what you asked for.** Huge pages need a big free area in one piece. On a machine that has been running for a long time, the memory is full of small pieces. `echo 1 | sudo tee /proc/sys/vm/compact_memory` pushes them together. Then set the number again. The safe way is `hugepages=512` on the line of the kernel, because at the start everything is still free.

Reserved huge pages never go into the swap.

**A program sometimes stops for a moment.** With transparent huge pages, the kernel must find 2 MiB in one piece. If there is none, it must move other pages away. Who waits for this? The file `/sys/kernel/mm/transparent_hugepage/defrag` says it. The active value is in brackets:

```console
$ cat /sys/kernel/mm/transparent_hugepage/defrag
always defer defer+madvise [madvise] never
```

| Value | Who waits? |
| --- | --- |
| `always` | Each program that could get a huge page. This gives small stops |
| `defer` | Nobody. The kernel does it in the background |
| `madvise` | Only programs that have asked for huge pages |
| `defer+madvise` | Programs that have asked wait. For the others, it is done in the background |
| `never` | Nobody, and it is not done |

**PostgreSQL and huge pages.** `huge_pages = try` takes normal pages if the reserved pool is too small, and you only notice it if you look. `huge_pages = on` refuses to start then. For a planned database server, `on` is more honest.

**Large pages and `fork`.** Redis saves its data with a trick: it makes a child with `fork`, and both share the memory. When the parent changes one byte, the kernel copies the page. With normal pages, this is 4 KB. In kernels before 5.8, it was 2 MB with transparent huge pages. So the memory grew fast during a backup, and answers were late. Newer kernels split the large page and copy only 4 KB. The documentation of Redis still asks you to switch them off, or to set `madvise`, because they can also cause other delays. `AnonHugePages` in `/proc/meminfo` shows how much memory uses them now. The page about systemd shows how to make the setting permanent with a line for `tmpfiles.d`.

**Pages of 1 GB** need the line of the kernel: `default_hugepagesz=1G hugepagesz=1G hugepages=16`. This reserves 16 GB at the start.

### NUMA: near and far memory

Servers with two processors have two memory banks. Each processor reaches its own bank quickly and the other
one more slowly. This is called **NUMA**.

```bash
numactl -H                                     # the nodes, their memory and the distances
numastat -p PID                                # where the memory of a process is
numactl --cpunodebind=0 --membind=0 COMMAND    # keep a program on one node
```

If a program has its threads on one node and its memory on the other, it runs slower, and no usual tool
shows why. It can also run out of memory on one node while the other one has much free.

How to read `numactl -H` (package `numactl`). Our test machine has only one node, so this example of a machine with two nodes is **made up** to show the form:

```text
available: 2 nodes (0-1)
node 0 cpus: 0 1 2 3
node 0 size: 64000 MB
node 0 free: 1200 MB
node 1 cpus: 4 5 6 7
node 1 size: 64000 MB
node 1 free: 48000 MB
node distances:
node   0   1
  0:  10  21
  1:  21  10
```

- Each node has its own CPUs and its own memory. Node 0 is almost full, and node 1 is almost empty. `free -m` would show 49 GB free and hide the problem.
- The table of distances says how far it is. 10 is "at home". 21 means about 2.1 times as slow.

`numastat -p PID` shows one column for each node, with the MB of this process. If its memory is mainly in the column `Node 1`, but `ps -o psr -p PID` shows that it runs on CPU 2 (node 0), then each access takes the long way.

**Who gets which memory?** A page comes from the node of the CPU that **touches it first**. If one thread fills the whole cache of a database at the start, everything lies on its node, and the other CPUs have a long way. Remedies:

| Command | Meaning |
| --- | --- |
| `numactl --interleave=all CMD` | Spread the pages over all nodes in turn. Good for one big cache for everybody |
| `numactl --membind=1 CMD` | Only from node 1. If it is full, it **fails** |
| `numactl --preferred=1 CMD` | First node 1, and another one if it is full |

Another way is one copy of the program for each node.

**`numastat` without options** counts the pages for each node:

| Counter | Meaning |
| --- | --- |
| `numa_hit` | Got here, and wanted here |
| `numa_miss` | Got here, although another node was wanted |
| `other_node` | Got here by a CPU of another node |

High numbers in the last two mean long ways.

**The kernel tries to help.** With `kernel.numa_balancing = 1`, it watches which node uses a page and moves the page or the task. How does it watch? From time to time, it takes some pages out of the page table. The next access then causes a page fault, and the kernel sees which CPU came. These extra faults and the moving are the price. For programs that you have already pinned, this is only extra work. Switch it off there.

**Free memory far away, or empty the cache here?** `vm.zone_reclaim_mode` decides it. With `0`, the usual value, a program takes free memory from another node. With `1`, the kernel first empties the cache of its own node. For a file server or a database, `1` is bad, because the cache is what makes them fast.

**Two sockets, but only one node?** Then *node interleaving* is on in the firmware (or `numa=off` on the line of the kernel). The memory is spread over both sockets, so about half of it is far away for everybody. `numactl` cannot help then. Change it in the firmware.

**Cards also have a home.** `cat /sys/class/net/NAME/device/numa_node` says to which node a network card belongs. For the highest speed, run the program on the same node, and let the CPUs of this node handle the interrupts of the card.

### Is this server short of memory?

Do not answer with one number. Ask in this order:

| Question | Where | Bad sign |
| --- | --- | --- |
| How much can new programs get? | `free -m`, `available` | Less than about 10%, and falling |
| Do programs wait for memory? | `cat /proc/pressure/memory` | `some avg60` is not near 0 |
| Is swap moving? | `vmstat 1`, `si` and `so` | Not 0 for a long time |
| Is the kernel reading back what it threw away? | `sar -B 1`, column `majflt/s` | High, with a busy disk |
| Was something killed? | `sudo journalctl -k -g oom` | Any line |

`sar` is in the package `sysstat`. `-B` shows the work with pages, each second. `majflt/s` counts **major faults**: a program needed a page that had to be read from the disk. On a machine with enough memory, it is 0 most of the time:

```console
$ sar -B 1 2
04:52:44     pgpgin/s pgpgout/s   fault/s  majflt/s  pgfree/s pgscank/s pgscand/s ...
04:52:45         0.00      0.00   1082.18      0.00    463.37      0.00      0.00 ...
```

`pgpgin/s` and `pgpgout/s` are KB read from and written to the disk, `fault/s` counts all faults (most are harmless), and `pgscank/s` and `pgscand/s` count pages that the kernel looks at because it needs memory. If these two are above 0 all the time, memory is short.

**Reading `/proc/pressure/memory`:**

```console
$ cat /proc/pressure/memory
some avg10=0.00 avg60=0.00 avg300=0.00 total=530
full avg10=0.00 avg60=0.00 avg300=0.00 total=530
```

`some` is the percentage of time in which **at least one** program had to wait for memory. `full` is the time in which **all** of them waited, so nobody worked. The averages are over 10, 60 and 300 seconds, and `total` counts microseconds since the boot.
This is better than any percentage of used memory, because it measures the pain and not the filling. A value of `some avg60=5` means that programs lost 5% of the last minute. The files `cpu` and `io` in the same directory work the same way.

A **major** page fault means that the page had to come from a disk. A **minor** one does not, and is normal.

**A virtual machine never gives memory back?** The host sees only "this page was touched once". It cannot see that the guest has freed it, or uses it only as a cache. So the process of the machine grows up to its full size. A helper in the guest, the **balloon** driver, can return memory to the host.

**`page allocation failure: order:4`.** The kernel itself needed several pages **in one piece** and did not find them. The order is a power of two: 2⁴ = 16 pages, so 64 KiB. There may be enough free memory, but only in small pieces. `cat /proc/buddyinfo` shows it: the first column counts free pieces of 1 page, the next 2 pages, then 4, and so on. Zeros on the right side mean that there are no large pieces.

`GFP_ATOMIC` in the message means that the request could not wait, for example from a network driver. A single message is often harmless: a packet was lost and is sent again. If it comes often, let the kernel keep more memory free, with a higher `vm.min_free_kbytes` (45056 on our machine), or look for a newer driver. Go up in small steps, for example to the double. With a value that is much too high, the machine has no memory left at once.

**`/proc/pressure` does not exist?** Red Hat builds it in, but leaves it switched off. `sudo grubby --update-kernel=ALL --args=psi=1` and a restart switch it on.

## Worked example

**Problem:** the memory of a service grows by 1 GB each day. Is this a leak?

1. **Measure over time.** `RSS` alone is not enough. Record `Pss_Anon` and `Pss_File` from `smaps_rollup` every hour.
2. **Which part grows?** If only the file part grows, it is cache, and the kernel will take it back. Here `Pss_Anon` grows. This is data of the program.
3. **Does it stop?** Many programs fill their own cache in the first hours. A line that becomes flat is not a leak. Here it rises all the time.
4. **Does it follow the traffic?** Compare with the number of requests. A leak usually grows with each request, or with each error.
5. **Limit the damage today:** set `MemoryHigh=` (from here on, the kernel slows the service down), `MemoryMax=` (here it is ended) and `Restart=on-failure` in the unit. So the service is ended and started again before it hurts the others. See [Control groups](/linux/15-cgroups/).
6. **Give the developers evidence:** the graph, the version in which it began, and a memory profile from the tools of that language.

`pmap -x PID | sort -k3 -rn | head` shows the largest areas of a process:

```console
$ pmap -x 35584 | head -2; pmap -x 35584 | sort -k3 -rn | head -4
35584:   bash /tmp/gp.sh
Address           Kbytes     RSS   Dirty Mode  Mapping
total kB            7948    3800     296
0000719e76c28000    1632    1248       0 r-x-- libc.so.6
000064cf957ae000    1036     840       0 r-x-- bash
0000719e76dc0000     312     248       0 r---- libc.so.6
```

`Kbytes` is the reserved size, `RSS` the part that is really in memory (column 3, so we sort by it), and `Dirty` the part that was changed. `Mode` are the rights: read, write, execute. `Mapping` is the file, or `[ anon ]` for the program's own data. Many areas marked `[ anon ]` that
grow support the idea of a leak.

## Demo lab

Files are in
[`labs/linux/23-memory`](https://github.com/prasaisushant/learn/tree/main/labs/linux/23-memory).

1. `sudo ./setup.sh`. Expected: `Ready.` and an example command.
2. Start `python3 /opt/lab-mem/hold.py 200 100 &` and look at it with `ps -o pid,vsz,rss,cmd -C python3`. Expected: `VSZ` is about 224000, and `RSS` about 112000.
3. Read `/proc/PID/smaps_rollup` for this process. Expected: `Private_Dirty` is about 100 MB.
4. Create a file with `dd if=/dev/zero of=/var/tmp/big bs=1M count=200`, empty the cache as shown above, and read the file twice with `time`. Expected: the second time is much faster.
5. Write a file into `/dev/shm` with `head -c 100M /dev/zero > /dev/shm/x` and compare `free -m` before and after. Expected: `shared` grows by 100. Delete the file.
6. End the program with `kill %1`, and delete `/var/tmp/big`.
7. When you have finished the exercises too, run `sudo ./teardown.sh`.

## Exercises

**Recall**

1. What is the difference between `VSZ` and `RSS`?
2. What is a dirty page?
3. Why is `free` in `free -m` usually small on a healthy server?

**Apply**

4. Show the real share of memory (PSS) of the process with PID 1.
5. Show how much memory files in `/dev/shm` and `/tmp` use.
6. Create a swap file of 1 GB that is used after each boot.

**Troubleshoot**

7. Used memory is 10 GB, but all processes together have 4 GB. Name four places to look.
8. A copy to a slow disk is fast for ten seconds, and then all programs hang. Why?
9. A program gets "Cannot allocate memory", but `available` shows 8 GB. What do you check?

**Design**

10. Do you give a database server swap? Give reasons.
11. A service has 20 worker processes with 200 MB `RSS` each. How do you find out how much memory you need for 40?
12. Which memory alarm would you set for 100 servers?

<details>
<summary>Solutions</summary>

1. `VSZ` is everything that the program has reserved or mapped. `RSS` is what is in real memory now.
2. A page with changed file data that is not on the disk yet.
3. The kernel uses free memory for the page cache, and gives it back when it is needed.
4. `sudo grep '^Pss:' /proc/1/smaps_rollup`
5. `df -h -t tmpfs`
6. `fallocate`, `chmod 600`, `mkswap`, `swapon`, and the line `/swapfile none swap sw 0 0` in `/etc/fstab`.
7. Files in tmpfs, memory of the kernel (`slabtop`), reserved huge pages, and in a virtual machine the balloon.
8. The writes went to the page cache. Then `vm.dirty_ratio` was reached, and every program that writes must wait for the disk.
9. `vm.overcommit_memory` and `CommitLimit`, a limit of the cgroup, `ulimit -v`, and on NUMA machines the free memory of each node.
10. A small one, with a low `vm.swappiness`. It takes pages that are never used and gives you time to react. It must not become a place for active data, so alert when swap is moving.
11. Split the memory into a private and a shared part. In `sudo cat /proc/PID/smaps_rollup`, `Private_Clean` + `Private_Dirty` is the private part of **one** worker. The shared part is: the sum of `Pss` of all 20 workers, minus 20 × private. Then 40 workers need `40 × private + shared`. We tried it with 3 workers of 57 MB `RSS`: each had 10.4 MB private, and the three `Pss` were 21.7 MB each, 65 MB together. So shared is 65 − 31 = 34 MB. Forty of these workers would need about 450 MB, and not 40 × 57 = 2280 MB. Then test it.
12. Pressure (`some avg60`), low `available` for some minutes, and every OOM kill. Not "used memory over 90%".

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "The server had 650 MB more memory available this morning. Monitoring says that a
service uses 2 GB, but the machine has only 3 GB and still works. Where is the memory?"

Find both parts, explain the 2 GB, and get the memory back.

<details>
<summary>Solution</summary>

1. `ps -eo pid,vsz,rss,cmd --sort=-rss | head -3` shows `hold.py` with `VSZ` 2067096 and `RSS` 266192. Monitoring looked at the virtual size. The service really uses about 260 MB. `cat /proc/PID/cgroup` names it: `lab-cache.service`.
2. About 400 MB are still missing. `free -m` shows 405 under `shared`. `df -h -t tmpfs` shows 400M in `/dev/shm`, and `ls -lh /dev/shm` shows `lab-export.tmp`. No process uses it.
3. `sudo systemctl stop lab-cache` and `sudo rm /dev/shm/lab-export.tmp`. `free -m` shows the memory again.

On a real server, first ask who needs the file: `sudo lsof /dev/shm/lab-export.tmp`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A program has `VSZ` 8 GB and `RSS` 200 MB. How much real memory does it use now?
- 8 GB
+ About 200 MB
- 8.2 GB
! `VSZ` is only what was reserved or mapped.

? Which column of `free` shows what new programs can get? Type its name.
~ available
! It includes the cache that can be given back.

? 20 processes share the same library. Which number can you add up correctly?
- RSS
- VSZ
+ PSS
! PSS divides shared pages by the number of programs that use them.

? What does the kernel do with memory that nobody needs?
- It keeps it empty
+ It uses it for the page cache
- It turns it off
! Reading a file again is then much faster.

? A program calls `write` and gets success. Where is the data?
- Always on the disk
+ In memory, and later on the disk
- In swap
! Only `fsync` waits until it is on the disk.

? Which kind of memory can the kernel take back at once?
+ Clean file pages
- Data of programs
- Files in `/dev/shm`
! The data is also on the disk, so the copy can be dropped.

? A file of 5 GB is in `/dev/shm`. No program has it open. How much memory does it use?
- None
+ 5 GB
- It is on the disk
! It stays until somebody deletes it.

? Swap is 40% used, and `si` and `so` are 0 all day. What do you do?
+ Nothing, this is fine
- Add memory now
- Restart the server
! Old pages are in swap and nobody needs them. Movement would be the problem.

? What is copy on write?
- A backup of memory
- Writing each page twice
+ Two processes share a page until one of them changes it
! This makes `fork` fast.

? Type the command that shows memory used by the kernel's own caches, once and without a live screen.
= slabtop -o
= sudo slabtop -o
! `Slab` in `/proc/meminfo` is the total.
```

## Common mistakes

- **Alarms on "used memory".** Use pressure and `available`.
- **Emptying the page cache with a cron job.** It only makes the server slower.
- **Adding up RSS.** Shared memory is counted many times.
- **"No swap makes it faster."** Without swap, a shortage makes the machine hang earlier.
- **Copying memory settings from the internet.** Measure first, change one value.
- **Large files in `/tmp`.** On Ubuntu 26.04, they are in memory. Use `/var/tmp`.

## In production

- **Containers:** the page cache of a container counts towards its limit, but it can be given back. Look at `anon` in the file `memory.stat` of its [control group](/linux/15-cgroups/) before you raise a limit.
- **Kubernetes:** the "working set" that `kubectl top` shows is the use without inactive file pages. It decides about evictions. An `emptyDir` with `medium: Memory` is a tmpfs, and it counts towards the memory limit.
- **Java and other runtimes** reserve a heap. Set its maximum below the limit of the container, because threads and buffers need memory as well.
- **Virtual machines:** the host can take memory back with a balloon driver. The guest then has less without a visible reason.

## Oral questions

1. *A server shows 95% used memory. Is that a problem?* Strong answer: page cache, `available`, pressure, swap movement. ([Is this server short of memory?](#is-this-server-short-of-memory))
2. *Explain VSZ, RSS and PSS.* Strong answer: reserved, present, and the fair share of shared pages. ([Reserved is not used](#reserved-is-not-used), [RSS counts shared memory twice](#rss-counts-shared-memory-twice))
3. *What happens to data after `write`?* Strong answer: page cache, dirty pages, limits, `fsync`. ([What happens when you write](#what-happens-when-you-write))
4. *The processes do not explain the used memory. Where do you look?* Strong answer: tmpfs, kernel, huge pages, balloon. ([Memory without a process](#memory-without-a-process))
5. *What is overcommit, and what does it have to do with the OOM killer?* Strong answer: promises against real use, the three modes, and who pays when it fails. ([Overcommit](#overcommit-more-promises-than-memory))

## Cheat sheet

| Task | Command |
| --- | --- |
| Overview | `free -m` |
| Largest processes | `ps -eo pid,vsz,rss,cmd --sort=-rss \| head` |
| Real share of a process | `sudo cat /proc/PID/smaps_rollup` |
| Areas of a process | `pmap -x PID` |
| Files in memory | `df -h -t tmpfs` |
| Kernel caches | `sudo slabtop -o` |
| Pressure | `cat /proc/pressure/memory` |
| Movement of swap | `vmstat 1` |
| Data waiting for the disk | `grep Dirty /proc/meminfo` |
| NUMA nodes | `numactl -H` |

## Primary sources

- [Linux kernel: memory management concepts](https://docs.kernel.org/admin-guide/mm/concepts.html)
- [Linux kernel: settings in /proc/sys/vm](https://docs.kernel.org/admin-guide/sysctl/vm.html)
- [Linux kernel: overcommit](https://docs.kernel.org/mm/overcommit-accounting.html)
- `man 5 proc_meminfo`, `man 1 free`, `man 8 swapon`, `man 8 numactl`

```next
You have saved Mira money, and you read `available` before you read `free`.
Until Tuesday, 9:04. Lena starts a large yearly report. Suddenly the shop is gone. Not the report. **The database.** In the log stands: `Killed process 1182 (postgres)`. The innocent one had to go. Who decides this? And can you influence it?
/linux/15-cgroups/ | Control groups and memory
```
