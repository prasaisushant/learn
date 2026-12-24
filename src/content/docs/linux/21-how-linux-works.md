---
title: How Linux fits together
description: System calls, shared libraries, devices, pipes and /proc, and what really happens when you start a program.
sidebar:
  label: How Linux fits together
  order: 14.6
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, glibc 2.43.*

```story
"What **really** happens when I press Enter?" asks Lena.
You take a napkin. You draw nine boxes. In the middle of the fourth one, she interrupts you: "Wait. If the program may do nothing itself, who does it then?"
That is the moment when somebody begins to understand Linux, and not only to use it. On this page, you can watch it happen, live, letter by letter.
```

```guess
? A program that does nothing but write "hello". How often does it have to ask the kernel for help?
- Never
- Once, for writing
+ Dozens of times
! It must find its libraries, get memory, open files, and in the end say goodbye. Each time, it knocks on the door of the kernel. There is a tool that writes down each knock. After that, you will never see programs with the same eyes again.
```

## The basics first

You have learned: a program always asks the kernel. Now we look at the door through which it asks. It has a name: **system call**.

```scene
title One question at the counter
p gear 0,0.6 "Program" "may calculate"
g lock 50,0.6 "The door" "system call"
k shield 100,0.6 "Kernel" "may do anything"
step The program needs something: "Please open this file." It cannot do it itself. | | hi p
step It knocks at the door and **stops**. The CPU changes into another mode, the kernel mode. | p>g>k "open" blue | hi g
step The kernel checks the rights and does the work. | | hi k
step It gives back a number: the number of the opened file, or an error. The program goes on. | k>g>p "3" green | hi p
```

There are more than 300 of these questions. You know the most important ones already, without knowing their names:

```cards
file | openat, read, write | Open a file, read, write
run | clone, execve | Copy a process, start a program
sleep | wait4 | Wait for a child
no | exit_group | "I am finished"
```

And between the program and the door usually stands a helper, the **library**. It knows the forms that you must fill in at the counter:

```boxes
title From your program down to the disk
row
seg Program | "show me the names" | blue
row
seg Library glibc | fills in the form | green
row
seg Kernel | checks and works | orange
row
seg Driver | speaks the language of the disk | purple
row
seg Disk | delivers | gray
```

:::tip[First visit?]
Read [Watch a program ask](#watch-a-program-ask) and try it. Then read [The whole way of one command](#the-whole-way-of-one-command). Everything between them is for those who want to know it exactly.
:::

## Why this matters

A program was copied from one server to another. The file is there, and it is executable. Still,
the shell says `No such file or directory`. Somebody who only knows commands is lost here. Somebody
who knows the parts of Linux asks: which file is missing? The program itself, or something that the
program needs? The page [What is Linux?](/linux/28-what-is-linux/) showed the parts from the outside. This page opens the box and shows how they work together.

## Objectives

After this page you can:

- explain what the kernel does and what a program does
- describe what happens between typing `ls` and seeing the result
- find the libraries that a program needs, and repair a missing one
- recognise devices, pipes, `/proc` and `/sys` as different kinds of files
- choose between a pipe, a Unix socket and shared memory

## Prerequisites

[What is Linux?](/linux/28-what-is-linux/) for kernel, program and distribution, [The shell](/linux/01-shell/) for pipes and redirection, [Packages](/linux/04-packages/), [Users and permissions](/linux/03-permissions/) for set-UID, and [Processes](/linux/05-processes/).

## Mental model

```mermaid
flowchart TB
  subgraph US["User space: every program, also those of root"]
    A[Shell] --- B[Web server] --- C[systemd]
    L["Libraries, such as libc"]
  end
  subgraph KS["Kernel space: one program with full power"]
    P[Processes] --- M[Memory] --- F[Filesystems] --- N[Network] --- D[Drivers]
  end
  H[Hardware: CPU, memory, disks, network cards]
  US -->|system calls| KS
  KS --> H
```

A program can only calculate. For everything else, it must **ask the kernel**. This request is called a
**system call**. The kernel checks whether the program may do it, does it, and returns a result or an
error.

## In depth

### Linux in plain words

Think of a large hotel:

| In the hotel | In Linux |
| --- | --- |
| The building with water and electricity | **Hardware** |
| The staff behind the doors "no entry" | The **kernel** |
| The reception desk | **System calls**: the only place where guests can ask for something |
| The guests in their rooms | **Programs**, each in its own memory |
| The interpreter who knows how to ask at the desk | A **library** such as libc |
| You, talking with one guest | You, typing in the **shell** |

A guest cannot open the main water valve or walk into the room of another guest. If a guest breaks a chair in the own room, the hotel goes on. But if the staff makes a mistake behind the doors, the whole house may be dark. This is the difference between a crash of a program and a **kernel panic**.


### Kernel and user space

You know from [What is Linux?](/linux/28-what-is-linux/) that the **kernel** is one program that controls the hardware, and that the operating system is the kernel plus many other programs. How does the kernel stay in control, although a program runs directly on the CPU?

The CPU has two modes. In **kernel mode**, every instruction is allowed. In **user mode**, a program
cannot touch the hardware or the memory of another program. If it tries, the CPU stops it and tells the
kernel. That is why a crashing program does not take the whole machine with it.

**root**, the administrator account, is **not** kernel mode. A program of root still runs in user mode and still has to ask. The kernel only says "yes" more often.

### Watch a program ask

```boxes
title One line of strace, read from left to right
row
seg write | the question | blue
seg 1 | where? the screen | orange
seg "hi\n" | what? | green
seg 3 | how many bytes | gray
seg = 3 | the answer: 3 written | purple | 1.3
```

`strace` shows the system calls of a program. The end of `echo hi` looks like this on any system:

```text
write(1, "hi\n", 3)                     = 3
exit_group(0)                           = ?
+++ exited with 0 +++
```

1. `write` asks the kernel: "write these 3 bytes to number 1". Number 1 is the standard output.
2. The kernel does it and returns `3`, the number of bytes written.
3. `exit_group(0)` asks the kernel to end the program with exit code 0.

Even a short `ls` makes more than a hundred calls. `strace -c` counts them:

```console
$ strace -c ls / 2>&1 >/dev/null | head -6
% time     seconds  usecs/call     calls    errors syscall
------ ----------- ----------- --------- --------- ------------------
 23.59    0.007958         248        32           mmap
 16.58    0.005591        5591         1           execve
 15.41    0.005198         324        16           read
  9.64    0.003250         270        12         1 openat
```

`strace` writes its report as error output, so that it does not mix with the output of `ls`. The part `2>&1 >/dev/null` sends the report on to `head` and throws the list of files away.

| Column | Meaning |
| --- | --- |
| `% time`, `seconds` | The share and the amount of time that the kernel worked for this call |
| `usecs/call` | The average for one call, in microseconds |
| `calls` | How often it was called |
| `errors` | How many of these calls failed. Empty means none |
| `syscall` | The name of the call |

One failed `openat` ("open this file") is normal. The program looked for an optional file, such as a translation, and it was not there.

To see only one kind of call, name it with `-e trace=`:

```console
$ strace -e trace=openat cat /etc/hostname
...
openat(AT_FDCWD, "/usr/share/coreutils/locales/cat/en-US.ftl", O_RDONLY|O_CLOEXEC) = -1 ENOENT (No such file or directory)
openat(AT_FDCWD, "/etc/hostname", O_RDONLY|O_CLOEXEC) = 3
lab
```

The first line is such an optional file. In the second, the kernel opened the file and gave it the number 3.

What stands between the brackets are the **arguments** of the call, and after `=` comes the answer:

| Part | Meaning |
| --- | --- |
| `AT_FDCWD` | If the path does not begin with `/`, start in the current directory |
| `"/etc/hostname"` | The file |
| `O_RDONLY` | Open it **only** for **r**ea**d**ing |
| `O_CLOEXEC` | Close it by itself when this process starts another program |
| `= 3` | It worked. The file now has the number 3 for this process |
| `= -1 ENOENT` | It failed. `-1` always means a fault, and the word is its name. `ENOENT` is "no such file or directory" (error, no entry). `EACCES` is "permission denied" |

These calls are the ones to know:

| Call | The program says |
| --- | --- |
| `execve` | Replace me with this program |
| `clone`, `fork` | Make a copy of me |
| `openat`, `read`, `write`, `close` | Work with a file |
| `mmap`, `brk` | Give me memory |
| `socket`, `connect`, `accept` | Work with the network |
| `wait4`, `exit_group` | Wait for a child, end myself |

The page [Tracing](/linux/17-tracing/) uses this to find faults in programs without their source code.

### Libraries: code that programs share

```guess
? The file `./report` is there. You can see it with `ls`. You start it, and Linux says: "No such file or directory". What is missing?
- The file report
+ Another file, which the program needs for its start
- The permission to run it
! The message is honest, but it does not say **which** file. Most programs name a loader in their first bytes. If this one does not exist, the start fails, and the message sounds as if your own eyes were lying.
```

Most programs need the same things: print text, read files, look up names. This code is in **shared
libraries**, files that end in `.so`. The most important one is **libc**, the C library. It contains the
functions that make system calls for you.

`ldd` lists what a program needs:

```console
$ ldd /usr/bin/ls
	linux-vdso.so.1 (0x00007c209782b000)
	libselinux.so.1 => /usr/lib/x86_64-linux-gnu/libselinux.so.1 (0x00007c20977ea000)
	libc.so.6 => /usr/lib/x86_64-linux-gnu/libc.so.6 (0x00007c2096600000)
	/lib64/ld-linux-x86-64.so.2 (0x00007c209782d000)
```

The number in brackets is the place in memory where the library was put. It changes at each start. Two lines are special: `linux-vdso.so.1` has no path, because the kernel itself provides it, and `ld-linux-x86-64.so.2` is the loader, which finds all the others.

(Some lines are left out.) Read a line as "I need the name on the left, and it was found at the path on
the right". Do not run `ldd` on a program that you do not trust, because it can start parts of it.

```scene
title The loader collects everything before main begins
p gear 0,0.6 "Program" "needs libc"
l tool 48,0.6 "Loader" "ld-linux"
c list 100,0 "Cache" "where is what?"
s book 100,1.3 "libc.so.6" "the library"
step The kernel does not start the program directly. It starts the **loader** first. | p>l "start" blue | hi l
step The loader asks: which libraries do you need? And where are they? | l>c "libc?" orange ; c>l "over there" green | hi c
step It puts them into the memory next to the program. | s>l "map" green | hi s
step Now it lets the program run. If one library is missing, it never comes to this. | l>p "go" green | hi p
```

When you start the program, this happens:

```mermaid
flowchart LR
  A[Shell calls execve] --> B[Kernel loads<br/>the program file]
  B --> C[Kernel starts the loader<br/>ld-linux-x86-64.so.2]
  C --> D[Loader finds and loads<br/>every library]
  D --> E[The program begins]
```

The loader searches these places, in this order:

1. `LD_LIBRARY_PATH`, a variable that you can set for a test. It is normally empty.
2. A path that was written into the program when it was built (`RUNPATH`).
3. The cache `/etc/ld.so.cache`. The command `ldconfig` builds it from the directories in `/etc/ld.so.conf.d/`.
4. The standard directories `/lib` and `/usr/lib`.

**When a library is missing**, the program stops before its first line:

```console
$ lab-greet
lab-greet: error while loading shared libraries: libgreet.so.1: cannot open shared object file: No such file or directory
$ ldd /usr/local/bin/lab-greet | grep 'not found'
	libgreet.so.1 => not found
```

Three ways to repair it:

| Situation | Repair |
| --- | --- |
| The library belongs to a package that is not installed | Install the package |
| It is in an unusual directory | Write the directory into a file in `/etc/ld.so.conf.d/`, then run `sudo ldconfig` |
| Only for a test | `LD_LIBRARY_PATH=/opt/lab-greet/lib lab-greet` |

**When the loader itself is missing**, the message is worse: `No such file or directory` for a file that
you can see. The program was built for another system, for example for Alpine Linux, which uses the C
library **musl** and not glibc. `file PROGRAM` shows the name after `interpreter`. Check whether that
file exists.

A **statically linked** program contains all its libraries. It is bigger, but it runs without them. Go
programs are often built like this, which is why they run in an empty container.

**Static or shared?** Both have a price, and it is about updates:

| | Shared libraries | Static |
| --- | --- | --- |
| A hole in OpenSSL | Update **one** package, restart the services, and all programs are repaired | The program has its **own** copy inside. The update of the system does not reach it. Somebody must build it again and deliver it |
| Moving it to another machine | The right libraries must be there | It simply runs |
| Memory and disk | One copy for all | Each program brings its own |

So for each static program, ask: who tells me when it needs a new version? `ldd PROGRAM` says `not a dynamic executable` for them.

**`version 'GLIBC_2.38' not found`.** You built a program on a new system, and it does not start on an older server:

```text
./tool: /lib/x86_64-linux-gnu/libc.so.6: version `GLIBC_2.38' not found (required by ./tool)
```

The library is there, but it is **too old**. Each function in glibc has a mark that says since which version it exists. The program was built with a function that this server does not have yet. It works only in one direction: an old program runs with a newer glibc, but a new program does not run with an older one. Compare the two sides:

```console
$ ldd --version | head -1
ldd (Ubuntu GLIBC 2.43-2ubuntu2.8) 2.43
$ objdump -T /usr/bin/python3 | grep -o 'GLIBC_[0-9.]*' | sort -Vu | tail -1
GLIBC_2.38
```

The first command shows the version of glibc on this machine: 2.43. The second (`objdump` is in the package `binutils`, which comes with `gcc`) lists the marks that a program needs (`-T` prints the functions that it takes from libraries), and shows the highest one: 2.38. So this Python needs a system with glibc 2.38 or newer.

What to do: build the program on the **oldest** system on which it should run, or put it into a container with its own libraries, or build it statically. **Never copy a newer `libc.so.6` onto the server.** Every program uses this file, also `ls`, `sudo` and the package manager. If it does not fit, nothing starts any more, not even the tools for the repair.

**Put your own library in front: `LD_PRELOAD`.** This variable names a library that is loaded **before** all others. If it has a function with the same name as one in libc, the program uses yours. We wrote a library in which the function "who am I?" always answers 4242. Try it yourself. You do not need to know the language C. The first file is one function that always gives back 4242. The second one asks the function `getuid` for the number of the user, and prints the answer:

```c
/* p.c: the false answer */
#include <sys/types.h>
uid_t getuid(void) { return 4242; }
```

```c
/* w.c: the program that asks */
#include <stdio.h>
#include <unistd.h>
int main() { printf("%d\n", getuid()); }
```

```bash
cd /var/tmp                             # not /tmp, because set-UID does not work there
gcc -shared -fPIC -o p.so p.c           # -shared: build a library. -fPIC: it can stand anywhere in memory
gcc -o whoami2 w.c
```

```console
$ ./whoami2
1000
$ LD_PRELOAD=$PWD/p.so ./whoami2
4242
$ sudo chown root whoami2 && sudo chmod 4755 whoami2
$ LD_PRELOAD=$PWD/p.so ./whoami2
1000
```

`whoami2` is a small program that prints the number of its user, and `p.so` is our library. The program was not changed, and still it tells something wrong.

This is useful for tests, and also for attackers: they can make a program lie. So the loader **ignores** `LD_PRELOAD` and `LD_LIBRARY_PATH` for set-UID programs such as `sudo`, as the last line shows. Otherwise, any user could load their own code into a program that runs as root.

**One library, three names.**

| Name | Who uses it |
| --- | --- |
| `libfoo.so` | The **builder** of programs. It comes with the `-dev` package |
| `libfoo.so.1` | The finished **program**. It asks for exactly this name (*soname*) |
| `libfoo.so.1.4.2` | The real file. The other two are links |

The number after `.so.` changes when the library is no longer compatible. `.so.1` and `.so.2` can lie side by side: old programs take the one, new programs the other.

**Three error messages, three different problems:**

| Message | When | What to do |
| --- | --- | --- |
| `/usr/bin/ld: cannot find -lfoo` | While you **build**. `ld` is the linker, and `libfoo.so` is missing | Install `libfoo-dev` (Red Hat: `foo-devel`), or name the directory with `-L` |
| `cannot open shared object file` | At the **start**. The loader finds no `libfoo.so.1` | Install the library |
| `symbol lookup error: undefined symbol: NAME` | At the start or later. The library is there, but in the wrong version: this function is not in it | `ldd PROGRAM` shows which file is loaded. `nm -D FILE.so \| grep NAME` shows whether the function is in it |

**Some answers need no system call.** What time is it? Programs ask this very often. So the kernel puts a tiny library into every process, `linux-vdso.so.1`. It reads the time without a trip into the kernel. That is why `strace` does not show these questions.

**Not for special programs.** For set-UID programs **and** for programs with capabilities, the loader ignores `LD_LIBRARY_PATH` and `LD_PRELOAD`. Otherwise everybody could slip them foreign code.

**A directory that can move.** A program brings its own libraries: `app/bin/tool` and `app/lib/libx.so`. In its RUNPATH it does not say `/opt/app/lib`, but `$ORIGIN/../lib`. `$ORIGIN` means "the directory of the program itself". So the whole tree can be moved to another place. `readelf -d FILE | grep RUNPATH` shows the value.

**Two endings for one library.** `libfoo.so` is shared: the program looks for it at each start. `libfoo.a` is **static**: its code is copied into the program when it is built, and later, nobody needs the file any more. `foo.h` is the third file. It only describes the functions for the compiler.

**``undefined reference to `sqrt'``** when you build a program. The compiler was content. But the next step, the *linker*, does not find the code of `sqrt`. Name the library, and name it at the **end**: `gcc calc.c -o calc -lm`. `-lm` means "`libm`, the library for mathematics".

**The C library is gone.** Somebody has deleted or damaged `libc.so.6`. Now nearly no program starts any more, not even `ls`. **Do not close your root shell.** Everything that is built into Bash still works, for example `echo /lib64/*` in place of `ls`. Today, `libc.so.6` is a real file. (In old systems, it was a link.) But perhaps the file is still there, and only a link on the way to it is missing, such as `/lib64` or the loader `/lib64/ld-linux-x86-64.so.2`. Then a static program can help: `busybox ln -s ...` (on Ubuntu, from the package `busybox-static`). If not, start a rescue system, and install the C library again from there.

### Almost everything is a file

Linux shows many things as files, so that the same calls (`open`, `read`, `write`) work for all of them.
The first letter of `ls -l` tells you what it really is.

**One question, many answers.** How can `cat` read a file from ext4, from a USB stick and from another computer in the same way? The kernel has a layer in between, the **VFS** (*virtual filesystem*). Programs always ask it the same: open, read, write. The VFS looks which filesystem is mounted at this place, and hands the question to the right driver.

**A filesystem as a normal program: FUSE.** Here, the driver is not in the kernel, but a program such as `sshfs` or `rclone`. The kernel only passes the questions on. The good side: a fault does not hurt the kernel, and a normal user can mount it. The bad side: it is slower, because each question goes from the kernel to the program and back.

#### Devices

```console
$ ls -l /dev/vda /dev/null
crw-rw-rw- 1 root root   1, 3 Dec 22 14:22 /dev/null
brw-rw---- 1 root disk 253, 0 Dec 22 14:22 /dev/vda
```

- `b` is a **block device**: a disk, which you can read at any position.
- `c` is a **character device**: a stream, such as a terminal.
- In place of a size there are two numbers. The first (major) names the driver. The second (minor) tells the driver which device is meant.

Some devices have no hardware at all:

| Device | When you read it | When you write to it |
| --- | --- | --- |
| `/dev/null` | Ends at once | Everything disappears |
| `/dev/zero` | Endless zero bytes | Everything disappears |
| `/dev/urandom` | Endless random bytes | Adds to the randomness |
| `/dev/full` | Endless zero bytes | Always "No space left on device". Good for tests |

**Somebody deleted `/dev/null`.** This happens: a script of root ran `rm` on it, and the next program created a **normal file** with this name. Now it fills up instead of swallowing everything. Create the device again:

```bash
sudo rm /dev/null
sudo mknod -m 666 /dev/null c 1 3
```

`c` is a character device, and `1 3` are the major and the minor number that you saw above. `-m 666` lets everybody read and write. For a disk, the type is `b`; the numbers are in `/sys/block/sdc/dev`. A restart helps as well, because the kernel fills `/dev` again.

And if somebody deletes `/dev/sdc`? Do not panic. Only the **name** is gone. The data on the disk stays, and a filesystem that is already mounted goes on working, because the kernel does not need the name any more. Only new commands with this name fail, such as `mount /dev/sdc`.

#### Named pipes

```scene
title A pipe with a name. The writer waits until somebody reads
w terminal 0,0.6 "Terminal 1" "echo hello"
p pipe 50,0.6 "/tmp/ff" "no storage"
r terminal 100,0.6 "Terminal 2" "cat"
step Terminal 1 writes into the pipe, and **stops**. Nobody is at the other end. | w>p "hello" orange | hi w
step Terminal 2 begins to read. | r>p "I am here" blue | hi r
step Now the text goes through, and both are finished. Nothing was ever stored on the disk. | w>p>r "hello" green | hi r
```

You know the pipe `|`. In `ls | wc -l`, the output of `ls` goes straight into `wc`. This works only when you start
both programs in one line.

What if the two programs run in different terminals? Then the pipe needs a **name**, so that both can find it.
`mkfifo` ("make FIFO") creates such a named pipe. FIFO means "first in, first out": what is written first is
read first.

Create one:

```console
$ mkfifo /tmp/ff
$ ls -l /tmp/ff
prw-rw-r-- 1 student student 0 Dec 22 14:24 /tmp/ff
```

It looks like a file, but the first letter is `p`, for pipe. Now write into it in one terminal:

```bash
echo hello > /tmp/ff
```

Nothing happens, and the prompt does not come back. Open a **second** terminal and read from it:

```bash
cat /tmp/ff
```

What happened:

1. `echo hello > /tmp/ff` opened the pipe for writing. Nobody was reading, so it **waited**.
2. `cat /tmp/ff` opened the other end. Now the two were connected.
3. `hello` went from the first program to the second one, through the memory of the kernel. It was never stored on the disk.
4. Both programs ended. The pipe is still there, but it is empty.

It is removed like a file, with `rm /tmp/ff`.

| | Normal file | Named pipe |
| --- | --- | --- |
| Keeps the data | Yes | No. What was read is gone |
| Reading when nobody has written | Returns at once | Waits |
| Size in `ls -l` | Size of the data | Always 0 |

The rule: a program that opens a pipe **waits until somebody opens the other end**. So a program that hangs
for no visible reason may simply have opened a pipe where it expected a file.

**A pipe can be full.** It holds only 64 KiB by default. If the reader is slow or hangs, the writer must wait. So a program can stand still although nothing is wrong with it. `strace` then shows it in `write()`.

**A reader that waits forever.** The reader learns "this is the end" only when **all** copies of the writing end are closed. A child in the background inherits such a copy:

```bash
(sleep 60 &) | cat          # cat ends only after 60 seconds
```

The main part is ready at once, but `sleep` still holds the pipe. Give such a helper another output: `sleep 60 > /dev/null &`.

#### Four ways in which programs talk to each other

```cards
pipe | Pipe | One writes, one reads. In one direction
key | Socket | A phone call in both directions
bolt | Signal | A tap on the shoulder. No text
list | Shared memory | A whiteboard on which both write. The fastest way, and the most dangerous one
```

Programs cannot look into each other's memory. If they want to work together, the kernel must help. The common name is **IPC** (inter-process communication):

| Way | In daily life | Direction | Typical use |
| --- | --- | --- | --- |
| **Pipe** `\|` | A tube from one room to the next | One way, only between programs that were started together | `ls \| wc -l` |
| **Named pipe** (FIFO) | A tube with a name on the door | One way. Any program that knows the path | A simple script gives lines to another one |
| **Unix socket** | A telephone | Both ways, and many clients at the same time. The server knows who is calling | PostgreSQL, Docker, systemd |
| **Shared memory** | One whiteboard for two people | Both read and write the same place | Large data between the processes of a database |

**Which one is the fastest?** Shared memory, for large data. With the other three, the kernel copies the data twice: from the sender into the kernel, and from there to the receiver. With shared memory, both see the same pages, and nothing is copied.

But this has a price. If two people write on the same whiteboard at the same time, nobody can read it. So the programs also need a **lock** or a **semaphore**: a sign that says "I am writing now, please wait". With pipes and sockets, the kernel takes care of the order. `ipcs -m` and `ls /dev/shm` show shared memory, and `ss -x` shows Unix sockets.

**Shared memory that nobody uses.** `ipcs -m` shows the old kind of shared memory (*System V*). The column `nattch` (*number attached*) says how many processes use the piece now. Such a piece stays even when its program has ended. If `nattch` is 0 and the program is really gone, `sudo ipcrm -m ID` removes it. The ID is in the column `shmid`.

**A post office for messages: D-Bus.** Many services do not open their own socket. They meet at the **message bus**. `systemctl`, NetworkManager and the login service talk over it. There is one *system bus* for the machine and one *session bus* for each logged-in user. `busctl list` shows who is there:

```console
$ busctl list | head -3
NAME          PID PROCESS         USER            CONNECTION    UNIT                      SESSION DESCRIPTION
:1.0          510 systemd-resolve systemd-resolve :1.0          systemd-resolved.service  -       -
:1.1            1 systemd         root            :1.1          init.scope                -       -
```

`Failed to connect to bus` is a well-known message. It means that `systemctl` did not find this post office. This is normal in a container, or with `systemctl --user` after `sudo su - mia`, because no real login has happened.

**Forgotten semaphores.** A *semaphore* is a counter with which programs wait for each other. The old kind stays in the kernel, even if its program was killed. `ipcs -s` lists them, `ipcs -ls` shows the limits, and `sudo ipcrm -s ID` removes one. If all are used up, a program says `No space left on device`, although the disk has room.

#### /proc and /sys

These two directories use no space on the disk. When you read a file there, the kernel writes the
answer at that moment.

| Path | Shows |
| --- | --- |
| `/proc/PID/` | One process |
| `/proc/meminfo`, `/proc/cpuinfo`, `/proc/loadavg` | The whole machine |
| `/proc/sys/` | Settings of the kernel. `sysctl` reads and changes them |
| `/sys/block/`, `/sys/class/net/` | Disks and network cards, with their settings |

**Both are not on any disk.** In plain words: `/proc` and `/sys` are like the display of a car. The speed is not stored anywhere. It is measured when you look.

```console
$ ls -l /proc/meminfo
-r--r--r-- 1 root root 0 Dec 23 03:39 /proc/meminfo
$ wc -c /proc/meminfo
1674 /proc/meminfo
```

`ls` says size 0, and still there are 1674 bytes to read. When a program opens the file, the kernel writes the text at that moment, from its own memory.

The two have different jobs:

- **`/proc`** is about **processes**, and about the state and settings of the kernel.
- **`/sys`** is about **devices**: one directory for each device, driver and bus, and one file for each value. `cat /sys/class/net/lo/mtu` prints `65536`, and nothing else. Some files can be written, and this changes the device at once.

`free`, `ps`, `top` and `lscpu` only read these files and print them nicely. If a tool is missing in a
container, read the file yourself:

```console
$ cat /proc/uptime
256.08 127.81
```

The first number is the seconds since the start. The second is how many seconds the CPUs had nothing to do, added up for all CPUs. So with two CPUs, it can be larger than the first.

**The tree and the shortcuts.** The real tree of the devices is `/sys/devices`. `/sys/class` contains only links into it, sorted by kind: all network cards, all disks. This one shows the driver of a card:

```console
$ readlink /sys/class/net/ens3/device/driver
../../../../bus/virtio/drivers/virtio_net
```

**Who interrupts the CPU?** `cat /proc/interrupts` has one line for each source and one column for each CPU. When a packet arrives, the card interrupts the CPU: "Something is here!" While the CPU answers, it can do nothing else. So the first answer does only the most urgent thing. The rest is done a little later, by a **softirq** or a thread of the kernel.

### From hardware to a device file

```scene
title You plug in a disk. One second later, /dev/sdb is there
d disk 0,0.6 "Disk" "plugged in"
k shield 34,0.6 "Kernel" "finds a driver"
f file 67,0.6 "/dev/sdb" "is there"
u tool 100,0.6 "udev" "owner, extra names"
d>k
k>f
u>f
```

What happens when a disk is attached?

1. The kernel finds the device on the **bus** (the common line inside the machine to which cards and disks are connected, such as PCI or USB) and reads its identity numbers.
2. It loads the matching **driver**. Many drivers are **modules**, files that the kernel loads only when it needs them.
3. The kernel creates the device file, for example `/dev/sdb` (in many virtual machines `/dev/vdb`), and reports the event.
4. **udev**, a program in user space, applies rules. It sets the owner and creates links with stable names in `/dev/disk/by-id/` and `/dev/disk/by-uuid/`.

See which driver a device uses:

```console
$ lspci -k
...
00:03.0 Ethernet controller: Red Hat, Inc. Virtio network device
	Subsystem: Red Hat, Inc. Device 0001
	Kernel driver in use: virtio-pci
	Kernel modules: virtio_pci
```

`00:03.0` is the place on the bus. `-k` adds the lines about the kernel: the driver that works now, and the modules that could do it. If `Kernel driver in use` is missing, nobody drives this device.

```console
$ lsmod | head -3
Module                  Size  Used by
ppdev                  24576  0
qrtr                   53248  2
```

`lsmod` lists the loaded modules: name, size in bytes, and how many users it has. [Kernel modules](/linux/17-tracing/#kernel-modules) are explained later.

Three commands watch the moment when a device comes:

```bash
sudo udevadm monitor                # events: KERNEL when the kernel reports, UDEV after the rules ran
sudo dmesg -w                       # what the kernel says. -w waits for new lines
udevadm info -q property /dev/vda   # what udev knows about a device. -q property prints NAME=value lines
```

If a device does not appear, find the step that failed. Does `dmesg` show nothing? Then the kernel does
not see it. Does `lspci -k` show no driver? Then a module is missing.

**`/dev` lives in the memory.** It is a filesystem of the type `devtmpfs`. The kernel creates the files in it, and udev adds rights, names and links. This explains a strange accident: a typing mistake such as `dd of=/dev/sdbb` creates a **normal file** in the memory, which grows until `/dev` is full (`df -h /dev` shows the limit). Then `dd` says `No space left on device`, although the disk is empty. `find /dev -type f` finds such files.

**`Direct firmware load for ... failed with error -2`.** Many devices need a small program of their own, the **firmware**. The driver loads it from `/lib/firmware` into the device. Error -2 means "file not found". Install or update `linux-firmware`, and restart.

**How does the right driver find its device?** The chain has four steps:

1. The kernel finds a new device and calls out its description. It is the **MODALIAS**, a text that is built from the numbers of the maker and the product.
2. `udev` hears it and calls `modprobe` with this text.
3. `modprobe` looks into a list, `/lib/modules/VERSION/modules.alias`. There is written which module fits which text.
4. The module is loaded. The list was made by `depmod`, when the kernel or the module was installed.

You can ask the same question by hand. This is the network card of our machine:

```console
$ cat /sys/bus/pci/devices/0000:00:03.0/modalias
pci:v00001AF4d00001000sv00001AF4sd00000001bc02sc00i00
$ modprobe -R "$(cat /sys/bus/pci/devices/0000:00:03.0/modalias)"
virtio_pci
```

`v` is the maker (*vendor*), and `d` the device. `-R` only prints the name of the module and loads nothing. If a device has no driver after an update, this shows whether any module knows it.

**The list of the dependencies.** Next to `modules.alias`, there is `modules.dep`. Each line has a module, and after the colon the modules that it needs. `sudo depmod -a` writes both lists again. You need it only after you have copied a `.ko` file into the directory by hand.

**The installer shows no disk, but the firmware does.** Often, the storage is set to "RAID" or "Intel VMD" in the firmware. Then the disk hides behind a controller for which the installer has no driver. Choose AHCI or NVMe there. Careful: on a system that is already installed, this change can stop it from starting.

**A USB device that comes and goes,** again and again `USB disconnect` and `new high-speed USB device`: too little power, a bad cable, a bad socket or hub, or the energy saving. A disk often gets a new letter each time, because the old name is still in use.

#### Write your own udev rule

Why? A name such as `/dev/sdb` can change at the next boot. A program that needs one certain device, such as a USB serial adapter or a backup disk, wants a name that never changes. You may also want to give a group access to a device.

1. **Find something that identifies the device.** `udevadm info -a` (attribute walk) prints the attributes in the form that a rule needs:

   ```console
   $ udevadm info -a /dev/vda
     looking at device '/devices/pci0000:00/0000:00:04.0/virtio1/block/vda':
       KERNEL=="vda"
       SUBSYSTEM=="block"
       ATTR{cache_type}=="write back"
   ...
   ```

2. **Write the rule** in `/etc/udev/rules.d/`, on one line:

   ```text
   # /etc/udev/rules.d/99-lab.rules
   SUBSYSTEM=="block", KERNEL=="vda", SYMLINK+="lab-disk"
   ```

3. **Load the rules and run them** for the devices that are already there:

   ```console
   $ sudo udevadm control --reload
   $ sudo udevadm trigger --name-match=/dev/vda
   $ ls -l /dev/lab-disk
   lrwxrwxrwx 1 root root 3 Dec 23 03:48 /dev/lab-disk -> vda
   ```

`==` compares: the rule applies only if all comparisons fit. `=` and `+=` do something: `SYMLINK+=` adds a link, `GROUP="dialout"` and `MODE="0660"` set the rights. `ATTR{...}` looks at the device itself, and `ATTRS{...}` also at the devices above it, such as the USB plug. With the wrong one, the rule silently does nothing. For a real device, compare the serial number (`ATTRS{serial}=="..."`), because `KERNEL` is just the name that can change. Files are read in the order of their names, so `99-` comes late.

**Three helpers for your own rules:**

- **`ATTR` or `ATTRS`?** `ATTR{...}` looks only at the device itself. `ATTRS{...}`, with an S, looks also at its parents. A USB adapter appears as `ttyUSB0`, but the serial number belongs to the USB device **above** it. So you need `ATTRS{serial}`.
- **Test it.** `sudo udevadm test /sys/class/tty/ttyUSB0` shows which files are read and which rules match. It does not start the programs of `RUN`.
- **`RUN+=` is only for short things.** udev kills what takes long. For a backup that starts when the disk is plugged in, let the rule start a service:

```text
ACTION=="add", ENV{ID_FS_LABEL}=="backup", TAG+="systemd", ENV{SYSTEMD_WANTS}+="backup.service"
```

**Two directories, one order.** The rules of the packages are in `/usr/lib/udev/rules.d`, and yours in `/etc/udev/rules.d`. udev mixes both and reads all files in the order of their **names**. So `99-my.rules` comes late, wherever it is. If a file has the same name in both places, only the one in `/etc` counts. In this way you replace a rule of a package without changing its file.

**A rule for one kind of USB device.** `lsusb` shows two numbers, for example `ID 1234:5678`: the maker and the product.

```text
SUBSYSTEM=="usb", ATTR{idVendor}=="1234", ATTR{idProduct}=="5678", GROUP="lab", MODE="0660"
```

The group must be a **system group**: `sudo groupadd --system lab`. Since systemd 258, udev ignores a normal group (number 1000 and higher) here.

If the rule is for something **behind** the USB device, for example its serial port, write `ATTRS` with an S. Then udev also looks at the parents.

### What machine is this?

You log in to an unknown server. Three commands answer most questions:

```console
$ hostnamectl
 Static hostname: lab
         Chassis: vm
      Machine ID: e2daff338d414105aa3d3447a2b4be71
         Boot ID: 2248d6eef0734ea382eef30aaea6319a
  Virtualization: qemu
Operating System: Ubuntu 26.04.1 LTS
          Kernel: Linux 7.0.0-48-generic
    Architecture: x86-64
 Hardware Vendor: QEMU
```

| Line | Meaning |
| --- | --- |
| `Static hostname` | The name from `/etc/hostname`. `sudo hostnamectl set-hostname NAME` changes it. Change it in `/etc/hosts` too |
| `Chassis` | `vm`, `server`, `laptop`, `container` |
| `Machine ID` | A unique number of this installation. **Two cloned machines with the same number** get the same address from DHCP and mix their logs. Before you clone, empty `/etc/machine-id` |
| `Boot ID` | New at each start. `journalctl` uses it |
| `Virtualization` | Which hypervisor or container. This line is missing on real hardware |

```console
$ lscpu
Architecture:                            x86_64
CPU(s):                                  2
Model name:                              QEMU TCG CPU version 2.5+
Thread(s) per core:                      1
Core(s) per socket:                      2
Socket(s):                               1
L3 cache:                                32 MiB (2 instances)
NUMA node(s):                            1
```

The **cache** is very fast memory inside the CPU, and L3 is its largest and slowest level. `(2 instances)` means that there are two such caches with 32 MiB together. **NUMA** nodes are groups of CPUs with their own near memory. A normal machine has one. [Memory](/linux/23-memory/) explains more.

(Shortened.) A **socket** is a chip that you can hold in your hand. It contains several **cores**, and each core really calculates. With two **threads** per core (hyper-threading), one core pretends to be two, but it has only about 20 to 30% more power. `CPU(s)` is the product: sockets × cores × threads. This is the number to compare the [load](/linux/05-processes/) with.

| Command | Shows |
| --- | --- |
| `free -h`, `lsblk` | Memory, disks |
| `lspci`, `lsusb` | Cards in the machine, USB devices |
| `sudo dmidecode -t system` | Maker, model and serial number. You need them for a support call |
| `sudo dmidecode -t memory` | Each memory module and the free places |
| `cat /etc/os-release` | The distribution, also in a container where `hostnamectl` does not work |

`locale` shows language and character set. `LANG=C.UTF-8` means English messages in a neutral form. Scripts that read the output of commands should set `LC_ALL=C`, because a German system writes `1,5` and not `1.5`, and sorts differently.

**Twins.** If you copy a virtual machine, more is the same than you want: the machine ID, the SSH host keys, and perhaps the MAC address. Two machines with the same MAC address disturb each other in the network. How to give the copy new SSH keys is on the [SSH page](/linux/12-ssh/#is-it-the-right-server-known_hosts).

**The small computer inside the big one.** Servers have a **BMC** on the board (the makers call it iDRAC, iLO or simply IPMI). It is a computer of its own, with its own network port. It works even when the server is off or dead: it switches the power, shows the screen in your browser, and keeps a list of faults of the hardware.

**Less memory than you paid for?** `sudo dmidecode -t memory` shows each slot. `No Module Installed` means empty. If you know that something is in there, it may sit badly, be broken, or be in the wrong slot. Sometimes the firmware uses half of it as a mirror. Or somebody wrote `mem=` on the line of the kernel.

**All in one list: `lshw`.**

```console
$ sudo lshw -short
H/W path        Device      Class          Description
======================================================
                            system         Ubuntu 24.04 PC v2 (i440FX + PIIX, arch_caps fix, 1996)
/0/400                      processor      QEMU TCG CPU version 2.5+
/0/1000                     memory         3GiB System Memory
...
```

`H/W path` is the place in the tree of the hardware, and `Device` the name in Linux, if there is one. `sudo lshw -class network` shows only one kind, with many details. (Ours is a virtual machine, so the names are strange.)

**USB: `lsusb`.** Each line has the bus, the number of the device, and an ID of two parts: maker and product. `lsusb -t` draws the tree with driver and speed (`5000M` is USB 3, `480M` is USB 2). A fast disk that hangs on a 480M port is slow. `sudo lsusb -v -d ID` shows everything about one device.

**Memory in blocks: `lsmem`.**

```console
$ lsmem
RANGE                                 SIZE  STATE REMOVABLE BLOCK
0x0000000000000000-0x00000000bfffffff   3G online       yes  0-23

Memory block size:                128M
Total online memory:                3G
Total offline memory:               0B
```

You gave a virtual machine more memory, and it does not see it? Perhaps the new blocks are `offline`. `sudo chmem -e 2G` switches 2 GB on.

(`lsdev` in old guides listed interrupts and ports. Read `/proc/interrupts` and `/proc/ioports` instead.)

**Without root:** `cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name` shows the maker and the model. `dmidecode` needs root.

**A new CPU in a running virtual machine** is often still switched off. `sudo chcpu -e 2` switches on CPU number 2. The long way is `echo 1 | sudo tee /sys/devices/system/cpu/cpu2/online`.

### Sharing the CPU: who runs now?

```fact
Your computer has never done 200 things at the same time.
It changes between them, up to thousands of times per second, so fast that you do not notice it. Like a film: only single pictures, and your eye sees a movement.
```

A machine has 2 CPUs and 200 processes. How can all of them run? They take turns, very fast. The part of the kernel that decides is the **scheduler**.

1. A process runs for some milliseconds.
2. A timer interrupts it. The kernel saves its position, exactly as you put a bookmark into a book.
3. The kernel takes the next one that waits, and opens its book at the bookmark. This change is a **context switch**.

Most of the 200 processes do not even want to run. They wait for a key, a packet or a disk. When the packet arrives, the network card sends an **interrupt**: "I have something". The CPU stops its work for a moment, the kernel takes the packet, and wakes the process that waits for it.

So a CPU with 5% use is not slow, and a machine with 200 processes is not full. It is full when more processes **want** to run than there are CPUs. This is what the [load average](/linux/05-processes/) counts. In `vmstat`, `in` counts interrupts and `cs` context switches.

### The whole way of one command

You type `ls` and press Enter. Now you can name every step:

1. The terminal driver in the kernel gives the line to the shell.
2. The shell finds `/usr/bin/ls` through `PATH`.
3. The shell calls `clone`. There are now two copies.
4. The copy calls `execve`. The kernel checks the `x` permission and loads the file.
5. The loader maps the libraries into memory.
6. `ls` opens the directory and reads the names with system calls.
7. The kernel answers from its cache in memory, or asks the disk driver.
8. `ls` writes the text to number 1, the terminal, and ends.
9. The shell, which was waiting, gets the exit code and shows the prompt again.

Every fault with a command is a fault in one of these steps.

**`cannot execute binary file: Exec format error`.** The file is a program, but for another kind of CPU. Compare the two:

```bash
file ./tool        # ... ELF 64-bit LSB executable, ARM aarch64 ...
uname -m           # x86_64
```

There are two names for each: `x86_64` is also called `amd64`, and `aarch64` is also called `arm64`. Download the version for your CPU.

## Worked example

**Problem:** `./report` says `No such file or directory`, but `ls -l` shows the file with `x`.

1. The message comes from `execve`. The kernel found something missing, but not necessarily the file itself.
2. Ask what the file is: `file ./report`. There are two cases.
3. **It is a script.** Then the missing file is the program in its first line. `head -1 ./report` shows it.
4. **It is a program (ELF).** `file` prints `interpreter /lib/ld-musl-x86_64.so.1`. This loader does not exist on Ubuntu: `ls /lib/ld-musl*` finds nothing.
5. So the program was built on Alpine. Build it again for this system, build it statically, or run it in an Alpine container.

The rule behind it: "No such file" does not say **which** file. Ask what the program needs before it can
start.

## Demo lab

Files are in
[`labs/linux/21-how-linux-works`](https://github.com/prasaisushant/learn/tree/main/labs/linux/21-how-linux-works).
The setup needs `gcc`: `sudo apt install gcc libc6-dev strace`.

1. `sudo ./setup.sh`, then `lab-greet`. Expected: `Hello Mia, from the library`.
2. `ldd /usr/local/bin/lab-greet`. Expected: a line with `/opt/lab-greet/lib/libgreet.so.1`.
3. `strace lab-greet 2>&1 | grep -E 'libgreet|conf'`. Expected: the program opens its library and then its configuration.
4. Create a pipe with `mkfifo /tmp/ff`. In one terminal run `cat /tmp/ff`. Expected: it waits. In a second terminal run `echo hello > /tmp/ff`. Expected: the first one prints `hello`.
5. `echo test > /dev/full`. Expected: "No space left on device".
6. When you have finished the exercises too, run `sudo ./teardown.sh`.

## Exercises

**Recall**

1. What is a system call?
2. What does the loader do, and when?
3. What do the letters `b`, `c` and `p` mean at the start of `ls -l`?

**Apply**

4. Show the kernel version and the name of the distribution.
5. Count how many shared libraries `/usr/bin/curl` needs.
6. Show the system calls of `cat /etc/hostname` that open files.

**Troubleshoot**

7. A program says "error while loading shared libraries: libfoo.so.2". Name the steps.
8. A program hangs when it reads its configuration, and it uses no CPU. `ls -l` shows `prw-r--r--`. What is wrong?
9. You attached a disk, but it has no name in `/dev`. How do you find the step that failed?

**Design**

10. A small tool must run on ten different distributions. How do you build it?
11. A web application and its database run on the same server. Pipe, Unix socket or shared memory? Give a reason.
12. When is Alpine a good base for a container, and when not?

<details>
<summary>Solutions</summary>

1. A request from a program to the kernel for something that the program cannot do itself.
2. It finds and loads the shared libraries, after `execve` and before the first line of the program.
3. Block device, character device, named pipe.
4. `uname -r` and `cat /etc/os-release`
5. `ldd /usr/bin/curl | wc -l`. The count includes the loader and `linux-vdso`, which is a small piece of the kernel and not a file.
6. `strace -e trace=openat cat /etc/hostname`
7. `ldd PROGRAM | grep 'not found'`, then find the library. Is it in a package? Install it. Is it in an unusual directory? Add the directory in `/etc/ld.so.conf.d/` and run `sudo ldconfig`.
8. The configuration is a named pipe. Opening it waits until somebody opens the other end. Replace it with a normal file.
9. `sudo dmesg` shows whether the kernel saw the device, `lspci -k` whether a driver uses it, and `udevadm monitor` whether an event arrived.
10. Build it statically, for example with Go. Then it needs only the kernel interface, which stays stable.
11. A Unix socket. It works in both directions and with many clients at the same time, the mode of the file limits who may connect, and nobody can reach it over the network.
12. Good for a static program and for small images. Less good for programs that were built for glibc, or when you need the usual tools for troubleshooting.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "`lab-greet` worked yesterday. Now it does not even start."

It must print `Hello Mia, from the library` again. There are two faults, one behind the other. The
library file itself is still in `/opt/lab-greet/lib`.

<details>
<summary>Solution</summary>

1. The message is `error while loading shared libraries: libgreet.so.1`. The directory is no longer known to the loader. Add it again:

   ```bash
   echo /opt/lab-greet/lib | sudo tee /etc/ld.so.conf.d/lab-greet.conf
   sudo ldconfig
   ```

2. Now the program starts, but it hangs. `strace lab-greet 2>&1 | tail -1` stops at `openat(..., "/etc/lab-greet.conf", O_RDONLY`. `ls -l /etc/lab-greet.conf` shows `p` as the first letter: a named pipe. Press Ctrl+C and replace it with a file:

   ```bash
   sudo rm /etc/lab-greet.conf
   echo Mia | sudo tee /etc/lab-greet.conf
   ```

The order matters: you can only see the second fault after the first is repaired.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A program of root wants to read a disk. How does it do that?
- It talks to the hardware directly
+ It makes a system call, like every program
- It switches the CPU to kernel mode for itself
! Root programs run in user mode too. The kernel only allows them more.

? Type the command that lists the shared libraries of a program.
= ldd
! For example `ldd /usr/bin/ls`.

? Which program finds the libraries when you start a program?
- The shell
- apt
+ The loader, `ld-linux-x86-64.so.2`
! The kernel starts the loader, and the loader starts the program.

? You added a file in `/etc/ld.so.conf.d/`. Which command must you run? Type it.
~ ldconfig
~ sudo ldconfig
! It builds the cache `/etc/ld.so.cache` again.

? What does the first letter `c` in `ls -l /dev/null` mean?
- Compressed file
+ Character device
- Configuration file
! `b` would be a block device, such as a disk.

? `ls -l` shows `x` on a program, but starting it says "No such file or directory". What can be missing?
+ Its loader or the interpreter in its first line
- The `PATH` variable
- The execute permission
! The kernel needs that file before the program can begin.

? Where does `free` get its numbers?
- From a database of systemd
- From the hardware
+ From `/proc/meminfo`
! Most tools of this kind only read `/proc` and `/sys`.

? What happens when a program opens a named pipe for reading and nobody writes?
- It gets an error
- It reads an empty file
+ It waits
! It continues when another program opens the other end.

? Two processes share very large data. Which way needs no copy through the kernel?
+ Shared memory
- A pipe
- A Unix socket
! But both sides need a lock, so that they do not write at the same time.

? Which C library does Alpine Linux use? Type its name.
~ musl
! Programs that were built for glibc usually do not run there.
```

## Common mistakes

- **"Root can do everything."** The kernel still decides, and capabilities, security modules and read-only mounts can say no.
- **"The file is missing"** when the message means its loader or interpreter.
- **Setting `LD_LIBRARY_PATH` for the whole system.** Other programs then load the wrong library. Use it only for a test.
- **Copying programs between distributions.** Different C libraries and versions make them fail.
- **Copying a newer `libc.so.6` onto a server.** Every program uses it, and nothing starts any more if it does not fit.

## In production

- **Containers** share the kernel of the host. The image contains only user space. `uname -r` in a container shows the kernel of the host, and `/etc/os-release` shows the image.
- **Small images** without a shell (distroless) contain one program and its libraries. You need a debug container to look inside.
- **Kernel updates** need a reboot, because the running kernel stays in memory. Library updates need a restart of the services that use them.
- **Cloud machines** see virtual devices such as virtio and NVMe. The driver must be in the image, or the machine does not start.

## Oral questions

1. *What happens when you type `ls` and press Enter?* Strong answer: the nine steps, with `clone`, `execve`, the loader and the exit code. ([The whole way of one command](#the-whole-way-of-one-command))
2. *What is the difference between kernel space and user space?* Strong answer: CPU modes, protection, system calls, and that root is still in user space. ([Kernel and user space](#kernel-and-user-space))
3. *A copied program does not start. How do you find out why?* Strong answer: the message, `file`, `ldd`, loader or library, then the repair. ([Libraries](#libraries-code-that-programs-share))
4. *What does "everything is a file" mean?* Strong answer: one interface for disks, pipes and kernel information, with an example of each. ([Almost everything is a file](#almost-everything-is-a-file))
5. *Two programs on one machine must exchange data. Which ways are there?* Strong answer: pipe, named pipe, Unix socket, shared memory, with one use for each, and that shared memory needs a lock. ([Ways to talk](#four-ways-in-which-programs-talk-to-each-other))

## Cheat sheet

| Task | Command |
| --- | --- |
| Kernel version | `uname -r` |
| Distribution | `cat /etc/os-release` |
| What kind of file is it? | `file NAME` |
| Libraries of a program | `ldd PROGRAM` |
| Update the library cache | `sudo ldconfig` |
| Watch system calls | `strace PROGRAM` |
| Count system calls | `strace -c PROGRAM` |
| Loaded modules | `lsmod` |
| Devices and drivers | `lspci -k` |
| Watch device events | `sudo udevadm monitor` |

## Primary sources

- `man 2 intro`, `man 2 syscalls`, `man 8 ld.so`, `man 8 ldconfig`, `man 7 fifo`, `man 4 null`
- [The Linux kernel: administration guide](https://docs.kernel.org/admin-guide/)
- [The /proc filesystem](https://docs.kernel.org/filesystems/proc.html)
- [Ubuntu security notices](https://ubuntu.com/security/notices)

```next
You can tell the way of one command in nine steps. Many people with years of experience cannot do this.
Lena now looks into everything. "Help, beans has only 180 MB of free memory! Out of 8 GB!" Mira already has the shop open to order more. You put your hand on the laptop: "Wait. **Free memory is wasted memory.**"
/linux/23-memory/ | Memory
```
