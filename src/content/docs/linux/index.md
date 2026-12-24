---
title: Linux
description: How Linux runs programs, manages services, stores files, controls access and starts up.
sidebar:
  label: Overview
  order: 0
---

Somewhere, a computer without a screen is working for you right now. It sends you this page. It almost certainly runs Linux.

What happens inside it? These notes answer the question from the very beginning. You need no knowledge. At the end, you can build, protect and repair such a computer, also at 3 o'clock in the morning.

```story
Your friend Mira has a small café, the Blue Cup. In the back room stands a grey server with the name "beans". Tom, who looked after it, has moved away.
He has left only a yellow note: "Never switch it off. And do not worry about 3:14."
Now beans is yours. Every page solves one of its problems. And bit by bit, you find out what happens at 3:14.
```

Containers, Kubernetes nodes and most cloud servers run on the Linux kernel.
Many faults in those systems turn out to be ordinary Linux faults: a process
that ignores a signal, a full disk, a wrong permission or a service that starts
too early.

## Your route

Open a stage and look at the questions. If one of them makes you curious, you are in the right place. When you finish a page, press **Mark this page as done** at its end. Your ticks then appear here. They stay in your own browser and are sent to nobody.

```route
stage terminal | Command line basics | You need no knowledge at all. The first words, the first commands
page /linux/28-what-is-linux/ | What is Linux? | What does a computer do that nobody looks at?
page /linux/01-shell/ | The shell | How can one empty word delete a whole disk?
page /linux/22-terminal/ | Terminal, editors and jobs | The connection breaks during an update. What now?
page /linux/19-text-tools/ | find, grep and text tools | How do you find one line among 400,000?
stage folder | Files, users and packages | What lies on the disk, who may use it, and how new things get there
page /linux/02-files/ | Files and links | You delete 40 GB, and nothing becomes free. Why?
page /linux/03-permissions/ | Users and permissions | Why is 777 never the answer?
page /linux/04-packages/ | Packages on Ubuntu | How do you install 214 updates without fear?
page /linux/27-packages-redhat/ | Packages on Red Hat | Can you undo an installation?
stage run | Processes, services and logs | What runs, who starts it, and who writes it down
page /linux/05-processes/ | Processes | The load is 9, and the CPU sleeps. How?
page /linux/06-signals/ | Signals | What does `kill` really send?
page /linux/07-systemd/ | systemd | Why did the shop not come back after the storm?
page /linux/08-logs/ | Logs and scheduled jobs | Who wakes the server at 3:14?
stage disk | Storage and boot | Disks, and the way from the button to the login
page /linux/09-storage/ | Storage | On which disk do the backups really lie?
page /linux/25-storage-advanced/ | Advanced storage | How can the sum of two disks replace a dead one?
page /linux/10-boot/ | Boot and recovery | It does not start any more. How do you still get in?
stage cable | Networking and remote access | The way to the outside, and back in from far away
page /linux/11-networking/ | Networking | The shop runs. Why can nobody reach it?
page /linux/12-ssh/ | SSH | How do two strangers agree on a secret in public?
stage lock | Security and hardening | Closed doors, and somebody who rattles at them
page /linux/13-firewalls/ | Firewalls | How do you avoid locking yourself out?
page /linux/14-mandatory-access/ | SELinux and AppArmor | Who can say no to root?
page /linux/26-hardening/ | Hardening and audit | 11,000 attempts in one night. Does one of them fit?
stage chip | Internals, memory and containers | Look inside
page /linux/21-how-linux-works/ | How Linux fits together | What really happens when you press Enter?
page /linux/23-memory/ | Memory | Why is free memory wasted memory?
page /linux/15-cgroups/ | Control groups and memory | Why did the kernel kill the innocent one?
page /linux/24-containers/ | Containers from the inside | Can you build a container without Docker?
stage chart | Performance and troubleshooting | Measure, listen, and find every fault
page /linux/16-performance/ | Performance | CPU at 3%, and everything is slow. Who is waiting?
page /linux/17-tracing/ | Tracing and kernel tuning | How do you hear what a program does not say?
page /linux/18-troubleshooting/ | Troubleshooting method | 3:20 in the morning, the phone rings. What do you do first?
stage book | To look things up | When you know what you are looking for | extra
page /linux/99-cheat-sheet/ | Linux cheat sheet | The most useful commands of all pages
stage star | Interview preparation | Show what you know | extra
page /linux/95-interview-questions/ | Interview questions | The load is 50 and the CPU sleeps. What do you say?
page /linux/96-interview-tasks/ | Interview tasks | "The service does not start. Please repair it."
```

## How to use these notes

The pages go from beginner to expert. Read them in order if you are new, or open the
one you need. Each page has explanations, a worked example, a lab, exercises, a broken
system to repair, and a quiz. Solutions are hidden until you open them.

**If you are new to Linux, begin with [What is Linux?](/linux/28-what-is-linux/).** You need nothing before it. It explains the first words and helps you to [get a machine for practice](/linux/28-what-is-linux/#get-a-machine-for-practice): a small Ubuntu computer inside your own one, which you may break.

From the second page on, many labs have small scripts. The same section shows how to fetch them, and how to take a **snapshot**, a photo of the whole machine to which you can go back. Never run a script with the name `break.sh` on a machine that matters. It breaks something on purpose.

## How to read the examples

Many examples show a command together with its output:

```console
$ echo hello
hello
```

- `$` at the start stands for your prompt, such as `you@server:~$`. **Do not type it.** Type only `echo hello`.
- The lines without `$` are the output. Do not type them either.
- A line that starts with `#` inside a code block is a comment. The shell ignores it.

If you paste the `$` too, you see `$: command not found`. Blocks without a `$` contain only commands
or the content of a file, so you can copy them whole.

## Topics

### Command line basics

| Page | What it covers |
| --- | --- |
| [What is Linux?](/linux/28-what-is-linux/) | Start here: computer, operating system, kernel, distributions, terminal, first commands |
| [The shell](/linux/01-shell/) | Redirection, pipes, quoting, safe scripts |
| [Terminal, editors and jobs](/linux/22-terminal/) | Help pages, history, vim, nano, background jobs, tmux |
| [find, grep and text tools](/linux/19-text-tools/) | find, grep, sed, awk, sort, xargs, tar, rsync, jq |

### Files, users and packages

| Page | What it covers |
| --- | --- |
| [Files and links](/linux/02-files/) | Inodes, links, finding files, disk use |
| [Users and permissions](/linux/03-permissions/) | Accounts, chmod, umask, ACLs, capabilities, sudo |
| [Packages on Ubuntu](/linux/04-packages/) | apt, repositories, libraries, repair |
| [Packages on Red Hat](/linux/27-packages-redhat/) | rpm, dnf, yum, repositories, security updates, undo |

### Processes, services and logs

| Page | What it covers |
| --- | --- |
| [Processes](/linux/05-processes/) | fork and exec, states, load average, top, zombies, crashes |
| [Signals](/linux/06-signals/) | Handlers, clean shutdown, exit codes |
| [systemd](/linux/07-systemd/) | Units, templates, dependencies, restarts, sandboxing |
| [Logs and scheduled jobs](/linux/08-logs/) | journald, own log entries, rotation, timers, cron, time |

### Storage and boot

| Page | What it covers |
| --- | --- |
| [Storage](/linux/09-storage/) | Partitions, filesystems, fstab, LVM |
| [Advanced storage](/linux/25-storage-advanced/) | RAID, snapshots, encryption, repair, quotas, NFS |
| [Boot and recovery](/linux/10-boot/) | Firmware, GRUB, initramfs, targets, repair from a rescue system |

### Networking and remote access

| Page | What it covers |
| --- | --- |
| [Networking](/linux/11-networking/) | Addresses, routes, DNS, TCP states, bridges, VLANs, IPv6, certificates |
| [SSH](/linux/12-ssh/) | The protocol, keys, configuration files, tunnels, hardening |

### Security and hardening

| Page | What it covers |
| --- | --- |
| [Firewalls](/linux/13-firewalls/) | iptables, nftables, ufw, NAT, packet tracing |
| [SELinux and AppArmor](/linux/14-mandatory-access/) | Labels, profiles, denials, policy fixes |
| [Hardening and audit](/linux/26-hardening/) | Passwords, PAM, ways to root, audit rules, incidents |

### Internals, memory and containers

| Page | What it covers |
| --- | --- |
| [How Linux fits together](/linux/21-how-linux-works/) | System calls, libraries, devices, pipes, `/proc` and `/sys` |
| [Memory](/linux/23-memory/) | Virtual memory, page cache, swap, huge pages, NUMA |
| [Control groups and memory](/linux/15-cgroups/) | Limits, the OOM killer, memory accounting |
| [Containers from the inside](/linux/24-containers/) | Namespaces, overlay, debugging from the host, virtual machines with KVM |

### Performance and troubleshooting

| Page | What it covers |
| --- | --- |
| [Performance](/linux/16-performance/) | CPU, disk, memory and network bottlenecks |
| [Tracing and kernel tuning](/linux/17-tracing/) | strace, bpftrace, limits, sysctl, kernel modules |
| [Troubleshooting method](/linux/18-troubleshooting/) | A repeatable method and a final lab |

### To look things up

The [Linux cheat sheet](/linux/99-cheat-sheet/) collects the most useful commands from all pages.

### Interview preparation

| Page | What it covers |
| --- | --- |
| [Interview questions](/linux/95-interview-questions/) | Questions from basic to advanced, each with a short answer and the details |
| [Interview tasks](/linux/96-interview-tasks/) | Things to repair and to build, each with a check and a full solution |

## A first look at an unhealthy server

New here? Skip this part. The pages explain every command in it.

These read-only commands give a quick picture before you change anything:

```bash
uptime                      # load average over 1, 5 and 15 minutes
systemctl --failed          # units that have failed
journalctl -b -p err        # errors logged since the last boot
df -h                       # free space on each filesystem
df -i                       # free inodes on each filesystem
free -h                     # memory and swap
ss -tulpn                   # listening TCP and UDP sockets
```
