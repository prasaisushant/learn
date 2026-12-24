---
title: SELinux and AppArmor
description: How mandatory access control limits even root, how to read a denial, and how to fix a policy without turning it off.
sidebar:
  order: 14
---

*AppArmor parts tested on Ubuntu 26.04.1 LTS, kernel 7.0. SELinux parts tested on Ubuntu 24.04.5 LTS with the packages `selinux-basics` and `selinux-policy-default`, because labels for processes did not work on 26.04 in our test.*

```story
On the server of the second café, the one from the Red Hat family, you move the website to a new disk. Error 403.
You check the rights: 644 and 755, perfect. The owner: right. The path: right. You read the file as root: it works. Only the web server may not.
In a forum, the best-rated answer says: `setenforce 0`. You type it, and **everything works**. So was that the solution? You have just sent the guard home. Tomorrow you will have forgotten about it.
```

```guess
? A web server runs as root, and SELinux guards it. An attacker takes the web server over. What can the attacker read?
- Everything, because root may do everything
+ Only what a web server needs
- Nothing
! For this guard, it does not matter **who** you are. It asks: **which program** are you, and is this part of your job? A web server that reads the passwords? No. Not even as root. (Without a guard, or without a profile for this program, the answer would be: everything.)
```

## The basics first

You know the first lock: owner, group, others. There is a second one. A guard stands in the corridor and looks at the **badge** of each program:

```scene
title Two locks, one after the other. Both must say yes
p server 0,0.6 "Web server" "badge: web"
a key 38,0.6 "Lock 1" "rwx, owner"
b shield 72,0.6 "Lock 2" "the guard"
f file 100,0.6 "File"
step The web server wants to read a file. | p>a "read" blue | hi p
step The normal rights are fine: `r--` for everybody. | a>b "yes" green | hi a
step The guard looks at the badge: "web". And at the sticker on the file: "web page". That fits. | b>f "yes" green | hi b,f
step On another file, the sticker says "passwords". Badge and sticker do not fit. The rights of the first lock help nothing. | b>a>p "no!" red | hi b
```

The picture shows SELinux, which looks at stickers. AppArmor does the same job in another way: it looks at the **path** of the file.

There are two such guards. You usually meet only one of them, depending on your system:

```cards
list | AppArmor | On Ubuntu. For each program, there is a list of **paths** that it may use
passport | SELinux | On Red Hat. Every program and every file wears a **label**, and rules say who fits to whom
```

If something is refused although all rights are correct, the first question is always: did the guard write something down?

```bash
sudo journalctl -k -g 'apparmor="DENIED"'     # Ubuntu
sudo ausearch -m AVC -ts recent               # Red Hat
```

:::tip[First visit?]
Read the half that belongs to your system. The most important sentence of this page is short: **do not switch the guard off, tell it what is allowed.**
:::

## Why this matters

A web server is moved to a new disk, and every page returns 403. The modes and the
owner are correct. After an hour someone runs `setenforce 0`, and the site works. It
stays that way for two years, until an attacker uses a plugin bug to read files that
SELinux would have protected. The correct fix was one command that set a label.

## Objectives

After this page you can:

- explain the difference between discretionary and mandatory access control
- compare how AppArmor and SELinux describe a program and a file
- recognise that a security module caused a refusal
- read a denial message and say who wanted to do what
- write and correct an AppArmor profile
- fix the four common SELinux problems: file label, port label, boolean, missing rule

## Prerequisites

- [Users and permissions](/linux/03-permissions/)
- [Logs and scheduled jobs](/linux/08-logs/)

## Mental model

**In plain words:** in an office, the door of each room has a lock, and the person who works there decides who gets a key. These are the file modes. Now the company adds a guard with a list: "The cleaning staff may enter rooms 1 to 5, and nothing else." Even
if somebody gives a cleaner the key of room 9, the guard says no. This is mandatory access control. The guard does not ask **who** you are, but **in which role** you are here.

Why is that useful? A web server runs as root or as its own user, and an attacker takes it over through a bug. With file modes alone, the attacker can read every file that is readable for all: `/etc/passwd`, configurations, source code.
With a profile for the web server, the attacker can only do what a web server normally does.

File modes are **discretionary**: the owner of a file decides. A program that runs
as you can do everything that you can do. **Mandatory** access control adds a second
check with rules from the administrator. The program cannot change them, even as root.

```mermaid
flowchart LR
  A[Program calls open] --> B{Mode bits and ACL}
  B -->|no| X[EACCES: Permission denied]
  B -->|yes| C{Security module:<br/>AppArmor or SELinux}
  C -->|no| Y[EACCES and an audit message]
  C -->|yes| Z[File opened]
```

Both must agree. A security module only takes rights away. It never grants what the
mode bits refuse.

| | AppArmor | SELinux |
| --- | --- | --- |
| Default on | Ubuntu, Debian, SUSE (older releases) | Red Hat family, Fedora, Android |
| Identifies files by | Path | Label stored with the file |
| Identifies programs by | Profile, usually attached to a path | Domain, a label on the process |
| Programs without a rule | Not limited | Mostly run in an unconfined domain |
| Difficulty | Easier to read and write | More precise, and more to learn |

## In depth: AppArmor

### State

```console
$ sudo aa-status
apparmor module is loaded.
179 profiles are loaded.
103 profiles are in enforce mode.
```

The complete output continues like this:

```text
2 profiles are in complain mode.
0 profiles are in prompt mode.
0 profiles are in kill mode.
74 profiles are in unconfined mode.
3 processes have profiles defined.
3 processes are in enforce mode.
   /usr/sbin/chronyd (1251)
   /usr/sbin/chronyd (1263)
   /usr/sbin/rsyslogd (1323) rsyslogd
0 processes are in complain mode.
0 processes are unconfined but have a profile defined.
```

The first half counts **profiles** (rules that are loaded), and the second half counts **processes** that run now. Only three processes are really limited on this machine. The line `unconfined but have a profile defined` should be 0. If it is not, this process was started before its profile was loaded: restart it.

| Mode | Effect |
| --- | --- |
| enforce | Refuse and log |
| complain | Allow and log |
| prompt | Ask the user, for desktop programs |
| kill | End the process at the first violation |
| unconfined | No limits. Such a profile only gives the program a name, mostly for the rule about user namespaces below |

`ps -eZ` shows the profile of each process:

```console
$ ps -eZ | grep -v unconfined
LABEL                               PID TTY          TIME CMD
/usr/sbin/chronyd (enforce)        1265 ?        00:00:07 chronyd
rsyslogd (enforce)                 1299 ?        00:00:06 rsyslogd
```

**People have labels, too.** `ps` shows `unconfined_u` for a normal login: SELinux does not limit this person. You can change that for somebody:

```bash
sudo semanage login -l                 # who gets which SELinux user?
sudo semanage login -a -s user_u ana   # ana may not use sudo or su any more
```

| SELinux user | May do |
| --- | --- |
| `guest_u` | Almost nothing, no network |
| `user_u` | Work normally, but no `su` and no `sudo` |
| `staff_u` | Work normally, and `sudo` |
| `sysadm_u` | Administrate |

### A profile

```boxes
title One rule of a profile is a sentence
row
seg /var/log/myapp.log | this file | blue | 2
seg w | may be written | green
seg , | end of the sentence | gray
```

Profiles are text files in `/etc/apparmor.d/`. Our example limits this small script, `/usr/local/bin/lab-report`. It prints a file, and writes the time into a log:

```bash
#!/bin/bash
# Usage: lab-report FILE. Prints a file and records the time.
while IFS= read -r line; do echo "$line"; done < "$1"
echo "report $(printf '%(%F %T)T')" >> /var/log/lab-report.log
```

(You do not need to know each sign. Line 3 prints the file line by line. Line 4 adds a line with the current time to the log.)

So what must it be allowed to do? Run Bash, read its own file, read the reports in `/srv/lab-report`, and write one log. The profile says exactly this:

```text
abi <abi/4.0>,
include <tunables/global>

profile lab-report /usr/local/bin/lab-report {
  include <abstractions/base>
  include <abstractions/bash>

  /usr/bin/bash ix,
  /usr/local/bin/lab-report r,
  /srv/lab-report/** r,
  /var/log/lab-report.log w,
}
```

What the first lines do:

| Line | Meaning |
| --- | --- |
| `abi <abi/4.0>,` | The version of the language of the rules |
| `include <tunables/global>` | Loads variables such as `@{HOME}` |
| `profile lab-report /usr/local/bin/lab-report` | The name, and the program for which it is |
| `include <abstractions/base>` | A ready set of rules that nearly every program needs: libraries, time zone, `/dev/null`. There are others for `bash`, `nameservice` (users, DNS), `ssl_certs`, `python` |

And the rules:

| Rule | Meaning |
| --- | --- |
| `r`, `w`, `a`, `k`, `m` | Read, write, append only, lock, map as executable code |
| `ix` | Run it under the same profile |
| `Px` | Run it under its own profile |
| `Ux` | Run it without limits. Avoid it |
| `*` and `**` | Within one directory, and across directories |
| `capability net_bind_service,` | Allow a capability |
| `network inet stream,` | Allow TCP over IPv4 |
| `deny /etc/shadow r,` | Always refuse, without a log line |

Every rule ends with a comma. What is not listed is refused.

Two letters are not obvious. **`m`** is needed for libraries (`.so` files), because a program maps them into its memory as code. **`k`** is needed by programs that lock a file so that nobody else changes it, such as databases. If one is missing, the log shows `requested_mask="m"` or `"k"`.

`w` also covers creating and deleting. In a denial, `requested_mask="c"` means "create", and
`operation="mknod"` is the creation of a file. Both need `w`. With `a`, a program can add to its log but
not erase it: `/var/log/myapp.log a,`.

### Read a denial

In the lab, root tries to read `/etc/shadow` with this script:

```console
$ sudo lab-report /etc/shadow
/usr/local/bin/lab-report: line 3: /etc/shadow: Permission denied
$ sudo journalctl -k -g DENIED -n 1
lab kernel: audit: type=1400 audit(1797921622.013:352): apparmor="DENIED"
operation="open" class="file" profile="lab-report" name="/etc/shadow" pid=13164
comm="lab-report" requested_mask="r" denied_mask="r" fsuid=0 ouid=0
```

| Field | Meaning |
| --- | --- |
| `audit(1797921622.013:352)` | Time in seconds since 1970, and the number of the event |
| `apparmor="DENIED"` | Refused. `ALLOWED` appears in complain mode: it **would** be refused |
| `operation` | What it wanted: `open`, `exec`, `mknod` (create), `unlink` (delete), `connect`, `capable` |
| **`profile`** | Which rules said no |
| **`name`** | The file |
| `pid`, `comm` | The process and the short name of the program |
| **`requested_mask`** | The rights that it asked for |
| `denied_mask` | The part of them that is missing |
| `fsuid`, `ouid` | The user of the process, and the owner of the file. 0 is root |

:::note[No line in the journal?]
If `auditd` is installed, it takes these messages, and `journalctl -k` stays empty. We ran into this ourselves. Then search there:
`sudo grep 'apparmor="DENIED"' /var/log/audit/audit.log`, or `sudo ausearch --input-logs -m AVC -ts recent`.

`auditd` is a service that records what is important for security. `ausearch` searches in its log. `-m AVC` picks the kind of message: a refusal by AppArmor or SELinux. `-ts` is the start time: `recent` means the last **10 minutes**, `today` since midnight, `boot` since the start, or you write a time such as `-ts 12/23/26 04:00`. So a refusal from an hour ago is not in `recent`. `-c nginx` picks the program. The [hardening page](/linux/26-hardening/) has more.
:::

Read it like a sentence: **profile** `lab-report`, running **comm** `lab-report`,
tried to **open** the file **name** and wanted `r`. That is all you need for a rule.

### Write or change a profile

Nobody writes a profile from memory. You let the program run, look at what it needs, and allow that.

1. **Start with a frame.** `sudo aa-genprof /path/to/program` creates a new profile, and then waits while you use the program in a second terminal. Or write the short form from above.
2. **Complain mode:** it allows everything and logs what is missing.

   ```console
   $ sudo aa-complain /etc/apparmor.d/lab-report
   Setting /etc/apparmor.d/lab-report to complain mode.
   ```

3. **Use the program completely:** start, reload, rotate its logs, all functions. What you do not try now will be missing later.
4. **Read the log:** `sudo aa-logprof` goes through the messages and suggests a rule for each. This is one question:

   ```text
   Profile:  lab-report
   Path:     /etc/hostname
   New Mode: owner r
   Severity: unknown

    [1 - owner /etc/hostname r,]
   (A)llow / [(D)eny] / (I)gnore / (G)lob / Glob with (E)xtension / (N)ew / Audi(t) / (O)wner permissions off / Abo(r)t / (F)inish
   ```

   You answer with the letter in the brackets:

   | Key | Meaning |
   | --- | --- |
   | `A` | Allow: add this rule to the profile |
   | `D` | Deny: add a rule that forbids it, and do not log it again |
   | `I` | Ignore: do nothing this time |
   | `G` | Glob: make the path more general, `/etc/hostname` becomes `/etc/*` |
   | `N` | New: write the path yourself |
   | `F` | Finish: no more questions |

   If there are several suggestions, press the number first. At the end, it asks about saving, and `S` saves the profile and loads it. `aa-genprof` asks the same questions. Read each
   suggestion before you accept it. It may suggest one exact file where you want `/var/lib/app/**`, or access to something that the program should not have.
5. **Load it again** after each change by hand: `sudo apparmor_parser -r /etc/apparmor.d/lab-report`.
6. **Switch it on:** `sudo aa-enforce /etc/apparmor.d/lab-report`, and watch the log for some days.

The tools come from the package `apparmor-utils`.

**Additions to a profile from a package.** An update would overwrite your changes in the profile itself. For this reason, such profiles contain a line `include if exists <local/NAME>`. Your file there contains **only rules**, without `profile` and without braces. For example, chrony shall also read a key from another place:

```bash
echo '/srv/keys/chrony.keys r,' | sudo tee -a /etc/apparmor.d/local/usr.sbin.chronyd
sudo apparmor_parser -r /etc/apparmor.d/usr.sbin.chronyd      # load the MAIN profile again
```

`sudo aa-disable /etc/apparmor.d/NAME` switches one profile off. This is better than switching off AppArmor.

**The data has moved, and AppArmor says no.** AppArmor looks at the **real** path. A symbolic link from the old to the new place does not help. Tell it that both places mean the same, in `/etc/apparmor.d/tunables/alias`:

```text
alias /var/lib/mysql/ -> /srv/mysql/,
```

Then load the profile again. A bind mount to the old place works too.

**The word `owner`.** In a profile you find rules such as `owner /tmp/.X[0-9]*-lock wl,`. `owner` makes the rule smaller: it counts only for files that belong to the user of the process. The files of others stay closed. (`@{HOME}` alone does not do this. It stands for **all** home directories, not only for that of the user.)

**A profile without a path.** A profile can have only a name, for example `billing`. Then nothing starts it by itself. You name it in the unit: `AppArmorProfile=billing` in the part `[Service]`. Then `daemon-reload` and restart.

**`deny` wins,** wherever the line stands. (Only a rule with a higher `priority=` can beat it. This is new and rare.) And it is silent: nothing appears in the log. `audit deny` also refuses, but writes it down.

**`systemctl stop apparmor` does not switch it off.** The profiles are in the kernel, and the service only loads them. So refusals go on. For a test, set the **one** profile to complain mode. `sudo aa-teardown` takes all profiles away, and then **nothing** is protected any more. `sudo systemctl restart apparmor` loads them again, but programs that already run stay without a profile until you restart them. The simplest way back is a restart of the machine.

**Where may a program write?** The profile of the DNS server BIND allows only reading in `/etc/bind`. Zones that change belong into `/var/lib/bind`, where the profile allows writing. It is better to follow such a plan than to change the profile.

### Ubuntu and user namespaces

A **user namespace** lets a normal user be "root" inside a small closed world ([Containers](/linux/24-containers/#root-inside-root-outside) shows it). Browsers use this to lock up web pages: a **sandbox**. But it also gives attackers more ways into the kernel.

Ubuntu uses AppArmor to restrict unprivileged user namespaces
(`kernel.apparmor_restrict_unprivileged_userns = 1`). Programs with their own
sandbox, such as browsers, need a profile that allows it. A downloaded **AppImage** (a program in one single file from the internet) that
fails with a "sandbox" error is a common result.

```boxes
title The same guard, two moods
row complain / permissive
seg writes it down | and lets it happen | orange
row enforce / enforcing
seg writes it down | and stops it | green
```

## In depth: SELinux

### Labels

```boxes
title A label has four parts. Look at the third one
row
seg system_u | user | gray
seg object_r | role | gray
seg httpd_sys_content_t | the type. This one decides | green | 2
seg s0 | level | gray | 0.6
```

Every process, file and port has a label with four parts:

```text
system_u:object_r:httpd_sys_content_t:s0
user     role     type                level
```

With the default **targeted** policy, the **type** is the part that matters. The type
of a process is called a domain. Rules say which domain may do what to which type:

```text
allow httpd_t httpd_sys_content_t:file { read open getattr };
```

In this rule, `allow` is followed by the domain, the type, the class (`file`) and the allowed actions.

**A picture for it:** each process wears a colored badge, and each file has a colored sticker. The policy is a list: "green badges may read blue stickers". Nobody looks at the path or the name of the file. That is why a file with the wrong sticker cannot be read, even when it is in the correct directory.

| Part of the label | Example | Meaning |
| --- | --- | --- |
| User | `system_u` | An SELinux user, not the Linux user. Started by the system: `system_u`. Started by a person: `unconfined_u` |
| Role | `system_r`, `object_r` | Which domains are possible. Files always have `object_r` |
| **Type** | `httpd_t` | The badge or the sticker |
| Level | `s0`, `s0:c12,c98` | Categories. Containers get two random ones, so that one container cannot read the files of another one |

`-Z` shows labels in many tools, such as `ls`, `ps`, `id` and `ss`:

```console
$ ps -eZ | grep nginx
system_u:system_r:httpd_t:s0        620 ?        00:00:00 nginx
$ ls -Z /etc/passwd /etc/shadow
  system_u:object_r:etc_t:s0 /etc/passwd
system_u:object_r:shadow_t:s0 /etc/shadow
$ id -Z
unconfined_u:unconfined_r:unconfined_t:s0-s0:c0.c1023
```

nginx runs in `httpd_t`, the domain for all web servers. A user's shell is unconfined.

The long end of `id -Z` is a range: from `s0`, the level without a category, up to `s0:c0.c1023`, the level with all categories from 0 to 1023. The dash means "from ... to", and the dot means "all between". So this user may use everything. A container has only two single categories, such as `s0:c12,c98`, and can therefore not read the files of another container.

**How does a process get its label?** Nobody gives it by hand. The program file has a label such as `httpd_exec_t` (`exec` for "here one enters"). When systemd starts this file, the policy says: the process now goes into the room `httpd_t`. This is a **domain transition**. If root starts the same program in a shell, it usually stays `unconfined_t`. So a test by hand can work, while the service fails.

### Modes

| Command | Purpose |
| --- | --- |
| `getenforce` | `Enforcing`, `Permissive` or `Disabled` |
| `sestatus` | More detail |
| `sudo setenforce 0` | Permissive until the next boot: allow and log |
| `/etc/selinux/config` | The mode at boot |

Do not set `disabled`. New files then get no labels, and most services fail when you turn SELinux on again. If this has already happened, all files need new labels first:

```bash
sudo touch /.autorelabel      # an empty file: "relabel everything at the next boot"
sudo reboot                   # takes minutes, and restarts a second time by itself
```

Start with `SELINUX=permissive` in `/etc/selinux/config` until the log has no refusals, and then change it to `enforcing`.

To test one service, make only its domain permissive, and put it back afterwards:

```bash
sudo semanage permissive -a httpd_t      # -a: add to the list
sudo semanage permissive -l              # who is in the list?
sudo semanage permissive -d httpd_t      # -d: delete. Do not forget this one
```

```console
$ sestatus
SELinux status:                 enabled
SELinuxfs mount:                /sys/fs/selinux
SELinux root directory:         /etc/selinux
Loaded policy name:             default
Current mode:                   permissive
Mode from config file:          permissive
```

On the Red Hat family the policy name is `targeted`.

**Two words for the line of the kernel. They look alike, but they are very different:**

| Parameter | Effect |
| --- | --- |
| `enforcing=0` | One start in **permissive** mode. SELinux writes down everything and gives labels to new files. Good for a repair |
| `selinux=0` | Completely off. New files get **no** label. When you switch it on again, the whole disk must be labelled |

**The two lines of `/etc/selinux/config`:**

| Line | Meaning |
| --- | --- |
| `SELINUX=enforcing` | The mode at the start: `enforcing`, `permissive` or `disabled` |
| `SELINUXTYPE=targeted` | The **name of the policy**. Never write a mode here |

If you mix up the two, the system finds no policy and stops at the start: `Failed to load SELinux policy, freezing`. In the GRUB menu, add `enforcing=0` to the line of the kernel. If this is not enough, `selinux=0`. Then repair the file.

**`disabled` no longer means completely off.** Since Red Hat 9, the kernel starts SELinux also with `SELINUX=disabled`, only without a policy. Completely off is only `selinux=0` on the line of the kernel. But the right answer is nearly always `permissive`, and only for a short time.

**Who switched it off?** `sudo ausearch -m MAC_STATUS -i` shows each change, with the time and the user. `enforcing=0 old_enforcing=1` means: from strict to permissive.

### The four usual problems

```scene
title Why the website was refused after the move
w server 0,0.65 "nginx" "httpd_t"
g shield 45,0.65 "SELinux"
a file 100,0 "/var/www" "web content"
b file 100,1.3 "/srv/shop" "var_t"
step In the usual place, the files have the right sticker by themselves. | w>g>a "read" green | hi a
step In the new directory, they have a general one: `var_t`. The guard does not know what they are for. | w>g "read" blue ; g>w "no" red | hi b
step Not the guard is wrong. **The sticker is wrong.** You write the right one into the book (`semanage`) and stick it on (`restorecon`). | g>b "new sticker" orange | hi b
step Now it fits, and the guard stays on duty. | w>g>b "read" green | hi w,b
```

Start with the denial: `sudo ausearch -m AVC -ts recent`. In a script or a pipe, add
`--input-logs`, or `ausearch` reads its standard input and finds nothing.

Here nginx may not serve a page from `/srv/shop`, although the modes allow it:

```console
$ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/
403
$ sudo ausearch -m AVC -ts recent -c nginx
type=AVC msg=audit(1797923474.346:256): avc:  denied  { getattr } for  pid=623
comm="nginx" path="/srv/shop/index.html" dev="vda1" ino=20698
scontext=system_u:system_r:httpd_t:s0 tcontext=unconfined_u:object_r:var_t:s0
tclass=file permissive=0
```

| Field | Meaning |
| --- | --- |
| `avc: denied` | AVC (access vector cache) is the part that decides |
| **`{ getattr }`** | What was refused: `read`, `write`, `open`, `getattr` (read size and mode), `name_bind` (open a port), `name_connect` (connect to one) |
| `pid`, `comm` | The process |
| `path`, `dev`, `ino` | The file, its disk and its inode. Sometimes there is only `name` and no path. Then find it with `find / -xdev -inum 20698` |
| **`scontext`** | **S**ource: the label of the process |
| **`tcontext`** | **T**arget: the label of the file |
| `tclass` | The kind of the target: `file`, `dir`, `tcp_socket` |
| `permissive=0` | 0: really refused. 1: only logged |

So: the process type `httpd_t` wanted to read the attributes (`getattr`) of a `file` of type
`var_t`. nginx itself only logs "13: Permission denied".

**1. A file has the wrong label.** This is the most common one, after content was put
in an unusual place or moved with `mv`, which keeps the old label.

```bash
sudo semanage fcontext -a -t httpd_sys_content_t '/srv/shop(/.*)?'   # the rule
sudo restorecon -Rv /srv/shop                                         # apply it
```

```text
Relabeled /srv/shop/index.html from unconfined_u:object_r:var_t:s0 to unconfined_u:object_r:httpd_sys_content_t:s0
```

The next request returns the page with status 200.

The pattern `'/srv/shop(/.*)?'` is a [regular expression](/linux/19-text-tools/): the directory itself, and everything below it. `-a` adds a rule, `-t` is the type. In `restorecon`, `-R` means with all subdirectories, and `-v` prints each change.

Why two commands? `semanage` writes into the book of rules which label belongs there. `restorecon` compares the files with this book and corrects them. If you only do the first one, nothing changes on the files.

`chcon` changes a label directly, but the next relabel undoes it. Use it only for
tests.

**Where does a wrong label come from?** A new directory directly below `/`, for example `/shop`, has no rule in the book. Its files get the type `default_t`. This type means "nobody has said what this is", and services may not read it. So `default_t` in a refusal always means: write a rule with `semanage fcontext`.

**2. A service uses an unusual port.**

```console
$ sudo semanage port -l | grep '^http_port_t'
http_port_t                    tcp      80, 443, 488, 8008, 8009, 8443, 8448
$ sudo ausearch -m AVC -ts recent -c nginx
avc:  denied  { name_bind } for  pid=811 comm="nginx" src=8099
scontext=system_u:system_r:httpd_t:s0 tcontext=system_u:object_r:unreserved_port_t:s0 tclass=tcp_socket permissive=0
$ sudo semanage port -a -t http_port_t -p tcp 8099
```

**The same with SSH.** On port 2222, `sshd` fails with `Permission denied` when it opens the port. Its type is `ssh_port_t`:

```bash
sudo semanage port -a -t ssh_port_t -p tcp 2222     # -a: add, -t: type, -p: protocol
sudo semanage port -l | grep ssh_port_t             # is it in the list?
sudo firewall-cmd --permanent --add-port=2222/tcp && sudo firewall-cmd --reload
```

SELinux decides whether the service may open the port, and the firewall decides whether the clients may reach it. You need both.

**3. The policy has a switch for it.** Booleans turn on optional rights:

```bash
getsebool -a | grep httpd
sudo setsebool -P httpd_can_network_connect on     # -P keeps it after a reboot
```

A web server that acts as a proxy and gives 502 on a Red Hat system often needs this
one.

**4. A rule is really missing.** Create a small module, and read it before you load
it:

```bash
sudo ausearch -m AVC -ts recent | audit2allow -M myapp
cat myapp.te
sudo semodule -i myapp.pp
```

`-M myapp` makes two files. `myapp.te` is the text for you, and `myapp.pp` the compiled module for the kernel. The text looks like this:

```text
module myapp 1.0;

require {
	type httpd_t;
	type var_t;
	class file { open read };
}

#============= httpd_t ==============
allow httpd_t var_t:file { open read };
```

| Part | Meaning |
| --- | --- |
| `module myapp 1.0;` | Name and version |
| `require { ... }` | The words that are used below |
| `allow httpd_t var_t:file { open read };` | The rule: the type `httpd_t` may open and read objects of the class `file` with the type `var_t` |

Read the `allow` line as a sentence. "Web servers may read **every** file of type `var_t`" is much more than this one file. Here, a correct label for the file is the better repair (problem 1). `semodule -i` installs the module, `sudo semodule -l | grep myapp` shows it, and `sudo semodule -r myapp` removes it.

`audit2allow` allows whatever happened, including things that should be refused. If it
suggests access to `shadow_t` or a wide type such as `default_t`, the label is
wrong and not the policy.

`audit2why` explains a denial and names a matching boolean if there is one.

**`semanage: command not found`.** On Red Hat it is in the package `policycoreutils-python-utils`. `dnf provides '*/semanage'` finds it.

**A directory where the website may write.** `httpd_sys_content_t` is for reading only. For uploads there is `httpd_sys_rw_content_t`. Give it to this one directory and not to the whole website:

```bash
sudo semanage fcontext -a -t httpd_sys_rw_content_t '/srv/www/uploads(/.*)?'
sudo restorecon -Rv /srv/www/uploads
```

**The same rules for another place.** You moved the website from `/var/www` to `/srv/www`. Do not copy all rules by hand. Say "treat it in the same way":

```bash
sudo semanage fcontext -a -e /var/www /srv/www
sudo semanage fcontext -a -t httpd_sys_rw_content_t '/var/www/uploads(/.*)?'   # own rules now need the OLD path
sudo restorecon -Rv /srv/www
```

From now on, SELinux looks up every path below `/srv/www` as if it were `/var/www`. So the rule for `/srv/www/uploads` from the example above no longer counts, and you write it again with `/var/www` in front.

Home directories in another place need this as well, or SSH keys stop working, because `sshd` wants to see the type `ssh_home_t`: `sudo semanage fcontext -a -e /home /data/home`, then `sudo restorecon -R /data/home`.

**What have I changed on this machine?** `-C` shows only your own changes: `semanage fcontext -l -C`, `semanage port -l -C`, `semanage boolean -l -C`. To take them to another server, run `sudo semanage export -f my.txt` **here**, copy the file, and run `sudo semanage import -f my.txt` **there**, then `restorecon`. Be careful: the import deletes the own changes of the other server first.

**`status=203/EXEC` and `Permission denied`.** The program of your service is in a home directory. Files there have the type `user_home_t`, and a service may not start them. Put it into `/usr/local/bin`, and run `restorecon` on it. Then it is `bin_t`.

**After a restore, everything has the wrong label.** Labels are extended attributes, and plain `tar` and `rsync -a` forget them. Use `tar --selinux`, `rsync -aX`, or simply `restorecon -R` afterwards.

**`Port ... already defined`.** You want to add a port, but it already has another type. On older systems, `-a` (add) then fails. Newer ones say `modifying instead` and change it. `-m` (modify) works on both:

```bash
sudo semanage port -m -t http_port_t -p tcp 8081
```

`sudo semanage port -l | grep 8081` shows the types that name this number. It does not find ranges such as `10001-10010`, so look for them, too.

**Look first, then change.** `sudo restorecon -Rv -n /srv/www` changes nothing. It prints each file whose label differs from the rule, and the label that it would get. Without `-n`, it does it.

**Only the database.** A web server that may connect to nothing needs a switch. `httpd_can_network_connect_db` opens only the ports of databases. `httpd_can_network_connect` opens **all** ports. Take the smaller one if it is enough.

**Samba and home directories** also need a switch: `sudo setsebool -P samba_enable_home_dirs on`.

**A helper that explains in words.** On Red Hat, the package `setroubleshoot-server` brings `sealert`:

```bash
sudo sealert -a /var/log/audit/audit.log
```

It reads the denials and says what happened, how sure it is, and which command could help. The journal also contains lines with `run: sealert -l ID`, for one single denial. Read the proposal, but do not simply run it. It often proposes a new rule with `audit2allow`, where only a label is wrong. *We did not run this.*

**Useful types, to look up:**

| Type | For |
| --- | --- |
| `httpd_sys_content_t` | Files that the web server may read |
| `httpd_sys_rw_content_t` | Files that it may also write |
| `httpd_sys_script_exec_t` | Programs that it may start (CGI) |
| `httpd_log_t` | Its log files |
| `var_log_t` | Other log files. Logs under `/opt` need it, or logrotate may not turn them |
| `virt_image_t` | Disks of virtual machines outside of the usual directory |
| `syslogd_port_t` | Another port for rsyslog: `sudo semanage port -a -t syslogd_port_t -p tcp 30514` |

**Links do not count.** The rules of `semanage fcontext` are valid for the **real** path. If `/var/www/app` is a link to `/srv/app`, then write the rule for `/srv/app(/.*)?`, and run `restorecon -Rv /srv/app`. `restorecon -R` does not go through the link.

**Two values in `semanage boolean -l`.** `(on , off)` means: on **now**, and off after the next start. So somebody has used `setsebool` without `-P`.

**Two ways to search:**

```bash
find /srv -context '*:default_t:*'
sesearch --allow -s httpd_t -t httpd_sys_rw_content_t -c file -p write
```

The first one finds files with a certain type. `default_t` means "no rule fits this path". The second one asks the policy: may `httpd_t` (`-s`, the source) **write** (`-p`) files (`-c`) of this type (`-t`, the target)? If a line comes back, yes. But look at its end: `[ NAME ]:True` means that the rule counts only while the boolean `NAME` is on. Check it with `getsebool NAME`. Nothing is really tried. It is in the package `setools-console`. *We did not run it.*

## Worked example

**Problem:** nginx on a Red Hat system returns 403 for files in `/srv/www`. The modes
are 644 and 755.

1. Is it SELinux? `getenforce` says Enforcing. `sudo ausearch -m AVC -ts recent -c nginx` shows a denial with `tcontext=...:var_t`. Yes.
2. What label should it have? `matchpathcon PATH` asks the book of rules which label a path should have. For `/var/www/html`, it says `httpd_sys_content_t`, and `ls -dZ /srv/www` shows `var_t`.
3. Which of the four problems is it? A wrong label. No boolean and no new policy are needed.
4. Add the rule with `semanage fcontext`, apply it with `restorecon -Rv /srv/www`, and test.
5. Confirm that `getenforce` still says Enforcing.

If there were no AVC line at all, the cause would be elsewhere: check modes, the nginx
configuration, and its error log. Some denials are hidden by `dontaudit` rules.
`sudo semodule -DB` shows them for a while, and `sudo semodule -B` hides them again.

## Demo lab

Files are in
[`labs/linux/14-mandatory-access`](https://github.com/prasaisushant/learn/tree/main/labs/linux/14-mandatory-access).
The lab uses AppArmor on Ubuntu.

1. `sudo ./setup.sh`. Read the profile in `/etc/apparmor.d/lab-report`.
2. `sudo lab-report /srv/lab-report/q1.txt`. Expected: `quarterly numbers`.
3. `sudo lab-report /etc/shadow`. Expected: "Permission denied", although you are root.
4. `sudo journalctl -k -g 'profile="lab-report"' -n 1`. Expected: `apparmor="DENIED"` with `name="/etc/shadow"`.
5. `sudo aa-complain /etc/apparmor.d/lab-report`, and repeat step 3. Expected: it works, and the log says `ALLOWED`. Go back with `sudo aa-enforce`.
6. `sudo ./teardown.sh`.

### Containers and shares: a label for the files

(This part is for the time after the page about [containers](/linux/24-containers/). There, `-v HOST:CONTAINER` shows a directory of the host inside the container.)

**A container cannot read its volume.** On a Red Hat host, `-v /srv/data:/data` gives `Permission denied`, although the user and the mode are right. The process in the container has the type `container_t`, and it may only touch files with the type `container_file_t`. Your directory has another label. A letter after the path changes it:

| Option | What it does |
| --- | --- |
| `-v /srv/data:/data:z` | Small z: a **shared** label. Several containers may use the directory |
| `-v /srv/data:/data:Z` | Large Z: a **private** label with a number that only this container has |

Both write new labels onto the files **of the host**, with everything below the directory. So never use them on `/home`, `/etc` or `/usr`. Afterwards, `sshd` and other services could no longer read their own files, and you might not be able to log in. If it has happened, `sudo restorecon -RF /etc` repairs the labels. The `F` (force) is needed: `container_file_t` is on a list of types that `restorecon` otherwise leaves alone. Use `z` and `Z` only for directories that belong to containers.

**A share for Windows (Samba).** Users can read, but not write. Four layers must all say yes, so ask them one after the other:

| Layer | Check |
| --- | --- |
| The configuration of Samba | `testparm -s` prints the settings that count. `read only = no`, and is the user in `valid users` and `write list`? |
| The permissions of Linux | `sudo -u USER touch /srv/share/x`. Samba works with the rights of the user who logged in |
| SELinux | `ls -Zd /srv/share`. The type must be `samba_share_t` |
| The mount | `findmnt -T /srv/share`. Is it `ro`? |

For the label: `sudo semanage fcontext -a -t samba_share_t '/srv/share(/.*)?'`, then `sudo restorecon -Rv /srv/share`. The switch `samba_export_all_rw` allows everything, so prefer the label. To find the layer, try to write, and then look at `sudo ausearch -m AVC -ts recent`. If there is an entry, it is SELinux. If not, read the log in `/var/log/samba/`. *(This part comes from the manuals. We did not run Samba or Podman here.)*

**Files that cannot have a label of their own.** On NFS, every file has the type `nfs_t`, and `restorecon` does not help. There are two ways:

- A switch: `sudo setsebool -P httpd_use_nfs on`. The web server may use NFS.
- One label for the complete mount, with an option. This also works for a USB stick with FAT:

```bash
sudo mount -o context="system_u:object_r:httpd_sys_content_t:s0" nas1:/web /srv/web
```

**One directory for several services.** If the web server, FTP and Samba should all read the same files, use the type `public_content_t`. `public_content_rw_t` is for writing.

**Virtual machines get the same protection.** All guests run as the same Linux user. So this user could read all disk images. libvirt therefore gives each guest its own pair of numbers, for example `c57,c301`, and the same pair to its image (this is called **sVirt**). A guest that has broken out reads only its own image.

**A small Samba server, from the beginning.** Install it with `sudo apt install samba` (Red Hat: `sudo dnf install samba`, and the service is named `smb`). Make a directory that belongs to the right user, and add a block to the end of `/etc/samba/smb.conf`:

```ini
[team]
   path = /srv/share
   valid users = sam
   read only = no
```

`[team]` is the name that the others see. `valid users` says who may come in, and `@ops` would mean a whole group. Then check the file, give the user a password for Samba, and start again:

```bash
testparm -s                           # is the file right? Prints what counts
sudo smbpasswd -a sam                 # the Linux user sam must already exist
sudo systemctl restart smbd           # Red Hat: sudo systemctl enable --now smb
```

On Red Hat, the directory also needs the label `samba_share_t` (see above), and the firewall must let Samba in.

Samba keeps its own list of passwords, so `smbpasswd` is a separate step. `-a` adds somebody to it. Now test it, on the same machine or from another one (package `smbclient`). It asks for the password each time:

```console
$ smbclient -L //127.0.0.1 -U sam
	Sharename       Type      Comment
	---------       ----      -------
	print$          Disk      Printer Drivers
	team            Disk
	IPC$            IPC       IPC Service (lab server (Samba, Ubuntu))
$ smbclient //127.0.0.1/team -U sam -c 'put hello.txt; ls'
putting file hello.txt as \hello.txt (0.1 kB/s) (average 0.1 kB/s)
  hello.txt                           A        6  Wed Dec 23 17:08:20 2026
```

`-L` lists the shares, `-U` is the user, and `-c` runs commands and ends. `print$` and `IPC$` are made by Samba itself. (We left out the lines `.` and `..`, and the last line about free space.) With a wrong password, the answer was `NT_STATUS_LOGON_FAILURE`. If the directory does not let the user write, it is `NT_STATUS_ACCESS_DENIED`.

| Word | Meaning |
| --- | --- |
| Ports 445 and 139 (TCP) | 445 is the one that counts today. In the firewall: `sudo ufw allow from 10.0.5.0/24 to any app Samba`, or `firewall-cmd --add-service=samba`. Never open it to the internet |
| `[homes]` | A special block: each user gets their own home directory as a share |
| `username map = /etc/samba/users.map` | A list of other names, such as `sam = "Sam Miller"` |
| `sudo smbstatus` | Who is connected, and which files are open? |
| `nmblookup NAME` | Asks for an old Windows name (NetBIOS). Ubuntu has switched this off (`disable netbios = yes`) |
| `net`, `samba-tool` | For work with a Windows domain. `samba-tool` is for a Samba that is itself the domain controller |
| `rpcclient` | Asks a Windows or Samba server small questions by hand, for example for its users. Mostly for finding faults |

### SELinux lab

Use a **separate** VM, because this replaces AppArmor on the whole machine. Fedora,
AlmaLinux and Rocky Linux have SELinux on by default, so skip steps 1 and 2 there. On Ubuntu
24.04 LTS:

1. Install it: `sudo apt install selinux-basics selinux-policy-default auditd policycoreutils-python-utils nginx`.
2. `sudo selinux-activate`, `sudo systemctl disable apparmor`, and reboot. The first boot labels all files, takes several minutes, and restarts the machine. `getenforce` then prints `Permissive`.
3. Create a page outside the usual place, and give it the wrong label:

   ```bash
   sudo mkdir -p /srv/shop
   echo 'shop page' | sudo tee /srv/shop/index.html
   sudo chcon -R -t var_t /srv/shop
   echo 'server { listen 8080; root /srv/shop; }' | sudo tee /etc/nginx/conf.d/shop.conf
   sudo systemctl restart nginx
   sudo setenforce 1
   ```

4. `curl -i http://127.0.0.1:8080/`. Expected: 403. Find the AVC message.
5. Fix the label with `semanage fcontext` and `restorecon`. Expected: `shop page`.
6. Change the port to 8099 in `shop.conf` and restart nginx. Expected: it fails. Find the `name_bind` denial, and allow the port with `semanage port`.
7. Finish with `getenforce`. Expected: `Enforcing`. Delete the VM.

**Your own modules.** `sudo semodule -lfull` lists all modules with a priority in front. 100 came with the system, and 400 was installed by an administrator. You have inherited a server, and there is a `400 mypolicy`? `sudo semodule --cil -E mypolicy` writes it into a file, so you can read its rules. `sudo semodule -d mypolicy` switches it off for a test, and `-e` switches it on again.

## Exercises

**Recall**

1. What is the difference between discretionary and mandatory access control?
2. How do AppArmor and SELinux each identify a file?
3. What do the modes complain and permissive do?

**Apply**

4. Write an AppArmor rule that lets a program read everything below `/etc/myapp` and append to `/var/log/myapp.log`.
5. Label `/data/web` for a web server on SELinux, so that it survives a relabel.
6. List all processes that AppArmor confines.

**Troubleshoot**

7. You copied files with `cp` and they work, then moved others with `mv` and they do not. Why, on SELinux?
8. An AppArmor profile was edited, but nothing changed. What was forgotten?
9. A service works in permissive mode and fails in enforcing mode. What are your next steps?

**Design**

10. How do you introduce a profile for a production service safely?
11. A vendor's installation guide says "disable SELinux". What do you answer?
12. What do these systems protect against, and what not?

<details>
<summary>Solutions</summary>

1. Discretionary: the owner of the file decides. Mandatory: rules set by the administrator that owners and programs cannot change.
2. AppArmor by path, SELinux by the label stored with the file.
3. They allow the action and log what would have been refused.
4. `/etc/myapp/** r,` and `/var/log/myapp.log a,`
5. `sudo semanage fcontext -a -t httpd_sys_content_t '/data/web(/.*)?'`, then `sudo restorecon -Rv /data/web`.
6. `sudo aa-status`, or `ps -eZ | grep -v unconfined`
7. `cp` creates a new file with the label of the target directory. `mv` within a filesystem keeps the old label. Run `restorecon`.
8. Loading it: `sudo apparmor_parser -r FILE`. A process that started without a profile also needs a restart.
9. Collect the denials, sort each into label, port, boolean or missing rule, fix them, and test again in enforcing mode.
10. Run it in complain mode under real load, include rare actions such as rotation and backup, review the log, enforce it on one server, then on all.
11. No. Run it in permissive mode for a test, collect the denials, and make the needed rules. Ask the vendor for a policy.
12. They limit what a broken or hijacked program can reach. They do not stop abuse of access that the policy allows, and they do not replace updates. A kernel bug can get around them.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "We moved the reports to `/data/reports` and changed the
log file. Now `sudo lab-report /data/reports/annual.txt` says permission denied. But I'm
root, and the file is readable for everyone!"

Fix it with the profile in enforce mode, and with the smallest rights possible.

<details>
<summary>Solution</summary>

`sudo journalctl -k -g 'profile="lab-report"' -n 5` shows denials for
`/data/reports/annual.txt` (`requested_mask="r"`) and for `/var/log/lab/report.log`
(`operation="mknod"`, `requested_mask="c"`), which the script wants to create. Lines
about `/dev/tty` are harmless: Bash works without it.

In `/etc/apparmor.d/lab-report`, replace the old log line with:

```text
  /data/reports/** r,
  /var/log/lab/report.log w,
```

Load it with `sudo apparmor_parser -r /etc/apparmor.d/lab-report` and test. Rules such as
`/data/** rw` or `aa-complain` would also "work", but give away more than is needed.

Here both denials appear at once, because the script continues after the first error. A
program that stops at the first error shows them one after the other. Complain mode
reveals them all in one run.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Can AppArmor refuse an action of root?
+ Yes
- No
! The profile applies to the program, whatever its user.

? The mode bits refuse access. Can SELinux allow it?
- Yes
+ No
! Both checks must agree. SELinux only takes rights away.

? Which option shows SELinux labels in `ls`, `ps` and `id`? Type it.
= -Z
! For example `ls -Z`.

? In an AppArmor profile, what is the difference between `ix` and `Ux`?
+ `ix` keeps the limits for the new program, `Ux` removes them
- `ix` is for scripts, `Ux` for binaries
- There is none
! Avoid `Ux`, because it is a way out of the profile.

? Why is `chcon` not a permanent fix?
- It works only until the reboot
+ The next relabel or `restorecon` undoes it
- It needs a license
! Use `semanage fcontext` for the rule, then `restorecon`.

? Which command puts the labels from the policy on files?
+ `restorecon`
- `getsebool`
- `aa-logprof`
- `setenforce`
! `restorecon -Rv PATH` also prints each change.

? Type the word that you search for in the kernel log to find AppArmor refusals.
~ DENIED
~ apparmor="DENIED"
! `sudo journalctl -k -g DENIED`

? What does `-P` add to `setsebool`?
- It prints the value
+ The value stays after a reboot
- It allows all ports
! Without it, the change is only for the running system.

? A file has the type `default_t`. What does this usually mean?
- Everyone may read it
+ The policy has no rule for its path
- It is a system file
! It happens with new directories directly below `/`.

? Why is `permissive` better than `disabled` while you look for a problem?
- It is faster
+ Files keep getting labels, and denials are logged
- It still blocks attackers
! After `disabled`, you need a full relabel.
```

## Common mistakes

- **Turning it off as a first step.** You lose the protection and the evidence.
- **`chmod 777` against a security module.** It changes nothing except your exposure.
- **Loading the output of `audit2allow` without reading it.**
- **Forgetting other paths.** With AppArmor, a new path needs a new rule.

## In production

- **Containers:** Docker applies the `docker-default` AppArmor profile on Ubuntu. On SELinux hosts, containers run as `container_t`, and a volume needs the `:Z` or `:z` option so that it gets a matching label.
- **Kubernetes:** set a profile with `securityContext.appArmorProfile`, and SELinux with `securityContext.seLinuxOptions`.
- **Cloud:** Red Hat images run in enforcing mode, while Amazon Linux 2023 starts in permissive mode. Know what your image does.

## Oral questions

1. *What does mandatory access control add to file permissions?* Strong answer: who sets the rules, limits on root and on hijacked services, both checks needed. ([Mental model](#mental-model))
2. *A service gets "Permission denied" but the modes are right. What next?* Strong answer: parent directories, ACL, denial log, label or profile, and not `setenforce 0`. ([Read a denial](#read-a-denial))
3. *AppArmor or SELinux?* Strong answer: path against label, defaults, precision against ease, and what happens to moved files. ([Mental model](#mental-model))
4. *Explain an AVC message.* Strong answer: source and target context, class, permission, then one of the four fixes. ([The four usual problems](#the-four-usual-problems))
5. *When is it right to write a new rule?* Strong answer: after labels, ports and booleans are ruled out, and after you agree that the access is needed. ([The four usual problems](#the-four-usual-problems))

## Cheat sheet

| Task | AppArmor | SELinux |
| --- | --- | --- |
| Status | `sudo aa-status` | `sestatus` |
| Process label | `ps -eZ` | `ps -eZ` |
| Denials | `sudo journalctl -k -g DENIED` | `sudo ausearch -m AVC -ts recent` |
| Test mode for one program | `sudo aa-complain PROFILE` | `sudo semanage permissive -a TYPE` |
| Fix files | Edit the path rule | `semanage fcontext`, `restorecon` |
| Load rules | `sudo apparmor_parser -r FILE` | `sudo semodule -i FILE.pp` |
| Suggest rules | `sudo aa-logprof` | `audit2allow` |

## Primary sources

- [`apparmor.d(5)`](https://manpages.debian.org/apparmor.d.5), and the [AppArmor wiki](https://gitlab.com/apparmor/apparmor/-/wikis/home)
- [Ubuntu security documentation: AppArmor](https://documentation.ubuntu.com/security/security-features/privilege-restriction/apparmor/)
- [Red Hat: Using SELinux](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/using_selinux/index)
- [The SELinux Notebook](https://github.com/SELinuxProject/selinux-notebook)
- [Kernel documentation: Linux Security Modules](https://docs.kernel.org/admin-guide/LSM/index.html)

```next
You no longer send the guard home. You read what it has written, and repair the sticker.
You are curious, and you count the failed logins on beans: 11,000. **In one night.** Most of them try `root`, `admin`, `test`. But 40 of them try `tom`. A common name, it stands in many lists of the attackers. Only: on beans, there really is a `tom`.
/linux/26-hardening/ | Hardening and audit
```
