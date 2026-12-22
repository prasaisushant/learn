---
title: Files, inodes and links
description: What a file really is on Linux, and why a disk can be full when no file looks big.
sidebar:
  order: 2
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, ext4.*

## Why this matters

A database stops with "No space left on device". An engineer deletes a 40 GB log
file, but `df` still shows 100%. They delete more files, then reboot the server
in the middle of the day. A restart of one service would have been enough: a
process still had the deleted file open, so the space was never freed.

## Objectives

After this page you can:

- explain the difference between a file name, an inode and data blocks
- explain hard links and symbolic links, and choose between them
- diagnose a full disk when `df` and `du` disagree
- diagnose "No space left on device" when there is free space
- find which process holds a file open
- describe the main directories of a Linux system

## Prerequisites

- [The shell and the command line](/linux/01-shell/)

## Mental model

A directory is a list of names. Each name points to an inode by number. The
inode holds everything about the file except its name, and points to the blocks
that hold the data.

```mermaid
flowchart LR
  subgraph Directory
    a[name: a]
    b[name: b]
    c[name: c]
  end
  a --> i[(inode 13<br/>mode, owner, size,<br/>times, link count 2)]
  b --> i
  c --> s[(inode 14<br/>symlink: text a)]
  i --> d[data blocks]
  s -.->|looks up the name| a
  p[open file in a process] --> i
```

The kernel frees the inode and its blocks only when no name **and** no open file
points to it.

## In depth

### File types

The first character of `ls -l` shows the type.

| Character | Type | Example |
| --- | --- | --- |
| `-` | Regular file | `/etc/hosts` |
| `d` | Directory | `/etc` |
| `l` | Symbolic link | `/bin` |
| `b`, `c` | Block or character device | `/dev/vda`, `/dev/null` |
| `s` | Unix socket | `/run/systemd/notify` |
| `p` | Named pipe | made with `mkfifo` |

### What the inode stores

```console
$ stat a
  File: a
  Size: 6         	Blocks: 8          IO Block: 4096   regular file
Device: 7,0	Inode: 13          Links: 2
Access: (0664/-rw-rw-r--)  Uid: ( 1000/ student)   Gid: ( 1000/ student)
Access: 2026-12-22 06:03:45.658960711 +0000
Modify: 2026-12-22 06:03:45.660960710 +0000
Change: 2026-12-22 06:03:45.865960698 +0000
 Birth: 2026-12-22 06:03:45.658960711 +0000
```

- `Blocks` counts 512-byte units, so this 6-byte file uses 4096 bytes on disk.
- `Links: 2` means two names point to this inode.
- `Modify` (mtime) changes when the content changes. `Change` (ctime) changes when the inode changes, for example after `chmod`. You cannot set ctime with `touch`.
- The name is not there. It lives in the directory.

### Hard links and symbolic links

```console
$ echo hello > a; ln a b; ln -s a c; ls -li
13 -rw-rw-r-- 2 student student     6 Dec 22 06:03 a
13 -rw-rw-r-- 2 student student     6 Dec 22 06:03 b
14 lrwxrwxrwx 1 student student     1 Dec 22 06:03 c -> a
$ rm a; cat b; cat c
hello
cat: c: No such file or directory
```

`-i` prints the inode number. `a` and `b` are two equal names for one file, so
removing `a` leaves the data. `c` only stores the text `a`, which no longer leads
anywhere.

| | Hard link | Symbolic link |
| --- | --- | --- |
| Points to | An inode | A path |
| Works across filesystems | No | Yes |
| Can point to a directory | No | Yes |
| After the original name is removed | Still works | Broken |

A new directory has a link count of 2 on ext4: its name in the parent, and the
`.` inside it. Each subdirectory adds one more through its `..`.

To find all names of one file, let `find` compare the inode. `-samefile a` means "the same inode as
`a`", and `-xdev` keeps the search on one filesystem, because a hard link cannot leave it:

```bash
sudo find / -xdev -samefile a
```

### Replace a file safely

If you write directly into `app.conf`, a program that reads it at that moment gets half a file.
Write the new version under another name, and then rename it:

```console
$ echo "port = 2" > app.conf.new
$ mv app.conf.new app.conf
$ cat app.conf
port = 2
```

A rename inside one filesystem changes only the name in the directory, in a single step. A reader
gets the complete old file or the complete new file, never a mixture. This is called **atomic**.
Between two filesystems, `mv` must copy the data, so it is not atomic. That is why the new file
belongs in the same directory.

If the file must also survive a power cut, run `sync app.conf.new` before the `mv`. It waits until
the data is really on the disk.

The same trick switches a symbolic link. Programs use the path `current`, and you change where it
points:

```console
$ readlink current
releases/1
$ ln -s releases/2 new
$ mv -T new current
$ readlink current
releases/2
```

`readlink` prints where a link points. Without `-T`, `mv` would follow `current` and put `new`
**inside** the directory `releases/1`.

### Deleting

`rm` calls `unlink`, which removes a name. That needs write permission on the
**directory**, not on the file. If a process still has the file open, the data
stays until the process closes it.

### Size against space used

```console
$ truncate -s 20M sparse
$ ls -lh sparse; du -h sparse
-rw-rw-r-- 1 student student 20M Dec 22 06:03 sparse
0	sparse
```

A sparse file has a size but few or no blocks. `ls` shows the size and `du`
shows the space used. Virtual machine images often look like this.

### `df` and `du` measure different things

- `df` asks the filesystem how many blocks are free.
- `du` walks the directory tree and adds up the files it can see.

They disagree when a deleted file is still open, when a directory is hidden under
a mount point, or when `du` lacks permission to read something. ext4 also
reserves 5% of blocks for root by default, so ordinary users reach 100% earlier.

The first two cases have their own commands:

- **Deleted but still open:** `sudo lsof +L1` lists open files that have no name left. Restart the program that holds the file, and the space comes back.
- **Hidden under a mount point:** if `/data` had files before a disk was mounted there, they still use space, but you cannot see them. Show the root filesystem a second time in another place, without the disks mounted on it:

```bash
sudo mkdir -p /mnt/root
sudo mount --bind / /mnt/root
sudo du -sh /mnt/root/data
sudo umount /mnt/root
```

To see which directory is big, let `du` stop one level down and sort by size:

```bash
sudo du -xh --max-depth=1 /var | sort -rh | head
```

`-x` stays on one filesystem, `-h` prints sizes such as `2.1G`, and `sort -rh` understands these
sizes and puts the biggest first.

#### "No space left", but there is space

A filesystem can run out of two things: blocks for data, and inodes. Each file needs one inode, and
ext4 fixes their number when the filesystem is created. Millions of tiny files use up all inodes
while many blocks are still free. `df -h` shows the blocks, and `df -i` shows the inodes.
`sudo du --inodes -d 3 /var | sort -n | tail -3` shows which directories hold the most files. XFS
creates inodes when it needs them, so it has this problem much less.

A **disk quota** can also stop you. It is a limit for one user or group, and writing fails for that
user only.

#### Separate filesystems as a fence

When `/var/log` is its own filesystem, a log that grows without end can fill only that one. The
database on another filesystem keeps working.

### Main directories

| Path | Contents |
| --- | --- |
| `/etc` | System configuration |
| `/usr` | Installed programs and libraries. `/bin`, `/sbin` and `/lib` are links into it |
| `/var` | Data that grows: logs, caches, databases |
| `/home`, `/root` | Home directories |
| `/run` | Runtime state in memory, gone after a reboot |
| `/tmp` | Temporary files. In memory (tmpfs) on Ubuntu 26.04 |
| `/proc`, `/sys` | Kernel information shown as files |
| `/dev` | Devices |
| `/srv`, `/opt` | Served data, and software from outside the distribution |

### How the kernel finds a file

You type `cat /var/log/syslog`. The kernel walks through the path, one part at a time:

1. Start at `/`. Its inode number is known.
2. Is there `x` permission on `/`? Look for the name `var` in it. This gives an inode number.
3. The same again: `x` on `var`, find `log`. `x` on `log`, find `syslog`.
4. Is there `r` permission on the file `syslog`? Then the program gets a file descriptor.

So one missing `x`, anywhere on the way, stops you, even if the file itself has mode 777. `namei -l PATH`
shows owner and mode of each part. Use it for every "Permission denied" that you do not understand.

If a part is a mount point, the kernel continues in the other filesystem. If it is a symbolic link, the kernel
continues with the text in the link.

### Four times, not one

```console
$ stat /etc/hostname | tail -4
Access: 2026-12-22 06:57:04.046990013 +0000
Modify: 2026-12-22 06:56:54.503990582 +0000
Change: 2026-12-22 06:56:54.510990581 +0000
 Birth: 2026-12-12 16:27:56.968827214 +0000
```

| Time | Changes when |
| --- | --- |
| Access (atime) | The file is read. With the mount option `relatime` (default), at most about once a day |
| Modify (mtime) | The **content** changes. `ls -l` shows this one |
| Change (ctime) | The content or the **inode** changes: mode, owner, name, links |
| Birth | The file was created. No normal tool can change it |

`touch -d` can set mtime to any value, but not ctime. So if mtime is much older than ctime, somebody set the time,
changed the mode, or unpacked an archive. This helps after a break-in.

### Sparse files, and what `write` promises

A program can jump forward in a file and write there. The gap needs no space on the disk. This is a **sparse**
file. `ls -l` shows the full size, and `du` shows the real use. Images of virtual machines are often sparse. Copy them
with `cp --sparse=always` or `rsync -S`, or the copy becomes full size.

And after `write` says "success", the data is normally only in memory. [Memory](/linux/23-memory/#what-happens-when-you-write)
shows when it reaches the disk, and what `fsync` does.

## Worked example

**Problem:** `df` says a filesystem is 73% full but `du` finds almost nothing.

```console
$ df -h /mnt/lab-files
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0       60M   41M   16M  73% /mnt/lab-files
$ sudo du -sh /mnt/lab-files
48K	/mnt/lab-files
```

The missing 40 MB is not reachable by name. The usual reason is a deleted file
that is still open. `lsof +L1` lists open files with a link count below 1:

```console
$ sudo lsof -a +L1 /mnt/lab-files
COMMAND  PID USER  FD   TYPE DEVICE SIZE/OFF NLINK NODE NAME
python3 2442 root   3w   REG    7,0 41943040     0   16 /mnt/lab-files/app/log/app.log (deleted)
```

Process 2442 holds it as descriptor 3. Restarting the service closes it. If you
cannot restart it, you can empty the file through `/proc`, which frees the blocks
but destroys the content:

```bash
sudo truncate -s 0 /proc/2442/fd/3
```

## Demo lab

Files are in
[`labs/linux/02-files`](https://github.com/prasaisushant/learn/tree/main/labs/linux/02-files).

1. `sudo ./setup.sh`. Expected: `Mounted /mnt/lab-files`.
2. Compare space and inodes:

   ```console
   $ df -h /mnt/lab-files; df -i /mnt/lab-files
   Filesystem      Size  Used Avail Use% Mounted on
   /dev/loop0       60M  152K   56M   1% /mnt/lab-files
   Filesystem     Inodes IUsed IFree IUse% Mounted on
   /dev/loop0       1024    12  1012    2% /mnt/lab-files
   ```

3. In `/mnt/lab-files`, repeat the hard link and symbolic link commands above.
   Expected: `cat b` works and `cat c` fails after `rm a`.
4. Create the sparse file and compare `ls -lh` with `du -h`. Expected: 20M and 0.
5. Leave the directory with `cd`, then `sudo ./teardown.sh`.

## Exercises

**Recall**

1. Which file attribute is not in the inode?
2. What is the difference between mtime and ctime?
3. When does the kernel free a file's blocks?

**Apply**

4. Find every name on the root filesystem that points to the same inode as a given file.
5. List the ten largest directories directly under `/var`.
6. Replace a configuration file so that a reader never sees a half-written version.

**Troubleshoot**

7. `df -h` shows 50% free, but writes fail with "No space left on device". What do you check?
8. You deleted a big log and the space did not come back. What next?
9. `du -sh /data` is far smaller than `df` reports, and no deleted files are open. What else could it be?

**Design**

10. An application writes one small file per session, millions a day. What are the risks, and what would you change?
11. How would you lay out filesystems so that a runaway log cannot stop a database?
12. Releases live in `/srv/app/releases/N`. How do you switch versions instantly?

<details>
<summary>Solutions</summary>

1. The name. It is stored in the directory.
2. mtime changes with the content. ctime changes with content or metadata, and tools cannot set it directly.
3. When the link count is 0 and no process has it open.
4. `sudo find / -xdev -samefile FILE`
5. `sudo du -xh --max-depth=1 /var | sort -rh | head`
6. Write a temporary file in the same directory, then `mv` it over the old one. A rename within one filesystem is atomic.
7. `df -i`. The inodes may be used up. A disk quota is another cause.
8. `sudo lsof +L1`, then restart or signal the process that holds it.
9. Files hidden under a mount point. Bind-mount the parent elsewhere to look, for example `sudo mount --bind / /mnt/root`.
10. Inodes run out and directory operations slow down. Use a database, or expire and shard the files into subdirectories, or choose a filesystem with dynamic inodes such as XFS.
11. Put `/var/log` and the database on separate filesystems, set log limits, and alert on both space and inodes.
12. Point a symbolic link `current` at the release. Create a new link and rename it over the old one: `ln -s releases/2 new && mv -T new current`.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "The application can't write anything to
`/mnt/lab-files/app`. It says no space left on device, but I don't see any big
files."

Restore writes without unmounting. There are two separate faults.

<details>
<summary>Solution</summary>

`df -i` shows 1024 of 1024 inodes used, which causes the error. `df -h` also
shows 41 MB used while `du` finds about 48 KB.

1. Find where the inodes went: `sudo du --inodes -d 3 /mnt/lab-files | sort -n | tail -3`. About a thousand empty files are in `app/sessions`. Delete them:
   `sudo find /mnt/lab-files/app/sessions -type f -delete`
2. `sudo lsof -a +L1 /mnt/lab-files` shows a deleted `app.log` held by `python3`. Find its service with `systemctl status PID`. It is `lab-writer`. Run `sudo systemctl stop lab-writer`.

After both, `df -h` shows 1% and `df -i` shows about 2%.

`rm app/sessions/*` can fail with "Argument list too long" when there are very
many files. `find -delete` does not have that limit.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? One inode has two names. You delete one name. What happens to the data?
- It is deleted
+ It stays, because one name is left
- It moves to the trash
! The link count drops from 2 to 1. The data is freed at 0, when no process has it open.

? Can a hard link point to a file on another filesystem?
- Yes
+ No
- Only as root
! An inode number only has a meaning inside its own filesystem. Use a symbolic link.

? Type the command that shows how many inodes are used on each filesystem.
= df -i
= df -hi
= df -ih
! A filesystem can run out of inodes while it still has free space.

? Which permission do you need to delete a file?
- Write on the file
+ Write and execute on its directory
- Ownership of the file, always
! Deleting removes a name from the directory, so the directory is what changes.

? `ls -l` shows 10G for a file, and `du` shows 1M. What is it?
- A damaged file
- A symbolic link
+ A sparse file
! Its size is large, but few blocks are really allocated.

? Which time stamp changes when you run `chmod` on a file?
- atime
- mtime
+ ctime
! The mode is stored in the inode, and ctime is the time of the last inode change.

? What does `lsof +L1` list?
+ Open files that have been deleted
- Files with one hard link
- Files opened only once
! It lists open files with a link count below 1.

? Which directory is in memory and empty after a reboot?
- `/var`
+ `/run`
- `/srv`
- `/etc`
! `/run` is a tmpfs.

? What does a symbolic link store?
- An inode number
- A copy of the file
+ A path, as text
! This is why it can break when the target moves.

? A normal user cannot write to a "full" ext4 disk, but root can. Why?
- Root compresses files
+ ext4 reserves some blocks for root
- Root writes to memory
! By default 5% of the blocks are reserved.
```

## Common mistakes

- **Deleting an active log with `rm`.** The process keeps writing to the deleted inode. Truncate it, or use log rotation.
- **Only monitoring space.** Monitor inodes too.
- **"A symlink's permissions protect the target."** Linux ignores the link's own mode and checks the target.
- **"Hard links are copies."** They are the same file. A change through one name is visible through the other.

## In production

- **Containers:** image layers are combined with overlayfs. Deleting a file from a lower layer hides it with a marker, so the image does not get smaller.
- **Kubernetes:** a node under disk or inode pressure evicts pods. ConfigMap volumes are updated by switching a symbolic link.
- **Cloud:** growing a virtual disk does not grow the filesystem. See [Storage and mounts](/linux/09-storage/).

## Oral questions

1. *What happens when I run `rm`?* Strong answer: unlink, link count, open descriptors, and when blocks are freed.
2. *`df` is full and `du` is not. Go.* Strong answer: deleted open files, hidden mounts, reserved blocks, with the command for each.
3. *Hard or symbolic link for a release switch?* Strong answer: symbolic, because it can point to a directory and be replaced atomically.
4. *What is an inode?* Strong answer: metadata and block pointers, no name, one per file, limited in number on ext4.
5. *How do you replace a file safely?* Strong answer: temporary file on the same filesystem, sync if it must survive a crash, then rename.

## Cheat sheet

| Task | Command |
| --- | --- |
| Free space, free inodes | `df -h`, `df -i` |
| Biggest directories | `du -xh --max-depth=1 DIR \| sort -rh \| head` |
| Inodes by directory | `du --inodes -d 2 DIR \| sort -n` |
| Deleted but open files | `lsof +L1` |
| Who uses this mount? | `lsof /mnt/x` or `fuser -vm /mnt/x` |
| Inode details | `stat FILE`, `ls -li` |
| Same inode | `find / -xdev -samefile FILE` |

## Primary sources

- [`inode(7)`](https://man7.org/linux/man-pages/man7/inode.7.html), [`unlink(2)`](https://man7.org/linux/man-pages/man2/unlink.2.html), [`rename(2)`](https://man7.org/linux/man-pages/man2/rename.2.html), [`symlink(7)`](https://man7.org/linux/man-pages/man7/symlink.7.html)
- [`hier(7)`](https://man7.org/linux/man-pages/man7/hier.7.html): directory layout
- [Kernel documentation: ext4](https://docs.kernel.org/filesystems/ext4/index.html)
- `man 8 lsof`, `man 8 tune2fs` (reserved blocks)
