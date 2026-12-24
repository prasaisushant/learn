---
title: C and C++
description: Compiling and linking, make and CMake, shared libraries and the loader, glibc versions, static programs, crashes and core dumps.
sidebar:
  order: 15
  label: C and C++
---

*Tested with GCC 15.3 (glibc 2.41) in Docker 29.10. The programs also ran on Debian 12, Debian 13 and Alpine 3.23. The parts about CMake and GDB come from their documentation.*

```story
The grey box under the counter weighs the coffee and prints the price. Its program is one file of 17 KB, written in C.
You copy it to a new machine. "error while loading shared libraries: libweigh.so: **No such file or directory**."
"But here it is!" says Lena, and points at the file. It lies directly beside the program. "It is standing in front of it, and does not see it."
```

```guess
? A program and its library are in the same folder. You start the program in this folder. Does Linux find the library?
- Yes, it looks in the current folder first
+ No, it only looks in certain places, and the current folder is not one of them
- Only for root
! Windows looks beside the program. Linux does not, and for a good reason: somebody could put a false library into a folder and wait until you start a program there. The places are fixed, and you will learn all of them.
```

## The basics first

**C** is over fifty years old, and nearly everything stands on it: the Linux kernel, nginx, PostgreSQL, Redis, and the inside of Python, PHP and Ruby. **C++** is its larger sister, with games, browsers and databases. They have **no runtime**: the compiler makes machine code for exactly one kind of computer.

From the text to the running program, there are three steps. Each one has its own errors:

```scene
title Three steps, three kinds of errors
s file 0,1 "weigh.c" "source code"
o parcel 33,1 "weigh.o" "machine code, unfinished"
p terminal 66,1 "scale" "the program"
r run 100,1 "Running" "with its libraries"
step **Compile:** each source file becomes an object file. Error: `fatal error: ... .h: No such file or directory`. | s>o "gcc -c" blue | hi o
step **Link:** the object files are joined, and the libraries are noted. Error: `undefined reference to ...`. | o>p "gcc -o" orange | hi p
step **Load:** at each start, a small helper finds the libraries. Error: `error while loading shared libraries`. | p>r "./scale" green | hi r
```

Look at the error, and you know the step. This saves most of the searching.

:::tip[First visit?]
Do steps 1 to 4 of the [lab](#demo-lab). Then read [where Linux searches for libraries](#where-linux-searches-for-libraries).
:::

## Why this matters

You will seldom deploy a new service in C. But you meet it all the time:

- A Python or Node.js package "cannot be built". What fails there is a C compiler.
- A program from a supplier runs on one server and not on the other: `version 'GLIBC_2.38' not found`.
- nginx, a database or a Python program ends with **exit code 139** and no text at all.

In all three cases, people without this page reinstall the server. With it, you need a few minutes.

## Objectives

After this page you can:

- tell compile, link and load errors apart
- build programs with `make` and CMake, and install them into an image
- say which libraries a program needs and where Linux searches for them
- explain why a program does not start on an older system
- decide between shared and static linking
- collect what developers need after a crash

## Prerequisites

- [Container images](/programming/deploying/02-container-images/), above all the part about glibc and musl
- [Running it well](/programming/deploying/03-running-well/): exit codes

## Mental model

```mermaid
flowchart TB
  K["Linux kernel"] -->|"starts"| L["Loader: ld-linux-x86-64.so.2"]
  P["scale<br/>needs: libweigh.so, libc.so.6"] --> L
  L -->|"searches"| A["libweigh.so<br/>of the program"]
  L -->|"searches"| C["libc.so.6<br/>glibc, of the system"]
  L --> R["All found: main() begins"]
  L -.->|"one is missing"| E["Exit code 127"]
```

A **shared library** (`.so`, *shared object*) is a file with functions that many programs use. The program contains only its name. The **loader** brings both together at the start.

## In depth

### Reading a Makefile

`make` reads the file `Makefile` and runs only what is necessary:

```makefile
scale: main.o libweigh.so
	$(CC) -o $@ main.o -L. -lweigh $(LDFLAGS)
```

| Part | Meaning |
| --- | --- |
| `scale:` | The **target**: this file should be made |
| `main.o libweigh.so` | It needs these files. If one of them is newer than the target, the command runs again |
| The second line | The command. **It must begin with a tab**, not with spaces: otherwise `missing separator` |
| `$(CC)`, `$@` | A variable, and the name of the target |

| Command | What it does |
| --- | --- |
| `make` | Builds the first target |
| `make -j4` | Four commands at the same time. If a build fails only **with** `-j`, a line in the Makefile forgets to name a file that it needs, and the order is luck. Building without `-j` helps until it is repaired |
| `make CC=clang CFLAGS="-O2 -g"` | Sets variables of the file from outside |
| `make install DESTDIR=/out` | Copies the result, but below the folder `/out`. Perfect for a build stage |
| `make clean` | Deletes the results |

The options of the compiler that you meet most often:

| Option | Meaning |
| --- | --- |
| `-c` | Only compile, do not link |
| `-o NAME` | Name of the result |
| `-O2` | Make it fast. `-O0` is without that, for developers. If a program works with `-O0` and calculates wrongly with `-O2`, it is nearly always a hidden fault in the code, not the compiler |
| `-g` | Add the names and line numbers for debugging. Does not make it slower |
| `-I PATH` | Search for header files (`.h`) here too |
| `-L PATH`, `-lNAME` | Search for libraries here, and use `libNAME.so` |
| `-Wall -Wextra` | Show many warnings. With `-Werror`, each warning stops the build. A newer compiler has new warnings, so old code suddenly fails after a new build image. For now, take the old image or `-Wno-error=NAME`, and repair the code later |

### configure, CMake, Meson

| You see | Commands |
| --- | --- |
| `configure` | `./configure --prefix=/usr/local && make -j4 && make install` |
| `CMakeLists.txt` | `cmake -B build -DCMAKE_BUILD_TYPE=Release`, `cmake --build build -j4`, `cmake --install build` |
| `meson.build` | `meson setup build --buildtype=release`, `meson compile -C build`, `meson install -C build` |

All three first look at the system: is there a compiler, are the libraries there? Then they write files for `make` or for the faster `ninja`. If something is missing, the **first** error counts, not the last one.

CMake without `CMAKE_BUILD_TYPE` often builds without `-O2`. The program works, and is several times slower. The types:

| `CMAKE_BUILD_TYPE` | Fast? | Names and lines for a crash? | For |
| --- | --- | --- | --- |
| `Debug` | No | Yes | Developers |
| `Release` | Yes | No | Delivery |
| `RelWithDebInfo` | Yes | Yes | **Services**, where you want to explain a crash |

**CMake remembers its answers** in `build/CMakeCache.txt`: the compiler, the paths, the options. After a change of the system, it still uses the old ones. So if something is strange, delete the folder `build`, or use `cmake --fresh -B build`. Be careful with a pipeline that keeps this folder between two runs.

The tests of a CMake project run with `ctest --test-dir build --output-on-failure`. The command ends with a code other than 0 if one of them fails, so the pipeline stops.

**How does a build find a library?** Often with **pkg-config**. Each `-dev` package brings a small file `NAME.pc` with the right options, and pkg-config prints them:

```bash norun
pkg-config --cflags --libs libpq
```

`--cflags` gives the options for compiling (`-I...`), `--libs` those for linking (`-L...`, `-l...`). The error `Package 'libpq' was not found in the pkg-config search path` therefore means nearly always: the `-dev` package is missing. If the file lies in an unusual folder, name it in `PKG_CONFIG_PATH`.

**Packages with `-dev`:** for compiling, you need the header files, and Debian puts them in a separate package. For `libpq`: `libpq-dev` in the build stage, `libpq5` in the final image. In Red Hat systems, it is `-devel`.

**Package managers:** C and C++ have no common one. Some projects use **Conan** (`conanfile.txt`) or **vcpkg** (`vcpkg.json`). Many use the packages of the system.

### Where Linux searches for libraries

`ldd PROGRAM` shows what a program needs, and what was found:

```text title="Example"
libweigh.so => not found
libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6 (0x00007f6fead21000)
```

(The number at the end is the address in the memory, not interesting here.) Use `ldd` only with programs that you trust. For others, `objdump -p FILE | grep NEEDED` only reads the file.

**What `ldd` does not show:** a program can load a library later, while it runs (*plug-ins*, for example for picture formats). If it is missing, the fault comes only at the first use. So try each function once in the finished image. `LD_DEBUG=libs ./NAME` prints each library that is searched.

The loader searches in this order:

```boxes
title The search of the loader, from first to last
row 1
seg LD_LIBRARY_PATH | a variable, for tests | orange
row 2
seg a path inside of the program | RUNPATH, set when linking | blue
row 3
seg the list /etc/ld.so.cache | made by ldconfig | green
row 4
seg /lib and /usr/lib | the usual folders | green
```

(A very old form of the path in the program, called RPATH, comes even before the variable.)

So there are three repairs:

| Repair | When |
| --- | --- |
| Put the library into `/usr/local/lib` and run **`ldconfig`** | **The usual way in an image.** `ldconfig` writes the list new |
| Link with `-Wl,-rpath,'$ORIGIN'` | The program should carry its library with it, in any folder. `$ORIGIN` means "the folder of the program" |
| `LD_LIBRARY_PATH=/path` | For a test. As a permanent solution, it causes confusion, because it is valid for all programs |

**`LD_PRELOAD`** loads a library before all others. With this, one exchanges the memory management, as you saw with [Ruby and jemalloc](/programming/deploying/14-ruby/#puma-processes-and-threads).

### "GLIBC_2.38 not found": too new for this system

glibc is the C library of most Linux systems. It keeps its promise in **one** direction:

```scene
title Built on the oldest, runs on all
o server 0,1 "Debian 12" "glibc 2.36"
n server 50,1 "Debian 13" "glibc 2.41"
f server 100,1 "The future"
step A program built on Debian 12 runs on Debian 13, and on newer systems too. | o>n>f "runs" green | hi o
step A program built on Debian 13 may need functions that Debian 12 does not have. | n>o "GLIBC_2.38 not found" red | hi n
```

| System | glibc | System | glibc |
| --- | --- | --- | --- |
| Red Hat 8 | 2.28 | Ubuntu 22.04 | 2.35 |
| Red Hat 9 | 2.34 | Ubuntu 24.04 | 2.39 |
| Red Hat 10 | 2.39 | Ubuntu 26.04 | 2.43 |
| Debian 11 | 2.31 | Debian 12, 13 | 2.36, 2.41 |

`ldd --version` prints the number in its first line.

**So build on the oldest system on which the program must run.** Or build and run in the same version, as in a good Dockerfile. For C++, there is a second library with the same rule, `libstdc++`: `GLIBCXX_3.4.32 not found`.

Two relatives of this error:

- **`undefined symbol: ...`** (often with `symbol lookup error`). The library was found, but it does not have this function. It is another version than the one of the build. The loader searches many functions only when they are called for the first time, so this can also happen after days. `ldd -r PROGRAM` checks all of them at once. In C++, the name looks like `_ZN5scale5weighEv`, and `c++filt _ZN5scale5weighEv` turns it into `scale::weigh()`. Ship program and library from the same build.
- **`undefined reference to ... std::__cxx11::...`** while linking. A supplier has built the library with the old kind of C++ texts. Ask for a new build, or compile your own code with `-D_GLIBCXX_USE_CXX11_ABI=0`.

You cannot repair this by copying a newer `libc.so.6` onto the server. Every program there uses it, and you may lose the whole system.

### Static: everything in one file

With `-static`, the libraries are copied into the program. It then runs on every Linux with the same processor, even in the empty image `scratch`.

| | Shared | Static |
| --- | --- | --- |
| Size of our program | 17 KB, and the libraries of the system | 939 KB, and nothing else |
| Security update of a library | New base image, done | **The program must be built again** |
| Runs on | Systems with the same or newer glibc | Everywhere |

With glibc, static programs have limits: looking up host names can fail. For this, people use **musl** (Alpine), which is made for it. (It asks only `/etc/hosts` and DNS. Who gets user names or host names from LDAP needs glibc.) But musl is another library, not a small glibc: its memory management is slower with many threads, each thread gets a much smaller stack (128 KB instead of usually 8 MB), and it asks the DNS servers in a different way. A program that crashes or is slow **only on Alpine** is usually one of these three.

**The memory stays high, and there is no leak?** With many threads, glibc keeps several stores of free memory and gives them back late. `MALLOC_ARENA_MAX=2` limits their number. Test the speed after it.

### Another processor

A program for ARM can be built on an Intel computer in two ways. **Emulation:** `docker build --platform linux/arm64` pretends to be the other processor. The project needs no change, but the emulator must be [installed once](/programming/deploying/02-container-images/), but it is many times slower. **Cross compiling:** a special compiler such as `aarch64-linux-gnu-gcc` runs at full speed on your processor and writes for the other one. It also needs all libraries and header files for ARM. For large projects, a real ARM machine in the pipeline is the simplest.

### When it crashes: 139

C does not check much. If a program reads memory that does not belong to it, the kernel ends it with **SIGSEGV**: *segmentation fault*, exit code **139** (128 + 11). There is no further text.

| Code | Signal | Meaning |
| --- | --- | --- |
| 139 | SIGSEGV | Forbidden memory |
| 134 | SIGABRT | It noticed a fault itself, for example `free(): invalid pointer` |
| 132 | SIGILL | An instruction that this processor does not have. Built for a newer CPU, often with the option `-march=native`, which means "for exactly the processor of this build machine". Remedy: a fixed, older level such as `-march=x86-64-v2` |
| 135 | SIGBUS | Often a file that got shorter while it was used, or a too small `/dev/shm` in a container |

What the developers need is a **core dump**: a picture of the memory at the moment of the crash.

1. Allow it: `ulimit -c unlimited`, or `docker run --ulimit core=-1`.
2. Find it: `cat /proc/sys/kernel/core_pattern` **of the host** says where it goes. With systemd, `coredumpctl list` and `coredumpctl info` show it.
3. Read it with the debugger GDB: `gdb ./scale core`, then `bt` (*backtrace*, the list of functions, the last one first). In `this=0x0`, the `0x0` is an empty address: the program wanted to use something that does not exist.

**The program hangs and does not crash?** Then look into the running one: `gdb -p PID -batch -ex 'thread apply all bt'` prints the stacks of **all** threads. If several stand in `pthread_mutex_lock`, each one waits for a lock that another one holds (*deadlock*).

**And in a container?** `core_pattern` belongs to the host, and all containers share it. Look at its first letter:

| It says | Where the dump goes |
| --- | --- |
| `core` or another name | Into the working folder **of the program, in the container**. With `--rm`, it is gone with the container. So mount a volume there, and the user of the program must be allowed to write into it |
| `/dumps/core.%e.%p` | Into this folder of the container. `%e` is the name of the program, `%p` the process number |
| <code>&#124;/usr/share/apport/...</code> or <code>&#124;/usr/lib/systemd/systemd-coredump ...</code> | The kernel gives it to this program **on the host**. In the container, you find nothing |

`core=-1` in `--ulimit` means "no limit for the size". And GDB must see **the same program and the same libraries** as at the time of the crash. So start it in the same image. With other libraries, it shows wrong names, without any warning that you would notice.

This only shows names and lines if the program was built with `-g`. Many keep the names in a separate file and deliver the program without them (`strip`). A number in both files, the **build ID**, shows which ones belong together. `file PROGRAM` prints it.

A core dump contains the memory, so also **passwords**.

A second way needs no core dump, but a new build: the developers build a test version with **AddressSanitizer** (`-fsanitize=address`). It is about two times slower, and names the exact line. You try it in the lab.

You read its report in blocks: the first one says who used the memory wrongly, `freed by thread` who had given it back, `previously allocated by` who had asked for it. Such a find stops the release, even if all normal tests are green. For faults between threads, there is `-fsanitize=thread`, in a test version of its own. If you cannot build again, take **Valgrind**. It works with the finished program, but 10 to 50 times slower.

### Safety

About two thirds of the serious weaknesses in large C and C++ projects come from faults with memory. That is why new projects often choose [Rust](/programming/rust/) or [Go](/programming/go/). For you:

- Update the libraries of the system, above all OpenSSL, zlib and image libraries. All languages use them inside.
- Three options make attacks harder. The packages of the large distributions already use them. The faults stay in the program, but they end with a crash instead of a burglary:

| Option | What it does |
| --- | --- |
| `-fstack-protector-strong` | Puts a secret number behind the variables of a function. If it has changed at the end, somebody wrote too far, and the program stops with 134 |
| `-D_FORTIFY_SOURCE=3` | Functions that copy text or memory check the size of the target |
| `-pie` | The program lies at another address in memory at each start, so an attacker cannot know it |

## Worked example

**Problem:** a supplier sends a program. On your server: `./meter: /lib/x86_64-linux-gnu/libstdc++.so.6: version 'GLIBCXX_3.4.32' not found (required by ./meter)`.

1. **Which step?** It was compiled and linked. It fails while **loading**. So the program is fine, and the surroundings are not.
2. **What is missing?** The library is there, but not in the needed version. `GLIBCXX` is the C++ library, and it belongs to the version of GCC.
3. **Which system do we have?** `cat /etc/os-release`: Debian 12. The supplier has built it on something newer.
4. **Bad ideas:** copy a newer `libstdc++.so.6` to `/lib`. Or install packages of Debian 13 on Debian 12.
5. **Good ideas:** the supplier builds on Debian 12 or older. Or you run it in a container with `debian:13-slim`: the container brings its own libraries, and only the kernel comes from the host.
6. You choose the container, today, and write to the supplier, for next time.

## Demo lab

Files are in
[`labs/programming/deploying/15-c-and-cpp`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/15-c-and-cpp).

```bash norun
cd ~/learn/labs/programming/deploying/15-c-and-cpp
./setup.sh
```

`gcc.sh` runs a command in the image `gcc:15`, in the folder where you are.

**1. Build it, twice.**

```bash
cd scale
../gcc.sh make
../gcc.sh make
ls -l scale libweigh.so | awk '{print $5, $9}'
```

```text
gcc -O2 -g -Wall -Wextra -fPIC -c -o main.o main.c
gcc -O2 -g -Wall -Wextra -fPIC -c -o weigh.o weigh.c
gcc -shared -o libweigh.so weigh.o
gcc -o scale main.o -L. -lweigh 
make: Nothing to be done for 'all'.
16744 libweigh.so
17336 scale
```

First two files are compiled, then the library is made, then the program. The second time, there is nothing to do. The last lines show the size in bytes and the name.

**The larger sister.** `label.cpp` is a C++ program. Its compiler is `g++`:

```bash
../gcc.sh g++ -o label label.cpp
../gcc.sh ./label
../gcc.sh ldd ./label
```

```text
+-------------------+
| Espresso Blue Cup |
	linux-vdso.so.1 (0x00007f3c76736000)
	libstdc++.so.6 => /usr/local/lib64/libstdc++.so.6 (0x00007f3c764af000)
	libm.so.6 => /lib/x86_64-linux-gnu/libm.so.6 (0x00007f3c763bf000)
	libgcc_s.so.1 => /usr/local/lib64/libgcc_s.so.1 (0x00007f3c76392000)
	libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6 (0x00007f3c7619e000)
	/lib64/ld-linux-x86-64.so.2 (0x00007f3c76738000)
```

Four libraries instead of one. `libstdc++` is the library of C++. If somebody says "it needs GLIBCXX", this is the file.

**2. Lena's problem.**

```bash
../gcc.sh ./scale 250
echo "exit code $?"
../gcc.sh ldd ./scale
```

```text
./scale: error while loading shared libraries: libweigh.so: cannot open shared object file: No such file or directory
exit code 127
	linux-vdso.so.1 (0x00007f049e0c9000)
	libweigh.so => not found
	libc.so.6 => /lib/x86_64-linux-gnu/libc.so.6 (0x00007f049dec5000)
	/lib64/ld-linux-x86-64.so.2 (0x00007f049e0cb000)
```

You know 127 as "the command was not found". Here the program is found, but the loader cannot finish its work, and it uses the same number.

The library is in the same folder, and still `not found`. For a test, tell the loader where to look. `env NAME=value` sets a variable for one command:

```bash
../gcc.sh env LD_LIBRARY_PATH=. ./scale 250
```

```text
250 g cost 6.00 euros
```

**3. The same file on three other systems.**

```bash
for image in debian:13-slim debian:12-slim alpine:3.23; do
  echo "== $image"
  IMAGE=$image ../gcc.sh env LD_LIBRARY_PATH=. ./scale 250
done
```

```text
== debian:13-slim
250 g cost 6.00 euros
== debian:12-slim
./scale: /lib/x86_64-linux-gnu/libc.so.6: version `GLIBC_2.38' not found (required by ./libweigh.so)
== alpine:3.23
env: can't execute './scale': No such file or directory
```

Three systems, three answers. Debian 13 has the same glibc as our compiler image. Debian 12 is too old. Alpine has no glibc at all. The last message speaks of `./scale`, but it means the **loader** that is missing, as you know from [Container images](/programming/deploying/02-container-images/).

**4. Which function is the new one?**

```bash
../gcc.sh objdump -T libweigh.so | grep GLIBC_2.38
```

```text
0000000000000000      DF *UND*	0000000000000000 (GLIBC_2.38) __isoc23_strtol
```

`objdump -T` lists the functions that a library offers and needs, with their version. The interesting part is `*UND*`, *undefined*: the library **needs** this function, and another one must bring it. That is why the address at the beginning and the size in the middle are only zeros. `DF` means: it is a function (`F`) in the list for the loader (`D`). In the source, there is only `strtol`, a function from the seventies. The new glibc gave it a new inner version, so everything that is built with it needs the new system.

**5. Static.**

```bash
../gcc.sh make scale-static
ls -l scale-static | awk '{print $5, $9}'
IMAGE=alpine:3.23 ../gcc.sh ./scale-static 250
IMAGE=debian:12-slim ../gcc.sh ./scale-static 250
```

```text
gcc -static -o scale-static main.o weigh.o
939056 scale-static
250 g cost 6.00 euros
250 g cost 6.00 euros
```

One file, and it runs everywhere.

**6. A crash.** Somebody presses the button without a bag on the scale:

```bash
../gcc.sh env LD_LIBRARY_PATH=. ./scale
echo "exit code $?"
```

```text
exit code 139
```

139 and silence. Now the test version, built with AddressSanitizer:

```bash
../gcc.sh gcc -g -fsanitize=address -o scale-test main.c weigh.c
../gcc.sh ./scale-test 2>&1 | grep -E 'ERROR|/src/' | cut -c1-110
```

```text
==1==ERROR: AddressSanitizer: SEGV on unknown address 0x000000000000 (pc 0x7f91c21eb49d bp 0x00000000000a sp 0
    #2 0x00000040127d in weigh /src/weigh.c:6
    #3 0x0000004011d3 in main /src/main.c:7
    #6 0x0000004010c0 in _start (/src/scale-test+0x4010c0)
```

Read it from top to bottom: `weigh`, in line 6 of `weigh.c`, was called by `main`, in line 7. There, the program uses `argv[1]`, the first word after the program name, although nobody has given one. The numbers before `in` are addresses, and you do not need them. The lines `#0`, `#1`, `#4` and `#5` are missing, because `grep` has only let the lines with `/src/` through. They are inside of the C library. `_start` is the small piece of code that calls `main`.

**7. The same crash, with a core dump.** The production program is not built with AddressSanitizer. So now the other way. The image `scale-gdb` is an Ubuntu 26.04 with GDB. Its glibc is newer than the one of our build, so the program runs there. `ulimit -c unlimited` allows the dump, and the second command reads it:

```bash
docker build -q -t scale-gdb ../gdb
IMAGE=scale-gdb ../gcc.sh sh -c 'ulimit -c unlimited; LD_LIBRARY_PATH=. ./scale'
ls -l core
IMAGE=scale-gdb ../gcc.sh env LD_LIBRARY_PATH=. gdb -q -batch -ex bt scale core 2>&1 | grep '^#'
```

```text
sha256:195b3f40c4aeffe5a018e5a2e79b48229a0a8c303ba1f6846dd495cf824c5c86
Segmentation fault (core dumped)
-rw------- 1 root root 335872 Dec 24 11:40 core
#0  0x00007fe5cd27db84 in ?? () from /usr/lib/x86_64-linux-gnu/libc.so.6
#0  0x00007fe5cd27db84 in ?? () from /usr/lib/x86_64-linux-gnu/libc.so.6
#1  0x00007fe5cd44a126 in weigh (grams=<optimized out>, price_per_kg=price_per_kg@entry=24) at weigh.c:6
#2  0x0000000000401065 in main (argc=<optimized out>, argv=0x7ffe48dd8f38) at main.c:7
```

`-q` and `-batch` mean "no greeting, and end when you are ready". `-ex bt` runs the command `bt`. Line `#0` is the place of the crash, inside of the C library. `??` stands there because we have no names for this library. Below it is the way to it: `weigh` in line 6, called by `main` in line 7. It is the same result as before, but from a normal program and after the crash. (GDB shows the line `#0` twice, once as a greeting.)

**No file `core`?** First look with `ls core*`. Many systems put the process number into the name, for example `core.7`. Then use this name in the next command. If there is none at all, your host gives dumps to another program. `cat /proc/sys/kernel/core_pattern` begins with `|`, as on every Ubuntu desktop. You get the same lines if GDB starts the program itself:

```bash
IMAGE=scale-gdb ../gcc.sh env LD_LIBRARY_PATH=. gdb -q -batch -ex run -ex bt scale 2>&1 | grep '^#'
```

```text
#0  0x00007f86f8e9db84 in ?? () from /usr/lib/x86_64-linux-gnu/libc.so.6
#1  0x00007f86f906a126 in weigh (grams=<optimized out>, price_per_kg=price_per_kg@entry=24) at weigh.c:6
#2  0x0000000000401065 in main (argc=<optimized out>, argv=0x7ffd59b75f78) at main.c:7
```

**8. A clean image.**

```bash
cd ..
cat scale/Dockerfile
docker build -q -t scale scale
docker run --rm scale 1000
docker images scale --format '{{.Size}}'
```

```text
FROM gcc:15 AS build
WORKDIR /src
COPY . .
RUN make clean && make && make install DESTDIR=/out

FROM debian:13-slim
COPY --from=build /out /
RUN ldconfig
USER nobody
ENTRYPOINT ["scale"]
sha256:3c08af126e1ca5ee71a1f38bae311794f947b2d600695aa8e0e04711db4b816c
1000 g cost 24.00 euros
118MB
```

**9. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. Name the three steps from the source to the running program.
2. What does the loader do?
3. In which direction does glibc keep its promise?

**Apply**

4. Write the three CMake commands for a build in the folder `build` with the type `Release`.
5. A program needs `libpq` in the final image. Which package do you install in the build stage, and which one in the last one (Debian)?
6. Which command shows whether all libraries of `/usr/sbin/nginx` are found?

**Troubleshoot**

7. `undefined reference to 'compress'`. This is a function of the library zlib, whose file is `libz.so`. Which step is it, and which option is missing?
8. `Makefile:7: *** missing separator. Stop.` What is wrong in line 7?
9. A Python program ends in production with 139. Python itself is stable. Where do you search?

**Design**

10. A program must run at customers with Debian 11 to 13 and Red Hat 9. How do you build it?
11. Shared or static, for a tool that 200 servers use, and that contains OpenSSL?
12. Plan what must be prepared **before** the first crash, so that a crash at night can be explained.

<details>
<summary>Solutions</summary>

1. Compile, link, load.
2. It finds the shared libraries at each start and connects them with the program.
3. Programs that were built with an old version run with a newer one, not the other way round.
4. `cmake -B build -DCMAKE_BUILD_TYPE=Release`, `cmake --build build`, `cmake --install build`
5. `libpq-dev`, and `libpq5`.
6. `ldd /usr/sbin/nginx`
7. Linking. The library with this function was not given: `-lz`, because `-lNAME` searches for `libNAME.so`.
8. The command begins with spaces instead of a tab.
9. In a package with a part in C, for example for numbers, pictures or a database. A core dump shows the name of the library.
10. In a container with the oldest glibc of all of them. Debian 11 has 2.31, Red Hat 9 has 2.34, so take Debian 11. Or static with musl. Or deliver a container image.
11. Shared, with the OpenSSL of the system. A weakness in OpenSSL is then repaired by the normal updates, without a new build of the tool.
12. Core dumps are allowed and have a safe place with enough room. The programs are built with `-g`, or the names are kept for each version. Everybody can see which version runs. Somebody knows how to open the dump, and who may see it.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh`.

**What the user reports:** "The new image of the scale does not build. I only took away an option in the Makefile that looked useless."

There are three faults, one in `broken/Makefile` and two in `broken/Dockerfile`. It is right when this prints `500 g cost 12.00 euros`:

```bash norun
docker build -t scale:broken broken
docker run --rm scale:broken 500
```

<details>
<summary>Solution</summary>

1. `undefined reference to 'weigh'`. A link error: the option `-lweigh` is missing in the line of `scale`. Write `-L. -lweigh` again.
2. `error while loading shared libraries: libweigh.so`. The Dockerfile copies only the program. Copy the library too, and make the list new:
   ```dockerfile
   COPY --from=build /src/libweigh.so /usr/local/lib/
   RUN ldconfig
   ```
3. `version 'GLIBC_2.38' not found`. The last stage is `debian:12-slim`, but `gcc:15` is based on Debian 13. Take `debian:13-slim`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `undefined reference to 'weigh'`. In which step did it fail?
- Compile
+ Link
- Load
! The linker does not find a function in the given files and libraries.

? Type the command that shows which shared libraries a program needs and finds.
= ldd
! `not found` marks the missing ones.

? A library was copied to `/usr/local/lib`, but it is not found. Which command is missing? Type it.
= ldconfig
! It writes the list of the loader new.

? `GLIBC_2.38 not found`. What is the reason?
- The library is damaged
+ The program was built on a newer system than this one
- The program needs root
! Build on the oldest target system.

? Exit code 139 means:
- Not enough rights
+ The program has used forbidden memory
- Stopped by an administrator
! 128 + 11, SIGSEGV.

? Which compiler option adds the line numbers for debugging? Type it.
= -g
! It does not make the program slower.

? A static program contains OpenSSL. OpenSSL gets a security update. What must you do?
- Nothing
- Update the package on the server
+ Build the program again
! The old code is inside of the file.

? What must a command line in a Makefile begin with?
- Four spaces
+ A tab
- A dollar sign
! Otherwise: `missing separator`.

? A program gets its library with `$ORIGIN` in the path. What does this mean?
+ The folder in which the program is
- The home folder
- The folder of the source code
! So program and library can be moved together.

? Which file has a picture of the memory at the moment of a crash?
- Log file
+ Core dump
- Object file
! It can contain passwords, too.
```

## Common mistakes

- **Copying `libc.so.6`** from another system.
- **`LD_LIBRARY_PATH` as a permanent setting** for the whole server.
- **Reading the last error of a long build.** The first one is the reason.
- **Build stage and last stage with different versions** of the system. The number in a package name such as `libicu72` or `libssl3` belongs to the library, and the next Debian has another one (`libicu76`). So after a change of the base image, the old name does not exist. Search the new one: `apt-cache search libicu`.
- **`curl ... | sh` and `make install` on a server.** No package manager knows these files, and nobody updates them. Build a package or an image.

## In production

- **Shared memory:** databases and browsers in containers often need more than the 64 MB of `/dev/shm`. `--shm-size=1g` helps against 135 (SIGBUS).
- **eBPF tools and `perf`** can look into C programs while they run, without a change. `perf top` shows the busiest functions, if the names are there.
- **`ccache`** keeps results of the compiler between builds and makes pipelines much faster.

## The same idea in other languages

- **[Go](/programming/go/)** makes static programs by itself. If it uses C code ([`cgo`](/programming/go/39-cgo-and-unsafe/)), all rules of this page are back.
- **[Rust](/programming/rust/)** normally needs glibc too, so the rule "build on the oldest" is valid. With the target `musl`, it is static.
- **[Python](/programming/python/35-extensions/) wheels** have names such as `manylinux_2_28`. This is exactly the promise "needs glibc 2.28 or newer".
- **[.NET](/programming/deploying/07-dotnet-basics/)** native AOT and native images of [Java](/programming/deploying/05-java-applications/) make programs of this kind, with the same questions.

## Oral questions

1. *A program does not find a library that is there. Explain the search.* Strong answer: `ldd`, the order, `ldconfig`, `$ORIGIN`. ([Where Linux searches for libraries](#where-linux-searches-for-libraries))
2. *A program of a supplier says `GLIBC_... not found`. What do you do?* Strong answer: direction of the promise, never copy glibc, container or older build. ([Too new for this system](#glibc_238-not-found-too-new-for-this-system))
3. *Shared or static?* Strong answer: size, updates, where it runs, limits of glibc. ([Static](#static-everything-in-one-file))
4. *A service ends with 139. What now?* Strong answer: the signal, core dump, where it lies, `bt`, names, test version. ([When it crashes](#when-it-crashes-139))
5. *What belongs in the build stage and what in the last stage?* Strong answer: compiler and `-dev` packages against the libraries only, the same system version. ([configure, CMake, Meson](#configure-cmake-meson))

## Cheat sheet

| Task | Command |
| --- | --- |
| Build with make | `make -j4`, `make install DESTDIR=/out` |
| Build with CMake | `cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build` |
| Needed libraries | `ldd FILE` |
| Needed glibc version | `objdump -T FILE \| grep GLIBC` |
| Version of glibc here | `ldd --version` |
| List of the loader new | `ldconfig` |
| What kind of file is it? | `file FILE` |
| Read a core dump | `gdb PROGRAM core`, then `bt` |

| Error | Step and first thought |
| --- | --- |
| `fatal error: x.h: No such file` | Compile, `-dev` package missing |
| `undefined reference` | Link, `-l` missing |
| `cannot open shared object file` | Load, library missing or `ldconfig` |
| `GLIBC_... not found` | Load, system too old |
| `no such file or directory`, but it is there | Loader missing: other C library or other processor |
| `exec format error` | Other processor |

## Primary sources

- [`ld.so`, the loader](https://man7.org/linux/man-pages/man8/ld.so.8.html) and [`ldconfig`](https://man7.org/linux/man-pages/man8/ldconfig.8.html)
- [GNU make manual](https://www.gnu.org/software/make/manual/make.html)
- [CMake: command line](https://cmake.org/cmake/help/latest/manual/cmake.1.html)
- [GCC: options](https://gcc.gnu.org/onlinedocs/gcc/Option-Summary.html)
- [Core dumps](https://man7.org/linux/man-pages/man5/core.5.html)

```next
`ldconfig`, and the scale weighs again: 250 grams, 6.00 euros. Lena knows now that Linux never looks beside the program.
Every café is running. You close the last ticket, and Mira comes in with a box. "I have bought three more," she says. "One has something with 'mix.exs', one has 'deno.json', and for the third one, nobody knows." The file ends in `.pl`.
/programming/deploying/16-more-languages/ | Field guide to more languages
```
