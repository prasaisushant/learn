---
title: Storage and mounts
description: How disks, partitions, LVM, filesystems and fstab fit together, and how to grow a volume without downtime.
sidebar:
  order: 9
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, e2fsprogs 1.47.2, LVM2.*

```story
The backup disk lies on the shelf. Its cable lies next to it.
Somebody has pulled it out while cleaning, seven months ago. But the script has reported "finished" every night. "Then where are the backups?" asks Mira.
You look again. In the directory `/mnt/backup` lie 60 GB. No disk is behind it. So all backups were written onto the **same disk** that they should protect, and they have nearly filled it up. Without one single error.
```

```guess
? A disk is not connected, and a script writes into its directory `/mnt/backup`. What happens?
- The script stops with an error
- The data waits until the disk is back
+ The data lands on the main disk
! For Linux, `/mnt/backup` is first of all a normal directory. Only when a disk is mounted there does it become a door to another place. Without the disk, the door leads into the same old room.
```

## The basics first

A new disk is a piece of empty land. You cannot put a book on a meadow. Four things must happen first:

```scene
title From empty land to the first file
d disk 0,0.6 "Disk" "empty land"
p tool 34,0.6 "Partition" "a fence"
f list 67,0.6 "Filesystem" "shelves, catalogue"
m folder 100,0.6 "Mount" "a door"
d -- p
p -- f
f -- m
step The **disk** arrives. It has a name such as `/dev/sdb`, and nobody can use it yet. | | hi d
step The **partition** puts a fence around a piece of it. | d>p "parted" blue | hi p
step The **filesystem** builds shelves and an empty catalogue. Now files are possible. | p>f "mkfs" orange | hi f
step The **mount** gives it a door in your house, for example `/srv/data`. Now you can go in. | f>m "mount" green | hi m
```

Remember this row. Nearly every fault on this page has the same reason: one of the four steps is missing, or still has its old size.

```boxes
title The disk was enlarged from 20 to 40 GB. Why does df still show 20?
row Disk
seg 40 GB | new | green
row Partition
seg 20 GB | the fence stands in the old place | red
seg | unused | gray
row Filesystem
seg 20 GB | shelves only as far as the fence | red
seg | unused | gray
```

:::tip[First visit?]
Do [A new disk, from zero to a file](#a-new-disk-from-zero-to-a-file) yourself. It uses a practice disk, so you cannot break anything. Then read [fstab](#mounting-and-fstab). LVM can wait.
:::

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

### Storage in plain words

You know the four steps from the picture. Here they are with their names and commands:

| Step | With land and books | With storage | Command |
| --- | --- | --- | --- |
| 1 | You buy the land | **Disk** `/dev/vda` | `lsblk` |
| 2 | You divide it with fences | **Partition** `/dev/vda1` | `parted`, `fdisk` |
| 3 | You build a library with shelves and a catalogue | **Filesystem** `ext4` | `mkfs.ext4` |
| 4 | You open a door, so that people can enter | **Mount** at `/srv/data` | `mount` |

A new disk is empty land. You cannot put a file on it, because there is no catalogue that remembers where the file is. And a library without a door
is useless, even when it is full.

This also explains the most common problem. When you buy more land behind the fence, the library does not grow by itself. Somebody must move the fence, and then add
shelves. So "I made the disk bigger, but `df` shows the old size" means: steps 2 and 3 are missing.

**LVM** is an extra step between 2 and 3. You put several pieces of land into one pool, and cut pieces of any size from it.

### A new disk, from zero to a file

We do all four steps on a practice disk. A **loop device** makes a file look like a disk, so nothing on your machine is in danger:

```bash
sudo truncate -s 300M /var/tmp/d1.img                # an empty file of 300 MB
sudo losetup -fP --show /var/tmp/d1.img              # prints the name, for example /dev/loop0
```

`-f` takes the first free device, `-P` looks for partitions, and `--show` prints the name. On a real server, the disk has a name such as `/dev/sdb` or `/dev/nvme1n1`.

> **Before you go on, be sure that you have the correct disk.** `mkfs` deletes what is there, and the warning is small. `mkfs.ext4` asks `Proceed anyway? (y,N)` when it finds an old filesystem, but only in a terminal. In a script it asks nothing and starts. `mkfs.xfs` refuses until you add `-f`. An empty-looking disk that belongs to a database or to RAID may give no warning at all. Compare the size in `lsblk`, and check that it has no mount point. Then
> check once more.

**Step 1 and 2: a partition.**

```console
$ sudo parted -s /dev/loop0 mklabel gpt mkpart data ext4 1MiB 200MiB
$ lsblk /dev/loop0
NAME      MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
loop0       7:0    0  300M  0 loop
└─loop0p1 259:0    0  199M  0 part
```

Two units appear on this page. `MiB` counts in steps of 1024, and `MB` in steps of 1000. So a disk of 12 GiB is also 12.9 GB. `lsblk` and `df -h` count in 1024 and write only `M` and `G`. `parted` prints in 1000. If two tools show different sizes for the same disk, this is usually the reason.

- `-s` (script) asks no questions.
- `mklabel gpt` writes a new, empty partition table. **An old table is gone.**
- `mkpart data ext4 1MiB 200MiB` creates a partition with the name `data` from 1 MiB to 200 MiB. The first MiB stays free, so that the partition starts at a good position for all disks. `ext4` here is only a note. It creates no filesystem.

**Step 3: a filesystem.**

```console
$ sudo mkfs.ext4 -L data /dev/loop0p1
Creating filesystem with 50944 4k blocks and 50944 inodes
Filesystem UUID: dda7a479-a06d-4058-b896-9cb9ad488fbd
Superblock backups stored on blocks:
	32768

Allocating group tables: done
Writing inode tables: done
Creating journal (4096 blocks): done
Writing superblocks and filesystem accounting information: done
```

| Line | Meaning |
| --- | --- |
| `50944 4k blocks` | The space is cut into blocks of 4 KB. 50944 × 4 KB = 199 MB. A file always uses whole blocks |
| `50944 inodes` | At most this many files. **You cannot change this later** on ext4 |
| `Filesystem UUID` | A unique number for this filesystem. You use it in `/etc/fstab` |
| `Superblock backups` | Copies of the first page, for [a repair](/linux/25-storage-advanced/#repair-a-filesystem) |
| `journal` | A notebook. ext4 first writes there what it will change. After a power failure, it reads the notebook and finishes or forgets the change |

`-L data` gives it a label, a name for people.

**Step 4: mount it.**

```console
$ sudo mkdir -p /srv/data
$ sudo mount /dev/loop0p1 /srv/data
$ df -hT /srv/data
Filesystem     Type  Size  Used Avail Use% Mounted on
/dev/loop0p1   ext4  171M  152K  157M   1% /srv/data
```

The partition has 199 MB, but `Size` says 171 MB. The rest is the catalogue: the inodes and the journal. And `Avail` is less than `Size` minus `Used`, because
ext4 keeps 5% for root. The meaning of all `df` columns is in [Files](/linux/02-files/#is-the-disk-full-df-and-du).

The new directory `/srv/data` belongs to root. For an application, change it **after** the mount: `sudo chown app: /srv/data`. (`app:` means the user `app` and its main group.)

**What about files that were in the directory before?** The mount covers them, like a carpet over a stain. They are not deleted:

```console
$ sudo umount /srv/data              # the disk goes, the directory stays
$ sudo touch /srv/data/hidden        # now this is on the root disk
$ sudo mount /dev/loop0p1 /srv/data
$ ls /srv/data
lost+found
$ sudo umount /srv/data
$ ls /srv/data
hidden
```

This is a real problem on servers. If a data disk was not mounted for one night, the application wrote its files into the empty directory, on the root disk. After the mount
they are invisible, but they still use space. `df` then shows a full disk, and `du` cannot find the reason. To look under the carpet, use
`sudo mount --bind / /mnt`, and look into `/mnt/srv/data`.

`lost+found` is a directory of ext4 for files without a name that a repair finds. Leave it there.


### See what you have

```tree
title What lsblk shows: a disk and what is on it
disk vda | the whole disk, 12 GB
  tool vda1 | a partition, 10 GB
    folder / | mounted here
  tool vda13 | another one
    folder /boot | mounted here
disk vdb | a new disk. Nothing below it: still empty land
```

```console
$ lsblk -o NAME,MAJ:MIN,RM,SIZE,RO,TYPE,FSTYPE,UUID,MOUNTPOINTS
NAME    MAJ:MIN RM  SIZE RO TYPE FSTYPE  UUID                                 MOUNTPOINTS
sr0      11:0    1  366K  1 rom  iso9660 2026-12-22-05-52-32-00
vda     253:0    0   12G  0 disk
├─vda1  253:1    0 10.9G  0 part ext4    d49dc942-4b60-458f-8636-2d5210309304 /
├─vda13 253:13   0 1023M  0 part ext4    2da8deec-49b6-4c76-8dfe-36d8dbc10d04 /boot
├─vda14 253:14   0    4M  0 part
└─vda15 253:15   0  106M  0 part vfat    623A-B480                            /boot/efi
```

| Column | Meaning |
| --- | --- |
| `NAME` | The tree shows what lies on what: `vda1` is a part of `vda` |
| `MAJ:MIN` | The numbers by which the kernel knows the device. The first one is the kind of driver, the second one the device. Error messages sometimes show only these numbers |
| `RM` | 1: can be removed, such as a USB stick or a CD |
| `SIZE` | The size of this layer, **not** the free space. Free space is a matter of the filesystem: `df` |
| `RO` | 1: read-only |
| `TYPE` | `disk`, `part` (partition), `lvm`, `crypt` (encrypted), `raid1`, `loop` (a file as a disk), `rom` |
| `FSTYPE` | What is on it: `ext4`, `xfs`, `vfat`, `swap`, `LVM2_member`, `crypto_LUKS`. Empty: nothing known, so possibly a new disk |
| `UUID` | The unique number of the filesystem |
| `MOUNTPOINTS` | Where it is mounted. Empty: not mounted |

Plain `lsblk` shows fewer columns. `lsblk -f` is a short form for the filesystem columns, with `FSAVAIL` (free space) and `FSUSE%`.

**The names of disks:**

| Name | Kind |
| --- | --- |
| `/dev/sda`, `sdb` | SATA, SAS, USB, and many virtual disks |
| `/dev/nvme0n1` | NVMe: controller 0, disk 1. Its partitions have a `p`: `nvme0n1p1` |
| `/dev/vda` | A virtual disk of KVM (virtio) |
| `/dev/xvda` | A virtual disk of Xen, for example older AWS machines |
| `/dev/mapper/...`, `/dev/dm-0` | LVM and encryption |
| `/dev/md0` | RAID of Linux |

The kernel gives the names in the order in which it finds the disks. So `sdb` can be `sdc` after the next boot. **Never write such a name into `/etc/fstab`.** Use the UUID, a label, or an LVM name instead.
`ls -l /dev/disk/by-uuid/` and `/dev/disk/by-id/` show which name belongs to which disk now. The second one has the serial numbers.

```console
$ sudo blkid /dev/loop0p1
/dev/loop0p1: LABEL="data" UUID="dda7a479-a06d-4058-b896-9cb9ad488fbd" BLOCK_SIZE="4096" TYPE="ext4" PARTLABEL="data" PARTUUID="f7561b7e-ffc2-44d3-b4c1-0f848555c40a"
```

`UUID` and `LABEL` belong to the filesystem. `PARTUUID` and `PARTLABEL` belong to the partition. If you create a new filesystem, the `UUID` changes, and your old `fstab` line is wrong. This is a common reason
for a machine that does not boot.

`findmnt` shows the mounts:

```console
$ findmnt /srv/data
TARGET    SOURCE       FSTYPE OPTIONS
/srv/data /dev/loop0p1 ext4   rw,relatime
```

`TARGET` is the directory, `SOURCE` the device, and `OPTIONS` are the options that are active **now**. They can differ from those in `fstab`.

**The names below `/dev/disk`** are symbolic links to the real devices. Each directory names the disks by something else:

| Directory | The name comes from |
| --- | --- |
| `by-id` | Model and serial number of the disk |
| `by-path` | The place where it is plugged in |
| `by-uuid` | The filesystem on it |

**Two sizes of a sector.** Modern disks write in pieces of 4096 bytes (the **physical** sector). But many still pretend to have pieces of 512 bytes (the **logical** sector), because old programs want that. If somebody writes 512 bytes, the disk must read the big piece, change a part of it, and write it back. That is slow.

**What is `dm-3`?** `iostat` and the kernel use such names for LVM and encrypted disks. Three ways to the real name:

```bash
ls -l /dev/mapper                  # links such as  vg1-data -> ../dm-3
cat /sys/block/dm-3/dm/name        # only the name
lsblk -s /dev/dm-3                 # the tree upside down: what lies below it?
```

### Partitions

The partition table is a small list at the start of the disk: "part 1 goes from here to there".

| | MBR (`msdos`) | GPT |
| --- | --- | --- |
| Age | 1983 | Current |
| Largest disk | 2 TB | Practically no limit |
| Number of partitions | 4 primary ones. More only with a trick | 128 |
| Safety | One copy | A second copy at the end of the disk, and a checksum |

```console
$ sudo parted -s /dev/vda print
Model: Virtio Block Device (virtblk)
Disk /dev/vda: 12.9GB
Sector size (logical/physical): 512B/512B
Partition Table: gpt
Disk Flags:

Number  Start   End     Size    File system  Name             Flags
13      1049kB  1074MB  1073MB  ext4                          bls_boot
14      1075MB  1079MB  4194kB                                bios_grub
15      1079MB  1190MB  111MB   fat32                         boot, esp
 1      1190MB  12.9GB  11.7GB  ext4         cloudimg-rootfs
```

| Part | Meaning |
| --- | --- |
| `Sector size` | The smallest unit of the disk. Physical 4096 means a modern disk |
| `Partition Table` | `gpt` or `msdos`. `unknown` means that there is none: a new disk |
| `Number` | The number in the name: 13 is `vda13` |
| `Start`, `End`, `Size` | The place on the disk. **The order on the disk is not the order of the numbers.** Partition 1 is the last one here |
| `Flags` | What the partition is for. `esp`: the firmware looks here for the boot loader. `bios_grub`: a place for GRUB on old machines |

Why is partition 1 the last one? Because only the **last** partition can grow when the disk grows. This is a good idea also for your own disks.

`fdisk` shows the same in sectors:

```console
$ sudo fdisk -l /dev/loop0
Disk /dev/loop0: 300 MiB, 314572800 bytes, 614400 sectors
Units: sectors of 1 * 512 = 512 bytes
Disklabel type: gpt

Device       Start    End Sectors  Size Type
/dev/loop0p1  2048 409599  407552  199M Linux filesystem
```

`Start 2048` is 2048 × 512 bytes = 1 MiB. `fdisk` without `-l` is a program with menus: `p` print, `n` new, `d` delete, `w` write and quit, `q` quit
without changes. **Nothing is written before `w`.** So if you are unsure, press `q`.

**Make a partition larger.** We make our practice disk larger, as an administrator does with the disk of a virtual machine. The program `growpart` (package `cloud-guest-utils`) moves the end of a partition into the free space behind it:

```console
$ sudo truncate -s 400M /var/tmp/d1.img
$ sudo losetup -c /dev/loop0
$ lsblk /dev/loop0
NAME      MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
loop0       7:0    0  400M  0 loop
└─loop0p1 259:0    0  199M  0 part /srv/data
$ sudo growpart /dev/loop0 1
CHANGED: partition=1 start=2048 old: size=407519 end=409566 new: size=817119 end=819166
$ sudo resize2fs /dev/loop0p1
...
The filesystem on /dev/loop0p1 is now 102139 (4k) blocks long.
$ df -h /srv/data
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0p1    358M  152K  340M   1% /srv/data
```

1. `truncate` made the file behind the disk larger, and `losetup -c` told the kernel to look at the size again. On a real virtual machine, you do this step in the hypervisor.
2. `lsblk` shows the state between: the disk has 400M, but the partition still 199M.
3. `growpart /dev/loop0 1`: note the **space** before the number. The start stays 2048, so the data stays where it is. Only the size in the list changes, here in sectors of 512 bytes. `NOCHANGE` means that there is no free space behind the partition.
4. `resize2fs` grew the filesystem, and all this happened while it was mounted.

If the kernel does not notice a changed table, run `sudo partprobe /dev/sdb`.

You do not always need a partition. A data disk of a virtual machine can carry the filesystem or LVM directly. Then there is one step less when it grows. But other people may believe that the disk is empty, because
`parted` shows no partition.

**Old marks on a disk.** `wipefs` finds the marks of filesystems, RAID, LVM and partition tables. Without an option, it only shows them:

```console
$ sudo wipefs /dev/sdx
DEVICE OFFSET TYPE UUID LABEL
sdx    0x1fe  dos
$ sudo wipefs -a /dev/sdx          # asks nothing. Look twice at the name
/dev/sdx: 2 bytes were erased at offset 0x000001fe (dos): 55 aa
```

`-a` erases these marks. Then an old disk no longer looks like a part of a RAID, and nothing on it can be mounted any more. So use it only on a disk that you want to empty (`sdx` is an example; do not run it on our practice disk). `--backup` saves the erased bytes in a file. The data itself stays on the disk, so this is **no** safe way to delete secrets.

**More than four with MBR.** The old table has room for four entries. The trick: one entry is an **extended** partition. It is only a box, and in this box are more partitions, the **logical** ones. They are always numbered from 5. So a disk with `sda1`, `sda2` and `sda5` has nothing missing.

**Who writes when?** `fdisk`, `gdisk` and `cfdisk` collect your changes and write only at `w` (or *Write*). With `q` nothing has happened. `parted` writes **every** command at once. There is no way back.

**Save the table before you change it:**

```bash
sudo sfdisk -d /dev/sda > sda.table      # -d: dump, as text
sudo sfdisk /dev/sda < sda.table         # put it back
```

The file holds the layout: where each partition begins, how long it is, its type and its name. It also holds the numbers (IDs) of the disk and of each partition. It holds no data.

**Do you use the file for a second disk?** Then both disks have the same IDs, and `PARTUUID=` in `/etc/fstab` can mean either of them. Give the new disk new ones: `sudo sgdisk -G /dev/sdb` (`-G` for new GUIDs, package `gdisk`). This is for GPT. On a disk with MBR, change the ID of the disk instead, to any new number: `sudo sfdisk --disk-id /dev/sdb 0x1234abcd`.

**You deleted the table, and the machine still runs?** Do not restart. The kernel still knows the old layout. Read the beginning and the length of each partition, in sectors:

```bash
cat /sys/block/sda/sda1/start /sys/block/sda/sda1/size
```

Create the same kind of table (GPT or MBR) and the partitions again with **exactly** these numbers, and without `mkfs`. These numbers always count 512 bytes. If `fdisk` asks `Do you want to remove the signature?`, answer **No**: this is your filesystem. The data was never touched.

**`Not all of the space available ... Fix/Ignore?`** The disk of a virtual machine was enlarged. GPT keeps a copy of its table at the end of the disk, and now the end is somewhere else. Nothing is broken. Answer `Fix`.

**Why partitions begin at 1 MiB.** If a partition begins in the middle of a physical sector, every block of the filesystem lies on **two** of them, and each write costs double. Modern tools begin at sector 2048, which is 1 MiB, and this always fits. An old partition that is wrong must be created again: back up, new partition, restore.

**Make a plain partition smaller** (ext4, unmounted). The filesystem must never be bigger than its partition. So work with some space between:

1. `sudo e2fsck -f /dev/sdb1` checks it.
2. `sudo resize2fs /dev/sdb1 18G` makes the filesystem **smaller** than you want in the end.
3. Shrink the partition to 20G.
4. `sudo resize2fs /dev/sdb1` without a size fills the partition exactly.

**Make a partition of a certain size.** We want 100 MB for LVM on an **empty** practice disk. This is the talk with `fdisk`. What you type is behind the colon:

```text
$ sudo fdisk /dev/loop0
Command (m for help): g
Created a new GPT disklabel (GUID: CC443DD3-D421-4870-A457-25781C1C4592).

Command (m for help): n
Partition number (1-128, default 1):
First sector (2048-614366, default 2048):
Last sector, +/-sectors or +/-size{K,M,G,T,P} (2048-614366, default 612351): +100M

Created a new partition 1 of type 'Linux filesystem' and of size 100 MiB.

Command (m for help): t
Selected partition 1
Partition type or alias (type L to list all): lvm
Changed type of partition 'Linux filesystem' to 'Linux LVM'.

Command (m for help): p
...
Device       Start    End Sectors  Size Type
/dev/loop0p1  2048 206847  204800  100M Linux LVM

Command (m for help): w
The partition table has been altered.
```

1. `g` makes a new, empty GPT table. **Only for an empty disk!** On a disk with data, leave this step out.
2. `n` makes a new partition. For the number and the first sector, press only Enter.
3. **`+100M`** at `Last sector` is the size. With `+20G`, you get 20 GiB. Only Enter takes all the free space.
4. `t` changes the type. `L` lists all types, and `lvm` is a short name for one of them. For a normal filesystem, you do not need this step.
5. `p` shows the result. Read it before you go on.
6. `w` writes it. Until here, `q` would have changed nothing.

**An old mark that protects.** A disk with GPT has an MBR in its first sector, too. It contains only one entry, of the type `ee`, and this covers the whole disk. It is called the **protective MBR**. Old programs know nothing about GPT. They see this entry, think "full", and leave the disk alone.

**The brother of `fdisk`: `gdisk`.** It is made for GPT and uses the same keys: `p` print, `n` new, `d` delete, `t` type, `w` write, `q` quit. The types are short codes:

| Code | Type |
| --- | --- |
| `8300` | A normal Linux filesystem |
| `8200` | Swap |
| `8e00` | LVM |
| `ef00` | The EFI partition |
| `fd00` | Linux RAID |

**Careful with an old MBR disk:** `gdisk` turns the table into GPT in memory, and `w` writes that to the disk. A machine with BIOS may then no longer boot from it. If `gdisk` says `MBR: MBR only` at the start, leave with `q` and use `fdisk`.

`sudo sgdisk -p /dev/sdb` prints the table in one command, good for scripts. (On old MBR disks, the type `fd` meant "Linux raid autodetect". Today, `mdadm` finds its members without it.)

**In a script:** after `parted` or `sgdisk`, the file `/dev/sdb1` appears a moment later. So write `sudo udevadm settle` before `mkfs`. It waits until all devices are ready. This is better than a blind `sleep`.

**`Caution: invalid main GPT header, but valid backup`.** (`parted` says: `The primary GPT table is corrupt, but the backup appears OK`.) GPT has a second copy at the end of the disk, and `gdisk` uses it now. Your data was not touched. Look at the list with `p`. If it is right, `w` writes both copies new.

**After the installation of Ubuntu Server, half of the disk seems to be missing.** The installer often makes a volume group of the whole disk, but the root volume uses only a part of it. `sudo vgs` shows the rest in the column `VFree`. Take it: `sudo lvextend -r -l +100%FREE /dev/ubuntu-vg/ubuntu-lv`. (`-r` also makes the filesystem larger.) Or leave it as a reserve for snapshots.

### Filesystems: ext4 and XFS

```scene
title Why the power may fail: the journal
p gear 0,0.6 "Program"
j book 50,0.6 "Journal" "what I want to do"
d disk 100,0.6 "Catalogue" "how it is"
step A program creates a file. The filesystem writes into the journal first: "I am going to change these three places." | p>j "plan" blue | hi j
step Then it changes the catalogue. | j>d "do it" green | hi d
step The power fails in the middle. Half of the changes are done. | | hi d
step At the next start, it reads the journal and finishes the work, or drops it. The catalogue is whole again. | j>d "repair" orange | hi j
```

Both are good, and both keep a journal. Take the default of your distribution, if you have no special reason.

| | ext4 | XFS |
| --- | --- | --- |
| Default on | Ubuntu, Debian | Red Hat and its relatives |
| Create | `mkfs.ext4` | `mkfs.xfs` |
| Grow while mounted | `resize2fs DEVICE` | `xfs_growfs MOUNTPOINT` |
| Shrink | Only unmounted | Not in practice. Plan as if you cannot |
| Inodes | Fixed at creation | Created when needed |
| Check | `fsck.ext4`, unmounted | `xfs_repair`, unmounted |
| Good at | Everything, small systems | Very large files, many writers at the same time |

**What does the journal promise?** After a crash, the **structure** is correct: no file has lost its place in the catalogue. It does
not promise that the last data of an application is there. When a program writes, the data first stays in memory, and the kernel writes it to disk some seconds later. Programs that
need more call `fsync`, which means: "come back only when it is really on the disk". Databases do this at each commit. That is why they need fast disks.

`tune2fs -l` prints the settings of an ext4 filesystem:

```console
$ sudo tune2fs -l /dev/loop0p1 | grep -E "Reserved block count|Block count|Free blocks|Inode count"
Inode count:              50944
Block count:              50944
Reserved block count:     2547
Free blocks:              43570
```

2547 of 50944 blocks are 5%. Only root can use them. With `sudo tune2fs -m 1 DEVICE`, you reduce this to 1% on a large data disk. The cloud image of Ubuntu already has 0 for its root filesystem.
Three more lines are useful: `Filesystem state` (`clean` or `with errors`), `Mount count`, and `Last checked`.

**Give it a name later.** A label does not need a new format:

```bash
sudo e2label /dev/sdb1 data          # ext4
sudo xfs_admin -L data /dev/sdb1     # XFS, only when it is not mounted
```

**More or fewer inodes.** With ext4, you choose their number when you create it: `mkfs.ext4 -N 5000000` names the number, and `-i 8192` means "one inode for every 8192 bytes".

**What is an extent?** The entry "from block 5000, 2000 blocks in a row". One such line describes a big piece of a file. A list of all 2000 blocks would be much longer.

**Read an XFS.** What `tune2fs -l` is for ext4, `xfs_info` is for XFS:

```console
$ xfs_info /mnt/x
meta-data=/dev/loop4             isize=512    agcount=4, agsize=25600 blks
...
data     =                       bsize=4096   blocks=102400, imaxpct=25
...
log      =internal log           bsize=4096   blocks=16384, version=2
```

| Field | Meaning |
| --- | --- |
| `isize` | Size of an inode in bytes |
| `agcount` | The disk is divided into so many areas (*allocation groups*). They can work side by side |
| `bsize`, `blocks` | Size of a block and number of blocks. The product is the size |
| `log` | The journal: here inside, 16384 blocks |

**The check that does nothing.** `fsck` on an XFS always says "fine", because `fsck.xfs` is an empty program. XFS repairs itself from its journal at the mount. If you need a real check, use `xfs_repair`.

**Three ways to use the journal of ext4** (mount option `data=`):

| Value | Meaning |
| --- | --- |
| `ordered` | The default. First the data is written, then the entry about it |
| `writeback` | No order. Faster, but after a crash a file can contain old rubbish |
| `journal` | The data goes into the journal as well. Safe, but everything is written twice |

**Will it be checked by itself?** `tune2fs -l` shows `Maximum mount count: -1` and `Check interval: 0`. Both mean: no regular check. `tune2fs -c 30` would check after 30 mounts. `Errors behavior: Continue` means that it goes on writing after an error.

**A new XFS on an old system.** A new `mkfs.xfs` switches on functions that an old kernel does not know. The mount then fails with `wrong fs type`, and `dmesg` names the function. Create the filesystem on the **older** machine.

**The new disk is busy, and nobody uses it.** After the first mount of a big new ext4, a kernel thread named `ext4lazyinit` works in the background. `mkfs` was so fast because it left some work for later: filling the tables for the inodes with zeros. This is harmless and ends by itself. Do not measure the speed of the disk before that. With `mkfs.ext4 -E lazy_itable_init=0,lazy_journal_init=0`, everything is done at once, and `mkfs` takes longer.

**Must I defragment?** Normally not. ext4 and XFS look for a large free piece before they write, so files rarely fall into many parts. On an SSD, it helps almost nothing and wears out the disk. `sudo filefrag FILE` counts the pieces of one file. For the rare exception, there are `e4defrag` (ext4) and `xfs_fsr` (XFS).

**Make an XFS near its final size.** XFS divides the disk into large blocks, the *allocation groups*. Their size is fixed by `mkfs`. When the filesystem grows, it gets **more** groups, not bigger ones. An image of 2 GB that grows to 20 TB then has thousands of tiny groups, and this is slow.

**VFAT: the filesystem that everybody can read.** Windows, Mac, cameras and the firmware of your computer all know FAT. You need it for USB sticks and for the EFI partition. The tools are in the package `dosfstools`:

```console
$ sudo mkfs.vfat -F 32 -n USB /dev/loop0p2
mkfs.fat 4.2 (2021-01-31)
$ sudo blkid /dev/loop0p2
/dev/loop0p2: LABEL_FATBOOT="USB" LABEL="USB" UUID="AF4E-03B3" BLOCK_SIZE="512" TYPE="vfat" PARTUUID="da08c95d-..."
```

`-F 32` is the kind (FAT32), and `-n` the name. The UUID is short, with only eight signs. The line in `/etc/fstab`:

```text
UUID=AF4E-03B3  /mnt/usb  vfat  defaults,nofail,uid=1000,umask=022  0  0
```

**`nofail` is important for a stick.** Without it, the machine waits for the stick at the next start, does not find it, and stops in emergency mode, without SSH.

After `sudo systemctl daemon-reload` and `sudo mount /mnt/usb`, everything belongs to the user 1000:

```console
$ findmnt /mnt/usb
TARGET   SOURCE       FSTYPE OPTIONS
/mnt/usb /dev/loop0p2 vfat   rw,relatime,uid=1000,fmask=0022,dmask=0022,...
```

`umask` was split into `fmask` for files and `dmask` for directories. You can also set the two yourself.

| | FAT32 | exFAT | ext4, XFS |
| --- | --- | --- | --- |
| Owners, modes, links | No | No | Yes |
| Largest file | 4 GiB minus 1 byte | Very large | Very large |
| Journal | No | No | Yes |
| Create | `mkfs.vfat -F 32 -n NAME` | `mkfs.exfat -L NAME` | `mkfs.ext4`, `mkfs.xfs` |
| Check | `fsck.vfat` | `fsck.exfat` | see the [repair section](/linux/25-storage-advanced/#repair-a-filesystem) |
| Package | `dosfstools` | `exfatprogs` | already there |

`sudo fatlabel DEVICE` shows the name of a FAT filesystem, and with a second word it changes it.

**One program with several names.** `mkfs.ext4` is really `mke2fs -t ext4`. Its default values are in `/etc/mke2fs.conf`.

**Is an XFS in many pieces?** `sudo xfs_db -r -c 'frag -f' DEVICE` prints a percentage. `xfs_db` looks deep into the structure, so always use `-r` (only read). `sudo xfs_fsr -v /srv/data` puts files together while the filesystem is in use.

**Never switch off the barriers.** The disk has a small memory of its own. *Write barriers* make sure that the journal is really written before the rest. Old guides recommend `nobarrier` for more speed. A power cut can then destroy the filesystem. XFS does not have this option any more.

### Mounting and fstab

```story
You look into the file `/etc/fstab` on beans. One line belongs to the backup disk, and in the middle of it stands: `nofail`.
"If the disk is missing, go on without it, and say nothing." This is why beans started so well after the thunderstorm. And it is why nobody was warned.
One word, two sides. Without it, beans would not have started **at all**. Which of the two is better? You will have your own opinion after this section, and an even stronger one after the page about booting.
```

```boxes
title One line of fstab is one sentence with six words
row Words 1 to 3
seg UUID=... | which disk | blue
seg /srv/data | which door | green
seg ext4 | which shelves | orange
row Words 4 to 6
seg defaults,nofail | which rules | purple
seg 0 | dump: always 0 today | gray
seg 2 | check: after the root disk | gray
```

`mount` lasts until the next reboot. `/etc/fstab` is the list of what to mount at boot. Each line has six fields:

```text
# device                                   mount point  type  options          dump pass
UUID=57a381aa-c720-445b-af59-1ac2b6efcc8b  /srv/data    ext4  defaults,nofail  0    2
```

| Field | Meaning |
| --- | --- |
| 1 | What: `UUID=`, `LABEL=`, or `/dev/mapper/...` for LVM |
| 2 | Where: an existing directory. `none` for swap (space on the disk that helps out when the [memory](/linux/23-memory/#swap) is short) |
| 3 | The type: `ext4`, `xfs`, `vfat`, `nfs`, `swap` |
| 4 | Options, with commas and **without spaces** |
| 5 | For an old backup program. Always 0 |
| 6 | Order of the check at boot: 1 for the root filesystem, 2 for others, 0 for no check. Use 0 for XFS and network filesystems |

| Option | Effect |
| --- | --- |
| `defaults` | The normal values: `rw` read and write, `suid` set-UID works, `dev` device files work, `exec` programs can run, `auto` mount at boot, `nouser` only root may mount it, `async` collect writes in memory first |
| `ro`, `rw` | Read-only, or read and write |
| `nofail` | Boot continues if the device is missing |
| `x-systemd.device-timeout=10s` | Wait 10 seconds for the device, not 90 |
| `noauto` | Do not mount at boot, only by hand |
| `noexec` | Programs on it cannot be started directly. It is no complete barrier: `bash FILE` and `python3 FILE` still work, because then the program is `bash`, and the file is only read |
| `nosuid`, `nodev` | Set-UID and device files have no effect. Good for directories where strangers write |
| `relatime` (default), `noatime` | How often the [access time](/linux/02-files/) of files is written. `noatime`: never. It saves writes |
| `_netdev` | Needs the network first |
| `errors=remount-ro` | ext4: on an error, change to read-only |

You can see the effect of two of them:

```console
$ /srv/data/x.sh
run
$ sudo mount -o remount,noexec,ro /srv/data
$ /srv/data/x.sh
bash: /srv/data/x.sh: Permission denied
$ sudo touch /srv/data/n
touch: cannot touch '/srv/data/n': Read-only file system
```

Remember the first message. A script with the correct mode `rwxr-xr-x` that gives `Permission denied` is often on a filesystem with `noexec`. Check with `findmnt -T /srv/data/x.sh`.

**A missing device without `nofail` stops the boot.** Then the machine is in **emergency mode**: you get a shell for root on the console, and almost nothing else runs. SSH does not work. [Boot](/linux/10-boot/#worked-example) shows how to repair it.

So check every change before you reboot. A correct file looks like this:

```console
$ sudo findmnt --verify

0 parse errors, 0 errors, 1 warning
   [W] your fstab has been modified, but systemd still uses the old version;
       use 'systemctl daemon-reload' to reload
```

And this is a wrong one:

```console
$ sudo findmnt --verify
/mnt/x
   [E] unreachable on boot required target: No such file or directory
   [E] unreachable on boot required source: UUID=deadbeef-0000-0000-0000-000000000000

0 parse errors, 2 errors, 0 warnings
```

`target` is the directory: it does not exist. `source` is the device: nobody has this UUID. `parse errors` are typing errors in the line itself. So do these four steps, every time:

1. `sudo findmnt --verify`
2. `sudo systemctl daemon-reload`, because systemd makes a `.mount` unit from each line
3. `sudo mount -a` mounts everything in fstab that is not mounted. An error here would have been an error at boot
4. `findmnt /srv/data`, to see that it is really there

`mount -a` does not apply changed options to a filesystem that is already mounted. For that, use
`sudo mount -o remount /srv/data`.

Because each line is a unit, you can ask systemd too. The name of the unit is the path, with `-` instead of `/`:

```console
$ systemctl status srv-data.mount
● srv-data.mount - /srv/data
     Loaded: loaded (/etc/fstab; generated)
     Active: active (mounted) since Wed 2026-12-23 02:46:41 UTC; 245ms ago
      Where: /srv/data
       What: /dev/loop0p1
```

**A bind mount that stays.** It shows a directory at a second place. In `/etc/fstab` it looks like this:

```text
/srv/www  /home/anna/www  none  bind  0  0
```

There is no filesystem type, so `none` stands there, and `bind` is the option.

**What should happen after an error?** `errors=remount-ro` is one of three values:

| Value | Effect |
| --- | --- |
| `remount-ro` | Go on, but read-only. The damage cannot grow |
| `continue` | Go on writing. The damage can spread |
| `panic` | Stop the whole machine. Good for a pair of servers, where the partner takes over |

**`mount point is busy` when you switch to read-only.** Some program has a file open for writing:

```console
$ sudo mount -o remount,ro /mnt/x
mount: /mnt/x: mount point is busy.
$ sudo fuser -vm /mnt/x
                     USER        PID ACCESS COMMAND
/mnt/x:              root     kernel mount /mnt/x
                     root       2674 F.... sleep
```

The big `F` means: open for writing. Here it is the process 2674.

**A space in the path.** In `/etc/fstab`, spaces separate the columns. Quotes do not help. Write `\040` for a space:

```text
UUID=...  /srv/Team\040Files  ext4  defaults,nofail  0  2
```

(040 is the number of the space, written in octal.)

**A USB stick, and `chown` fails.** FAT and exFAT come from the world of Windows and store no Linux owner and no mode. So even root cannot change them. We tried it on a FAT disk: `chown` says `Operation not permitted`, and `chmod` ignores nearly every change without telling you. (Only taking away all `w` works: this sets the read-only mark that FAT knows.) Instead, say at the mount whom **all** files shall belong to:

```bash
sudo mount -o uid=anna,gid=anna,umask=022 /dev/sdc1 /mnt/usb
```

`umask=022` takes the right to write away from the group and the others.

**An ISO image** is a file that contains a whole CD or DVD. Its format, `iso9660`, can only be read. So it is always mounted read-only: `sudo mount -o loop,ro FILE.iso /mnt`. `loop` makes the file look like a disk.

**The wish and the reality.** `/etc/fstab` says what **should** be mounted. What **is** mounted, the kernel knows. You read it in `/proc/mounts`. `/etc/mtab` is only a link to the same list, and `findmnt` prints it nicely.

One more option: `nodiratime` writes no access time for directories. `noatime` already contains it.

**Make an ISO image.** `mount` can open one, and `genisoimage` makes one (also known as `mkisofs`; a newer program is `xorriso`):

```bash
genisoimage -o out.iso -J -R -V LAB iso/
```

| Option | Meaning |
| --- | --- |
| `-o out.iso` | The result |
| `-R` | *Rock Ridge*: keep Linux names, owners and links |
| `-J` | *Joliet*: long names for Windows |
| `-V LAB` | The name of the disc |
| `iso/` | The directory with the files |

Without `-R` and `-J`, all names are cut to the old short form. Two more words you may read: **UDF** is the filesystem of DVDs, and **El Torito** is the standard that makes a disc bootable. **HFS+** is the old filesystem of the Mac (today, it is APFS). Linux can read it with the module `hfsplus`.

This is the command for a disc that can start a computer. *We did not run it.*

```bash
genisoimage -o boot.iso -R -J -b isolinux/isolinux.bin -c boot.cat \
  -no-emul-boot -boot-load-size 4 -boot-info-table DIR
```

| Part | Meaning |
| --- | --- |
| `-b isolinux/isolinux.bin` | The boot program, as a path inside of `DIR` |
| `-c boot.cat` | The list of the boot programs. The command makes this file |
| `-no-emul-boot` | Start the program directly. (Early discs pretended to be a floppy disk) |
| `-boot-load-size 4` | Load four sectors of 512 bytes at the beginning |
| `-boot-info-table` | Write into the boot program where its data lies on the disc |

**A normal user may mount it:** the option `user` in `/etc/fstab`. Then anybody can mount this filesystem, but only the same person can unmount it. With `users`, everybody can do both. The two options also switch on `noexec`, `nosuid` and `nodev`, unless you write the opposite behind them.

**Square brackets in `findmnt`:** `/dev/sdb1[/web]` means that not the whole filesystem is mounted here, but only its directory `/web`. So it is a bind mount, or a subvolume of Btrfs.

**Two mounts on one directory.** They lie on top of each other like two sheets of paper. You see only the upper one. `umount` takes it away, and the lower one appears again. `findmnt /data` shows both.

**A limit for `/tmp`.** On Ubuntu 26.04, `/tmp` lies in the memory (tmpfs), and may take half of it. For another limit, run `sudo systemctl edit tmp.mount`, and write a part `[Mount]` with `Options=mode=1777,strictatime,nosuid,nodev,size=2G,nr_inodes=1m,x-systemd.graceful-option=usrquota`. The line replaces all options, so repeat the others. `systemctl cat tmp.mount` shows them. Change only `size=`. It counts from the next start on.

### LVM: a pool of space

```scene
title LVM: throw all disks into one pot, and fill glasses from it
a disk 0,0 "Disk 1" "500 GB"
b disk 0,1.3 "Disk 2" "500 GB"
g db 48,0.65 "The pool" "1000 GB"
x folder 100,0 "/srv/data" "600 GB"
y folder 100,1.3 "/var/log" "100 GB"
a -- g
b -- g
g -- x
g -- y
step Each disk goes into the pool. | a>g "pvcreate" blue ; b>g blue | hi g
step From the pool, you take volumes in any size, even larger than one disk. | g>x "lvcreate" green ; g>y green | hi x,y
step `/srv/data` is getting full? 300 GB are still in the pool. Take 100 of them, while everybody goes on working. | g>x "+100 GB" orange | hi x
step The pool is empty? Put a new disk into it. Nobody has to stop. | | hi g
```

**Why?** A partition is a fixed piece of one disk. If `/srv/data` is full and there is another partition behind it, you are stuck. LVM puts a pool in between. It works like money: you pay several incomes
into one bank account, and from it you fill several envelopes. When one envelope is empty, you add from the account.

| Term | In the picture | Command prefix |
| --- | --- | --- |
| **PV**, physical volume | One income: a disk or partition for LVM | `pv` |
| **VG**, volume group | The account | `vg` |
| **LV**, logical volume | An envelope. This is what you format and mount | `lv` |

**Practice disks.** First put away the disk from the last exercise, so that its name is free again: `sudo umount /srv/data`, `sudo losetup -d /dev/loop0`, `sudo rm /var/tmp/d1.img`. If you wrote it into `/etc/fstab`, delete that line as well.

Use new ones. `pvcreate` destroys what is on a disk, so never take one that is mounted:

```console
$ truncate -s 512M /var/tmp/p1.img
$ sudo losetup -f --show /var/tmp/p1.img
/dev/loop0
```

Do the same for `p2.img` and `p3.img`. We got `/dev/loop0`, `/dev/loop1` and `/dev/loop2`. If you get other names, use yours. Then from bottom to top:

```console
$ sudo pvcreate /dev/loop0
  Physical volume "/dev/loop0" successfully created.
$ sudo vgcreate prac /dev/loop0
  Volume group "prac" successfully created
$ sudo lvcreate -L 200M -n data prac
  Logical volume "data" created.
$ sudo mkfs.ext4 -q /dev/prac/data
$ sudo mkdir -p /mnt/prac
$ sudo mount /dev/prac/data /mnt/prac
```

`prac` is the name of our pool, and `data` of the volume. `-L` is the size and `-n` the name. `-l 100%FREE` uses all free space. The device has two names for the same thing: `/dev/prac/data` and `/dev/mapper/prac-data`.

**Look at it.** There is one command for each level:

```console
$ sudo pvs
  PV         VG   Fmt  Attr PSize   PFree
  /dev/loop0 prac lvm2 a--  508.00m 308.00m
$ sudo vgs
  VG   #PV #LV #SN Attr   VSize   VFree
  prac   1   1   0 wz--n- 508.00m 308.00m
$ sudo lvs
  LV   VG   Attr       LSize   Pool Origin Data%  Meta%  Move Log Cpy%Sync Convert
  data prac -wi-ao---- 200.00m
```

The disk has 512 MB, but only 508 MB are usable: LVM hands out space in pieces of 4 MB, and one piece holds its own notes. 508 − 200 = 308 MB are free.

| Column | Meaning |
| --- | --- |
| `PSize`, `PFree` | Size of the disk, and how much of it no volume uses |
| `VSize`, **`VFree`** | The same for the pool. `VFree` is the answer to "can I still grow something?" |
| `#PV`, `#LV`, `#SN` | Number of disks, volumes and snapshots |
| `LSize` | Size of the volume |
| `Pool`, `Origin`, `Data%`, `Meta%` | Only for thin volumes and [snapshots](/linux/25-storage-advanced/#lvm-snapshots-go-back-in-time) |
| `Move`, `Log`, `Cpy%Sync`, `Convert` | Only for mirrors, and while a volume moves to another disk. Normally empty |

`Attr` is a row of letters. Each position has a meaning, and `-` means "no":

| Where | Letters | Meaning |
| --- | --- | --- |
| `pvs`: `a--` | `a` | New volumes may use this disk. A third letter `m` means **missing**: the disk is gone |
| `vgs`: `wz--n-` | `w` `z` | Writable, and can change its size. A `p` in place 4 (partial) means that a disk is missing |
| `lvs`: `-wi-a-----` | 1st: `-` normal, `o` has a snapshot, `s` is a snapshot, `V` thin volume | What it is |
| | 2nd: `w` or `r` | Writable or read-only |
| | 3rd: `i` | New space comes from where the pool decides. This is normal |
| | 5th: `a` active, `I` invalid snapshot | Without `a`, there is no device. `sudo vgchange -ay` activates |
| | 6th: `o` | Open: mounted or used |

`vgdisplay`, `lvdisplay` and `pvdisplay` show the same as long lists. In `vgdisplay`, look at these three lines:

```text
  PE Size               4.00 MiB
  Alloc PE / Size       25 / 100.00 MiB
  Free  PE / Size       49 / 196.00 MiB
```

A `PE` (physical extent) is one piece of 4 MB. 25 pieces are used, and 49 are free.

**Grow a volume while it is mounted.** Add a disk to the pool, and then enlarge the volume:

```console
$ sudo vgextend prac /dev/loop1
  Physical volume "/dev/loop1" successfully created.
  Volume group "prac" successfully extended
$ sudo lvextend -r -L 700M /dev/prac/data
...
  Size of logical volume prac/data changed from 200.00 MiB (50 extents) to 700.00 MiB (175 extents).
...
  Extended file system ext4 on prac/data.
$ df -h /mnt/prac
Filesystem             Size  Used Avail Use% Mounted on
/dev/mapper/prac-data  647M  152K  619M   1% /mnt/prac
$ sudo vgs prac
  VG   #PV #LV #SN Attr   VSize    VFree
  prac   2   1   0 wz--n- 1016.00m 316.00m
```

There are two steps in this one command: the volume, and then the filesystem on it. **`-r` does the second one.** Without it, nothing changes for the user: the shelf is longer, but the catalogue does not know it, and `df` shows the old size. Then `sudo resize2fs /dev/prac/data` (ext4) or `sudo xfs_growfs /mnt/prac` (XFS) repairs it. `-L 700M` means "to 700 MB", and `-L +700M` means "700 MB more". Look twice at the plus sign.

**Replace an old disk without stopping anything.** The new disk joins the pool, all data moves to it while programs work, and the old disk leaves:

```console
$ sudo vgextend prac /dev/loop2
$ sudo pvmove /dev/loop0
  /dev/loop0: Moved: 33.86%
  /dev/loop0: Moved: 72.44%
  /dev/loop0: Moved: 100.00%
$ sudo pvs -o pv_name,vg_name,pv_size,pv_free,pv_used
  PV         VG   PSize   PFree   Used
  /dev/loop0 prac 508.00m 508.00m      0
  /dev/loop1 prac 508.00m 316.00m 192.00m
  /dev/loop2 prac 508.00m      0  508.00m
$ sudo vgreduce prac /dev/loop0
  Removed "/dev/loop0" from volume group "prac"
$ sudo pvremove /dev/loop0
  Labels on physical volume "/dev/loop0" successfully wiped.
```

`-o` chooses the columns. **Before you take the disk out, `Used` must be 0** in its line. `vgreduce` removes it from the pool, and `pvremove` wipes the mark of LVM.

**Make a volume smaller.** This is the dangerous direction. The order is reversed: first the **filesystem** must become smaller, and then the volume. If you cut the volume first, the end of the filesystem is gone, and your data with it. `lvreduce -r` does it in the right order, checks before, and needs the filesystem unmounted:

```console
$ sudo umount /mnt/prac
$ sudo lvreduce -r -L 200M /dev/prac/data
...
  File system fsck will be run before reduce.
  Reducing file system ext4 to 200.00 MiB (209715200 bytes) on prac/data...
...
  Size of logical volume prac/data changed from 700.00 MiB (175 extents) to 200.00 MiB (50 extents).
  Logical volume prac/data successfully resized.
```

**The disk below became larger.** You enlarged the virtual disk, and no new disk is there. LVM does not notice this by itself. `sudo pvresize /dev/vdb` tells it: "look again how large this PV is". After that, `sudo vgs` shows more free space (`VFree`), and `lvextend` can use it. If the PV is in a partition, this must grow first, with `growpart`.

**Before you make a volume smaller,** have a backup. XFS cannot do this: there you make a new, smaller volume and copy. Without `-r`, new versions of `lvreduce` refuse when they see a filesystem that is larger than the new size. Old versions only ask, and one wrong "y" destroys the data.

At the end of the exercise, clean up: `sudo vgremove prac`, then `sudo losetup -d` for each disk, and delete the files.

**Do not fill the pool completely.** Leave some free space in the VG. You need it for snapshots and for the volume that is full on Sunday night.

If one disk of a VG without RAID dies, all volumes that have a part on it are damaged. More disks in one pool mean more risk. So put RAID below LVM, or use storage that already has it.

**You removed a volume by mistake.** LVM saves its plan before every change, in `/etc/lvm/archive`. So you can go back:

```bash
sudo vgcfgrestore --list vg0                               # which plans exist?
sudo vgcfgrestore -f /etc/lvm/archive/vg0_00012-123.vg vg0  # go back to this one
sudo lvchange -ay vg0/data                                 # switch the volume on
```

This works because `lvremove` deletes only the entry in the plan. The data stays on the disk until somebody else uses the place, or until TRIM clears it. So do nothing else before.

**You made a volume smaller and forgot the filesystem.** The same thought helps. Stop all writing, and unmount. Bring the old plan back at once with `vgcfgrestore`, and then switch the volume off and on (`lvchange -an`, `lvchange -ay`). This gives you exactly the old blocks. `lvextend` could take others. No `fsck` and no new volume before that.

**One disk of the group is missing:**

```bash
sudo lvs -o +devices                                        # which volume lies on which disk?
sudo vgchange -ay --activationmode partial vg0              # switch on what is left
sudo vgreduce --removemissing vg0                           # take the lost disk out of the plan
```

With `--force`, the last command also deletes the volumes that are damaged. Save the others first.

**Two hyphens in a name.** You see `/dev/mapper/vg--t-web--logs`. One hyphen separates the group from the volume. A hyphen **inside** a name is written twice. So this is the volume `web-logs` in the group `vg-t`.

**One after the other, or side by side?** A logical volume is normally *linear*: LVM fills one disk, and then the next. `sudo lvcreate -i 2 -L 100G -n fast vg0` makes it *striped* over 2 disks (`-i 2`). Every file is spread over both, so it is faster. The price: each disk needs enough free space, and if **one** dies, all is lost.

**A mirror with LVM alone.** For this you need no `mdadm`. It works while the volume is in use:

```console
$ sudo lvconvert --type raid1 -m 1 vg-t/web-logs
  Logical volume vg-t/web-logs successfully converted.
$ sudo lvs -o lv_name,segtype,copy_percent vg-t
  LV       Type    Cpy%Sync
  st       striped
  web-logs raid1   100.00
```

LVM first asks `Are you sure you want to convert linear LV ... to raid1 ...? [y/n]`. Answer `y`. `-m 1` means one additional copy, on another disk of the group. You are protected only when `Cpy%Sync` shows 100. If a disk dies later, `sudo lvconvert --repair vg-t/web-logs` builds the copy again on a free disk. (We did not run the repair.)

**The power failed during `pvmove`.** Nothing is lost. `pvmove` copies piece by piece and notes how far it is. After the restart, `sudo pvmove` without a name goes on. `sudo pvmove --abort` gives up.

**Count in pieces, not in megabytes.** LVM gives out space only in whole pieces, the **extents**. You choose their size when you make the group, and you can count in them:

```console
$ sudo vgcreate -s 16M vg1 /dev/loop1
$ sudo lvcreate -l 10 -n lv1 vg1
$ sudo lvs vg1
  LV   VG  Attr       LSize
  lv1  vg1 -wi-a----- 160.00m
$ sudo vgs -o +vg_extent_size vg1
  VG  #PV #LV #SN Attr   VSize   VFree   Ext
  vg1   1   1   0 wz--n- 592.00m 432.00m 16.00m
```

| Option | Meaning |
| --- | --- |
| `vgcreate -s 16M` | Each piece is 16 MB. The default is 4 MB |
| `lvcreate -l 10` | **Small** `l`: ten pieces. 10 × 16 MB = 160 MB |
| `lvcreate -L 160M` | **Large** `L`: a size. It is rounded up to whole pieces |
| `-l 50%VG` | Half of the whole group |
| `-l 100%FREE` | All that is still free |
| `lvextend -r -l +100%FREE vg1/lv1` | Grow by all that is free, with the filesystem |
| `vgs -o +vg_extent_size` | Add the column `Ext` to the normal ones |

We asked for a volume with 100 MB in this group. LVM answered `Rounding up size to full physical extent 112.00 MiB`, because 7 × 16 is 112.

**`pvs` or `pvscan`?** `pvs`, `vgs` and `lvs` are for reading. `pvscan`, `vgscan` and `lvscan` look for LVM on the disks again, for example after you have connected one. The settings of LVM are in `/etc/lvm/lvm.conf`, and `sudo lvmconfig` prints them. There, a **filter** can tell LVM to leave some disks alone, for example those that belong to virtual machines. On Red Hat 9 and later, there is a list of allowed disks instead (`lvmdevices`).

**A small fast disk in front of a large slow one:** `lvmcache`. In the mode `writethrough`, each write goes to both, and a dead SSD loses nothing. In `writeback`, writing is faster, but if the SSD dies, the newest data is lost. It does not help for one long copy, and not when the busy data is much larger than the SSD.

### RAID in one table

**RAID** joins several disks so that they work like one. There are two reasons: one disk may die without a stop, or many disks together are faster. The **level** says how the data is spread. Level 0 only makes it fast and large: if one disk dies, everything is gone, so take it only for data that you can lose. The [next page](/linux/25-storage-advanced/#raid-a-disk-dies) builds a RAID and lets a disk die.

| Level | Survives | Usable space from n disks |
| --- | --- | --- |
| 0 | Nothing | n |
| 1 (mirror) | All but one disk | 1 |
| 5 | One disk | n - 1 |
| 6 | Two disks | n - 2 |
| 10 | One disk in each mirror pair | n / 2 |

RAID protects against disk failure. It does not protect against deletion or
corruption.

**Why is RAID 0 fast?** It cuts the data into pieces and lays them on the disks in turn: piece 1 on the first, piece 2 on the second. This is called **striping**. Two disks then work on one file at the same time. If one of them dies, every second piece is missing, and everything is lost.

**The smallest number of disks:** 2 for level 0 and level 1, 3 for level 5, 4 for level 6 and level 10.

### Read-only filesystems

A program says `Read-only file system`, although yesterday it could write. There are three possible reasons:

| Reason | How to see it |
| --- | --- |
| The kernel changed it after an error | `sudo dmesg \| grep -iE 'remount\|I/O error\|EXT4-fs'` |
| It was mounted like this | `findmnt -T PATH` shows `ro`, and `fstab` too |
| Only this service sees it like this | `ProtectSystem=` in its unit. In your shell, you can write |

The first one is the serious one. ext4 can switch to read-only when it finds an error, if mounted with
`errors=remount-ro`. Ubuntu cloud images use that option for the root filesystem. It is a protection: if the catalogue is damaged, each new entry can make it worse.

Do not just mount it as writable again. The disk may be failing. First read `dmesg`. If there are `I/O error` lines, the disk or the connection to it is the problem: save the data first. If there are none, unmount it and [check it](/linux/25-storage-advanced/#repair-a-filesystem). For the root filesystem, this means a restart, and `fsck` runs at boot.

**Force a check at the next start.** Add `fsck.mode=force` to the line of the kernel, once ([how](/linux/10-boot/#kernel-parameters)). The root filesystem is then checked before anybody writes to it. The result is in `journalctl -b -u systemd-fsck-root` or, on systems with initramfs-tools, in `/run/initramfs/fsck.log`.

### When a filesystem does not let go

`umount` says "target is busy" when a process has an open file there, or has its current directory
there. Often it is your own shell. Find it, and then stop the process or leave with `cd`:

```console
$ sudo fuser -vm /mnt/g
                     USER        PID ACCESS COMMAND
/mnt/g:              root     kernel mount /mnt/g
                     student   15718 ..c.. sleep
                     root      15727 f.... tail
```

The letters in `ACCESS`: `c` means that this is the **current directory** of the process, `f` an open file, `F` a file open for writing, `e` a program that runs from there, and `m` a mapped library. The line with `kernel mount` is the mount itself, and it is always there. So here a `sleep` stands in the directory, and `tail` has a file open. `sudo lsof /mnt/g` shows the same with the names of the files.

`-m` means "the whole filesystem", and `-v` shows user and command. `umount -l` only hides the mount
until the process ends. It does not solve the cause.

**`target is busy`, but no process uses it.** Then the kernel itself holds it. Ask the four usual suspects:

| Question | Command |
| --- | --- |
| Is another filesystem mounted below it? | `findmnt -R /srv/data` |
| Is there a swap file on it? | `swapon --show` |
| Is one of its files used as a disk? | `losetup -a` |
| Is it shared with NFS? | `sudo exportfs -v` |

**`umount` worked, but the disk is still in use?** For example, `mkfs` or `lvremove` says so. Then a container or a service with its own view of the mounts may still hold it. `sudo grep -l /srv/data /proc/[0-9]*/mountinfo` names them, and the numbers are process IDs. Ask this only **after** the `umount`. Before it, every process is in the list.

**The disk was away for a moment** (a loose cable) and came back with another name: `sdc` is now `sdd`. The mount still belongs to the old, dead device, and each access gives `Input/output error`. It does not repair itself. Stop the programs, unmount (if needed with `umount -l`), check the filesystem on the new device, and mount it again. With `UUID=` in `fstab`, `mount /data` finds it under each name. And then look for the reason.

### Snapshot, replica, backup

```guess
? Lena deletes the order list by mistake. The disks are a mirror (RAID 1). Is the list still there on the second disk?
- Yes, that is what the mirror is for
+ No
- Yes, for 24 hours
! A mirror copies everything at once, also mistakes. It helps when a disk dies. It does not help when a person makes a mistake. For that, you need a copy from **yesterday**.
```

These three are often mixed up:

| | What it is | Does it help after `rm` by mistake? | After the disk dies? |
| --- | --- | --- | --- |
| Snapshot | The state at one moment, on the same storage | Yes | No |
| Replica | A second copy that follows every change | No, it deletes too | Yes |
| Backup | A separate copy with a history | Yes | Yes |

A backup counts only when you have tested the restore.

**`dd` copies a whole disk, byte by byte.** Three typical tasks:

```bash
sudo dd if=ubuntu.iso of=/dev/sdX bs=4M status=progress conv=fsync   # an image to a USB stick
sudo dd if=/dev/sdX of=disk.img bs=4M status=progress                # a disk into a file
sudo dd if=/dev/sdX of=mbr.bin bs=512 count=1                        # only the first sector
```

`if` is the input, `of` the output, `bs` the size of one piece, and `count` how many pieces. `status=progress` shows how far it is. `conv=fsync` waits at the end until everything is really on the disk. `dd` asks nothing, and a wrong letter behind `of=` destroys the wrong disk. So look with `lsblk` **directly before** the command: size, name, and nothing mounted.

## Worked example

**Problem:** a cloud disk was enlarged from 20 GB to 40 GB, but `df` still shows
20 GB.

Check each layer from the bottom:

1. `lsblk`: does the disk show 40G? If not, the kernel has not seen the change yet. Virtio and NVMe disks normally update by themselves. A SCSI disk, as in VMware (`/dev/sda`), often does not. Tell the kernel to look again: `echo 1 | sudo tee /sys/class/block/sda/device/rescan`. For a **new** SCSI disk that does not appear, scan the adapter: `echo '- - -' | sudo tee /sys/class/scsi_host/host0/scan` (the three signs mean "any channel, any target, any number"). *(Our test machine has virtio disks, so these two were not tested.)*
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

6. Add an fstab line with the UUID from `sudo blkid /dev/lab/data`, then run `sudo systemctl daemon-reload` and `sudo findmnt --verify`.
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

### More practice: read the output

1. `lsblk` shows `sdb` with 100G, no children and an empty `FSTYPE`. Can you format it?
2. `sudo vgs` shows `VFree 0`, and `/srv` is full. What are your two choices?
3. `df -h` shows `Size 171M` for a partition of 199M. Where is the rest?

<details>
<summary>Solutions</summary>

1. Probably it is a new disk. But first check `sudo blkid /dev/sdb` and `sudo parted /dev/sdb print`, compare the size and the serial number, and ask.
2. Add a disk to the group with `vgextend`, or [make another volume smaller](#lvm-a-pool-of-space). ext4 can only shrink unmounted, and XFS not at all.
3. In the inodes, the journal and other structures of the filesystem. In addition, 5% of the space is reserved for root and missing in `Avail`.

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
3. Prove it: `sudo dd if=/dev/zero of=/mnt/lab-data/new bs=1M count=300`, and `sudo findmnt --verify` for the next boot. (`dd` copies blocks: `if=` is the input, here endless zeros, `of=` the output, `bs=` the size of one block, `count=` how many.)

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

1. *`df` still shows the old size after we grew the disk. Why?* Strong answer: layers, checked from the bottom, with the command for each. ([Storage in plain words](#storage-in-plain-words))
2. *How do you add a data disk safely?* Strong answer: identify the disk with certainty, filesystem, UUID, fstab with `nofail`, verify, mount, test. ([A new disk](#a-new-disk-from-zero-to-a-file))
3. *When is LVM worth it?* Strong answer: flexibility and snapshots against another layer. ([LVM](#lvm-a-pool-of-space))
4. *A filesystem became read-only. What now?* Strong answer: kernel log, disk health, take a copy, unmounted check, not a blind remount. ([Read-only filesystems](#read-only-filesystems))
5. *What does fsync give you?* Strong answer: data on stable storage, its cost, and why databases depend on it. ([ext4 and XFS](#filesystems-ext4-and-xfs))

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

```next
You can turn empty land into a room with a door, and you understand why seven months of backups lay in the wrong place.
You connect the disk again. While you are in the back room, you see two disks inside beans. Tom has built a mirror: if one dies, the other one goes on. A good idea. You look into `/proc/mdstat`, only out of curiosity. There stands `[U_]`. That small line is not a decoration.
/linux/25-storage-advanced/ | Advanced storage
```
