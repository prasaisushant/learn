---
title: Boot and recovery
description: What happens from power-on to login, and how to get a server back when it stops halfway.
sidebar:
  order: 10
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, GRUB 2, dracut, systemd 259.*

```story
40 minutes until the café opens. The screen says: `You are in emergency mode.`
No website, no cash desk, no SSH. Only black and a blinking line. Your heart is beating up to your neck.
Then you read, slowly, from the top. The last line before the stop: `Timed out waiting for device /dev/disk/by-uuid/...` Waiting for a disk. Yesterday, you wrote the line for the backup disk in `/etc/fstab` new. **Without** `nofail`, because this time you wanted to be warned if it is missing. Well, now you are.
```

```guess
? One line in `/etc/fstab` names a disk that no longer exists. What does the server do at the next start?
- It ignores the line
+ It stops, and nobody can reach it over the network
- It deletes the line
! A missing backup disk stops the whole machine, if the line does not say `nofail`. Linux prefers no server to a server without its data. The mistake is made today. You notice it at the next restart, maybe in one year.
```

## The basics first

How does a computer start, when the operating system lies on the disk, and you need an operating system to read a disk? It climbs a ladder. Each step knows only how to find the next one:

```scene
title Five steps from the button to the prompt
f chip 0,0 "1 Firmware" "finds a disk"
g list 50,0 "2 GRUB" "finds the kernel"
k shield 100,0 "3 Kernel" "finds hardware"
i tool 25,1.4 "4 initramfs" "finds the disk"
s gear 78,1.4 "5 systemd" "starts services"
step You press the button. The **firmware**, a small program on the mainboard, looks for a disk to start from. | | hi f
step It starts **GRUB**. GRUB shows the menu and loads the kernel into memory. | f>g "start" blue | hi g
step The **kernel** wakes up and looks around: which CPU, how much memory, which devices? | g>k "start" blue | hi k
step It needs drivers for the disk, and they lie **on** the disk. So it brings a small toolbox along: the **initramfs**. | k>i "open the box" orange | hi i
step Now the real disk is there. **systemd** takes over and starts everything else. Here you are at home again. | i>s "take over" green | hi s
```

This ladder is also your best tool for a fault. **Which step spoke last?** The next one is the problem.

```boxes
title The last words on the screen, and what they tell you
row
seg No bootable device | firmware found no disk | red
seg grub> | GRUB lost its settings | orange
seg Unable to mount root fs | the toolbox is wrong | orange
seg emergency mode | systemd misses something | blue
```

:::tip[First visit?]
Read [One boot, in its own log](#one-boot-in-its-own-log) and the [worked example](#worked-example) with a cup of tea. You do not want to read them for the first time at three in the morning.
:::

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

### Booting in plain words

You know the ladder. Its reason is a circle: the kernel is a file on a disk, but to read a file you need a driver, and the driver is in the kernel. So each step can do only a little more than the one before. This table says **what** each one can do:

| Step | Who | What it can do | What it looks for |
| --- | --- | --- | --- |
| 1 | **Firmware** (UEFI or BIOS), in a chip on the board | Test the memory, read very simple filesystems | A boot loader |
| 2 | **Boot loader** (GRUB) | Show a menu, read ext4 | A kernel and an initramfs |
| 3 | **Kernel** | Everything, but it does not know your disks yet | The first program in the initramfs |
| 4 | **initramfs**, a tiny Linux in memory | Load drivers, open LVM and encrypted disks | The real root filesystem |
| 5 | **systemd** | Start all services in the correct order | Its default target |

Think of the initramfs as the toolbox that you carry in your hand. The big toolbox is in the locked garage, and you need a tool to open the garage.

**Use this ladder to find a fault.** Which step wrote the last line on the screen?

| Last thing you see | Step | Where to look |
| --- | --- | --- |
| Nothing, or "No bootable device" | 1 | Boot order, disk, EFI partition |
| `grub>` or `grub rescue>` | 2 | `/boot`, `grub.cfg` |
| `Loading initial ramdisk ...`, then nothing | 3 | Kernel, graphics, console settings |
| `VFS: Unable to mount root fs` or a `dracut` shell | 4 | `root=`, initramfs, storage driver |
| `Timed out waiting for device`, emergency mode | 5 | `/etc/fstab` |
| Login works, but a service is missing | 5 | `systemctl --failed` |

### One boot, in its own log

You can see the steps in the journal. The number is the time in seconds since the kernel started. The test machine is slow, a normal server is 5 to 10 times faster:

```console
$ journalctl -b -o short-monotonic | grep -E "Linux version|Running in initrd|Mounted sysroot|Switching root|Reached target"
[   15.439618] localhost kernel: Linux version 7.0.0-48-generic ...
[   15.800008] localhost systemd[1]: Running in initrd.
[   36.522589] localhost systemd[1]: Reached target initrd-root-device.target - Initrd Root Device.
[   42.960727] localhost systemd[1]: Mounted sysroot.mount - /sysroot.
[   47.482784] localhost systemd[1]: Switching root.
[   76.757754] lab systemd[1]: Reached target cryptsetup.target - Local Encrypted Volumes.
[   93.477834] lab systemd[1]: Reached target local-fs.target - Local File Systems.
...
```

(The names `initrd` and `initramfs` mean the same thing here. `initrd` is the older name, and many files and messages still use it.)

1. `Linux version`: the kernel runs. (It has its first message at 15 seconds only because the journal was started then.)
2. `Running in initrd`: systemd runs for the first time, **inside the initramfs**.
3. `initrd-root-device.target`: the disk with the root filesystem has appeared.
4. `Mounted sysroot.mount`: the real root is now mounted at `/sysroot`.
5. `Switching root`: `/sysroot` becomes `/`, and systemd starts again, now from the real disk. The name of the host changes from `localhost` to `lab`, because only now `/etc/hostname` can be read.
6. `local-fs.target`: everything from `/etc/fstab` is mounted.


### Firmware and boot loader

```scene
title Secure Boot: everybody checks the seal of the next one
f chip 0,0.6 "Firmware" "knows Microsoft"
s shield 34,0.6 "shim" "signed"
g list 67,0.6 "GRUB" "signed"
k lock 100,0.6 "Kernel" "signed"
f>s "ok?" green
s>g
g>k
```

There are two kinds of firmware:

| | BIOS (old) | UEFI (current) |
| --- | --- | --- |
| How it finds the boot loader | Runs the first 512 bytes of the disk | Reads a list in its own memory, and starts a **file** |
| Where the boot loader is | In special places outside of any filesystem | In the **EFI System Partition**, a small FAT filesystem, mounted at `/boot/efi` |
| Secure Boot | No | Yes |

`[ -d /sys/firmware/efi ] && echo UEFI || echo BIOS` tells you which one started the running system.

On a UEFI machine with Ubuntu, these files are important:

```console
$ sudo ls -1 /boot/efi/EFI/ubuntu
BOOTX64.CSV
grub.cfg
grubx64.efi
mmx64.efi
shimx64.efi
```

`shimx64.efi` is started first, and it starts `grubx64.efi`. The small `grub.cfg` here only says where the real one is.

**Secure Boot** is a chain of signatures, so that nobody can put a wrong program into the start. The firmware checks `shim`, which Microsoft has signed. `shim` checks GRUB, and GRUB
checks the kernel. The kernel then also refuses modules without a correct signature. This is why a driver that was built on your machine sometimes does not load: `Key was rejected by service`.
`mokutil --sb-state` shows whether Secure Boot is on.

What can you do about a rejected driver?

1. **Take a signed one.** The drivers from Ubuntu's own packages are signed. This is the best answer when such a package exists.
2. **Sign it with your own key, and tell `shim` about the key.** This key is called **MOK** (Machine Owner Key). On Ubuntu, DKMS, the tool that builds extra drivers, creates a key and signs with it. You register the key once: `sudo mokutil --import /var/lib/shim-signed/mok/MOK.der`. It asks for a new password that you need only one time. Restart. A blue screen, "MOK management", appears **before** the system starts. Choose "Enroll MOK" and type that password. You need the console for this. The blue screen belongs to `shim` (its helper is called MokManager), not to the firmware. The key goes into a list that `shim` keeps, and `shim` and the kernel accept what is signed with it. The keys of the firmware itself stay as they were.
3. **Switch Secure Boot off** in the settings of the firmware. It works, but you lose the protection.

(Our test machine has no UEFI, so the registration follows the manual. The building and signing itself is shown on the [tracing page](/linux/17-tracing/#kernel-modules).)

`sudo efibootmgr` lists the entries in the memory of the firmware, and can change them:

| Command | What it does |
| --- | --- |
| `sudo efibootmgr -v` | Shows every entry with its number, for example `Boot0001`, the file that it starts, and the order (`BootOrder`) |
| `sudo efibootmgr -o 0001,0000` | Sets the order: first 0001, then 0000 |
| `sudo efibootmgr -n 0000` | Only for the **n**ext start, for example a USB stick |
| `sudo efibootmgr -c -d /dev/sda -p 1 -L "Ubuntu" -l '\EFI\ubuntu\shimx64.efi'` | **C**reates an entry: disk, number of the EFI partition, name, and the file with `\` as separator |
| `sudo efibootmgr -b 0003 -B` | Deletes (`-B`) the entry with the number 0003 (`-b`) |

You need this when the firmware has forgotten an entry, or after you moved a disk into another machine. On a BIOS machine, such as our test machine, it says `EFI variables are not supported on this system.`

**GRUB** shows a menu, loads the kernel and the initramfs into memory, and starts the kernel. This is one entry from its configuration, shortened:

```text
menuentry 'Ubuntu' ... {
	insmod part_gpt
	insmod ext2
	search --no-floppy --fs-uuid --set=root 2da8deec-49b6-4c76-8dfe-36d8dbc10d04
	linux	/vmlinuz-7.0.0-48-generic root=UUID=d49dc942-4b60-458f-8636-2d5210309304 ro  console=tty1 console=ttyS0
	initrd	/initrd.img-7.0.0-48-generic
}
```

| Line | Meaning |
| --- | --- |
| `insmod` | Load a part of GRUB that can read GPT disks and ext filesystems |
| `search --fs-uuid --set=root` | Find the filesystem with this UUID. Here it is `/boot`, not `/` |
| `linux` | The kernel file, and after it the **kernel parameters** |
| `root=UUID=` | Tells the initramfs which filesystem is the real `/` |
| `initrd` | The initramfs file |

If one of the two UUIDs is wrong, the boot stops at step 2 or step 4.

**Change the configuration.** `/boot/grub/grub.cfg` is generated, so your changes there would be lost. Edit `/etc/default/grub` or a
file in `/etc/default/grub.d/`, then run `sudo update-grub`.

| Setting | Meaning |
| --- | --- |
| `GRUB_DEFAULT=0` | Which entry starts by itself. 0 is the first one |
| `GRUB_TIMEOUT=5` | How many seconds the menu waits |
| `GRUB_TIMEOUT_STYLE=menu` | `hidden` shows no menu |
| `GRUB_CMDLINE_LINUX_DEFAULT` | Kernel parameters for the normal entries |
| `GRUB_CMDLINE_LINUX` | Kernel parameters for all entries, also recovery |
| `GRUB_TERMINAL="console serial"` | Show the menu on the **serial console** too. This is a simple line for text that leads out of the machine. A cloud provider or a virtual machine program can show it to you, also without a screen and without network |

Files in `grub.d` are read after `/etc/default/grub` and win. On a cloud image, `50-cloudimg-settings.cfg` sets `GRUB_TIMEOUT=0`. If your change in `/etc/default/grub` does nothing, this file is the reason.

On **Red Hat** systems, the same things have other names. (We did not test these.)

| Task | Ubuntu | Red Hat |
| --- | --- | --- |
| Add a kernel parameter | Edit the file, then `update-grub` | `sudo grubby --update-kernel=ALL --args="NAME=VALUE"` |
| Remove one | The same | `sudo grubby --update-kernel=ALL --remove-args="NAME"` |
| Show the entries | Read `grub.cfg` | `sudo grubby --info=ALL` |
| Build `grub.cfg` again | `sudo update-grub` | `sudo grub2-mkconfig -o /boot/grub2/grub.cfg` |
| Install GRUB on a BIOS disk | `sudo grub-install /dev/sda` | `sudo grub2-install /dev/sda` |

GRUB shows its menu when you press Esc, or hold Shift on BIOS machines. With a timeout of 0, there is no time to press anything. Set a few seconds on servers that you
may have to repair.

**What is in `/boot`?**

| File | Meaning |
| --- | --- |
| `vmlinuz-VERSION` | The kernel, 17 MB here |
| `initrd.img-VERSION` | The initramfs for this kernel, 69 MB here |
| `config-VERSION` | How the kernel was built. `grep CONFIG_NAME` tells you whether a function is there |
| `System.map-VERSION` | Names and addresses of the functions, for debugging |
| `vmlinuz`, `initrd.img` | Links to the newest ones |

Each kernel needs about 100 MB. **A full `/boot` is a common reason for a failed update.** `sudo apt autoremove` deletes old kernels, but keeps the running one and the newest ones.

**Into the setup without a race for the key.** `sudo systemctl reboot --firmware-setup` restarts and opens the UEFI setup by itself.

**Windows on the same machine.** GRUB can find it with the program `os-prober`. This search is switched off by default. Install `os-prober`, write `GRUB_DISABLE_OS_PROBER=false` into `/etc/default/grub`, and run `sudo update-grub`.

**Lockdown.** Secure Boot checks everything up to the kernel. But what if root changes the kernel **while it runs**? Then the whole chain was for nothing. So with Secure Boot, distributions usually switch on **lockdown**:

```console
$ cat /sys/kernel/security/lockdown
[none] integrity confidentiality
```

The word in brackets is active. Here it is `none`, because this practice machine has no Secure Boot. With `integrity`, even root cannot load an unsigned module, write to `/dev/mem`, or use hibernation.

**Another kernel on Red Hat.** There, each kernel has a small file in `/boot/loader/entries/` (this standard is called **BLS**). The tool for it is `grubby`:

```bash
sudo grubby --info=ALL                                        # all entries
sudo grubby --default-kernel                                  # which one starts?
sudo grubby --set-default /boot/vmlinuz-5.14.0-503.el9.x86_64 # choose another
sudo grubby --update-kernel=ALL --args="audit=1"              # a parameter for all
```

Do not edit the files by hand: you will forget one of them. New kernels take over the parameters. *We did not run these.*

**Try another kernel exactly once**, on a server far away. If it does not start, the next restart brings back the old one. This needs a `/boot` on a normal partition: on LVM or software RAID, GRUB cannot write, and the choice stays for ever. Somebody must also be able to cause this restart. The parameter `panic=10` does it by itself after a kernel panic:

1. Write `GRUB_DEFAULT=saved` into `/etc/default/grub` and run `sudo update-grub`.
2. Set the good one as normal: `sudo grub-set-default 'NAME'`.
3. `sudo grub-reboot 'Advanced options for Ubuntu>Ubuntu, with Linux VERSION'`, for one time only. The `>` goes from the menu into the submenu.
4. Restart.

**Boot from the network: PXE.** A computer does not even need a disk to start. The firmware asks over the network card: "Who am I, and what shall I load?" The DHCP server answers with an address and the name of a boot file. The firmware loads this file with TFTP (a very simple way to copy files) or HTTP. In this way, a hundred new servers are installed in one night. It is also used for rescue systems and for machines without a disk.

**Why can I not change the rights in `/boot/efi`?** It is a FAT filesystem, and FAT stores no owner and no mode. The kernel shows the same ones for all files. They come from `umask=`, `uid=` and `gid=` in the line of `/etc/fstab`. So `chmod` has no effect there. Change the line.

**An old rescue stick no longer boots: `Security Violation`.** Secure Boot has not only a list of good signatures. It also has a list of **withdrawn** ones, the *dbx*, and shim checks a similar list (*SBAT*). An old GRUB with a known hole has a correct signature and is still refused:

```text
Verification failed: (0x1A) Security Violation
```

The remedy is a current medium. Do not switch off Secure Boot forever.

**`Setup Mode`.** If `mokutil --sb-state` or the firmware says *Setup Mode*, the main key of the owner (*Platform Key*) is missing, and the firmware checks nothing. Load the factory keys in the menu of the firmware, and then switch on Secure Boot. After a change of the mainboard, your own keys (MOK) are gone, too. Enrol them again.

**A menu entry with two numbers.** `GRUB_DEFAULT="1>2"` counts from 0: take the second line of the menu, which is a submenu, and in it the third line. With the next kernel, all positions move, and another one starts. It is better to use `GRUB_DEFAULT=saved`, or the title of the entry.

**The menu on the serial line** needs one more line in `/etc/default/grub`. `console=` counts only for the kernel, not for GRUB:

```bash
GRUB_TERMINAL="console serial"
GRUB_SERIAL_COMMAND="serial --unit=0 --speed=115200"
```

`--unit=0` is the first serial port (`ttyS0`), and `--speed` must be the same on both sides.

**Red Hat with UEFI: no `grub2-install`.** That command is for BIOS machines. With UEFI, it stops with `This utility should not be used for EFI platforms because it does not support UEFI Secure Boot`. Do not force it, because GRUB would then have no valid signature. Install the signed files again. `/boot/efi` must be mounted:

```bash
sudo dnf reinstall shim-x64 grub2-efi-x64
```

**New firmware without a USB stick.** Many makers publish updates that Linux can install:

```bash
fwupdmgr refresh           # load the list
fwupdmgr get-updates       # is there something for this machine?
sudo fwupdmgr update       # install. Updates of the UEFI are written at the next restart
```

*We ran only `fwupdmgr get-devices`, which lists the devices. Our virtual machine has no firmware to update.*

**Names of a kernel file.** `vmlinux` is the kernel as it was built, large and not packed. For the boot, it is packed (with gzip, xz or zstd), and this file is called `bzImage`. Installed in `/boot`, it gets the name `vmlinuz`, with a `z`. `zImage` is a very old form for tiny kernels.

**Other boot loaders.** GRUB is the usual one, but not the only one:

| Name | Where you meet it |
| --- | --- |
| **systemd-boot** | A small loader for UEFI only. Each entry is a text file on the EFI partition, in `loader/entries/`, with the lines `title`, `linux`, `initrd` and `options`. `bootctl status` and `bootctl list` show it |
| **SYSLINUX** and its family | `isolinux` on CDs and DVDs, `extlinux` on ext4 or Btrfs, `pxelinux` for the network |
| **U-Boot** | Small boards with ARM or RISC-V. Its settings are variables: `printenv` shows them, `setenv` changes one, `saveenv` saves. It loads the kernel, the initramfs, and a **device tree** (`.dtb`), a description of the board |

**PXE, one step deeper.** The DHCP server sends two more values: the address of the server with the files (`next-server`) and the name of the file. An old BIOS loads `pxelinux.0`. This looks for its menu in `pxelinux.cfg/`, from special to general: first a file for the UUID of the machine, then one for the MAC address (`01-52-54-00-12-34-56`, with `01-` in front, small letters and hyphens), then for the IP address, and at the end the file `default`:

```text
DEFAULT install
LABEL install
  KERNEL vmlinuz
  INITRD initrd.img
  APPEND ip=dhcp inst.repo=http://10.0.5.10/rhel10/ inst.ks=http://10.0.5.10/web.ks
```

Over PXE come only the kernel and the initramfs. All the rest must come from somewhere, too: `inst.repo` is the address of the unpacked installation DVD, and `inst.ks` that of the file with the answers (see below).

A machine with UEFI loads `shimx64.efi`, then `grubx64.efi`, and this reads a `grub.cfg`.

**Install without answering questions.** The installer asks for the language, the disk and the password. A file can answer instead:

| System | Name of the file | How the installer finds it |
| --- | --- | --- |
| Red Hat | **Kickstart** | `inst.ks=URL` in the kernel line |
| Ubuntu Server | **autoinstall** | A file `user-data` for cloud-init |
| Debian | **preseed** | `url=` or a file in the image |

After each installation, Red Hat writes the answers into `/root/anaconda-ks.cfg`. This is a good start for your own file:

```text
lang en_US.UTF-8
rootpw --lock
user --name=mia --groups=wheel --iscrypted --password=$6$...
autopart --type=lvm
%packages
@^minimal-environment
nginx
%end
%post
echo "installed by kickstart" > /etc/motd
%end
```

`rootpw --lock` closes the account of root. So you **need** the line `user`, or nobody can log in after the installation. `openssl passwd -6` makes the hash of the password, which begins with `$6$`. The group `wheel` may use sudo.

`autopart` divides the disk, but it uses only free space. (`clearpart --all` makes space first: it deletes **all disks** of the machine without asking.) `%packages` lists the packages: `@^` is the basic environment, and `@` alone a group. `%post` is a script that runs at the end. `ksvalidator FILE` (package `pykickstart`) checks the file.

**When even the entry is lost: the UEFI shell.** Some firmware offers a small prompt, `Shell>`. `map -r` lists the filesystems, `FS0:` goes to the first one, and `\EFI\ubuntu\shimx64.efi` starts the loader by its name. After that, repair the entry with `efibootmgr` or `grub-install`.

*We did not run this part.*

**The EFI partition was not mounted at an update.** The firmware does not care: it finds the partition by itself. But the update of GRUB writes through `/boot/efi`. If nothing is mounted there, the update fails or writes into the empty directory. Then the machine still starts the old loader with its known holes. Repair the line in `/etc/fstab`, mount it, and run `sudo grub-install` again.

**The menu suddenly waits 30 seconds.** Ubuntu notes in a small file (`grubenv`) that a start has begun, and the running system takes this note away again. If a start was broken off, the note is still there (`recordfail`), and GRUB shows its menu to help you. This is no fault. `GRUB_RECORDFAIL_TIMEOUT=5` in `/etc/default/grub` and `sudo update-grub` make the time shorter.

### Kernel parameters

```boxes
title The line that GRUB gives to the kernel
row
seg linux /vmlinuz | which kernel | blue | 1.3
seg root=UUID=... | where is home? | green | 1.3
seg ro | read only at first | gray | 0.8
seg quiet | say little | orange | 0.8
```

Kernel parameters are the options of the kernel, like options of a command. `cat /proc/cmdline` shows those of this boot:

```console
$ cat /proc/cmdline
BOOT_IMAGE=/vmlinuz-7.0.0-48-generic root=UUID=d49dc942-4b60-458f-8636-2d5210309304 ro console=tty1 console=ttyS0
```

`ro` mounts the root filesystem read-only first, so that it can be checked. systemd later makes it writable. `console=` says where messages go: `tty1` is the screen, `ttyS0` the first serial port. The last one in the line also gets the output of systemd.

To change them **once**, press
`e` in the GRUB menu, edit the line that starts with `linux`, and press Ctrl+X.
Nothing is saved. So this is a safe way to try something.

| Parameter | Effect |
| --- | --- |
| `systemd.unit=rescue.target` | Basic system, no network services, root shell |
| `systemd.unit=emergency.target` | Minimal: almost no units, root shell |
| `init=/bin/bash` | No systemd at all, only a shell. The root filesystem is read-only unless you also change `ro` to `rw` |
| `rd.break` | Stop inside the initramfs, before the real root is used (dracut) |
| `systemd.mask=NAME.service` | Start without this service, if it stops the boot |
| `nomodeset` | Basic graphics, for a black screen |
| `console=ttyS0,115200` | Messages on the serial console, needed on many cloud machines |
| `quiet splash` | Hides messages. Remove both when you debug |

**From a running system,** you do not need GRUB to change the target or to restart:

| Command | What it does |
| --- | --- |
| `sudo systemctl isolate rescue.target` | Switch to this target now, and stop everything that does not belong to it. **SSH stops too**, so use it only on the console |
| `sudo systemctl isolate multi-user.target` | Back to normal |
| `sudo systemctl reboot`, `sudo systemctl poweroff` | Restart, or switch off |
| `sudo shutdown -r +10 'Kernel update'` | Restart in 10 minutes, and show the text to everybody who is logged in. `-h` instead of `-r` switches off, and `now` or `23:30` can stand instead of `+10` |
| `sudo shutdown -c` | Cancel it |

```console
$ sudo shutdown -r +10 'Kernel update'
Reboot scheduled for Wed 2026-12-23 04:23:32 UTC, use 'shutdown -c' to cancel.
```

**More words for this line:**

| Parameter | Effect |
| --- | --- |
| `module_blacklist=NAME` | Do not load this module. For a driver that hangs the boot |
| `systemd.debug_shell` | A root shell without a password on Ctrl+Alt+F9, very early. To look into a boot that hangs. The service `debug-shell` does the same at every start. **Never** leave it on: everybody at the keyboard is root |
| `console=ttyS0,115200n8` | Also write to the serial line: 115200 is the speed, `n` no parity bit, `8` data bits. `tty0` is the screen. With several, all get the messages. The **last** one becomes `/dev/console`, where the emergency shell appears |

**Words that should make you suspicious.** If one of these is in `/proc/cmdline` and nobody knows why, ask: `apparmor=0` (no AppArmor), `audit=0` (no audit), `mitigations=off` (no protection against faults in the CPU).

**Half of the CPUs are off.** `lscpu` shows `Off-line CPU(s) list`, and `Thread(s) per core: 1`. Often this is a decision, not a fault. A modern core can work as two CPUs (**SMT**, or hyper-threading). Some people switch this off for security. Look here:

```bash
cat /sys/devices/system/cpu/smt/control      # on, off, forceoff, or notsupported
grep -oE 'nosmt[^ ]*|mitigations=[^ ]*' /proc/cmdline
```

`nosmt` or `mitigations=auto,nosmt` in the kernel line is the reason.

**`Unknown kernel command line parameters "...", will be passed to user space`.** The kernel does not know this word, and hands it on to the first program. Often, it is a typing error. It is harmless if the word is meant for another program.

**The root disk needs some seconds to appear** (USB, a slow controller). dracut (Ubuntu 26.04, Red Hat) waits for it by itself. `rd.timeout=SECONDS` sets a limit, and the default is to wait for ever. So if the disk never appears, a driver is missing, or `root=` is wrong. On older Ubuntu and Debian with initramfs-tools, `rootdelay=15` makes the start wait up to 15 seconds. Put it into `GRUB_CMDLINE_LINUX` in `/etc/default/grub`, then run `sudo update-grub`. `rootwait` is for systems without an initramfs.

**One disk of a Btrfs mirror is missing at the start.** Btrfs refuses then, to protect you, and the start waits for the missing disk. Old guides say `rootflags=degraded` on the line `linux`. This is often not enough today, because udev does not report the filesystem as ready while a disk is missing. The sure way: start a rescue system, mount it with `sudo mount -o degraded /dev/sdXN /mnt`, and exchange the disk with `sudo btrfs replace`. *We did not run it.*

### The initramfs

```guess
? The driver for the disk lies on the disk. How does the kernel read it?
- All drivers are built into the kernel
- The firmware brings it
+ From a small package that GRUB loads into memory together with the kernel
! The key lies in the car, and the car is locked. So somebody hands you a small toolbox through the window. This is the initramfs: a tiny Linux that lives for a few seconds, only to open the door for the real one.
```

The kernel must mount the root filesystem, but the driver or tools for it, such as
NVMe, LVM or disk encryption, may themselves be stored on that filesystem. The
initramfs solves this circle. It is a small temporary system in one file. GRUB loads it into memory together with the kernel. What happens then:

1. The kernel unpacks it into memory and starts its `/init`. On Ubuntu this is already systemd.
2. The kernel finds the hardware. `udev`, a small service, helps to load the right drivers and gives the devices their names.
3. If needed, it asks for the passphrase of an encrypted disk, and activates RAID and LVM.
4. It finds the filesystem from `root=`, and mounts it at `/sysroot`.
5. It changes `/` to this filesystem, deletes itself from memory, and starts `/sbin/init` from the real disk.

Ubuntu 26.04 builds it with **dracut**. Earlier releases used initramfs-tools. Many guides still say `sudo update-initramfs -u`. That command also works on 26.04. We looked: it now belongs to the package `dracut` and calls it for you. Red Hat has used dracut for many years, so there it is `sudo dracut -f` (`-f` is short for `--force`), and `update-initramfs` does not exist.

```console
$ sudo lsinitrd > /tmp/li.txt
$ grep -c "\.ko" /tmp/li.txt
1335
$ grep "\.ko" /tmp/li.txt | grep -E "nvme-core|dm-crypt"
-rw-r--r--   1 root     root        34261 Dec  2 09:32 usr/lib/modules/7.0.0-48-generic/kernel/drivers/md/dm-crypt.ko.zst
-rw-r--r--   1 root     root       117792 Dec  2 09:32 usr/lib/modules/7.0.0-48-generic/kernel/drivers/nvme/host/nvme-core.ko.zst
```

It contains 1335 modules (`.ko` files, **k**ernel **o**bjects). So the image of Ubuntu fits nearly any machine. Other systems build a small one that fits only this machine (`hostonly`). Such a system may not start when you move its disk to other hardware.

```bash
sudo lsinitrd                                  # contents of the current image
sudo dracut --force                            # rebuild for the running kernel
sudo dracut --force --kver 7.0.0-48-generic    # rebuild for another one
```

When do you need to rebuild it? After you changed something that the early boot needs: `/etc/crypttab`, `mdadm.conf`, a storage driver, or a file in `/etc/modprobe.d/` for such a driver. A kernel update does it for you.

Files in `/etc/modprobe.d/` tell the kernel how to load its modules, for example with which option, or that a module must not be loaded. A copy of them is in the image, because the early boot loads modules too.

**A driver is missing in the image.** Add it, and check the result before you restart:

```bash
sudo dracut --force --add-drivers "megaraid_sas"       # this one time
echo 'add_drivers+=" megaraid_sas "' | sudo tee /etc/dracut.conf.d/storage.conf   # for every later build
sudo lsinitrd | grep megaraid_sas                      # is it in there now?
```

`megaraid_sas` is only an example. It is the driver of a common RAID card. If `modinfo NAME` shows `(builtin)`, the driver is a fixed part of the kernel, and you do not need to add it. The spaces inside the quotes in the second line are needed. `lsinitrd` without a file name looks into the image of the running kernel.

If the image lacks a storage driver, the boot ends in a dracut shell with a message
that the root device does not exist. There, `lsblk` or `ls /dev` shows whether the disk is there, and `cat /run/initramfs/rdsosreport.txt` is the report. If the disk is missing, a driver is missing. If the disk is there, the UUID in `root=` is wrong.

**Moved to other hardware, and it does not boot.** The initramfs often contains only the drivers for **this** machine. In a new one, the driver for the disk is missing. Red Hat has an entry in the menu with `0-rescue`: its initramfs contains all drivers. Start it, and build the normal one again:

```bash
sudo dracut --force --kver VERSION --add-drivers "virtio_blk virtio_scsi"
```

The two `virtio` drivers are for the disks of virtual machines. `--no-hostonly` takes all drivers.

**Only the newest one.** `sudo update-initramfs -u` builds the initramfs of the newest kernel. The older kernels in the menu keep the old one. If your change must also be there when you boot an older kernel, use `sudo update-initramfs -u -k all`. On Red Hat, this is `sudo dracut --regenerate-all --force`. But first test the change with one kernel. As long as an old image is untouched, you have a way back.

(Old guides say `mkinitrd`. It did the same work. Today it is `dracut`, or `update-initramfs` on Debian and Ubuntu.)

**The names on other systems:**

| | Ubuntu 26.04 | Older Ubuntu, Debian | Red Hat |
| --- | --- | --- | --- |
| Tool | dracut | initramfs-tools | dracut |
| File | `/boot/initrd.img-VERSION` | `/boot/initrd.img-VERSION` | `/boot/initramfs-VERSION.img` |
| Stop inside of it | `rd.break` | `break=mount` or `break=premount` | `rd.break` |
| Add a module | A file in `/etc/dracut.conf.d/` | A line in `/etc/initramfs-tools/modules`, then `sudo update-initramfs -u -k all` | A file in `/etc/dracut.conf.d/` |

In the small shell that you get, `exit` goes on with the start.

**The right password of the disk is refused.** The initramfs may still use the English (US) keyboard. Then `y` and `z` are exchanged, and signs such as `#` lie elsewhere. Now: type as if you had a US keyboard. For good: set the keyboard with `sudo dpkg-reconfigure keyboard-configuration` (Red Hat: `localectl set-keymap`), and build the initramfs again. Or add a second password made of letters that are in the same place on both.

### systemd takes over

```tree
title Stations on the way up. Each one waits for those below it
list graphical.target | the desktop, if there is one
  list multi-user.target | normal work: SSH, web server, cash desk
    list basic.target | the basics are there
      list sysinit.target | the system is prepared
        list local-fs.target | all disks from fstab are mounted. **Here it stops when one is missing**
```

A **target** is a named point on the way: "all local filesystems are mounted", "the network is configured". systemd goes from one to the next, and starts what belongs to each:

```mermaid
flowchart LR
  A["local-fs.target<br/>fstab is mounted"] --> B["sysinit.target<br/>basic setup done"]
  B --> C["basic.target<br/>sockets, timers, paths"]
  C --> D["multi-user.target<br/>your services"]
  D --> E["graphical.target<br/>desktop"]
```

```console
$ systemctl get-default
graphical.target
```

This is the last station. A server without a desktop says `graphical.target` too. Then this target has nothing more to start.

| Target | Contents |
| --- | --- |
| `emergency.target` | A shell and almost nothing else |
| `rescue.target` | Local filesystems and a shell |
| `multi-user.target` | A normal server |
| `graphical.target` | The same plus a desktop, if one is installed |

`local-fs.target` needs every fstab filesystem without `nofail`. If one fails,
systemd starts `emergency.target`. The idea behind it: it is safer to stop than to run a database on an empty directory.

**The old numbers.** Before systemd, the state of a machine was a number, the **runlevel**. New systemd versions no longer know these numbers, but old guides and experienced colleagues still use them:

| Runlevel | Today's target | Meaning |
| --- | --- | --- |
| 0 | `poweroff.target` | Off |
| 1 | `rescue.target` | For repairs, one user |
| 3 | `multi-user.target` | Normal, without a desktop |
| 5 | `graphical.target` | With a desktop |
| 6 | `reboot.target` | Restart |

These commands are gone in new versions: since systemd 258, so also on Ubuntu 26.04, `sudo init 0`, `sudo init 6`, `runlevel` and `telinit` no longer work. Use `sudo systemctl poweroff` and `sudo systemctl reboot`. On older systems, such as Red Hat 9, `init 0` and `init 6` still work.

**`System is booting up. Unprivileged users are not permitted to log in yet.`** While the file `/run/nologin` (or `/etc/nologin`) exists, only root may log in. systemd removes `/run/nologin` near the end of the boot. If the message does not go away, a unit hangs. `systemctl list-jobs` shows which one.

**Not now, please.** `sudo systemd-inhibit --what=shutdown ./long-backup.sh` blocks a shutdown while the command runs. `systemd-inhibit --list` shows who blocks.

**Four ways to stop:**

| Command | What happens |
| --- | --- |
| `systemctl poweroff` | Stops everything and switches the power off |
| `systemctl halt` | Stops everything, but the power can stay **on**. Somebody must press the button |
| `systemctl reboot --force` | Does not stop the services in order. It kills the processes, unmounts the filesystems, and restarts |
| `systemctl reboot --force --force` | Restarts at once. Nothing is stopped, nothing is unmounted. **Data can be lost.** Only if nothing else works. Run `sync` before |

**Tell the others first.** `wall 'Restart in 10 minutes'` writes to the terminals of all users who are logged in. `write mia` writes to one person (if the command is installed). `logger` is something else: it writes only into the log, and nobody sees it on the screen.

**One look into a museum.** Before systemd, the file `/etc/inittab` said which runlevel was the normal one: `id:3:initdefault:`. The services were scripts in `/etc/init.d`. In `/etc/rc3.d`, there were links to them: `S20nginx` means "start, as number 20", and `K80nginx` "stop, as number 80" (*kill*). Runlevels 2 and 4 are like 3 today. Now, `systemctl set-default` does the work of the file.

**`shutdown` with a time tells the others by itself.** `sudo shutdown -r 22:00 'New kernel'` writes to all terminals, and it repeats the message when the time comes near. `sudo shutdown -c` cancels it. `wall -g ops 'text'` writes only to the members of the group `ops`.

**Who listens to the power button?** `systemd-logind` does. In `/etc/systemd/logind.conf`, `HandlePowerKey=ignore` switches the button off, and `HandleLidSwitch=ignore` lets a laptop run with a closed lid. Then run `sudo systemctl reload systemd-logind`, or the change counts only after a restart. An old program for the same job was `acpid`.

**Three keys that restart a server.** Ctrl+Alt+Del on the console restarts Linux in the normal, orderly way, and nobody has to log in. The reason is `ctrl-alt-del.target`, which is another name for `reboot.target`. For a server with a shared screen, switch it off:

```bash
sudo systemctl mask ctrl-alt-del.target
```

Somebody who presses the keys more than seven times in two seconds forces an immediate restart. `CtrlAltDelBurstAction=none` in `/etc/systemd/system.conf` switches this off, too.

**A restart without a restart.** `sudo systemctl soft-reboot` ends all programs and starts them anew, with a new systemd. The hardware and the kernel go on. It is quick, and enough for a new C library. It is not enough for a new kernel.

**My programs end when I log out.** Look at `KillUserProcesses=` in `/etc/systemd/logind.conf`. The page about the terminal explains it, together with tmux.

### Measuring: why does the boot take so long?

```console
$ systemd-analyze
Startup finished in 7.083s (kernel) + 43.190s (initrd) + 2min 7.609s (userspace) = 2min 57.883s
graphical.target reached after 2min 5.696s in userspace.
```

The parts are steps 3, 4 and 5 of the ladder. On a UEFI machine, `firmware` and `loader` stand before them. Large servers need minutes in `firmware`, and nothing in Linux can change that.

```console
$ systemd-analyze blame
51.185s snapd.seeded.service
49.356s snapd.service
48.582s dpkg-db-backup.service
38.237s networkd-dispatcher.service
```

`blame` lists how long each unit took to start. But many units start **at the same time**, so you cannot add these numbers, and the first one is not always guilty. It is like cooking: the soup takes one hour, but if you do other
things during this hour, it does not make dinner later. For the real reason, follow the chain:

```console
$ systemd-analyze critical-chain
The time when unit became active or started is printed after the "@" character.
The time the unit took to start is printed after the "+" character.

graphical.target @2min 5.696s
└─multi-user.target @2min 5.693s
  └─snapd.seeded.service @1min 14.475s +51.185s
    └─basic.target @1min 13.650s
      └─sockets.target @1min 13.648s
        └─snapd.socket @1min 13.283s +269ms
          └─sysinit.target @1min 13.036s
            └─cloud-init-network.service @1min 1.397s +11.587s
              └─cloud-init-local.service @47.281s +14.014s
```

Read it from the bottom to the top. `@` is the time when it was ready or started, and `+` is how long it took. Here, `snapd.seeded.service` cost 51 seconds, and the end waited for it. `dpkg-db-backup.service` took 48 seconds in `blame`, but it is not in the chain, so it cost nothing.

`NetworkManager-wait-online.service` or `systemd-networkd-wait-online.service` with about 2 minutes is a classic: a network card in the configuration has no cable. This service waits until **all** configured cards are ready, and gives up after 2 minutes. Do not simply switch it off, because services such as an NFS mount may need the network. Say which card is not important (the files of Netplan are explained on the [networking page](/linux/11-networking/)):

```yaml
# /etc/netplan/60-spare.yaml
network:
  version: 2
  ethernets:
    enp2s0:
      optional: true        # do not wait for this one at boot
```

Then run `sudo netplan apply`. If nobody uses the card at all, remove it from the configuration. This works for systemd-networkd, the usual network service on Ubuntu servers. Desktops use NetworkManager, which does not know this line. In a file of systemd-networkd, the same setting is `RequiredForOnline=no` below `[Link]`.

### Evidence from a failed boot

```fact
When the kernel dies, it can start a second kernel.
The second one has been waiting in a small reserved corner of the memory the whole time. It does only one thing: it writes down the memory of the dead one, so that somebody can find out what happened. Then it restarts the machine. This is called kdump.
```

```console
$ journalctl --list-boots
IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY
 -1 75074b19391c48bcae157275a26de0bd Tue 2026-12-22 14:48:48 UTC Tue 2026-12-22 14:49:22 UTC
  0 c6533928ce25467a914ead2bd251855d Wed 2026-12-23 02:00:17 UTC Wed 2026-12-23 02:48:50 UTC
```

`0` is this boot, and `-1` the one before. `journalctl -b -1` shows its messages, and `-p err` keeps only errors. `journalctl -b -1 -e` jumps to the end. **The last lines tell you how it ended:**

| The last lines | What it means |
| --- | --- |
| `Stopping ...`, `Reached target shutdown.target` | A normal shutdown. Somebody or something asked for it |
| Normal messages, and then nothing | Power loss, a crash, or a hard reset from outside |
| `Out of memory`, `panic`, `I/O error` | There is your reason |

**A kernel panic** is the "blue screen" of Linux: the kernel itself has found an error after which it cannot continue. We started a kernel with a wrong `root=` and without an initramfs. This is the end of its output, shortened:

```text
[    3.168717] VFS: Cannot open root device "LABEL=wrong" or unknown-block(0,0): error -19
[    3.169155] Please append a correct "root=" boot option; here are the available partitions:
[    3.170450] Kernel panic - not syncing: VFS: Unable to mount root fs on unknown-block(0,0)
[    3.171105] CPU: 0 UID: 0 PID: 1 Comm: swapper/0 Not tainted 7.0.0-48-generic #48-Ubuntu
[    3.171694] Call Trace:
[    3.173153]  panic+0x67/0x70
[    3.173194]  mount_root_generic+0x1ca/0x280
[    3.173253]  mount_root+0x86/0xa0
[    3.175090] Rebooting in 1 seconds..
```

| Part | Meaning |
| --- | --- |
| The lines **before** `Kernel panic` | Often the most useful ones. Here they name the wrong `root=` |
| `Kernel panic - not syncing: ...` | The reason. "Not syncing" means that it no longer writes data to the disk, because that could destroy more |
| `Comm:`, `PID:` | The program that was running at this moment |
| `Not tainted` | Only original modules are loaded. `Tainted` with letters means for example a foreign driver, and such a driver is the first suspect |
| `Call Trace` | Which function of the kernel called which. The last call is on top. Search the internet for the reason and the top names |
| `Rebooting in 1 seconds` | Because we started with `panic=1`. The same setting is `kernel.panic` in sysctl. With 0, the default, the machine stands still |

A panic is usually **not** in the journal, because nothing can write it any more. To keep it, look at the serial console of the machine, or install **kdump** (package `linux-crashdump`): a small second kernel waits in reserved memory, starts after a panic, and saves the memory of the first one into `/var/crash`.

How can this work when the kernel is broken? Think of a spare driver who sleeps in a separate cabin of the bus:

1. The kernel parameter `crashkernel=512M` keeps a piece of memory free at boot. The normal kernel never touches it. This is the separate cabin.
2. The service `kdump-tools` loads a second kernel into it. The function for this is called **kexec**: start a kernel directly, without the firmware.
3. After a panic, the first kernel jumps into the second one. This one is healthy, because its memory was never used.
4. The second kernel writes the memory of the first one into a file, the **vmcore**, and restarts the machine.

To read the file, you need the tool `crash` and the debug symbols of exactly this kernel version: `crash /usr/lib/debug/boot/vmlinux-VERSION /var/crash/.../dump.TIME`. Then `log` shows the last messages of the kernel, and `bt` the function calls. Most people only take the messages and send the rest to the support. After the setup, `kdump-config show` must say `ready to kdump`. *(This part comes from the documentation. We did not take a dump.)*

If the fault came before the journal was written to disk, or if this boot is not in the list, only the console has it. Make
sure that you have console access **before** you need it.

**The machine does not react, but the kernel still lives: magic SysRq.** No SSH, no login on the console, but the number keys still switch their light. Before you pull the plug, there is a way to talk to the kernel directly. You hold **Alt** and **SysRq** (the key Print Screen) and press a letter. If you still have a root shell, write the letter into a file:

```console
$ echo s | sudo tee /proc/sysrq-trigger
$ sudo dmesg | tail -2
[ 1364.117593] sysrq: Emergency Sync
[ 1364.181020] Emergency Sync complete
```

The careful way to restart is the sequence **S, U, B**, with a few seconds between the letters:

| Letter | What the kernel does | Why |
| --- | --- | --- |
| `s` | **S**ync: writes everything from memory to the disks | Nothing that is waiting gets lost |
| `u` | Remounts all filesystems read-only (**u**nmount) | Nothing can be written half |
| `b` | Re**b**oots at once | |

The power switch does only the third step, so data that is still in memory is lost. `h` lists all letters.

Which letters does the keyboard allow? `kernel.sysrq` says it. `0` is off, `1` is everything, and other numbers are a sum: 16 for `s`, 32 for `u`, 128 for `b`. Ubuntu uses 176, which is exactly 16 + 32 + 128. Why not everything? Whoever sits at the keyboard, or has the remote console, could otherwise do this **without a login**, also kill processes and print memory. For root and the file `/proc/sysrq-trigger`, the limit does not count.

`dmesg` shows the messages of the kernel from this boot. The number in brackets is the time in seconds since its start, and `sudo dmesg -T` prints a normal time:

```console
$ sudo dmesg | head -2
[    0.000000] Linux version 7.0.0-48-generic (buildd@lcy02-amd64-070) (x86_64-linux-gnu-gcc ...
[    0.000000] Command line: BOOT_IMAGE=/vmlinuz-7.0.0-48-generic root=UUID=d49dc942-4b60-458f-8636-2d5210309304 ro console=tty1 console=ttyS0
```

`sudo dmesg --level=err,warn` keeps only the problems.

**Oops or panic?** Both are errors inside the kernel.

- An **oops**: the kernel ends the task that was running, writes a report, and goes on. But something in it may be damaged. It is like a cook who drops a pot and goes on cooking between the pieces.
- A **panic**: the kernel stops completely.

`kernel.panic_on_oops = 1` turns every oops into a panic, and `kernel.panic = 10` restarts 10 seconds after a panic. For a group of servers, a clean restart is often better than a damaged machine that goes on.

**The letters behind `Tainted:`** say why the developers may not help you: `P` is a module that is not open source, `O` is a module from outside the kernel, and `E` is an unsigned one.

**Crash or power cut?** In both cases the log simply ends. Outside the machine there is another witness: the small extra computer of a server (**BMC**), the log of the hypervisor, or the UPS. It notes when the power went away.

**Test the crash dump for real.** An untested kdump often does not work. In a maintenance window, and only then:

```bash
sync
echo c | sudo tee /proc/sysrq-trigger     # crashes the machine AT ONCE
```

After the restart, there must be a dump in `/var/crash`.

**Who is in the way?** At a hanging boot, `systemctl list-jobs` shows a column `STATE`. `running` is being done at this moment, and `waiting` stands in the queue behind another one. So look for the culprit among the `running` ones.

**A frozen server, and you want a dump.** If the kernel does not react at all, nobody can write a dump. But the small management computer in a server (the **BMC**) can send it a knock that cannot be ignored, an **NMI**. Prepare this **before**, because the kernel only panics if you have allowed it:

| Setting | Effect |
| --- | --- |
| `kernel.unknown_nmi_panic = 1` | An NMI from outside causes a panic, and kdump writes the dump |
| `kernel.hardlockup_panic = 1` | The kernel notices by itself that a CPU is stuck, and panics |

`ipmitool chassis power diag` then sends the NMI.

**Why is the dump so small?** `makedumpfile` leaves out what does not help: free pages, empty pages, the cache, and the memory of normal programs. It compresses the rest. So a server with 256 GB of memory usually gives a file of only a few gigabytes.

**`crash` needs the names.** For reading a dump, you need the same kernel with all names inside (`vmlinux`): package `kernel-debuginfo` on Red Hat, `linux-image-VERSION-dbgsym` on Ubuntu. The version must be the one that crashed.

*We did not run this part.*

**Three more points about kdump:**

- `crashkernel=2G-4G:320M,4G-32G:512M,32G-:1G` means: with 2 to 4 GB of memory, reserve 320 MB, with 4 to 32 GB, 512 MB, and with 32 GB or more, 1 GB. (Without the last part, a large machine would reserve nothing.) A machine with 1 GB fits nowhere, so nothing is reserved, and kdump cannot start. Give a fixed size then, such as `crashkernel=256M`.
- If the disk itself has failed, nothing can be saved on it. Choose another place in `/etc/kdump.conf` (Red Hat): `nfs server:/path`, or `ssh user@host` with `sshkey`. For ssh, first run `sudo kdumpctl propagate`. It makes the key and copies it to the other machine. Restart kdump, and test it again.
- In the program `crash`, `ps` shows the processes at the moment of the crash.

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

- A `grub>` prompt: GRUB itself runs, but it did not find its configuration. You can start the system by hand from there. The next section shows it.
- `VFS: Unable to mount root fs`: the kernel runs, but it cannot reach the root filesystem. The `root=` value is wrong, or the initramfs is missing or lacks the storage driver.

### Start by hand from the `grub>` prompt

```boxes
title Lost at the grub prompt? Four sentences bring you home
row
seg set root=(hd0,gpt1) | "look here" | blue
seg linux /vmlinuz ... | "this kernel" | orange
seg initrd /initrd.img | "this toolbox" | orange
seg boot | "go!" | green
```

**In plain words:** GRUB is a driver who has lost the note with the address, but can still drive. So you tell the way: which disk, which kernel, which initramfs. We deleted `grub.cfg` on a test machine and typed this. You need the console.

**1. Which disks are there?**

```text
grub> ls
(hd0) (hd0,gpt15) (hd0,gpt14) (hd0,gpt13) (hd0,gpt1) (fd0)
```

GRUB has its own names. `hd0` is the first disk, counted from 0. `gpt13` is partition 13 in a GPT table, counted from 1. An old table shows `msdos1`.

**2. Which partition has the kernel?** Look into them. The slash at the end is needed.

```text
grub> ls (hd0,gpt13)/
... grub/ initrd.img vmlinuz ...
grub> ls (hd0,gpt1)/
bin boot/ dev/ etc/ ...
```

So partition 13 is `/boot`, and partition 1 is the root filesystem. `search --label cloudimg-rootfs` finds a partition by its label and answers `hd0,gpt1`.

**3. Is the configuration still there?** If you see `grub.cfg` in `ls (hd0,gpt13)/grub/`, load it, and the normal menu appears:

```text
grub> configfile (hd0,gpt13)/grub/grub.cfg
```

**4. If not, start the kernel yourself:**

```text
grub> set root=(hd0,gpt13)
grub> linux /vmlinuz root=LABEL=cloudimg-rootfs ro
grub> initrd /initrd.img
grub> boot
```

| Line | Meaning |
| --- | --- |
| `set root=` | Where **GRUB** looks for the files in the next two lines. This has nothing to do with the root filesystem of Linux |
| `linux FILE root=... ro` | Load this kernel. What follows are its parameters, as in `/proc/cmdline`. `root=` is the root filesystem of Linux. `root=/dev/vda1` works too |
| `initrd FILE` | Load the initramfs that belongs to this kernel |
| `boot` | Go |

If `/boot` is not a partition of its own, the paths begin with `/boot`: `linux /boot/vmlinuz ...`. The Tab key completes file names.

**5. Repair it permanently,** or the next start ends at the same prompt:

```bash
sudo update-grub                 # writes grub.cfg again
sudo grub-install /dev/vda       # BIOS: writes GRUB itself again. Name the disk, not a partition
```

A prompt `grub rescue>` is worse: GRUB did not even find its own modules. If you can find the partition with `ls`, type `set prefix=(hd0,gpt13)/grub`, `insmod normal` and `normal`. Otherwise, use a [rescue system](#repair-from-a-rescue-system).

**A service that needs its data disk.** With `nofail`, the machine boots without the disk and stays
reachable. But then the service must not start on an empty directory. This line in its unit makes it
wait for the mount, and fail without it:

```ini
[Unit]
RequiresMountsFor=/data
```

**A lost root password.** You can change it from the GRUB menu, before any login. The steps are in
[When you get no shell that way](#when-you-get-no-shell-that-way). On a system with SELinux, also run `touch /.autorelabel`
before the restart, because the changed `/etc/shadow` has lost its label.

**`symbol ... not found` after an update.** GRUB has two parts. The core is at the beginning of the boot disk, and the modules are in `/boot/grub`. Here, their versions do not fit. The usual reason on BIOS machines with two disks: the update wrote the core to `sda`, but the firmware boots from `sdb`. Start with a rescue system, and run `grub-install` for **every** boot disk. Then run `sudo dpkg-reconfigure grub-pc` and choose all of them, so that the next update knows it.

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

The word in brackets is the result of one unit: `OK` worked, `TIME` waited until the time limit, `DEPEND` was not even tried, because something it needs had failed. So read upwards to the first line that is not `DEPEND`: that is the cause, and the rest follows from it. Here it is the `dev-d…` line, a device that never appeared. The 90 seconds are the normal limit for a device.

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
5. On a system with SELinux (Red Hat), run `touch /.autorelabel` now. Otherwise, the changed `/etc/shadow` has a wrong label, and nobody can log in after the restart.
6. Write everything to disk and restart: `sync`, then `echo b > /proc/sysrq-trigger`. `systemctl reboot` cannot work here, because there is no systemd.

`/proc/sysrq-trigger` is a direct line to the kernel. You write one letter, and the kernel does it at once: `b` restarts, without stopping programs and without saving anything. This is why `sync` must come first. Never use it on a healthy system.

Anyone who can reach the console can do this. Disk encryption is the real protection, because then the disk cannot be read without its password. A **GRUB password** closes only this one way (these steps come from the manual):

1. `grub-mkpasswd-pbkdf2` asks for a password and prints a long hash that begins with `grub.pbkdf2.sha512`.
2. Add two lines at the end of `/etc/grub.d/40_custom`: `set superusers="admin"` and `password_pbkdf2 admin grub.pbkdf2.sha512...`.
3. Now GRUB asks for the password for **every** start. If you want it only for `e` and the prompt, add `--unrestricted` to the line `CLASS=` in `/etc/grub.d/10_linux`.
4. Run `sudo update-grub`, and test it while you still have a way back.

**`(recovery mode)` on Ubuntu.** Under *Advanced options*, each kernel has such an entry. It starts very little and shows a menu: `fsck` checks the disks, `dpkg` repairs packages, `clean` makes space, `grub` renews the boot loader, `network` switches on the network, `root` opens a shell, and `resume` goes on normally.

**`bad shim signature`, then `you need to load the kernel first`.** Secure Boot has refused a kernel without a signature that it trusts. This happens with a kernel that you have built yourself. Sign it with your own key, `sudo sbsign --key MOK.priv --cert MOK.pem --output vmlinuz-X vmlinuz-X`, and make the key known with `sudo mokutil --import MOK.der`. Until then, start an older kernel from the menu. *We did not run these two commands.*

**A GRUB password is not enough alone.** Whoever stands in front of the machine starts from a USB stick instead. So also set a password in the firmware, and fix the boot order there.

### Repair from a rescue system

**In plain words:** the car does not start, so you cannot drive it to the workshop. You bring a second car with tools. The second car is a healthy Linux that can see the broken disk:

- **A cloud machine:** stop it, attach its disk to a healthy machine as a second disk, repair it, and move it back.
- **A real server or a normal VM:** start from the Ubuntu installation image (USB stick or ISO file), and open a shell from its help menu.

If only a file is wrong, such as `/etc/fstab`, mount the disk and edit it. That is all. If GRUB or the initramfs must be built again, the tools have to run **inside** the broken system. For this, there is **`chroot`** ("change root"): it starts a program for which another directory is `/`.

We took a disk whose `grub.cfg` was deleted and attached it to a healthy machine. There, it was `/dev/vdb`:

```bash
lsblk -f                                   # which disk is the broken one? Look twice
sudo mkdir -p /mnt/b
sudo mount /dev/vdb1  /mnt/b               # its root filesystem
sudo mount /dev/vdb13 /mnt/b/boot          # its /boot, if this is a separate partition
for d in dev proc sys run; do sudo mount --bind /$d /mnt/b/$d; done
```

Why the last line? The tools inside need the disks (`/dev`) and answers from the kernel (`/proc`, `/sys`). These directories are empty on a disk that is not running. `mount --bind` shows an existing directory at a second place. On a UEFI machine, mount the small EFI partition at `/mnt/b/boot/efi` too. With LVM or encryption, open them first, as on the [storage page](/linux/09-storage/#lvm-a-pool-of-space).

Now run the repair inside:

```console
$ sudo chroot /mnt/b update-grub
Generating grub configuration file ...
Found linux image: /boot/vmlinuz-7.0.0-48-generic
Found initrd image: /boot/initrd.img-7.0.0-48-generic
...
$ sudo chroot /mnt/b grub-install /dev/vdb
Installing for i386-pc platform.
Installation finished. No error reported.
```

`sudo chroot /mnt/b` alone gives you a shell inside. Then you can also set a password (`passwd USER`), remove a bad package, or build the initramfs again: `dracut --force --kver 7.0.0-48-generic`. You must name the version here. Without it, dracut would take the version of the running helper.

Leave, and take everything off again:

```bash
sudo umount -R /mnt/b      # -R: also everything that is mounted below it
```

We started the repaired disk alone, and its GRUB menu was back.

Two traps:

- `update-grub` may also find the helper machine (`Found Ubuntu 26.04.1 LTS (26.04) on /dev/vda1`) and write an entry for it. Run `sudo update-grub` once more when the machine runs alone again.
- If both disks were made from the same image, they have the **same UUIDs and labels**. Then the helper may mount the wrong one at its next boot. Use a helper from another image, and use device names such as `/dev/vdb1` here.

**The same for UEFI.** `grub-install /dev/sda` is for the old BIOS. With UEFI, the boot loader is a file on the EFI partition. Start the rescue system in UEFI mode, too (the directory `/sys/firmware/efi` must exist). Mount as above, and also:

```bash
sudo mount /dev/vdb15 /mnt/b/boot/efi     # before the chroot: the EFI partition of the BROKEN disk (see lsblk -f)
grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=ubuntu   # inside
update-grub
```

**`Exec format error` at the `chroot`.** The rescue system was made for another kind of CPU. A rescue stick for `amd64` cannot start programs for `arm64`. `file /mnt/b/usr/bin/bash` shows what you need.

**The rescue of Red Hat.** Boot from the installation medium. Choose *Troubleshooting*, then *Rescue a Red Hat Enterprise Linux system*, and then *Continue*. It looks for your system and mounts it at `/mnt/sysroot` (in older versions at `/mnt/sysimage`). Then:

```bash
chroot /mnt/sysroot
```

*We did not run this.*

**An encrypted disk: use the same name.** When you open it from the rescue system, take exactly the name that stands in the `/etc/crypttab` of the installed system: `sudo cryptsetup open /dev/sda3 sda3_crypt`. With another name, the tools do not recognise the root disk when they build the initramfs. They leave the unlocking out, and the next start fails.


## Demo lab

Take a snapshot of the VM first, and open its **console**, not SSH. The console is the screen of the machine itself: you see it from the first second, before there is a network. In VirtualBox, it is the window that opens when you start the machine. Files are in
[`labs/linux/10-boot`](https://github.com/prasaisushant/learn/tree/main/labs/linux/10-boot).

:::caution[You use Multipass?]
`multipass shell` works only when the system is running, so you cannot see the GRUB menu or repair a machine that does not start. Read along here, or do this lab in VirtualBox. If you try it with Multipass, the way back is only `multipass restore`.
:::

1. `sudo ./setup.sh`. It shows the GRUB menu for 15 seconds at each boot, on the screen and on the serial console.
2. Run `cat /proc/cmdline`, `systemctl get-default` and `systemd-analyze`. Write the values down.
3. Look inside the initramfs: `sudo lsinitrd | grep '\.ko' | head`. Expected: kernel modules.
4. Reboot, press `e`, and add `rw init=/bin/bash` to the `linux` line. Run `ps -e | head`. Expected: Bash is PID 1. Restart with `sync`, then `echo b > /proc/sysrq-trigger`.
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

### More practice: read the output

1. `systemd-analyze blame` shows `apt-daily.service` with 40 seconds, but `critical-chain` does not contain it. Must you act?
2. The last lines of `journalctl -b -1` are normal messages of a web server, and then nothing. What does this tell you?

<details>
<summary>Solutions</summary>

1. No. It ran in parallel, and nothing waited for it.
2. There was no orderly shutdown: power loss, a hard reset, or a crash. Look at the console, the hypervisor or the hardware log.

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

? Which target is enough for a server without a desktop?
- `rescue.target`
+ `multi-user.target`
- `emergency.target`
! `graphical.target` is the same plus a desktop. Ubuntu often sets it as the default on a server, too. Without a desktop, it then has nothing more to start.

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

1. *What happens between power-on and the login prompt?* Strong answer: every stage, what it loads, and how it hands over. ([Booting in plain words](#booting-in-plain-words))
2. *A server did not come back after a reboot. What do you do?* Strong answer: console, last stage reached, previous boot's log, smallest fix, verification before the reboot. ([Evidence](#evidence-from-a-failed-boot))
3. *Explain the initramfs to a junior colleague.* Strong answer: the chicken-and-egg problem, contents, switch to the real root. ([The initramfs](#the-initramfs))
4. *How do you reset a lost root password?* Strong answer: GRUB edit, writable root, `passwd`, SELinux relabel where it is used, and how to prevent abuse. ([Without a shell](#when-you-get-no-shell-that-way))
5. *How do you make boots faster?* Strong answer: measure with `critical-chain`, cut dependencies, and first ask whether it matters. ([Measuring](#measuring-why-does-the-boot-take-so-long))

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

```next
You can tell from one line which step of the start has failed. It was the backup disk: its cable was loose again. You put `nofail` back into the line, and the café opened on time, with nine minutes to spare.
Beans is running again. `systemctl status` says: everything green. You open the web shop on the server: it works. You open it on your phone: nothing. The program runs, the network is fine, no firewall. And still, nobody comes through. It is only one number in one column.
/linux/11-networking/ | Networking
```
