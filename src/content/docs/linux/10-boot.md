---
title: Boot and recovery
description: What happens from power-on to login, and how to get a server back when it stops halfway.
sidebar:
  order: 10
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, GRUB 2, dracut, systemd 259.*

## Why this matters

A server is restarted for a kernel update and never comes back. The monitoring
only says "down". On the console, the last lines say that systemd waited 90 seconds
for a disk and opened emergency mode. A line for a removed disk had been in
`/etc/fstab` for a year, and this was the first reboot since.

## Objectives

After this page you can:

- list the boot stages in order and say what each one hands to the next
- decide from the console output which stage failed
- change kernel parameters for one boot
- recover from a bad fstab entry, a lost password and a broken kernel
- explain what the initramfs is for, and rebuild it
- measure what makes a boot slow

## Prerequisites

- [Storage and mounts](/linux/09-storage/)
- [systemd services](/linux/07-systemd/)

## Mental model

Each stage knows just enough to find and start the next one.

```mermaid
flowchart TD
  A["Firmware (UEFI)<br/>finds a boot entry on the EFI partition"] --> B["Boot loader: shim and GRUB<br/>loads kernel and initramfs"]
  B --> C["Kernel<br/>sets up memory, CPUs, drivers"]
  C --> D["initramfs<br/>finds and mounts the root filesystem"]
  D --> E["systemd as PID 1<br/>starts units up to the default target"]
  E --> F["Login prompt, SSH, services"]
```

To place a fault, ask which stage printed the last line.

## In depth

### Firmware and boot loader

UEFI firmware reads boot entries from its own memory and starts a program from the
EFI System Partition, a small FAT filesystem mounted at `/boot/efi`. With Secure
Boot, the firmware checks a signature on `shim`. `shim` checks GRUB, and GRUB
checks the kernel. Older BIOS machines load the first sector of the disk instead.

`sudo efibootmgr` lists the entries. `[ -d /sys/firmware/efi ]` tells you whether the
running system was started through UEFI.

GRUB shows its menu when you press Esc, or hold Shift on BIOS machines. Ubuntu cloud
images set `GRUB_TIMEOUT=0`, so there is no time to press anything, and by default the
menu is not sent to a serial console. Set a timeout of a few seconds on servers that you
may have to repair. Its
configuration, `/boot/grub/grub.cfg`, is generated. Edit `/etc/default/grub` or a
file in `/etc/default/grub.d/`, then run `sudo update-grub`.

### Kernel parameters

`cat /proc/cmdline` shows the parameters of this boot. To change them **once**, press
`e` in the GRUB menu, edit the line that starts with `linux`, and press Ctrl+X.
Nothing is saved.

| Parameter | Effect |
| --- | --- |
| `systemd.unit=rescue.target` | Basic system, no network services, root shell |
| `systemd.unit=emergency.target` | Minimal: almost no units, root shell |
| `init=/bin/bash` | No systemd at all, only a shell. The root filesystem is read-only unless you also change `ro` to `rw` |
| `rd.break` | Stop inside the initramfs, before the real root is used (dracut) |
| `nomodeset` | Basic graphics, for a black screen |
| `console=ttyS0,115200` | Messages on the serial console, needed on many cloud machines |
| `quiet splash` | Hides messages. Remove both when you debug |

### The initramfs

The kernel must mount the root filesystem, but the driver or tools for it, such as
NVMe, LVM or disk encryption, may themselves be stored on that filesystem. The
initramfs solves this. It is a small temporary system in memory with the needed
modules and tools. It finds the real root, mounts it, and starts `/sbin/init` from
it.

Ubuntu 26.04 builds it with **dracut**. Earlier releases used initramfs-tools.

```bash
sudo lsinitrd | head                           # contents of the current image
sudo dracut --force                            # rebuild for the running kernel
sudo dracut --force --kver 7.0.0-48-generic    # rebuild for another one
```

If the image lacks a storage driver, the boot ends in a dracut shell with a message
that the root device does not exist.

### systemd takes over

systemd mounts filesystems from fstab, then works towards the default target:

```console
$ systemctl get-default
graphical.target
```

| Target | Contents |
| --- | --- |
| `emergency.target` | A shell and almost nothing else |
| `rescue.target` | Local filesystems and a shell |
| `multi-user.target` | A normal server |
| `graphical.target` | The same plus a desktop, if one is installed |

`local-fs.target` needs every fstab filesystem without `nofail`. If one fails,
systemd starts `emergency.target`.

### Measuring

```bash
systemd-analyze                   # time in firmware, loader, kernel, initrd, userspace
systemd-analyze blame             # units by start time
systemd-analyze critical-chain    # the chain that delayed the target
```

A slow unit in `blame` does not matter if nothing waited for it.
`critical-chain` shows what did delay the boot.

### Evidence from a failed boot

`journalctl -b -1` shows the previous boot, and `-p err` keeps only errors. If the
fault came before the journal was written to disk, only the console has it. Make
sure that you have console access **before** you need it.

### Change what the machine starts

`default.target` decides how far a normal boot goes. `multi-user.target` is a server without graphics,
and `graphical.target` adds a desktop:

```bash
systemctl get-default
sudo systemctl set-default multi-user.target
```

**Kernel parameters for good.** GRUB reads two variables. `GRUB_CMDLINE_LINUX_DEFAULT` is for normal
entries, and `GRUB_CMDLINE_LINUX` is for the recovery entries too. Add your parameter to one of them
and run `sudo update-grub`.

**An older kernel.** Ubuntu keeps at least one older kernel. Choose it in the GRUB menu under "Advanced
options for Ubuntu" when a new one does not start.

**Two messages and what they mean:**

- A `grub>` prompt: GRUB itself runs, but it did not find its configuration. Check that the `/boot` partition is there and that its UUID did not change.
- `VFS: Unable to mount root fs`: the kernel runs, but it cannot reach the root filesystem. The `root=` value is wrong, or the initramfs is missing or lacks the storage driver.

**A service that needs its data disk.** With `nofail`, the machine boots without the disk and stays
reachable. But then the service must not start on an empty directory. This line in its unit makes it
wait for the mount, and fail without it:

```ini
[Unit]
RequiresMountsFor=/data
```

**A lost root password.** In the GRUB menu, press `e`, add `init=/bin/bash` to the line that starts
with `linux`, and boot with Ctrl+X. You get a root shell before any login. Then make the root
filesystem writable with `mount -o remount,rw /`, run `passwd`, then `sync`, and restart with
`reboot -f`. (Not tested on 26.04 for these notes.)
Everybody who reaches the console can do this, so protect the console, set a GRUB password or encrypt
the disk.

## Worked example

**Problem:** the server is unreachable after a reboot. The console counts to 90 seconds and then shows (test machine, shortened):

```text
[ TIME ] Timed out waiting for device dev-d…111111-2222-3333-4444-555555555555.
[DEPEND] Dependency failed for data.mount - /data.
[DEPEND] Dependency failed for local-fs.target - Local File Systems.
[  OK  ] Reached target emergency.target - Emergency Mode.
You are in emergency mode. After logging in, type "journalctl -xb" to view
system logs, "systemctl reboot" to reboot, or "exit"
to continue bootup.
Press Enter for system maintenance
(or press Control-D to continue):
```

The kernel and the initramfs worked, because systemd is printing. A device in fstab
is missing.

1. Get a shell. Ubuntu locks the root account, and then pressing Enter is enough. If root has a password, the prompt asks for it.
2. Check that you can write: `findmnt -no OPTIONS /`. It was already `rw` in this test. If you see `ro`, run `mount -o remount,rw /`.
3. Find the line:

   ```console
   root@lab:~# findmnt --verify
   /data
      [E] unreachable on boot required source: UUID=11111111-2222-3333-4444-555555555555
   ```

4. Compare with `lsblk -f`. Correct the UUID, or remove the line. If the server can live without that disk, add `nofail`.
5. Check again **before** you reboot: `systemctl daemon-reload`, `findmnt --verify`, `mount -a`.
6. `systemctl reboot`.

### When you get no shell that way

Some systems refuse with "Cannot open access to console, the root account is locked",
and a lost password can also keep you out. Then use GRUB:

1. Restart and open the GRUB menu. Press `e` on the first entry.
2. On the line that starts with `linux`, add `rw init=/bin/bash` at the end. Press Ctrl+X.
3. You now have a root shell without systemd:

   ```console
   root@localhost:/# ps -e | head -2
       PID TTY          TIME CMD
         1 ttyS0    00:00:12 bash
   ```

4. Edit `/etc/fstab`, or set a password with `passwd USER`.
5. Write everything to disk and restart: `sync`, then `echo b > /proc/sysrq-trigger`. `systemctl reboot` cannot work here, because there is no systemd.

Anyone who can reach the console can do this. Protect it with a GRUB password and
disk encryption where that matters.

A cloud machine may have no useful console. Then stop it, attach its disk to a
healthy machine, fix the file there, and move the disk back.

## Demo lab

Take a snapshot of the VM first, and open its **console**, not SSH. Files are in
[`labs/linux/10-boot`](https://github.com/prasaisushant/learn/tree/main/labs/linux/10-boot).

1. `sudo ./setup.sh`. It shows the GRUB menu for 15 seconds at each boot, on the screen and on the serial console.
2. Run `cat /proc/cmdline`, `systemctl get-default` and `systemd-analyze`. Write the values down.
3. Look inside the initramfs: `sudo lsinitrd | grep '\.ko' | head`. Expected: kernel modules.
4. Reboot, press `e`, and add `rw init=/bin/bash` to the `linux` line. Run `ps -e | head`. Expected: Bash is PID 1. Restart with `echo b > /proc/sysrq-trigger`.
5. Continue with the break-fix scenario. At the end, `sudo ./teardown.sh` restores everything.

## Exercises

**Recall**

1. List the boot stages in order.
2. What problem does the initramfs solve?
3. What is the difference between rescue and emergency?

**Apply**

4. Make the machine start without graphics, permanently.
5. Add a kernel parameter permanently.
6. Show errors from the boot before this one.

**Troubleshoot**

7. The console stops at a `grub>` prompt. Which stage failed, and what do you check?
8. "Kernel panic: VFS: Unable to mount root fs". What are the usual causes?
9. The new kernel does not start. How do you get back?

**Design**

10. How do you make sure that a fleet of servers really survives a reboot?
11. A server needs a data disk to be useful. Should its fstab line have `nofail`?
12. What recovery access should exist before a server goes into production?

<details>
<summary>Solutions</summary>

1. Firmware, boot loader, kernel, initramfs, systemd, services.
2. It holds the drivers and tools needed to reach the real root filesystem.
3. Rescue mounts local filesystems and starts basic services. Emergency starts a shell and almost nothing else, and the root filesystem may be read-only.
4. `sudo systemctl set-default multi-user.target`
5. Add it to `GRUB_CMDLINE_LINUX_DEFAULT`, or `GRUB_CMDLINE_LINUX` for recovery entries too, then run `sudo update-grub`.
6. `journalctl -b -1 -p err`
7. GRUB started but found no configuration or no partition with it. Check that `/boot` exists and that the disk or its UUID did not change.
8. A wrong `root=` value, or an initramfs that is missing or lacks the storage driver.
9. Choose the older kernel under "Advanced options" in GRUB, then rebuild the new initramfs or remove the new package.
10. Reboot regularly in a planned way, in small batches, with checks after each. A reboot that is never tested is a risk that grows.
11. Usually yes, with a service that requires the mount (`RequiresMountsFor=`). The machine stays reachable, and the application does not start without its data.
12. A working serial or virtual console, a tested root or break-glass login, a rescue image, and documentation that does not live on that server.

</details>

## Break-fix scenario

Time limit: 20 minutes. **Snapshot first.** Run `sudo ./setup.sh` and
`sudo ./break.sh`, then reboot.

**What the user reports:** "After last night's reboot, the server doesn't answer to
ping or SSH."

Use only the console.

<details>
<summary>Solution</summary>

The console shows a timeout for a UUID that begins with 11111111, and then
emergency mode. Use the worked example: press Enter for a root shell, make sure
that the root filesystem is writable, and remove the `/data` line from `/etc/fstab`, or add
`nofail` to it. Check with `findmnt --verify` and reboot.

`sudo ./teardown.sh` restores the original file.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Where does UEFI firmware find the boot loader?
- In the first sector of the disk
+ On the EFI System Partition
- In `/usr/bin`
! It is a small FAT partition, mounted at `/boot/efi`. The first sector is the BIOS way.

? Type the Ubuntu command that generates `grub.cfg` again.
= update-grub
! Never edit `grub.cfg` directly. The next run overwrites it.

? Which tool builds the initramfs on Ubuntu 26.04? Type its name.
~ dracut
! Earlier releases used initramfs-tools.

? How do you change a kernel parameter for one boot only?
- Edit `/etc/default/grub`
+ Press `e` in the GRUB menu and edit the `linux` line
- Edit `/proc/cmdline`
! Ctrl+X starts it. Nothing is saved.

? Which target does a normal server without a desktop use?
- `rescue.target`
+ `multi-user.target`
- `emergency.target`
! `graphical.target` is the same plus a desktop.

? An fstab device is missing. Which target fails and stops the boot?
- `network.target`
+ `local-fs.target`
- `timers.target`
! It needs each filesystem that has no `nofail`.

? What does the kernel parameter `init=/bin/bash` do?
- Opens a shell after the login
+ Starts Bash as PID 1, without systemd
- Changes the shell of root
! You can repair a system this way when no login works.

? Which command shows the chain of units that delayed the boot?
- `systemd-analyze blame`
+ `systemd-analyze critical-chain`
- `systemctl --failed`
! A slow unit in `blame` does not matter if nothing waited for it.

? Type the file that shows the parameters of the running kernel.
= /proc/cmdline
! `cat /proc/cmdline`

? The initramfs lacks the driver for the disk. Why can the kernel not load it from `/lib/modules`?
- Drivers cannot be loaded after the start
+ `/lib/modules` is on the disk that it cannot read yet
- `/lib/modules` is encrypted
! Solving this problem is the purpose of the initramfs.
```

## Common mistakes

- **Editing `grub.cfg` directly.** The next update overwrites it.
- **Working on a read-only root** and wondering why nothing saves. Check with `findmnt -no OPTIONS /`.
- **Removing old kernels too early.** Keep one that you know works.
- **Finding out during an outage that the console password is unknown.**

## In production

- **Containers:** they share the host's kernel and skip all of these stages, which is why they start in milliseconds.
- **Kubernetes:** reboot a node in order: `kubectl drain`, reboot, wait for `Ready`, `kubectl uncordon`.
- **Cloud:** read the serial console output first (`aws ec2 get-console-output`, or the equivalent). Replacing a broken machine is often faster than repairing it.

## Oral questions

1. *What happens between power-on and the login prompt?* Strong answer: every stage, what it loads, and how it hands over.
2. *A server did not come back after a reboot. What do you do?* Strong answer: console, last stage reached, previous boot's log, smallest fix, verification before the reboot.
3. *Explain the initramfs to a junior colleague.* Strong answer: the chicken-and-egg problem, contents, switch to the real root.
4. *How do you reset a lost root password?* Strong answer: GRUB edit, writable root, `passwd`, SELinux relabel where it is used, and how to prevent abuse.
5. *How do you make boots faster?* Strong answer: measure with `critical-chain`, cut dependencies, and first ask whether it matters.

## Cheat sheet

| Task | Command |
| --- | --- |
| Parameters of this boot | `cat /proc/cmdline` |
| Default target | `systemctl get-default`, `set-default` |
| Previous boot's errors | `journalctl -b -1 -p err` |
| Rebuild GRUB configuration | `sudo update-grub` |
| Rebuild the initramfs | `sudo dracut --force` |
| Look inside it | `sudo lsinitrd` |
| Check fstab | `sudo findmnt --verify` |
| Boot analysis | `systemd-analyze critical-chain` |

## Primary sources

- [`bootup(7)`](https://www.freedesktop.org/software/systemd/man/latest/bootup.html): the order of targets
- [`kernel-command-line(7)`](https://www.freedesktop.org/software/systemd/man/latest/kernel-command-line.html), and the [kernel's parameter list](https://docs.kernel.org/admin-guide/kernel-parameters.html)
- [`dracut(8)` and `dracut.cmdline(7)`](https://dracut-ng.github.io/dracut-ng/)
- [GNU GRUB manual](https://www.gnu.org/software/grub/manual/grub/grub.html)
- [Ubuntu 26.04 release notes](https://documentation.ubuntu.com/release-notes/26.04/): dracut as the default
