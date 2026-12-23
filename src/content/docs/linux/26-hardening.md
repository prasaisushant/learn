---
title: Hardening and audit
description: Make a server harder to attack, control passwords and logins with PAM, record who did what, and find the ways to become root.
sidebar:
  label: Hardening and audit
  order: 14.5
---

*Tested on Ubuntu 26.04.1 LTS with sudo-rs, OpenSSH 10 and auditd.*

## Why this matters

A test server had a user `test` with the password `test123`, for one afternoon. Nobody removed it. Six
months later it was found by a program that tries passwords all day. From there, a wrong file permission
gave root rights. Nobody could say what the attacker had read, because nothing had been recorded.

Each part was small. Hardening means closing these small doors, and having a record when one was open.

## Objectives

After this page you can:

- list the doors of a server: ports, accounts, root programs, updates
- explain what PAM does and lock an account after wrong passwords
- find the usual ways from a normal user to root
- record changes to important files, with the name of the person
- detect changed files with checksums
- plan the first hour after a break-in

## Prerequisites

- [Users and permissions](/linux/03-permissions/)
- [systemd](/linux/07-systemd/), [SSH](/linux/12-ssh/), [Firewalls](/linux/13-firewalls/) and [AppArmor and SELinux](/linux/14-mandatory-access/)

## Mental model

An attacker needs several steps. Each layer should stop or at least show one of them.

```mermaid
flowchart LR
  A[Attacker] -->|open port| B[Service]
  B -->|bug or password| C[Normal user]
  C -->|wrong permission| D[Root]
  D --> E[Data, other servers]
  F[Fewer services, firewall] -.-> A
  G[Updates, keys, PAM] -.-> B
  H[Permissions, sudo, AppArmor] -.-> C
  I[Audit, logs on another server] -.-> D
```

Ask two questions for each layer: **what does it stop?** And: **if it fails, do I see it?**

## In depth

### Security in plain words

Think of a house. You lock the door, but you also close the windows, you do not leave the jewels on the table, and you tell the neighbour to look after it. No single measure is perfect. Together they make a burglary long, loud and not worth it. This is **defence in depth**.

Two more ideas return in every section:

- **Least privilege:** give each person and program only what they need for their work. A cleaner needs no key for the safe.
- **Assume that one layer fails.** Then ask what stops the attacker next, and how you would notice it.

Start with the question "what do I have, and who wants it?" A test machine without data needs less than a database with customers.


### 1. Fewer doors

A service that does not run cannot be attacked. Look at what listens:

```console
$ sudo ss -tulpn
udp UNCONN 0  0      0.0.0.0:111    0.0.0.0:* users:(("rpcbind",pid=4054,fd=5),("systemd",pid=1,fd=142))
udp UNCONN 0  0    127.0.0.1:323    0.0.0.0:* users:(("chronyd",pid=1161,fd=4))
udp UNCONN 0  0      0.0.0.0:51792  0.0.0.0:* users:(("rpc.mountd",pid=5269,fd=4))
```

The columns are explained on the [Networking page](/linux/11-networking/#listening-sockets-ss). Here, the address and the program matter:

1. `127.0.0.1` can be reached only from the machine itself. This is fine.
2. `0.0.0.0` (or `[::]`) can be reached from everywhere, unless a firewall blocks it.
3. For each of these lines ask: who needs it? Here, `rpcbind` and `rpc.mountd` came with an NFS server that was installed for a test.

Remove what nobody needs:

```bash
sudo systemctl disable --now nfs-server rpcbind.socket rpcbind.service
sudo apt purge nfs-kernel-server
```

Purge is better than disable, because a package that is not there needs no updates.

### 2. Updates

Most successful attacks use bugs that were repaired long ago. Ubuntu installs security updates every day with
`unattended-upgrades`. Check that it works, and that somebody restarts the machine:

```bash
systemctl status unattended-upgrades
sudo less /var/log/unattended-upgrades/unattended-upgrades.log
cat /var/run/reboot-required
```

For machines that must not restart often, **Livepatch** (part of Ubuntu Pro) and `kpatch` on Red Hat repair some holes in the running kernel. They move the restart to a better day, but they do not replace it.

The last file exists only when a restart is needed. An updated library also helps only after the programs
that use it have been restarted. `sudo needrestart` shows them.

### 3. Accounts and passwords

Each line in `/etc/shadow` has nine fields, separated by `:`:

```text
mia:$y$j9T$...:20809:0:90:7:::
```

| Field | Here | Meaning |
| --- | --- | --- |
| 1 | `mia` | Name |
| 2 | `$y$...` | Hash of the password. `$y$` is yescrypt, the default. `!` or `*` means that no password works |
| 3 | `20809` | Day of the last change, counted from 1970-01-01 |
| 4 | `0` | Days before it may be changed again |
| 5 | `90` | Days until it must be changed |
| 6 | `7` | Days of warning before that |
| 7, 8 | empty | Days until the account is locked after that, and the day on which the account ends |

Normally you do not edit these files by hand. If a line is broken and you must, use `sudo vipw` for
`/etc/passwd` and `sudo vipw -s` for `/etc/shadow`. They lock the file, so that no other program changes it at the
same time. For the dates, `chage` does it:

```console
$ sudo chage -M 90 -W 7 mia
$ sudo chage -l mia
Last password change					: Dec 22, 2026
Password expires					: Mar 22, 2027
...
$ sudo passwd -S mia
mia L 2026-12-22 0 90 7 -1
```

`L` means locked, `P` a usable password, and `NP` no password. For somebody who stays until a certain day, use
`sudo chage -E 2027-06-30 mia`.

**A locked password does not lock an SSH key.** To really stop an account, use both:

```bash
sudo usermod --lock --expiredate 1 mia
sudo loginctl terminate-user mia
```

An expired account cannot log in at all, also not with a key. The second command ends the open sessions.

Regular forced password changes are no longer recommended by NIST and others, because people then choose
`Summer26!` after `Spring26!`. Better: long passwords, a second factor, and a change after an incident. Some
rules in companies still ask for it. Then use `chage`.

**Many servers, one list of people.** With 100 servers, nobody wants to create each user 100 times, and nobody finds all accounts of a person who leaves. Companies keep users in a central directory (**LDAP**, Active Directory). On each server, **SSSD** asks this directory, and `getent passwd NAME` finds the user although no line is in `/etc/passwd`. If such a user cannot log in, look at `systemctl status sssd` and at the clock, because Kerberos refuses a difference of more than 5 minutes. *(An overview. Not tested here.)*

### 4. PAM: who asks for the password?

`sshd`, `sudo` and `su` do not check passwords themselves. They ask **PAM**, a set of small modules. Each
program has a file in `/etc/pam.d/`, and most of them include the common ones:

```console
$ grep -vE '^#|^$' /etc/pam.d/common-auth
auth	[success=1 default=ignore]	pam_unix.so nullok
auth	requisite			pam_deny.so
auth	required			pam_permit.so
auth	optional			pam_cap.so
```

Each line has three parts: the **kind** of question, **how much** the answer counts, and the **module** with its options. `nullok` allows an empty password. Do not worry: an empty password still does not work over SSH.

Read it from top to bottom:

1. `pam_unix.so` compares the password with `/etc/shadow`. `success=1` means: if it is right, **skip one line**.
2. If it was wrong, we reach `pam_deny.so`. It always says no, and `requisite` stops here.
3. If it was right, we jumped to `pam_permit.so`, which says yes.

| First word | It decides |
| --- | --- |
| `auth` | Is this really the person? |
| `account` | May this account log in now? (expired, wrong time) |
| `password` | Is the new password good enough, and where is it stored? |
| `session` | What to do at login and logout (limits, home directory, log) |

| Second word | Meaning |
| --- | --- |
| `required` | Must succeed. The others still run, and the attacker does not see which one failed |
| `requisite` | Must succeed. Stops at once |
| `sufficient` | If it succeeds and nothing failed before, this is enough |
| `optional` | The result is ignored in most cases |

:::caution
A mistake in PAM can lock everybody out, also `sudo`. Keep a second root shell open, and test with a new
login before you close it.
:::

**Better passwords.** `sudo apt install libpam-pwquality` adds this line to `common-password` by itself:

```text
password	requisite			pam_pwquality.so retry=3
```

The rules are in `/etc/security/pwquality.conf`. Set `minlen = 14`. Length helps more than special characters.

**Lock after wrong passwords.** `pam_faillock` is installed, but not active. On Ubuntu, you do not edit
the `common-*` files. You describe the module in two files, and `pam-auth-update` builds the rest:

```text
# /usr/share/pam-configs/faillock
Name: Lock an account after failed logins
Default: no
Priority: 1000
Auth-Type: Primary
Auth-Initial:
	required pam_faillock.so preauth
Auth:
	required pam_faillock.so preauth
```

```text
# /usr/share/pam-configs/faillock_notify
Name: Count failed logins
Default: no
Priority: 0
Auth-Type: Primary
Auth:
	[default=die] pam_faillock.so authfail
	sufficient pam_faillock.so authsucc
Account-Type: Primary
Account:
	required pam_faillock.so
```

The lines below `Auth:` start with a tab. Now switch it on and look at the result:

```console
$ sudo pam-auth-update --enable faillock faillock_notify
$ grep -vE '^#|^$' /etc/pam.d/common-auth
auth	required pam_faillock.so preauth
auth	[success=3 default=ignore]	pam_unix.so nullok try_first_pass
auth	[default=die] pam_faillock.so authfail
auth	sufficient pam_faillock.so authsucc
auth	requisite			pam_deny.so
auth	required			pam_permit.so
auth	optional			pam_cap.so
```

We tried a wrong password three times, and then the right one:

```text
The account is locked due to 3 failed logins.
(10 minutes left to unlock)
```

```console
$ sudo faillock --user lab-t
lab-t:
When                Type  Source                                           Valid
2026-12-22 14:38:07 TTY   /dev/pts/0                                           V
2026-12-22 14:38:12 TTY   /dev/pts/0                                           V
2026-12-22 14:38:16 TTY   /dev/pts/0                                           V
$ sudo faillock --user lab-t --reset
```

`deny` and `unlock_time` are in `/etc/security/faillock.conf`. Do not lock forever. Otherwise, anybody who
knows a user name can lock that person out. To undo everything: `sudo pam-auth-update --disable faillock
faillock_notify`.

### 5. SSH

Ask the server for its real settings, because several files can change them:

```console
$ sudo sshd -T | grep -iE '^(permitrootlogin|passwordauthentication|x11forwarding|maxauthtries)'
maxauthtries 6
permitrootlogin prohibit-password
passwordauthentication no
x11forwarding yes
```

A good set for `/etc/ssh/sshd_config.d/00-hardening.conf`:

```text
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
X11Forwarding no
MaxAuthTries 3
AllowGroups ssh-users
```

Before you activate `AllowGroups`, put yourself into this group. Then `sudo sshd -t`, reload, and test with a
**second** connection. The reasons are on the [SSH page](/linux/12-ssh/).

What each line prevents:

| Setting | Reason |
| --- | --- |
| `PermitRootLogin no` | Everybody logs in with an own name, so the log shows who it was |
| `PasswordAuthentication no`, `KbdInteractiveAuthentication no` | No password can be guessed. Both are needed, because the second one is another way to ask for a password |
| `X11Forwarding no` | A server needs no windows |
| `MaxAuthTries 3` | Fewer attempts for each connection |
| `AllowGroups ssh-users` | A new account cannot log in until somebody decides it |

`fail2ban` reads the log and blocks addresses with many failures. With password logins turned off, it mainly keeps
the log short:

```console
$ sudo fail2ban-client status sshd
Status for the jail: sshd
|- Filter
|  |- Currently failed:	0
|  |- Total failed:	0
|  `- Journal matches:	_SYSTEMD_UNIT=ssh.service + _COMM=sshd
`- Actions
   |- Currently banned:	0
```

A **jail** is one rule for one service. `Currently failed` are addresses with some failures that are still counted, `Total failed` all since the start, and `Currently banned` the addresses that are blocked now. `sudo fail2ban-client set sshd unbanip ADDRESS` lets one in again, for example your own.

### 6. From user to root: the usual ways

An attacker with a normal account looks for these first. So look for them yourself:

| Way to root | How to find it |
| --- | --- |
| A second account with the number 0 | `awk -F: '$3 == 0' /etc/passwd` |
| A `sudo` rule that is too wide | `sudo grep -rvE '^#\|^$' /etc/sudoers.d/` and `sudo -l -U NAME` |
| Unknown set-UID programs | `sudo find / -xdev -perm -4000 -type f` |
| Files that everybody can change | `sudo find / -xdev -type f -perm -0002` |
| Programs with capabilities | `sudo getcap -r / 2>/dev/null` |
| Membership in powerful groups | `getent group sudo docker lxd disk` |
| Passwords in files and in the history | `sudo grep -rIl 'password' /etc /opt` |

Why are these dangerous?

- **`sudo` for an editor:** in vim, `:!bash` starts a shell. This shell is root. The same is true for `less`, `find`, `tar`, `python3` and many others. [GTFOBins](https://gtfobins.github.io/) lists them.
- **A script that root runs and everybody can change:** add one line, wait for cron, and it runs as root. The **directory** must not be writable either, because a file in it can then be replaced.
- **The group `docker`:** a container can mount `/` of the host. So membership is the same as root.
- **A set-UID program that belongs to no package:** `dpkg -S /path` shows the package. "no path found" is a reason to look closer.

A safe `sudo` rule names the full path of the command **and its arguments**. It has no `*`, and the program must not
offer a shell:

```text
%deploy ALL=(root) /usr/bin/systemctl restart app.service
```

### 7. The kernel and mounts

Ubuntu already has good defaults. Check them instead of copying long lists from the internet:

```console
$ sudo sysctl kernel.kptr_restrict kernel.dmesg_restrict kernel.yama.ptrace_scope kernel.randomize_va_space
kernel.kptr_restrict = 1
kernel.dmesg_restrict = 1
kernel.yama.ptrace_scope = 1
kernel.randomize_va_space = 2
```

| Setting | What it does |
| --- | --- |
| `kernel.randomize_va_space` | Puts memory areas at random addresses, so that exploits must guess |
| `kernel.yama.ptrace_scope` | A process can only trace its own children |
| `kernel.dmesg_restrict`, `kptr_restrict` | Hide kernel details from normal users |
| `fs.protected_symlinks`, `protected_hardlinks` | Stop tricks with links in `/tmp` |
| `net.ipv4.conf.all.accept_redirects` | Was 1 in our test. Set it to 0 on a server |

Mount options help for places where everybody can write. `nosuid` ignores set-UID, `nodev` ignores device files,
and `noexec` does not start programs from there. `findmnt /tmp /dev/shm` shows that Ubuntu uses `nosuid,nodev`.
`noexec` on `/tmp` breaks some installers.

A web service does not need your whole system. The [systemd page](/linux/07-systemd/) shows `ProtectSystem=`,
`NoNewPrivileges=` and others. `systemd-analyze security ssh.service` gives a number for each service. SSH
has 9.6 "UNSAFE", and that is normal, because it must start shells for all users. Use the number to
improve your **own** services.

### 8. Record what happens

`sudo` writes a line for each command:

```console
$ sudo journalctl -t sudo -n 1 -o cat
student :  PWD=/home/student ; USER=root ; COMMAND=/usr/bin/journalctl -t sudo -n 1 -o cat
```

But after `sudo bash`, it records nothing more. The kernel itself can record more, with **auditd**
(`sudo apt install auditd`). A rule file:

```text
# /etc/audit/rules.d/50-accounts.rules
-a always,exit -F arch=b64 -F path=/etc/passwd -F perm=wa -F key=accounts
-a always,exit -F arch=b64 -F dir=/etc/sudoers.d -F perm=wa -F key=sudo-rules
```

1. `-a always,exit`: write a record at the end of each matching system call.
2. `-F arch=b64`: 64-bit system calls.
3. `path` is one file, and `dir` a directory with everything in it.
4. `perm=wa`: only when it is **w**ritten, or its **a**ttributes are changed.
5. `key`: a word of your choice, for the search.

Many guides show the short form `-w /etc/passwd -p wa -k accounts`. It works, but `auditctl` now warns
"Old style watch rules are slower".

Load the rules, change something, and search:

```console
$ sudo augenrules --load
$ sudo auditctl -l
$ sudo useradd audit-test
$ sudo ausearch -k accounts -i
type=SYSCALL ... : arch=x86_64 syscall=rename success=yes ... auid=student uid=root ... comm=useradd exe=/usr/sbin/useradd
```

One event has several lines with the same number. This is a complete one, a little shortened:

```console
$ sudo ausearch --input-logs -k accounts -i
type=PROCTITLE msg=audit(12/23/26 03:00:11.900:2894) : proctitle=useradd audx
type=PATH msg=audit(12/23/26 03:00:11.900:2894) : item=4 name=/etc/passwd inode=52472 mode=file,644 ouid=root nametype=CREATE
type=PATH msg=audit(12/23/26 03:00:11.900:2894) : item=2 name=/etc/passwd+ inode=52472 mode=file,644 ouid=root nametype=DELETE
type=CWD msg=audit(12/23/26 03:00:11.900:2894) : cwd=/home/student
type=SYSCALL msg=audit(12/23/26 03:00:11.900:2894) : arch=x86_64 syscall=rename success=yes exit=0 ppid=11072 pid=11074 auid=student uid=root euid=root tty=(none) ses=57 comm=useradd exe=/usr/sbin/useradd key=accounts
```

| Line or field | Meaning |
| --- | --- |
| `2894` | The number of the event. Lines with the same number belong together |
| `PROCTITLE` | The complete command line |
| `PATH` | A file that was touched. `nametype` says how: `NORMAL`, `CREATE`, `DELETE`, or `PARENT` for its directory |
| `CWD` | The directory in which the program ran |
| `SYSCALL` | Which function of the kernel, and whether it worked |
| `ppid`, `pid` | The process and its parent |
| **`auid`** | Who **logged in** |
| `uid`, `euid` | As whom it ran |
| `ses` | The number of the login session. Search for all events of it with `ausearch --session 57` |
| `comm`, `exe` | The program, short and with its path |
| `key` | Your word from the rule |

Here you can also see how `useradd` works: it writes a new file `/etc/passwd+` and renames it to `/etc/passwd`. This is the [safe way to replace a file](/linux/02-files/#replace-a-file-safely).

`sudo aureport --input-logs --summary` counts everything: logins, failed logins, changes to accounts, AVCs. It is a good weekly look.

**`auid` is the important field.** It is the user who **logged in**, and it does not change with `sudo` or `su`.
So `uid=root auid=student` means: student did this as root. `-i` translates numbers into names. In a script or
a cron job, add `--input-logs`, because `ausearch` otherwise reads from standard input.

Be careful with rules for very frequent calls. They make the system slower and hide what matters.

**Send logs to another machine.** An attacker with root can delete all local logs. The
[logs page](/linux/08-logs/) shows how.

### 9. Has a file changed?

For files of packages, the package knows the checksum:

```bash
sudo dpkg --verify
```

No output is good. A `5` in the result means that the content is different. For configuration files (marked
with `c`), this is normal.

For everything else, **AIDE** (`sudo apt install aide`) stores a database of checksums and compares it later:

```bash
sudo aideinit                                            # build the database, takes minutes
sudo aide --check --config=/etc/aide/aide.conf           # compare
```

In our test, it reported a new file as `f++++++++++++++++` under "Added entries", and a changed one under "Changed
entries". Two things decide if this is useful: the database must be stored **outside** the server, and
somebody must update it after each planned change. Otherwise, everyone ignores the report after a week.

### 10. Standards

The **CIS Benchmark** for Ubuntu is a list of several hundred checks, each with a reason. Level 1 is meant to
break nothing, and level 2 is stricter. `sudo apt install lynis` and `sudo lynis audit system` give a quick free
report. *(Not tested here.)*

Do not apply all of it blindly. For each point, decide: apply it, or write down why not. Put the result into
Ansible or an image, so that the next server has it from the start.

### 11. When it has already happened

1. **Do not switch it off, and do not clean up.** Memory and open connections are evidence.
2. **Isolate it:** block the network with the firewall in front of it, or with the security group.
3. **Tell the others**, as your company plans it. There are legal deadlines for personal data.
4. **Copy evidence:** a snapshot of the disk. Then `ss -tanp`, `ps auxf`, `ls -l /proc/*/exe`, and the logs from the other machine. Do not trust the tools on the server.
5. **Look for ways back in:** new accounts, `authorized_keys`, cron, timers, systemd units, set-UID files.
6. **Change every secret** that was on the machine: keys, tokens, passwords of databases.
7. **Build a new server.** You can never be sure that a machine with a foreign root is clean.
8. Find the first door, and close it everywhere.

## Worked example

**Problem:** you take over a server that nobody knows any more. What do you check in the first 30 minutes?

1. **Doors:** `sudo ss -tulpn`. A database listens on `0.0.0.0:5432`. Does anybody need it from outside? The application runs on the same machine, so no. It gets `127.0.0.1`.
2. **People:** `awk -F: '$3 == 0 || $3 >= 1000' /etc/passwd` lists root accounts and humans. Two of them have left the company. We lock and expire both.
3. **Keys:** `sudo find / -xdev -name authorized_keys` finds one for a service account. Nobody knows the key. It is removed after we have asked, and we keep a copy.
4. **Root rights:** `sudo -l -U deploy` shows `NOPASSWD: ALL`. We replace it with the two commands that the job needs.
5. **Strange programs:** the set-UID and world-writable searches from above. Nothing unknown.
6. **Updates:** `apt list --upgradable` shows 140 packages. Unattended upgrades were off. We plan a restart for the evening.
7. **Record:** install auditd, send logs away. From now on, we know who changes what.
8. **Write it down:** what we found, what we changed, and what is still open.

The order matters: first what can be reached from outside, then accounts, then everything on the inside.

## Demo lab

You need `sudo apt install auditd`. Use a virtual machine for this lab. Files are in
[`labs/linux/26-hardening`](https://github.com/prasaisushant/learn/tree/main/labs/linux/26-hardening).

1. `sudo ./setup.sh`. Expected: `Ready: user lab-mia, and audit rules lab-accounts and lab-sudo`.
2. `sudo auditctl -l`. Expected: two rules with these keys. The kernel shows a long list of system calls in them.
3. `sudo chage -l lab-mia`. Expected: `Password expires : never`.
4. `sudo chage -M 90 -W 7 lab-mia`, then `sudo passwd -S lab-mia`. Expected: `L`, and the numbers `0 90 7 -1`.
5. `sudo ausearch -k lab-accounts -i | grep -E 'comm=|auid='`. Create a user with `sudo useradd lab-x` and search again. Expected: `comm=useradd` with your own name as `auid`. Remove it with `sudo userdel lab-x`.
6. `sudo sshd -T | grep -i permitrootlogin`. What does your server allow?
7. Leave it running for the break-fix scenario. At the end, run `sudo ./teardown.sh`.

## Exercises

**Recall**

1. What is the difference between `required` and `requisite` in PAM?
2. What does `auid` show in an audit record?
3. Why is membership in the group `docker` the same as root?

**Apply**

4. Let the account `temp1` end on 31 March 2027.
5. Write an audit rule that records changes to `/etc/ssh/sshd_config`.
6. Find all programs with the set-UID bit that belong to no package.

**Troubleshoot**

7. You locked a user with `passwd -l`, but the person still logs in. Why?
8. After three wrong passwords, a user is locked. The help desk needs it solved now. Which command?
9. `ausearch -k accounts` finds nothing in a cron job, but works by hand. Why?

**Design**

10. A support team must restart one service and read its logs. Write the rights.
11. You have one day to harden 50 equal web servers. What do you do first, and how do you keep it that way?
12. Which events of a server would you send to a central system, and on which would you wake somebody at night?

<details>
<summary>Solutions</summary>

1. Both must succeed. After a failed `requisite`, PAM stops at once. After a failed `required`, the other lines still run.
2. The user who logged in, also after `sudo` or `su`.
3. A member can start a container that mounts the whole disk of the host, and can change any file there as root.
4. `sudo chage -E 2027-03-31 temp1`
5. `-a always,exit -F arch=b64 -F path=/etc/ssh/sshd_config -F perm=wa -F key=sshd` in `/etc/audit/rules.d/`, then `sudo augenrules --load`.
6. `sudo find / -xdev -perm -4000 -type f -exec dpkg -S {} \;` prints "no path found" for them.
7. They use an SSH key. Expire the account: `sudo usermod --expiredate 1 NAME`.
8. `sudo faillock --user NAME --reset`. Also ask if it really was this person.
9. Without a terminal, `ausearch` reads from standard input. Add `--input-logs`.
10. A `sudo` rule for `/usr/bin/systemctl restart app.service` for a group. For the logs, the group `systemd-journal` is enough, or a second rule with the complete command. No `*`, and no editor.
11. First what can be reached from outside: ports, SSH without passwords, updates. Put it into Ansible or a new image, not by hand. Run the same playbook regularly, and report differences.
12. Send: logins, sudo, audit records, changes of accounts, firewall. Wake somebody for: a new account with number 0, a login of root, a changed system program, and when a server **stops sending logs**.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "Our audit says that there are four ways for a normal user to become root on this
server. They did not say which." Find all four, explain why each one works, and close them.

<details>
<summary>Solution</summary>

1. **A second root:** `awk -F: '$3 == 0' /etc/passwd` shows `lab-support` with the number 0. The kernel looks only at the number. Remove the line with `sudo vipw`, and the one in `/etc/shadow` with `sudo vipw -s`. Do not use `userdel -r`, because its home is `/root`.
2. **A wide sudo rule:** `sudo cat /etc/sudoers.d/lab-tools` allows vim to `lab-mia`. `:!bash` in vim is a root shell. Remove it: `sudo rm /etc/sudoers.d/lab-tools`.
3. **An unknown set-UID program:** the search with `-perm -4000` shows `/usr/local/bin/lab-helper`. `dpkg -S` knows no package. It is a copy of bash. Remove it.
4. **A script that everybody can change:** the search with `-perm -0002` shows `/usr/local/bin/lab-rotate`. `grep -r lab-rotate /etc/cron*` shows that root runs it every five minutes. `sudo chmod 755 /usr/local/bin/lab-rotate`, and check its content first.

Who did it? `sudo ausearch -k lab-accounts -k lab-sudo -i` shows the times and the `auid`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A service listens on `127.0.0.1:6379`. Who can reach it?
- Everybody
+ Only programs on this machine
- Only root
! `0.0.0.0` would mean all addresses.

? An account in `/etc/passwd` has the name `backup2` and the user ID 0. What can it do?
- Only make backups
+ Everything, it is root
- Nothing, the name must be root
! The kernel looks only at the number.

? You locked a password with `passwd -l`. Can the user still log in with an SSH key?
+ Yes
- No
! Expire the account to stop every kind of login.

? Type the command that shows the password rules and dates of the user mia. Without `sudo`.
= chage -l mia
! `passwd -S mia` shows a short form.

? What does PAM do?
- It encrypts the disk
+ It decides for programs such as `sshd` and `sudo` if a login is allowed
- It is a firewall
! The files are in `/etc/pam.d/`.

? Why is a sudo rule for `/usr/bin/vim` dangerous?
- vim is slow
+ You can start a shell from vim, and it runs as root
- vim cannot open system files
! The same is true for `less`, `find`, `tar` and many others.

? Type the option of `find` that finds files with the set-UID bit.
= -perm -4000
= -perm /4000
! Compare the list with `dpkg -S`.

? In an audit record you see `uid=root auid=mia`. What happened?
- root used the account of mia
+ mia logged in and worked as root
- mia changed the password of root
! `auid` stays the same after `sudo`.

? Which step is best after somebody else had root on a server?
- Delete the strange files and go on
- Change the password of root
+ Build a new server, after saving the evidence
! You cannot be sure that you found every change.

? Why should logs also go to another machine?
+ Somebody with root can delete the local ones
- To save space
- Because journald cannot store them
! It also helps when the server is dead.
```

## Common mistakes

- **Hardening without a test.** Close the door with a second session open.
- **Copying 100 sysctl lines** from a blog. Many are already the default, and some break your network.
- **`NOPASSWD: ALL` for automation.** Name the commands.
- **Audit rules for everything.** Nobody reads 10 GB a day.
- **Permanent locks after failed logins.** They let anybody lock out your colleagues.
- **One hardened server.** The attacker takes the one that was forgotten. Automate it.
- **Moving SSH to another port as the only protection.** It makes the log shorter, but it stops nobody.

## In production

- **Images:** build a hardened image once and start all servers from it. Replace servers instead of repairing them.
- **Containers:** do not run as root, drop capabilities, use a read-only filesystem. The host still needs all points of this page.
- **Kubernetes:** auditd on the nodes sees the processes. The API server has its own audit log for changes in the cluster. You need both.
- **Cloud:** the metadata service at `169.254.169.254` gives credentials to every program on the machine. On AWS, require IMDSv2.

## Oral questions

1. *How do you harden a new server?* Strong answer: services, updates, accounts and SSH, least privilege, logs outside, and automation. In this order, with reasons. ([Fewer doors](#1-fewer-doors) and the [worked example](#worked-example))
2. *What happens when you type your password for `sudo`?* Strong answer: PAM, the lines in `common-auth`, `/etc/shadow`, `account` and `session`. ([PAM](#4-pam-who-asks-for-the-password))
3. *How can a normal user become root on a badly configured system?* Strong answer: at least four ways, and how to find each. ([From user to root](#6-from-user-to-root-the-usual-ways))
4. *Somebody changed `/etc/passwd`. How do you find out who?* Strong answer: audit rule, key, `auid`, and what to do if there was no rule. ([Record what happens](#8-record-what-happens))
5. *You think that a server was attacked. What do you do first?* Strong answer: isolate, keep evidence, inform, change secrets, rebuild. ([When it has already happened](#11-when-it-has-already-happened))

## Cheat sheet

| Task | Command |
| --- | --- |
| What listens? | `sudo ss -tulpn` |
| Accounts with root rights | `awk -F: '$3 == 0' /etc/passwd` |
| Rights of a user | `sudo -l -U NAME` |
| Password dates | `sudo chage -l NAME` |
| End an account | `sudo usermod --lock --expiredate 1 NAME` |
| Failed logins, reset | `sudo faillock --user NAME --reset` |
| Real SSH settings | `sudo sshd -T` |
| Set-UID programs | `sudo find / -xdev -perm -4000 -type f` |
| Files writable by all | `sudo find / -xdev -type f -perm -0002` |
| Changed package files | `sudo dpkg --verify` |
| Audit rules, search | `sudo auditctl -l`, `sudo ausearch -k KEY -i` |

## Primary sources

- [Ubuntu Server: security](https://documentation.ubuntu.com/server/explanation/security/)
- [CIS Benchmarks for Ubuntu](https://www.cisecurity.org/benchmark/ubuntu_linux)
- [NIST SP 800-63B: passwords](https://pages.nist.gov/800-63-4/sp800-63b.html)
- `man 5 pam.conf`, `man 8 pam_faillock`, `man 5 shadow`, `man 1 chage`
- `man 8 auditctl`, `man 8 ausearch`, `man 7 audit.rules`
