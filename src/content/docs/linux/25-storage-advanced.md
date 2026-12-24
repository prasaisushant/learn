---
title: RAID, encryption, quotas and NFS
description: Survive a dead disk, take and restore snapshots, encrypt a disk, repair a filesystem, limit users and share directories.
sidebar:
  label: Advanced storage
  order: 9.5
---

*Tested on Ubuntu 26.04.1 LTS with mdadm, cryptsetup, LVM and the kernel NFS server. All disks in the
examples are files, so nothing can happen to your real data.*

```story
`[U_]`. Two places, and one of them is empty.
U means "up". The line means "gone". One of the two disks in beans is dead. Since when? The journal knows: for four months. Since then, the whole café has been hanging on **one** disk.
Nothing was slow. Nothing blinked. The mirror did its work so well that nobody noticed. You order a new disk, and that night you do not sleep very well.
```

```guess
? One of two mirrored disks dies. What do the people who work with the server notice?
- Everything becomes slow
- An error message on every screen
+ Nothing at all
! This is the strength of a mirror, and its greatest danger. If no alarm tells you that the first disk is dead, then you learn it from the second one.
```

## The basics first

This page has four safety nets. Each one catches a **different** fall. People who know only one of them believe that they are safe:

```cards
disk | RAID | A disk dies. The others go on working
clock | Snapshot | "I want to go back to the state before the update"
parcel | Backup | Somebody deleted it, a fire, a thief. The copy is somewhere else
lock | Encryption | Somebody steals the disk, and can read nothing
```

```boxes
title What helps against what?
row A disk dies
seg RAID | yes | green
seg Snapshot | no | red
seg Backup | yes, slowly | orange
row Deleted by mistake
seg RAID | no | red
seg Snapshot | yes | green
seg Backup | yes | green
row The café burns down
seg RAID | no | red
seg Snapshot | no | red
seg Backup | only if it was elsewhere | green
```

### The trick of RAID 5

How can three disks survive the loss of any one, without a full copy? With arithmetic from primary school:

```scene
title Three disks, one of them only for the sum
a disk 0,0.6 "Disk A" "5"
b disk 38,0.6 "Disk B" "3"
s disk 80,0.6 "Disk C" "the sum: 8"
step Disk A holds the 5, disk B holds the 3. Disk C holds the sum: 8. | a>b>s "5 + 3 = 8" blue | hi s
step Disk B dies. What was on it? | | hi b
step 8 − 5 = 3. The lost number is back. Nobody had copied it. | s>a "8 − 5 = 3" green | hi a,s
```

:::tip[First visit?]
Build a mirror and break it on purpose: [create](#raid-create-a-mirror), then [a disk dies](#raid-a-disk-dies). Then read [Backups](#backups-the-copy-that-saves-you). These three parts can save a company.
:::

## Why this matters

One of the two disks in a mirror dies. Nobody notices, because everything still works. Four months later
the second disk dies, and the data is gone. The mirror did its job. What was missing was a person who could
read one line in `/proc/mdstat`, and an alarm. This page shows what happens when storage fails, before it
happens to you.

## Objectives

After this page you can:

- read the state of a RAID and replace a dead disk
- go back to an earlier state with an LVM snapshot
- encrypt a disk and explain what this protects against
- repair a filesystem that does not mount
- limit how much space a user can use
- share a directory with NFS and explain `root_squash`

## Prerequisites

- [Storage](/linux/09-storage/), especially partitions, `fstab` and LVM

## Mental model

Storage in Linux is a stack. Each layer takes a block device from below and gives a new block device to
the layer above. No layer knows what the others do.

```mermaid
flowchart TB
  D1[Disk 1] --> R
  D2[Disk 2] --> R["RAID: /dev/md0<br/>survives a dead disk"]
  R --> L["LUKS: /dev/mapper/safe<br/>unreadable without a key"]
  L --> V["LVM: /dev/vg/data<br/>flexible size, snapshots"]
  V --> F["Filesystem: ext4 or XFS<br/>names, owners, quotas"]
  F --> N["NFS: the same files<br/>for other machines"]
```

You can leave out any layer. When something fails, `lsblk` shows your stack. Then check from the bottom to the top.

## In depth

### Practice disks

A **loop device** makes a file look like a disk:

```bash
sudo truncate -s 200M /var/tmp/disk1.img
sudo losetup -f --show /var/tmp/disk1.img
```

`-f` takes the first free loop device, and `--show` prints its name, for example `/dev/loop3`.
`sudo losetup -d /dev/loop3` removes it. Make four such disks of 200 MB. In the examples below they are called `/dev/loop31` to `/dev/loop34`. **Yours will have other numbers, so replace them.** Look at `losetup -l` if you are not sure.

One command that you will see often:

```bash
sudo dd if=/dev/zero of=FILE bs=1M count=100 status=progress
```

`dd` copies blocks. `if=` is the input file, and `/dev/zero` gives endless zeros. `of=` is the output file, `bs=` the size of one block, `count=` how many blocks, and `status=progress` shows how far it is (`status=none` shows nothing). It asks no questions. **With a disk in `of=`, everything on this disk is gone.** So read `of=` twice.

The tools: `sudo apt install mdadm lvm2 cryptsetup quota`.

**The whole stick, not a partition.** The image of an installation medium already contains a partition table and the boot part. So `dd` writes it to the whole stick: `of=/dev/sdb`, never `of=/dev/sdb1`. Otherwise the stick does not boot. And look three times at the name, because everything on this device is lost.

### RAID in plain words

You write an important letter by hand and make a copy. If one paper burns, you still have the other one. That is **RAID 1**. But if you write something wrong,
the copy has the same mistake. So RAID is not a backup. It only means: **the server continues when a disk dies**.

**RAID 5** uses the trick with the sum, from the picture above: 8 − 5 = 3. One missing number can always be calculated. Two missing numbers cannot. That is why RAID 5 survives one disk, and RAID 6,
with two different sums, survives two. The sum is called **parity**. The real calculation uses XOR and not addition, but the idea is the same.

There is a price. To change one number, RAID must also read the old sum and write a new one. One small write becomes two reads and two writes. So RAID 5 and 6 are slow for databases, and
RAID 10 is better there.

| Who does it? | Good | Bad |
| --- | --- | --- |
| Hardware controller | The operating system sees one disk | You need the tool of the maker to see a failed disk. Linux alone reports nothing |
| Linux (`md`, this page) | Works on every machine, and disks can move to another one | You must watch it yourself |
| Cloud disks | The provider already keeps copies | You normally need no RAID for safety |

**The names of the parts.** A **hot spare** is a disk that waits in the array with nothing to do. In `/proc/mdstat` it has an `(S)`. As soon as another disk fails, the rebuild onto the spare begins by itself, also at 3 o'clock at night. You add one with `mdadm --add` to an array that is already complete, or with `--spare-devices=1` when you create it.

**The write hole of RAID 5.** For one write, RAID 5 must change two disks: the data and the parity. If the power fails exactly between the two, they no longer fit together. Nobody notices. But if a disk dies later, the missing piece is calculated from a wrong parity, and the result is wrong data. The bitmap does not help here: it only makes the check after a crash shorter. What closes the hole is a **journal device** (`--write-journal`), a **PPL** (a small log of the parity on the disks), a controller with a battery, or ZFS. A UPS, a battery for the server, makes the case rare.

**The battery of a RAID controller.** A controller card has its own memory. It says "written!" as soon as the data is there, and writes it to the disks later. This is **write-back**, and it is fast. It is safe only because a battery (or a capacitor) keeps this memory alive if the power fails.

Is the battery broken? Then the controller switches to **write-through**: each write waits for the disks. Suddenly the database is slow, and no disk is at fault. Do not force write-back. A power cut would then destroy data that was already confirmed. Replace the battery.

### RAID: create a mirror

```console
$ sudo mdadm --create /dev/md0 --level=1 --raid-devices=2 /dev/loop31 /dev/loop32
$ cat /proc/mdstat
Personalities : [raid1]
md0 : active raid1 loop32[1] loop31[0]
      203776 blocks super 1.2 [2/2] [UU]
      [=>...................]  resync =  6.2% (12800/203776) finish=0.2min speed=12800K/sec
      bitmap: 1/1 pages [4KB], 65536KB chunk

unused devices: <none>
```

`--level=1` is a mirror, `--raid-devices=2` the number of disks, and then the disks follow. How to read the state:

| Part | Meaning |
| --- | --- |
| `Personalities : [raid1]` | The kinds of RAID that the kernel has loaded |
| `md0 : active raid1` | The array, its state and its level |
| `loop32[1] loop31[0]` | The members. The number is the place in the array. `(F)` after it means failed. `(S)` means spare, but only in an **active** array (see [below](#raid-a-disk-dies)) |
| `203776 blocks` | The usable size in KB |
| `super 1.2` | The format of the information that md writes on each disk |
| **`[2/2]`** | Two disks should be there, and two are there |
| **`[UU]`** | One letter for each disk. `U` is up, `_` is missing |
| `resync = 6.2%`, `finish`, `speed` | The mirror copies the first disk to the second one. You can already use it |
| `bitmap` | A list of the regions that were just written. After a crash, only these are compared, and not the whole disk |

Now use `/dev/md0` like any disk: `mkfs.ext4 /dev/md0`, then mount it.

**`not large enough to join array`.** Two disks with "4 TB" on the box differ by some megabytes. A new member must be at least as large as the space that is used on the others. So make the partitions for a RAID a little smaller than the disk from the beginning, for example by 100 MB.

**From one disk to a mirror, without a third disk.** Make a mirror with an empty place. The word `missing` stands for the disk that comes later:

```bash
sudo mdadm --create /dev/md0 --level=1 --raid-devices=2 missing /dev/sdc1
```

Then go on in this order:

1. Make the filesystem on `/dev/md0`, and copy the data.
2. Save the array, otherwise it may be called `/dev/md127` after the restart: `sudo mdadm --detail --scan | sudo tee -a /etc/mdadm/mdadm.conf`, and then `sudo update-initramfs -u`.
3. Write the UUID of the new filesystem into `/etc/fstab` (`sudo blkid /dev/md0`), not the name `/dev/md0`.
4. Restart. Check with `findmnt` that the mirror is really mounted, and that the copy is complete.
5. Only then give it the old disk: `sudo mdadm /dev/md0 --add /dev/sdb1`. **This overwrites the old disk.**

This way is for a disk with data. A system disk also needs a boot loader on the new disk.

### RAID: a disk dies

```scene
title A dead disk, a new one, and nobody has to stop
s server 0,0.7 "Cash desk" "works on"
a disk 60,0 "Disk 1" "healthy"
b bad 100,0 "Disk 2" "dead"
c disk 60,1.4 "Disk 3" "new"
step Disk 2 dies. `/proc/mdstat` shows `[U_]`. The cash desk notices nothing. | s>a "read, write" blue | hi b
step You take the dead one out and add a new one. | | hi c
step The mirror copies everything onto it. This is the dangerous time: if disk 1 dies now, all is lost. | a>c "copy" orange | hi a,c
step `[UU]`. Both are there again. **Now** you may sleep. | s>a green ; s>c green | hi a,c
```

Linux can do this while everything runs. The box must be able to do it, too: servers have slots at the front, from which you pull a disk. In a small machine such as beans, the disks sit inside the case. It must be switched off to change one.

We mark one disk as broken. A real disk does this by itself after errors.

```console
$ sudo mdadm /dev/md0 --fail /dev/loop32
$ cat /proc/mdstat
md0 : active raid1 loop32[1](F) loop31[0]
      203776 blocks super 1.2 [2/1] [U_]
```

`(F)` means failed. **`[U_]` is the sign to remember**: one disk is missing. The files are still there, and
programs notice nothing. That is why nobody looks.

Replace the disk in three steps:

```console
$ sudo mdadm /dev/md0 --remove /dev/loop32
mdadm: hot removed /dev/loop32 from /dev/md0
$ sudo mdadm /dev/md0 --add /dev/loop33
mdadm: added /dev/loop33
$ cat /proc/mdstat
md0 : active raid1 loop33[2] loop31[0]
      203776 blocks super 1.2 [2/2] [UU]
```

`sudo mdadm --detail /dev/md0` shows more, for example `State : clean` and the role of each disk.

On a real server, also do this:

- **Before you pull a disk, be sure which one it is.** `ls -l /dev/disk/by-id/` shows the serial numbers, which are also printed on the disks. Pulling the healthy one ends the array.
- Create the same partitions on the new disk first. If you boot from the mirror, install the boot loader on it too: on a BIOS machine `sudo grub-install /dev/sdc`, the whole disk and not a partition. On a UEFI machine, the second disk needs its own EFI partition with a copy of the files ([Boot](/linux/10-boot/#repair-from-a-rescue-system)). Test it: start the machine once with the first disk unplugged.
- Save the array: `sudo mdadm --detail --scan | sudo tee -a /etc/mdadm/mdadm.conf`, and then build the [initramfs](/linux/10-boot/#the-initramfs) again, because the early boot reads this file too: `sudo dracut --force`. (The older command `sudo update-initramfs -u` does the same on Ubuntu. On our slow test machine, it took six minutes.)
- Set `MAILADDR` in `mdadm.conf`, or watch `/proc/mdstat` with your monitoring.
- Let the monthly check run. It reads all blocks and finds bad ones **before** you need them.

**Why RAID 5 is risky with large disks:** after one disk has failed, the array must read all the other
disks completely to build the new one. That takes many hours, and one more failure in this time ends it.
Use RAID 6 or RAID 10 for large disks.

**Add a disk and get more space.** A RAID 5 of three disks can become one of four, while everybody works. First add the disk (it is a spare then), and after that let the array grow:

```console
$ sudo mdadm /dev/md7 --add /dev/loop3
mdadm: added /dev/loop3
$ sudo mdadm --grow /dev/md7 --raid-devices=4 --backup-file=/var/tmp/bk
mdadm: Need to backup 3072K of critical section..
$ cat /proc/mdstat
md7 : active raid5 loop3[4] loop2[3] loop1[1] loop0[0]
      405504 blocks super 1.2 level 5, 512k chunk, algorithm 2 [4/4] [UUUU]
      [==>..................]  reshape = 12.5% (25600/202752) finish=0.2min speed=12800K/sec
```

**Reshape** means: all data is laid out again over four disks. With big disks this takes many hours. The backup file must lie on **another** disk; it holds the piece that is just being moved. When it is ready, make the filesystem bigger with `resize2fs`.

**Who sends the mail when a disk dies?** `mdadm --monitor` does, started by `mdmonitor`. An alarm that nobody has tested is no alarm:

```bash
sudo mdadm --monitor --scan --test --oneshot      # sends a test mail for each array
```

**One slow disk makes all slow.** The array waits for its slowest member. A disk that is only slow is **not** thrown out; md does this only after errors. Look for it with `iostat -x`. `UNC` in `dmesg` means a sector that cannot be read. Exchange the disk while it still lives, so that you never lose the protection:

```bash
sudo mdadm /dev/md0 --add /dev/sde1
sudo mdadm /dev/md0 --replace /dev/sdc1 --with /dev/sde1
```

**Many disks "die" in the same minute.** This is almost never true. They share something: a controller, a cable, a power supply. Stop, repair this part, and put the array together again from what is written on the disks:

1. `sudo mdadm --examine /dev/sd[b-e]1 | grep -E 'Events|Role'`. Each disk counts its changes. If the numbers under `Events` are equal or almost equal, the data fits together.
2. `sudo mdadm --stop /dev/md0`
3. `sudo mdadm --assemble --force /dev/md0 /dev/sd[b-e]1`
4. Mount it read-only and look before you use it.

**Never use `--create` for a rescue.** It writes a new description over the old one. If the order of the disks or one small setting is different, everything is lost.

**Two speed limits.** Besides `speed_limit_max`, there is `dev.raid.speed_limit_min` (default 1000 KB per second for each disk). The rebuild gets at least this much, even if the users need the disk.

**`mismatch_cnt` is not zero.** After a check, this number says how many sectors differ between the disks. On a RAID 1 with swap this can be harmless: a page can change while it is written to both. `echo repair` instead of `check` makes the halves equal again, but md does not know which one was right. It simply takes one.

**Take a disk out of a running server.** First remove it from the array, or unmount it. Then tell the kernel to let go of it, and only then pull it out:

```bash
echo 1 | sudo tee /sys/block/sdf/device/delete      # sdf disappears from lsblk
```

For a USB disk, `udisksctl power-off -b /dev/sdf` does the same and also switches the power off.

**All members are `(S)`.** After a boot, `/proc/mdstat` can show this:

```text
md0 : inactive loop0[0](S)
```

`inactive` means: found, but not started, for example because a member is missing. In this state, there is an `(S)` behind **every** member. It does not mean "spare disk" here. If enough members are there, start the array anyway. We took one half of a mirror:

```console
$ sudo mdadm --stop /dev/md0
$ sudo mdadm --assemble --run /dev/md0 /dev/loop0
```

After that, it was active with `[2/1] [U_]`: it runs on one of two disks. Now add the second one. Do not take `--force` lightly. It also accepts a member whose data is a little older.

**Larger disks for the same array.** Replace the members one after the other, and wait each time until the array is complete again. Then:

```bash
sudo mdadm --grow /dev/md0 --size=max     # use the whole size of the new disks
sudo pvresize /dev/md0                    # if LVM is on it
sudo lvextend -r -l +100%FREE vg0/data    # -r: grow the filesystem, too
```

(If the members are partitions, the partitions must be larger first.) After `--size=max`, md copies the new part to all members. `/proc/mdstat` shows how far it is.

Does `mdadm` refuse because of a **bitmap**? This is a small list of the places that were just written, and it makes a repair after a crash faster. Our version grew the array with it. The manual page says that some arrays need it to be removed first: `sudo mdadm --grow /dev/md0 --bitmap=none`, then the new size, and at the end `--bitmap=internal`.

**Why is `--replace` better than `--fail`?** With `--replace`, the old disk goes on working until the new one is ready. Its data is copied directly, and only what it cannot read any more comes from the other disks. With `--fail`, the old disk is out at once, and during the whole rebuild you have no protection.

### Is the disk dying? SMART

Disks count their own errors. *(Not tested here, because a virtual machine has no real disk.)*

```bash
sudo apt install smartmontools
sudo smartctl -H /dev/sda           # the disk's own verdict
sudo smartctl -a /dev/sda           # all values
sudo smartctl -t short /dev/sda     # start a self-test, about 2 minutes. -t long reads the whole disk
```

The table of values has these columns:

| Column | Meaning |
| --- | --- |
| `ID#`, `ATTRIBUTE_NAME` | Which value |
| `VALUE`, `WORST`, `THRESH` | A grade from the maker. High is good. If `VALUE` falls to `THRESH`, the disk calls itself broken. Hard to compare between makers |
| `TYPE` | `Pre-fail`: important. `Old_age`: normal wear |
| `WHEN_FAILED` | `-` is good |
| **`RAW_VALUE`** | The real count. **Look here** |

| Value | What it means in plain words |
| --- | --- |
| `Reallocated_Sector_Ct` | So many places were bad, and the disk uses reserve places instead |
| `Current_Pending_Sector` | So many places cannot be read at the moment. The data there may be lost |
| `Offline_Uncorrectable` | So many places could not be repaired |
| `UDMA_CRC_Error_Count` | Errors on the way to the disk: often **the cable**, not the disk |
| `Power_On_Hours` | The age. 8760 hours are one year |

If one of the first three is not 0 **and grows**, replace the disk. For NVMe disks, the output is a plain list. Look at `Percentage Used` (100% means that the planned life is over), `Available Spare`, and `Media and Data Integrity
Errors`. "PASSED" does not mean healthy: many disks die with it. Errors such as `I/O error` in `sudo dmesg`
count more. The service `smartd` checks the disks regularly and can send a mail.

**A test runs inside the disk.** `sudo smartctl -t long /dev/sda` comes back at once. The disk now tests itself and can still be used. Hours later, read the result with `sudo smartctl -l selftest /dev/sda`.

**Test regularly, and get a mail.** This line in `/etc/smartd.conf` does everything:

```text
/dev/sda -a -m admin@example.com -s (S/../.././02|L/../../6/03)
```

`-a` watches all values, and `-m` is the address for the mail. `-s` is the plan: `S` is the short test, every day at 02 o'clock. `L` is the long test, on day 6 of the week (Saturday) at 03 o'clock. The dots mean "any".

**Test the surface with `badblocks`.** Look at the letter before you press Enter:

| Command | What it does |
| --- | --- |
| `badblocks -sv` | Only reads. Harmless |
| `badblocks -nsv` | Writes, and puts the old content back. Only on an unmounted disk |
| `badblocks -wsv` | Overwrites **everything**. Only for an empty disk |

**Disks behind a RAID controller.** `/dev/sda` is then a disk that the controller invents. Ask for a real one with `smartctl -d megaraid,0 -a /dev/sda`; the number counts the disks. Or use the tool of the maker.

**Which file is on the bad sector?** On ext4 you can find it. Calculate: (sector minus the beginning of the partition) divided by 8 is the block, because a block has 8 sectors. Then:

```bash
sudo debugfs -R 'icheck 123456' /dev/sda1     # block to inode
sudo debugfs -R 'ncheck 7890' /dev/sda1       # inode to name
```

When this sector is written again, the disk takes a reserve sector for it. The old content is lost, so bring the file back from the backup.

**Cheap disks in a RAID.** A desktop disk tries for minutes to read a bad sector. The kernel waits only 30 seconds, resets it, and md throws the disk out. Disks for servers give up after 7 seconds and let the RAID deliver the data. `sudo smartctl -l scterc,70,70 /dev/sda` sets these 7 seconds, if the disk can do it (the unit is a tenth of a second).

*The SMART commands were not run by us: a virtual machine has no real disk.*

**For NVMe disks**, there is also the package `nvme-cli`:

| Command | Shows |
| --- | --- |
| `sudo nvme list` | All NVMe disks |
| `sudo nvme smart-log /dev/nvme0` | Temperature, wear (`percentage_used`), spare blocks, errors |
| `nvme format` | Nothing. It **erases** the disk. Only so that you know it |

**A disk in a USB case.** The small chip in the case stands between you and the disk. `sudo smartctl -d sat -a /dev/sde` asks it to hand the question on. (`sat` is the name of the translation from USB to SATA.)

*We did not run these commands, because our machine has only virtual disks.*

**Is SMART switched on?** `sudo smartctl -i /dev/sdb` has two lines, `SMART support is: Available` and `SMART support is: Enabled`. `sudo smartctl -s on /dev/sdb` switches it on.

**Read the list of the tests** (`sudo smartctl -l selftest /dev/sdb`):

| Column | Example | Meaning |
| --- | --- | --- |
| `Status` | `Completed: read failure` | The test met a place that cannot be read, and stopped there |
| `Remaining` | `70%` | This part of the disk was **not** tested |
| `LBA_of_first_error` | `182736` | The number of the bad sector |

The short test looks at the electronics and only at a small part of the surface. So it can pass on a disk on which the long test fails. After a `read failure`, save the data and replace the disk.

**Does the mail of `smartd` arrive?** Add `-M test` to the line in `/etc/smartd.conf` and restart the service. It sends a test mail at once. Then take the word out again. If nothing comes: is there a program for mail? And is there a line `DEVICESCAN` above yours? `smartd` ignores everything after it.

*We did not run these commands, because our test machine has no real disk.*

### LVM snapshots: go back in time

```scene
title A snapshot copies nothing, until something changes
p gear 0,0.7 "Program" "writes"
v disk 50,0.7 "Volume" "today"
s clock 100,0.7 "Snapshot" "yesterday"
step You make a snapshot of 100 GB. It takes less than a second, because **nothing** is copied. | | hi s
step A program wants to change a page. Wait! First, the **old** page is put into the snapshot. | v>s "old page" orange | hi s
step Only then is the new page written. | p>v "new page" blue | hi v
step If you look into the snapshot, you see the old page from there, and all others from the volume. A picture of yesterday. | v>s "unchanged pages" gray | hi s
```

A snapshot keeps the state of a volume at one moment. This is useful before an upgrade.

First we need a volume with one file on it. This makes a volume group `vgx` from one of the practice disks (take the name that `losetup` gave you):

```bash
sudo pvcreate /dev/loop20
sudo vgcreate vgx /dev/loop20
sudo lvcreate -L 100M -n data vgx
sudo mkfs.ext4 -q /dev/vgx/data
sudo mkdir -p /mnt/r
sudo mount /dev/vgx/data /mnt/r
echo v1 | sudo tee /mnt/r/f
```

```console
$ cat /mnt/r/f
v1
$ sudo lvcreate -s -L 20M -n snap /dev/vgx/data
$ echo v2 | sudo tee /mnt/r/f
```

`-s` means snapshot, and `-L 20M` is the space for **changes**. What happened with the block of file `f`?

1. We created the snapshot. Nothing was copied, so it took no time.
2. We changed the file. **Before** LVM wrote the new block, it copied the old one into the space of the snapshot.
3. The snapshot shows the old block, and the volume the new one.

```console
$ sudo mount -o ro /dev/vgx/snap /mnt/s
$ cat /mnt/s/f
v1
$ sudo lvs
  LV   VG  Attr       LSize   Pool Origin Data%
  data vgx owi-aos--- 100.00m
  snap vgx swi-aos---  20.00m      data   0.08
```

How to read `lvs` now: the first letter of `Attr` is `o` for the **origin** (the original volume) and `s` for the **snapshot**. `Origin` says of which volume it is a snapshot. The `s` in place 7 says that the kernel uses its snapshot code for this volume.
**`Data%` shows how full the space for changes is.** At 100% there is no place for the next old block, and the snapshot becomes useless. We tried it: a snapshot of 20 MB, and then 30 MB of new data:

```console
$ sudo dd if=/dev/urandom of=/mnt/r/big bs=1M count=30 status=none
$ sudo lvs
  LV   VG  Attr       LSize   Pool Origin Data%
  data vgx owi-aos--- 100.00m
  snap vgx swi-I-s---  20.00m      data   100.00
$ sudo dmesg | tail -1
device-mapper: snapshots: Invalidating snapshot: Unable to allocate exception.
```

The `I` in place 5 means **invalid**. The original volume is fine, but you cannot go back any more. So make a snapshot large enough for all changes until you delete it, and watch it. `sudo lvextend -L +20M vgx/snap` enlarges it in time.

**A copy of an XFS filesystem has the same UUID.** This is true for a snapshot and for a cloned disk. XFS refuses to mount two with the same number. The message on the screen does not help, but the kernel says the reason:

```console
$ sudo mount /dev/loop1 /mnt/b
mount: /mnt/b: wrong fs type, bad option, bad superblock on /dev/loop1, missing codepage or helper program, or other error.
$ sudo dmesg | tail -1
XFS (loop1): Filesystem has duplicate UUID 120c0f77-c4b6-46e5-a845-248a26b0e21e - can't mount
$ sudo mount -o nouuid /dev/loop1 /mnt/b
$ sudo umount /mnt/b
$ sudo xfs_admin -U generate /dev/loop1
Clearing log and setting UUID
writing all SBs
new UUID = 0ac9fb1e-cc66-4e31-97ac-7b5bba49bedf
$ sudo mount /dev/loop1 /mnt/b
```

`nouuid` is for a short look. `xfs_admin -U generate` gives the copy its own number for good (it must be unmounted). ext4 mounts both without a word, and that is a trap of its own: a line with `UUID=` in `/etc/fstab` can take the **copy** at the next boot, and you work on old data. For ext4, `sudo tune2fs -U random /dev/loop1` gives a new number.

To go back, unmount both and merge the snapshot into the volume:

```console
$ sudo umount /mnt/r /mnt/s
$ sudo lvconvert --merge /dev/vgx/snap
  Merging of volume vgx/snap started.
  vgx/data: Merged: 100.00%
$ sudo mount /dev/vgx/data /mnt/r
$ cat /mnt/r/f
v1
```

**And the root filesystem?** It cannot be unmounted while the system runs. LVM then postpones the work:

```console
$ sudo lvconvert --merge zg/before
  Delaying merge since origin is open.
  Merging of snapshot zg/before will occur on next activation of zg/root.
$ sudo lvs -a zg
  LV       VG Attr       LSize   Pool Origin Data%  Meta%  Move Log Cpy%Sync Convert
  [before] zg Swi-a-s---  52.00m      root   12.09
  root     zg Owi-aos--- 100.00m
```

The capital letters `S` and `O` mean "will be merged". The next activation is the next start of the machine, so: `sudo reboot`. After it, the old state is there, and the snapshot is gone. We tested this with a normal volume by switching it off and on. Two warnings for the root filesystem: **everything** that was written after the snapshot is lost, also logs and data. And `/boot` is often a separate partition outside of LVM. After a kernel update, the old root then has no modules for the new kernel, so choose the old kernel in GRUB.

If you want to **keep** the change instead, delete the snapshot with `sudo lvremove /dev/vgx/snap`.
A forgotten snapshot makes each write slower. For a database, a snapshot has the state "as after a power
failure". The database can normally repair that, but its own backup tool is safer.

**Freeze for a moment.** A storage system can make its own snapshot, from outside. The filesystem must be in order at this moment:

```bash
sudo fsfreeze -f /srv/data      # write everything out, stop all new writes
# ... take the snapshot in the storage system ...
sudo fsfreeze -u /srv/data      # go on
```

If `-u` never comes, all programs that write there hang in state D. So never freeze the root filesystem by hand. (An LVM snapshot does this by itself.)

**A copy of a disk on the same machine.** LVM then finds two disks with the same numbers and refuses to work. `sudo vgimportclone -n vgcopy /dev/sdc` gives the copy new numbers and a new name.

**Move a volume group to another server:**

| Step | Where | Command |
| --- | --- | --- |
| 1 | Old server | `sudo umount /srv/data` |
| 2 | Old server | `sudo vgchange -an vg0` (`-an`: active, no) |
| 3 | Old server | `sudo vgexport vg0` (a mark: "on the move") |
| 4 | | Move the disks |
| 5 | New server | `sudo vgimport vg0` |
| 6 | New server | `sudo vgchange -ay vg0`, then mount |

On Red Hat 9 and later, LVM looks only at disks that it knows (they are listed in `/etc/lvm/devices/system.devices`). Make the foreign disks known **before** step 5: `sudo vgimportdevices vg0`. (We did not run this one.)

Is there already a `vg0` on the new server? Then the UUID says which one you mean: `sudo vgs -o vg_name,vg_uuid` shows it, and `sudo vgrename UUID vg1` gives it a new name.

**Careful with a new name for the group of the root disk.** After `vgrename`, the old name still stands in three places: in `fstab`, on the line of the kernel (`root=/dev/mapper/OLD-...`), and in the initramfs. If you restart now, the machine does not find its root disk. All three must be right **before** the restart:

1. Change the name in `/etc/fstab`.
2. Change the line of the kernel. On Ubuntu, `update-grub` usually fails at this moment (`failed to get canonical path`), because the disk is still mounted under its old name. So change the finished file by hand. `-i.bak` keeps a copy of it:

   ```bash
   sudo sed -i.bak 's#/dev/mapper/OLD-#/dev/mapper/NEW-#g' /boot/grub/grub.cfg
   ```

   On Red Hat, the old name also stands in `rd.lvm.lv=`:

   ```bash
   sudo grubby --update-kernel=ALL --remove-args="rd.lvm.lv=OLD/root" \
     --args="root=/dev/mapper/NEW-root rd.lvm.lv=NEW/root"
   ```

   Do the same for each other `rd.lvm.lv=` and for `resume=`. On both systems, also correct `/etc/default/grub`, and `/etc/kernel/cmdline` if it exists.
3. Build the initramfs of all kernels again: `sudo update-initramfs -u -k all`, or on Red Hat `sudo dracut -f --regenerate-all`.
4. Look for the old name: `sudo grep OLD /boot/grub/grub.cfg`, or `sudo grubby --info=ALL`. Only when nothing is left, restart. On Ubuntu, run `sudo update-grub` afterwards.

A `-` inside of a name is written as `--` below `/dev/mapper`. Have a rescue system ready. *We did not run these steps.*

### Encrypt a disk with LUKS

```guess
? You encrypted a disk of 4 TB. Now you want another password. How long does this take?
- About ten hours, everything must be encrypted again
+ About two seconds
- It is not possible
! Your password never encrypts the disk. It only opens a small safe, and in this safe lies the real key. You change the lock of the safe, and the 4 TB stay as they are.
```

```console
$ sudo cryptsetup luksFormat /dev/loop34
$ sudo cryptsetup open /dev/loop34 safe
$ lsblk /dev/loop34
NAME     MAJ:MIN RM  SIZE RO TYPE  MOUNTPOINTS
loop34     7:34   0  200M  0 loop
└─safe   252:0    0  184M  0 crypt
$ sudo mkfs.ext4 /dev/mapper/safe
```

1. `luksFormat` **destroys all data** on the disk and asks for a passphrase. It creates a random key for the data, and stores it encrypted in the header.
2. Your passphrase only opens this key. That is why you can change the passphrase without encrypting the disk again.
3. `open` creates `/dev/mapper/safe`. What you write there arrives encrypted on the disk.
4. The first 16 MB are the header. So the new device is a little smaller.

**A picture for the two keys:** the real key lies in a small safe, and your passphrase opens the safe. You can have several safes (up to 32 **key slots**) with the same key inside, each with another
passphrase: one for you, one in the vault of the company, one in the TPM chip. To take away somebody's access, destroy one safe. The data does not change.

```console
$ sudo cryptsetup status safe
/dev/mapper/safe is active.
  type:    LUKS2
  cipher:  aes-xts-plain64
  keysize: 512 [bits]
  key location: keyring
  device:  /dev/loop34
  sector size:  512 [bytes]
  offset:  32768 [512-byte units] (16777216 [bytes])
  size:    376832 [512-byte units] (192937984 [bytes])
  mode:    read/write
```

`cipher` is the method: AES in the mode for disks. `keysize` is 512 because this mode uses two keys of 256 bits. `offset` is where the data starts, after the 16 MB header. `size` is the usable part.

How many keys can open it, and which? `luksDump` shows the header (shortened):

```console
$ sudo cryptsetup luksDump /dev/loop34
...
Data segments:
  0: crypt
	offset: 16777216 [bytes]
	cipher: aes-xts-plain64
...
Keyslots:
  0: luks2
	Key:        512 bits
	PBKDF:      argon2id
	Time cost:  4
	Memory:     65536
	Salt:       7c 09 e7 3b 6c 60 cf 6a ...
  1: luks2
	Key:        512 bits
	PBKDF:      argon2id
...
```

| Line | Meaning |
| --- | --- |
| `Keyslots`: `0`, `1` | Each number is one passphrase or key file. Two people can have two different ones |
| `PBKDF: argon2id` | A slow calculation that needs much memory, on purpose. For you, one attempt takes a second. For an attacker who tries millions, this is very expensive |
| `Time cost`, `Memory` | How slow, and how many KB it needs |
| `Salt` | A random value that is mixed in, so that the same passphrase gives another result on each disk |

When somebody leaves the team, remove their key: `sudo cryptsetup luksKillSlot /dev/loop34 1` deletes slot 1 and asks for a passphrase that stays. `luksRemoveKey` does the same, but asks for the passphrase that should go. **If you delete the last one, nobody can open the disk again.**

```bash
sudo cryptsetup status safe                                   # is it open, and with which cipher?
sudo cryptsetup luksDump /dev/loop34                          # header and key slots
sudo cryptsetup luksAddKey /dev/loop34                        # a second passphrase
sudo cryptsetup luksHeaderBackup /dev/loop34 --header-backup-file header.img
sudo cryptsetup close safe
```

If the header is damaged, **all data is lost**, even with the correct passphrase. Keep a backup of the
header in a safe place.

| Encryption of a disk protects against | It does not protect against |
| --- | --- |
| A stolen server or laptop that is off | An attacker on the running system |
| Data on a disk that you send back or throw away | `rm`, ransomware, a stolen backup |

**Open it at boot.** Two files work together:

```text
# /etc/crypttab
# name   device                                      key    options
safe     UUID=574a5d0a-0bde-450f-b44d-5e7ef77140b2   none   luks

# /etc/fstab
/dev/mapper/safe  /srv/safe  ext4  defaults,nofail  0 2
```

`name` is the name after opening, so it appears as `/dev/mapper/safe`. `device` is the encrypted partition. `none` means "ask for the passphrase"; a path there is a key file. The server then waits for a person at each boot. There are two ways around this. A **TPM** is a chip on the mainboard that keeps a key and gives it only to this machine in an unchanged state: `systemd-cryptenroll` stores a key in it. `clevis` can ask a server in your network. *(These boot settings come from the manuals. They were not tested here.)*

**TRIM through the encryption.** A filesystem can tell the SSD which blocks are free ([TRIM](#trim-tell-the-disk-what-is-free)). LUKS stops this by default. The option `discard` in `/etc/crypttab` lets it through. The price: a person who holds the disk can see **which blocks are free**, so how full it is, and sometimes which filesystem it has. They still cannot read any data. Most people accept this.

**Open it with a file instead of a passphrase.** For a second disk, this is comfortable: the machine starts without a question.

```bash
sudo dd if=/dev/urandom of=/root/data.key bs=512 count=8
sudo chmod 400 /root/data.key
sudo cryptsetup luksAddKey /dev/sdb1 /root/data.key     # asks for an old passphrase
```

Then write the path into the third column of `/etc/crypttab`. Think about it: whoever steals the whole server also has the file. It protects only if the root disk is encrypted too.

**Make it bigger.** The encryption is one more layer, and each layer must grow, from the outside to the inside:

```bash
sudo lvextend -L +10G vg0/data
sudo cryptsetup resize data
sudo resize2fs /dev/mapper/data
```

**Encrypted swap.** This line in `/etc/crypttab` takes a new random key at every start:

```text
swap  /dev/vg0/swap  /dev/urandom  swap
```

After a restart, nobody can read the old swap, not even you. So hibernation, which saves the memory there, is impossible.

**A server in another building.** Who types the passphrase after a restart? There are three ways:

| Way | How | If somebody steals the server |
| --- | --- | --- |
| An SSH server in the initramfs | A tiny SSH server runs very early. You log in and type the passphrase. The package `dropbear-initramfs` needs initramfs-tools. With dracut (the default on 26.04 and on Red Hat) you need a dracut module such as `dracut-sshd`. Test it on a machine that you can reach | Safe |
| TPM | A chip in the machine gives the key if the boot was not changed | The disk alone is safe. The **whole** server opens itself |
| Clevis with Tang | The machine asks a server in your network | Safe, as soon as it is outside your network |

**The TPM no longer opens after an update.** The chip measures the boot in registers, called **PCRs**. PCR 7, for example, holds the state of Secure Boot. The key is bound to these values. If they change, type the passphrase, and bind the key again:

```bash
sudo systemd-cryptenroll --wipe-slot=tpm2 --tpm2-device=auto /dev/sda3
```

**A disk that already has data.** `luksFormat` would destroy everything. But LUKS can also encrypt a disk where it is. It needs some free space for its header, so the filesystem must become smaller first. **Make a backup before.** The example is an ext4 on `/dev/sdb1` with 100 GiB:

```bash
sudo umount /dev/sdb1
sudo e2fsck -f /dev/sdb1                                   # check it first
sudo resize2fs /dev/sdb1 99G                               # smaller by at least 32 MB
sudo cryptsetup reencrypt --encrypt --reduce-device-size 32M /dev/sdb1
sudo cryptsetup open /dev/sdb1 secret
sudo resize2fs /dev/mapper/secret                          # as large as possible again
sudo mount /dev/mapper/secret /srv/data
```

We did this with a small practice disk, and all files were still there. XFS cannot be made smaller, so this way does not work for it.

**Before the next restart, change two files.** `/etc/crypttab` needs a line for `secret`, with the UUID from `sudo cryptsetup luksUUID /dev/sdb1`. And the line in `/etc/fstab` must name the opened device, `/dev/mapper/secret`. If the first one is missing, nobody opens the disk, and the boot stops.

**Does it make the disk slow?** Nearly every CPU today can calculate AES in hardware. Then `aes` is in the output of `lscpu`. `cryptsetup benchmark` measures how many MiB per second your CPU can encrypt. You notice the cost only with very fast NVMe disks, or if the CPU has no `aes`.

**The key file does not work.** A key file counts byte for byte. `echo secret > key` writes a line end after the word, and this belongs to the key now. But if you **type** the password, the Enter does not count. So the two are different. Write the file without a line end: `printf '%s' 'secret' > key`.

**An encrypted disk that can be missing**, for example a USB disk. It needs `nofail` in **both** files: in column 4 of `/etc/crypttab` and in the options of `/etc/fstab`. If it is missing in one of them, the boot waits for the disk. `noauto` means: do not open it at the boot at all.

**Is the password right? Without opening anything:** `sudo cryptsetup open --test-passphrase /dev/sda3` ends with 0 if it is. `--key-slot 2` tests only this slot, and `-v` says which slot fitted.

**LUKS1 and LUKS2.** The second version makes guessing much more expensive (`argon2id`). It keeps a second copy of the header, and can unlock with a TPM or a security key. But many builds of GRUB cannot open it completely. So `/boot` stays unencrypted, or it uses LUKS1.

**What the encryption does not protect.** It protects your **data** when the disk is stolen. It does not protect the **start**. The files in `/boot` are open. A person who is alone with your machine for ten minutes could change them, so that they write down your password the next time (*evil maid*, the bad chambermaid in the hotel). Secure Boot alone does not notice a changed initramfs, because normally nobody has signed it. What helps:

- A *unified kernel image*: kernel and initramfs in **one** signed file.
- A TPM that gives the key only to an unchanged system, together with a PIN.
- A password for the firmware.
- Not leaving the machine alone.

### Repair a filesystem

We overwrote the start of an ext4 filesystem. Now it does not mount:

```console
$ sudo mount /dev/loop32 /mnt/r
mount: /mnt/r: wrong fs type, bad option, bad superblock on /dev/loop32, missing codepage or helper program, or other error.
$ sudo e2fsck -y /dev/loop32
/dev/loop32: ***** FILE SYSTEM WAS MODIFIED *****
$ sudo mount /dev/loop32 /mnt/r
```

The **superblock** is the first page of the book: size, number of files, state. ext4 keeps copies of it,
and `e2fsck` used one of them.

Before you do this on real data, follow this order:

1. **Unmount it.** Repairing a mounted filesystem destroys it. For the root filesystem, use the rescue mode or a live system.
2. **Look at the disk.** If `sudo dmesg` shows `I/O error`, copy the disk to a healthy one first. The tool is `ddrescue`.
3. **Test without changes:** `sudo e2fsck -n /dev/X`.
4. Then repair: `sudo e2fsck -f /dev/X`. `-y` answers yes to all questions.
5. Look into `lost+found`. Files without a name are there, and their name is their inode number.

`e2fsck` works in five steps, and prints them:

```console
$ sudo e2fsck -fn /dev/labx/d
Pass 1: Checking inodes, blocks, and sizes
Pass 2: Checking directory structure
Pass 3: Checking directory connectivity
Pass 4: Checking reference counts
Pass 5: Checking group summary information
/dev/labx/d: 12/25600 files (8.3% non-contiguous), 2678/25600 blocks
```

1. Does each inode make sense, and does no block belong to two files?
2. Are the entries in the directories correct?
3. Can every directory be reached from the top?
4. Is the number of names of each file correct?
5. Do the counters of free space agree?

The last line is the result: 12 of 25600 inodes and 2678 of 25600 blocks are used. The percentage is the part of files that lie in more than one piece. `-f` means "check even if it looks clean".

For XFS, the command is `sudo xfs_repair -n /dev/X` to test, and without `-n` to repair. It has seven phases, and ends the test with
`No modify flag set, skipping filesystem flush and exiting.` If it asks you to replay the log, mount and unmount the filesystem once first. The option `-L` throws the log away, and with it the last changes. Use it only when nothing else works.

| | ext4 | XFS |
| --- | --- | --- |
| Grow | `resize2fs /dev/X`, also mounted | `xfs_growfs /mountpoint`, only mounted |
| Shrink | Yes, unmounted | Not in practice. Copy to a smaller one |
| Number of inodes | Fixed at creation | Grows as needed |
| Typical use | Ubuntu, Debian | Red Hat, very large files and disks |

ext4 reserves 5% of the space for root, so that a full disk does not stop the system. On a data disk of
10 TB, this is 500 GB. `sudo tune2fs -m 1 /dev/X` reduces it to 1%.

**The superblock is broken.** `Bad magic number in super-block` means that the first page of the book is unreadable. ext4 keeps copies. `mkfs.ext4 -n` tells you where they are. `-n` means "do not do it, only show":

```console
$ sudo mkfs.ext4 -n /dev/loop0
...
Superblock backups stored on blocks:
        32768
$ sudo e2fsck -b 32768 /dev/loop0
```

Be careful to type the `-n`. `sudo dumpe2fs /dev/loop0 | grep -i superblock` shows the same, if the first page is still readable.

**Repair only the safe things.** `e2fsck -p` (*preen*) corrects what is surely right and stops at everything else. The boot uses it.

**Exit codes for scripts.** They are added together if several are true:

| Code | Meaning |
| --- | --- |
| 0 | No errors |
| 1 | Errors were found **and corrected**. Also a success |
| 2 | Corrected, but restart the machine |
| 4 | Errors are left |
| 8 | The check itself failed |

**The root filesystem** cannot be checked while it is in use. Add `fsck.mode=force` to the line of the kernel once. `fsck.repair=yes` answers all questions with yes. Without `force`, a filesystem that is marked as clean is not really checked.

**The backup tool of XFS.** `xfsdump` saves a mounted XFS, with all rights and attributes. `xfsrestore` brings it back:

```bash
sudo xfsdump -l 0 -L full -M m1 -f /backup/x.dump /srv/data      # level 0: everything
sudo xfsdump -l 1 -L inc -M m2 -f /backup/x1.dump /srv/data      # level 1: only what is new since level 0
sudo xfsrestore -t -f /backup/x.dump                             # list
sudo xfsrestore -r -f /backup/x.dump /restore                    # first the full one,
sudo xfsrestore -r -f /backup/x1.dump /restore                   # then the next level
```

`-l` is the level, from 0 to 9. `-L` and `-M` are labels for the session and the medium, and without them it asks. `-r` is for a chain of backups. It leaves the directory `xfsrestorehousekeepingdir` in `/restore`, with its notes about the chain. Delete it after the last level, not before. (A very old command, `xfs_check`, is gone. Use `xfs_repair -n`.)

**Two messages you may see:**

| Message | Meaning and next step |
| --- | --- |
| `Structure needs cleaning` | The inner order of ext4 or XFS is damaged. Read `dmesg`, unmount, then `e2fsck` or `xfs_repair` |
| `Corruption of in-memory data detected. Shutting down filesystem` | XFS has found something wrong and has switched **itself** off, so that the damage cannot grow. Now even `ls` gives `Input/output error`. This does not prove a dead disk |

For the second one: stop the services, unmount, mount once and unmount again. (This plays the journal.) Then `sudo xfs_repair -n` only looks, and `sudo xfs_repair` repairs. If it comes back, test the memory with memtest86+, update the kernel, and check the controller.

### Quotas: a limit for each user

```console
$ sudo mkfs.ext4 -O quota /dev/loop32
$ sudo mount -o usrquota /dev/loop32 /mnt/r
$ sudo setquota -u student 5M 10M 0 0 /mnt/r
$ sudo chown student /mnt/r           # so that student may write there
$ dd if=/dev/zero of=/mnt/r/big bs=1M count=20
dd: IO error: Disk quota exceeded
$ sudo repquota /mnt/r
                        Space limits                File limits
User            used    soft    hard  grace    used  soft  hard  grace
----------------------------------------------------------------------
root      --     20K      0K      0K              2     0     0
student   +-  10240K   5120K  10240K  7days       1     0     0
```

In `repquota`, `used` is what the user has now, `soft` and `hard` are the limits, and `grace` is the time that is left. The same four columns follow for the number of files.

**On a filesystem that already has data.** `-O quota` when formatting switches on the counting, and `usrquota` at the mount switches on the limits for users. For an existing ext4 filesystem, unmount it and add the counting later:

```bash
sudo umount /srv/data
sudo tune2fs -O quota /dev/vg0/data
sudo mount -o usrquota,grpquota /dev/vg0/data /srv/data
```

Then write `usrquota,grpquota` into the options in `fstab`. `grpquota` counts for groups: `sudo setquota -g dev 5G 6G 0 0 /srv/data` and `sudo repquota -g -s /srv/data`. XFS has quotas built in, and needs only the mount options `uquota` and `gquota`.

The four numbers of `setquota` are: soft and hard limit for space, then soft and hard limit for the number
of files. `0` means no limit.

- The **hard** limit cannot be passed by normal users. Root is not stopped by it.
- The **soft** limit can be passed for the grace time, here 7 days. After that, it works like a hard limit.
- The first `+` in `+-` says that the user is over the soft limit for space.

So "I cannot write, but `df` shows free space" has one more possible reason: a quota. The error text says so.
On 26.04, the quota tools also print `Cannot stat() mounted device tmpfs`. You can ignore this.

**Edit in an editor, and copy.** `sudo edquota -u anna` opens the limits of Anna in an editor. `sudo edquota -p anna user1 user2` gives the same limits to others.

**On XFS**, quotas belong to the filesystem itself. Switch them on with a mount option. A remount is not enough: unmount completely and mount again.

```console
$ sudo mount -o uquota /dev/sdb1 /mnt/q
$ sudo xfs_quota -x -c 'limit bsoft=5m bhard=6m student' /mnt/q
$ sudo xfs_quota -x -c 'report -h' /mnt/q
User quota on /mnt/q (/dev/sdb1)
                        Blocks
User ID      Used   Soft   Hard Warn/Grace
---------- ---------------------------------
root            0      0      0  00 [------]
student         0     5M     6M  00 [------]
```

`-x` is the expert mode, which may change things, and `-c` is the command. `bsoft` and `bhard` are the soft and the hard limit for the blocks.

**A limit for a directory, whoever writes.** XFS calls this a **project**. The directory gets a number:

```console
$ sudo mount -o prjquota /dev/sdb1 /mnt/q
$ echo "10:/mnt/q/alpha" | sudo tee -a /etc/projects
$ echo "alpha:10" | sudo tee -a /etc/projid
$ sudo xfs_quota -x -c 'project -s alpha' /mnt/q
$ sudo xfs_quota -x -c 'limit -p bhard=4m alpha' /mnt/q
$ dd if=/dev/zero of=/mnt/q/alpha/f bs=1M count=10
dd: IO error: No space left on device
```

`/etc/projects` says which directory has the number 10, and `/etc/projid` gives the number a name. Note the message: at the limit of a project, it says "no space left", although `df` for the whole disk shows a lot.

**What can a user see?** `quota -s` shows your own limits and how much you use (`-s`: in readable units). `repquota` (all users) and `edquota` (change) are for root.

**Root can bring a user over the limit.** The blocks count for the **owner** of a file, no matter who writes. Here root wrote into a file of `student`, who has a hard limit of 2,000 KB:

```console
$ quota -s
Disk quotas for user student (uid 1000):
     Filesystem   space   quota   limit   grace   files   quota   limit   grace
     /dev/loop0   5000K*  1000K   2000K   7days       1       0       0
$ echo x > /mnt/q/b
bash: echo: write error: Disk quota exceeded
```

`space` is what the user has now, `quota` the soft limit, `limit` the hard limit, and `grace` the time that is left. The same four columns then come again for the number of files. The `*` says that the user is over the limit. Now `student` can only read and delete. This often happens after a restore as root.

**The numbers in `edquota` are blocks of 1 KB.** So `500` means 500 KB, and 500 MB are `512000`. Change only the columns `soft` and `hard`. The columns `blocks` and `inodes` show what is used now.

### NFS: share a directory

```scene
title One disk in the back room, many computers in the café
s server 50,0 "beans" "/srv/menu"
a tablet 0,1.4 "Counter" "/mnt/menu"
b pc 50,1.4 "Office" "/mnt/menu"
c laptop 100,1.4 "Lena" "/mnt/menu"
s -- a
s -- b
s -- c
```

A disk belongs to one machine. With **NFS**, a server lends one of its directories to other machines over the network. On the client, it looks like a normal directory. The programs notice no difference, until the network is slow or the server is away.

On the server:

```bash
sudo apt install nfs-kernel-server
sudo mkdir -p /srv/nfs /etc/exports.d
echo '/srv/nfs 192.0.2.0/24(rw,sync,no_subtree_check)' | sudo tee /etc/exports.d/data.exports
sudo exportfs -ra
sudo exportfs -v
```

```console
$ sudo exportfs -v
/srv/nfs      	192.0.2.0/24(sync,wdelay,hide,no_subtree_check,sec=sys,rw,secure,root_squash,no_all_squash)
```

`exportfs -ra` reads the files again, and `-v` shows what is really shared, with all default values. The normal file is `/etc/exports`. Files in `/etc/exports.d/` that end with `.exports` are read as well.

| Part of the line | Meaning |
| --- | --- |
| `/srv/nfs` | The directory to share |
| `192.0.2.0/24` | Who may use it: this network. Never use `*` |
| `rw` | Read and write. `ro` is safer, if reading is enough |
| `sync` | The server says "done" only when the data is on the disk |
| `no_subtree_check` | Switches off a check that makes trouble. It is the default, and writing it down avoids a warning |

The output shows more words than you wrote. These are the defaults:

| Word | Meaning |
| --- | --- |
| `wdelay` | The server waits a moment before it writes, in case more data comes for the same place |
| `hide` | Another filesystem that is mounted inside this directory is not shown to the clients |
| `sec=sys` | The server believes the user numbers that the client sends. No password, no Kerberos |
| `secure` | The request must come from a port below 1024, which only root can use on the client |
| `root_squash` | Root of the client becomes `nobody` here |
| `no_all_squash` | All other users keep their number |

There must be **no space** between the
network and the bracket. With a space, the options would apply to the whole world.

On the client:

```bash
sudo apt install nfs-common
sudo mount -t nfs server.example.com:/srv/nfs /mnt/nfs
```

Our test used the same machine as server and client, with the address `127.0.0.1`:

```console
$ sudo touch /mnt/nfs/x
touch: cannot touch '/mnt/nfs/x': Permission denied
```

Root is not allowed to write? This is **`root_squash`**, and it is the default. The server treats root of
the client as the user `nobody`. Otherwise, anybody with root on a laptop would have root rights on the
files of the server. Do not turn it off with `no_root_squash`. Give the directory to a normal user or group.

Three more facts prevent most NFS problems:

| Fact | Consequence |
| --- | --- |
| NFS compares **numbers**, not names | User 1001 is Mia on one machine and Ben on the other. Use the same IDs everywhere |
| A `hard` mount (the default) waits forever for a dead server | Programs hang in state `D`, even `ls` and `df`. This protects your data. Find the cause at the server or in the network |
| The normal mode has no encryption, and trusts the address of the client | Use it only in a trusted network, or with Kerberos (a central login service of a company, `sec=krb5p`), or through a VPN (an encrypted tunnel between networks) |

**`soft` instead of `hard`?** With the mount option `soft`, NFS gives up after some time (`timeo` × `retrans`), and the program gets an error. This sounds better, and it is dangerous: many programs do not expect that a write to an open file fails. Then a file is half written, and nobody notices. Use `soft` only for data that is only read and that you can lose.

We mounted with very short times (`soft,timeo=20,retrans=1`, so 2 seconds and one more try), blocked the server, and read a file:

```console
$ cat /mnt/n/nofile
cat: /mnt/n/nofile: Input/output error
$ sudo dmesg | tail -1
nfs: server 127.0.0.1 not responding, timed out
```

The answer came after 8 seconds. `ls -l` needed several requests, and the times added up to one and a half minutes. With `hard`, both would wait until the server is back, and then go on as if nothing had happened.

**The server is gone for good, and you want to get rid of the mount.** `sudo umount -f /mnt/nfs` stops the waiting requests and unmounts. We blocked the server with a firewall rule, and it needed 16 seconds. If it says `busy`, `sudo umount -l` ("lazy") takes the mount out of the tree at once and cleans up when the last program has let go. What was not written yet is lost in both cases.

**`Stale file handle`.** You stand in a directory on the NFS mount. On the server, somebody deletes this directory, or restores it from a backup:

```console
$ cd /mnt/n/d
$ cat f
hi
$ cat f
cat: f: Stale file handle
```

The client does not remember names. It remembers a number that the server gave it for each file or directory, the **handle**. In plain words: your cloakroom ticket is still in your hand, but the coat is gone. A new directory with the same name has a new number. So: leave the directory with `cd /` and go in again. If the shared directory itself was replaced, unmount and mount again. Services that hold such files open must be restarted.

In `fstab`, use `_netdev,nofail`, so that a missing server does not stop the boot:

```text
server.example.com:/srv/nfs /mnt/nfs nfs _netdev,nofail,x-systemd.automount 0 0
```

`x-systemd.automount` mounts it at the first access.

**When a mount fails.** Look at the words of the error:

```console
$ sudo mount -t nfs 127.0.0.1:/srv/nope /mnt/n
mount.nfs: access denied by server while mounting 127.0.0.1:/srv/nope
```

| Message | Usual reason |
| --- | --- |
| `access denied by server` | The path is not shared, or not for your address. Compare with `exportfs -v` on the server |
| It hangs, then `Connection timed out` | A firewall. NFS version 4 needs only **TCP port 2049** |
| `Connection refused` | The service does not run: `systemctl status nfs-server` |

`showmount -e SERVER` asks a server for its list. It uses the older version 3, which needs more ports, so it can fail while the mount works. `nfsstat -m` shows the options that are really in use, such as `vers=4.2` and `hard`.

**On Red Hat**, one package contains everything, server and client: `nfs-utils`.

**Everybody becomes one user.** For a common directory where owners do not matter:

```text
/srv/drop  192.0.2.0/24(rw,sync,all_squash,anonuid=1500,anongid=1500)
```

`all_squash` turns every user into one, and the two numbers say which one.

**Everything belongs to `nobody`.** NFSv4 can send owners as **names**, such as `mia@example.com`. If the part behind the `@` is different on both sides, nobody is recognized. Write the same `Domain = example.com` into `/etc/idmapd.conf` on both machines, and empty the memory with `sudo nfsidmap -c`.

**Kerberos in three strengths:**

| Option | What it gives |
| --- | --- |
| `sec=krb5` | Proves who you are |
| `sec=krb5i` | Also: nobody can change the data on the way |
| `sec=krb5p` | Also: nobody can read it on the way |

Each machine needs a **keytab** for this, a file with its own key.

**Version 3 or 4?**

| | NFSv3 | NFSv4 |
| --- | --- | --- |
| The server remembers who has a file open | No (*stateless*) | Yes |
| Locks | An extra service | Built in |
| Ports | Several: rpcbind, mountd, lock service | Only TCP 2049 |

One port is much easier for a firewall. Take version 4.

**Mount only when somebody comes: autofs.** A hundred home directories on a server, and each machine needs only a few. **autofs** mounts a directory at the first access and unmounts it after some minutes of silence. Two files:

```text
# /etc/auto.master
/home/nas   /etc/auto.home

# /etc/auto.home
*   -rw   nas1:/export/home/&
```

`*` is any name, and `&` is replaced by exactly this name. So `ls /home/nas/anna` mounts `nas1:/export/home/anna`. Be careful: autofs **covers** the directory in `auto.master`. If you write `/home` there, all local home directories are hidden, also your own with its SSH keys. Do that only when every home is on the server. After a change: `sudo systemctl reload autofs`.

**A share of a Windows server.** Here the protocol is **SMB**, and the type is `cifs`. Install `cifs-utils`.

```bash
sudo mount -t cifs //files01/team /mnt/team -o credentials=/root/.smbcred,uid=1000
```

In `/etc/fstab`:

```text
//files01/team  /mnt/team  cifs  credentials=/root/.smbcred,_netdev,uid=1000  0  0
```

The file `.smbcred` holds two lines, `username=anna` and `password=...`, and has mode 600. So the password is not in `fstab`, which everybody can read. `uid=` says to whom the files belong on this machine. `_netdev` waits for the network. *We did not run autofs and cifs.*

**Four traps:**

- **More than 16 groups.** With `sec=sys`, a request has room for 16 groups. Whoever is in more is refused at some files. `--manage-gids` for `rpc.mountd` lets the server look up the groups itself.
- **I do not see the change yet.** A client remembers facts about files for some seconds. A change is surely seen only if the writer has closed the file and you open it after that. The mount option `actimeo=1` shortens this time to one second, and `noac` switches the memory for these facts off. Both cost speed, because the client asks the server much more often. So do not use a file on NFS as a signal between machines. A database or a message queue is made for this.
- **Quota.** The server checks it, by number. The client collects writes, so `Disk quota exceeded` can come as late as `fsync` or `close`. A program must check both.
- **SQLite on NFS.** This small database needs locks that work. Over NFS, this is not sure. Two machines can write at the same time and destroy the file. If several servers need the same data, use a database with a server of its own (PostgreSQL, MariaDB). Then only this one program touches the files, and all others ask it over the network. Or let one single machine use the SQLite file, on its own disk. A restart of a machine that hangs may free the lock, but it repairs neither the reason nor the file.

**Several clients in one line.** Each has its own brackets:

```text
/srv/media  10.20.0.15(rw,sync)  10.20.0.0/16(ro,sync)
```

Everybody in the network may read, and the one machine may also write. If two entries fit, a single machine wins over a network. There is no space before a bracket. `10.20.0.15 (rw)` would mean something else: `(rw)` for the whole world.

**A filesystem below the shared one is empty.** You share `/srv/nfs`, and another disk is mounted at `/srv/nfs/photos`. The clients see an empty directory. The option `crossmnt` on the outer line lets them go in. (`nohide` on the line of the inner one does the same.)

**`fsid=0` changes the paths.** It marks the top of everything that NFS version 4 shows. With `/srv/nfs *(ro,fsid=0)`, the client does not write `nas1:/srv/nfs/docs`, but `nas1:/docs`.

**autofs, step by step.** Install and switch it on: `sudo apt install autofs` (Red Hat: `sudo dnf install autofs nfs-utils`), then `sudo systemctl enable --now autofs`. Do not change the main file. Write your own one into `/etc/auto.master.d/`. Its name must end in `.autofs`:

```text
# /etc/auto.master.d/lab.autofs
/shares  /etc/auto.shares
/-       /etc/auto.direct
```

Each line says: this place, and the file with the details (the **map**). There are two kinds:

| Kind | Line in the master file | Line in the map | Result |
| --- | --- | --- | --- |
| **Indirect** | `/shares /etc/auto.shares` | `docs  -rw,sync,fstype=nfs4  nas1:/srv/nfs/docs` | `/shares/docs`. The key is only a **name** |
| **Direct** | `/- /etc/auto.direct` | `/data/anna  -rw,fstype=nfs4  nas1:/export/home/anna` | `/data/anna`. The key is the **whole path**. `/-` stands for "no common place" |

The middle column of the map has the mount options, with a `-` in front. After `sudo systemctl restart autofs`:

```console
$ ls /shares
$ ls /shares/docs
a
```

**The first `ls` shows nothing, and this is right.** autofs mounts only when somebody asks for the name. So never test with `ls /shares`. Ask for the full path, and then look with `findmnt`. `sudo automount -m` prints all maps as autofs has understood them. autofs makes the directories itself. The mount goes away after 300 seconds without use.

**Many small files are slow, although the network is fast.** Each file needs several questions one after the other: does it exist, make it, write it, close it. Each question travels to the server and back. An example: 80,000 files, with 5 to 10 questions of 0.8 milliseconds each. This is 5 to 11 minutes, even if every file is tiny. With `sync`, the disk of the server comes on top. What helps: unpack the archive on the server itself, send one large file, or copy several at the same time.

**Which version?** `nfsstat -m` shows it, together with `rsize` and `wsize`, the largest piece for reading and writing. `vers=4.2` in `fstab` demands this version, and then an older one is no longer taken silently. If you get version 3 without wanting it, then 4 is switched off on the server, or `vers=3` stands in `fstab` or `/etc/nfsmount.conf`.

**The firewall on Red Hat.** Version 4 needs only one service. Version 3 and `showmount` need two more:

```bash
sudo firewall-cmd --permanent --add-service={nfs,rpc-bind,mountd}
sudo firewall-cmd --reload
```

**`fsid=1` in `/etc/exports`** gives the share a fixed number that does not depend on the disk. Clients go on without an error when the **same** filesystem moves to another server. After a restore with `rsync`, it does not help, because all inodes are new.

**A share from Windows (CIFS): who owns the files?** Windows does not send Linux owners. So your machine invents them, from the mount options: `uid=tom,gid=web,file_mode=0640,dir_mode=0750`. `chown` and `chmod` change nothing. And on the side of Windows, everything is done by the one account in the credentials file. This account needs the right to write there.

### Backups: the copy that saves you

```story
Mira is relieved. "Good that we have backups again."
You ask the most uncomfortable question in the whole trade: "Have you ever tried to **get something back** from them?"
Silence. You try it. The script had saved everything, except the directory with the orders. A typing mistake, two years old. A backup that nobody has tested is not a backup. It is a hope.
```

```boxes
title 3-2-1: remember three numbers
row
seg 3 copies | the original and two more | blue
seg 2 kinds of storage | not the same model twice | orange
seg 1 somewhere else | another building | green
```

RAID protects against a dead disk. A snapshot protects against your own mistake of the last hour. Neither helps when the machine burns, when an attacker encrypts everything, or when you notice after three weeks that a file is missing. For this you need a **backup**: a separate copy with a history.

The rule is **3-2-1**: three copies, on two kinds of storage, one of them in another place. Today, many add: one copy that cannot be changed or deleted, not even with your own password, because attackers look for the backups first.

**Full, incremental, differential.** Three ways to save a week:

| Kind | Saves | To restore, you need |
| --- | --- | --- |
| **Full** | Everything, each time | Only the last full backup. Simple, but slow and large |
| **Incremental** | What changed since the **last backup of any kind** | The last full one and **all** incrementals after it. Small, but one bad link breaks the chain |
| **Differential** | What changed since the **last full** backup | The last full one and the last differential. It grows every day until the next full one |

An example: full on Sunday, and the disk dies on Thursday. With incrementals you restore Sunday, Monday, Tuesday and Wednesday, in this order. With differentials, only Sunday and Wednesday. Modern tools such as restic avoid the choice: they cut files into pieces and store each piece once. Each run is as small as an incremental, and each snapshot can be restored like a full one.

Two numbers decide everything else. Ask the owner of the data, not a colleague in IT:

| Term | Question | Example |
| --- | --- | --- |
| **RPO** | How much work may be lost? | One hour: then you need a backup every hour |
| **RTO** | How long may it take until everything runs again? | Four hours: then a download of two days is no solution |

**An example.** The backup runs every night at 01:00, and a complete restore takes 6 hours. The company says: at most 1 hour of lost work, and at most 2 hours without service. The disk dies at 17:00. Then 16 hours of work are lost, and everything runs again at 23:00. **Both goals are missed.** Backups that run faster do not solve it. You need other methods:

| Goal | How to reach it |
| --- | --- |
| Lose less (**RPO**) | Save more often. For databases, store the log of changes all the time (PostgreSQL: WAL archiving, with a full copy as the start). Then you can go back to any minute. A **replica** on a second server has the newest state |
| Be back sooner (**RTO**) | A **standby**: a second server that already has the data, and you switch over in minutes. Restore the important things first. Keep a finished image of the server. And practise, because the first try always takes longer |

A replica does not replace the backup: if somebody deletes a table by mistake, the replica deletes it one second later.

**A backup with restic.** `restic` encrypts, stores only what changed, and keeps many versions. It writes to a directory, to another machine over SSH, or to cloud storage. First tell it where, and with which password:

```bash
sudo apt install restic
sudo -i                                             # the backup must read everything, so be root
mkdir -p /mnt/backup/server1
( umask 077; openssl rand -base64 32 > /root/restic-password )
export RESTIC_REPOSITORY=/mnt/backup/server1
export RESTIC_PASSWORD_FILE=/root/restic-password
restic init
```

`/mnt/backup` must be another disk or a network mount. On the same disk, it would be no backup. `openssl rand` writes a random password, and `umask 077` makes the file readable only for root. For another machine over SSH, write `RESTIC_REPOSITORY=sftp:backup@backup.example.com:/srv/server1`.

restic warns you here: without the password, the data is lost forever. Keep it outside of this server.

```console
$ restic backup data
no parent snapshot found, will read all files

Files:           1 new,     0 changed,     0 unmodified
Dirs:            1 new,     0 changed,     0 unmodified
Added to the repository: 714 B (664 B stored)

processed 1 files, 3 B in 0:01
snapshot 2ff85421 saved
```

`no parent snapshot` is normal for the first time. `Added` is new data, and in the brackets is its size after compression. We change the file and make another backup. Then:

```console
$ restic snapshots
ID        Time                 Host        Tags        Paths      Size
----------------------------------------------------------------------
2ff85421  2026-12-23 03:18:37  lab                     /tmp/data  3 B
f1feeff1  2026-12-23 03:18:39  lab                     /tmp/data  3 B
----------------------------------------------------------------------
2 snapshots
```

Each line is a complete state of the directory, although only the difference was stored. Now bring back the **old** version, into another directory, so that nothing is overwritten:

```console
$ restic restore 2ff85421 --target rs
Summary: Restored 2 files/dirs (3 B) in 0:00
$ find rs -type f | xargs cat
v1
```

| Command | Does |
| --- | --- |
| `restic forget --keep-daily 7 --keep-weekly 4 --prune` | Keeps the last 7 days and 4 weeks, and frees the space of the rest |
| `restic check` | Tests whether the repository is complete. It should end with `no errors were found` |
| `restic restore latest --target DIR` | The newest state |

**What people forget:**

1. **Nobody has ever restored it.** Put a restore test into the calendar, four times a year, and measure the time. A backup without a test is only a hope.
2. **Databases.** If you copy the files of a running database, the copy is often useless. First use its own tool, `pg_dump` or `mysqldump`, and put the result into the backup.
3. **Nobody starts it, and nobody notices when it stops.** Let systemd run it each night, with a [service and a timer](/linux/08-logs/#systemd-timers):

   ```ini
   # /etc/systemd/system/backup.service
   [Service]
   Type=oneshot
   Environment=RESTIC_REPOSITORY=/mnt/backup/server1 RESTIC_PASSWORD_FILE=/root/restic-password
   ExecStart=/usr/bin/restic backup /etc /srv
   ExecStart=/usr/bin/restic forget --keep-daily 7 --keep-weekly 4 --prune
   ```

   Send an alert when the newest backup is older than one day.
4. **What to save?** Your data, `/etc`, the list of packages (`dpkg --get-selections`), and the secrets. You do not need `/usr`, `/proc`, `/sys` or caches.
5. **The server can delete its own backups.** Then an attacker on it can do this too. This is what **ransomware** does: it encrypts the server, finds the password of the backup on it, and destroys the backups first. Three walls against it:

   - **Pull, not push.** The backup server fetches the data from the client. The client has no password for the backup, so nothing can be found on it.
   - **Append-only or immutable.** The target accepts new data and refuses to delete or change for a fixed time, for example 30 days. `restic` has a server with `--append-only`, and S3 has "object lock".
   - **Offline.** One copy that is not connected to anything: a disk in a safe, or a tape. No network, no attack.

**Only the changes, with tar.** `--listed-incremental` uses a small file as its memory:

```bash
rm -f data.snar                                                  # Sunday: forget the old state
tar --listed-incremental=data.snar -czf full.tgz /srv/data       # Sunday: everything
tar --listed-incremental=data.snar -czf monday.tgz /srv/data     # Monday: only what changed
```

`data.snar` holds the state at the last run. Without it, tar saves everything again. To restore, unpack the full one first and then the others in order, into an empty directory, each with `tar --listed-incremental=/dev/null -xzf FILE`. Without this option, files come back that were deleted in between.

**Magnetic tape.** Large companies still use it (LTO), because a tape on a shelf needs no power and no hacker can reach it. The device has two names: `/dev/st0` rewinds the tape after each use, `/dev/nst0` does **not** (*n* for no). To write two archives one behind the other, take `nst0`:

| Command | Effect |
| --- | --- |
| `sudo tar -cvf /dev/nst0 /etc` | Write an archive at the current place. **Everything behind this place on the tape is lost.** To add an archive to a used tape, first go to the end of the data (`eom`) |
| `sudo mt -f /dev/nst0 status` | Where is the tape? |
| `sudo mt -f /dev/nst0 rewind` | Back to the beginning |
| `sudo mt -f /dev/nst0 fsf 1` | One file forward |
| `sudo mt -f /dev/nst0 eom` | To the end of the data. (`eod` is the same, but only the `mt` of the package `mt-st` knows this word) |
| `sudo mt -f /dev/nst0 offline` | Give the tape out |

*We have no tape drive, so this was not run.*

**Backup for a whole company.** Bacula (and its relative Bareos), AMANDA and BackupPC have one central server and a small program on each client.

**You sell a server or give a disk away.** `rm` and `mkfs` do not remove the data. **All of these commands destroy everything on the disk, without a question.**

| What is it? | How |
| --- | --- |
| A hard disk that turns | `sudo gnushred -v -n 1 /dev/sdX` (Red Hat: `sudo shred ...`) writes random data over everything. This takes hours. The normal `shred` of Ubuntu 26.04 is a new program, and it refuses a disk with `Not a file` |
| An SSD | NVMe: `sudo nvme format -s1 /dev/nvme0n1`. SATA: the *secure erase* of the maker or of the firmware, or `sudo blkdiscard --secure /dev/sdX` if the disk supports it. A plain `blkdiscard` only marks the blocks as free, so it is **no safe wipe**. Writing over it is not enough either, because an SSD keeps old copies in places that you cannot reach |
| A disk with LUKS | `sudo cryptsetup erase /dev/sdX` destroys only the keys. This takes one second, and the rest is worthless noise |
| Very secret data | Encrypt from the first day, or let a company destroy the disk |

`shred -u FILE` destroys a single file. On an SSD, on a filesystem with a journal or with snapshots, this is not reliable, and it does nothing about the copies in your backup.

**A picture of the disk, or a copy of the files?**

| | Image (`dd`, `partclone`) | Files (`rsync`, `tar`, restic) |
| --- | --- | --- |
| Good for | Bringing back a whole server quickly | Single files, and older versions |
| Contains the partitions and the boot loader | `dd` of the whole disk: yes. `partclone`: no, it saves only one partition. Then also save the table: `sudo sfdisk -d /dev/sda > table.txt` | No, you make them new |
| Other hardware | A disk of the same size or larger | Any |
| Size | Large | Small |

Never take an image of a filesystem that is in use. Start from a USB stick, or take a snapshot.

**Is the backup still readable?** `restic check` looks only at the order of the store, not at the data. `restic check --read-data` reads everything, and `--read-data-subset=10%` a part of it. For Borg, it is `borg check --verify-data`. This matters, because each piece of data is stored only once. One broken piece damages **all** backups that use it. So have a second copy that does not depend on the first.

**Deleting has two steps.** `restic forget` takes old backups off the list. Only `restic prune` frees the space (or both at once: `restic forget --prune`). For Borg, the second step is `borg compact`.

### Other kinds of storage

*You do not need this part today. It is for the day when somebody says "thin pool", "SAN" or "bucket". If you are tired, go on with [Demo lab](#demo-lab).*

```scene
title Thin: promise more than you have
a server 0,0 "Volume 1" "promised 1 TB"
b server 0,1.1 "Volume 2" "promised 1 TB"
c server 0,2.2 "Volume 3" "promised 1 TB"
p disk 100,1.1 "Pool" "really 1 TB"
step Three volumes believe that they have 1 TB each. Really there is 1 TB for all of them. | | hi p
step At first, everybody writes only a little. All is fine, and no space lies around unused. | a>p "100 GB" green ; b>p "50 GB" green ; c>p "80 GB" green | hi p
step One day, the pool is full. Volume 3 says: "I still have 600 GB free." It is wrong, and **all three** stop. | c>p "no space" red | hi a,b,c
```

**LVM thin: promise more than you have.** A normal volume takes its space at once. A thin volume takes it only when data is written, like an airline that sells more seats than there are:

Make a volume group `prac` from two practice disks again, as on the [storage page](/linux/09-storage/#lvm-a-pool-of-space), and a directory `/mnt/prac`. Then:

```console
$ sudo lvcreate --type thin-pool -L 200M -n pool prac
$ sudo lvcreate -V 1G --thinpool pool -n t1 prac
  WARNING: Sum of all thin volume sizes (1.00 GiB) exceeds the size of thin pool prac/pool and the size of whole volume group (1016.00 MiB).
...
$ sudo mkfs.ext4 -q /dev/prac/t1
$ sudo mount /dev/prac/t1 /mnt/prac
$ sudo dd if=/dev/zero of=/mnt/prac/f bs=1M count=120 status=none
$ sudo lvs prac
  LV   VG   Attr       LSize   Pool Origin Data%  Meta%  Move Log Cpy%Sync Convert
  pool prac twi-aotz-- 200.00m             78.62  12.30
  t1   prac Vwi-aotz--   1.00g pool        15.36
$ df -h /mnt/prac
Filesystem           Size  Used Avail Use% Mounted on
/dev/mapper/prac-t1  974M  121M  786M  14% /mnt/prac
```

`-V` is the promised (virtual) size. See the trap: `df` says that 786 MB are free, but the pool is at **78%** of 200 MB (`Data%`). Only `lvs` knows it. To promise more than there is, is called **over-provisioning**.

**What happens when the pool is full?** We wrote 300 MB into a pool of 200 MB:

```console
$ sudo dmesg | tail -3
device-mapper: thin: 252:2: reached low water mark for data device: sending event.
device-mapper: thin: 252:2: switching pool to out-of-data-space (queue IO) mode
EXT4-fs (dm-4): failed to convert unwritten extents to written extents -- potential data loss!  (inode 13, error -5)
```

First, everything that writes **waits** for 60 seconds, in case somebody enlarges the pool. Then the writes fail with errors, **for all volumes in the pool**, also those that you have not filled. The filesystems inside can be damaged or change to read-only. It is worse when `Meta%` is full, because then the pool may no longer know which block belongs to whom. `Meta%` is the pool's own list, and it must not become full either. So watch both values, and let the pool grow by itself: `thin_pool_autoextend_threshold = 80` in `/etc/lvm/lvm.conf`.

Three protections:

1. **Autoextend.** With the setting above, LVM enlarges the pool at 80%. But it can take only what is free in the volume group (`VFree` in `sudo vgs`). If nothing is free there, it does nothing. So always leave some space.
2. **An alert** at 80% for both values.
3. **Give back what is free.** When you delete a file, the pool does not know it. In our test, the pool stayed at 72% after `rm`. `fstrim` tells it:

   ```console
   $ sudo fstrim -v /mnt/a
   /mnt/a: 973.1 MiB (1020416000 bytes) trimmed
   $ sudo lvs vgt
     LV   VG  Attr       LSize   Pool Origin Data%  Meta%
     data vgt Vwi-aotz--   1.00g pool        4.41
     pool vgt twi-aotz-- 200.00m             22.59  12.01
   ```

**Thin snapshots are different** from the ones above. You give no size:

```console
$ sudo lvcreate -s -n snap vgt/data
```

There is no separate space that can become full, so a thin snapshot does not become invalid. The volume and the snapshot share their blocks in the pool, and only changed blocks need new space. This also makes many snapshots fast. The danger moves: old snapshots hold old blocks, and the **pool** fills up. (A thin snapshot is not active at first. `sudo lvchange -ay -K vgt/snap` switches it on.)

**Btrfs and ZFS: everything in one system.** They contain volumes, snapshots, RAID and checksums. A checksum finds data that a disk returned wrong without an error. A short look at Btrfs:

```console
$ sudo mkfs.btrfs -q /dev/loop0 && sudo mount /dev/loop0 /mnt/z
$ sudo btrfs subvolume create /mnt/z/data
Create subvolume '/mnt/z/data'
$ sudo btrfs subvolume snapshot -r /mnt/z/data /mnt/z/data-before
Create readonly snapshot of '/mnt/z/data' in '/mnt/z/data-before'
$ sudo btrfs scrub start -B /mnt/z
...
Status:           finished
Error summary:    no errors found
```

A **subvolume** is like a directory that can have snapshots. The snapshot is made at once and needs no space until something changes. `scrub` reads everything and compares the checksums. For the real free space, use `sudo btrfs filesystem usage /mnt/z`, because `df` can be wrong here.

**What happens when a checksum is wrong?** We made a mirror of two disks, wrote a file, and then destroyed a part of the second disk behind the back of Btrfs:

```console
$ sudo sha256sum /mnt/a/f | cut -c1-16
f60958f96563a6cc
$ sudo dmesg | tail -1
BTRFS info (device loop0): read error corrected: ino 257 off 98123776 (dev /dev/loop1 sector 435360)
```

The checksum of the file is the same as before the damage. Btrfs saw that one copy was wrong, took the good one **and repaired the bad one**. `sudo btrfs device stats /mnt/a` counts the errors for each disk (`corruption_errs`).

- **With only one disk**, there is no second copy of the data. You get an I/O error for this file. That is still better than wrong data that looks right.
- **Why can the RAID 1 of Linux (`md`) not do this?** It has two copies and no checksum. If they differ, it knows that one is wrong, but not **which**. In plain words: two watches show different times, and nobody has written down which one was checked. md notices this only in its monthly check, and only counts it (`mismatch_cnt`).
- In ZFS, the command for the check of all data is `sudo zpool scrub POOL`, and `zpool status` shows the result. Do it once a month.

**Object storage** is no disk and no filesystem. You send a whole file (an **object**) with a name to a service over HTTP, and get it back in the same way. Amazon S3 is the best known. You cannot mount it like a disk or change a part of a file. In return, there is no size limit in practice, many servers can use it at the same time, and the provider keeps several copies. Good for uploads, pictures and backups, wrong for a database.

*The rest is an overview from the documentation, not tested here:*

- **iSCSI and Fibre Channel** give you a block device from the network. You create the filesystem yourself. Never mount a normal filesystem on two machines at the same time: both would destroy it. The network of storage devices is a **SAN**, and one disk that it offers is a **LUN**. Even XFS and ext4 do not notice the second server. Each one has its own picture in memory of what is free, and they write over each other. For this case, there are cluster filesystems such as GFS2.

  **Multipath:** for safety, a server has two or four cables to the storage. Linux sees the same LUN once for each way, as `/dev/sdb`, `/dev/sdc`, `/dev/sdd` and `/dev/sde`. These are **not** four disks. **device-mapper multipath** joins them into one device, `/dev/mapper/mpatha`. If a cable fails, it uses the others, and it can also share the work between them. **Always use `/dev/mapper/mpatha`** for LVM, `mkfs` and `fstab`. If you take `/dev/sdb`, you have only one cable, and everything stops when it fails. `sudo multipath -ll` lists each path with its state: `active ready` is good, `failed faulty` is a dead cable.

**One disk, one number that never changes.** `/dev/sdb` can be `/dev/sdc` tomorrow. The **WWN** (or WWID) is fixed in the disk at the factory. `lsblk -o NAME,SIZE,WWN` shows it, and `/dev/disk/by-id/wwn-...` is a link to the device. Multipath uses this number to see that two paths lead to the same disk. (`sudo /usr/lib/udev/scsi_id -g -u /dev/sda` asks the disk directly.)

Two more names for networks of disks: **FCoE** is Fibre Channel over normal network cables, and **AoE** (ATA over Ethernet) is a simple form that works only inside one network.

**A disk over the network, first way: NBD.** The *network block device* is the simplest one. The server offers a file or a disk, and the client sees `/dev/nbd0`. There is no encryption and no password by default, so use it only in a network that you trust.

On the server (package `nbd-server`), add this to `/etc/nbd-server/config`, and restart `nbd-server`:

```ini
[disk1]
  exportname = /srv/disk1.img
```

`[disk1]` is the name for the clients. The file must belong to the user `nbd`. On the client (package `nbd-client`):

```console
$ sudo modprobe nbd
$ sudo nbd-client 10.0.5.9 -N disk1 /dev/nbd0
Negotiation: ..size = 200MB
Connected /dev/nbd0
$ lsblk /dev/nbd0
NAME MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
nbd0  43:0    0  200M  0 disk
$ sudo mkfs.ext4 -q /dev/nbd0
$ sudo nbd-client -d /dev/nbd0
```

`-N` is the name of the export, and `-d` disconnects (unmount first). `sudo nbd-client -l SERVER` lists the exports. Ours answered `listing not allowed by server`, because the server must allow this with `allowlist = true` in the part `[generic]`. For the boot, write the connection into `/etc/nbdtab`, and use `_netdev` in `/etc/fstab`.

**Second way: iSCSI, the disk from a large storage box.** Companies use this one. Three words first: the **target** is the side that gives the disk, the **initiator** is your server, and the **IQN** is a name such as `iqn.2026-01.lab.test:disk1` (year and month, the domain backwards, then a free word). The port is 3260.

1. Install the client: `sudo apt install open-iscsi` (Red Hat: `iscsi-initiator-utils`).
2. Your server has a name, too. It is in `/etc/iscsi/initiatorname.iscsi`, ours was `iqn.2004-10.com.ubuntu:01:cc19f88cc0`. Tell it to the people of the storage box, so that they let you in.
3. Ask what is there:

   ```console
   $ sudo iscsiadm -m discovery -t sendtargets -p 10.0.5.20
   10.0.5.20:3260,1 iqn.2026-01.lab.test:disk1
   ```

4. If it needs a password (this is called **CHAP**), store it for this target. Without it, our login ended with `iSCSI login failed due to authorization failure`:

   ```bash
   T="sudo iscsiadm -m node -T iqn.2026-01.lab.test:disk1 -p 10.0.5.20"
   $T --op update -n node.session.auth.authmethod -v CHAP
   $T --op update -n node.session.auth.username -v labuser
   $T --op update -n node.session.auth.password -v 'THE-PASSWORD'
   ```

5. Log in. Now there is a new disk:

   ```console
   $ sudo iscsiadm -m node -T iqn.2026-01.lab.test:disk1 -p 10.0.5.20 --login
   Login to [iface: default, target: iqn.2026-01.lab.test:disk1, portal: 10.0.5.20,3260] successful.
   $ lsblk -S
   NAME HCTL       TYPE VENDOR   MODEL         REV SERIAL  TRAN
   sda  2:0:0:1    disk IET      VIRTUAL-DISK 0001 beaf11  iscsi
   ```

   `TRAN` says how the disk is connected. The last number of `HCTL` is the **LUN**, the number of the disk inside the target.
6. From here, it is a normal disk: partition, filesystem, mount. In `/etc/fstab`, take the UUID and add `_netdev`, so that the machine waits for the network.
7. Log in again after each start. On Ubuntu, this is **not** the default (`node.startup = manual` in `/etc/iscsi/iscsid.conf`). Switch it on for this target:

   ```bash
   sudo iscsiadm -m node -T iqn.2026-01.lab.test:disk1 -p 10.0.5.20 \
     --op update -n node.startup -v automatic
   ```

| Part of the command | Meaning |
| --- | --- |
| `-m discovery`, `-m node`, `-m session` | Search, work with a known target, show the connections of now |
| `-t sendtargets` | "Send me the list of your targets" |
| `-T`, `-p` | The name of the target, and the address of the server (*portal*) |
| `--login`, `--logout` | Connect, disconnect. Unmount before the logout! |
| `-o delete` | Forget this target |

If the storage box does not answer, the kernel waits 120 seconds (`node.session.timeo.replacement_timeout`) before programs see an error. With multipath, this is much too long, and people set about 5. (In our test, server and client were the same machine. We put the address `10.0.5.20` into the text, so that it is easier to read.)

**Look at a Windows share without mounting it:** `smbclient -L //files01 -U anna` lists the shares, and `smbclient //files01/team -U anna` opens one, with commands such as `ls`, `get` and `put`. And for NFS, `rpcinfo -p SERVER` lists the services that have registered on port 111, with their ports.

**iSCSI after a restart.** Two things are needed. The target must be on `node.startup = automatic`, and the service must be enabled: `sudo systemctl enable --now iscsid open-iscsi` (Red Hat: `iscsid iscsi`).

#### Btrfs and ZFS: some words you will meet

**A copy in no time.** `cp --reflink` on XFS and Btrfs shares the blocks between two files. Changed parts get new blocks. It is no backup: every block exists only once. If this sector dies, both files are damaged.

**Btrfs.** A **subvolume** is like a directory that can be mounted on its own, with `mount -o subvol=NAME`. All subvolumes share the free space and have no fixed size.

| Task or problem | What to do |
| --- | --- |
| Send a snapshot to another machine | `btrfs send -p OLD NEW \| ssh host btrfs receive /backup`. Both must be read-only (created with `-r`), and the old one must exist on both sides |
| "No space left", but `df` shows some | Btrfs gives out space in big pieces, separately for data and for metadata. Look with `btrfs filesystem usage`, and collect half-empty pieces with `btrfs balance start -dusage=50 /mnt` |
| A database is slow | Each change goes to a new place, so the file falls into many pieces. `chattr +C` on the empty directory switches this off for new files, together with their checksums |
| A disk of a RAID 1 is missing, and it does not mount | `mount -o degraded`. `btrfs filesystem show` gives the number (devid) of the missing disk. Then `btrfs replace start DEVID /dev/sdNEW /mnt`, and at the end `btrfs balance start -dconvert=raid1,soft -mconvert=raid1,soft /mnt`, because data written in between may exist only once |

**ZFS.** Three words, from the bottom to the top:

- A **vdev** is a group of disks. Here lies the protection: a mirror, or `raidz` (similar to RAID 5).
- A **pool** is made of one or more vdevs.
- A **dataset** is a filesystem in the pool. All share the space.

If **one** vdev is lost, the whole pool is lost. So `zpool add -f tank /dev/sdx` with a single disk is a dangerous mistake: from then on, everything depends on this one disk. Without `-f`, ZFS refuses with `mismatched replication level`. Take this seriously. To add a half to a mirror, the command is `zpool attach`.

| Command | Use |
| --- | --- |
| `zpool status -v` | The health. `READ`, `WRITE` and `CKSUM` count the errors of each disk. With a mirror or raidz, ZFS repairs bad data from the good copy. If there is no good copy, `errors:` at the end lists the damaged files: bring them back from the backup |
| `zpool scrub tank` | Read and check everything |
| `zpool clear`, `zpool replace` | Set the counters back. If the errors return, exchange the disk (and check the cable first) |
| `zfs list -t snapshot`, `zfs list -o space` | What do the snapshots hold? |
| `zfs destroy tank/data@monday` | Delete a snapshot |
| `zfs rollback tank/data@monday` | Go back to it. Everything newer is lost. If there are newer snapshots, ZFS refuses. `-r` deletes them too |

ZFS has its own cache, the **ARC**. `free` shows it as used memory. This is no fault: it becomes smaller when others need the space. `zfs_arc_max` sets a limit. For a database, set `recordsize` of its dataset to the size of its pages.

**A filesystem as a normal program: FUSE.** Usually a filesystem is a part of the kernel. With **FUSE**, a normal program does this work, for example `sshfs` (files over SSH) or `ntfs-3g`. If it crashes, only this program ends, and a user needs no root to mount. But each access goes from the kernel to the program and back, so it is slower.

**Btrfs: check and repair.** `sudo btrfs scrub start /srv` reads everything and compares it with the checksums. It works while the filesystem is in use, and it is safe. Do it every month. `btrfs check` is something else: it tests the structure, and only when the filesystem is not mounted. Be careful with `btrfs check --repair`. It can make the damage worse. It is the last step, after a copy of the data.

**Btrfs and RAID.** `raid1` always keeps exactly two copies, even with five disks. `raid5` and `raid6` of Btrfs are still not recommended for important data, because a power cut during a write can damage them. Take `raid1` or `raid10`.

**ZFS: a pool, a filesystem, a snapshot.**

```bash
sudo zpool create tank mirror /dev/disk/by-id/DISK1 /dev/disk/by-id/DISK2
sudo zfs create -o quota=200G -o mountpoint=/srv/www tank/www
sudo zfs snapshot tank/www@before-upgrade
```

1. A pool with the name `tank`, as a mirror of two disks. Everything on these disks is lost.
2. A filesystem in the pool. ZFS stores the mount point itself. So there is no `mkfs` and no line in `/etc/fstab`.
3. A snapshot. Its name stands after the `@`.

**One file back from a ZFS snapshot.** You do not have to turn back everything. Each filesystem has a hidden directory: `cp /srv/www/.zfs/snapshot/before-upgrade/index.html /srv/www/`.

**Compress in ZFS.** `sudo zfs set compression=zstd tank/www` works at once, but only for data that is written from now on. `zfs get compressratio tank/www` shows how much it helps. Reading can even become faster, because less data comes from the disk.

*We did not run the commands of this part.*

**From ext4 to Btrfs without copying.** `sudo btrfs-convert /dev/sdb1` turns an unmounted ext4 into Btrfs. The old state stays in a subvolume named `ext2_saved`, and `btrfs-convert -r` goes back. But everything that you changed after the conversion is then lost. After `btrfs balance`, or after deleting `ext2_saved`, there is no way back. The filesystem also gets a new UUID and another type. So correct its line in `/etc/fstab` (the UUID, `btrfs`, the options, and 0 as the last number) **before** the next restart, or the boot stops. Make a backup first. *We did not run this.*

**More about Btrfs.** Red Hat has not had it in its kernel since version 8. Fedora and openSUSE use it by default, and Ubuntu supports it. A snapshot stops at the border of a subvolume: inside the snapshot, you find only an empty directory in its place. People use this on purpose. `/home` and `/var/log` get their own subvolumes, so that going back with the system does not also take them back.

**More about ZFS:**

| Word | Meaning |
| --- | --- |
| `zpool replace tank OLD NEW` | Exchange a disk. The rebuild is called **resilver**. It copies only used blocks, while mdadm copies the whole disk |
| `REFER` in `zfs list` | What is in the dataset now |
| `USED` in `zfs list` | Everything that belongs to it, with snapshots and children. A large difference: snapshots hold old data |
| ARC | The read cache in the memory. `arc_summary` shows how often it helps |
| L2ARC | A second read cache on an SSD. If it dies, nothing is lost |
| SLOG | A fast disk only for writes that must be safe **at once** (`sync`), as with databases and NFS. If it dies in the same moment as the machine, the last writes are lost, so use two |

*We did not run the ZFS commands.*


#### TRIM: tell the disk what is free

```fact
An SSD wears out by writing.
Each cell can be erased only a limited number of times. So the disk constantly moves your data around inside, to use all cells equally. You never notice it.
But it can only do this well if it knows which data you no longer need. And nobody tells it by itself.
```

You delete a file of 10 GB. The filesystem only writes into its list: "these blocks are free". The disk does not know this. For an old spinning disk, it does not matter. For an **SSD**, it does.

An SSD cannot write over old data. It must first erase a large block, and before that, move away everything in it that is still needed. In plain words: you want to clean a shelf, but you do not know which boxes are rubbish, so you carry all of them to another shelf first. If the SSD knows what is free, it has less to carry. It stays fast and lives longer. A thin pool or a virtual disk has another reason: it can give the space to somebody else.

The message "these blocks are free" is called **TRIM** or **discard**. There are two ways to send it:

| Way | How | Judgement |
| --- | --- | --- |
| **Once a week** | `fstrim.timer` runs `fstrim` for all filesystems. Ubuntu switches it on | The usual choice. The work happens in a quiet hour |
| **At each deletion** | The mount option `discard` | Every `rm` sends commands to the disk. With many deletions, this can make it slow |

```console
$ systemctl list-timers fstrim.timer --no-pager
NEXT                          LEFT LAST                        PASSED UNIT         ACTIVATES
Mon 2026-12-28 00:37:16 UTC 4 days Tue 2026-12-22 05:55:50 UTC      - fstrim.timer fstrim.service
$ lsblk --discard /dev/vda
NAME    DISC-ALN DISC-GRAN DISC-MAX DISC-ZERO
vda            0      512B       2G         0
```

`lsblk --discard` shows whether a disk understands it. If `DISC-GRAN` and `DISC-MAX` are 0, it does not, or a layer between (LUKS, a RAID controller) stops the message.

**A nearly full SSD becomes slow.** An SSD can only erase large blocks. If hardly any empty ones are left, it must first move the valid data together. So one write becomes several inside (*write amplification*), which also wears it out. Leave 10 to 20% free, and let TRIM run.

**The second `fstrim -v` says `0 B`.** ext4 remembers what it has already reported since the mount. The number is the free space that was reported to the disk. No file is touched.

## Worked example

**Problem:** the RAID alarm reports `[U_]` on a database server at 5 PM. What do you do, and in which order?

1. **Is the data safe now?** `cat /proc/mdstat` shows that one disk still works. The service runs. There is no reason to act in panic.
2. **Is there a good backup of today?** Check it now. If the second disk also dies tonight, this is all you have.
3. **Why did it fail?** `sudo dmesg` shows I/O errors for `sdb`. `smartctl -a /dev/sdb` shows a growing number of reallocated sectors. It is the disk, not the cable.
4. **Is the other disk healthy?** Check `sda` with `smartctl` too. Both are often from the same delivery and have the same age.
5. **Which disk is it physically?** Note the serial number of `sdb` from `/dev/disk/by-id/`.
6. **Replace it:** `--fail` if it is not yet marked, `--remove`, change the disk, create the partitions, `--add`.
7. **Watch the rebuild** with `watch cat /proc/mdstat`. The database is slower during this time. `/proc/sys/dev/raid/speed_limit_max` limits the speed if it hurts too much.
8. **At the end**, `[UU]` and a test of the boot loader on the new disk.

## Demo lab

You need `sudo apt install mdadm quota`. Files are in
[`labs/linux/25-storage-advanced`](https://github.com/prasaisushant/learn/tree/main/labs/linux/25-storage-advanced).

1. `sudo ./setup.sh`. Expected: `Mirror /dev/md/lab is mounted on /mnt/lab-raid. Spare part: /dev/loop43`.
2. `cat /proc/mdstat`. Expected: `loop41` and `loop42` with `[UU]`. The kernel may call the array `md127`.
3. Write a file: `echo safe | sudo tee /mnt/lab-raid/f`.
4. `sudo mdadm /dev/md/lab --fail /dev/loop42`, then look at `/proc/mdstat`. Expected: `[U_]`, and `cat /mnt/lab-raid/f` still works.
5. Remove `loop42`, add `loop43` and look again. Expected: a short `recovery` line and then `[UU]`.
6. `sudo setquota -u lab-writer 5M 10M 0 0 /mnt/lab-raid`, then `sudo -u lab-writer dd if=/dev/zero of=/mnt/lab-raid/data/x bs=1M count=20`. Expected: `Disk quota exceeded`.
7. `sudo ./teardown.sh`. Run `setup.sh` again before the break-fix scenario.

## Exercises

**Recall**

1. What does `[U_]` mean in `/proc/mdstat`?
2. What is the difference between a soft and a hard quota?
3. What does `root_squash` do?

**Apply**

4. Replace the failed disk `/dev/sdb1` in `/dev/md0` with `/dev/sdc1`.
5. Create a snapshot `before-upgrade` with 5 GB for `/dev/vg0/root`.
6. Share `/srv/media` read-only with the network 198.51.100.0/24.

**Troubleshoot**

7. A snapshot from last month shows `Data%` 100. Can you go back to it?
8. `df` hangs, and you cannot stop it with Ctrl+C. What is the likely cause?
9. Files on an NFS mount belong to the wrong user. Why?

**Design**

10. A server has 8 disks of 16 TB for backups. Which RAID level?
11. Should a cloud server have encrypted disks? Against whom does it help?
12. Two web servers need the same uploaded files. Compare NFS, a block device on both, and object storage.

<details>
<summary>Solutions</summary>

1. Two disks should be there, and one is missing. The array works without protection.
2. The soft limit can be passed for a grace time. The hard limit cannot.
3. The server treats root of the client as `nobody`.
4. `sudo mdadm /dev/md0 --fail /dev/sdb1`, then `--remove /dev/sdb1`, then `--add /dev/sdc1`. Then watch `/proc/mdstat`.
5. `sudo lvcreate -s -L 5G -n before-upgrade /dev/vg0/root`
6. A line `/srv/media 198.51.100.0/24(ro,sync,no_subtree_check)` in a file in `/etc/exports.d/`, then `sudo exportfs -ra`.
7. No. When the space for changes was full, the old blocks could no longer be kept, and the snapshot became invalid. Remove it.
8. An NFS server does not answer, and the mount is `hard`. `df -l` (local) leaves out network filesystems, so it answers. Check the server and the network.
9. NFS uses the numbers of users. The same number belongs to another name on this machine.
10. RAID 6: any two disks can fail, also during the long rebuild, and 6 of 8 disks are usable. RAID 10 is faster, but only half is usable.
11. Yes. It helps against people who get the disk or a copy of it at the provider. It does not help against an attacker on the running server. Ask who holds the key.
12. NFS is simple, but one more server that can fail. A block device on both machines destroys a normal filesystem. Object storage scales best, but the program must support it.

</details>

### More practice: read the output

1. `/proc/mdstat` shows `[4/3] [UU_U]`. Which RAID levels could this be, and what do you do first?
2. Your backup runs each night at 1:00. At 23:00 the disk dies. How much is lost, and what is the name of this number?

<details>
<summary>Solutions</summary>

1. Four disks, one is missing. The data is there, so it can be RAID 5, 6 or 10. First check that the backup is good, and then replace the disk.
2. 22 hours of work. The allowed value is called RPO.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "The program lab-writer cannot save files on `/mnt/lab-raid`, but `df` shows that
the disk is nearly empty." Fix it. Then find out if there is another problem with this storage that nobody
has reported.

<details>
<summary>Solution</summary>

1. `sudo -u lab-writer dd if=/dev/zero of=/mnt/lab-raid/data/new bs=1M count=20` says `Disk quota exceeded`. The text names the cause.
2. `sudo repquota /mnt/lab-raid` shows a hard limit of 2048K for `lab-writer`.
3. Remove or raise the limit: `sudo setquota -u lab-writer 0 0 0 0 /mnt/lab-raid`.
4. The hidden problem: `cat /proc/mdstat` shows `loop42[1](F)` and `[U_]`. The mirror has only one disk left.
5. `sudo mdadm /dev/md/lab --remove /dev/loop42`, then `sudo mdadm /dev/md/lab --add /dev/loop43`. After a moment, `/proc/mdstat` shows `[UU]`.
6. Test: the `dd` command works.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the file that shows the state of all software RAID arrays.
= /proc/mdstat
! `[UU]` is good, and `[U_]` means that a disk is missing.

? One disk of a mirror has failed. What do the users notice?
+ Usually nothing
- All files are gone
- The filesystem is read-only
! That is why you need an alarm.

? Which RAID level survives any two failed disks?
- RAID 0
- RAID 5
+ RAID 6
! RAID 10 survives two only if they are not in the same pair.

? What does an LVM snapshot store at the moment when you create it?
- A full copy of the volume
+ Nothing yet, and later the old blocks that are about to change
- Only the names of the files
! That is why it is created at once, and why it needs space later.

? What happens when a snapshot is 100% full?
+ It becomes invalid
- The volume stops
- It grows by itself
! Watch `Data%` in `lvs`.

? The LUKS header is damaged, but you know the passphrase. Can you read the data?
- Yes, always
+ No, unless you have a backup of the header
- Yes, with `e2fsck`
! The passphrase only opens the key in the header.

? What must you do before `e2fsck` repairs a filesystem?
+ Unmount it
- Delete the journal
- Format it
! Repairing a mounted filesystem destroys it.

? A user gets an error when writing, but `df` shows free space. Which command shows limits for each user? Type it without `sudo` and without the path.
= repquota
~ quota
! The error text is "Disk quota exceeded".

? `sudo touch` on an NFS mount says "Permission denied". Which default is the reason? Type its name.
~ root_squash
! Root of the client becomes `nobody` on the server.

? How does an NFS server with the normal security mode recognize a user?
- By the password
- By the name
+ By the number of the user
! Use the same IDs on all machines.
```

## Common mistakes

- **"We have RAID, so we need no backup."** RAID copies your `rm` to all disks at once.
- **A RAID without an alarm.** The first failure is silent.
- **Pulling the wrong disk.** Compare the serial number.
- **`mkfs` or `luksFormat` on the wrong device.** Read `lsblk` again before you press Enter.
- **Forgotten snapshots.** They fill up and slow down writes.
- **`no_root_squash` to fix a permission problem.** Anybody with root on a client then has root rights on your files.
- **A space in an exports line** between the network and the options.

## In production

- **Cloud:** the provider already mirrors the blocks of a disk. You do not need RAID 1 there. RAID 0 over several disks is sometimes used for speed. Snapshots of the provider are stored separately and are closer to a backup.
- **Kubernetes:** a volume with `ReadWriteOnce` is a block device for one node, and `ReadWriteMany` is usually NFS or a similar system.
- **Databases** want `hard` NFS mounts, or better no NFS. Read the documentation of the database first.
- **Restore tests:** plan one every few months. Measure how long it takes. This number answers the question "when are we back?".

## Oral questions

1. *A disk in a RAID 1 fails. What do you do?* Strong answer: state, backup, cause, correct serial number, replace, watch the rebuild. ([RAID: a disk dies](#raid-a-disk-dies))
2. *How does an LVM snapshot work, and why is it not a backup?* Strong answer: old blocks are copied before a change, limited space, same disks. ([LVM snapshots](#lvm-snapshots-go-back-in-time))
3. *What does disk encryption protect against?* Strong answer: a disk in the wrong hands, not an attacker on the running system, and the header. ([Encrypt a disk](#encrypt-a-disk-with-luks))
4. *A filesystem does not mount. Describe your steps.* Strong answer: `dmesg`, state of the disk, copy, test without changes, repair unmounted. ([Repair a filesystem](#repair-a-filesystem))
5. *Why does `df` hang on a machine with an NFS mount?* Strong answer: hard mount, state `D`, why this is intended, where to look. ([NFS](#nfs-share-a-directory))

## Cheat sheet

| Task | Command |
| --- | --- |
| State of the RAID | `cat /proc/mdstat`, `sudo mdadm --detail /dev/md0` |
| Replace a disk | `mdadm /dev/md0 --fail X`, `--remove X`, `--add Y` |
| Health of a disk | `sudo smartctl -a /dev/sda` |
| Create a snapshot | `sudo lvcreate -s -L 5G -n snap /dev/vg/data` |
| Go back to it | `sudo lvconvert --merge /dev/vg/snap` |
| Open an encrypted disk | `sudo cryptsetup open /dev/X name` |
| Check ext4 without changes | `sudo e2fsck -n /dev/X` |
| Set a quota | `sudo setquota -u USER SOFT HARD 0 0 /mnt` |
| Show quotas | `sudo repquota /mnt` |
| Reload and show NFS shares | `sudo exportfs -ra`, `sudo exportfs -v` |

## Primary sources

- [Linux kernel: RAID arrays](https://docs.kernel.org/admin-guide/md.html)
- [cryptsetup: frequently asked questions](https://gitlab.com/cryptsetup/cryptsetup/-/wikis/FrequentlyAskedQuestions)
- `man 8 mdadm`, `man 8 lvcreate`, `man 8 lvconvert`, `man 8 cryptsetup`, `man 8 e2fsck`
- `man 8 setquota`, `man 5 exports`, `man 5 nfs`

```next
You read `[U_]` with other eyes now, and you know which net catches which fall.
The new disk is here. The disks of beans sit inside the case, so for the change it must be switched off, and on again. You press the button. The fan starts. And then white letters on black: `You are in emergency mode`. Mira opens in 40 minutes.
/linux/10-boot/ | Boot and recovery
```
