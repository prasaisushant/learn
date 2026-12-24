---
title: What is Linux?
description: Computer, operating system, kernel, distribution, shell and terminal, explained from zero, with your first commands.
sidebar:
  label: What is Linux?
  order: 0.5
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0. You need no knowledge before this page.*

```story
In the back room of the café, behind the sacks of coffee, stands a grey box. It hums.
The café is called the Blue Cup, and it belongs to your friend Mira. "This is **beans**," she says. "Our server. It does the cash desk, the orders, the website. Tom looked after it, but Tom has moved away."
On the box sticks a yellow note, in Tom's handwriting: "Never switch it off. And do not worry about 3:14."
"What happens at 3:14?" you ask. Mira shrugs. "I thought **you** know about computers."
```

```guess
? You look for the screen of the server, for a mouse, for something to click on. What do you find?
- They are in a drawer
- Somebody has stolen them
+ There are none, and nobody misses them
! Most servers in the world have no screen at all. You talk to them with words. After this page, you can do it too.
```

## The basics first

A computer sounds complicated. But there are only four parts that matter, and you can find all of them in the kitchen of the Blue Cup:

```cards
chip | The CPU is the cook | Does all the work, one step after the other, very fast
list | The memory is the table | What the cook needs **now**. Small, fast, and empty when the power goes off
disk | The disk is the storage room | Large and slow. What lies there is still there tomorrow
letter | The network card is the back door | Here, data comes in and goes out
```

Now imagine ten guests who all shout their orders at this one cook, and nobody decides whose turn it is. That is a computer without an operating system. Somebody must say who is next. This somebody is the **kernel**:

```scene
title A program never touches the disk itself. It always asks the kernel
p person 0,0 "Program" "wants to save"
k shield 50,0 "Kernel" "decides"
d disk 100,0 "Disk" "holds the file"
p -- k
k -- d
step The program says: "Please write `hello` into the file `note.txt`." | p>k "write, please" blue | hi p
step The kernel checks: who is asking? May this user write here? Is there still space? | | hi k
step Everything is fine. The kernel sends the data to the disk. | k>d "hello" green | hi k,d
step The disk is ready, and the kernel tells the program: "Done." | d>k "written" green ; k>p "done" green | hi p
step And if you are not allowed? Then the kernel stops it right here, and you read `Permission denied`. | k>p "no!" red | hi k
```

That is the whole idea of an operating system. Everything on the following pages is a detail of this picture.

:::tip[First visit?]
You do not have to remember everything on this page. Read it like a tour through a house. The rooms come one by one later, and each of them has its own page.
:::

## Why this matters

A colleague writes: "The server hangs. Is it the application, the operating system or the kernel?" You cannot answer, and you cannot even search for the answer, if these three words mean the same thing to you.

Every later page uses these words: kernel, process, shell, root, distribution. This page explains each one with things that you know from daily life, and then you type your first commands. Nothing here is difficult. But if you skip it, everything after it is.

## Objectives

After this page you can:

- name the main parts of a computer, and say what each one does
- explain what an operating system is for, and what the kernel is
- say what is different between Linux, GNU and Ubuntu
- choose a sensible Linux version for a server
- open a terminal, read the prompt, and type a command with an option and an argument
- find your way in the tree of directories, and read three common error messages

## Prerequisites

None. To try the commands, you need a Linux machine. If you do not have one, go to [Get a machine for practice](#get-a-machine-for-practice) first. You can also just read this page once, and type the commands later.

## Mental model

```mermaid
flowchart TB
  U["You"] --> P["Programs: shell, browser, web server"]
  P -->|"please read this file"| K["The kernel"]
  K --> H["Hardware: CPU, memory, disk, network card"]
```

Read it from top to bottom. You talk to **programs**. A program never touches the hardware itself. It asks the **kernel**, and the kernel does the work and brings back the answer.

The **operating system** is everything between you and the hardware: the kernel, and the basic programs around it.

## In depth

### What is inside a computer?

```guess
? How much faster can a CPU get something from the memory than from a fast SSD disk?
- About twice as fast
- About ten times
+ About a thousand times
! If the table in front of the cook were one second away, the storage room would be a trip of about a quarter of an hour. This is why Linux keeps files in memory whenever it can. You will meet this trick again on the page [Memory](/linux/23-memory/).
```

A laptop, a phone and a server in a data centre have the same four parts. Think of a kitchen:

| Part | In the kitchen | What it does |
| --- | --- | --- |
| **CPU** (processor) | The cook | Does the work. It follows instructions, one after the other, billions per second |
| **Memory** (RAM) | The table in front of the cook | Holds what is needed right now. Very fast, but small. **When the power goes off, it is empty** |
| **Disk** (SSD, hard disk) | The storage room | Keeps things for years, also without power. Large, but much slower |
| **Network card** | The door for deliveries | Sends data to other computers, and receives data |

Together, these parts are the **hardware**: what you can touch. **Software** is what you cannot touch: the instructions that the CPU follows.

Why does the difference between memory and disk matter? You write a text for an hour, and the power fails. What you saved is on the disk and still there. What you did not save was only in memory, and it is gone.

A **server** is a computer that works for other computers. It is often in a data centre, has no screen, and runs day and night. You use it over the network. In a cloud, your "server" is usually a **virtual machine**: a computer that exists only as software, inside a large real one. For you, it feels the same.

### Program and process

- A **program** is a file on the disk with instructions. It does nothing. It is like a recipe in a book.
- A **process** is a program that is running. It is like the cook who works with the recipe. It uses CPU time and has a place in memory.

One recipe can be cooked three times at the same time, and one program can run as three processes. If you open the same editor twice, you have one program and two processes.

When you start a program, it is copied from the disk into memory, and the CPU begins with its first instruction. On our small test server, 172 processes were running, although nobody was working on it.

```scene
title One program on the disk, three processes in memory
f file 0,1 "Program" "one file"
a run 80,0 "Process 1" "Mira's editor"
b run 80,1 "Process 2" "your editor"
c run 80,2 "Process 3" "your second window"
f>a "start"
f>b "start"
f>c "start"
```

### What is an operating system?

Imagine a computer **without** one. Every program would have to do these things itself:

- know how to talk to your exact disk, your exact screen and your exact network card
- hope that no other program writes to the same place in memory
- wait until all other programs are finished, because there is only one CPU

So somebody had to write a layer that does this once, for all. That is the **operating system**, short **OS**. It has four jobs:

| Job | Meaning | Example |
| --- | --- | --- |
| **Hide the hardware** | A program says "save this file", and does not need to know which disk you have | The same browser runs on a thousand kinds of laptops |
| **Share** | Many programs use one CPU, one memory, one disk | You hear music while you write |
| **Protect** | One program cannot look into another one or destroy it | A crashed game does not delete your photos |
| **Offer a place for you** | A screen with windows, or a line for commands | You can start programs and find your files |

You know several operating systems already: **Windows** on many laptops, **macOS** on Apple computers, **Android** and **iOS** on phones. **Linux** is another one. Most web servers and nearly all of the cloud run on it, and Android has the Linux kernel inside.

### What is the kernel?

The **kernel** is the heart of the operating system. It is one program, but a special one:

- It is loaded at the start of the computer, and it stays in memory until the computer is switched off.
- It is the only program that may touch the hardware directly.
- All other programs must ask it.

Think of a bank. You are standing in front of the counter. The money is behind it. You cannot go behind the counter and take it. You ask the person at the counter: "I would like 50 from my account." The person checks who you are, looks whether you may do this, and brings the money, or says no. The **program** is the customer, the **kernel** is the person at the counter, and the money is the hardware. Such a request from a program to the kernel has a name that you will meet on many pages: **system call**. Everything outside the kernel, so all normal programs, is called **user space**.

This is what happens when a program saves a file:

1. The program asks the kernel: "write these words into the file `letter.txt`."
2. The kernel checks: may this user write to this file?
3. If yes, it finds a free place on the disk and sends the data there.
4. It tells the program: "done", or "no, permission denied", or "no, the disk is full".

You will see exactly these answers again as error messages. They come from the kernel.

The kernel has five main tasks:

| Task | The question that it answers |
| --- | --- |
| Processes | Who may use the CPU now, and for how long? |
| Memory | Which part of the memory belongs to which process? |
| Files | Where on the disk is this file, and who may read it? |
| Devices | How do I talk to this disk, this keyboard, this card? The parts of the kernel that know this are called **drivers** |
| Network | Which process gets the data that has just arrived? |

**What if something crashes?** If a normal program makes a mistake, the kernel ends this one program, and all others go on. If the kernel itself makes a mistake, nobody is above it, so the whole machine stops. This is called a **kernel panic**. It is rare.

So the answer to the colleague from the beginning: a hanging **application** is one process, and you can restart it alone. A problem of the **operating system** may be a service that everybody needs, such as the network setup. A fault in the **kernel** stops everything.

```boxes
title Who may talk to whom? Each layer only speaks with its neighbour
row You
seg You | type, click, ask | blue
row Programs
seg Shell | your commands | green
seg Web server | the website | green
seg Cash desk | the sales | green
row Kernel
seg Linux kernel | the only one with a key to the hardware | orange
row Hardware
seg CPU | works | purple
seg Memory | holds | purple
seg Disk | keeps | purple
seg Network | sends | purple
```

### Linux, GNU and Ubuntu: what is what?

People use the word "Linux" for two things. Think of a car:

| In the car | In Linux |
| --- | --- |
| The engine | The **kernel**. Strictly, only this is "Linux" |
| Wheel, seats, doors, lights | The basic programs: shell, tools for files, installer, services |
| The complete car from one maker, with a service book | A **distribution**, such as Ubuntu |

An engine alone does not drive you to work. And you do not buy an engine. You buy a car.

**A short history** explains the names:

1. Around 1970, a system named **Unix** was made at Bell Labs in the USA. Many ideas that you will learn come from it. But it was not free.
2. In 1983, Richard Stallman announced the project **GNU**: a complete system like Unix that everybody may use, read, change and pass on. GNU wrote the shell **Bash**, many small tools such as `ls` and `cp`, the compiler GCC and the C library (glibc), which nearly every program uses. (A **compiler** turns the text that a programmer writes into a program that the CPU understands. A **library** is a collection of finished parts that many programs share, so that nobody has to write them again.) But the GNU kernel was not ready.
3. In 1991, Linus Torvalds, a student in Helsinki, wrote a kernel and gave it away. People joined it with the GNU programs, and there was a complete free system. This is why some people say **GNU/Linux**.

Linux is **open source**: everybody can read the text of the programs and improve it. Thousands of people and many companies do. That is also why you can run it on as many servers as you like without paying for a license. Companies pay for **support**, not for the right to use it.

```fact
There may be a Linux kernel in your pocket right now.
Android uses it, and so do many televisions, most Wi-Fi routers, and the small helicopter Ingenuity, which flew on Mars.
All of the 500 fastest supercomputers in the world have run on Linux since 2017.
```

**The licence: the GPL.** The kernel has the licence GPL, version 2. It is a deal with two sides:

- Everybody may use, change, copy and even sell the program.
- Whoever gives it to somebody else, also inside a router or a television, must offer that person the **source code**, with all changes, under the same licence.

It is like a recipe that you may cook and sell. But if you improve it, your customers may see the improved recipe too.

**Why do basic commands work on a Mac, too?** There is a common standard, **POSIX**. It says which commands, options and system calls a system of this family should have. Linux follows it, but contains no code of the old Unix. We say it is *Unix-like*. macOS is a certified Unix with a kernel of its own. So `ls`, `cd` and `grep` feel the same on both, and the details can differ.

**Upstream and downstream.** The people who write a program are **upstream**, like the spring of a river. A distribution that packs it is **downstream**. If somebody says "this is an upstream bug", then the original project must repair it. After that, the repair flows down to your distribution as an update.

**Three kinds of licences.** You will meet these words in every list of software:

| Word | The deal | Examples |
| --- | --- | --- |
| **Copyleft** | You may change it and pass it on. Then your changes must stay open, too | GPL: the kernel, Bash |
| **Permissive** | You may do nearly everything, also put it into a closed product | MIT, BSD, Apache |
| **Proprietary** | You may use it, but you do not get the source | Many drivers and commercial programs |

**One old name.** The **LSB** (*Linux Standard Base*) wanted to make all distributions alike. It is hardly alive today, but the command `lsb_release` still has its name.

### Distributions

A **distribution** takes the Linux kernel, adds thousands of programs, tests that they work together, and sends you corrections for years. There are hundreds of them, but most belong to a few families:

| Family | Examples | How you install software | Typical place |
| --- | --- | --- | --- |
| Debian | Debian, **Ubuntu** | `apt`, files that end in `.deb` | Servers, cloud, laptops |
| Red Hat | RHEL, Rocky, Alma, Fedora, Amazon Linux | `dnf`, files that end in `.rpm` | Companies, AWS |
| SUSE | SLES, openSUSE | `zypper`, also `.rpm` | Companies, often in Europe |
| Alpine | Alpine | `apk` | Very small, popular in containers |

What is the same everywhere: the kernel, the shell, and most of the commands on these pages. What differs: the tool for installing, some paths and names, and the versions. If you know one family well, you learn another one in a few days.

Alpine is a special case. It uses other basic programs (BusyBox) and another C library (musl) to stay small. So a program that was built for Ubuntu often does not start there.

These notes use **Ubuntu**, and say where Red Hat is different.

```scene
title Families of distributions. Relatives use the same tools
k chip 50,0 "Linux kernel" "the same for all"
d parcel 5,1.3 "Debian" "apt, .deb"
r parcel 50,1.3 "Red Hat" "dnf, .rpm"
a parcel 95,1.3 "Alpine" "apk"
u laptop 5,2.5 "Ubuntu" "these notes"
c server 50,2.5 "RHEL, Alma" "Amazon Linux"
x box 95,2.5 "Containers" "very small"
k -- d
k -- r
k -- a
d -- u
r -- c
a -- x
```

**How Debian makes a release.** A new package first goes to **unstable** (its nickname is always *sid*). After some time without serious faults, it moves to **testing**. At some point, testing is frozen, repaired, and becomes the next **stable**. Servers use stable. Ubuntu takes most of its packages from Debian unstable and makes its own releases from them.

**If you ever meet SUSE.** You know `apt`, so you can already read this table:

| Task | Ubuntu | SUSE |
| --- | --- | --- |
| Load the new lists | `apt update` | `zypper refresh` |
| Install, remove | `apt install`, `apt remove` | `zypper install`, `zypper remove` |
| Bring new versions | `apt upgrade` | `zypper update` |
| Search, show details | `apt search`, `apt show` | `zypper search`, `zypper info` |
| Show the sources, add one | files in `sources.list.d` | `zypper repos`, `zypper addrepo URL NAME` |
| Who brings this file? | `apt-file search FILE` | `zypper what-provides FILE` |

*We did not run `zypper`.*

**Linux without a screen.** Your router, a cash register and a car can run Linux, too. This is called an **embedded system**: small, made for one job, often with BusyBox instead of the normal commands.

**Kali Linux** is a distribution that films like. It is a toolbox full of attack programs for people who test security. It is neither a normal system for every day nor a specially safe server.

### Which version? LTS and interim

A new Ubuntu comes out every six months. The number is the year and the month: 26.04 is April 2026, and 25.10 was October 2025. There are two kinds:

| | **LTS** (long term support) | **Interim** |
| --- | --- | --- |
| How often | Every 2 years, in April of the even years: 22.04, 24.04, 26.04 | Every 6 months in between: 25.04, 25.10 |
| Free security updates | **5 years** | **9 months** |
| Good for | Servers, and everything that must work for a long time | Trying new things |

For a server, take the **LTS**. With an interim version, you would have to upgrade the whole system again after nine months, or run without security updates. With the paid (for a few private machines, free) service Ubuntu Pro, an LTS gets security updates for 5 more years.

"Out of support" sounds harmless, but it is not. When a new hole is found, nobody repairs it in your version, and attackers know this.

**Why are the versions in an LTS so old?** Because it keeps the same version of each program for years, and copies only the security corrections into it. This is called **backporting**. So nothing changes under your feet, and it is still safe. A tool that only compares version numbers may say "this version has a hole", although it was closed long ago. Then look at the security notices of the distribution before you worry.

**What does 26.04.1 mean?** It is the same release, 26.04. The third number only says: this installation image already contains all updates up to a certain day. If you run `apt upgrade` on an older 26.04, you arrive at the same place.

**Fixed or rolling?** There are two ways to publish a distribution:

| Kind | How it works | Examples |
| --- | --- | --- |
| **Fixed release** | A numbered version. The programs in it stay almost the same for years and get repairs | Ubuntu, Debian stable, RHEL |
| **Rolling release** | No big versions. Every program moves to its newest version all the time | Arch, openSUSE Tumbleweed |

A fixed release is like a printed menu: you know what you get. A rolling one is a blackboard that changes every day. Servers usually prefer the printed menu.

**Two kernels for one LTS.** Ubuntu offers two series of kernels for an LTS:

- **GA**: the series with which the release came out. It stays for the whole life. Choose it if you want as little change as possible.
- **HWE** (hardware enablement): newer series, taken from later Ubuntu versions. Choose it for new hardware or new functions. The package has a name such as `linux-generic-hwe-24.04`.

**After the end of support**, a release leaves the normal servers and moves to `old-releases.ubuntu.com`. `apt update` then says `no longer has a Release file`. To save such a machine, first write the new address into its package sources. Then go from release to release until you reach an LTS. A new installation is usually better.

**Server or Desktop?** Both images install the same system with the same package sources. The server image has no graphical desktop and fewer programs. With the missing packages (`ubuntu-desktop`, `nginx`), one can do the work of the other.

**The numbers of the kernel.** `7.0.0-48-generic` reads like this: `7` is the main version, the next `0` the new functions, and the third number the repairs. Ubuntu always writes `0` there. Its own number, `48`, grows with its updates and repairs. On kernel.org, you find three kinds: **mainline** is the newest work, **stable** is the last finished one with repairs, and **longterm** (LTS) gets repairs for years. A server gets its kernel from the distribution, and the distribution brings the repairs into it.

### Shell and terminal

On a laptop, you click on pictures. On a server, there is usually no picture at all. You **type**. Three words belong to this, and many people mix them up:

| Word | What it is | Compare |
| --- | --- | --- |
| **Terminal** | The window where text appears and where you type | The telephone |
| **Shell** | The program that reads your line and starts what you asked for. On Ubuntu it is **Bash** | The person at the other end |
| **Command** | What you type | Your sentence |

The shell is a normal program, not a part of the kernel. The name says it: it is the shell **around** the kernel, the part that you can touch.

Why do professionals type? A command can be repeated exactly, written into a document, sent to a colleague, and run on a hundred servers. A click cannot.

When you open the terminal, you see the **prompt**. It means: "I am ready, type something."

```text
student@lab:~$
```

| Part | Meaning |
| --- | --- |
| `student` | Your user name |
| `lab` | The name of the machine. Look at it before each dangerous command. Many accidents happen on the wrong server |
| `~` | Where you are. `~` is a short form for your own directory |
| `$` | You are a normal user. `#` in this place means that you are the administrator |

**What draws the windows on a desktop?** A server needs none of this. But the words appear often:

| Word | Its job | Examples |
| --- | --- | --- |
| Display server | Draws the windows and reads mouse and keys | **Wayland** (today), X.Org or **X11** (old) |
| Display manager | The login screen | gdm, sddm, lightdm |
| Window manager | Moves windows and draws their frames. In Wayland, it is one program with the display server, the *compositor* | Mutter, KWin |
| Desktop | All together, with menu and programs | GNOME, KDE |

`echo $XDG_SESSION_TYPE` says where you are: `wayland`, `x11`, or `tty` for a login without windows.

### Your first commands

```story
A black screen, white letters, a blinking line.
You have connected a keyboard and a screen to the box, only for today. Mira takes a step back. "It looks like in a film with hackers," she whispers.
"It only waits," you say. "It waits for a word from us."
```

The examples on these pages come from our practice machine, which has the name `lab`. On beans, you would read `beans` in its place.

Type the word after the `$`, and press Enter. The `$` itself belongs to the prompt, so **do not type it**. The lines below it are the answer.

```console
$ whoami
student
$ hostname
lab
$ date
Wed Dec 23 05:35:15 UTC 2026
```

"Who am I?" prints your user name. `hostname` prints the name of the machine. `date` prints the date and the time, with the time zone (`UTC`).

If nothing seems to happen, the command may be waiting. **Ctrl+C** stops it and gives you the prompt back. Remember this one first.

Now ask the machine what it is. The second command, `cat`, shows the content of a file:

```console
$ uname -srm
Linux 7.0.0-48-generic x86_64
$ cat /etc/os-release
PRETTY_NAME="Ubuntu 26.04.1 LTS"
NAME="Ubuntu"
VERSION_ID="26.04"
...
```

Here you can see the difference between engine and car. The first command asks for the **kernel**: its name is Linux, and its version is 7.0.0-48. The three letters ask for three things: `-s` for the name of the kernel, `-r` for its version (**r**elease), and `-m` for the kind of CPU (**m**achine). `x86_64` is the kind of CPU, the usual one in PCs and servers. The other common kind is `aarch64` (ARM). The second command shows the **distribution**: Ubuntu 26.04.1 LTS. They are two different things with two different version numbers.

And the hardware from the beginning of this page:

```console
$ nproc
2
$ free -h
               total        used        free      shared  buff/cache   available
Mem:           2.9Gi       644Mi       1.2Gi       151Mi       1.4Gi       2.3Gi
Swap:             0B          0B          0B
$ df -h /
Filesystem      Size  Used Avail Use% Mounted on
/dev/vda1        11G  3.7G  6.8G  36% /
```

| Command | The question | The answer here |
| --- | --- | --- |
| `nproc` | How many CPUs? | 2 |
| `free -h` | How much memory? | 2.9 GiB in `total`. `available` says how much programs can still get: 2.3 GiB. Ignore the other columns and the line `Swap` for now. The page [Memory](/linux/23-memory/) explains them |
| `df -h /` | How much disk? | 11 GB in `Size`, and 3.7 GB are used. That is 36% |

`-h` means "for **h**umans": without it, you get long numbers that are hard to read. The columns of `df`:

| Column | Meaning |
| --- | --- |
| `Filesystem` | Which part of which disk |
| `Size`, `Used`, `Avail` | How large it is, how much is used, and how much is still free (available) |
| `Use%` | The used part in percent. Above 90%, you should do something |
| `Mounted on` | In which directory you find it. `/` is the top of everything |

Sizes are counted in **bytes**. One byte is about one letter. `M` stands for about a million bytes, and `G` for about a billion. `Mi` and `Gi` are nearly the same, only a little more, because computers count with 1024 and not with 1000.

**Kinds of CPU.** A program is made for one kind, and it does not run on another. (`Exec format error` is the message for this.)

| `uname -m` | Name in packages | Where |
| --- | --- | --- |
| `x86_64` | `amd64` | Normal PCs and servers, from Intel and AMD |
| `aarch64` | `arm64` | Phones, Raspberry Pi, new Macs, cheap cloud servers |
| `riscv64` | `riscv64` | RISC-V: an open design that everybody may build. Still mostly small boards |
| `i686` | `i386` | Old PCs with 32 bits |

`dpkg --print-architecture` prints the name for packages.

### The parts of a command

Most commands have the same form:

```text
ls      -l         /etc
command option     argument
```

| Part | Meaning |
| --- | --- |
| **Command** | Which program: `ls` lists files |
| **Option** | How it should work. It begins with `-`. `-l` means "long", with more details |
| **Argument** | What it should work on: the directory `/etc` |

Between the parts, there is always a **space**. `ls-l` is wrong, because the shell looks for a program with the name `ls-l`. Several short options can be joined: `uname -srm` is the same as `uname -s -r -m`. Long options have two dashes: `ls --all`.

**Large and small letters are different.** `whoami` works, and `Whoami` does not. This is also true for names of files: `Note.txt` and `note.txt` are two files.

You do not need to learn all options. Nearly every command explains itself with `--help`:

```console
$ whoami --help
Print the current username.

Usage: whoami
```

```boxes
title One line, three parts, with a space between them
row
seg ls | the command: what to do | blue
seg -l | the option: how to do it | orange
seg /etc | the argument: with what | green
```

### Files and directories: one tree

A **file** holds data: a text, a picture, a program. A **directory** (on Windows: folder) holds files and other directories.

Windows has `C:` and `D:`. Linux has only **one** tree. It begins at `/`, the **root directory**, and everything hangs below it, also a second disk or a USB stick:

```mermaid
flowchart TB
  R["/"] --> E["etc"]
  R --> H["home"]
  R --> V["var"]
  R --> T["tmp"]
  E --> O["os-release"]
  H --> S["student"]
  S --> N["note.txt"]
```

The same tree, with a word for each branch:

```tree
title One tree. Everything hangs below /
folder / | the root, the beginning of everything
  folder etc | the settings of the machine
    file os-release | which Linux is this?
  folder home | the rooms of the people
    folder student | your own room
      file note.txt | your file: /home/student/note.txt
  folder var | things that grow, such as logs
  folder tmp | the notepad. It is emptied
```

The way from the top to a file is its **path**. The names are separated by `/`: the path of the file `note.txt` in the picture is `/home/student/note.txt`.

The most important directories:

| Directory | What is in it |
| --- | --- |
| `/home` | One directory for each person. Yours is `/home/YOURNAME`, short `~` |
| `/etc` | The settings of the system, as text files |
| `/usr` | Installed programs. Most commands are files in `/usr/bin` |
| `/var` | Data that grows: logs, databases, mail |
| `/tmp` | For a short time. It is emptied |
| `/dev` | The devices, shown as files. `/dev/vda` is a disk |
| `/boot` | The kernel, and what is needed at the start |
| `/root` | The home of the administrator. Do not mix it up with `/` |

Walk around. You cannot break anything with these commands:

```console
$ pwd
/home/student
$ cd /etc
$ pwd
/etc
$ cd
$ pwd
/home/student
```

`pwd` ("print working directory") says where you are. `cd` ("change directory") goes somewhere. Without an argument, it brings you home. `cd` prints nothing when it works. **On Linux, silence means success.**

Now make something of your own, and clean up again:

```console
$ mkdir first
$ cd first
$ echo hello > note.txt
$ ls
note.txt
$ cat note.txt
hello
$ rm note.txt
$ cd ..
$ rmdir first
```

1. `mkdir` makes a directory.
2. `echo hello` prints the word. The `>` sends it into the file `note.txt` and not to the screen.
3. `ls` lists what is in the directory, and `cat` shows the content of a file.
4. `rm` removes the file. **There is no recycle bin.** What you remove is gone.
5. `..` means "one level up". `rmdir` removes an empty directory.

### Users, root and sudo

Linux was made for many people on one machine. Each has a **user account** and can change only their own files. They can read other files only if the owner or the system allows it. Services, such as a web server, have accounts too, so that a hacked web server cannot read your files.

One account is different: **root**, the administrator. The kernel says yes to nearly everything that root asks. Root can also delete the whole system with one line, and nobody asks "are you sure?".

So you work as a normal user. When one command needs more rights, you write **`sudo`** in front of it, which means "do this as root". It asks for **your** password. While you type it, Ubuntu 26.04 shows a star for each character. Older versions and Red Hat show nothing at all, not even stars. Both are normal: just type on and press Enter. (Many cloud machines, also those of Multipass, do not ask for a password at all.)

```console
$ cat /etc/shadow
cat: /etc/shadow: Permission denied
$ sudo cat /etc/shadow
root:*:20799:0:99999:7:::
...
```

The file `/etc/shadow` holds the protected passwords. A normal user may not read it, and root may. There is one line for each user, with `:` between the fields. The `*` in the second field means that root has no password here. The page [Hardening](/linux/26-hardening/) explains the rest.

Get used to this: when you see `Permission denied`, do not write `sudo` at once. First ask **why** you are not allowed. Often you are in the wrong place or are changing the wrong file.

:::caution
Two words sound the same: **root** is a user, and the **root directory** `/` is the top of the tree.
:::

```scene
title The same request, without sudo and with it
u person 0,0 "You" "a normal user"
r crown 0,1.3 "root" "with sudo"
k shield 50,0.65 "Kernel"
f file 100,0.65 "/etc/shadow" "the passwords"
k -- f
step You ask for the file with the passwords. | u>k "cat shadow" blue | hi u
step The kernel looks at your user name. The file belongs to root. | k>u "denied" red | hi k
step Now with `sudo` in front. The command runs as **root**. | r>k "cat shadow" orange | hi r
step For root, the kernel says yes to nearly everything. Also to mistakes. | f>k green ; k>r "here it is" green | hi f
```

### Programs, packages and services

- **Package:** a program with everything that belongs to it, ready to install. You do not look for a download on a website. You ask the distribution: `sudo apt install htop`. The package comes from a tested and signed source, and it gets updates together with the system.
- **Service** (or **daemon**): a program that runs in the background and waits for work. A web server is one. Nobody starts it by hand. The system does it at **boot**, which means when the computer starts.
- **Log:** the diary of the system. Services write there what they did and what went wrong. Later, you will solve most problems by reading it.

### Three messages that everybody sees

```console
$ whoam
whoam: command not found
$ cat /ect/os-release
cat: /ect/os-release: No such file or directory
$ cat /etc/shadow
cat: /etc/shadow: Permission denied
```

Your Ubuntu usually says more about the first one, because it looks for similar names:

```console
$ Whoami
Command 'Whoami' not found, did you mean:
  command 'whoami' from deb coreutils-from-gnu (0.0.0~ubuntu25)
...
Try: apt install <deb name>
```

It means the same. Do **not** install anything now. The hint shows that the command exists with a small `w`.

| Message | What it means | What to do |
| --- | --- | --- |
| `command not found` | The shell found no program with this name | Check the spelling and the large and small letters. Or it is not installed |
| `No such file or directory` for the **first** word | You wrote a `/` in it, as in `cat/etc/os-release`. Then the shell does not search. It takes the word as a path to a program | Put the missing space after the command |
| `No such file or directory` | The path is wrong | Here it is `/ect` and not `/etc`. Use the **Tab** key: it completes names, and if it does nothing, the beginning is wrong |
| `Permission denied` | It exists, but you may not do this | Who does the file belong to? Should you do this at all? |

Read messages from right to left: the end says **what** is wrong, the part before it says **with what**, and the beginning says **who** is speaking. In the second line: no such file (what), `/ect/os-release` (with what), `cat` (who). In the first line, the speaker is the shell.

```guess
? You type a long command, press Enter, and nothing appears. Only a new prompt. What happened?
- The command did not work
- The server is hanging
+ Most likely, it worked
! On Linux, silence means success. Programs speak when something went wrong, or when you asked them a question. This feels cold on the first day, and you will love it on the hundredth.
```

### Get a machine for practice

Use a machine that you may break. A virtual machine is best: if it is broken, you delete it and make a new one.

| You have | A simple way |
| --- | --- |
| **New to all of this:** Windows, macOS or Linux | **Multipass** from Canonical, the maker of Ubuntu. It makes a small Ubuntu server with one command. Follow the steps below |
| Windows, and you know PowerShell | **WSL**: `wsl --install`. Good for the commands, but it does not start like a real machine, so later pages need a full virtual machine |
| You have installed a system before | **VirtualBox** with the file of Ubuntu Server 26.04 LTS from [ubuntu.com](https://ubuntu.com/download/server) |
| An account in a cloud | A small virtual machine. It costs money while it exists, so delete it when you do not need it |

**Step by step with Multipass.** Your computer should have about 10 GB of free disk space and 8 GB of memory.

1. **Install it.** The [Multipass page](https://canonical.com/multipass) has the file for your system.
2. **Open a terminal on your own computer.** On Windows, press the Start key, type `PowerShell`, and press Enter. On a Mac, press Cmd+Space, type `Terminal`, and press Enter. On a Linux desktop, press Ctrl+Alt+T.
3. **Make the machine.** Type this line and press Enter. It downloads Ubuntu, so it takes some minutes:

   ```bash
   multipass launch 26.04 --name lab
   ```

   | Word | Meaning |
   | --- | --- |
   | `multipass launch` | Make a new machine and start it |
   | `26.04` | The Ubuntu version |
   | `--name lab` | The name that you give it |

   By default, it gets 1 CPU, 1 GB of memory and 5 GB of disk. This is enough for the first pages. For the later ones, use `multipass launch 26.04 --name lab --cpus 2 --memory 2G --disk 20G`.
4. **Go in:**

   ```bash
   multipass shell lab
   ```

   The prompt changes to `ubuntu@lab:~$`. From now on, you are **inside Linux**, and everything that you type happens there and not on your own computer. This is the place for all commands of these notes.
5. **Go out:** type `exit`. The old prompt of your computer comes back. The machine goes on running.

| Later you want to | Type this on your **own** computer |
| --- | --- |
| Go back in tomorrow | `multipass start lab`, then `multipass shell lab` |
| Switch it off | `multipass stop lab` |
| See your machines and whether they run | `multipass list` |
| **Remember a good state** (a **snapshot**), before you break something | `multipass stop lab`, then `multipass snapshot lab --name fresh` |
| Go back to this state | `multipass stop lab`, then `multipass restore lab.fresh` |
| Throw the machine away. **Everything in it is gone** | `multipass delete lab --purge` |

A snapshot is like a photo of the whole machine: the files, the settings, everything. If a lab goes wrong, you go back to the photo.

**What is different from the examples here?** With Multipass, your user is called `ubuntu` and not `student`, and your home is `/home/ubuntu`. In VirtualBox, you choose the name and the password during the installation. The names and numbers in your output will differ from ours, and that is fine.

**The files for the labs.** Some later pages have small scripts that prepare something or break it for you. Fetch them once, **inside** the Linux machine:

```bash
sudo apt update                 # load the list of available programs first
sudo apt install git
git clone https://github.com/prasaisushant/learn.git
```

`git clone` downloads a copy of a project into a new directory, here `learn`. The scripts are in `learn/labs/linux`. You do not need them for this page.

*(The Multipass commands come from its documentation. Our own tests use another kind of virtual machine.)*

**Who are you on a cloud machine?** A cloud image has no password. It has a ready user and accepts your SSH key. The name depends on the image:

| Image | User |
| --- | --- |
| Ubuntu | `ubuntu` |
| Amazon Linux, RHEL on AWS | `ec2-user` |
| Debian | `admin` or `debian` |

So the first login is `ssh -i lab.pem ubuntu@ADDRESS`. `-i` names the file with your key.

**You have a Mac with an Apple chip (M1 or later)?** It has an ARM CPU. Take the image with `arm64` (also called `aarch64`) in its name. `amd64` (also called `x86_64`) is for Intel and AMD.

**What WSL2 is, and what it is not.** WSL2 runs a real Linux kernel, built by Microsoft, in a small virtual machine. Some things are different from a server:

- there is no boot loader and no normal boot, and it stops when nobody uses it
- it has its own network behind the one of Windows
- systemd is a setting in `/etc/wsl.conf`
- your Windows disk is under `/mnt/c`. Every access there crosses from one system to the other, so many small files are very slow. Keep your projects in the Linux filesystem, for example in `~/project`.

## Worked example

**Problem:** you get the address of a server and the sentence "please have a look at it". You have never seen it. What is it? Answer with commands that only read.

1. **Who am I, and where?** `whoami` says `student`, and `hostname` says `lab`. It is the right machine, and I am a normal user, so I cannot destroy much.
2. **Which system?** `cat /etc/os-release` says Ubuntu 26.04.1 LTS. So software is installed with `apt`. It is an LTS, and it gets security updates until 2031.
3. **Which kernel and CPU?** `uname -srm` says `Linux 7.0.0-48-generic x86_64`.
4. **How large?** `nproc`: 2 CPUs. `free -h`: 2.9 GiB of memory, and 2.3 GiB are available. `df -h /`: the disk is 36% full. So nothing is short.
5. **Since when does it run?** `uptime` begins with the time and `up 16 min`. It was started 16 minutes ago. This is worth a question: did somebody restart it, or did it crash?

After five commands, you know more than the person who sent you the sentence. Write it down in this order for each new server.

## Demo lab

No files are needed. Type each command yourself, and do not copy it. Your fingers should learn it too.

1. Open a terminal in your Linux machine (with Multipass: `multipass shell lab`), and look at the prompt. Which part is your name, and which is the machine?
2. `whoami`, then `hostname`. Expected: the same two names as in the prompt.
3. `uname -r`, then `cat /etc/os-release`. Expected: a kernel version, and the name of the distribution.
4. `nproc`, `free -h` and `df -h /`. Write down the CPUs, the memory and the size of the disk.
5. `cd /`, then `ls`. Expected: `bin`, `boot`, `dev`, `etc`, `home` and more.
6. `cd /etc`, then `pwd`. Expected: `/etc`. Then `cd` and `pwd` again. Expected: your home.
7. `mkdir practice`, `cd practice`, `echo test > a.txt`, `cat a.txt`. Expected: `test`.
8. Clean up: `rm a.txt`, `cd ..`, `rmdir practice`. Expected: no output at all.
9. Type `sleep 100` and press Enter. The command only waits. Press **Ctrl+C**. Expected: the prompt is back.

## Exercises

**Recall**

1. What is the difference between memory and disk?
2. What is the kernel, and what is it not?
3. What does each part of `mia@web1:/etc$` mean?

**Apply**

4. Which command shows how full the disk is, and which shows the version of the kernel?
5. Make a directory `lab`, put the word `linux` into a file `name.txt` in it, show the file, and remove everything again.
6. In `ls -l /var`, name the command, the option and the argument.

**Troubleshoot**

7. `Cat /etc/hostname` says `Cat: command not found`. Why?
8. `cat /etc/hostnam` says `No such file or directory`. How does the Tab key help?
9. You typed a command, nothing comes back, and there is no prompt. What do you do?

**Design**

10. A small company wants to install Ubuntu 25.10 on a new web server "because it is newer than 24.04". What do you say?
11. A friend says: "I work as root all day, it is easier." Give two reasons against it.
12. Would you use the same distribution for all servers of a company? Give one reason for it and one against.

<details>
<summary>Solutions</summary>

1. Memory is fast and small, and it is empty without power. The disk is slower and large, and it keeps the data.
2. The program that controls the hardware and that all other programs must ask. It is not the shell, not the desktop and not the whole operating system.
3. The user `mia`, the machine `web1`, the current directory `/etc`, and `$` for a normal user.
4. `df -h` (or `df -h /`), and `uname -r`.
5. `mkdir lab`, `cd lab`, `echo linux > name.txt`, `cat name.txt`, `rm name.txt`, `cd ..`, `rmdir lab`.
6. `ls` is the command, `-l` the option, and `/var` the argument.
7. Large and small letters are different. The program is called `cat`.
8. Type `cat /etc/hostn` and press Tab. The shell completes the name to `/etc/hostname`, so the spelling is right.
9. Ctrl+C stops the command. It was perhaps waiting for something.
10. 25.10 is an interim version with 9 months of updates. Released in October 2025, so the updates ended in July 2026. A server should run an LTS, so 26.04, or 24.04 if a program needs it. "Newer" is not the question. "How long do we get security updates?" is.
11. A typing mistake can destroy the whole system without a question. And every program that you start, also a bad one, gets all rights.
12. For it: one tool for updates, one way to do things, less to learn. Against it: some software is supported only on another one, for example only on Red Hat. A good answer names the reason of the company.

</details>

## Break-fix scenario

Time limit: 10 minutes. There is no script. This is a note from a new colleague:

> I wanted to read the name of the system and the list of protected passwords, and to save a note. Nothing works. Is the server broken?

These are the lines that they typed:

```text
CAT /etc/os-release
cat /etc/os-relese
cat/etc/os-release
cat /etc/shadow
echo done > /etc/mynote.txt
```

For each line: type it on your practice machine, read the message, say what is wrong, and write the correct line. For one of them, the best answer is not a correct line, but a question.

<details>
<summary>Solution</summary>

The server is fine. Each line has its own small fault:

1. `CAT`: `command not found`. Commands are written with small letters: `cat /etc/os-release`.
2. `os-relese`: `No such file or directory`. An `a` is missing: `cat /etc/os-release`. The Tab key would have written it correctly.
3. `cat/etc/os-release`: `No such file or directory`. The space between command and argument is missing. The shell looked for a program at the path `cat/etc/os-release`.
4. `/etc/shadow`: `Permission denied`. `sudo cat /etc/shadow` would work, but **ask first**: why do you need the protected passwords? Usually, nobody does.
5. `/etc/mynote.txt`: `Permission denied`. `/etc` belongs to root. A note does not belong there. Write it at home: `echo done > ~/mynote.txt`.

The lesson: read the end of the message first. It told the reason every time.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which part of the computer loses its content without power?
- The disk
+ The memory
- The CPU cooler
! That is why unsaved work is gone after a power failure.

? What is the kernel?
- The window where you type
- The file with all settings
+ The program that controls the hardware and that all other programs must ask
! The shell is only a normal program that asks the kernel too.

? What is a process?
+ A program that is running
- A program on the disk
- A part of the CPU
! The program is the recipe, and the process is the cooking.

? Strictly speaking, what does the name "Linux" mean?
- Ubuntu
+ Only the kernel
- The shell
! In daily speech, people use it for the whole operating system.

? What did the GNU project give to the systems that we use today?
- The kernel
- The hardware drivers
+ Bash, basic tools, the compiler and the C library
! The kernel came from Linus Torvalds in 1991.

? You choose Ubuntu for a server that should run for four years. Which kind?
+ LTS
- Interim
- It makes no difference
! LTS has 5 years of free security updates, and interim only 9 months.

? Type the command that prints the directory in which you are.
= pwd
! "Print working directory".

? `ls -l /etc`: what is `-l`?
- The command
+ An option
- An argument
! It changes how the command works. `/etc` is the argument.

? Type the command that prints your user name.
~ whoami
~ id -un
! The same name is at the beginning of the prompt.

? A command prints nothing and the prompt comes back. What does it usually mean?
- The command failed
- The terminal is broken
+ It worked
! On Linux, silence means success. Faults are reported.
```

## Common mistakes

| Mistake | Better |
| --- | --- |
| Typing the `$` from the examples | `$` is the prompt. Type only what comes after it |
| Typing `sudo` in front of everything | Only when you know why it is needed |
| Mixing up `/`, `/root` and the user root | The top of the tree, the home of the administrator, and the administrator |
| Forgetting the space: `cd..`, `ls-l` | Command, space, option, space, argument |
| Working on the wrong machine | Read the name in the prompt before each change |
| Taking the newest version for a server | Take the LTS |
| Panic at an error message | Read the end of the line. It says what is wrong |

## In production

- Servers have no desktop, because it needs memory and brings more programs with possible holes. You work over the network with [SSH](/linux/12-ssh/).
- **Containers** share the kernel of their host. A container with "Ubuntu" inside contains the programs of Ubuntu, but not its kernel. This is why it is so small and starts so fast. [Containers from the inside](/linux/24-containers/) shows it.
- In the cloud, you choose an **image**, which is a distribution that is already installed. The usual ones are Ubuntu LTS, Amazon Linux, Debian and RHEL.
- Companies write down the end of support of each version, and plan the move to the next one a year before.

## Oral questions

Answer aloud, in two minutes each, without notes.

1. *What happens between your program and the disk when you save a file?* Strong answer: the program asks the kernel, the kernel checks the permission, finds a place and writes, and gives an answer or an error back. ([What is the kernel?](#what-is-the-kernel))
2. *Is Linux an operating system?* Strong answer: strictly it is a kernel. With GNU and other programs, it becomes an operating system, and a distribution delivers it as a tested whole. ([Linux, GNU and Ubuntu](#linux-gnu-and-ubuntu-what-is-what))
3. *Why does a crashed browser not stop the computer, but a crashed kernel does?* Strong answer: each process is separate, and the kernel ends only this one. Nobody is above the kernel. ([What is the kernel?](#what-is-the-kernel))
4. *Which Ubuntu do you install on a production server, and why?* Strong answer: the LTS, 5 years of updates against 9 months, old version numbers with backported corrections. ([Which version?](#which-version-lts-and-interim))
5. *What is the difference between terminal, shell and command?* Strong answer: the window, the program that reads the line, and the line itself. ([Shell and terminal](#shell-and-terminal))

## Cheat sheet

| Goal | Command |
| --- | --- |
| Who am I, and on which machine? | `whoami`, `hostname` |
| Kernel and type of CPU | `uname -srm` |
| Distribution and version | `cat /etc/os-release` |
| CPUs, memory, disk | `nproc`, `free -h`, `df -h /` |
| Where am I? Go somewhere, go home | `pwd`, `cd /etc`, `cd` |
| List, show a file | `ls -l`, `cat FILE` |
| Make and remove a directory | `mkdir NAME`, `rmdir NAME` |
| Remove a file (for ever) | `rm FILE` |
| One command as root | `sudo COMMAND` |
| Short help | `COMMAND --help` |
| Stop a command | Ctrl+C |
| Complete a name | Tab |

## Primary sources

- `man hier` describes the directories. `man uname`, `man sudo`
- [Ubuntu release cycle](https://ubuntu.com/about/release-cycle)
- [The Linux kernel documentation](https://docs.kernel.org/)
- [About the GNU operating system](https://www.gnu.org/gnu/about-gnu.html)
- [Multipass: getting started](https://canonical.com/multipass/docs/stable/tutorial/getting-started/)

```next
You can say what a kernel is, find your way through the tree of directories, and read the three most common error messages.
You have seen that `>` puts text into a file. But who does that, the program or somebody else? The answer explains why `sudo echo 1 > /etc/test` is refused, although `sudo` stands in front. And in Tom's home directory lies a file with the name `do-not-touch.sh`.
/linux/01-shell/ | The shell
```
