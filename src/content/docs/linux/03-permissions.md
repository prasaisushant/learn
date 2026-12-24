---
title: Users and permissions
description: How Linux decides who may read, change or run something, from mode bits to ACLs and capabilities.
sidebar:
  order: 3
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, sudo-rs 0.2.13.*

```story
Lena is new in the café. She wants to correct a price on the website.
"Permission denied." In Tom's notes stands the magic cure: `chmod 777`. You look around on beans, and you find it **everywhere**. Even on the old price lists and on the scripts. Only this one file was forgotten.
"So everybody could change our files?" asks Mira. Everybody who gets into beans, even through a small hole in the website. "Since when?" You look at the date. For three years.
```

```guess
? A file belongs to you, but the owner may do nothing with it: `---rw-rw-`. Can you read it?
- Yes, everybody else can, so I can too
+ No
- Yes, because it is mine
! Linux looks for the first description that fits you. You are the owner, so the first three letters count, and there it stops. It never reaches the generous ones. A strange rule, and the key to this whole page.
```

## The basics first

Three questions decide everything. Who owns the file? Which group does it belong to? What may each of them do?

```cards
person | Owner | One person. Usually the one who made the file
house | Group | Several people with the same work, for example `kitchen`
internet | Others | Everybody else on this machine, also the services
```

For each of the three, there are three permissions:

```boxes
title Nine letters are three times three
row
seg r w - | owner: read and write | blue
seg r - - | group: only read | green
seg - - - | others: nothing | orange
```

The kernel asks **who you are** first, and then it reads only **one** of the three parts:

```scene
title Only one of the three doors is yours
u person 0,0.65 "Lena" "in group kitchen"
o crown 60,0 "Owner?" "mira"
g house 60,1.1 "Group?" "kitchen"
t internet 60,2.2 "Others"
f file 100,1.1 "prices.txt" "rw-r-----"
step Lena wants to open `prices.txt`. | u>o "am I the owner?" blue | hi u
step No, it belongs to `mira`. Next question. | u>g "in the group?" blue | hi o
step Yes! So the middle three letters count: `r--`. She may read. | g>f "read" green | hi g
step Writing is not among them. The kernel says no, and does **not** go on to look at "others". | f>u "write: denied" red | hi f
```

The numbers are only a short form. **r is 4, w is 2, x is 1.** Add them for each of the three. Play with it until it feels easy:

```try
chmod
```

:::tip[First visit?]
Read [How Linux decides](#how-linux-decides-in-plain-words), [Mode bits](#mode-bits-r-w-x) and [Change modes and owners](#change-modes-and-owners). Special bits, ACLs and capabilities can wait until you meet them.
:::

## Why this matters

After a deploy, a web server returns 403 for every page. The files are readable,
so an engineer runs `chmod -R 777` on the whole tree. The site works again, and
now any account on the server can change its code. The real fault was one parent
directory without execute permission.

## Objectives

After this page you can:

- read a mode such as `rwxr-s---` and write it in octal
- explain why access is refused, checking every directory in the path
- calculate the result of a umask
- use set-GID directories and the sticky bit for shared work
- read an ACL and explain its mask
- read `/etc/passwd`, `id` and `sudo -l`
- explain what root can do, and how capabilities split that power

## Prerequisites

- [Files, inodes and links](/linux/02-files/)

## Mental model

A process has a user ID and a set of group IDs. A file has an owner, a group and
a mode. The kernel picks **one** class and uses only that class.

```mermaid
flowchart TD
  A[Process wants to open a file] --> R{Has the capability<br/>to bypass checks?}
  R -->|yes, usually root| OK[Mode checks pass]
  R -->|no| O{User ID equals owner?}
  O -->|yes| U[Use owner bits only]
  O -->|no| G{In the file's group<br/>or an ACL entry?}
  G -->|yes| GB[Use group bits or ACL,<br/>limited by the mask]
  G -->|no| X[Use other bits]
```

The kernel first needs execute permission on every directory in the path. After
the mode checks, a security module such as AppArmor or SELinux can still refuse.

## In depth

### How Linux decides, in plain words

Think of a house with three kinds of keys. The **owner** has one key, the **group** (the family) has another, and **others** (everybody else) have a third. For each file, Linux looks at who you are and uses **exactly one** of the three:

1. Are you root? Then nearly everything is allowed.
2. Are you the owner? Then only the first three letters count.
3. If not: are you in the group? Then only the second three letters count.
4. If not: the last three letters count.

Linux stops at the first match. So if the owner has fewer rights than the group, the owner really has fewer rights:

```console
$ ls -l note
----r--r-- 1 student student 6 Dec 23 02:38 note
$ cat note
cat: note: Permission denied
```

`student` is the owner, so `---` counts. The owner cannot read the file, although everybody else can.


### Accounts: names are for people, numbers are for the kernel

```console
$ id
uid=1000(student) gid=1000(student) groups=1000(student),4(adm)
```

`uid` is your user number, `gid` your main group (new files get this group), and `groups` all your groups. The kernel knows only these numbers. The names come from two text files.

**`/etc/passwd`**, one line for each account:

```console
$ grep -E '^(root|student|sshd)' /etc/passwd
root:x:0:0:root:/root:/bin/bash
sshd:x:986:65534:sshd user:/run/sshd:/usr/sbin/nologin
student:x:1000:1000::/home/student:/bin/bash
```

| Field | `student` | Meaning |
| --- | --- | --- |
| 1 | `student` | Name |
| 2 | `x` | The password is in `/etc/shadow` |
| 3 | `1000` | User ID. **0 is root, whatever the name is.** 1 to 999 are services, and people begin at 1000 |
| 4 | `1000` | Main group |
| 5 | (empty) | Comment, usually the full name |
| 6 | `/home/student` | Home directory |
| 7 | `/bin/bash` | The program at login. `/usr/sbin/nologin` refuses the login. Services have it |

```boxes
title One line of /etc/passwd
row student:x:1000:1000:
seg student | name | blue
seg x | see shadow | gray
seg 1000 | user number | orange
seg 1000 | group number | orange
row :/home/student:/bin/bash
seg /home/student | home directory | green
seg /bin/bash | first program | purple
```

**`/etc/group`** has four fields: name, password (`x`), number, and the extra members: `dev:x:1002:mia,ben`.

**`/etc/shadow`** holds the password hashes. Only root and, on Debian and Ubuntu, the group `shadow` can read it. A **hash** is a code that is calculated from the password. It cannot be calculated back. At login, the system calculates it again from what you type and compares. A `!` or `*` there means that no password works. The login with an SSH key can still work.

| Task | Command |
| --- | --- |
| Show IDs and groups | `id mia` |
| Look up a user or group, also from a company directory | `getent passwd mia`, `getent group dev` |
| Create a user | `sudo useradd -m -s /bin/bash mia`. `-m` makes the home directory, `-s` sets the shell |
| Create a user for a service | `sudo useradd -r -s /usr/sbin/nologin app`. `-r` means system user: low number, no home, no login |
| Create, delete a group | `sudo groupadd dev`, `sudo groupdel dev` |
| Add to a group, keeping others | `sudo usermod -aG dev mia`. `-G` names the groups, `-a` means add |
| Lock the password | `sudo passwd -l mia`. `-u` unlocks it |

**Two traps.** Without `-a`, `usermod -G` **replaces** all extra groups. If this removes you from `sudo`, you cannot repair it. And groups are read at login: a running session does not see a new group. Log out and in, also from tmux.

**`$SHELL` is not always your shell.** This variable holds the login shell from `/etc/passwd`. If you start `zsh` by hand, `$SHELL` still says `/bin/bash`. `ps -p $$` shows what really runs.

**Everything in one command, with the numbers you want:**

```bash
sudo groupadd -g 1050 office
sudo useradd -m -u 1455 -g office -G sudo -s /bin/bash -c "Harry Lime" harry
```

| Option | Meaning |
| --- | --- |
| `groupadd -g 1050` | The number of the group (GID). Useful when files with this number are already there |
| `-u 1455` | The number of the user (UID) |
| `-g office` | The **primary** group: new files belong to it |
| `-G sudo` | More groups, with commas between them. On Red Hat, the group for sudo is `wheel`. A group that does not exist stops the whole command |
| `-m`, `-s`, `-c` | Make the home directory, set the shell, and the full name (also later with `usermod -c`) |

Without `-g`, `useradd` makes a group with the name of the user. If such a group already exists, it refuses. Then write `-g NAME`.

### Mode bits: r, w, x

Every file and directory has nine bits. The letters mean different things for files and for directories, and this is the part that most people get wrong:

| Bit | On a file | On a directory |
| --- | --- | --- |
| `r` (4) | Read the content | List the **names** in it |
| `w` (2) | Change the content | Add, rename and delete names (needs `x` too) |
| `x` (1) | Run it as a program | **Walk through it** to what is inside |

In plain words, a directory is a corridor with doors. `r` lets you read the list on the wall. `x` lets you walk in. `w` lets you put up and take down name plates.

```scene
title On a directory, the three letters mean something else
p person 0,1.1 "You"
r list 100,0 "r" "read the list of names"
x folder 100,1.1 "x" "walk through the door"
w tool 100,2.2 "w" "hang up, take down names"
p -- r
p -- x
p -- w
```

**From letters to numbers.** For each group of three, add the numbers: `r` is 4, `w` is 2, `x` is 1.

| Letters | Calculation | Number |
| --- | --- | --- |
| `rwx` | 4 + 2 + 1 | 7 |
| `rw-` | 4 + 2 + 0 | 6 |
| `r-x` | 4 + 0 + 1 | 5 |
| `r--` | 4 + 0 + 0 | 4 |
| `---` | 0 | 0 |

So `rwxr-x---` is 750. The usual values:

| Mode | Letters | For |
| --- | --- | --- |
| 644 | `rw-r--r--` | Normal files |
| 600 | `rw-------` | Secrets, private keys |
| 640 | `rw-r-----` | Settings that a service group may read |
| 755 | `rwxr-xr-x` | Programs and public directories |
| 750 | `rwxr-x---` | Directories for a group |
| 700 | `rwx------` | `~/.ssh` |
| 777 | `rwxrwxrwx` | Almost never right. Everybody can change it |

**Combinations on a directory:**

| Bits | Result |
| --- | --- |
| `r--` | You see names, but you cannot open anything. `ls -l` prints `-????????? ? ? ? ?  ? f` |
| `--x` | You cannot list, but you can open a file if you know its name |
| `r-x` | The normal case for reading |
| `-wx` | You can put files in and not see what is there, like a letter box |

```guess
? A file belongs to root, and you may not even read it. But it lies in your own home directory. Can you delete it?
+ Yes
- No
- Only with sudo
! Deleting takes a name out of a list. The list is the directory, and the directory is yours. The rights of the file are not asked.
```

**Deleting depends on the directory, not on the file.** You can delete a file that you cannot even
read, if you can write to its directory.

**Uploads on a website.** What if a guest of the website uploads a script, and the web server runs it? The mode bits do not help here, and neither does the mount option `noexec`: the interpreter only **reads** the file. Keep uploads outside the directory of the website, or switch off scripts for this path in the configuration of the web server.

### Change modes and owners

With numbers, you set all bits. With **letters**, you change only some of them. A letter command has three parts:
who, what, and which bits.

| Who | What | Bits |
| --- | --- | --- |
| `u` owner, `g` group, `o` others, `a` all | `+` add, `-` remove, `=` exactly this | `r`, `w`, `x`, `s`, `t`, and `X` |

One file, step by step:

```console
$ ls -l run.sh
-rw-r----- 1 student student 0 Dec 22 14:41 run.sh
$ chmod u+x run.sh; stat -c '%a %A' run.sh
740 -rwxr-----
$ chmod g-r,o= run.sh; stat -c '%a %A' run.sh
700 -rwx------
$ chmod a=r run.sh; stat -c '%a %A' run.sh
444 -r--r--r--
```

`stat -c` prints only what you ask for: `%a` the mode as a number, `%A` in letters, `%n` the name, `%U` the owner, `%G` the group.

1. `u+x`: the owner also gets `x`. The rest stays.
2. `g-r,o=`: the group loses `r`, and others get nothing.
3. `a=r`: everybody has exactly `r`.

**A whole directory tree.** `chmod -R 755` is a typical mistake, because it also makes every text file executable.
The capital `X` means: `x` only for directories, and for files that already have an `x`:

```console
$ chmod -R u=rwX,go=rX t
$ stat -c '%a %n' t t/s t/f
755 t
755 t/s
644 t/f
```

**Owner and group:**

```bash
sudo chown mia report.txt             # new owner
sudo chown mia:dev report.txt         # owner and group
chgrp dev report.txt                  # only the group
sudo chown -R app:app /srv/app        # a whole tree
chmod --reference=a.txt b.txt         # copy the mode of a.txt
```

Only root can give a file to somebody else. You can change the group of your own file to a group that you are in.
Check the path twice before `chown -R` as root. `chown -R mia /` cannot be undone in a simple way.

**After a `chmod -R 777 /etc`**, one of the first things that breaks is SSH. `sshd` refuses its private keys if others can read them, and nobody can log in. Repair the modes from a backup, or copy them from an equal machine:

```bash
sudo getfacl -R /etc > modes.txt      # on the healthy machine; the names are stored without the first /
# copy modes.txt to /root on the broken machine, then there:
cd / && sudo setfacl --restore=/root/modes.txt      # must run in /, with the full path of the list
```

On Red Hat, `rpm --setperms PACKAGE` puts back the modes of a package.

**`chown -R` as root in a directory of somebody else is dangerous.** The other person can put a hard link to an important file there, and you give this file away. `chown -R` does not follow symbolic links by default, but a hard link looks like a normal file. The kernel prevents most of these links today (`fs.protected_hardlinks`).

### Special bits

```story
"One thing I do not understand," says Lena.
"Only root may write into the file with the passwords. But I have changed my own password. **So I wrote into it.** How?"
A very good question. The answer is one letter, an `s`, and it is one of the most dangerous letters in Linux.
```

There are three more bits. They stand in front as a fourth number.

| Bit | Number | Seen as | Effect |
| --- | --- | --- | --- |
| set-UID | 4000 | `s` in place of the owner's `x` | The program runs with the rights of the file's **owner**, not of the person who starts it |
| set-GID | 2000 | `s` in place of the group's `x` | A program runs with the file's group. In a **directory**, new files get the group of the directory |
| sticky | 1000 | `t` at the end | In a directory, only the owner of a file (or of the directory, or root) may delete or rename it |

```console
$ ls -l /usr/bin/passwd
-rwsr-xr-x 1 root root 93064 Dec 16 18:33 /usr/bin/passwd
$ stat -c '%a %n' /tmp
1777 /tmp
```

**How can `passwd` know who you are, if it runs as root?** Each process has two user numbers:

- The **real** user is the person who started it.
- The **effective** user is the one whose rights count.

```console
$ ps -o ruser,euser,cmd -C passwd
RUSER    EUSER    CMD
student  root     passwd
```

Normally both are the same. A set-UID program changes only the effective one. `passwd` works with the rights of root (`EUSER`), but it looks at `RUSER` to decide whose password may be changed.

- **set-UID:** you want to change your password. It is in `/etc/shadow`, which only root may write. So `passwd` belongs to root and has set-UID. You start it, and it runs as root, but it only lets you change your own password. Every such program is a possible way to root, so keep the list short. Linux ignores set-UID on scripts.
- **set-GID on a directory:** a team shares `/srv/team`. Without it, each new file gets the main group of its author, and the others cannot change it.
- **sticky:** everybody may write to `/tmp`. Without the bit, everybody could delete the files of everybody.

A capital `S` or `T` means that the special bit is set, but the `x` below it is missing. This is usually a mistake.

```scene
title How passwd may write what you may not
u person 0,0.6 "Lena" "real user"
p key 50,0.6 "passwd" "belongs to root, s"
f lock 100,0.6 "/etc/shadow" "only root writes"
u -- p
p -- f
step Lena tries to write into the file herself. | u>p>f "write" red | hi u
step That does not work. But she may **start** `passwd`, and this program has the `s`. | u>p "start" blue | hi p
step So it runs with the rights of its **owner**, root. It asks for her old password. | p>u "old one?" orange | hi u
step And it changes only her own line, nothing else. | p>f "one line" green | hi f
```

If such a program has a hole, everybody gets root through it. This is why every one of them is on a list that good administrators check.

**First `chown`, then `chmod`.** When a program file gets a new owner or group, the kernel takes the set-UID bit away:

```console
$ stat -c %a tool
4755
$ sudo chown leo2 tool
$ stat -c %a tool
755
```

Think why: a program that runs as `mia` would suddenly run as `leo2`, and nobody has decided that. So set the owner first and the special bit after it.

**The `s` of a directory does not go away so easily.** We gave the mode 755 to a directory with 2775, and the `s` stayed: `drwxr-sr-x`. For directories, a normal number leaves these bits alone. `chmod g-s DIR` or `chmod 00755 DIR` removes them.

**The trap with `PATH`.** A set-UID program calls `tar` without its full path. An attacker writes their own program named `tar`, and puts its directory at the front of `PATH`. Now it runs as root. So such programs, and all scripts for root, must use full paths and set their own `PATH`.

### umask: the mode of new files

```boxes
title What the umask covers is taken out of what the program asks for
row The program asks: 666
seg rw- | owner | blue
seg rw- | group | green
seg rw- | others | orange
row The umask covers: 027
seg nothing | 0 | gray
seg w | 2 | red
seg r w x | 7 | red
row The new file: 640
seg rw- | owner | blue
seg r-- | group | green
seg --- | others | orange
```

Why does a new file get 644 or 664, although you said nothing? Two things decide:

1. The program **asks** for a mode. Nearly all ask for 666 for files and 777 for directories.
2. The **umask** takes bits away.

In plain words: the umask is a stencil. Where it covers, nothing can be painted.

```console
$ umask
0002
$ umask 027
$ touch f1; mkdir d1; stat -c '%a %n' f1 d1
640 f1
750 d1
```

`027` covers: nothing for the owner (0), `w` for the group (2), and everything for others (7). So 666 becomes 640, and 777 becomes 750.

- It clears bits and does not subtract. 666 with umask 027 is 640, not 639.
- New files never get `x` from `touch`, because the program did not ask for it.
- The umask belongs to the shell and its children. For good, put `umask 027` into `~/.profile`. For a service, use `UMask=0027` in its unit.

**On Red Hat,** `~/.profile` has no effect, because Bash finds `~/.bash_profile` first. Put `umask 027` into `~/.bashrc` for one user, or into a file such as `/etc/profile.d/umask.sh` for all. Log in again, and test it: `umask; touch f; mkdir d; ls -ld f d`. In `/etc/login.defs`, `UMASK` and `HOME_MODE` decide about the mode of new home directories.

### Access control lists

Owner, group, others: three keys. What if the file belongs to `root:dev`, and **one more** person must read it? Do not make it readable for all. An **ACL** adds entries for further users and groups:

```console
$ sudo setfacl -m u:bob:r config.yml
$ getfacl config.yml
```

| Command | Effect |
| --- | --- |
| `setfacl -m u:bob:r FILE` | Add or change (`-m`) an entry: user bob, read |
| `setfacl -m g:ops:rx DIR` | The same for a group |
| `setfacl -d -m g:dev:rwx DIR` | A **default** entry: new files in this directory start with it |
| `setfacl -x u:bob FILE` | Remove one entry |
| `setfacl -b FILE` | Remove all |
| `setfacl -R ...` | For a whole tree |

`ls -l` shows a `+` after the mode when there is an ACL.

**The mask, the usual trap.** After an ACL was set, somebody runs `chmod 600`:

```console
$ sudo chmod 600 config.yml
$ getfacl config.yml
# file: config.yml
# owner: root
# group: dev
user::rw-
user:bob:r--	#effective:---
group::r--	#effective:---
mask::---
other::---
```

| Line | Meaning |
| --- | --- |
| `user::rw-` | The owner. The empty place between the colons means "the owner" |
| `user:bob:r--` | The entry for bob |
| `#effective:---` | What bob **really** gets: nothing |
| `group::r--` | The group of the file |
| `mask::---` | The most that all named users, named groups and the group can get |
| `other::---` | Everybody else |

Each right must be in the entry **and** in the mask. When an ACL exists, the middle three letters of `ls -l` are the **mask**, so `chmod 600` set the mask to nothing and switched off everybody. Look for `#effective`. Repair it with `sudo setfacl -m m::r config.yml`.

**Who may change it?** Only the owner of a file and root may change its mode or its ACL. The right to write is not enough.

**The order of the questions.** The kernel goes through the list from top to bottom and stops at the first match:

1. Are you the owner? Then the entry of the owner counts.
2. Is there an entry with your name (`user:bob`)? Then only this one counts.
3. Are you in the owning group or in a named group? Then these count.
4. Otherwise: `other`.

So `user:bob:---` locks out Bob, even if his group may read. With several groups there is one more detail: a single entry must contain **everything** that you ask for. If one group gives `r` and another gives `w`, you can open the file for reading, and you can open it for writing, but not for both at once.

**Save and copy ACLs.** `getfacl -R /srv/data > acls.txt` saves the ACLs, modes and owners of a tree, and `setfacl --restore=acls.txt` puts them back. `getfacl` leaves out the first `/` of a path, so run the restore in `/`: `cd / && sudo setfacl --restore=/root/acls.txt`. When you copy, not every tool takes ACLs along:

| Keeps ACLs | Loses them |
| --- | --- |
| `cp -a`, `cp -p` | `cp -r` |
| `rsync -A` (often as `-aAX`) | `rsync -a` |
| `tar --acls`, at both ends | plain `tar` |

**Remove only the default part.** `setfacl -k DIR` deletes the default ACL, so new files no longer inherit it. The normal entries of the directory stay. (`-b` deletes everything.)

**The mask comes back.** Each `setfacl -m` calculates the mask anew, so that all entries count again. If you had made it smaller on purpose, this is lost. `setfacl -n -m ...` leaves the mask alone, or you write it with the rest: `setfacl -m u:bob:r,m::r FILE`.

**Copy an ACL to another file:** `getfacl a.txt | setfacl --set-file=- b.txt`.

**A new file in a directory with a default ACL.** The umask does not count there, but the wish of the program does. `touch` asks for 666, without `x`. So an entry `user:lea:rwx` becomes `rw-` in the end, and `getfacl` shows `#effective:rw-`.

### Root and capabilities

```boxes
title Do not give the whole ring of keys if one key is enough
row root
seg ports | | orange
seg network | | orange
seg disks | | orange
seg clock | | orange
seg all files | | orange
row A web server with one capability
seg ports | yes | green
seg | no | gray
seg | no | gray
seg | no | gray
seg | no | gray
```

Root may do everything. For a program that only needs one special thing, this is far too much. So the kernel divides the power of root into about 40 pieces, the **capabilities**. In plain words: not the master key, but one key for one door.

```console
$ getcap /usr/bin/ping
/usr/bin/ping cap_net_raw=ep
```

`cap_net_raw` is the right to send raw network packets. The letters after `=` say how the program gets it:

| Letter | Name | Meaning |
| --- | --- | --- |
| `e` | effective | It is switched on from the start |
| `p` | permitted | The program may have it |
| `i` | inheritable | It can be passed on to programs that it starts |

So any user can run `ping`, and it can do nothing else that is special.

| Capability | Allows |
| --- | --- |
| `CAP_NET_BIND_SERVICE` | Ports below 1024 |
| `CAP_NET_ADMIN` | Change addresses, routes and firewalls |
| `CAP_NET_RAW` | Raw packets, `ping` and `tcpdump` |
| `CAP_DAC_OVERRIDE` | Ignore the mode bits of files for reading and writing. A file can be **executed** only if at least one `x` is set, for the owner, the group or others |
| `CAP_DAC_READ_SEARCH` | Read every file and enter every directory, but not write |
| `CAP_CHOWN`, `CAP_KILL`, `CAP_SYS_TIME` | Change owners, send signals to all, set the clock |
| `CAP_SYS_ADMIN` | Very much, for example mounting. Nearly the same as root |

`sudo setcap cap_net_bind_service=+ep /path/program` gives one, and `sudo setcap -r /path/program` removes it. An update of the package replaces the file, and the capability is gone. For a service, the systemd setting `AmbientCapabilities=` is better.

**A capability can be a hidden door.** We copied Python to `/usr/local/bin/view` and gave it one capability. The mode is a normal `0755`, there is no set-UID bit, and we ran it as a normal user:

```console
$ sudo setcap cap_dac_read_search=ep /usr/local/bin/view
$ /usr/local/bin/view -c "print(open('/etc/shadow').readline()[:12])"
root:*:20799
$ /usr/local/bin/view -c "open('/etc/shadow','a')" 2>&1 | tail -1
PermissionError: [Errno 13] Permission denied: '/etc/shadow'
```

It reads the file with the password hashes, and it cannot write to it. `ls -l` shows nothing unusual. In `=ep`, `p` means **permitted** (the program may have the right), and `e` **effective** (it is switched on from the start).

So a search for set-UID files is only half of a review. Search for capabilities too, and compare the list with what the packages brought:

```console
$ sudo getcap -r / 2>/dev/null
/usr/local/bin/view cap_dac_read_search=ep
/usr/bin/mtr-packet cap_net_raw=ep
/usr/bin/ping cap_net_raw=ep
...
```

`-r` goes through all directories. `ping` belongs to a package and is normal. For a file that nobody can explain, ask `dpkg -S /usr/local/bin/view`, and take the right away with `sudo setcap -r /usr/local/bin/view`.

**Root can be stopped too:** by a read-only filesystem, by SELinux or AppArmor, by missing capabilities in a container, or by the attribute "immutable":

```console
$ sudo chattr +i config.yml; sudo rm config.yml
rm: cannot remove 'config.yml': Operation not permitted
$ lsattr config.yml
----i----------------- config.yml
```

`chattr -i` removes it. In `lsattr`, `i` is immutable, `a` is "only append", and `e` is normal on ext4 (it tells how the blocks are stored). **"Permission denied" and "Operation not permitted"** are different messages: the first is about mode bits, and the second usually means that a special right is missing.

**A copy loses its capabilities.** They are stored in an **extended attribute**. That is a small note attached to a file, with a name and a value. Plain `cp` does not copy it. Use `sudo cp -a`, or run `setcap` again.

You can attach such notes yourself. The tools are in the package `attr`:

```bash
setfattr -n user.origin -v scanner photo.png
getfattr -d photo.png
```

The word before the dot says who the note is for:

| Beginning | Used for |
| --- | --- |
| `user.` | Your own notes, if you may write the file |
| `security.` | Capabilities (`security.capability`) and SELinux labels |
| `system.` | ACLs |
| `trusted.` | Only for root |

The flags of `chattr` (such as `i`, immutable) are **not** extended attributes. No copy tool takes them along. List them with `lsattr -R`, and set them again after a restore.

**Another way for ports below 1024.** One setting changes the border for the whole machine, for every user:

```text
net.ipv4.ip_unprivileged_port_start = 80
```

Put it into a file in `/etc/sysctl.d/` whose name ends in `.conf`, and load it with `sudo sysctl --system`. Then every user may open port 80 and all above. A capability is more exact, because it helps only one program.

**Why can everybody use `ping`?** In old systems, `ping` was a set-UID program. Today there are two gentler ways: the capability `cap_net_raw`, or the setting `net.ipv4.ping_group_range`. It names the groups that may send such packets without any special right. On our machine it is `0 2147483647`, so all groups.

### sudo

`sudo` lets you run one command as root, with your own password, and writes it into the log. This is better than a shared root password: you see who did what, and you can take the right away from one person.

```console
$ sudo -l
User student may run the following commands on lab:
    (ALL) NOPASSWD: ALL
```

`sudo -l` lists what you may do. Here: as any user (`ALL`), without a password (`NOPASSWD`), all commands. On Ubuntu, members of the group `sudo` have this right with a password. On Red Hat the group is `wheel`.

The rules are in `/etc/sudoers` and `/etc/sudoers.d/`. **Always edit with `visudo`.** It checks the syntax before it saves. A mistake in this file can lock everybody out of sudo.

```text
# /etc/sudoers.d/deploy: members of deploy may restart one service
%deploy ALL=(root) /usr/bin/systemctl restart app.service
```

**A rule can give more than you think.** If someone may run `vim`, `less`, `find` or `tar` as root, they can start a shell from inside it, for example with `:!bash` in vim. Then they have everything. Allow only commands that cannot start others, with full path and exact arguments.

Ubuntu 26.04 uses `sudo-rs`, a new version of sudo written in Rust. The normal rules are the same, and a few rare options are missing.

### Shared directories and special files

Three jobs that you will meet often:

**Create a directory with owner and mode in one step.** `install -d` is `mkdir`, `chown` and `chmod`
together:

```bash
sudo install -d -g dev -m 2770 /srv/team
sudo setfacl -d -m g:dev:rwx /srv/team
```

The first `2` is set-GID, so new files get the group `dev`. `setfacl -d` sets the **default** ACL:
new files in the directory start with this entry, whatever the umask of the person is.

**Find programs with special rights.** `find -perm -4000` finds files with the set-UID bit, and
`-2000` those with set-GID. The sign in front matters:

| You write | Finds |
| --- | --- |
| `-perm 4000` | Files with **exactly** this mode, and no `r`, `w`, `x` at all. This is nearly never what you want |
| `-perm -4000` | Files that have **all** these bits, and maybe others |
| `-perm /6000` | Files that have **any** of these bits: set-UID or set-GID |

```bash
sudo find / -xdev -perm -4000 -type f
```

**Let a service use a low port without root.** Ports below 1024 need a capability. In a
[systemd unit](/linux/07-systemd/), one line gives the service only this one:

```ini
[Service]
User=web
AmbientCapabilities=CAP_NET_BIND_SERVICE
```

### More about accounts

| File | Contains |
| --- | --- |
| `/etc/passwd` | Name, numbers, home, shell. Everybody can read it |
| `/etc/shadow` | Password hashes and dates. Normal users may not read it. On Debian and Ubuntu it belongs to `root:shadow` with mode 640, so programs with the group `shadow` can read it. On Red Hat it belongs to `root:root` with mode 000. The fields are explained in [Hardening](/linux/26-hardening/#3-accounts-and-passwords) |
| `/etc/group` | Groups and their extra members |
| `/etc/login.defs` | Default values, for example `UID_MIN 1000` and `HOME_MODE 0750` |
| `/etc/skel/` | Files that `useradd -m` copies into each new home |

```bash
sudo useradd -m -s /bin/bash mia                    # a person
sudo useradd -r -s /usr/sbin/nologin backup-app     # a service: low number, no login
sudo passwd mia                                     # set the password
sudo usermod -aG dev mia                            # add a group
sudo gpasswd -d mia dev                             # remove from a group
sudo userdel mia                                    # remove the account, keep the home
sudo userdel -r mia                                 # also remove the home
```

After `userdel`, files outside of the home stay, and show only the old number. The next person with this number owns
them. Find them with `sudo find / -xdev -nouser`.

A new group works only after a new login. For one shell, `newgrp dev` starts it at once.

**Two commands to create a user.** On Debian and Ubuntu they behave very differently:

| Command | What happens |
| --- | --- |
| `sudo adduser anna` | The friendly one. It creates the home directory, sets Bash and asks for a password |
| `sudo useradd anna` | The bare one. **No** home directory, and the shell is `/bin/sh` |

```console
$ sudo useradd q1
$ getent passwd q1
q1:x:1003:1003::/home/q1:/bin/sh
$ ls -d /home/q1
ls: cannot access '/home/q1': No such file or directory
```

In scripts, use `useradd -m -s /bin/bash anna`. On Red Hat, `useradd` does create the home directory.

**Change an account later:**

| Task | Command |
| --- | --- |
| Another login shell | `sudo usermod -s /bin/bash leo`, or for yourself `chsh -s /bin/zsh` |
| Move the home directory | `sudo usermod -d /data/home/tom -m tom`. Without `-m`, only the entry changes, and the files stay where they were |
| Another number | `sudo usermod -u 1500 tom`. The files in the home directory get the new owner. All others keep the old number: find them with `find / -xdev -uid 1004` and use `chown` |

The allowed shells are listed in `/etc/shells`, and `chsh` checks this list. For the last two, the user must not be logged in. `sudo pwck` looks for mistakes in `/etc/passwd` and `/etc/shadow`, for example a home directory or a shell that does not exist.

**Passwords in scripts.** Never write a password as plain text. Create the hash once and hand over only this:

```bash
openssl passwd -6                       # asks, and prints the hash
echo 'anna:$6$...' | sudo chpasswd -e   # -e: this is already a hash
sudo chage -d 0 anna                    # must choose a new one at the first login
```

**`newgrp web`** starts a new shell in which `web` is your main group. New files then belong to `web`. `exit` brings you back.

**Another main group.** `sudo usermod -g web leo` changes the **main** group (small `g`). In the home directory, files of the old main group get the new one. Files in other places keep the old number. Find them with `sudo find / -xdev -gid 1004`, and change them with `chgrp`.

**Another login name.** Someone marries, and `leo1` becomes `leo2`. The user must not be logged in. Three things always have the old name, and each needs its own command:

```console
$ sudo usermod -l leo2 leo1                 # 1. the login name: new name first
$ sudo usermod -d /home/leo2 -m leo2        # 2. the home directory
$ sudo groupmod -n leo2 leo1                # 3. the group with the same name
```

The number (UID) stays the same. So all files still belong to the same person.

**These places keep the old name, and you must change them yourself.** Otherwise the person can lose `sudo` or the login:

- Rules in `/etc/sudoers.d`.
- `AllowUsers` in the configuration of SSH.
- The crontab. Before the change: `sudo crontab -u leo1 -l > leo.cron`. After it: `sudo crontab -u leo2 leo.cron`.
- `/etc/subuid` and `/etc/subgid`, which rootless containers need.

Keep a second administrator logged in until you have tested it.

**`adduser` and `deluser` on Debian and Ubuntu:**

| Task | Friendly command (Debian, Ubuntu) | On every Linux |
| --- | --- | --- |
| Put mia into the group dev | `sudo adduser mia dev` | `sudo usermod -aG dev mia` |
| Take her out again | `sudo deluser mia dev` | `sudo gpasswd -d mia dev` |
| Delete the account | `sudo deluser mia` | `sudo userdel mia` |
| With the home directory | `sudo deluser --remove-home mia` | `sudo userdel -r mia` |

On Red Hat, `adduser` is only another name for `useradd`. It asks nothing.

**A restricted shell is not a wall.** With `sudo usermod -s /bin/rbash guest`, the user cannot use `cd`, cannot write a `/` in a command, and cannot change `PATH`. This looks safe. But in `vim`, `:!bash` opens a normal shell, and `ssh HOST bash` goes around it as well. If somebody may do only one thing, use `ForceCommand` or a chroot in the [SSH server](/linux/12-ssh/).

**Whose password is asked?** This is the main difference between the two:

| Command | Password of |
| --- | --- |
| `su - tom` | **Tom**. (If root types it, nobody is asked) |
| `sudo -u tom -i` | **You**. A rule for sudo must allow it |

**The defaults of `useradd`.** `useradd -D` shows them, for example the shell for new users. They are in `/etc/default/useradd`. The ranges of the numbers are in `/etc/login.defs`, together with `HOME_MODE`. This is 0750 on Ubuntu since 21.04, so others cannot enter a new home directory. On older systems, and after an upgrade from them, homes often still have 755.

**A group with its own administrator.** `sudo gpasswd -A eva web` makes Eva responsible for the group `web`. From then on, she adds and removes members without sudo: `gpasswd -a tom web` and `gpasswd -d tom web`.

**`userdel` refuses?** The user still has running processes. End them first. `userdel -f` deletes anyway, and then programs run on under a number without a name. A new user could get this number later.

### More about sudo

```text
# who    where=(as whom)      what
%dev     ALL=(root)           /usr/bin/systemctl restart app.service
mia      ALL=(postgres)       /usr/bin/psql
%ops     ALL=(ALL:ALL)        ALL
```

`%` is a group. The second line lets mia run `sudo -u postgres psql`.

- **`ALL=`** at the "where" place is the name of the machine. It is useful only if many servers share one file. With one file per server, write `ALL`.
- **`(ALL:ALL)`** is user and group: "as any user and with any group". This is the line that gives a person full rights.
- The rules are read from top to bottom, and **the last one that fits wins**.

| Command | Does |
| --- | --- |
| `sudo -u postgres psql` | Runs a command as another user |
| `sudo -i` | A login shell as root, with its own environment |
| `sudo -l` | Shows your own rights |
| `sudo -k` | Forgets that you entered the password |
| `sudoedit /etc/hosts` | Edits a copy as yourself, and then root puts it back |
| `sudo visudo -f /etc/sudoers.d/dev` | Edits a rule file and checks it |
| `sudo visudo -c` | Checks `/etc/sudoers` and all files that it includes, and changes nothing |

`sudo` does not use your `PATH`. It uses `secure_path` from `/etc/sudoers`. So a command that works for you can be
"not found" with sudo. Files in `/etc/sudoers.d/` with a dot in the name are ignored.

**A rule does nothing, and there is no error.** First check all files at once. We forgot a bracket:

```console
$ sudo visudo -c
/etc/sudoers.d/ops:1:20: expecting ')' but found '/'
webadmin ALL=(root /usr/bin/id
                   ^
visudo: invalid sudoers file
```

You see the file, line 1, character 20, and an arrow below the place. A good result is `parsed OK`. But then we named a correct file `ops.rules`, and `visudo -c` also said `parsed OK`, because it does not read files with a dot. So the second check is: does the user have the right? `sudo -l -U webadmin` lists the rules that count for this user. If yours is missing, look at the **file name**, and rename it to `ops`.

**`su` or `su -`?** `su tom` makes you Tom, but you keep your directory and most of your variables. `su - tom` is a real login: Tom's home directory, Tom's settings, Tom's `PATH`. Usually you want the minus sign.

**`sudo` throws your variables away.** This is on purpose. A variable such as `LD_PRELOAD` can load foreign code into a program, and with `sudo` this code would run as root. But sometimes you need one, for example the address of a proxy:

```bash
sudo --preserve-env=https_proxy apt update     # keep this one, this time
sudo https_proxy=http://proxy:3128 apt update  # or set it directly
```

To keep it always, write `Defaults env_keep += "https_proxy"` with `visudo`. Services do not get it from here either: they need `Environment=` in their unit.

The same happens to `EDITOR`. `sudo systemctl edit` does not know your favourite editor. Use `sudo EDITOR=nano systemctl edit NAME`. For all users on Ubuntu, `sudo update-alternatives --config editor` sets it. (`select-editor` sets it only for you, and only for programs that use `sensible-editor`, such as `crontab -e`.) If both are set, `systemctl` asks `EDITOR` before `VISUAL`; `visudo` and `crontab` ask `VISUAL` first.

**Names for lists.** If the rules become long, sudoers can give a name to a list:

```text
User_Alias  WEBTEAM = eva, tom
Cmnd_Alias  WEB = /usr/bin/systemctl reload nginx, /usr/bin/systemctl restart nginx
WEBTEAM ALL = WEB
```

**`NOEXEC:`** in front of a command stops it from starting other programs. This is meant against `less` and `vim`, where one can open a shell. It is only a help and no wall: the program itself can still read and write files as root.

**Which option belongs to whom?** In `sudo -u postgres psql -l`, the `-u postgres` belongs to `sudo`, and `-l` to `psql`. The rule is the same for all commands that start another one (`xargs`, `env`, `nice`, `timeout`, `nohup`, `ssh`): before the name of the inner command, everything belongs to the outer one. From the name on, all belongs to the inner one.

**Why does Ubuntu have a new sudo?** `sudo-rs` is written in a language (Rust) that rules out a whole class of memory errors. For a program that runs as root for everybody, this is a good idea. The classic one is still there as `sudo.ws`. If you need a function that the new one lacks, `sudo update-alternatives --config sudo` switches.

**`sudo -i` or `sudo -s`?** Both open a shell as root. `sudo -i` is like a login: you are in `/root`, with the settings of root. `sudo -s` stays in your current directory and does not read the login files.

**Why does it not ask every time?** After the password, sudo trusts you for some minutes: 15 on Ubuntu, 5 by default elsewhere. With `Defaults timestamp_timeout=0`, it asks every time. `sudo -k` forgets it at once.

**The other gatekeeper: polkit.** Type `systemctl restart cron` without `sudo`. On a normal terminal, you are asked for a password. This is not sudo. The service systemd already has the rights of root. It asks **polkit**: "May this user do this **one** action?" sudo runs a complete command as somebody else. polkit only says yes or no to one action of a service. In a script there is nobody to type a password, and you get:

```text
Failed to restart cron.service: Access denied as the requested operation requires interactive authentication.
```

(Other versions say `Interactive authentication required`.) In a script, use `sudo` with a fitting rule.

**A rule for polkit.** The group `ops` shall restart nginx without a password. This is a file in `/etc/polkit-1/rules.d/`, for example `50-ops.rules`:

```js
polkit.addRule(function(action, subject) {
  if (action.id == "org.freedesktop.systemd1.manage-units" &&
      action.lookup("unit") == "nginx.service" &&
      action.lookup("verb") == "restart" &&
      subject.isInGroup("ops")) {
    return polkit.Result.YES;
  }
});
```

In words: if somebody asks for the action "manage units", and it is about nginx, and the wish is "restart", and the person is in the group `ops`, say yes. `pkaction` lists the names of all actions. `pkexec COMMAND` (package `pkexec`, not on a normal server) runs one command as root and asks polkit, not sudo.

**Do not leave out the lines `unit` and `verb`.** Without them, the group may manage **all** units and also start new ones with `systemd-run --pty bash`. This is a root shell without a password. We tried both rules with `cron.service` and a user in `ops`:

| The user tries | With all four lines | Without `unit` and `verb` |
| --- | --- | --- |
| `systemctl restart cron` | Works | Works |
| `systemctl stop cron`, `systemctl restart ssh` | `Access denied` | Allowed as well |
| `systemd-run --wait --pipe id` | `Access denied` | `uid=0(root)` |

**Four things for daily work:**

- `sudo -n COMMAND` never asks. If a password is needed, it fails at once. This is right for scripts.
- sudo remembers your password **for each terminal**. So a second window asks again.
- A file in `/etc/sudoers.d` must belong to root and have the mode 0440. sudo ignores a file that others may write, because they could make themselves root with it.
- For many machines, there is also a name for hosts: `Host_Alias DBS = db01, db02`, and then `eva DBS=(ALL) ALL`.

**Why does sudo not find my program in `/opt/bin`?** Because of `secure_path`. sudo uses its own list of directories and not your `PATH`. Otherwise, somebody who can change your `PATH` could make root start a wrong program. Write the full path, `sudo /opt/bin/mytool`. Or add the directory to `Defaults secure_path=...` with `visudo`, but only if root alone may write there.

## Worked example

**Problem:** alice is in group `dev`, the file is `640 root:dev`, and she still
gets "Permission denied". (Read along here. The directory `releases` is not in the lab yet. In the break-fix scenario, you meet a similar machine, and you will look yourself.)

`namei -l` prints the owner and mode of every part of a path. Run as alice, it stops where the path breaks:

```console
$ sudo -u alice namei -l /srv/lab-app/releases/v2/app.conf
f: /srv/lab-app/releases/v2/app.conf
drwxr-xr-x root root /
drwxr-xr-x root root srv
drwxr-x--- root dev  lab-app
drwxr----- root dev  releases
                      v2 - Permission denied
```

Each line is one part of the path, from `/` down to the file. The columns are the same as in `ls -l`: type and permissions, owner, group, name. To reach the file, alice needs `x` on **every** directory line.

Run it with sudo to see the rest:

```console
$ sudo namei -l /srv/lab-app/releases/v2/app.conf
drwxr----- root dev  releases
drwxr-s--- root dev  v2
-rw-r----- root dev  app.conf
```

alice can see `releases` in the list, because she may read `lab-app`. But she cannot look **into** it, so `v2` fails. The fault is in the last line that was still printed: `releases` gives the group `r` but not `x`.
Fixing the file's own mode would not help. The smallest fix is
`sudo chmod g+x /srv/lab-app/releases`. Then test as her:

```bash
sudo -u alice cat /srv/lab-app/releases/v2/app.conf
```

## Demo lab

Files are in
[`labs/linux/03-permissions`](https://github.com/prasaisushant/learn/tree/main/labs/linux/03-permissions).

1. `sudo ./setup.sh`. Expected: `Users alice (in dev) and bob (not in dev) are ready`.
2. Compare the two users:

   ```console
   $ sudo -u alice cat /srv/lab-app/config.yml
   port=8080
   $ sudo -u bob cat /srv/lab-app/config.yml
   cat: /srv/lab-app/config.yml: Permission denied
   ```

3. Give bob access to the file only: `sudo setfacl -m u:bob:r /srv/lab-app/config.yml`.
   Expected: still denied, because he cannot enter the directory.
4. Add `sudo setfacl -m u:bob:x /srv/lab-app`. Expected: bob reads `port=8080`.
5. Make a shared directory and create a file as alice:

   ```console
   $ sudo install -d -o root -g dev -m 2775 /srv/lab-shared
   $ sudo -u alice touch /srv/lab-shared/x; ls -l /srv/lab-shared
   -rw-r--r-- 1 alice dev 0 Dec 22 06:04 x
   ```

   The group is `dev` because of set-GID. It is not group-writable, because of the umask.
6. `sudo ./teardown.sh`.

## Exercises

**Recall**

1. Write `rwxr-s---` in octal.
2. What does `x` mean on a directory?
3. What does the sticky bit change?

**Apply**

4. Give the modes of a new file and directory under umask `077`.
5. Create a directory where members of `dev` can all edit each other's new files.
6. List every set-UID program on the root filesystem.

**Troubleshoot**

7. You added alice to `dev`, but she still has no access. Name two causes.
8. An ACL gives bob read access, but he is refused. What do you look at?
9. Root gets "Operation not permitted" when deleting a file. What are the causes?

**Design**

10. A CI account must restart one service on a server. How do you allow only that?
11. A service must listen on port 443 without running as root. Compare two ways.
12. Ten teams share one server. When would you use groups, ACLs, or separate machines?

<details>
<summary>Solutions</summary>

1. 2750
2. You may enter it and reach names inside it.
3. Only the file's owner, the directory's owner, or root can delete or rename entries.
4. 600 and 700
5. `sudo install -d -g dev -m 2770 DIR`, then `sudo setfacl -d -m g:dev:rwx DIR`. The default ACL gives new files group write whatever the umask is.
6. `sudo find / -xdev -perm -4000 -type f`
7. Her session started before the change, or a parent directory lacks `x` for her. A forgotten `-a` in another `usermod` could also have removed the group.
8. `getfacl`, for `#effective` and the mask. Also check the directories in the path.
9. The immutable attribute (`lsattr`), a read-only mount, or a security module. A container may also lack the capability.
10. A sudoers rule with the exact command and unit, a key limited to that account, and no wildcard in the rule.
11. `AmbientCapabilities=CAP_NET_BIND_SERVICE` in the systemd unit, or socket activation, where systemd opens the port and passes it on. File capabilities also work but are lost when the binary is replaced.
12. Groups for stable teams, ACLs for a few exceptions, separate machines or containers when teams do not trust each other.

</details>

### More practice: read the output

1. `ls -l` shows `-rw-r-----+ 1 root dev`. What does the plus sign tell you, and what do you run?
2. `drwxrwxrwt` on `/tmp`: what is the `t`?

<details>
<summary>Solutions</summary>

1. There is an ACL. `getfacl FILE` shows it. The middle three letters are then the mask, not the rights of the group.
2. The sticky bit. Everybody can create files, but only the owner can delete an own file.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** alice says, "I can read `config.yml`, but
`releases/v2/app.conf` gives permission denied. I'm in the dev group."

Give her access with the smallest change. Do not use 777 or add new ACL entries.

<details>
<summary>Solution</summary>

1. `sudo namei -l /srv/lab-app/releases/v2/app.conf` shows `drwxr-----` on `releases`. Run `sudo chmod g+x /srv/lab-app/releases`.
2. It still fails. `sudo getfacl /srv/lab-app/releases/v2/app.conf` shows `mask::---` and `group::r-- #effective:---`. Run `sudo setfacl -m m::r /srv/lab-app/releases/v2/app.conf`.
3. Test with `sudo -u alice cat ...`. Expected: `version=2`.

`chmod g+r` on the file also works in step 2, because with an ACL the group bits are the mask.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Owner bits are `---` and other bits are `r--`. Can the owner read the file?
- Yes, through the other bits
+ No
! Only the first matching class counts, and that is the owner. The owner can still change the mode.

? Which user can delete a file with mode 600 that belongs to root?
- Only root
+ Anyone with write and execute on the directory, if there is no sticky bit
- Nobody
! Deleting is a change of the directory and not of the file.

? The umask is `022`. Which mode does a new directory get? Type three digits.
= 755
= 0755
! 777 without the bits in 022 is 755. A file would get 644.

? What does set-GID on a directory do?
- Everyone becomes a member of the group
+ New files inherit the group of the directory
- Files run with the rights of the group
! New subdirectories also inherit the set-GID bit.

? In `ls -l`, a mode ends with `+`. What does it mean?
- The file is compressed
- The file is executable
+ The file has an ACL
! Look at it with `getfacl`.

? Which user ID bypasses the mode bits? Type the number.
= 0
! User ID 0 is root, whatever the name of the account.

? What is dangerous about `usermod -G dev alice`?
- It deletes Alice's home directory
+ It removes Alice from all other extra groups
- It makes `dev` the primary group
! Use `usermod -aG` to add a group.

? A file is readable, but you get "Permission denied". Which command shows the mode of every directory on the path?
- `ls -R`
- `stat -f`
+ `namei -l`
- `find -perm`
! You need execute on every directory of the path.

? A program that is not root must listen on port 80. Type the name of the capability.
~ CAP_NET_BIND_SERVICE
~ NET_BIND_SERVICE
! It allows ports below 1024 without other root rights.

? What happens if you set the set-UID bit on a shell script?
- It runs as the owner of the file
+ Linux ignores the bit
- The script cannot be started
! The kernel ignores set-UID on scripts, because it cannot be made safe.
```

## Common mistakes

- **`chmod -R 755` on a tree.** It makes every data file executable. Use `chmod -R u=rwX,go=rX`, where `X` applies only to directories and files already executable.
- **Only checking the file.** Check the whole path.
- **"Groups add up with owner rights."** The kernel uses one class only.
- **Forgetting a new login** after changing groups.

## In production

- **Containers:** root inside a container is limited by dropped capabilities, but it is user ID 0 on the host unless user namespaces are on. Run as another user.
- **Kubernetes:** `runAsUser`, `runAsNonRoot` and `fsGroup` map directly to these ideas. `fsGroup` sets the group on volumes so the pod can write.
- **Cloud:** an instance role gives rights to every process on the machine, whatever its Linux user.

## Oral questions

1. *A user cannot read a file. Walk me through it.* Strong answer: identity, every directory, class choice, ACL mask, security module, then test as that user. ([Worked example](#worked-example))
2. *Why is set-UID risky?* Strong answer: runs with the owner's rights on input controlled by the caller, so any bug can give root. ([Special bits](#special-bits))
3. *What are capabilities for?* Strong answer: splitting root's power, with an example and the danger of `CAP_SYS_ADMIN`. ([Root and capabilities](#root-and-capabilities))
4. *Why can I delete a file that I can't read?* Strong answer: deletion changes the directory. ([Mode bits](#mode-bits-r-w-x))
5. *How do you give a team shared write access?* Strong answer: group, set-GID, default ACL or umask, and why not 777. ([Shared directories](#shared-directories-and-special-files))

## Cheat sheet

| Task | Command |
| --- | --- |
| Modes along a path | `namei -l PATH` |
| Test as another user | `sudo -u USER cat FILE` |
| Octal mode | `stat -c '%a %U:%G %n' FILE` |
| Read or set an ACL | `getfacl FILE`, `setfacl -m u:NAME:r FILE` |
| Remove all ACL entries | `setfacl -b FILE` |
| File capabilities | `getcap -r /usr/bin` |
| Special attributes | `lsattr FILE` |
| Current groups of a process | `grep Groups /proc/PID/status` |

4 = read, 2 = write, 1 = execute. 4000 = set-UID, 2000 = set-GID, 1000 = sticky.

## Primary sources

- [`path_resolution(7)`](https://man7.org/linux/man-pages/man7/path_resolution.7.html), [`credentials(7)`](https://man7.org/linux/man-pages/man7/credentials.7.html), [`capabilities(7)`](https://man7.org/linux/man-pages/man7/capabilities.7.html)
- [`acl(5)`](https://man7.org/linux/man-pages/man5/acl.5.html): the access check and the mask
- [`umask(2)`](https://man7.org/linux/man-pages/man2/umask.2.html), [`execve(2)`](https://man7.org/linux/man-pages/man2/execve.2.html)
- `man 5 sudoers`, `man 1 namei`, `man 1 chattr`

```next
You can read nine letters like a word, and you never need 777 again.
You look at beans once more: `apt` says that 214 packages can be updated. "Is that bad?" asks Mira. One of them has a hole that the whole world has known about for a year, and somebody has put a small sign on it: "do not touch".
/linux/04-packages/ | Packages on Ubuntu
```
