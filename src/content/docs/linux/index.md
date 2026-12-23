---
title: Linux
description: How Linux runs programs, manages services, stores files, controls access and starts up.
sidebar:
  label: Overview
  order: 0
---

Containers, Kubernetes nodes and most cloud servers run on the Linux kernel.
Many faults in those systems turn out to be ordinary Linux faults: a process
that ignores a signal, a full disk, a wrong permission or a service that starts
too early.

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

### Basics

| Page | What it covers |
| --- | --- |
| [What is Linux?](/linux/28-what-is-linux/) | Start here: computer, operating system, kernel, distributions, terminal, first commands |
| [The shell](/linux/01-shell/) | Redirection, pipes, quoting, safe scripts |
| [Terminal, editors and jobs](/linux/22-terminal/) | Help pages, history, vim, nano, background jobs, tmux |
| [find, grep and text tools](/linux/19-text-tools/) | find, grep, sed, awk, sort, xargs, tar, rsync, jq |
| [Files and links](/linux/02-files/) | Inodes, links, finding files, disk use |
| [Users and permissions](/linux/03-permissions/) | Accounts, chmod, umask, ACLs, capabilities, sudo |
| [Packages on Ubuntu](/linux/04-packages/) | apt, repositories, libraries, repair |
| [Packages on Red Hat](/linux/27-packages-redhat/) | rpm, dnf, yum, repositories, security updates, undo |

### Core

| Page | What it covers |
| --- | --- |
| [Processes](/linux/05-processes/) | fork and exec, states, load average, top, zombies, crashes |
| [Signals](/linux/06-signals/) | Handlers, clean shutdown, exit codes |
| [systemd](/linux/07-systemd/) | Units, templates, dependencies, restarts, sandboxing |
| [Logs and scheduled jobs](/linux/08-logs/) | journald, own log entries, rotation, timers, cron, time |

### System

| Page | What it covers |
| --- | --- |
| [Storage](/linux/09-storage/) | Partitions, filesystems, fstab, LVM |
| [Advanced storage](/linux/25-storage-advanced/) | RAID, snapshots, encryption, repair, quotas, NFS |
| [Boot and recovery](/linux/10-boot/) | Firmware, GRUB, initramfs, targets, repair from a rescue system |
| [Networking](/linux/11-networking/) | Addresses, routes, DNS, TCP states, bridges, VLANs, IPv6, certificates |
| [SSH](/linux/12-ssh/) | The protocol, keys, configuration files, tunnels, hardening |

### Security

| Page | What it covers |
| --- | --- |
| [Firewalls](/linux/13-firewalls/) | iptables, nftables, ufw, NAT, packet tracing |
| [SELinux and AppArmor](/linux/14-mandatory-access/) | Labels, profiles, denials, policy fixes |
| [Hardening and audit](/linux/26-hardening/) | Passwords, PAM, ways to root, audit rules, incidents |

### Advanced

| Page | What it covers |
| --- | --- |
| [How Linux fits together](/linux/21-how-linux-works/) | System calls, libraries, devices, pipes, `/proc` and `/sys` |
| [Memory](/linux/23-memory/) | Virtual memory, page cache, swap, huge pages, NUMA |
| [Control groups and memory](/linux/15-cgroups/) | Limits, the OOM killer, memory accounting |
| [Containers from the inside](/linux/24-containers/) | Namespaces, overlay, debugging from the host, virtual machines with KVM |
| [Performance](/linux/16-performance/) | CPU, disk, memory and network bottlenecks |
| [Tracing and kernel tuning](/linux/17-tracing/) | strace, bpftrace, limits, sysctl, kernel modules |
| [Troubleshooting method](/linux/18-troubleshooting/) | A repeatable method and a final lab |

The [Linux cheat sheet](/linux/99-cheat-sheet/) collects the most useful commands from all pages.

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
