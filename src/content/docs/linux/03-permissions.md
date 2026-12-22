---
title: Users and permissions
description: How Linux decides who may read, change or run something, from mode bits to ACLs and capabilities.
sidebar:
  order: 3
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, sudo-rs 0.2.13.*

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

### Accounts

```console
$ grep -E '^(root|student|sshd)' /etc/passwd
root:x:0:0:root:/root:/bin/bash
sshd:x:986:65534:sshd user:/run/sshd:/usr/sbin/nologin
student:x:1000:1000::/home/student:/bin/bash
```

The fields are name, password placeholder, user ID, main group ID, comment, home
and shell. Password hashes are in `/etc/shadow`, readable only by root. A `!` or
`*` there means that no password works. The kernel uses only the numbers: any
account with user ID 0 is root.

| Task | Command |
| --- | --- |
| Show IDs and groups | `id alice` |
| Create a user with a home | `useradd -m -s /bin/bash alice` |
| Add to a group, keeping others | `usermod -aG dev alice` |
| Lock a password | `passwd -l alice` |

Without `-a`, `usermod -G` replaces every extra group. Group membership is read
at login, so a running session does not see a new group.

### Mode bits

| Bit | On a file | On a directory |
| --- | --- | --- |
| `r` (4) | Read the content | List the names |
| `w` (2) | Change the content | Add, rename and delete names, with `x` |
| `x` (1) | Run it | Enter it and reach what is inside |

`rwxr-x---` is 7, 5, 0. A directory with `r` but no `x` shows names but refuses
access to them. A directory with `x` but no `r` lets you open a name you already
know.

Deleting a file depends on the directory. You can delete a file that you cannot
read, if you can write to its directory.

### Special bits

| Bit | Octal | Effect |
| --- | --- | --- |
| set-UID | 4000 | A program runs with the file owner's user ID |
| set-GID | 2000 | A program runs with the file's group. In a directory, new files inherit its group |
| sticky | 1000 | In a directory, only the owner of a file, the owner of the directory, or root may delete it |

```console
$ ls -l /usr/bin/passwd
-rwsr-xr-x 1 root root 93640 Dec  4 14:47 /usr/bin/passwd
$ stat -c '%a %n' /tmp
1777 /tmp
```

`passwd` needs root rights to change `/etc/shadow`. Every set-UID program is a
possible path to root, so keep the list short. Linux ignores set-UID on scripts.

### umask

Programs ask for a mode, normally 666 for files and 777 for directories. The
umask removes bits from it.

```console
$ umask 027
$ touch f1; mkdir d1; stat -c '%a %n' f1 d1
640 f1
750 d1
```

It clears bits and does not subtract: `666` with umask `027` gives `640`.
New files never get `x` from `touch`, because it was not requested.

### Access control lists

An ACL gives access to extra users or groups. A `+` after the mode shows that one
exists.

```console
$ sudo setfacl -m u:bob:r config.yml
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

The mask limits every named user, every named group and the owning group. When an
ACL exists, the group bits that `ls -l` shows are the **mask**, so `chmod 600`
switched off everybody's ACL entry. Look for `#effective`.

### Root and capabilities

Root's power is split into capabilities. A program can hold one without the rest:

```console
$ getcap /usr/bin/ping
/usr/bin/ping cap_net_raw=ep
```

`ping` may open raw sockets and nothing more. Useful names are
`CAP_NET_BIND_SERVICE` (ports below 1024), `CAP_NET_ADMIN` (network
configuration), `CAP_DAC_OVERRIDE` (ignore mode bits) and `CAP_SYS_ADMIN` (very
broad, close to root).

Root can still be stopped by a read-only mount, a security module, or the
immutable attribute:

```console
$ sudo chattr +i config.yml; sudo rm config.yml
rm: cannot remove 'config.yml': Operation not permitted
```

`lsattr` shows it and `chattr -i` clears it.

### sudo

Ubuntu 26.04 uses `sudo-rs`, a Rust version of sudo. `sudo -l` lists what you may
run. Always edit rules with `visudo`, which checks the syntax before saving.

```text
# /etc/sudoers.d/deploy: members of deploy may restart one service
%deploy ALL=(root) /usr/bin/systemctl restart app.service
```

A rule for an editor, a shell or a program that can start one gives full root.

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
`-2000` those with set-GID:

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

### More about accounts

| File | Contains |
| --- | --- |
| `/etc/passwd` | Name, numbers, home, shell. Everybody can read it |
| `/etc/shadow` | Password hashes and dates. Only root. The fields are explained in [Hardening](/linux/26-hardening/#3-accounts-and-passwords) |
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

### More about sudo

```text
# who    where=(as whom)      what
%dev     ALL=(root)           /usr/bin/systemctl restart app.service
mia      ALL=(postgres)       /usr/bin/psql
%ops     ALL=(ALL:ALL)        ALL
```

`%` is a group. The second line lets mia run `sudo -u postgres psql`.

| Command | Does |
| --- | --- |
| `sudo -u postgres psql` | Runs a command as another user |
| `sudo -i` | A login shell as root, with its own environment |
| `sudo -l` | Shows your own rights |
| `sudo -k` | Forgets that you entered the password |
| `sudoedit /etc/hosts` | Edits a copy as yourself, and then root puts it back |
| `sudo visudo -f /etc/sudoers.d/dev` | Edits a rule file and checks it |

`sudo` does not use your `PATH`. It uses `secure_path` from `/etc/sudoers`. So a command that works for you can be
"not found" with sudo. Files in `/etc/sudoers.d/` with a dot in the name are ignored.

## Worked example

**Problem:** alice is in group `dev`, the file is `640 root:dev`, and she still
gets "Permission denied".

`namei -l` prints the owner and mode of every part of a path. Run as alice, or
any user with the same access, it stops where the path breaks:

```console
$ namei -l /srv/lab-app/releases/v2/app.conf
f: /srv/lab-app/releases/v2/app.conf
drwxr-xr-x root root /
drwxr-xr-x root root srv
drwxr-x--- root dev  lab-app
                      releases - Permission denied
```

Run it with sudo to see the rest:

```console
$ sudo namei -l /srv/lab-app/releases/v2/app.conf
drwxr----- root dev  releases
drwxr-s--- root dev  v2
-rw------- root dev  app.conf
```

`releases` gives the group `r` but not `x`, so she cannot pass through it.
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

1. *A user cannot read a file. Walk me through it.* Strong answer: identity, every directory, class choice, ACL mask, security module, then test as that user.
2. *Why is set-UID risky?* Strong answer: runs with the owner's rights on input controlled by the caller, so any bug can give root.
3. *What are capabilities for?* Strong answer: splitting root's power, with an example and the danger of `CAP_SYS_ADMIN`.
4. *Why can I delete a file that I can't read?* Strong answer: deletion changes the directory.
5. *How do you give a team shared write access?* Strong answer: group, set-GID, default ACL or umask, and why not 777.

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
