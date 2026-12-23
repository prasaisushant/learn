---
title: Linux cheat sheet
description: The most useful commands from all Linux pages, by task.
sidebar:
  label: Cheat sheet
  order: 99
---

*For Ubuntu 26.04 LTS. Each section links to the page that explains it.*

## First two minutes on a server

```bash
uptime; free -m; df -h; df -i
vmstat 1 5
systemctl --failed
sudo ss -tlnp
sudo dmesg -T | tail -20
journalctl -p err --since '1 hour ago' --no-pager | tail -30
journalctl --list-boots | tail -3
```

## [Shell](/linux/01-shell/)

| Task | Command |
| --- | --- |
| Output and errors to one file | `cmd > out.log 2>&1` |
| Show and save | `cmd 2>&1 \| tee out.log` |
| Safe script header | `set -euo pipefail` |
| Safe loop over files | `find . -name '*.log' -print0 \| xargs -0 -r ls -l` |
| What is this command? | `type -a NAME` |

### [Terminal and vim](/linux/22-terminal/)

| Task | Command |
| --- | --- |
| Search your history | Ctrl+R |
| Pause, continue in the background | Ctrl+Z, then `bg` |
| List jobs, bring one back | `jobs`, `fg %1` |
| Session that survives a lost connection | `tmux`, `tmux attach` |
| vim: save and leave, leave without saving | `:wq`, `:q!` |

### [Exit codes](/linux/01-shell/#exit-codes)

| Code | Meaning |
| --- | --- |
| 0 | Success |
| 1 to 125 | The program reports a failure. See its manual |
| 124 | `timeout` stopped it |
| 126, 127 | Found but not executable, not found |
| 130 | Ctrl+C |
| 137 | Killed by force, often for memory |
| 139 | Crash (segmentation fault) |
| 143 | Asked to stop with a normal `kill` |
| 255 | `ssh` could not connect or log in |

## [Find and process text](/linux/19-text-tools/)

| Task | Command |
| --- | --- |
| Find by name | `find DIR -name '*.log'` |
| Big files | `find DIR -xdev -type f -size +100M` |
| Search inside all files | `grep -rn 'text' DIR` |
| Settings without comments | `grep -vE '^#\|^$' FILE` |
| Replace, look first | `sed 's/old/new/g' FILE` |
| Print a column | `awk '{print $2}' FILE` |
| Count values | `sort FILE \| uniq -c \| sort -rn` |

## [Files](/linux/02-files/)

| Task | Command |
| --- | --- |
| Details, inode, links | `stat FILE` |
| Biggest directories | `sudo du -xhd1 / \| sort -h` |
| Deleted but open files | `sudo lsof +L1` |
| Changed in the last hour | `sudo find /etc -mmin -60 -type f` |

## [Users and permissions](/linux/03-permissions/)

| Task | Command |
| --- | --- |
| Every directory on a path | `namei -l PATH` |
| Test as another user | `sudo -u USER cat FILE` |
| Grant one user access | `setfacl -m u:USER:r FILE` |
| Rights to use sudo | `sudo -l` |
| Execute bit only for directories | `chmod -R u=rwX,go=rX DIR` |
| Add a group, keep the others | `sudo usermod -aG GROUP USER` |
| End an account | `sudo usermod --lock --expiredate 1 USER` |

## [Packages](/linux/04-packages/)

| Task | Command |
| --- | --- |
| Which package owns a file? | `dpkg -S PATH` |
| Which version, from where? | `apt-cache policy NAME` |
| Changed files of a package | `dpkg -V NAME` |
| Finish a broken installation | `sudo dpkg --configure -a; sudo apt-get -f install` |
| Who needs this package? | `apt-cache rdepends --installed NAME` |
| Missing library | `ldd PROGRAM`, `ldconfig -p` |

### [Red Hat: dnf and rpm](/linux/27-packages-redhat/)

| Task | Command |
| --- | --- |
| Install, remove, update | `sudo dnf install X`, `remove X`, `upgrade` |
| Which package owns a file? | `rpm -qf PATH` |
| Which package has a program? | `dnf provides '*/bin/NAME'` |
| Changed files of a package | `rpm -V NAME` |
| What changed last? | `rpm -qa --last \| head`, `dnf history` |
| Undo | `sudo dnf history undo ID` |
| Only security updates | `sudo dnf upgrade --security` |

## [Processes](/linux/05-processes/) and [signals](/linux/06-signals/)

| Task | Command |
| --- | --- |
| Tree with states | `ps -eo pid,ppid,stat,wchan:20,cmd --forest` |
| Real program of a process | `sudo readlink /proc/PID/exe` |
| Ask to stop, then force | `kill PID`, later `kill -9 PID` |
| Exit code above 128 | Signal = code minus 128 |
| Crashes | `coredumpctl list`, `coredumpctl info PID` |

## [systemd](/linux/07-systemd/) and [logs](/linux/08-logs/)

| Task | Command |
| --- | --- |
| Unit with all drop-ins | `systemctl cat NAME` |
| Change a unit | `sudo systemctl edit NAME` |
| Load changed files | `sudo systemctl daemon-reload` |
| Check a unit file | `systemd-analyze verify FILE` |
| Log entry of my own | `logger -t NAME 'text'` |
| Logs of a service | `journalctl -u NAME -n 50`, `-f` to follow |
| Previous boot | `journalctl -b -1` |
| Timers | `systemctl list-timers --all` |
| Is the clock right? | `timedatectl`, `chronyc sources` |
| Run once, later | `sudo systemd-run --on-active=30min COMMAND` |

## [Storage](/linux/09-storage/) and [boot](/linux/10-boot/)

| Task | Command |
| --- | --- |
| Disks and filesystems | `lsblk -f` |
| Check fstab before a reboot | `sudo findmnt --verify` |
| Grow a logical volume and its filesystem | `sudo lvextend -r -L +5G /dev/VG/LV` |
| Slow boot | `systemd-analyze critical-chain` |
| Emergency mode | Press Enter for a shell, then `findmnt --verify` |
| No shell at all | GRUB: `e`, add `rw init=/bin/bash`, Ctrl+X |

### [Backups with restic](/linux/25-storage-advanced/#backups-the-copy-that-saves-you)

| Task | Command |
| --- | --- |
| Back up, list | `restic backup DIR`, `restic snapshots` |
| Restore to another place | `restic restore ID --target DIR` |
| Test the repository | `restic check` |

### [RAID, snapshots and NFS](/linux/25-storage-advanced/)

| Task | Command |
| --- | --- |
| State of the RAID | `cat /proc/mdstat`. `[U_]` is a missing disk |
| Snapshot, and back again | `sudo lvcreate -s -L 5G -n snap /dev/VG/LV`, `sudo lvconvert --merge /dev/VG/snap` |
| Check ext4 without changes | `sudo e2fsck -n /dev/X`, unmounted |
| Limits of users | `sudo repquota /MOUNT` |

## [Networking](/linux/11-networking/) and [SSH](/linux/12-ssh/)

| Task | Command |
| --- | --- |
| Addresses, routes | `ip -br addr`, `ip route` |
| Which way to an address? | `ip route get ADDRESS` |
| Name as programs see it | `getent hosts NAME` |
| Listening ports | `sudo ss -tlnp` |
| Look at packets | `sudo tcpdump -ni any port 443` |
| Settings in use for a host | `ssh -G HOST` |
| Debug a login | `ssh -v HOST` |
| Check the server configuration | `sudo sshd -t`, `sudo sshd -T` |
| Local tunnel | `ssh -L 8080:127.0.0.1:80 HOST` |
| Connections by state | `ss -tan \| awk 'NR>1 {print $1}' \| sort \| uniq -c` |
| Errors of a card | `ip -s link show DEV` |

## [Firewalls](/linux/13-firewalls/)

| Task | Command |
| --- | --- |
| All rules on the system | `sudo nft list ruleset` |
| iptables with counters | `sudo iptables -L -n -v --line-numbers` |
| ufw state | `sudo ufw status verbose` |
| Allow before you enable | `sudo ufw allow OpenSSH && sudo ufw enable` |

## [Hardening and audit](/linux/26-hardening/)

| Task | Command |
| --- | --- |
| Accounts with root rights | `awk -F: '$3 == 0' /etc/passwd` |
| Set-UID programs | `sudo find / -xdev -perm -4000 -type f` |
| Who changed it? | `sudo ausearch -k KEY -i`, field `auid` |

## [SELinux and AppArmor](/linux/14-mandatory-access/)

| Task | Command |
| --- | --- |
| AppArmor state, denials | `sudo aa-status`, `sudo journalctl -k -g DENIED` |
| Reload a profile | `sudo apparmor_parser -r FILE` |
| SELinux state, denials | `sestatus`, `sudo ausearch -m AVC -ts recent` |
| Correct labels | `sudo restorecon -Rv PATH` |

## [Control groups](/linux/15-cgroups/), [performance](/linux/16-performance/), [tracing](/linux/17-tracing/)

| Task | Command |
| --- | --- |
| Was something killed for memory? | `journalctl -k -g oom` |
| Run with limits | `sudo systemd-run -p MemoryMax=200M -p CPUQuota=50% CMD` |
| Overview each second | `vmstat 1` |
| Disk latency | `iostat -xz 1` |
| Which process uses the disk? | `sudo pidstat -d 1` |
| Who waits? | `cat /proc/pressure/{cpu,io,memory}` |
| Only failed system calls | `strace -f -Z CMD` |
| Limits of a process | `cat /proc/PID/limits` |
| Which function uses the CPU? | `sudo perf record -F 99 -g -p PID -- sleep 10`, then `sudo perf report` |
| Slow or lost connections | `ss -tino`, `nstat -az TcpRetransSegs` |
| Load all kernel settings again | `sudo sysctl --system` |
| Kernel modules | `lsmod`, `modinfo NAME`, `sudo modprobe NAME` |
| Drivers from outside the kernel | `dkms status` |

## [Memory](/linux/23-memory/) and [containers](/linux/24-containers/)

| Task | Command |
| --- | --- |
| Is there enough memory? | `free -m`, column `available` |
| Real share of a process | `sudo grep '^Pss:' /proc/PID/smaps_rollup` |
| Files in memory | `df -h -t tmpfs` |
| Host tools in the network of a container | `sudo nsenter -t PID -n COMMAND` |
| Files of a container | `sudo ls /proc/PID/root/` |

## [Error messages](/linux/18-troubleshooting/)

The table on the troubleshooting page lists each common error with its first suspects.
