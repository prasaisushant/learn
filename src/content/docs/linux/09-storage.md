---
title: Storage and mounts
description: How disks, partitions, LVM, filesystems and fstab fit together, and how to grow a volume without downtime.
sidebar:
  order: 9
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, e2fsprogs 1.47.2, LVM2.*

## Why this matters

A disk alert fires at 95%. An engineer doubles the disk in the cloud console and
goes back to bed. At 04:00 the database stops: the disk is bigger, but the
partition, the volume and the filesystem still have their old size.

## Objectives

After this page you can:

- name each layer between a disk and a file
- create a filesystem and mount it so that it returns after a reboot
- write a safe `/etc/fstab` line and check it before rebooting
- build and grow an LVM volume while it is in use
- diagnose a filesystem that is read-only, busy or slow

## Prerequisites

- [Files, inodes and links](/linux/02-files/)

## Mental model

Storage is a stack. When you grow it, start at the bottom and enlarge every layer.
When you shrink it, start at the top.

```mermaid
flowchart BT
  D["Disk: /dev/vda, /dev/nvme0n1"] --> P["Partition: /dev/vda1"]
  P --> PV["LVM physical volume"]
  PV --> VG["Volume group: a pool of space"]
  VG --> LV["Logical volume: /dev/lab/data"]
  LV --> FS["Filesystem: ext4 or XFS"]
  FS --> M["Mount point: /srv/data"]
```

Partitions, LVM, encryption and RAID are all optional layers. A filesystem can sit
directly on a disk.

## In depth

### See what you have

```console
$ lsblk
NAME       MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
loop0        7:0    0  512M  0 loop
└─lab-data 252:0    0  200M  0 lvm  /mnt/lab-data
loop1        7:1    0  512M  0 loop
```

`lsblk -f` adds the filesystem type and UUID. `findmnt` shows mounts as a tree.

Names such as `/dev/sda` are given in the order the kernel finds disks, so they
can change at the next boot. Use the UUID, a label, or an LVM name instead.

### Partitions

GPT is the current partition table format. It supports disks over 2 TB and keeps
a backup copy at the end of the disk. `parted -l` or `sudo fdisk -l` prints it.
On a cloud image, `sudo growpart /dev/vda 1` enlarges partition 1 into the free
space behind it. Note the space before the number.

### Filesystems

| | ext4 | XFS |
| --- | --- | --- |
| Create | `mkfs.ext4` | `mkfs.xfs` |
| Grow while mounted | `resize2fs DEVICE` | `xfs_growfs MOUNTPOINT` |
| Shrink | Only unmounted | Limited and rarely used. Plan as if you cannot |
| Inodes | Fixed at creation | Created when needed |
| Check | `fsck.ext4`, unmounted | `xfs_repair`, unmounted |

Both keep a journal, which makes the structure consistent after a crash. It does
not promise that the last data written by an application is there. Programs that
need this call `fsync`.

### Mounting and fstab

```text
# device                                   mount point  type  options          dump pass
UUID=57a381aa-c720-445b-af59-1ac2b6efcc8b  /srv/data    ext4  defaults,nofail  0    2
```

| Option | Effect |
| --- | --- |
| `defaults` | `rw,suid,dev,exec,auto,nouser,async` |
| `nofail` | Boot continues if the device is missing |
| `x-systemd.device-timeout=10s` | Wait 10 seconds for the device, not 90 |
| `noexec,nosuid,nodev` | Block running programs, set-UID and device files |
| `_netdev` | Needs the network first |
| `ro` | Read-only |

The last field is the check order at boot: 1 for the root filesystem, 2 for others
and 0 for none.

**A missing device without `nofail` stops the boot.** Check every change before
you reboot:

```console
$ sudo findmnt --verify
/mnt/x
   [E] unreachable on boot required target: No such file or directory
   [E] unreachable on boot required source: UUID=deadbeef-0000-0000-0000-000000000000

0 parse errors, 2 errors, 0 warnings
$ sudo systemctl daemon-reload && sudo mount -a
```

`mount -a` mounts everything in fstab that is not mounted. It does not apply
changed options to a filesystem that is already mounted. For that, use
`sudo mount -o remount /srv/data`.

### LVM

```console
$ sudo pvcreate /dev/loop0
$ sudo vgcreate lab /dev/loop0
$ sudo lvcreate -L 200M -n data lab
$ sudo mkfs.ext4 /dev/lab/data
$ sudo mount /dev/lab/data /mnt/lab-data
```

`-L` is the size and `-n` the name. `-l 100%FREE` uses all free space. LVM hands
out space in extents of 4 MB, so 512 MB of disk gives 508 MB of usable space.

Later, add a disk and grow the volume while it is mounted:

```console
$ sudo vgextend lab /dev/loop1
$ sudo lvextend -L 700M /dev/lab/data
$ df -h /mnt/lab-data
/dev/mapper/lab-data  172M  152K  158M   1% /mnt/lab-data
$ sudo resize2fs /dev/lab/data
$ df -h /mnt/lab-data
/dev/mapper/lab-data  647M  152K  619M   1% /mnt/lab-data
```

`lvextend` alone changes nothing that a user can see. `lvextend -r` grows the
filesystem in the same step.

An LVM **snapshot** is a point-in-time view that stores only changed blocks. If
its space fills up, it becomes invalid. It lives on the same disks, so it is not a
backup.

### RAID in one table

| Level | Survives | Usable space from n disks |
| --- | --- | --- |
| 0 | Nothing | n |
| 1 (mirror) | All but one disk | 1 |
| 5 | One disk | n - 1 |
| 6 | Two disks | n - 2 |
| 10 | One disk in each mirror pair | n / 2 |

RAID protects against disk failure. It does not protect against deletion or
corruption.

### Read-only filesystems

ext4 can switch to read-only when it finds an error, if mounted with
`errors=remount-ro`. Ubuntu cloud images use that option for the root filesystem.
Read `sudo dmesg` before you remount it as writable. The disk may be failing, and
more writes can make the damage worse.

### When a filesystem does not let go

`umount` says "target is busy" when a process has an open file there, or has its current directory
there. Often it is your own shell. Find it, and then stop the process or leave with `cd`:

```bash
sudo fuser -vm /mnt/x        # processes that use this filesystem
sudo lsof /mnt/x             # the same with the names of the files
```

`-m` means "the whole filesystem", and `-v` shows user and command. `umount -l` only hides the mount
until the process ends. It does not solve the cause.

### Snapshot, replica, backup

These three are often mixed up:

| | What it is | Does it help after `rm` by mistake? | After the disk dies? |
| --- | --- | --- | --- |
| Snapshot | The state at one moment, on the same storage | Yes | No |
| Replica | A second copy that follows every change | No, it deletes too | Yes |
| Backup | A separate copy with a history | Yes | Yes |

A backup counts only when you have tested the restore.

## Worked example

**Problem:** a cloud disk was enlarged from 20 GB to 40 GB, but `df` still shows
20 GB.

Check each layer from the bottom:

1. `lsblk`: does the disk show 40G? If not, the kernel has not seen the change yet. Virtio and NVMe disks normally update by themselves.
2. Is the partition still 20G? Run `sudo growpart /dev/vda 1`.
3. Is there LVM? Run `sudo pvresize /dev/vda1`, then `sudo lvextend -l +100%FREE /dev/vg/lv`.
4. Filesystem: `sudo resize2fs /dev/vda1`, or the LVM path. For XFS, `sudo xfs_growfs /`.
5. `df -h` to confirm.

The first layer that shows the old size is where you continue.

## Demo lab

Files are in
[`labs/linux/09-storage`](https://github.com/prasaisushant/learn/tree/main/labs/linux/09-storage).
The lab uses files as disks, through loop devices.

1. `sudo ./setup.sh`. Note the two device names it prints. Your numbers can differ.
2. Create the physical volume, volume group, logical volume and filesystem as above, using the first device.
3. `sudo mkdir -p /mnt/lab-data && sudo mount /dev/lab/data /mnt/lab-data`. Expected: about 172M in `df -h`.
4. Add the second device and grow to 700M. Expected: `df` changes only after `resize2fs`.
5. Compare the layers:

   ```console
   $ sudo vgs; sudo lvs
     VG  #PV #LV #SN Attr   VSize    VFree
     lab   2   1   0 wz--n- 1016.00m 316.00m
     LV   VG  Attr       LSize
     data lab -wi-ao---- 700.00m
   ```

6. Add an fstab line with the UUID from `sudo blkid /dev/lab/data`, then run `sudo findmnt --verify`.
   Expected: `Success, no errors or warnings detected`.
7. `sudo ./teardown.sh`.

## Exercises

**Recall**

1. Name the layers from disk to mount point when LVM is used.
2. What does `nofail` do?
3. Which command grows XFS, and what is its argument?

**Apply**

4. Write an fstab line for an XFS volume with label `backup` that must not block boot and must not allow programs to run.
5. Add 5 GB to `/dev/vg0/var` and its filesystem with one command.
6. Show the UUID and type of every block device.

**Troubleshoot**

7. `umount` says "target is busy". What do you do?
8. Writes fail with "Read-only file system". What do you check first?
9. After a reboot, data that was in `/srv/data` is gone, but the disk is fine. Why?

**Design**

10. Would you put a database on LVM in the cloud? Give reasons for and against.
11. Which directories deserve their own filesystem on a server?
12. Compare a snapshot, a replica and a backup.

<details>
<summary>Solutions</summary>

1. Disk, partition, physical volume, volume group, logical volume, filesystem, mount point.
2. The boot continues if the device is missing.
3. `xfs_growfs`, with the mount point.
4. `LABEL=backup /backup xfs defaults,nofail,noexec,nosuid,nodev 0 0`. XFS has nothing to check at boot, so the last field is 0.
5. `sudo lvextend -r -L +5G /dev/vg0/var`
6. `lsblk -f` or `sudo blkid`
7. `sudo fuser -vm /mnt/x` or `lsof /mnt/x`, then stop the process or leave the directory. `umount -l` only hides the problem.
8. `sudo dmesg` for disk or filesystem errors, then `findmnt` for the mount options.
9. The disk was mounted by hand and is not in fstab. You are looking at the empty directory below it.
10. For: snapshots, joining several disks, online growth. Against: cloud disks already grow and have snapshots, and another layer adds steps and mistakes.
11. `/var` or `/var/log`, database data, and home directories, so that one cannot fill another.
12. A snapshot is quick and local. A replica gives availability but copies mistakes as well. A backup is separate, has history, and counts only if a restore was tested.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`. It wipes the
two lab disks only.

**What the user reports:** "I need to store 300 MB in `/mnt/lab-data`. First it
said read-only file system. A colleague extended the volume to 700 MB, but I still
can't use it."

It must also still work after a reboot. Do not reboot to test. Use `findmnt`.

<details>
<summary>Solution</summary>

1. `findmnt /mnt/lab-data` shows `ro`. `sudo dmesg` shows no disk error, so look at the configuration: `/etc/fstab` has `defaults,ro,nofail`. Remove `ro`, run `sudo systemctl daemon-reload`, then `sudo mount -o remount,rw /mnt/lab-data`.
2. The write fails with "No space left on device". `sudo lvs` shows 700M but `df -h` shows about 170M. The filesystem was never grown: `sudo resize2fs /dev/lab/data`.
3. Prove it: `sudo dd if=/dev/zero of=/mnt/lab-data/new bs=1M count=300`, and `sudo findmnt --verify` for the next boot.

A plain `mount -o remount /mnt/lab-data` also reads fstab. Fixing only the running
mount would bring the fault back at the next boot.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Why does fstab use a UUID and not `/dev/sdb1`?
- UUIDs are faster
+ Kernel names can change between boots
- `/dev/sdb1` is not allowed
! The UUID belongs to the filesystem itself.

? You make a disk larger. Which layer do you grow last?
- The partition
- The physical volume
- The logical volume
+ The filesystem
! Work from the bottom to the top.

? You need an XFS filesystem that is half as big. What do you plan?
- `xfs_growfs` with a smaller size
+ A new filesystem and a copy of the data
- Nothing, it shrinks by itself
! Plan as if XFS cannot shrink.

? A device in fstab is missing at boot, and the line has no `nofail`. What happens?
- The line is skipped
+ The boot stops in emergency mode after a timeout
- The device is created
! `local-fs.target` needs every filesystem without `nofail`.

? Which option of `lvextend` also grows the filesystem? Type it.
= -r
= --resizefs
! Without it, the space is there but the filesystem does not use it.

? Is RAID 1 a backup?
- Yes, there are two copies
+ No
! A deletion or an encryption attack reaches both disks at once.

? Which command checks fstab without mounting anything?
- `mount -a`
+ `findmnt --verify`
- `lsblk`
! Run it before each reboot after a change.

? What is a volume group?
- A set of users
+ A pool of space from one or more physical volumes
- A filesystem over several disks
! Logical volumes are cut from this pool.

? What does the last number of an fstab line control?
- The mount order
+ The order of filesystem checks at boot
- The backup level
! Root uses 1, others 2, and 0 means no check.

? The filesystem has a journal. Can data be lost in a crash?
- No
+ Yes, data that was not yet written to disk
! The journal protects the structure. A program must call `fsync` to be sure about its data.
```

## Common mistakes

- **Editing fstab and rebooting to see what happens.**
- **Running `fsck` on a mounted filesystem.** It can destroy it.
- **Growing the disk and stopping there.**
- **Mounting over a directory that has data.** The data is hidden, not deleted, and still uses space.

## In production

- **Containers:** the writable layer is temporary. Data belongs in a volume.
- **Kubernetes:** a PersistentVolumeClaim can grow if its StorageClass has `allowVolumeExpansion: true`. The driver then does the filesystem step.
- **Cloud:** disks belong to one zone. A machine in another zone cannot attach them.

## Oral questions

1. *`df` still shows the old size after we grew the disk. Why?* Strong answer: layers, checked from the bottom, with the command for each.
2. *How do you add a data disk safely?* Strong answer: identify the disk with certainty, filesystem, UUID, fstab with `nofail`, verify, mount, test.
3. *When is LVM worth it?* Strong answer: flexibility and snapshots against another layer.
4. *A filesystem became read-only. What now?* Strong answer: kernel log, disk health, take a copy, unmounted check, not a blind remount.
5. *What does fsync give you?* Strong answer: data on stable storage, its cost, and why databases depend on it.

## Cheat sheet

| Task | Command |
| --- | --- |
| Disks and filesystems | `lsblk -f` |
| Mounts and options | `findmnt` |
| Check fstab | `sudo findmnt --verify` |
| Grow a partition | `sudo growpart /dev/vda 1` |
| Grow LVM and filesystem | `sudo lvextend -r -l +100%FREE /dev/VG/LV` |
| LVM overview | `sudo pvs; sudo vgs; sudo lvs` |
| Who blocks an unmount | `sudo fuser -vm /mnt/x` |

## Primary sources

- [`fstab(5)`](https://man7.org/linux/man-pages/man5/fstab.5.html), [`mount(8)`](https://man7.org/linux/man-pages/man8/mount.8.html), [`findmnt(8)`](https://man7.org/linux/man-pages/man8/findmnt.8.html)
- [`systemd.mount(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.mount.html): `nofail` and device timeouts
- `man 8 lvm`, `man 8 lvextend`, `man 8 resize2fs`, `man 8 xfs_growfs`
- [Kernel documentation: ext4](https://docs.kernel.org/filesystems/ext4/index.html) and [XFS](https://docs.kernel.org/filesystems/xfs/index.html)
