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

## Topics

| Topic | What it covers | Key tools |
| --- | --- | --- |
| Processes | Creation, states, zombies, load average | `ps`, `top`, `pstree`, `/proc` |
| Signals | Delivery, default actions, clean shutdown | `kill`, `trap`, `strace` |
| systemd | Units, dependencies, restarts, timers | `systemctl`, `systemd-analyze` |
| Logs | The journal, filtering, retention | `journalctl`, `logrotate` |
| Filesystems | Inodes, links, mounts, disk usage | `df`, `du`, `lsof`, `findmnt` |
| Permissions | Modes, umask, special bits, ACLs, capabilities | `chmod`, `getfacl`, `namei` |
| Boot | Firmware, boot loader, initramfs, targets, recovery | `journalctl -b`, `lsinitrd` |
| Resource control | cgroups, limits, the out-of-memory killer | `systemd-cgtop`, `systemd-run` |
| Performance | CPU, memory, disk and network bottlenecks | `vmstat`, `iostat`, `ss`, `perf` |

## A first look at an unhealthy server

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
