---
title: Files, inodes and links
description: What a file really is on Linux, and why a disk can be full when no file looks big.
sidebar:
  order: 2
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, ext4.*

```story
"No space left on device." The cash desk takes no more orders.
You find the reason quickly: an old log file, 40 GB. You delete it and look at the disk again. **100% full.** You look for the file. It is gone. You look at the disk. Full.
Mira has a hammer in her hand. "Shall I?" Wait. There is a ghost on this disk, and in half an hour you will be able to see it.
```

```guess
? You delete a file of 40 GB, and not one byte becomes free. How can this be?
- The file is in the recycle bin
+ A program still has it open
- The disk is broken
! `rm` takes away only the name. The data stays as long as somebody still uses it. How a file can live without a name is the most important idea of this page.
```

## The basics first

Think of the cloakroom in a theatre. Your coat hangs on a hook with a **number**. You have a ticket with this number.

```scene
title A name is a ticket. The number leads to the file
n letter 0,0 "report.txt" "a name"
m letter 0,1.3 "copy.txt" "another name"
i passport 50,0.65 "Inode 4711" "owner, size, rights"
d disk 100,0.65 "Data" "the content"
n -- i
m -- i
i -- d
step The name `report.txt` is only a ticket. On it stands a number: 4711. | n>i "4711" blue | hi n
step The number leads to the **inode**, the card of the file. It knows the owner, the size and the rights. But **not the name**. | | hi i
step The card says where the data lies. | i>d "here" blue | hi d
step A second ticket with the same number leads to the same coat. This is a **hard link**. | m>i "4711" green | hi m
step You throw one ticket away with `rm`. The coat stays, because there is still another one. | | hi m,i
```

And if you throw away the **last** ticket? Then the coat goes, but only when nobody is wearing it. This is the ghost from the beginning: a program still wears the coat.

### Two kinds of links

```cards
letter | Hard link | A second name for the same number. Both are equal. No name is "the original"
file | Symbolic link | A piece of paper with the text "look over there". If the other one is gone, it points to nothing
```

:::tip[First visit?]
Learn to read [every column of ls -l](#read-every-column-of-ls--l) and the part [Is the disk full?](#is-the-disk-full-df-and-du). You will need both for the rest of your life. The other parts explain the riddles.
:::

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
- read every column of `ls -l`, `stat`, `df` and `lsof`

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

### Everything is one tree

On Windows, each disk has a letter. On Linux there is only **one tree**, and it begins at `/`. A second disk, a USB stick or a server in the network is hung into this tree at some directory. This is called **mounting**.

In plain words: the tree is a house. `/` is the front door. A new disk is not a new house, but a new room behind one of the doors. You walk through the door and do not notice that you are now on another disk.

Two kinds of path lead to a file:

- An **absolute** path begins with `/`, for example `/var/log/syslog`. It works from everywhere.
- A **relative** path begins at your current directory, for example `log/syslog`. `.` is this directory, `..` the one above, and `~` your home.

### Read every column of ls -l

```boxes
title One line of ls -l, piece by piece
row
seg - | a file | gray | 0.5
seg rw- | owner | blue | 0.8
seg r-- | group | green | 0.8
seg r-- | others | orange | 0.8
seg 1 | names | gray | 0.8
seg root root | owner, group | purple | 1.3
seg 4 | bytes | gray | 0.6
```

```console
$ ls -la --time-style=long-iso /etc/hostname /usr/bin/passwd /dev/vda /dev/null
crw-rw-rw- 1 root root   1, 3 2026-12-23 02:01 /dev/null
brw-rw---- 1 root disk 253, 0 2026-12-23 02:23 /dev/vda
-rw-r--r-- 1 root root      4 2026-12-22 06:56 /etc/hostname
-rwsr-xr-x 1 root root  93064 2026-12-16 18:33 /usr/bin/passwd
```

Take the line of `/etc/hostname`:

| Part | Here | Meaning |
| --- | --- | --- |
| First character | `-` | The type of the file. See the next table |
| Nine characters | `rw-r--r--` | Permissions: three for the owner, three for the group, three for all others. `r` is read, `w` is write, `x` is run a program or enter a directory. [The next page](/linux/03-permissions/) explains them, and also the short form as a number, such as `644` or `777` (everybody may do everything) |
| Number | `1` | How many names (hard links) this file has |
| First name | `root` | Owner |
| Second name | `root` | Group |
| Size | `4` | Bytes. For a device there are two numbers in this place: major 1 is the driver, and minor 3 the device of this driver |
| Date | `2026-12-22 06:56` | Last change of the content |
| Name | `/etc/hostname` | For a link, `-> target` follows |

`-a` also shows hidden files, and `--time-style=long-iso` prints the date as year-month-day. Without it, `ls` writes `Dec 22 06:56`.

A `+` after the permissions means that there is an ACL, and a `.` that there is a label of SELinux. The line `total 1000` at the top of a directory is the space used by its files, in KB.

Options that you will need: `-a` shows names that begin with a dot (hidden files), `-h` readable sizes, `-t` newest first, `-S` biggest first, `-r` reverse, `-d` the directory itself and not its content, `-i` the inode number, and `-R` everything below.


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

**And the ending of the name?** `photo.jpg` is a picture because of its **content**, not because of `.jpg`. Linux itself does not use the ending. It is a habit for people, and some programs look at it. The command `file` reads the content. Most formats begin with typical bytes, the **magic number**: a program for Linux begins with `7f 45 4c 46` (a byte 127, then `ELF`), and a script with `#!`. The kernel decides by these bytes, too. So a website that accepts files must look at the content, and never only at the name.

### What an inode is

Think of a library. The **catalogue card** says where the book stands, how thick it is, who may read it. The **title** in the index only points to the card. Linux works the same way:

- A **directory** is a list with two columns: a name and a number.
- The number leads to the **inode**. This is the card: size, owner, permissions, times, and where the data is.
- The **data blocks** hold the content.

**The name is not in the inode.** This single fact explains most of this page: why a file can have two names, why renaming a 50 GB file takes no time, and why a deleted file can still use space.

```boxes
title What stands where?
row Directory: only a list
seg report.txt | 4711 | blue
seg copy.txt | 4711 | blue
seg photo.jpg | 5120 | blue
row Inode 4711: the card
seg owner | mia | orange
seg rights | rw-r--r-- | orange
seg size | 6 bytes | orange
seg names | 2 | orange
row Data blocks
seg hello | the content | green
```

`stat` prints the card:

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

| Field | Meaning |
| --- | --- |
| `Size` | Length of the content in bytes |
| `Blocks` | Space on the disk, in units of 512 bytes. 8 × 512 = 4096 bytes, although the file has only 6. A filesystem gives out whole blocks |
| `IO Block` | A good size for reading and writing at once |
| The type | `regular file`, `directory`, `symbolic link`, ... |
| `Device` | On which disk it is, as major and minor number |
| `Inode` | The number of the card. It is unique only on this filesystem |
| `Links` | How many names point to it |
| `Access: (0664/...)` | Permissions as number and as letters |
| `Uid`, `Gid` | Owner and group, as number and name |
| Four times | See [Four times, not one](#four-times-not-one) |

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

**A trap with short paths.** A relative target starts at the directory of the **link**, not at the place where you typed the command:

```bash
cd /srv
ln -s data/today links/today       # wrong: points to /srv/links/data/today
ln -s ../data/today links/today    # right
ln -sr data/today links/today      # ln calculates the right path by itself
```

Think of a note on a door: "two rooms to the left" is meant from **this** door, not from the desk where the note was written.

**The whole chain.** A link can lead to another link. On Debian and Ubuntu this is common: `/usr/bin/editor` leads to `/etc/alternatives/editor`, and that leads to the real program. `readlink` shows one step. `readlink -f` goes to the end:

```console
$ readlink -f /usr/bin/editor
/usr/bin/nano
```

`realpath` does the same.

**What happens to the target?** Many commands go **through** a symbolic link:

| Command | Works on |
| --- | --- |
| `chown anna link` | The target. `chown -h` changes the link itself |
| `chmod 600 link` | The target. The link itself always shows `rwxrwxrwx`, and this means nothing |
| `find link` | The link. `find` does **not** go in, not even at the start |
| `find link/` or `find -H link` | The directory behind it |

`find -L` follows **every** link in the tree. Be careful: it can leave your tree, or meet the same file twice.

**`Too many levels of symbolic links`** normally means a circle: `a` points to `b`, and `b` to `a`. The kernel gives up after 40 links. `namei -l PATH` shows the way, step by step.

### What cp, mv and rm really do

```guess
? You move a file of 500 GB with `mv` into another directory on the same disk. How long does it take?
- Several minutes
- About an hour
+ Less than a blink
! `mv` writes a new line into one list and removes a line from another. The 500 GB do not move at all. Onto **another** disk, it takes the hour.
```

With names and inodes, you can predict each command:

| Command | What happens to the inode |
| --- | --- |
| `cp a b` | `b` is a new file with a **new inode**, if it did not exist. If it existed, its inode stays, and only the content is replaced |
| `mv a b` on the same filesystem | Only the name changes. The **same inode**, the same data. It takes no time, whatever the size is |
| `mv a /other-disk/b` | Copy, and then delete. A new inode, and it takes long |
| `ln a b` | A second name for the same inode |
| `ln -s a b` | A new small file that contains the text `a` |
| `rm a` | One name less |
| `echo x > a` | The content is emptied and written again. The inode stays |
| `sed -i ... a`, most editors | They write a new file and rename it. So the inode is **new**, and a hard link still points to the old content |

`cp` does not copy everything: the new file belongs to you, and gets the time of now. `cp -a` keeps owner, mode, times and links (the owner only as root). `cp -r` copies directories.

**A copy that needs no space.** On XFS and Btrfs, `cp` can make a **reflink**: a new file with its own inode that shares the data blocks with the old one. Only when one of the two changes, the changed part gets new blocks. So a change in one is **not** seen in the other. That is the difference to a hard link. `cp --reflink=always` insists on it. `cp` does it by itself where it is possible. (`du` counts both files completely, although the space is used only once.)

**`Text file busy`.** The kernel does not let anybody write into a program that is running. Put a new file beside it, and move it over the old name with `mv`. The running program keeps the old inode, and the next start takes the new one.

**`rm: remove write-protected regular file?`** `rm` asks this when you have no `w` on the file. If you answer `y`, it works anyway, because only the directory counts. `-f` does not ask.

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

```scene
title Why programs never see a half-written file
r person 0,0.65 "Web server" "reads app.conf"
n letter 50,0.65 "app.conf" "the name"
a file 100,0 "old version"
b file 100,1.3 "new version" "app.conf.new"
step The name `app.conf` points to the old file. | r>n>a "read" gray | hi a
step You write the new version under **another name**. Nobody looks at it yet, so it may be half finished. | | hi b
step `mv app.conf.new app.conf` turns the pointer around, in one single step. | n>b "now here" green | hi n,b
step Whoever reads now gets the complete new file. Nobody ever saw something in between. | r>n>b "read" green | hi r
```

**The same trap with `ln`.** If the link leads to a **directory**, `ln -sf NEW LINK` goes through the link and creates a new link inside that directory. The old link stays as it was. Use `ln -sfn NEW LINK`. `-n` means: treat the link itself as the target.

**And if the power fails in this second?** Then the order counts. The complete recipe has four steps:

1. Write the new file.
2. Bring its content to the disk: `sync new.conf`. Without this, the file can be **empty** after a power cut.
3. Rename it with `mv`.
4. Bring the directory to the disk, too: `sync .`. The new name is an entry in the directory, and this entry also waits in the memory at first.

### Deleting, and why the space does not come back

```scene
title The ghost on the disk
p gear 0,1 "Program" "writes its log"
n letter 55,0 "app.log" "the name"
d disk 100,1 "40 GB" "the data"
n -- d
p -- d
step A program writes into `app.log`. Name and program both hold on to the data. | p>d "write" blue | hi p,n
step You run `rm app.log`. The name is gone. `ls` and `du` see nothing any more. | | hi n
step But the program still holds the file and goes on writing. The space is not free. | p>d "still open" red | hi d
step You restart the program. It lets go, and **now** the 40 GB are free. | | hi p
```

`rm` does not delete data. It removes a **name**. The system call, the request of `rm` to the kernel, has an honest name: `unlink`. The kernel frees the data only when two things are true:

1. No name points to the inode any more (`Links: 0`).
2. No process has the file open.

So if a program is still writing to a log file, and you delete it, the file has no name but still exists, and it still grows. The disk stays full. This is the most common surprise with full disks. Restart the program, or tell it to open its log again.

Two more consequences:

- To delete, you need write permission on the **directory**, because you change its list. The permissions of the file do not matter.
- `rm` is not a safe way to destroy secrets. The data stays on the disk until something else uses the blocks. Encrypt the disk instead.

There is no trash on the command line. `rm -i` asks before each file. `rm -rf DIR` never asks, so look with `ls` first, and be careful with variables: `rm -rf "$DIR/"*` with an empty `DIR` begins at `/`.

**Save a file that was deleted by mistake.** As long as a program has it open, the content is still there. You can copy it back:

```bash
sudo lsof +L1                      # open files that have no name any more
sudo ls -l /proc/2031/fd           # the same for one process
sudo cp /proc/2031/fd/3 /srv/rescued.db
```

`2031` is the process ID, and `3` is the number of the open file. Do **not** stop or restart the program before the copy is ready. When it closes the file, the content is gone.

**And if nobody has it open?** Then it is difficult. ext4 clears the entries in the inode that say where the data was. Tools such as `extundelete` search the journal, and `photorec` searches the whole disk for known beginnings of files. Names and directories are lost. Stop writing to the disk at once, make an image of it, and work only with the image. A backup is so much easier.

**Somebody typed `rm -rf /` and stopped it after some seconds.** The most important rule: do **not** restart, and do **not** log out. Without `/bin` or `/boot`, there may be no way back in. The shell that is open now is your last door.

1. Keep this root shell open.
2. Copy what is left to another machine, first the data: `/home`, `/srv`, the databases in `/var`.
3. Then build the machine new, and bring the data back from the backup. Do not try to patch the old one. You would never know what is still missing.

**An empty answer proves nothing without `sudo`.** `lsof +L1` as a normal user sees only your own processes. So ask again with `sudo`.

### Size against space used

A program can jump forward in a file and write there. The gap needs no space on the disk. The filesystem only notes: "here are zeros". This is a **sparse** file:

```console
$ truncate -s 20M sparse
$ ls -lh sparse; du -h sparse
-rw-rw-r-- 1 student student 20M Dec 22 06:03 sparse
0	sparse
```

`truncate -s 20M` sets the size and writes nothing. `ls` shows the size, and `du` shows the space that is really used, here 0. Images of virtual machines are often sparse. Copy them
with `cp --sparse=always` or `rsync -S`, or the copy becomes full size.

The other direction exists too: many tiny files use more space than their size, because each one needs at least one block of 4 KB.

**The opposite of a hole: `fallocate`.** `truncate -s 1G f` only writes down a size. Nothing is reserved, so a later write can fail because the disk is full. `fallocate -l 1G f` really reserves the blocks, at once, without writing them. The file reads as zeros in both cases.

**Copy sparse files.** `tar -S` and `rsync -S` keep the holes. `tar` asks the filesystem where the holes are and skips them, so it is fast. `rsync` must read the full size, with all the zeros. So the copy is small, but the job still takes long.

**See both numbers.** `du -h FILE` shows the space that is really used. `du -h --apparent-size FILE` shows the length:

```console
$ truncate -s 100M sp
$ du -h --apparent-size sp
100M    sp
$ du -h sp
0       sp
```

### Is the disk full? df and du

```bars
title The same disk, two questions, two answers
df: how much is used? | 100 | 100 GB | red
du: how much do I see? | 60 | 60 GB | green
The difference: ghosts | 40 | 40 GB | orange
```

```console
$ df -hT / /boot
Filesystem     Type  Size  Used Avail Use% Mounted on
/dev/vda1      ext4   11G  3.2G  7.4G  31% /
/dev/vda13     ext4  989M  109M  814M  12% /boot
```

| Column | Meaning |
| --- | --- |
| `Filesystem` | The device, or a name such as `tmpfs` for a filesystem in memory |
| `Type` | Kind of filesystem (only with `-T`) |
| `Size`, `Used`, `Avail` | Total, used, and what a normal user can still write |
| `Use%` | Used as a part of used + available |
| `Mounted on` | The door into the tree |

`-h` prints sizes for people, with powers of 1024. You can name any file, and `df` shows the filesystem on which it lies: `df -h .` is "the disk where I am now".

`Used` and `Avail` together are often less than `Size`. ext4 keeps some blocks for root (5% by default when it is created with `mkfs.ext4`), so that root can still work when users have filled the disk.

**The two tools ask different questions:**

- `df` asks the filesystem: how many blocks are used? The answer is immediate.
- `du` walks through the directories and adds up the files that it can see. This can take minutes.

They disagree in these cases:

| Case | How to find it |
| --- | --- |
| A deleted file is still open | `sudo lsof +L1` lists open files without a name. Restart the program |
| Files are hidden under a mount point | See below |
| `du` may not read something | Run it with `sudo` |
| Sparse files | `du` shows less than `ls`. See [Size against space used](#size-against-space-used) |

**Hidden under a mount point:** `/data` had files before a disk was mounted there. They still use space on the old disk, but the new room is now in front of them. Show the root filesystem a second time in another place, without the disks mounted on it:

```bash
sudo mkdir -p /mnt/root
sudo mount --bind / /mnt/root
sudo du -sh /mnt/root/data
sudo umount /mnt/root
```

**Which directory is big?** Let `du` stop one level down, and sort by size:

```bash
sudo du -xh --max-depth=1 /var | sort -rh | head
```

`-x` stays on one filesystem, `-h` prints sizes such as `2.1G`, `-s` shows only the sum, and `sort -rh` understands these
sizes and puts the biggest first. Take the biggest directory and repeat the command there, until you find it.

```story
On beans, you find something strange.
The directory `/mnt/backup` holds 60 GB, and Tom's note says: "This is the backup disk." But when you ask with `df`, no disk is mounted there. So **on which disk** do all these backups lie?
Keep this question. The answer is on the page about storage, and it will not please Mira.
```

**Hard links count once.** `du` counts each inode only one time in a run, at the first place where it meets it. If you ask for two backup directories that share files, the first number is the full size, and the second shows only what is **additional** there.

#### "No space left", but there is space

A filesystem can run out of two things: blocks for data, and inodes. In the library: there is still space on the shelves, but no empty cards in the catalogue. Each file needs one inode, and
ext4 fixes their number when the filesystem is created. Millions of tiny files use up all inodes:

```console
$ df -i /
Filesystem      Inodes  IUsed   IFree IUse% Mounted on
/dev/vda1      1379840 105146 1274694    8% /
```

The columns are the same as before, but they count inodes. At `IUse%` 100, no new file is possible.
`sudo du --inodes -d 3 /var | sort -n | tail -3` shows which directories hold the most files. `--inodes` counts files, not bytes, and `-d 3` is short for `--max-depth=3`. Typical places are old sessions, mail queues and caches. XFS
creates inodes when it needs them, so it has this problem much less.

A **disk quota** can also stop you. It is a limit for one user or group, and writing fails for that
user only.

**A directory that stays slow.** A directory is a list, and it grows with its entries. On ext4 it does not become shorter when the files are deleted. If a directory once held a million files, `ls` stays slow there. Make a new directory, move the rest, and give it the old name.

#### Separate filesystems as a fence

When `/var/log` is its own filesystem, a log that grows without end can fill only that one. The
database on another filesystem keeps working.

**The price.** The space is divided. `/var` can be full while `/home` has much room. LVM makes this softer, because you can move space later. And `/etc` must stay on the root filesystem: `fstab` lies there, and the system needs it before it can mount anything else.

### Main directories

```tree
title The house, room by room
folder / | the front door
  folder etc | the office: all settings
  folder home | the bedrooms: one for each person
  folder usr | the workshop: installed programs
  folder var | the cellar: logs and databases. This is where disks get full
  folder tmp | the notepad: empty after a restart
  folder run | what is going on right now, in memory
  folder proc | a window into the kernel, no real files
  folder dev | the devices
  folder boot | the ignition key: kernel and boot loader
```

You do not need to learn this table by heart. But if you know the idea behind it, you can guess where something is: settings in `/etc`, programs in `/usr`, and everything that changes in `/var`.

| Path | Contents |
| --- | --- |
| `/etc` | Settings of the system and of services. Text files. Back it up |
| `/usr` | Installed programs and libraries. Only the package manager writes here. `/bin`, `/sbin` and `/lib` are links into it |
| `/usr/local` | Programs that you installed yourself. The package manager does not touch it |
| `/var` | Data that changes: logs (`/var/log`), caches (`/var/cache`), databases and state (`/var/lib`) |
| `/home`, `/root` | Home directories of the users, and of root |
| `/run` | State since the start, in memory: sockets, PID files. Gone after a restart |
| `/tmp` | Temporary files. In memory (tmpfs) on Ubuntu 26.04, and gone after a restart |
| `/var/tmp` | Temporary files that survive a restart |
| `/proc`, `/sys` | No real files. The kernel shows its state here. See [How Linux fits together](/linux/21-how-linux-works/) |
| `/dev` | Devices. `/dev/null` throws everything away, `/dev/zero` gives endless zeros, and `/dev/vda` is a disk |
| `/boot` | Kernel, initramfs and boot loader |
| `/mnt`, `/media` | Places to mount something for a short time, and removable disks |
| `/srv`, `/opt` | Data that the server offers, and large software from outside the distribution |

**Why `/bin` is a link.** On modern systems `/bin`, `/sbin` and `/lib` are links to the directories below `/usr`. This is called **merged /usr**. All files of the distribution lie in one tree, which you can share, save or make read-only as a whole. The old paths still work.

**Where does what belong?** The list of the directories is a standard with a name: the **FHS** (*Filesystem Hierarchy Standard*). `man hier` explains each directory on your own machine, and it works without the internet.

**Three directories below `/var` that people mix up:**

| Directory | May I empty it? |
| --- | --- |
| `/var/cache` | Mostly, but use the command of the program, for example `sudo apt clean`. **Not** `/var/cache/debconf`: there are your answers to the questions of the packages |
| `/var/spool` | **No.** Work waits here: mails, print jobs, crontabs |
| `/var/lib` | **Never.** Databases and the memory of the package manager |

In your home directory, it is similar: `~/.cache` may be deleted, `~/.config` has your settings, and `~/.local/share` the data of your programs.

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

```scene
title The way to /var/log/syslog: one door after the other
s person 0,0.5 "You"
a folder 28,0.5 "/" "x?"
b folder 52,0.5 "var" "x?"
c folder 76,0.5 "log" "x?"
f file 100,0.5 "syslog" "r?"
s>a "go in" green
a>b
b>c
c>f "read" blue
```

**The permissions are checked only once, when the file is opened.** If you take the rights away with `chmod` afterwards, a process that already has it open reads on. Only the next `open` fails. To stop it at once, end or restart the process.

**A directory with millions of files.** `ls` seems to hang, because it first reads all names, sorts them, and asks for the data of each file for the colours. `ls -f` prints the names at once, without sorting.

### Which process uses a file? lsof

`lsof` means "list open files". On Linux nearly everything is a file, also network connections:

```console
$ sudo lsof -p 1 | head -6
COMMAND PID USER  FD      TYPE             DEVICE SIZE/OFF       NODE NAME
systemd   1 root cwd       DIR              253,1     4096          2 /
systemd   1 root rtd       DIR              253,1     4096          2 /
systemd   1 root txt       REG              253,1   141776       5002 /usr/lib/systemd/systemd
systemd   1 root mem       REG              253,1  6390624       5417 /usr/lib/x86_64-linux-gnu/libcrypto.so.3
```

| Column | Meaning |
| --- | --- |
| `COMMAND`, `PID`, `USER` | Who has it open |
| `FD` | How it is used. `cwd` is the current directory, `rtd` the root directory, `txt` the program itself, `mem` a library in memory. A number is a file descriptor, with `r` (read), `w` (write) or `u` (both) |
| `TYPE` | `REG` normal file, `DIR` directory, `CHR` device, `FIFO` pipe, `IPv4`, `unix` sockets |
| `DEVICE` | Major and minor number of the disk |
| `SIZE/OFF` | Size, or the position in the file (`0t...`) |
| `NODE` | Inode number |
| `NAME` | Path, or the connection. `(deleted)` after it: the name is gone |

| Command | Question |
| --- | --- |
| `sudo lsof /var/log/syslog` | Who has this file open? |
| `sudo lsof +D /srv/data` | Who uses something below this directory? |
| `sudo lsof -p PID` | What does this process have open? |
| `sudo lsof -u mia` | All open files of this user |
| `sudo lsof -nP -i :22` | Who uses port 22? `-n` and `-P` keep numbers instead of names |
| `sudo lsof +L1` | Deleted files that are still open |

### Four times, not one

| Time | Name | Changes when |
| --- | --- | --- |
| `Access` | atime | The file is read. With the mount option `relatime` (default), it is written only at the first reading after a change of the file, or if the old time is more than a day old. Writing it for each reading would be slow |
| `Modify` | mtime | The **content** changes. `ls -l` shows this one |
| `Change` | ctime | The content or the **inode** changes: mode, owner, name, links |
| `Birth` | btime | The file was created. No normal tool can change it |

```console
$ stat /etc/hostname | tail -4
Access: 2026-12-22 06:57:04.046990013 +0000
Modify: 2026-12-22 06:56:54.503990582 +0000
Change: 2026-12-22 06:56:54.510990581 +0000
 Birth: 2026-12-12 16:27:56.968827214 +0000
```

Date, time with nanoseconds, and the distance to UTC. This file was created with the image of the system on 12 December, and somebody wrote into it ten days later.

`touch -d '2020-01-01' FILE` can set mtime to any value, but not ctime. So if mtime is much older than ctime, somebody set the time,
changed the mode, or unpacked an archive. This helps after a break-in.

### What write promises

After a program writes and gets the answer "success", the data is normally only in **memory**. The kernel writes it to the disk some seconds later, because this is much faster. In plain words: the post office has accepted the letter, but the van has not left yet.

If the power fails in these seconds, the data is gone. A program that must be sure calls `fsync`, and then the kernel answers only when the disk has it. Databases do this. `sync` does it for everything. This is also why you must unmount a USB stick before you pull it out. [Memory](/linux/23-memory/#what-happens-when-you-write) explains the details.

**When `fsync` fails.** Then a program must not simply try again. The kernel may already have marked the pages as clean, and the second `fsync` says "all fine", although the data never reached the disk. A good database treats the first error as final: it stops and repairs itself from its log.

**`Argument list too long`.** This one comes from the kernel as well. When a program starts, its arguments and its environment together may only have a limited size (`getconf ARG_MAX` shows it, here 2097152 bytes). In `rm *` with a million files, the shell writes a million names, and `rm` never starts. `find . -maxdepth 1 -type f ! -name '.*' -delete` needs no list (without `! -name '.*'` it would delete the hidden files too, which `rm *` does not), and `xargs` cuts the list into pieces. Builtins of the shell such as `echo *` start no program, so they have no limit.

**Only one filesystem.** Plain `sync` waits for **all** filesystems. If a network server is dead, it can wait forever. `sync -f /data` writes back only the filesystem that contains `/data`.

## Worked example

**Problem:** `df` says a filesystem is 73% full but `du` finds almost nothing.

```console
$ df -h /mnt/lab-files
Filesystem      Size  Used Avail Use% Mounted on
/dev/loop0       60M   41M   16M  73% /mnt/lab-files
$ sudo du -sh /mnt/lab-files
48K	/mnt/lab-files
```

(`/dev/loop0` is a **loop device**: a normal file that the kernel shows as a disk. The lab uses it as a practice disk.)

The missing 40 MB is not reachable by name. The usual reason is a deleted file
that is still open. `lsof +L1` lists open files with a link count below 1:

```console
$ sudo lsof -a +L1 /mnt/lab-files
COMMAND  PID USER  FD   TYPE DEVICE SIZE/OFF NLINK NODE NAME
python3 2442 root   3w   REG    7,0 41943040     0   16 /mnt/lab-files/app/log/app.log (deleted)
```

`+L1` means "fewer than 1 name left", and the column `NLINK` shows it: 0. `-a` means "and": **all** conditions must be true. Without it, `lsof` shows files that fulfil one **or** the other. `3w` is descriptor 3, open for writing.

Process 2442 holds it as descriptor 3. Restarting the service closes it. If you
cannot restart it, you can empty the file through `/proc`, which frees the blocks
but destroys the content:

```bash
sudo truncate -s 0 /proc/2442/fd/3
```

`/proc` has one directory for each running process, here 2442. In it, `fd/3` is a door to the file that this process has open as number 3. So you still reach the file, although its name is gone.

**Which program is it, and how do you stop it properly?** Often it is a service, a program that runs in the background. `systemctl status 2442` shows to which service a process number belongs, and `sudo systemctl stop NAME` stops this service. More is on the page about [systemd](/linux/07-systemd/).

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

### More practice: read the output

1. `df -h /` says 100%, and `df -i /` says 12%. `sudo du -xsh /` finds only 40% of the space. What is your next command?
2. `ls -l` shows `lrwxrwxrwx 1 root root 11 ... current -> releases/42`. Do the permissions `rwxrwxrwx` mean that everybody can change the target?

<details>
<summary>Solutions</summary>

1. `sudo lsof +L1`, for deleted files that are still open. Then look under the mount points.
2. No. The mode of a link is never used. The mode of the target counts.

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

1. *What happens when I run `rm`?* Strong answer: unlink, link count, open descriptors, and when blocks are freed. ([Deleting](#deleting-and-why-the-space-does-not-come-back))
2. *`df` is full and `du` is not. Go.* Strong answer: deleted open files, hidden mounts, reserved blocks, with the command for each. ([df and du](#is-the-disk-full-df-and-du))
3. *Hard or symbolic link for a release switch?* Strong answer: symbolic, because it can point to a directory and be replaced atomically. ([Replace a file safely](#replace-a-file-safely))
4. *What is an inode?* Strong answer: metadata and block pointers, no name, one per file, limited in number on ext4. ([What an inode is](#what-an-inode-is))
5. *How do you replace a file safely?* Strong answer: temporary file on the same filesystem, sync if it must survive a crash, then rename. ([Replace a file safely](#replace-a-file-safely))

## Cheat sheet

| Task | Command |
| --- | --- |
| Free space, free inodes | `df -h`, `df -i` |
| Biggest directories | `du -xh --max-depth=1 DIR \| sort -rh \| head` |
| Inodes by directory | `du --inodes -d 2 DIR \| sort -n` |
| Deleted but open files | `lsof +L1` |
| Who uses this mount? | `sudo lsof /mnt/x` |
| Inode details | `stat FILE`, `ls -li` |
| Same inode | `find / -xdev -samefile FILE` |

## Primary sources

- [`inode(7)`](https://man7.org/linux/man-pages/man7/inode.7.html), [`unlink(2)`](https://man7.org/linux/man-pages/man2/unlink.2.html), [`rename(2)`](https://man7.org/linux/man-pages/man2/rename.2.html), [`symlink(7)`](https://man7.org/linux/man-pages/man7/symlink.7.html)
- [`hier(7)`](https://man7.org/linux/man-pages/man7/hier.7.html): directory layout
- [Kernel documentation: ext4](https://docs.kernel.org/filesystems/ext4/index.html)
- `man 8 lsof`, `man 8 tune2fs` (reserved blocks)

```next
You can find a ghost that eats 40 GB, and set the space free without a restart of the machine.
The new waiter wants to change the menu on the website. "Permission denied." Tom's old way to solve this was the number 777. It works every time. Why would a professional never do it?
/linux/03-permissions/ | Users and permissions
```
