---
title: Packages and updates
description: How apt and dpkg install, verify, hold and repair software on Ubuntu.
sidebar:
  order: 4
---

*Tested on Ubuntu 26.04.1 LTS with its default apt and dpkg.*

```story
214 packages can be updated. One of them cannot.
Next to it stands the word `hold`. Tom did this one year ago, because of a small problem with the printer. The printer was thrown away long ago. The sign is still there.
Since then, every update has walked past this one package. Without an error, and only with one small line that nobody reads. You will learn to read it on this page.
```

```guess
? You run `sudo apt update`. How many programs on your machine are new afterwards?
- All of them
- Only those with security holes
+ None
! `update` only brings the new **catalogue**. The programs change with `upgrade`. More than one person has typed only the first command for years and felt safe.
```

## The basics first

Installing software on Linux is like ordering from a catalogue. You never drive to a factory yourself:

```scene
title From the catalogue to the program
y person 0,0.6 "You" "apt install htop"
a list 36,0.6 "apt" "has the catalogue"
r cloud 100,0 "Repository" "the warehouse"
d parcel 100,1.4 "dpkg" "the fitter"
y -- a
a -- r
a -- d
step `apt update`: apt fetches the newest **catalogue** from the warehouse. Nothing is installed. | r>a "catalogue" blue | hi a
step `apt install htop`: apt looks into the catalogue. What does `htop` need so that it works? | y>a "htop, please" blue | hi a
step It orders `htop` and everything that belongs to it. | r>a "parcels" orange | hi r
step It checks the parcels against the **sealed** catalogue. Are they really from Ubuntu? | | hi a
step `dpkg` unpacks them, puts each file into its place, and writes down where everything went. | a>d "install" green | hi d
```

You need four commands for the beginning:

| You want | You type |
| --- | --- |
| Get the new catalogue | `sudo apt update` |
| Bring all programs up to date | `sudo apt upgrade` |
| Install something | `sudo apt install NAME` |
| Get rid of it | `sudo apt remove NAME` |

:::tip[First visit?]
Read until [Sources](#sources-where-packages-come-from). Then you can work with packages. The rest helps you on the day when `apt` says no.
:::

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
- go back to an older version, and keep it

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

`apt update` refreshes the lists and installs nothing. `apt upgrade` installs the newest versions **inside the same Ubuntu release**. To move to the next release, for example from 24.04 to 26.04, there is another command: `sudo do-release-upgrade`. Make a backup or a snapshot first.

## In depth

### What a package manager does for you

Without packages, you would download a program from a website, search for the ten libraries that it needs, copy everything to the right places, and do it again for each update.

In plain words, `apt` is like an app store for the whole system. It knows a catalogue, fetches the program and all that it needs, checks that nobody changed it on the way, and can remove it again. There are two layers:

| Tool | Job |
| --- | --- |
| `apt` (and `apt-get`, `apt-cache`) | Catalogue, dependencies, downloads |
| `dpkg` | Unpacks one single `.deb` file, and remembers which file belongs to which package |

`apt` calls `dpkg` in the end. If you install a file with `dpkg -i app.deb`, nobody fetches the dependencies. Use `sudo apt install ./app.deb` instead (the `./` is important).


### Everyday commands

| Task | Command |
| --- | --- |
| Load the newest catalogue | `sudo apt update` |
| Install | `sudo apt install NAME` |
| Upgrade installed packages | `sudo apt upgrade` |
| The same, and also remove packages if needed | `sudo apt full-upgrade` |
| Install a certain version | `sudo apt install NAME=1.0` |
| Remove, keep configuration | `sudo apt remove NAME` |
| Remove with configuration | `sudo apt purge NAME` |
| Remove dependencies that nobody needs | `sudo apt autoremove` |
| Search, show details | `apt search WORD`, `apt show NAME` |
| What could be upgraded? | `apt list --upgradable` |
| Only show what would happen | `apt-get -s upgrade` |

**What `apt update` prints.** One line for each catalogue:

```console
$ sudo apt-get update
Get:10 http://archive.ubuntu.com/ubuntu resolute-updates/universe amd64 Components [209 kB]
Get:11 http://archive.ubuntu.com/ubuntu resolute-backports/universe amd64 Components [1060 B]
Fetched 2746 kB in 11s (250 kB/s)
Reading package lists...
```

| Word | Meaning |
| --- | --- |
| `Get` | There is a new catalogue, and it was loaded |
| `Hit` | Nothing new since the last time |
| `Ign` | Not there, but not needed |
| `Err` | Failed. **Read this line.** The list of this source is now old |

**What `apt install` prints** (shortened):

```console
$ sudo apt install -y tree
Fetched 53.5 kB in 1s (68.1 kB/s)
Selecting previously unselected package tree.
Preparing to unpack .../tree_2.3.1-1_amd64.deb ...
Unpacking tree (2.3.1-1) ...
Setting up tree (2.3.1-1) ...
Processing triggers for man-db (2.13.1-1build1) ...
...
No services need to be restarted.
```

`Unpacking` copies the files, and `Setting up` runs the configuration. If an installation breaks, look which of the two words was last. **Triggers** are work for other packages, here the list of manual pages. The end says whether a running service still uses old files and should be restarted. A summary such as `0 upgraded, 0 newly installed, 0 to remove and 9 not upgraded` tells you what changes: read the number before **to remove** each time, before you say yes.

**How does `autoremove` know that nobody needs a package?** apt marks each package. What you install by name is **manual**. What came only as a dependency is **automatic**. When no manual package needs an automatic one any more, it may go.

```console
$ apt-mark showmanual tree
tree
```

`apt-mark showmanual` lists all manual packages. If `autoremove` wants to delete something that you need, protect it: `sudo apt-mark manual NAME`.

**`update` and `upgrade` are different.** `update` only loads the new catalogue and changes no program. `upgrade` installs. If you forget `update`, apt works with an old catalogue, and you get "404 Not Found", because the old file is no longer on the server.

```console
$ apt list --upgradable
Listing...
bpftool/resolute-updates 7.7.0+7.0.0-56.56 amd64 [upgradable from: 7.7.0+7.0.0-48.48]
liberror-perl/resolute-updates,resolute-security 0.17030-1ubuntu0.26.04.1 all [upgradable from: 0.17030-1]
```

Name, then where the new version comes from, the new version, the architecture, and the installed version. `resolute` is the code name of Ubuntu 26.04. `resolute-security` in the second line means that it is a security update.

In scripts use `apt-get` and `apt-cache`. `apt` warns that its output may change. For a script without questions: `sudo DEBIAN_FRONTEND=noninteractive apt-get install -y NAME`.

```boxes
title update and upgrade are two steps
row sudo apt update
seg the catalogue | is new | blue
seg your programs | are still old | gray
row sudo apt upgrade
seg the catalogue | stays as it is | gray
seg your programs | are new | green
```

**Check a download by hand.** apt checks its packages itself. But if you load a file from a website, such as an installation image, you do it yourself. There are two questions, and each needs its own command:

1. **Is the file complete and unchanged?** The website offers a list of checksums. `sha256sum -c` compares your files with it.
2. **Is the list itself real?** An attacker who can replace the file can also replace the list. So the maker signs the list. `gpg --verify` checks the signature.

```bash
gpg --import maker-key.asc                      # the public key of the maker, once
gpg --verify SHA256SUMS.gpg SHA256SUMS          # is the list from the maker?
sha256sum -c --ignore-missing SHA256SUMS        # does my file match the list?
```

`--ignore-missing` skips the files of the list that you did not download. The answer looks like this:

```console
$ sha256sum -c SHA256SUMS
a.txt: OK
b.txt: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
```

Compare the fingerprint of the key with the one on the website of the maker. A signature with an unknown key proves nothing.

**Space for downloads.** Downloaded `.deb` files go to `/var/cache/apt/archives`. `apt` deletes them after a successful installation, but `apt-get` keeps them. `sudo apt clean` deletes them all. `sudo apt autoclean` deletes only those that can no longer be downloaded.

**Who repairs what?** The free security updates cover the part `main` of the archive completely. The big part `universe` is cared for by the community. Many repairs for it come only through **Ubuntu Pro** (`esm-apps`), which is free for a few private machines. That is the meaning of the message `Get more security updates through Ubuntu Pro with 'esm-apps' enabled`. `pro security-status --esm-apps` lists the packages. You can sign up (`sudo pro attach`), remove the package, or accept the risk knowingly.

**Which release is this?** Package sources use the nickname of the release, for example `noble`:

```console
$ lsb_release -cs
resolute
```

`resolute` is 26.04, `noble` is 24.04, and `jammy` is 22.04. The same name is in `/etc/os-release` as `VERSION_CODENAME`.

**No direct way to the internet: a proxy for apt.** Create a file such as `/etc/apt/apt.conf.d/80proxy`:

```text
Acquire::http::Proxy "http://proxy.lan:3128";
Acquire::https::Proxy "http://proxy.lan:3128";
```

This counts always, also for the automatic updates. A variable in your shell does not.

**`NO_PUBKEY`, although the key is there.** apt loads the lists and checks them as a user without rights, `_apt`. If the key file has mode 600, this user cannot read it. Give it mode 644, and the directory 755.

**Other checksums.** `sha512sum` works like `sha256sum`, only with a longer number. `md5sum` still finds a damaged copy. But an attacker can make another file with the same MD5 number, so do not use it for safety.

**A checksum with a secret: HMAC.** A checksum says "the file did not change". But who made it? If two sides share a secret word, they put it into the calculation. Then the number also says "it comes from somebody who knows the word". Many web services sign their messages in this way:

```console
$ echo -n text | openssl dgst -sha256 -hmac KEY
SHA2-256(stdin)= dff3c723b9589f1d0df2bc33be08d3a3f03885b5c77ad99da501283c4279151b
```

(In real life, the secret does not belong on the command line, because `ps` shows it.)

| Command | What it does |
| --- | --- |
| `apt changelog NAME` | What does the waiting version change? With the CVE numbers, before you install it |
| `sudo apt-get -d upgrade` | Only load everything now, and install it later, for example at night. Red Hat: `sudo dnf upgrade --downloadonly` |

**`purge` can delete your data. Make a backup first.** What happens depends on the package. Its own script decides:

| Command | What happens to the databases |
| --- | --- |
| `sudo apt purge mysql-server` | It **asks** whether it should remove them. The default is no: `/var/lib/mysql` stays, and for a really clean start you delete this directory yourself |
| `sudo apt purge postgresql-18` | It also asks, but the default is **yes**: all databases are deleted |

In a script, nobody is asked, and the default counts. If you want to keep the data, use `apt remove`, not `purge`.

### Sources: where packages come from

Ubuntu's own sources are in `/etc/apt/sources.list.d/ubuntu.sources`. Each other source has its own file there:

```text
Types: deb
URIs: https://packages.example.com/apt
Suites: stable
Components: main
Signed-By: /etc/apt/keyrings/example.asc
```

| Line | Meaning |
| --- | --- |
| `Types` | `deb` for finished packages, `deb-src` for source code |
| `URIs` | The address |
| `Suites` | Which version. Ubuntu uses `resolute`, `resolute-updates`, `resolute-security` |
| `Components` | Ubuntu: `main` (supported by Canonical), `universe` (by the community), `restricted` (drivers), `multiverse` (not free) |
| `Signed-By` | The key for **this** source. No other key is accepted here, and this key is not accepted for other sources |

Older files (`sources.list`) write the same in one line: `deb [signed-by=/etc/apt/keyrings/example.asc] https://packages.example.com/apt stable main`.

**Why you can trust a download.** Three words first:

- A **checksum** is a short code that is calculated from a file. If one byte of the file changes, the code is different.
- A **signature** is made with a **private key**, which only the maker has. Everybody can check it with the matching **public key**.
- A **fingerprint** is a short form of a key, so that people can compare two keys.

Together they make a chain:

1. The maker signs the file `Release` with a private key. You have the public key.
2. `Release` contains checksums of the catalogues.
3. The catalogue contains the checksum of each package.

If somebody changes one byte on the way, one step does not fit, and apt refuses. This is why "The following signatures couldn't be verified" is a serious message. Find the right key, and do not switch the check off.

```scene
title The chain of trust: each link checks the next one
k key 0,0.6 "Key" "on your disk"
r passport 34,0.6 "Release" "signed"
c list 67,0.6 "Catalogue" "checksums"
p parcel 100,0.6 "Package" "htop.deb"
k>r "seal ok?" green
r>c
c>p
```

```fact
The way of a package through the internet does not have to be safe.
The seal is on the list, not on the road. And the list knows the fingerprint of every single parcel. If somebody changes one single byte on the way, the check fails and `apt` refuses.
```

**The four side doors of a release:**

| Ending | What comes from there |
| --- | --- |
| `-security` | Repairs for security. Always on |
| `-updates` | Tested repairs for other faults |
| `-backports` | Newer versions from later releases. They are only taken when you ask for them |
| `-proposed` | Still being tested. Not for production |

**`Hash Sum mismatch`** means that the list does not fit the signed checksum, so apt refuses it. Usually, this is harmless: the mirror is just being updated, or a proxy gives you an old file. Wait some minutes and try again. If it stays, empty `/var/lib/apt/lists`, or take another mirror.

### Asking dpkg

| Command | Question |
| --- | --- |
| `dpkg -l` | What is installed? |
| `dpkg -L NAME` | Which files belong to this package? |
| `dpkg -S /path/file` | Which package does this file belong to? |
| `dpkg -s NAME` | Status and description |
| `dpkg -V NAME` | Were files of the package changed? |

```console
$ dpkg -l curl openssh-server
+-- Desired=Unknown/Install/Remove/Purge/Hold
|+- Status=Not/Inst/Conf-files/Unpacked/halF-conf/Half-inst/trig-aWait/Trig-pend
||+ Err?=(none)/Reinst-required (Status,Err: uppercase=bad)
||| Name           Version             Architecture Description
+++-==============-===================-============-=================================
ii  curl           8.18.0-1ubuntu2.9   amd64        command line tool for transferring data with URL syntax
ii  openssh-server 1:10.2p1-2ubuntu3.8 amd64        secure shell (SSH) server, for secure access
```

The first three lines are a legend. Each one draws a line down to one letter at the beginning of the packages, and the big letters in the words are the short forms. The **first** letter is what you want, the **second** what it is, and a third one appears only for errors:

| Letters | Meaning |
| --- | --- |
| `ii` | You want it installed, and it is. Everything is fine |
| `rc` | Removed, but the configuration files are still there. `purge` removes them |
| `hi` | Installed, and held at this version |
| `iU` | Unpacked, but not configured. The installation was interrupted |
| `iF` | The configuration failed. The post-installation script had an error |
| `un` | Not installed |

To find all packages that are not fine: `dpkg -l | grep -vE '^(ii|rc|hi)'`, or shorter `sudo dpkg --audit`.

**A version number** such as `1:10.2p1-2ubuntu3.8` has parts: `1:` is the epoch, which wins over everything after it. `10.2p1` is the version of the program. `2` is how often Debian packed it, and `ubuntu3.8` how often Ubuntu did. Ubuntu puts security fixes into the **old** version and only changes the last part. So a scanner that says "10.2 is unsafe" can be wrong.

```console
$ dpkg -S /usr/bin/ssh
openssh-client: /usr/bin/ssh
$ sudo dpkg -V hello-lab
??5?????? c /etc/hello-lab.conf
```

`-V` prints nothing if all files are as they came. In a line, there is one position for each test. dpkg knows only the content, so only the third position is used: `5` means that the checksum is different, and `?` that this was not tested. `c` marks a
configuration file, where a change is normal.

### Configuration files

You changed `/etc/hello-lab.conf`. Then a new version of the package brings a new version of this file. Which one should win? dpkg does not know, so it asks:

| Answer | Means |
| --- | --- |
| `N` (default) or `O` | Keep yours. The new one is saved beside it as `.dpkg-dist` |
| `Y` or `I` | Take the new one. Yours is saved as `.dpkg-old` |
| `D` | Show the difference |

If you never changed the file, dpkg replaces it without a question.

Without a terminal, for example in a script, choose in advance:

```console
$ sudo apt-get install -y -o Dpkg::Options::=--force-confold hello-lab
$ ls /etc/hello-lab*
/etc/hello-lab.conf
/etc/hello-lab.conf.dpkg-dist
```

`-o` sets one option of apt for this run only. `Dpkg::Options::=...` means "give this on to dpkg".

`--force-confold` keeps the old one, and `--force-confnew` takes the new one. Your file stays here, and the new one is saved for you to compare: `diff -u /etc/hello-lab.conf /etc/hello-lab.conf.dpkg-dist`. After a large upgrade, search for such files, because they may contain new settings that you need:

```bash
sudo find /etc -name '*.dpkg-*' -o -name '*.ucf-*'
```

**A deleted configuration file stays away.** If you delete a file in `/etc`, dpkg takes this as your decision. Even `--reinstall` does not bring it back. Ask for it:

```bash
sudo apt install --reinstall -o Dpkg::Options::="--force-confmiss" nginx-common
```

**Answer the questions again.** Some packages ask you something during the installation. `sudo dpkg-reconfigure tzdata` asks again, here for the time zone, and uses the new answers.

**The database of dpkg is damaged.** All that dpkg knows is in `/var/lib/dpkg/status`. The copy before the last change is `/var/lib/dpkg/status-old`. Older ones are in `/var/backups`, with names such as `dpkg.status.0`. First save the broken file, then copy a good one to its place.

**Do not run `apt install` while this file is empty.** dpkg would believe that nothing is installed. And the copy is a little old. So after you have copied it, look into `/var/log/dpkg.log`: which packages were changed since then? Run `sudo dpkg --audit` and `sudo apt --fix-broken install`, and install these packages again with `sudo apt install --reinstall NAME`.

### Which version wins

You can also give points to a source yourself. Such a rule is called a **pin**, and it is explained below.

```bars
title Who has the highest number? The source with the most points wins
Ubuntu | 50 | 500 | blue
A foreign source, pinned | 10 | 100 | gray
nginx from its maker, pinned | 90 | 900 | green
```

Several sources can have the same package. `apt-cache policy` shows them, and what apt would choose:

```console
$ apt-cache policy curl
curl:
  Installed: 8.18.0-1ubuntu2.9
  Candidate: 8.18.0-1ubuntu2.9
  Version table:
 *** 8.18.0-1ubuntu2.9 500
        500 http://archive.ubuntu.com/ubuntu resolute-updates/main amd64 Packages
        500 http://security.ubuntu.com/ubuntu resolute-security/main amd64 Packages
        100 /var/lib/dpkg/status
     8.18.0-1ubuntu2 500
        500 http://archive.ubuntu.com/ubuntu resolute/main amd64 Packages
```

| Part | Meaning |
| --- | --- |
| `Installed` | What you have, or `(none)` |
| `Candidate` | What `apt install` would take |
| `***` | The installed version |
| `500` after a version | Its priority |
| The lines below | Where this version exists, each with its own priority. `/var/lib/dpkg/status` is your own machine |

The candidate has the highest priority. Between equal priorities, the highest version wins.

| Priority | Meaning |
| --- | --- |
| 500 | A normal source |
| 100 | The installed version, and sources such as `backports` |
| Below 0 | Never install |
| 990 | A source that you prefer with `APT::Default-Release` |
| 1000 or more | Install it even if it is **older** than what you have |

**Hold and pin:**

- `sudo apt-mark hold NAME` stops any change to the package. `apt-mark showhold` lists the holds, and `sudo apt-mark unhold NAME` releases it.
- A **pin** is a file in `/etc/apt/preferences.d/` that changes priorities. This takes only packages of nginx from the nginx source, and nothing else:

```text
Package: *
Pin: origin packages.example.com
Pin-Priority: 100

Package: nginx*
Pin: origin packages.example.com
Pin-Priority: 900
```

Read it as two rules. Each one has three lines: `Package` says which packages, where `*` means any text. `Pin: origin` says from which server. `Pin-Priority` gives the number.

1. All packages from this source get 100. Ubuntu's own packages have 500, so Ubuntu wins.
2. Packages whose name begins with `nginx` get 900 from this source. That is more than 500, so here the source wins.

Any number between the ones in the table works as well: only which one is **higher** counts, and whether it is below 0 or at least 1000.

**Pin a version.** A pin can also name a range of versions. This keeps `nginx` on 1.28, and still takes every repair **inside** 1.28:

```text
Package: nginx*
Pin: version 1.28.*
Pin-Priority: 900
```

`*` means "any text". A version 1.30 keeps the normal 500, so 1.28 wins with 900. A **hold** is stricter: it also blocks the repairs. `apt-cache policy nginx` shows whether the rule works.

**How do you notice a hold?** Look at the last lines of an update:

```console
$ sudo apt upgrade
...
Not upgrading:
  liberror-perl

Summary:
  Upgrading: 8, Installing: 8, Removing: 0, Not Upgrading: 1
```

There is a new version of `liberror-perl`, but it stands under "Not upgrading". One reason can be a hold, which somebody set and forgot. `apt-mark showhold` tells you. In the café, that is a good question to ask about everything that Tom has set up.

### Go back to an older version

An update made things worse. On Ubuntu 26.04, `apt history-list` shows the changes with their numbers, and `sudo apt history-undo ID` takes one back, if the old version is still available. By hand, it goes like this:

1. **What changed?** `tail -20 /var/log/apt/history.log` shows the old and the new version: `Upgrade: hello-lab:amd64 (1.0, 2.0)`.
2. **Is the old version still available?** `apt-cache policy NAME` lists all versions. The archive normally keeps the first version of the release and the newest one. The ones between are only in `/var/cache/apt/archives/`, if you did not clean it.
3. **Install it:** `sudo apt install NAME=1.0`. apt says that this is a downgrade, and asks.
4. **Hold it:** `sudo apt-mark hold NAME`, or tonight's automatic update brings the new version back.

The program is old again, but its **data and configuration** are not. A new version may have changed the format of its database. Makers do not test downgrades. So before a risky update, take a snapshot of the machine and a backup.

**Undo a whole step.** apt in Ubuntu 26.04 keeps a history of its actions and can reverse one:

```console
$ apt history-list
...
34  apt-get -o DPkg::Lock... 2026-12-23  04:54:09   Install   75
35  apt-get -o DPkg::Lock... 2026-12-23  05:29:20   Install   13
```

The columns are: number, command, date and time, what was done, and how many packages. `apt history-info 35` shows every package of this step, and who did it. `sudo apt history-undo 35` turns it back: here it would remove the 13 packages again.

It has limits. The old versions must still be available. Your data and changed configuration files are not turned back.

### Automatic updates and restarts

```guess
? A hole in a library was closed last night by an automatic update. The web server uses this library and has been running for 90 days. Is the web server safe now?
- Yes, the update was installed
+ No, not before it is restarted
- Yes, after some minutes
! The web server loaded the old library into memory 90 days ago, and it still works with this old copy. The new file lies on the disk and helps nobody. Do you recognise the ghost from the page [Files and links](/linux/02-files/)? It is the same one.
```

`unattended-upgrades` installs security updates every day by itself. Its settings are in `/etc/apt/apt.conf.d/50unattended-upgrades`, and its log is in `/var/log/unattended-upgrades/`. Two timers (alarm clocks of systemd, see [Logs and scheduled jobs](/linux/08-logs/#systemd-timers)) start the work: `apt-daily.timer` loads the catalogue, and `apt-daily-upgrade.timer` installs.

**An update is not finished when the files are new.** A program that is already running keeps the old library in memory, with the old hole, until it restarts.

| Question | Answer |
| --- | --- |
| Which services need a restart? | `sudo needrestart -r l` lists them, or prints `No services need to be restarted.` On Ubuntu Server, it also runs after each `apt` |
| Must the machine restart? | The file `/var/run/reboot-required` exists. A new kernel always needs this |
| Which processes still use deleted files? | `sudo lsof +L1` |


**"The following upgrades have been deferred due to phasing".** Ubuntu gives a new version first to a small part of all machines, and to more of them each day. If many report errors, it stops. So your machine waits some days for its turn. This is no error. Security updates are not phased.

**The two files.** `/etc/apt/apt.conf.d/20auto-upgrades` switches the daily run on:

```text
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
```

`1` means "every day", and `0` means "off". In `50unattended-upgrades` you decide the details:

| Line | Effect |
| --- | --- |
| `Unattended-Upgrade::Allowed-Origins { ... };` | From which sources updates may come. Usually only the security ones |
| `Unattended-Upgrade::Package-Blacklist { "postgresql-16"; };` | Never touch these packages |
| `Unattended-Upgrade::Automatic-Reboot "true";` | Restart by itself if it is needed. The default is **no** |
| `Unattended-Upgrade::Automatic-Reboot-Time "03:30";` | At this time |

`sudo unattended-upgrade --dry-run --debug` shows what would happen.

**No new kernel ever comes?** Each version of the kernel is a package of its own. A **metapackage**, an almost empty package that only depends on others, always asks for the newest one. It is called `linux-generic`. If somebody removed it, the old kernel stays forever, with all its holes. `sudo apt install linux-generic` brings it back. Ubuntu LTS has two series, GA and HWE: [the first page](/linux/28-what-is-linux/#which-version-lts-and-interim) explains them.

**The step to the next release.** `sudo do-release-upgrade` goes from one LTS to the next. It says `No new release found` until the first point release is out: from 24.04 to 26.04 only when 26.04.1 exists. `/etc/update-manager/release-upgrades` with `Prompt=lts` means that only LTS versions are offered. `-d` forces the early step. Use it only on a test machine. A release after its end of life moves to `old-releases.ubuntu.com`; write this address into the sources before you upgrade.

**How to write a source in `Allowed-Origins`.** The form is `"ORIGIN:ARCHIVE";`. Both words are in the output of `apt policy`:

```console
$ apt policy | grep o=
     release v=26.04,o=Ubuntu,a=resolute-security,n=resolute,l=Ubuntu,c=multiverse,b=amd64
```

`o=` is the origin, and `a=` the archive. So this source is `"Ubuntu:resolute-security";`. For the packages of another maker, add a line of the same kind, for example `"Docker:${distro_codename}";`.

**The name of a kernel.** In `7.0.0-48-generic`, `7.0.0` is the version of the kernel, `48` is the number of Ubuntu's own build, and `generic` is the kind. Others are `aws` or `lowlatency`.

**After an upgrade of the release**, sources of other makers are switched off: `Enabled: no` in a `.sources` file, or a `#` in front of the line in a `.list` file. Look whether the maker supports the new release. Then write the new nickname, switch the source on, and run `sudo apt update`.

### History: what was installed, when, and by whom?

This is the first place to look when something is broken "since this morning".

```console
$ tail -5 /var/log/apt/history.log
Start-Date: 2026-12-22  06:07:24
Commandline: apt-get install -y -o Dpkg::Options::=--force-confold hello-lab
Requested-By: student (1000)
Upgrade: hello-lab:amd64 (1.0, 2.0)
End-Date: 2026-12-22  06:07:28
```

| Line | Meaning |
| --- | --- |
| `Commandline` | What was typed. `/usr/bin/unattended-upgrade` means the automatic update |
| `Requested-By` | The user behind `sudo`, with the number |
| `Upgrade` | Package, and in the brackets the old and the new version. Other words are `Install`, `Remove`, `Purge`, `Downgrade` |

`/var/log/dpkg.log` has one line for each step of each package:

```console
$ tail -3 /var/log/dpkg.log
2026-12-23 03:15:54 trigproc man-db:amd64 2.13.1-1build1 <none>
2026-12-23 03:15:54 status half-configured man-db:amd64 2.13.1-1build1
2026-12-23 03:16:03 status installed man-db:amd64 2.13.1-1build1
```

The words: `trigproc` is the work of a trigger (see above), `status` a new state, `half-configured` means "the setup has begun", and `<none>` means that there is no second version to compare with. If the last line for a package is not `installed`, the work was interrupted there. The exception is a package that you removed: it ends with `config-files` or `not-installed`. Older months are in `dpkg.log.1`, `dpkg.log.2.gz` and so on (for apt: `history.log.1.gz`), and `zgrep` searches in them.

### Snaps

A **snap** is a different kind of package. It contains the program **and** all its libraries, runs in a sandbox, and comes from a store of Canonical. This way the same package works on all versions of Ubuntu.

| Command | Does |
| --- | --- |
| `snap list` | Shows installed snaps. A server may have none |
| `snap install NAME`, `snap remove NAME` | Installs, removes |
| `snap refresh --hold=72h NAME` | No update in the next 72 hours |
| `snap revert NAME` | Back to the version before |
| `snap logs NAME` | The log of its services |

Three differences matter in daily work. Snaps update themselves, several times per day if needed. `apt` does not know them. And their files are elsewhere: programs in `/snap/bin`, data in `/var/snap/NAME`. Some names in `apt`, such as `firefox`, only install the snap.

**Update now:** `sudo snap refresh` updates all snaps, and `sudo snap refresh firefox` only one.

**What may a snap do?** A normal snap lives in a cage. It reaches only what its **interfaces** allow, like doors in a wall. `snap connections firefox` lists them. `sudo snap connect NAME:removable-media` opens one, here to USB disks. A snap that was installed with `--classic` has no cage. It can do everything that a normal program can.

**Why is something 100% full?** Each snap is one read-only file that is mounted under `/snap`. A read-only filesystem is always exactly full. This is normal. Leave it out with `df -h -x squashfs`, and in your monitoring too.

**When may it update?** By default, snaps look for updates four times a day. This allows it only on Sunday morning: `sudo snap set system refresh.timer=sun,04:00-06:00`.

**Channels.** `snap info kubectl` lists them. A name such as `1.33/stable` has two parts: the line of versions (*track*) and how brave you are: `stable`, `candidate`, `beta`, `edge`. `sudo snap refresh kubectl --channel=1.33/stable` changes it.

**Deleted by mistake?** `snap remove` keeps a copy of the data for about 31 days. `snap saved` lists these copies, and after a new installation, `sudo snap restore NUMBER` brings one back. With `--purge`, there is no copy.

### Flatpak

**In plain words:** Flatpak is the same idea as snap, but from other people, and mostly for programs with windows. Red Hat 10 delivers some of its desktop programs this way. You may choose the shop yourself. The best known shop is **Flathub**.

```bash
sudo apt install flatpak             # Red Hat: often already there, else dnf install flatpak
sudo flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak remotes                      # which shops do I know?
flatpak search gimp                  # search in all shops
sudo flatpak install flathub org.gimp.GIMP
flatpak run org.gimp.GIMP
```

`remote-add` adds a shop: first your short name for it, then its address. `--if-not-exists` makes no error if it is already there.

A program has a long name, the **application ID**: `org.gimp.GIMP` is a domain backwards and then the program. So two programs can never have the same name.

| Command | Does |
| --- | --- |
| `flatpak list` | What is installed. `--app` shows only programs, without the runtimes |
| `flatpak info ID` | Version, size, and which runtime it needs |
| `flatpak remote-ls flathub` | Everything in this shop |
| `sudo flatpak update` | New versions of all. With an ID, only of this one |
| `sudo flatpak uninstall ID` | Remove. Its data in `~/.var/app/ID` stays. To delete this as well, run it **without** `sudo`: `flatpak uninstall --delete-data ID` (you may be asked for your password). With `sudo`, it would look in the home directory of root |
| `sudo flatpak uninstall --unused` | Remove runtimes that nobody needs any more |
| `sudo flatpak remote-delete flathub` | Forget the shop |

**What is a runtime?** A large box with libraries that many programs share, for example the one of GNOME. So the first program loads much, and the second one little.

**For all, or only for you?** Without an option, everything counts for the whole machine (`--system`, in `/var/lib/flatpak`). With `--user`, it goes into `~/.local/share/flatpak`, and you need no `sudo`. But then write `--user` with **every** command. A shop that was added with `--user` is not there for `--system`. This is a frequent trap.

**What may the program do?** It runs in a sandbox, like a snap. `flatpak info --show-permissions ID` lists the doors that are open. `flatpak override --user --nofilesystem=home ID` closes one, here the way to your home directory, and `--filesystem=~/Pictures` opens another. `flatpak override --user --reset ID` takes your changes back.

`apt` and `dnf` know nothing about Flatpak. So your update script needs one more line: `flatpak update -y`. (`-y` answers all questions with yes.)

*Our practice machine cannot reach Flathub. We checked only that the command is there and how it fails without the network, so the rest follows the documentation.*

### Your own key: sign and encrypt with GPG

Above, you checked the signature of somebody else. Now the other side: you make a key, sign a file, and send a secret.

**In plain words:** a key pair is an open padlock and its only key. You give the padlock to everybody (**public key**). Anybody can close a box with it, but only you can open it (**private key**). A signature works in the other direction: only you can make it, and everybody can check it.

**1. Make the key.** `gpg --full-generate-key` asks for the kind (the default is good), the lifetime (one year is good, you can extend it), your name, your mail address, and a password for the key.

```console
$ gpg --list-keys
pub   ed25519 2026-12-23 [SC] [expires: 2027-12-23]
      CBCC03CC1FB6B43B3ECF2846C7DA3B27F93A0847
uid           [ultimate] Mia <mia@lab.test>
sub   cv25519 2026-12-23 [E] [expires: 2027-12-23]
```

| Part | Meaning |
| --- | --- |
| `pub`, `sub` | The main key and a second key that belongs to it. `ed25519` and `cv25519` are the kinds |
| `[SC]`, `[E]` | What it is for: *sign* and *certify* (sign other keys), *encrypt* |
| The long line | The **fingerprint**. It is the only real name of a key. Compare it by telephone |
| `[ultimate]` | How much you trust it. For your own key, completely |

**2. Exchange the public keys.** `gpg --armor --export mia@lab.test > mia.asc` writes yours into a file. `--armor` makes readable text of it. The other person runs `gpg --import mia.asc`.

Then the other person compares the fingerprint (`gpg --fingerprint mia@lab.test`) with you by telephone, and confirms the key with `gpg --lsign-key mia@lab.test`. This means: "I have checked this key myself." Without it, gpg asks at every encryption whether you really want to use the key, and `--verify` shows `[unknown]` and a warning that the key is not certified. A script with `--batch` simply fails.

**3. Use them:**

| Task | Command |
| --- | --- |
| Encrypt for Mia | `gpg -e -r mia@lab.test s.txt` makes `s.txt.gpg`. `-r` is the receiver. The original stays there! |
| Decrypt | `gpg -d s.txt.gpg` prints it. `-o FILE` in front writes a file |
| Encrypt with a password, without any keys | `gpg -c s.txt` (*symmetric*). Good for a backup |
| Sign | `gpg --detach-sign --armor s.txt` makes `s.txt.asc`. The file itself is not changed |
| Check | `gpg --verify s.txt.asc s.txt` |

```console
$ gpg --verify s.txt.asc s.txt
gpg: Good signature from "Mia <mia@lab.test>" [ultimate]
$ echo x >> s.txt
$ gpg --verify s.txt.asc s.txt
gpg: BAD signature from "Mia <mia@lab.test>" [ultimate]
```

(We left out the lines with the date and the key.) One more letter in the file, and the signature is bad.

**4. If the key is lost or stolen.** You tell the world with a **revocation certificate**: "This key is no longer valid." gpg makes one together with the key, in `~/.gnupg/openpgp-revocs.d/`. Copy it to a safe place **now**, because you will need it when the machine is gone. Open the file and read it first: there is a colon in front of the important line, so that nobody uses it by mistake. Remove the colon, import the file, and give your public key to all again.

**Where is everything?** In `~/.gnupg`. It must have mode 700, or gpg complains with `unsafe permissions`. The private keys are in `private-keys-v1.d`. For a backup: `gpg --export-secret-keys --armor mia@lab.test > secret.asc`, and guard this file well.

**Why does it not ask for the password every time?** A small helper, `gpg-agent`, remembers it for 10 minutes. In `~/.gnupg/gpg-agent.conf`, `default-cache-ttl 60` makes it 60 seconds. `gpgconf --kill gpg-agent` makes it forget at once.

### When apt is stuck

```story
9:00 in the morning. "Could not get lock," says `apt`.
In a forum, somebody writes: "Just delete the lock file!" 212 people thanked them for it.
You do not do it. You ask first **who** is holding the lock. It is the automatic update, and in three minutes it is finished. Without a single broken package.
```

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

**`trying to overwrite '/usr/bin/tool', which is also in package ...`** One file may belong to only one package. `dpkg -S /usr/bin/tool` says who has it. Remove this package, or do without the new one. `--force-overwrite` makes the message go away, but a later update of one breaks the other.

**A package cannot be removed.** Its own script for the removal fails. First make a copy of `/var/lib/dpkg`. Read `/var/lib/dpkg/info/NAME.prerm`, and repair the line that fails, or write `exit 0` in the second line. Then `sudo apt purge NAME` again, and check with `sudo dpkg --audit`. If dpkg says that the package is in a *very bad inconsistent state* and must be installed again first, `sudo dpkg --remove --force-remove-reinstreq NAME` removes it anyway. Parts of it may stay on the disk. This does not skip a script that fails, so repair the script first.

**apt hangs at `Connecting to ... [2001:...]`.** The machine has an IPv6 address, but no working way out. `sudo apt -o Acquire::ForceIPv4=true update` uses only IPv4 for this one time. For good, write `Acquire::ForceIPv4 "true";` into a file in `/etc/apt/apt.conf.d/`, but the better repair is that of the network.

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

`Depends` is required. `Recommends` is useful and installed by default. `Suggests` is only an idea, and it is not installed.

`rdepends` looks in the other direction: who needs `curl`? Ask this before you remove something.

`apt-get install --no-install-recommends NAME` leaves the recommended packages out, which is common in containers.
`sudo apt-get -s remove NAME` (`-s` is simulate) shows what would happen, without doing it.

**A package that does not exist.** Many programs need "something that sends mail", and it does not matter which. So they ask for `mail-transport-agent`. No package has this name. But `postfix` and `exim4-daemon-light` say `Provides: mail-transport-agent`. This is a **virtual package**. You install one of the providers.

### Shared libraries

```scene
title One library, many programs. One update repairs them all, after a restart
l book 50,0 "libssl" "the shared code"
a gear 0,1.3 "curl"
b gear 50,1.3 "nginx"
c gear 100,1.3 "wget"
a -- l
b -- l
c -- l
```

Most programs use code from separate files, the **shared libraries**. `ldd` shows which ones a program needs, and where they were found:

```console
$ ldd /usr/bin/curl | head -3
	linux-vdso.so.1 (0x00007a66a9ccc000)
	libcurl.so.4 => /usr/lib/x86_64-linux-gnu/libcurl.so.4 (0x00007a66a9b76000)
	libz.so.1 => /usr/lib/x86_64-linux-gnu/libz.so.1 (0x00007a66a9b58000)
```

The number in brackets is the place in memory, and you can ignore it. `linux-vdso` has no path, because it is not a file. The kernel itself provides it. This is no fault.

If one is missing, the line says `not found`. The other direction: `ldconfig -p` prints the list of all libraries that the system knows:
```console
$ ldconfig -p | grep libcurl
	libcurl.so.4 (libc6,x86-64) => /usr/lib/x86_64-linux-gnu/libcurl.so.4
	libcurl-gnutls.so.4 (libc6,x86-64) => /usr/lib/x86_64-linux-gnu/libcurl-gnutls.so.4
```

1. At the start, the **loader** looks for each library in its cache, `/etc/ld.so.cache`.
2. `ldconfig -p` prints this cache. `sudo ldconfig` builds it again from the directories in `/etc/ld.so.conf.d/`.
3. If one is missing, you see "error while loading shared libraries". Then search for the package with `apt-file search NAME` (install `apt-file` first and run `sudo apt-file update`), or run `sudo ldconfig` if you installed it yourself.

A later page, [How Linux fits together](/linux/21-how-linux-works/), explains libraries in depth and has a lab for this error.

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
2. The third step writes the text from [Sources](#sources-where-packages-come-from), with `Signed-By`.
3. `apt-cache policy` shows from which source the package comes. This is important when Ubuntu has a package with the same name.

**Why `Signed-By`, and not a key for everything?** Old guides use `apt-key add`, or copy the key into `/etc/apt/trusted.gpg.d/`. A key there is trusted for **all** sources. The owner of that key, or a thief, could then sign a false `openssl`, and your machine would accept it as if it came from Ubuntu. With `Signed-By`, the key is good only for its own source. `apt-key` does not exist any more, but the directory still does.

**What a signature does not protect against.** It proves who made the package and that nobody changed it on the way. It does not prove that the package is good. If the vendor itself is attacked, or makes a mistake, the signature is still correct. And the scripts in a package run as root. So add only sources that you really need.

**What is a PPA?** A *Personal Package Archive*: a package source of any person or group, on the servers of Ubuntu's Launchpad. You add it with `sudo add-apt-repository ppa:OWNER/NAME`. Ubuntu does **not** check these packages, and their scripts run as root on your machine. Trust the owner, or do not add it.

### Programs that are not from a package

- Software that you build or copy yourself belongs in `/usr/local` or `/opt`. `/usr/bin` belongs to the packages. `/usr/local/bin` comes first in the `PATH`.
- `update-alternatives` decides between several programs for the same job. `update-alternatives --display editor` shows the choice, and `sudo update-alternatives --config editor` changes it.
- For Python, use a **virtual environment**: a directory with its own Python packages, for one project only. `python3 -m venv DIR` makes it, and `DIR/bin/pip install NAME` installs into it. `pip` refuses to change the system Python with "externally-managed-environment", because Ubuntu's own tools need it.

**A Python program as a service.** A virtual environment has its own Python in `DIR/bin/python`. Write the full path into `ExecStart=`, for example `/opt/shop/venv/bin/python /opt/shop/app.py`. You do not need `activate`: it only changes the `PATH` of your shell.

**Three languages with their own package managers:**

| Tool | Language | Where the things go |
| --- | --- | --- |
| `pip` | Python | Into the virtual environment |
| `npm` | JavaScript | `npm install` puts them into `node_modules` of the project and writes the exact versions into `package-lock.json`. `npm ci` installs exactly these, good for servers. `npm audit` lists known holes |
| `cargo` | Rust | `cargo install NAME` builds the program and puts it into `~/.cargo/bin` |

All three have the same catch: `apt upgrade` does not know them. **You** must bring the security updates. And never run them with `sudo`, because each package may run its own code during the installation.

**What is inside? The SBOM.** Every program is made of many foreign parts. In 2024, somebody hid a back door in `xz`, a small library that nearly every Linux uses. The first question on such a day is: "Where do we have it?" A **Software Bill of Materials** is the list of ingredients of a program or an image. Tools such as `syft` write it, and `grype` or `trivy` compare it with the list of known holes. What helps against such attacks (**supply chain**): few sources, signed packages, fixed versions.

**Never let `/usr/bin/python3` point to another version.** apt and many tools of the system are written in Python, and they need exactly this version with its modules. After such a change, you see `ModuleNotFoundError: No module named 'apt_pkg'`. The way back: set the link to the old version again, for example `sudo ln -sfn python3.14 /usr/bin/python3` (`ls /usr/bin/python3.*` shows which one is there). Put a newer Python **beside** it, for example into `/opt`, and use a `venv` for your projects.

#### Build a program from its source

Sometimes there is no package. Then you get the source, the text that programmers write, and turn it into a program. For the classic kind of project, there are three commands. In plain words: `configure` looks which tools and ingredients are in your kitchen and writes the recipe, `make` cooks, and `make install` carries the food to the table.

First the tools: `sudo apt install build-essential` brings the compiler `gcc` and `make`. We take the small program `hello`:

```console
$ curl -fsSO http://archive.ubuntu.com/ubuntu/pool/main/h/hello/hello_2.10.orig.tar.gz
$ tar -xzf hello_2.10.orig.tar.gz
$ cd hello-2.10
$ ./configure
...
config.status: creating po/Makefile
$ make
$ ./hello
Hello, world!
$ sudo make install
$ type -a hello
hello is /usr/local/bin/hello
$ dpkg -S /usr/local/bin/hello
dpkg-query: no path found matching pattern /usr/local/bin/hello
```

| Step | What it does |
| --- | --- |
| `./configure` | A script in the source. It checks your system: is there a compiler, are the needed libraries there? Then it writes the file `Makefile`. If something is missing, it stops and names it. Often you need the `-dev` package of a library |
| `make` | Reads the `Makefile` and compiles. The result is still only in this directory. No root needed |
| `sudo make install` | Copies the files to their places. The default is `/usr/local`: programs in `/usr/local/bin`, manual pages and data in `/usr/local/share`. `./configure --prefix=/opt/hello` chooses another place |

**What you lose.** The last command shows it: `dpkg` does not know this file. So `apt` never updates the program, and no security fix arrives by itself. There is no list of its files. Some projects have `sudo make uninstall`, but you need the same source directory for it. So keep the source, write down the version and the options, and use a package whenever there is one. `--prefix=/opt/NAME` helps: everything is in one directory, and you can delete it.

Other projects use `cmake` or `meson` in place of `configure`. The three ideas are the same. Read `README` or `INSTALL` first, and never run `configure` or `make` as root.

**`fatal error: openssl/ssl.h: No such file or directory`.** The library may be installed, but the description for programmers is missing. These files end in `.h` (*header*) and are in an extra package: `libNAME-dev` on Debian and Ubuntu, `NAME-devel` on Red Hat. For OpenSSL, these are `libssl-dev` and `openssl-devel`.

**`missing separator`.** In a `Makefile`, every command line must begin with a **tab**. An editor that writes spaces instead breaks it.

**Install to another place first.** `make install DESTDIR=/tmp/stage` puts all files below `/tmp/stage`, as if this were the root of the system. The program itself still believes in its real paths. You can look at everything before it touches your system. The builders of packages work this way.

**The source of a package.** `apt source NAME` loads and unpacks the source of a package. You need no root for this. `sudo apt build-dep NAME` installs all that is necessary to build it. Both need `deb-src` in the line `Types: deb deb-src` of the package source. After you have added it, run `sudo apt update`. To unpack, `apt source` also needs the package `dpkg-dev`.

**Why is the second `make` so fast?** `make` compares the times of the files. It builds only what is older than its source:

```console
$ make
cp in out
$ make
make: 'out' is up to date.
$ touch in
$ make
cp in out
```

`make clean` usually deletes the results. `make -j8` does up to 8 jobs at the same time.

**With `cmake`**, everything that is built goes into its own directory. If something goes wrong, delete `build` and begin again:

```bash
cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/opt/app
cmake --build build
sudo cmake --install build
```

`-S` is the directory with the source, and `-B` the one for the results. *We did not run `cmake`.*

**A patch: only the difference.** Somebody sends you a repair for a program. It is a small text file that says "take this line away, put that one in". `diff -u` makes it, and `patch` (package `patch`) puts it in:

```console
$ diff -u old new > c.diff
$ cat c.diff
--- old	2026-12-23 16:45:41.697785955 +0000
+++ new	2026-12-23 16:45:41.699785955 +0000
@@ -1,3 +1,3 @@
 one
-two
+TWO
 three
$ patch --dry-run work < c.diff
checking file work
$ patch work < c.diff
patching file work
```

| Part | Meaning |
| --- | --- |
| `---`, `+++` | The old and the new file |
| `@@ -1,3 +1,3 @@` | The place: from line 1, 3 lines, before and after |
| `-`, `+`, a space | Take away, put in, stays (so that `patch` finds the place) |
| `--dry-run` | Only try. Nothing is changed |
| `patch -R` | Take the patch out again |

For a whole tree, make it with `diff -ruN old-dir new-dir`. Go into the source directory and use `patch -p1 < c.diff`. `-p1` cuts off the first part of the path: `a/src/main.c` becomes `src/main.c`.

If the place looks different, it fails, and you find the piece that did not fit in a `.rej` file:

```console
$ patch bad < c.diff
patching file bad
Hunk #1 FAILED at 1.
1 out of 1 hunk FAILED -- saving rejects to file bad.rej
$ ls bad*
bad  bad.orig  bad.rej
```

`bad.orig` is the file before the patch. A *hunk* is one piece of the patch.

**Copy, owner and mode in one step.** `sudo install -m 755 -o root -g root tool /usr/local/bin/` copies the file, gives it to root, and sets the mode. `install -d DIR` makes a directory. Many a `make install` uses exactly this.

**Which parts were built in?** `nginx -V` shows the options of its `./configure`, and many programs have something similar. If a part is missing, such as `--with-http_ssl_module`, there is no switch for it later. It must be built again.

### Red Hat systems

RHEL, AlmaLinux, Rocky, Fedora and Amazon Linux use `.rpm` files and the commands `dnf`, `yum` and `rpm`. The ideas are the same, and the commands are different. The next page, [Packages on Red Hat systems](/linux/27-packages-redhat/), teaches them in full.

## Worked example

**Problem:** `curl` behaves strangely on one server. Was it changed?

1. Which file runs? `type -a curl`. An extra copy in `/usr/local/bin` comes first in `PATH` and does not belong to a package.
2. Who owns it? `dpkg -S "$(command -v curl)"`. (`command -v` prints the path of the program that would run.) "No path found" means that apt did not install it.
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
10. A **mirror** is your own copy of the repository, and you decide when it changes. So all servers get the same versions. Then a test group first, then batches, health checks between batches, restarts included, and a way back.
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
+ 1000
! From 1000 on, the pinned version is installed even if it is older. Lower priorities never replace an installed newer version.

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

1. *apt or dpkg: who does what?* Strong answer: repository, solver and download against unpack, configure and record. ([What a package manager does](#what-a-package-manager-does-for-you))
2. *Why did this package not upgrade?* Strong answer: hold, pin, phased update, missing dependency or stale list, with the command for each. ([Which version wins](#which-version-wins))
3. *How does apt know a package is genuine?* Strong answer: signed index, checksums, limited keys. ([Sources](#sources-where-packages-come-from))
4. *How do you roll back?* Strong answer: an exact version if it is still available, data and configuration changes, and why a snapshot or image is safer. ([Go back](#go-back-to-an-older-version))
5. *How do you patch a library used by many services?* Strong answer: update, find processes that use the old file, restart in order. ([Updates and restarts](#automatic-updates-and-restarts))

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

```next
You know why "all updates are installed" and "we are safe" are two different sentences.
The second café of Mira buys a finished system. You log in, type `sudo apt update` and read: `apt: command not found`. This is Linux too, but from another family. And it has long been able to do something that Ubuntu learned only recently: turn back time with one single command.
/linux/27-packages-redhat/ | Packages on Red Hat
```
