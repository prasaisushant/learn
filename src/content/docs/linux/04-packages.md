---
title: Packages and updates
description: How apt and dpkg install, verify, hold and repair software on Ubuntu.
sidebar:
  order: 4
---

*Tested on Ubuntu 26.04.1 LTS with its default apt and dpkg.*

## Why this matters

A security fix is released and the dashboard says that every server is updated.
One server is still vulnerable. Someone held the package a year ago to avoid a
bug, so every upgrade since then skipped it without an error.

## Objectives

After this page you can:

- explain what dpkg does and what apt adds
- find which package owns a file, and check whether it was changed
- explain which version apt will choose, and why
- hold, pin and downgrade a package on purpose
- repair a broken source or an interrupted install

## Prerequisites

- [The shell and the command line](/linux/01-shell/)
- [Users and permissions](/linux/03-permissions/)

## Mental model

`dpkg` installs one `.deb` file and records what it did. `apt` works above it: it
downloads lists from repositories, picks versions, solves dependencies, and calls
`dpkg`.

```mermaid
flowchart LR
  S[Sources in /etc/apt] -->|apt update| L[Package lists]
  P[Pins and holds] --> C{Choose a version}
  L --> C
  C -->|apt install or upgrade| D[Download .deb files]
  D --> K[dpkg unpacks and configures]
  K --> DB[(dpkg database)]
```

`apt update` refreshes the lists and installs nothing. `apt upgrade` installs.

## In depth

### Everyday commands

| Task | Command |
| --- | --- |
| Refresh lists | `sudo apt update` |
| Upgrade installed packages | `sudo apt upgrade` |
| Allow removals to complete an upgrade | `sudo apt full-upgrade` |
| Install a version | `sudo apt install name=1.0` |
| Remove, keep configuration | `sudo apt remove name` |
| Remove with configuration | `sudo apt purge name` |
| Remove unused dependencies | `sudo apt autoremove` |

In scripts use `apt-get` and `apt-cache`. `apt` warns that its output may change.

### Sources

Ubuntu stores its sources in deb822 format in
`/etc/apt/sources.list.d/ubuntu.sources`. A third-party source looks like this:

```text
Types: deb
URIs: https://packages.example.com/apt
Suites: stable
Components: main
Signed-By: /etc/apt/keyrings/example.asc
```

`Signed-By` limits that key to this source. Repositories are trusted through
signatures on their index, and the index holds a checksum for each package.

### Asking dpkg

```console
$ dpkg -S /usr/bin/ssh
openssh-client: /usr/bin/ssh
$ dpkg -L hello-lab
/.
/etc
/etc/hello-lab.conf
/usr
/usr/bin
/usr/bin/hello-lab
$ sudo dpkg -V hello-lab
??5?????? c /etc/hello-lab.conf
```

`-S` finds the owner of a file, `-L` lists a package's files, and `-V` compares
files with recorded checksums. `5` means the checksum differs and `c` marks a
configuration file. No output means that nothing changed.

In `dpkg -l`, the first letters are the wanted and the actual state. `ii` is
installed. `rc` is removed with its configuration left behind.

### Configuration files

When you changed a configuration file and the new package also changes it, dpkg
asks which to keep. Without a terminal, choose in advance:

```console
$ sudo apt-get install -y -o Dpkg::Options::=--force-confold hello-lab
$ ls /etc/hello-lab*
/etc/hello-lab.conf
/etc/hello-lab.conf.dpkg-dist
```

Your file stays, and the new one is saved as `.dpkg-dist` for you to compare.

### Which version wins

```console
$ apt-cache policy hello-lab
hello-lab:
  Installed: (none)
  Candidate: 2.0
  Version table:
     2.0 500
        500 file:/srv/lab-repo ./ Packages
     1.0 500
        500 file:/srv/lab-repo ./ Packages
```

The candidate has the highest priority. Between equal priorities, the highest
version wins. 500 is the default and 100 is the installed version. A pin above
1000 allows a downgrade.

- **Hold:** `apt-mark hold name` stops any change to the package. List holds with `apt-mark showhold`.
- **Pin:** a file in `/etc/apt/preferences.d/` changes priorities.

### Automatic updates and restarts

`unattended-upgrades` installs security updates. A process that is already
running keeps using the old library until it restarts. On Ubuntu Server,
`needrestart` reports those services, and `/var/run/reboot-required` appears when a
reboot is needed.

### History

`/var/log/apt/history.log` records each command and `/var/log/dpkg.log` records
each step:

```console
$ tail -5 /var/log/apt/history.log
Start-Date: 2026-12-22  06:07:24
Commandline: apt-get install -y -o Dpkg::Options::=--force-confold hello-lab
Requested-By: student (1000)
Upgrade: hello-lab:amd64 (1.0, 2.0)
End-Date: 2026-12-22  06:07:28
```

### Snaps

Snaps are separate packages with their own store, updates and confinement.
`snap list` shows them, and `apt` does not manage their contents.

### When apt is stuck

**"Could not get lock".** Only one program may change packages at a time, so apt locks the database.
The message means that another one is working, often the automatic updates. See which, and wait:

```bash
ps aux | grep -E 'apt|dpkg|unattended'
```

`ps aux` lists all processes. Never delete the lock file. Two programs at once can damage the
database.

**An installation was interrupted.** A package can be unpacked but not configured yet. Finish the
job in this order:

```bash
sudo dpkg --configure -a             # configure what is only unpacked
sudo apt --fix-broken install        # install missing dependencies
```

**An update is installed, but the old code still runs.** A running program keeps the old library in
memory until it is restarted. `sudo lsof +L1` lists deleted files that are still open, and an old
library is one of them.

**Release a held package.** `apt-mark hold NAME` stops updates of a package, `apt-mark showhold` lists
the held ones, and `sudo apt-mark unhold NAME` releases it.

### What is in a package

A `.deb` file is an archive. You can look into it without installing it:

```console
$ apt-get download hello
$ dpkg-deb -I hello_*.deb
 new Debian package, version 2.0.
 Package: hello
 Version: 2.10-5build1
 Architecture: amd64
 Depends: libc6 (>= 2.38)
$ dpkg-deb -c hello_*.deb
-rwxr-xr-x root/root     26936 2026-02-02 20:44 ./usr/bin/hello
```

`-I` shows the information, and `-c` the files. A package can also contain scripts that run **as root**:

| Script | Runs |
| --- | --- |
| `preinst`, `postinst` | Before and after the installation, for example to create a user and start the service |
| `prerm`, `postrm` | Before and after the removal |

After the installation, they are in `/var/lib/dpkg/info/NAME.postinst` and so on. If an installation fails with
"installed post-installation script returned error exit status 1", read this script. It usually could not start the
service. `systemctl status NAME` shows the real error.

This is also why you should install packages only from sources that you trust.

### Who needs whom

```console
$ apt-cache depends curl
curl
  Depends: libcurl4t64
  Depends: libc6
  Depends: zlib1g
  Recommends: bash-completion
$ apt-cache rdepends --installed curl
curl
Reverse Depends:
  ubuntu-server
  dracut-network
```

`rdepends` looks in the other direction: who needs `curl`? Ask this before you remove something. `Recommends` are
also installed by default. `--no-install-recommends` leaves them out, which is common in containers.
`sudo apt-get -s remove NAME` (`-s` is simulate) shows what would happen, without doing it.

### Shared libraries

Most programs use code from separate files, the **shared libraries**. `ldd` shows which ones a program needs:

```console
$ ldconfig -p | grep libcurl
	libcurl.so.4 (libc6,x86-64) => /usr/lib/x86_64-linux-gnu/libcurl.so.4
	libcurl-gnutls.so.4 (libc6,x86-64) => /usr/lib/x86_64-linux-gnu/libcurl-gnutls.so.4
```

1. At the start, the **loader** looks for each library in its cache, `/etc/ld.so.cache`.
2. `ldconfig -p` prints this cache. `sudo ldconfig` builds it again from the directories in `/etc/ld.so.conf.d/`.
3. If one is missing, you see "error while loading shared libraries". Then search for the package with `apt-file search NAME` (install `apt-file` first and run `sudo apt-file update`), or run `sudo ldconfig` if you installed it yourself.

[How Linux fits together](/linux/21-how-linux-works/) has a lab for this error.

### Add a source from somebody else

Do it in this order. The names are examples:

```bash
sudo install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://packages.example.com/key.asc | sudo tee /etc/apt/keyrings/example.asc > /dev/null
sudo nano /etc/apt/sources.list.d/example.sources
sudo apt update
apt-cache policy NAME
```

1. The key comes over HTTPS from the vendor. Compare its fingerprint with the one in their documentation: `gpg --show-keys --with-fingerprint FILE`.
2. The third step writes the text from [Sources](#sources), with `Signed-By`.
3. `apt-cache policy` shows from which source the package comes. This is important when Ubuntu has a package with the same name.

Old guides use `apt-key add`. Such a key was trusted for **all** sources. The command does not exist any more.

### Programs that are not from a package

- Software that you build or copy yourself belongs in `/usr/local` or `/opt`. `/usr/bin` belongs to the packages. `/usr/local/bin` comes first in the `PATH`.
- `update-alternatives` decides between several programs for the same job. `update-alternatives --display editor` shows the choice, and `sudo update-alternatives --config editor` changes it.
- For Python, use a virtual environment (`python3 -m venv DIR`). `pip` refuses to change the system Python with "externally-managed-environment", because Ubuntu's own tools need it.

### The same on Red Hat systems

RHEL, Rocky, Alma, Fedora and Amazon Linux use `.rpm` files. The ideas are the same:

| Task | Ubuntu, Debian | Red Hat |
| --- | --- | --- |
| Install | `apt install NAME` | `dnf install NAME` |
| Update everything | `apt update && apt upgrade` | `dnf upgrade` |
| Search | `apt search WORD` | `dnf search WORD` |
| Which package owns a file? | `dpkg -S FILE` | `rpm -qf FILE` |
| Files of a package | `dpkg -L NAME` | `rpm -ql NAME` |
| Changed files | `dpkg -V NAME` | `rpm -V NAME` |
| Installed packages | `dpkg -l` | `rpm -qa` |
| Package for a missing file | `apt-file search FILE` | `dnf provides FILE` |
| Undo a transaction | By hand | `dnf history undo ID` |
| Sources | `/etc/apt/sources.list.d/` | `/etc/yum.repos.d/` |

Some service names are different too: `apache2` is `httpd` there, and `ssh.service` is `sshd.service`. *(The
Red Hat commands come from its documentation. They were not run for these notes.)*

## Worked example

**Problem:** `curl` behaves strangely on one server. Was it changed?

1. Which file runs? `type -a curl`. An extra copy in `/usr/local/bin` comes first in `PATH` and does not belong to a package.
2. Who owns it? `dpkg -S "$(command -v curl)"`. "No path found" means that apt did not install it.
3. Is the packaged file intact? `dpkg -V curl`. No output means yes.
4. What changed recently? `grep -A4 curl /var/log/apt/history.log`.

Each step rules out one cause before the next. `dpkg -V` finds accidents. It is
not proof against an attacker, who could change the recorded checksums as well.

## Demo lab

Files are in
[`labs/linux/04-packages`](https://github.com/prasaisushant/learn/tree/main/labs/linux/04-packages).
The setup script builds a tiny package in two versions and a local repository.

1. `sudo ./setup.sh`. Expected: `Local repository ready with hello-lab 1.0 and 2.0`.
2. `apt-cache policy hello-lab`. Expected: candidate 2.0.
3. Install the old version: `sudo apt-get install -y hello-lab=1.0`, then run
   `hello-lab`. Expected: `hello-lab 1.0`.
4. Change the configuration with `echo greeting=mine | sudo tee /etc/hello-lab.conf`,
   then run `sudo dpkg -V hello-lab`. Expected: a line with `5` and `c`.
5. Upgrade with `--force-confold` as above. Expected: a `.dpkg-dist` file.
6. `sudo apt-get remove -y hello-lab; dpkg -l hello-lab | tail -1`. Expected: a line starting with `rc`.
7. `sudo ./teardown.sh`.

## Exercises

**Recall**

1. What is the difference between `apt update` and `apt upgrade`?
2. What does `rc` mean in `dpkg -l`?
3. What is the default priority of a repository version?

**Apply**

4. Find the package that owns `/etc/ssh/sshd_config`.
5. List every held package.
6. Show which versions of `openssh-server` are available and which will be chosen.

**Troubleshoot**

7. apt says "Could not get lock /var/lib/dpkg/lock-frontend". What do you do?
8. An install was interrupted, and apt now refuses to run. What do you run?
9. A security update is installed, but a scanner says the running service is still vulnerable. Why?

**Design**

10. How would you roll out updates to 200 servers?
11. When is a pin better than a hold?
12. What do you check before adding a third-party repository?

<details>
<summary>Solutions</summary>

1. `update` refreshes the lists. `upgrade` installs newer versions.
2. Removed, but configuration files remain.
3. 500
4. `dpkg -S /etc/ssh/sshd_config`. It may say no path found, because a package script can create the file. Then `grep -l sshd_config /var/lib/dpkg/info/*` helps.
5. `apt-mark showhold`
6. `apt-cache policy openssh-server`
7. Another package process is running, often automatic updates. Find it with `ps aux | grep -E 'apt|dpkg|unattended'` and wait. Do not delete the lock file.
8. `sudo dpkg --configure -a`, then `sudo apt --fix-broken install`.
9. The process still uses the old library in memory. Restart the service. `sudo lsof +L1` shows deleted libraries that are still in use.
10. A fixed snapshot or mirror, a test group first, then batches, health checks between batches, restarts included, and a way back.
11. When you want a version range or a preferred source, and still want fixes inside it. A hold blocks everything.
12. Who runs it, its signing key, `Signed-By`, which packages it could replace, how it is updated, and whether a pin should limit it.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "`apt update` shows an error about a repository, and
`hello-lab` stays on 1.0 even though 2.0 was released."

Finish with a clean `apt update` and version 2.0 installed.

<details>
<summary>Solution</summary>

There are three causes.

1. A source points to a directory that does not exist. `grep -rn tools-repo /etc/apt` finds `/etc/apt/sources.list.d/tools.sources`. Remove it.
2. `apt-cache policy hello-lab` shows candidate 1.0 with priority 1001, so a pin exists. `grep -rl hello-lab /etc/apt` finds `/etc/apt/preferences.d/99-lab`. Remove it.
3. `apt-mark showhold` lists `hello-lab`. Run `sudo apt-mark unhold hello-lab`.

Then `sudo apt-get update && sudo apt-get install hello-lab`, and check with
`hello-lab`. Before removing a hold on a real server, find out why it was set.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which tool finds and installs the dependencies of a package?
- `dpkg`
+ `apt`
- `tar`
! `dpkg` only checks them and stops if they are missing.

? Type the command that lists the files of the installed package `nginx`.
= dpkg -L nginx
= dpkg --listfiles nginx
! `dpkg -S PATH` answers the opposite question.

? `dpkg -V` prints a `5` for a file. What does it mean?
- Five errors were found
+ The content differs from the packaged version
- The file has mode 5
! The checksum is different from the recorded one.

? Type the command that shows which version of `curl` apt would install, and from where.
= apt-cache policy curl
= apt policy curl
! "Candidate" is the version that apt chooses.

? From which pin priority on does apt downgrade a package?
- 100
- 500
- 990
+ Above 1000
! Lower priorities never replace an installed newer version.

? What is left after `apt remove nginx`?
- Nothing
+ Its configuration files
- Its programs
! `apt purge` deletes the configuration too.

? What does `apt-mark hold NAME` do?
+ Keeps the package at its version
- Downloads it without installing
- Marks it for deletion
! Upgrades skip it until you run `apt-mark unhold`.

? What is the purpose of `Signed-By` in a repository file?
- It encrypts the download
- It makes downloads faster
+ It limits which key can sign this repository
! Without it, a key for one source could vouch for packages of another.

? An installation was interrupted. Which command finishes the open configuration?
- `apt update`
+ `dpkg --configure -a`
- `apt autoremove`
- `dpkg -L`
! After it, `apt-get -f install` repairs missing dependencies.

? What does the file `/var/run/reboot-required` tell you?
- The server crashed
- The disk is full
+ An installed update needs a reboot
! It is common after a kernel update.
```

## Common mistakes

- **Deleting lock files.** Two package processes can damage the database.
- **Mixing releases in the sources.** It leads to dependency conflicts that are hard to undo.
- **"Updated means fixed."** Running processes keep the old code until they restart.
- **Piping a script from the internet into a root shell.** Read it first, and prefer a signed repository.

## In production

- **Containers:** run `apt-get update` and `apt-get install` in the same image layer, or the cached list goes stale. Remove `/var/lib/apt/lists` in that layer too.
- **Kubernetes:** `kubelet` and `kubeadm` are normally held, because their versions must change in a set order.
- **Cloud:** build updated machine images and replace servers, instead of patching each one by hand.

## Oral questions

1. *apt or dpkg: who does what?* Strong answer: repository, solver and download against unpack, configure and record.
2. *Why did this package not upgrade?* Strong answer: hold, pin, phased update, missing dependency or stale list, with the command for each.
3. *How does apt know a package is genuine?* Strong answer: signed index, checksums, limited keys.
4. *How do you roll back?* Strong answer: an exact version if it is still available, data and configuration changes, and why a snapshot or image is safer.
5. *How do you patch a library used by many services?* Strong answer: update, find processes that use the old file, restart in order.

## Cheat sheet

| Task | Command |
| --- | --- |
| Who owns this file? | `dpkg -S PATH` |
| Files in a package | `dpkg -L NAME` |
| Changed files | `sudo dpkg -V NAME` |
| Candidate and sources | `apt-cache policy NAME` |
| Holds | `apt-mark showhold` |
| Upgradable packages | `apt list --upgradable` |
| Repair | `sudo dpkg --configure -a`, `sudo apt --fix-broken install` |
| History | `less /var/log/apt/history.log` |

## Primary sources

- `man 8 apt`, `man 8 apt-get`, `man 8 apt-mark`, `man 1 dpkg`, `man 1 dpkg-query`
- [`apt_preferences(5)`](https://manpages.debian.org/apt_preferences.5): priorities and pins
- [`sources.list(5)`](https://manpages.debian.org/sources.list.5): the deb822 format
- [Ubuntu Server documentation: package management](https://documentation.ubuntu.com/server/how-to/software/package-management/)
