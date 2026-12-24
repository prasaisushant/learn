---
title: Packages on Red Hat systems
description: rpm, dnf and yum in depth. Install, search, repositories, versions, security updates, history and undo, and repair.
sidebar:
  order: 4.5
---

*The commands ran in the official image of Amazon Linux 2023, with dnf 4.14 and rpm 4.16. It belongs to the Red Hat family and uses the same tools as RHEL, AlmaLinux, Rocky and CentOS Stream 9 and 10. Parts that we did not run are marked.*

```story
Mira has bought a second café. Its server came with it, and it speaks another dialect.
`sudo apt update`. "command not found." For a moment, your heart sinks. Then you look at `/etc/os-release` and have to smile. It is only the other family.
At 2:00 in the night, a new version stops the web server. You type one line: `dnf history undo last`. And you go back to bed. (Newer Ubuntu versions have learned this trick too: `apt history-undo`.)
```

```guess
? You install a web server with `dnf` on Red Hat. There is no error. Does it run?
- Yes, as on Ubuntu
+ No. It is installed, but nobody has started it
- Only after a restart
! On Ubuntu, a service usually starts by itself after the installation. On Red Hat, you must say it. This is the first trap for everybody who changes sides.
```

## The basics first

You know the ideas already from [Packages on Ubuntu](/linux/04-packages/): a catalogue, a warehouse, a fitter, a seal. Only the names are different:

```boxes
title The same jobs, other names
row Ubuntu
seg apt | orders | blue
seg dpkg | installs | green
seg .deb | the parcel | orange
seg /etc/apt/ | the addresses | gray
row Red Hat
seg dnf | orders | blue
seg rpm | installs | green
seg .rpm | the parcel | orange
seg /etc/yum.repos.d/ | the addresses | gray
```

What dnf has been able to do for many years, and apt only since a short time: it writes a diary of everything it does, with a number for each entry.

```scene
title Every change has a number, and you can go back
a clock 0,0.6 "9" "install"
b clock 33,0.6 "10" "small update"
c clock 67,0.6 "11" "big update"
d bad 100,0.6 "Fault" "2:00 at night"
a -- b
b -- c
c -- d
step `dnf history` shows the diary: 9, 10, 11. | a>b>c "time" blue | hi a,b,c
step Since number 11, the web server does not start. | | hi d
step `dnf history undo 11` does the opposite of number 11. What was updated goes back to the old version. | d>c>b "undo" green | hi b
```

:::tip[First visit?]
If you never work with Red Hat, read only this part and [From apt to dnf](#from-apt-to-dnf), and go on to [Processes](/linux/05-processes/). You can come back on the day when `apt` is not found.
:::

## Why this matters

You know Ubuntu. Your new customer runs RHEL. At 02:00 a web server must go back to yesterday's version. `apt` does not exist. On Red Hat, this is a single command, `dnf history undo`, but only if you know it.

## Objectives

After this page you can:

- explain what rpm, dnf and yum are, and which one to use
- install, search, update and remove packages, and read each line of the output
- find out which package a file belongs to, and check if files were changed
- add a repository safely
- install only security updates, go back to an older version, and undo a transaction
- translate between `apt` and `dnf`

## Prerequisites

- [Packages and updates](/linux/04-packages/)
- [Users and permissions](/linux/03-permissions/)

## Mental model

```mermaid
flowchart TD
  U[You] --> D["dnf (yum is the same program)"]
  D -->|"asks: what exists?"| R["Repositories<br/>/etc/yum.repos.d/*.repo"]
  D -->|"solves dependencies, downloads .rpm files"| P[rpm]
  P -->|"unpacks files, runs scripts"| F[Files on the disk]
  P --> B["Database of installed packages<br/>/var/lib/rpm"]
  D --> H["History of all transactions<br/>/var/lib/dnf"]
```

Think of a furniture shop. **rpm** is the fitter: it puts one box together, and complains if a screw is missing. **dnf** is the shop: it knows the catalogue, finds out that you also need screws, orders everything, and then calls the fitter.

## In depth

### The names: rpm, yum, dnf

| Tool | What it does | On Ubuntu |
| --- | --- | --- |
| `rpm` | Works with single packages and knows what is installed. It does not download and does not solve dependencies | `dpkg` |
| `dnf` | Works with repositories. This is the tool that you use every day | `apt` |
| `yum` | The old tool, up to RHEL 7. Today only another name for `dnf` | |

```console
$ ls -l /usr/bin/yum /usr/bin/dnf
lrwxrwxrwx 1 root root 5 Oct  3 23:19 /usr/bin/dnf -> dnf-3
lrwxrwxrwx 1 root root 5 Oct  3 23:19 /usr/bin/yum -> dnf-3
```

Both are links to the same program. So `yum install nginx` in an old guide still works. On RHEL 7, only `yum` exists. Fedora 41 and later have `dnf5`, a new version with nearly the same commands.

### Which system is this?

On an AlmaLinux machine:

```console
$ cat /etc/redhat-release
AlmaLinux release 10.3 (Mauve Lion)
```

| System | What it is |
| --- | --- |
| RHEL | The original from Red Hat. It needs a subscription |
| AlmaLinux, Rocky Linux, Oracle Linux | Built to be compatible with RHEL |
| CentOS Stream | The next small version of RHEL, a little ahead |
| Fedora | New versions twice a year. New ideas arrive here first |
| Amazon Linux 2023 | From AWS, based on Fedora |

**How do they belong together?** Think of a river. New things begin at the top and flow down:

```mermaid
flowchart LR
  F["Fedora<br/>new ideas"] --> C["CentOS Stream<br/>the next RHEL"] --> R["RHEL<br/>the product"] --> A["AlmaLinux, Rocky<br/>free, compatible"]
```

| System | New version | Updates for | Costs |
| --- | --- | --- | --- |
| Fedora | Every 6 months | About 13 months | Free |
| CentOS Stream | About every 3 years | About 5 years | Free |
| RHEL | About every 3 years | 10 years | Subscription, with support |
| AlmaLinux, Rocky Linux | Shortly after RHEL | 10 years | Free. You can buy support from other companies |

**Which one for a production server without a subscription?** AlmaLinux or Rocky Linux: they behave like RHEL, they are free, and they get updates for 10 years. **Why not Fedora?** You would have to move to a new version about once a year, and new things are tried there first. It is good for a laptop and for seeing what the next RHEL will bring. If the maker of your software supports only RHEL, or if you need somebody to call at night, buy RHEL.

`/etc/os-release` exists on all systems, also on Ubuntu. Scripts read `ID` and `ID_LIKE` there.

**CentOS Linux is history.** CentOS Linux 8 ended at the end of 2021, and CentOS Linux 7 on 30 June 2024. They get no more repairs. Only **CentOS Stream** goes on, and it is something else: a preview of the next RHEL. Move old machines to AlmaLinux, Rocky or RHEL.

**Do not simply stay on 9.4.** When 9.5 comes out, 9.4 normally gets no more repairs. "We stay on 9.4" therefore means "we take no security updates". `dnf upgrade` moves you along; inside version 9 this is safe, because the programs stay compatible. If a machine must stay, Red Hat sells longer support for some of these versions (**EUS**, Extended Update Support). It lasts 24 months for each version, so check first that yours is still covered. EUS has its **own repositories**, which replace the normal ones:

```bash
sudo subscription-manager repos \
  --disable=rhel-9-for-x86_64-baseos-rpms --disable=rhel-9-for-x86_64-appstream-rpms \
  --enable=rhel-9-for-x86_64-baseos-eus-rpms --enable=rhel-9-for-x86_64-appstream-eus-rpms
```

Then hold the machine at the version, so that `dnf upgrade` does not move it. This command alone brings **no** security updates:

```bash
sudo subscription-manager release --set=9.6     # --show: which one? --unset: let go
sudo dnf clean all
```

**From 9 to 10** is a bigger step, and Red Hat has a tool for it, **Leapp**. Make a backup first. Then:

1. `sudo leapp preupgrade` only looks. Read its report, `/var/log/leapp/leapp-report.txt`.
2. Remove everything that it calls an *inhibitor*. That is something that forbids the upgrade.
3. `sudo leapp upgrade`, then restart. The real work happens during this restart.

**Or build a new server instead?** This is often better if one of these is true: your servers are built by a script anyway, the old one has many packages from other makers, or Leapp does not support something on it. You install version 10 beside it, test in peace, and move the data. The old server stays as the way back.

*We did not run the commands of this part.*

**Do not jump over versions.** Somebody replaces the repository files of version 7 by those of 9 and starts an update. This breaks the system in the middle, because everything changes at the same time. The tools Leapp and ELevate go one main version at a time: 7 to 8, then 8 to 9. For such a large step, a new server is usually the better way.

### The name of a package

```boxes
title nginx-core-1:1.30.8-1.amzn2023.0.1.x86_64
row
seg nginx-core | name | blue | 1.3
seg 1 | epoch | gray | 0.7
seg 1.30.8 | version | green
seg 1.amzn2023.0.1 | built how often, for whom | orange | 1.7
seg x86_64 | CPU | purple
```

`nginx-core-1:1.30.8-1.amzn2023.0.1.x86_64` looks wild, but it has fixed parts:

| Part | Here | Meaning |
| --- | --- | --- |
| Name | `nginx-core` | |
| Epoch | `1` | Usually missing, which means 0. A higher epoch always wins, whatever the version is. It repairs mistakes in the numbering |
| Version | `1.30.8` | The version of the program |
| Release | `1.amzn2023.0.1` | How often **this distribution** built it, and for which system. On RHEL 9 you see `.el9`, on Fedora `.fc42` |
| Architecture | `x86_64` | The CPU. `noarch` works on all, `aarch64` is ARM |

**A trap in security reports:** RHEL keeps the old version number and puts only the fix into it. This is called a **backport**. So `openssl-3.0.7-28.el9` can be safe, although a scanner says "3.0.7 has a hole". Look at the release number and the security notice, not only at the version.

In names such as `el9_5`, the number behind the `_` is the small release: built for 9.5.

### Install a package, and read the output

```bash
sudo dnf install tree
```

```console
Last metadata expiration check: 0:00:48 ago on Wed Dec 23 02:25:03 2026.
Dependencies resolved.
================================================================================
 Package     Architecture  Version                     Repository          Size
================================================================================
Installing:
 tree        x86_64        1.8.0-6.amzn2023.0.2        amazonlinux         56 k

Transaction Summary
================================================================================
Install  1 Package

Total download size: 56 k
Installed size: 113 k
Is this ok [y/N]:
```

1. `Last metadata expiration check`: dnf has a copy of the catalogue. It is 48 seconds old. When it gets too old, dnf loads a new one by itself. So you do not need a step like `apt update`.
2. `Dependencies resolved`: it worked out what else is needed.
3. The table shows what will happen. The section names are `Installing`, `Installing dependencies` (needed), `Installing weak dependencies` (recommended, not needed), `Upgrading` and `Removing`.
4. `Total download size` is the size of the packed files, and `Installed size` the space on the disk afterwards.
5. The answer is **no** if you only press Enter. In scripts, `-y` answers yes.

After `y`:

```console
Downloading Packages:
tree-1.8.0-6.amzn2023.0.2.x86_64.rpm            281 kB/s |  56 kB     00:00
Running transaction check
Transaction check succeeded.
Running transaction test
Transaction test succeeded.
Running transaction
  Preparing        :                                                        1/1
  Installing       : tree-1.8.0-6.amzn2023.0.2.x86_64                       1/1
  Running scriptlet: tree-1.8.0-6.amzn2023.0.2.x86_64                       1/1
  Verifying        : tree-1.8.0-6.amzn2023.0.2.x86_64                       1/1

Installed:
  tree-1.8.0-6.amzn2023.0.2.x86_64
Complete!
```

| Line | Meaning |
| --- | --- |
| `transaction check` | Do all dependencies fit? |
| `transaction test` | A trial run: is there enough space, do two packages own the same file? Up to here nothing was changed |
| `Installing` | The files are unpacked |
| `Running scriptlet` | A small script in the package runs, for example to create a user |
| `Verifying` | Is everything in place? |

A **transaction** is all of this together. Either the whole list is accepted, or nothing starts.

**The service does not start by itself.** This is a big difference to Ubuntu. After `sudo dnf install nginx`, you must say it:

```bash
sudo systemctl enable --now nginx    # enable: start at each boot. --now: also start it now
```

And often two more things are in the way: firewalld, which blocks the port ([Firewalls](/linux/13-firewalls/)), and SELinux ([SELinux and AppArmor](/linux/14-mandatory-access/)).

### All the daily commands

| Command | What it does |
| --- | --- |
| `sudo dnf install NAME` | Install. Also a file (`./app.rpm`), an address, or a path (`dnf install /usr/bin/dig`) |
| `sudo dnf install NAME-1.30.6` | Install a certain version |
| `sudo dnf remove NAME` | Remove it, and also dependencies that nobody needs now |
| `sudo dnf upgrade` | Update everything. `update` is the same |
| `sudo dnf upgrade NAME` | Update only this one |
| `sudo dnf downgrade NAME` | Go back to an older version |
| `sudo dnf reinstall NAME` | Unpack the same version again. It repairs damaged program files |
| `sudo dnf autoremove` | Remove dependencies that nobody needs |
| `dnf search WORD` | Search in names and short descriptions |
| `dnf info NAME` | All about a package |
| `dnf list --installed` | What is installed. Also `--available`, `--upgrades` |
| `dnf --showduplicates list NAME` | All versions that the repositories have |
| `dnf provides '*/bin/dig'` | Which package contains this file? Also for packages that are not installed |
| `dnf repoquery -l NAME` | The files of a package that is not installed |
| `dnf repoquery --requires NAME` | What it needs. `--whatrequires`: who needs it |
| `sudo dnf install --downloadonly NAME`, `dnf download NAME` | Only download |
| `sudo dnf clean all`, `sudo dnf makecache` | Delete the copy of the catalogue, load it again |
| `dnf check` | Look for broken dependencies |

Useful options: `-y` (yes), `--assumeno` (show the plan and stop), `-q` (quiet), `--setopt=install_weak_deps=False` (only what is really needed), `--enablerepo=NAME` and `--disablerepo=NAME` (for this command only).

**Read `dnf info`:**

```console
$ dnf info htop
Available Packages
Name         : htop
Version      : 3.2.1
Release      : 87.amzn2023.0.3
Architecture : x86_64
Size         : 183 k
Source       : htop-3.2.1-87.amzn2023.0.3.src.rpm
Repository   : amazonlinux
Summary      : Interactive process viewer
URL          : http://hisham.hm/htop/
License      : GPLv2+
Description  : htop is an interactive text-mode process viewer for Linux, similar to
             : top(1).
```

`Available Packages` means not installed. For an installed package, the heading is `Installed Packages`, and `Repository` is `@System`. `Source` is the source package from which it was built.

**In lists, the last column tells you where a package came from:**

```console
$ dnf --showduplicates list nginx
Installed Packages
nginx.x86_64                1:1.30.8-1.amzn2023.0.1                 @amazonlinux
Available Packages
nginx.x86_64                1:1.30.6-1.amzn2023.0.1                 amazonlinux
nginx.x86_64                1:1.30.7-1.amzn2023.0.1                 amazonlinux
nginx.x86_64                1:1.30.8-1.amzn2023.0.1                 amazonlinux
```

(Older lines are left out.) An `@` means "installed from this repository". `@System` means that dnf does not know the repository.

**Back to the official versions.** You had a foreign repository, and some packages came from it. After you removed it, these versions are too new for your system. `sudo dnf distro-sync` brings **every** package to the version in the enabled repositories. If necessary, it goes down to an older one.

**Packages for a machine without a network.** Load them on another machine with the same release:

```bash
dnf download --resolve --alldeps nginx
```

| Command | What you get |
| --- | --- |
| `dnf download NAME` | Only this one package |
| `... --resolve` | Also what is **missing on this machine** |
| `... --resolve --alldeps` | Everything it needs, also what is already installed here. The other machine may not have it |
| `sudo dnf install --downloadonly --downloaddir=DIR NAME` | Like `--resolve`: only what is missing here |

*We did not run these four.*

**Careful with `dnf remove`.** It also removes all packages that **need** this one. (`rpm -e` refuses in such a case.) So read the list before you say yes, or look first with `sudo dnf remove --assumeno NAME`.

### Ask rpm about what is installed

`rpm -q` means "query". One more letter says what you want to know:

| Command | Question |
| --- | --- |
| `rpm -q nginx` | Is it installed, and in which version? |
| `rpm -qa` | What is installed? `rpm -qa --last` sorts by time, newest first |
| `rpm -qf /usr/sbin/nginx` | Which package does this **f**ile belong to? |
| `rpm -ql nginx-core` | Which files are in it? (**l**ist) |
| `rpm -qc nginx-core` | Only the **c**onfiguration files |
| `rpm -qd NAME` | Only the **d**ocumentation |
| `rpm -qi nginx` | **I**nformation |
| `rpm -qR NAME` | What it **r**equires |
| `rpm -q --scripts NAME` | The scripts that run at installation and removal |
| `rpm -q --changelog NAME` | What the distribution changed. Look here for a **CVE number**, the public number of one known security hole, for example `CVE-2026-12345` |
| `rpm -qp... FILE.rpm` | **p**: ask a file, not the database. For example `rpm -qpl FILE.rpm` |

`rpm -qa --last | head` is one of the best questions after "it worked yesterday":

```console
$ rpm -qa --last | head -3
systemd-252.23-16.amzn2023.x86_64             Wed Dec 23 02:25:49 2026
nginx-1.30.8-1.amzn2023.0.1.x86_64            Wed Dec 23 02:25:49 2026
logrotate-3.20.1-2.amzn2023.0.3.x86_64        Wed Dec 23 02:25:49 2026
```

You can also install with `rpm -ivh FILE.rpm` (**i**nstall, **v**erbose, with a **h**ash bar), update with `rpm -Uvh`, and remove with `rpm -e NAME`. But rpm does not get dependencies. Use `dnf install ./FILE.rpm`. rpm protects you from breaking things:

```console
$ sudo rpm -e nginx-filesystem
error: Failed dependencies:
	nginx-filesystem = 1:1.30.8-1.amzn2023.0.1 is needed by (installed) nginx-1:1.30.8-1.amzn2023.0.1.x86_64
```

`--nodeps` and `--force` switch this protection off. Do not use them to "solve" an error.

**One file out of a package**, without installing it:

```bash
rpm2cpio openssh-server-*.rpm | cpio -idmv ./usr/sbin/sshd
```

`rpm2cpio` turns the package into a simple archive, and `cpio` unpacks it: `-i` unpack, `-d` create directories, `-m` keep the times, `-v` show the names. The file is then in `./usr/sbin/sshd`, below your current directory.

**`cpio`, the box inside.** An RPM package holds its files in the old archive format **cpio**, and an initramfs does the same. `cpio` reads the names of the files from its input, so `find` stands in front:

```console
$ find site -print0 | cpio -0 -o -H newc > a.cpio
1 block
$ cpio -t < a.cpio
site
site/a.txt
site/index.html
1 block
$ mkdir out && cd out
$ cpio -idmv < ../a.cpio
site
site/a.txt
site/index.html
1 block
```

We unpacked in a new directory. In the old one, `cpio` leaves files alone that are already there and not older.

| Option | Meaning |
| --- | --- |
| `-o`, `-i`, `-t` | Pack (*out*), unpack (*in*), list |
| `-0` | The names end with a zero byte, as `-print0` writes them |
| `-H newc` | The format that RPM and the initramfs use |
| `-d`, `-m`, `-v` | Make directories, keep the times, show the names |

`cpio -p DIR` copies a tree without an archive.

**Source packages.** A file `NAME.src.rpm` contains the source, the changes of the distribution, and a recipe (*spec file*). `rpmbuild --rebuild NAME.src.rpm` builds a normal package from it.

### Were files changed? rpm -V

```guess
? `rpm -V` prints nothing at all. What does this tell you?
- The package is not installed
- The check did not work
+ No file has been changed since the installation
! Silence is good news again. If a letter `5` appears in front of a program in `/usr/bin`, its content was changed, and then you should be very curious.
```

rpm remembers size, checksum, mode and owner of each file. `rpm -V` (**v**erify) compares. No output means that nothing changed. We changed the configuration, the mode of the program, and deleted a file:

```console
$ rpm -Va 'nginx*'
missing   c /etc/nginx/mime.types
S.5....T.  c /etc/nginx/nginx.conf
.M.......    /usr/sbin/nginx
```

Each position is one test. A dot means "the same", and a letter means "different":

| Letter | What is different |
| --- | --- |
| `S` | Size |
| `M` | Mode (permissions) or file type |
| `5` | Checksum, so the content |
| `D` | Device number |
| `L` | Target of a link |
| `U` | Owner (user) |
| `G` | Group |
| `T` | Time of the last change |
| `P` | Capabilities |
| `?` | Could not be tested, often because you are not root |

The `c` after it means configuration file. Changes there are normal. A `5` on a program in `/usr/bin` or `/usr/sbin` is **not** normal: the disk is damaged, someone replaced it by hand, or there is an intruder. An intruder with root can also change the database, so a clean result is no proof.

`sudo dnf reinstall nginx-core` repaired the mode of the program. It did not touch the changed configuration.

**Repair the modes.** After a wild `chmod -R`, `rpm` can put back modes and owners, because it has them in its database:

```bash
sudo rpm --setugids openssh-server      # 1. the owners (this clears set-UID bits)
sudo rpm --setperms openssh-server      # 2. the modes (this puts the set-UID bits back)
sudo rpm --setcaps openssh-server       # 3. the capabilities
sudo rpm --restore openssh-server       # newer versions: all three, in the right order
```

`-a` instead of a name does it for all packages. Files that came from no package are not repaired.

### Configuration files at an update

What if you changed a configuration file, and the new package brings a new version of it?

| File | Meaning |
| --- | --- |
| `nginx.conf.rpmnew` | Your file stays in use. The new one is stored beside it |
| `nginx.conf.rpmsave` | The new one is in use, or the package was removed. Your old file was saved |

We removed nginx after a change:

```console
$ ls /etc/nginx
nginx.conf.rpmsave
```

After a larger update, look for them, compare, and take over what is new:

```bash
sudo find /etc -name '*.rpmnew' -o -name '*.rpmsave'
diff /etc/nginx/nginx.conf /etc/nginx/nginx.conf.rpmnew
```

If you did not change a file, it is simply replaced. If the new package has the same file as the old one, nothing happens.

The recipe of the package decides which of the two happens. With `%config(noreplace)`, your changed file stays, and the new one comes as `.rpmnew`. With only `%config`, the new one takes the place, and yours is kept as `.rpmsave`.

### Repositories

A repository is a web directory with `.rpm` files and a catalogue (`repodata/`). Each `.repo` file in `/etc/yum.repos.d/` describes one or more:

```ini
[baseos]
name=AlmaLinux $releasever - BaseOS
mirrorlist=https://mirrors.almalinux.org/mirrorlist/$releasever/baseos
# baseurl=https://repo.almalinux.org/almalinux/$releasever/BaseOS/$basearch/os/
enabled=1
gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-AlmaLinux-10
metadata_expire=86400
```

| Line | Meaning |
| --- | --- |
| `[baseos]` | The ID. You use it in `--enablerepo=` |
| `name` | A text for people |
| `baseurl` | The address. Or `mirrorlist` / `metalink`: an address that returns a list of servers near you |
| `$releasever`, `$basearch` | dnf puts in the version (10) and the architecture (`x86_64`) |
| `enabled` | 1 is on, 0 is off |
| `gpgcheck` | 1: check the signature of each package. **Leave it at 1** |
| `gpgkey` | Where the public key for the check is |
| `repo_gpgcheck` | Also check the signature of the catalogue |
| `metadata_expire` | How long the copy of the catalogue is good, in seconds |
| `priority` | A smaller number wins if two repositories have the same package. The default is 99 |
| `exclude` | Never take these packages from here |

```console
$ dnf repolist --all
repo id                repo name                                        status
amazonlinux            Amazon Linux 2023 repository                     enabled
amazonlinux-debuginfo  Amazon Linux 2023 repository - Debug             disabled
amazonlinux-source     Amazon Linux 2023 repository - Source packages   disabled
```

`debuginfo` has extra data for debuggers, and `source` the source code of the packages. You normally need neither, so both are off.

`sudo dnf config-manager --set-enabled ID` switches one on. The command is in the package `dnf-plugins-core`.

**The usual repositories on RHEL and its relatives:**

| Repository | Contents |
| --- | --- |
| BaseOS | The core of the system |
| AppStream | Applications: web servers, databases, languages |
| CRB (CodeReady Builder) | Packages for developers. Off by default |
| EPEL | "Extra Packages for Enterprise Linux", from the Fedora community. `sudo dnf install epel-release` on AlmaLinux and Rocky. `htop` is there |

On RHEL itself, the system must be registered first: `sudo subscription-manager register`. Without it, `dnf` says that there are no enabled repositories. *(Not tested. It needs an account.)*

**Add a repository safely:**

1. Prefer the official repositories, then EPEL, then the maker of the software.
2. Put the maker's `.repo` file into `/etc/yum.repos.d/`. Read it first. Is `gpgcheck=1` set, and does the address use `https`?
3. At the first installation, dnf shows the fingerprint of the key and asks. Compare it with the fingerprint on the maker's website.

The keys that you accepted are in the rpm database: `rpm -qa 'gpg-pubkey*'`. To check a file by hand:

```console
$ rpm -K htop-3.2.1-87.amzn2023.0.3.x86_64.rpm
htop-3.2.1-87.amzn2023.0.3.x86_64.rpm: digests signatures OK
```

`digests` says that the file is complete, and `signatures` that it comes from a maker whose key you accepted.

```scene
title Where does a package come from?
s server 0,1.1 "Your server"
b shield 100,0 "BaseOS" "the core"
a parcel 100,1.1 "AppStream" "applications"
e person 100,2.2 "EPEL" "the community"
b>s "10 years" green
a>s
e>s "extra" orange
```

**Build your own repository.** This is easier than it sounds:

1. Sign each package: `rpmsign --addsign shop-1.0.rpm`.
2. Put all packages into one directory and run `createrepo_c DIR`. It writes the list of the contents into `DIR/repodata`. Run it again after each change.
3. Offer the directory over HTTPS, and give your machines a `.repo` file.

**No internet? Use the DVD.** `baseurl` can also be a directory. The installation medium of RHEL has two repositories:

```ini
[dvd-baseos]
name=DVD BaseOS
baseurl=file:///mnt/BaseOS
enabled=1
gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-redhat-release

[dvd-appstream]
name=DVD AppStream
baseurl=file:///mnt/AppStream
enabled=1
gpgcheck=1
gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-redhat-release
```

Mount it first with `sudo mount -o loop,ro rhel.iso /mnt`. Note the **three** slashes: `file://` and then the path `/mnt/...`. *We did not run this one.*

**Why so careful with EPEL?** The community builds it, not Red Hat. Red Hat's support does not help with these packages, and nobody promises how long they live. So take only what you really need.

**Trust a new key.** Before `rpm -K` can check a package, `rpm` must know the key of its maker: `sudo rpm --import https://example.com/KEY`.

**Register a RHEL machine.** RHEL loads its packages from Red Hat only when the machine is registered:

```bash
sudo subscription-manager register --username NAME               # asks for the password
sudo subscription-manager register --org ID --activationkey KEY  # for scripts: no password
sudo subscription-manager status                                 # is all well?
sudo subscription-manager repos --list                           # everything that you may use
sudo subscription-manager repos --enable=codeready-builder-for-rhel-10-x86_64-rpms
dnf repolist                                                     # does it work?
sudo subscription-manager unregister                             # before you delete the machine
```

The command writes the file `/etc/yum.repos.d/redhat.repo`. Do not edit it by hand, because it is written again. *We did not run these commands.*

### Updates, and only security updates

```console
$ dnf check-update

nginx.x86_64                      1:1.30.8-1.amzn2023.0.1            amazonlinux
nginx-core.x86_64                 1:1.30.8-1.amzn2023.0.1            amazonlinux
nginx-filesystem.noarch           1:1.30.8-1.amzn2023.0.1            amazonlinux
$ echo $?
100
```

The exit code is made for scripts: **0** is "nothing to do", **100** is "there are updates", and **1** is an error. A script with `set -e` stops here, although nothing is wrong.

Which of them are for security?

```console
$ dnf updateinfo summary
Updates Information Summary: available
    2 Security notice(s)
        1 Important Security notice(s)
        1 Medium Security notice(s)
$ dnf updateinfo list
ALAS2023-2026-3494 Important/Sec. nginx-1:1.30.7-1.amzn2023.0.1.x86_64
ALAS2023-2026-3534 Medium/Sec.    nginx-1:1.30.8-1.amzn2023.0.1.x86_64
```

The columns are the number of the notice, how serious it is, and the package version that fixes it. On RHEL the numbers begin with `RHSA`. The levels are Low, Moderate (here Medium), Important and Critical.

| Command | Effect |
| --- | --- |
| `dnf updateinfo info NOTICE` | The full text with the CVE numbers |
| `dnf updateinfo list --cve CVE-2026-125283` | Is this hole open here? |
| `sudo dnf upgrade --security` | Only packages with security fixes |
| `sudo dnf upgrade --cve CVE-2026-125283` | Only the fix for this one |

**Is a restart needed?** A running program keeps its old files in memory. `sudo dnf needs-restarting` lists programs that still use old files, and `sudo dnf needs-restarting -r` says if the machine must restart. The command is in `dnf-plugins-core`:

```console
$ sudo dnf needs-restarting -r
No core libraries or services have been updated since boot-up.
Reboot should not be necessary.
```

**Automatic updates:** the package `dnf-automatic`. In `/etc/dnf/automatic.conf`, `upgrade_type = security` and `apply_updates = yes`, and then `sudo systemctl enable --now dnf-automatic.timer`. Without the change, the file says `upgrade_type = default` and `apply_updates = no`: all updates, but only a report.

**Three kinds of notices.** Red Hat gives each update a number with four letters in front:

| Letters | Meaning |
| --- | --- |
| **RHSA** | Security |
| **RHBA** | Repair of a bug |
| **RHEA** | Something new (*enhancement*) |

`dnf updateinfo list --security` shows only the first kind.

### Hold a version

You want to keep nginx at its present version:

```console
$ sudo dnf install 'dnf-command(versionlock)'
$ sudo dnf versionlock add nginx
Adding versionlock on: nginx-1:1.30.8-1.amzn2023.0.1.*
$ dnf versionlock list
nginx-1:1.30.8-1.amzn2023.0.1.*
$ sudo dnf versionlock delete nginx
Deleting versionlock for: nginx-1:1.30.8-1.amzn2023.0.1.*
```

`dnf-command(versionlock)` means "the package that adds this command". You do not need to know its name. The other way is `exclude=nginx*` in `/etc/dnf/dnf.conf`. Write down why you did it. A forgotten lock is a hole that nobody closes.

### History and undo

```fact
The diary also remembers people.
dnf knows for each number **who** typed it, **when**, and **what** exactly. After the sentence "I have not changed anything", this list is worth gold.
```

This is the best part of dnf. Each transaction has a number:

```console
$ dnf history
ID     | Command line             | Date and time    | Action(s)      | Altered
-------------------------------------------------------------------------------
    12 | -y downgrade nginx-1.30. | 2026-12-23 02:27 | Downgrade      |    3
    11 | -y upgrade nginx         | 2026-12-23 02:27 | Upgrade        |    3
    10 | -y install nginx-1.30.6  | 2026-12-23 02:27 | Install        |    8 E<
     9 | -y install git-core --se | 2026-12-23 02:26 | Install        |    7 >
```

| Column | Meaning |
| --- | --- |
| `ID` | The number |
| `Command line` | What was typed after `dnf`. The column is cut, and `dnf history info 10` shows it completely |
| `Date and time` | |
| `Action(s)` | `Install`, `Upgrade`, `Downgrade`, `Removed`, `R` for reinstall. Several types: `I, U` |
| `Altered` | How many packages changed |
| Letters at the end | `E`: finished, but with messages from a script. `*`: aborted. `#`: ended with an error. `>` and `<`: the package database was changed outside of dnf after or before it, for example with `rpm` |

| Command | Effect |
| --- | --- |
| `dnf history info 11` | All details: who, when, which packages, before and after |
| `dnf history list nginx` | Only transactions with this package |
| `sudo dnf history undo 11` | Do the opposite of number 11. Installed becomes removed, and upgraded becomes downgraded |
| `sudo dnf history undo last` | The same for the last one |
| `sudo dnf history rollback 9` | Undo everything after number 9 |

This was on another day, directly after `sudo dnf install tree`. The opposite of "install" is "remove":

```console
$ sudo dnf history undo last
Removing:
 tree       x86_64       1.8.0-6.amzn2023.0.2          @amazonlinux       113 k
```

Know the limits. The old version must still be in the repository. And only packages go back, not your data: if the new database program already changed its files, the old program may not be able to read them.

### Groups and modules

`dnf group list` shows sets of packages, for example `Development Tools`, and `sudo dnf group install 'Development Tools'` installs one.

RHEL 8 and 9 also have **modules**: several versions of one program, of which you choose one. `dnf module list nodejs` shows them, and `sudo dnf module enable nodejs:20` selects one. If a package is "missing" or "filtered out by modular filtering", look here. RHEL 10 does not use modules any more. Our system has none. *(Not run.)*

### The files of dnf

| Path | Contents |
| --- | --- |
| `/etc/dnf/dnf.conf` | Settings for all repositories |
| `/etc/yum.repos.d/*.repo` | Repositories |
| `/var/log/dnf.log` | What dnf did. `/var/log/dnf.rpm.log` has one line for each package |
| `/var/lib/rpm/rpmdb.sqlite` | The database of installed packages. On RHEL 8 it still has another format |
| `/var/cache/dnf/` | The catalogue and downloaded packages |

```ini
# /etc/dnf/dnf.conf
[main]
gpgcheck=True
installonly_limit=3
clean_requirements_on_remove=True
best=False
skip_if_unavailable=True
```

| Setting | Meaning |
| --- | --- |
| `installonly_limit=3` | Keep three kernels. New kernels are added and not replaced, so you can go back in the boot menu |
| `clean_requirements_on_remove` | `dnf remove` also removes dependencies that nobody needs |
| `best` | `True`: take the newest version, or stop with an error. `False`: take an older one if the newest does not fit |
| `skip_if_unavailable` | Continue if a repository does not answer |
| `proxy=http://proxy.example.com:3128` | Go through a proxy |

### When it does not work

| Message | Cause and answer |
| --- | --- |
| `Unable to find a match: NAME` | Wrong name (`dnf search`), the repository is off (`dnf repolist --all`), or it is in EPEL |
| `Failed to download metadata for repo 'X'` | The address is wrong, or the network, DNS or proxy. The line above shows the address and the HTTP status. `sudo dnf --disablerepo=X ...` lets you continue |
| `GPG check FAILED` | The package is not signed with a key that you accepted. Do not switch the check off. Find out which key is right |
| `Problem: ... conflicts with file from package` | Two packages bring the same file, often from two repositories |
| `nothing provides X needed by Y` | A repository is missing (often CRB or EPEL), or the package is for another version of the system |
| `Error: Transaction test error: ... needs 50MB more space` | The disk is full. `/boot` too: remove old kernels with `sudo dnf remove --oldinstallonly` |
| `Waiting for process with pid 812 to finish` | Another dnf is running, often the automatic update. Look at it with `ps -fp 812`, and wait |
| `This system has no repositories available through subscriptions` | RHEL is not registered |

**The database is damaged** ("rpmdb open failed"). This is rare, for example after a full disk or a power failure:

```bash
sudo cp -a /var/lib/rpm /root/rpm-backup      # first a copy
sudo rpm --verifydb                           # check. No output means healthy
sudo rpm --rebuilddb                          # build it again from its data
```

**An update was interrupted.** Then two versions of a package can be registered. `sudo dnf check` lists the problems, `dnf repoquery --duplicates` shows double packages, and `sudo dnf remove --duplicates` cleans up.

**Two ways around a problem.** `dnf upgrade --skip-broken` leaves out packages that do not fit. `--nobest` accepts a version that is not the newest. Both are for today only: what is left out stays old, perhaps with a security hole. Find the reason soon.

### From apt to dnf

| Task | Ubuntu | Red Hat |
| --- | --- | --- |
| Load the catalogue | `apt update` | Automatic, or `dnf makecache` |
| Install | `apt install X` | `dnf install X` |
| Update everything | `apt upgrade` | `dnf upgrade` |
| Remove with configuration | `apt purge X` | `dnf remove X`. Changed files stay as `.rpmsave` |
| Search | `apt search X` | `dnf search X` |
| Which package has this file? | `dpkg -S FILE`, `apt-file search` | `rpm -qf FILE`, `dnf provides` |
| Files of a package | `dpkg -L X` | `rpm -ql X` |
| Changed files | `dpkg -V X` | `rpm -V X` |
| Which versions exist? | `apt policy X` | `dnf --showduplicates list X` |
| Hold a version | `apt-mark hold X` | `dnf versionlock add X` |
| Undo | `apt history-undo ID` (Ubuntu 26.04) | `dnf history undo` |
| Repositories | `/etc/apt/sources.list.d/` | `/etc/yum.repos.d/` |
| Web server package and service | `apache2` | `httpd` |
| Log of logins | `/var/log/auth.log` | `/var/log/secure` |
| Administrator group | `sudo` | `wheel` |

**The login files are different, too.** On Red Hat, `authselect` writes `/etc/pam.d/system-auth` and `password-auth`. Changes by hand are lost. The lock after too many wrong passwords is switched on with `sudo authselect enable-feature with-faillock`. What this lock does is explained under [Hardening](/linux/26-hardening/).

## Worked example

**Problem:** "Since the night, the web server gives strange errors. Nobody changed anything."

1. **What changed?** Look at the newest packages:

   ```bash
   rpm -qa --last | head
   dnf history | head
   ```

   Transaction 11 at 02:27: `upgrade nginx`, 3 packages. So something changed.
2. **What exactly?** `dnf history info 11` shows `Upgrade nginx-1:1.30.8...` and `Upgraded nginx-1:1.30.6...`, the user, and the command.
3. **Did someone change files by hand?** `rpm -V nginx nginx-core`. `S.5....T.  c /etc/nginx/nginx.conf` says that the configuration is different from the package. This is normal, since it is ours. Program files are not in the list.
4. **Is there a new configuration that we did not take over?** `ls /etc/nginx/*.rpmnew`.
5. **Go back first, then search.** The users are waiting:

   ```bash
   sudo dnf history undo 11
   sudo systemctl restart nginx
   ```

6. **Do not stay there.** The update closed a security hole (`dnf updateinfo list`). Lock the version for now with `dnf versionlock add nginx`, write a ticket, find the cause on a test machine, and remove the lock again.

## Demo lab

You need a machine from the Red Hat family. The easiest one is a container. Docker must be installed (`sudo apt install docker.io` on Ubuntu). Files are in
[`labs/linux/27-packages-redhat`](https://github.com/prasaisushant/learn/tree/main/labs/linux/27-packages-redhat).

1. Start it: `sudo ./setup.sh`. You get a prompt inside the container. You are root there, so you do not need `sudo`.
2. `cat /etc/os-release`, `ls -l /usr/bin/yum`. Expected: `yum` is a link.
3. `dnf install tree`. Read the table and answer `y`. Then `rpm -ql tree | head -3` and `tree /etc/yum.repos.d`.
4. `dnf provides '*/bin/dig'`. Expected: a package `bind-utils`.
5. `dnf install nginx-1.30.6 nginx-core-1.30.6 nginx-filesystem-1.30.6`, then `dnf check-update; echo $?`. Expected: `100`.
6. `dnf updateinfo list`. Expected: at least one line with `Sec.`.
7. `dnf upgrade nginx`, then `dnf history`. Expected: three or more transactions.
8. `dnf history undo last`, then `rpm -q nginx`. Expected: 1.30.6 again.
9. `echo '# test' >> /etc/nginx/nginx.conf`, then `rpm -V nginx-core`. Expected: `S.5....T.  c /etc/nginx/nginx.conf`.
10. `exit`. The container and everything in it is deleted.

## Exercises

**Recall**

1. What is the difference between `rpm` and `dnf`?
2. What does each part of `bash-5.2.15-1.amzn2023.0.2.x86_64` mean?
3. What does exit code 100 of `dnf check-update` mean?

**Apply**

4. Which package owns `/usr/bin/ls`, and which configuration files does the package `nginx-core` have?
5. Show what `dnf upgrade --security` would do, and change nothing.
6. Install `git` without recommended packages, and then undo it with the history.

**Troubleshoot**

7. `dnf install htop` says "Unable to find a match" on AlmaLinux. What do you check?
8. nginx is installed on RHEL, but nobody can open the page. Name three things that are different from Ubuntu.
9. `rpm -V openssh-server` prints `S.5....T.    /usr/sbin/sshd`. What does it mean, and what do you do?

**Design**

10. 200 servers need security updates every week. How do you do it without a big failure?
11. A supplier says: "Set `gpgcheck=0`, then it works." What do you answer?
12. A scanner reports 40 holes because of old version numbers on RHEL. How do you find out what is real?

<details>
<summary>Solutions</summary>

1. rpm works with single packages and the local database. dnf uses repositories, solves dependencies, and calls rpm.
2. Name `bash`, version 5.2.15, release `1.amzn2023.0.2`, architecture `x86_64`. The epoch is missing, so it is 0.
3. There are updates. 0 means none, and 1 means an error.
4. `rpm -qf /usr/bin/ls` and `rpm -qc nginx-core`.
5. `sudo dnf upgrade --security --assumeno`
6. `sudo dnf install git --setopt=install_weak_deps=False`, then `sudo dnf history undo last`.
7. `htop` is in EPEL. `dnf repolist` shows if EPEL is on. If not, `sudo dnf install epel-release`.
8. The service does not start by itself (`systemctl enable --now nginx`), firewalld blocks port 80, and SELinux can refuse access to files in unusual places.
9. The program is not the one from the package. It has another size and content, and it is not a configuration file. Treat it as an incident: save the evidence, compare with a clean package (`dnf download openssh-server`, `rpm -K`), look at `rpm -qa --last` and the logs. Do not simply reinstall.
10. In groups: first test machines, then a few servers, then the rest, with checks between them. Take the packages from your own mirror with a fixed state, so that all groups get the same versions. `upgrade --security`, `needs-restarting -r`, and restarts behind a load balancer.
11. No. Then anybody who controls the server or the path to it can install programs as root on your machine. Ask for the public key, compare the fingerprint, and set `gpgkey`.
12. RHEL puts fixes into old versions. For each CVE, use `dnf updateinfo list --cve CVE-...` and `rpm -q --changelog NAME | grep CVE-...`, or let the scanner use Red Hat's own data (OVAL or CSAF, lists for machines that say which version closes which hole).

</details>

## Break-fix scenario

Time limit: 15 minutes. In the container from the lab, run `/lab/break.sh`.

**What the user reports:** "I can't install anything any more. `dnf install zip` fails. Also `tree` behaves strangely since yesterday."

There are three faults.

<details>
<summary>Solution</summary>

1. `dnf install zip` complains about the repository `lab-tools`, and stops because this repository has `skip_if_unavailable=0`. `dnf repolist` shows it, and `/etc/yum.repos.d/lab-tools.repo` has an address that does not exist. Delete the file, or set `enabled=0`.
2. Now it says `All matches were filtered out by exclude filtering for argument: zip`. `grep exclude /etc/dnf/dnf.conf` shows `exclude=zip*`. Remove the line.
3. `rpm -V tree` prints `S.5....T.    /usr/bin/tree`: the content is different, and there is no `c`, so it is not a configuration file. `dnf reinstall tree` brings the original back, and `rpm -V tree` is silent.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is `yum` on a current Red Hat system?
- An older tool with its own database
+ Another name for `dnf`
- The tool for graphical programs
! Both are links to the same program.

? Type the `rpm` command that shows which package the file `/etc/hosts` belongs to.
= rpm -qf /etc/hosts
! `f` stands for file.

? `rpm -V` prints `S.5....T.  c /etc/ssh/sshd_config`. What does it mean?
- The file is missing
+ Someone changed a configuration file. This is often normal
- The package is damaged and must be installed again
! `S` is the size, `5` the content, `T` the time, and `c` says configuration.

? You installed nginx with dnf. Why is it not running?
- The installation failed
+ Red Hat systems do not start services at installation
- The repository was not signed
! Use `systemctl enable --now nginx`.

? Type the command that undoes the last transaction.
= dnf history undo last
= sudo dnf history undo last
! `dnf history` shows all transactions with their numbers.

? `dnf check-update` ends with exit code 100. What happened?
- An error in the network
- The package database is damaged
+ Updates are available
! 0 means none, and 1 is an error.

? What does `gpgcheck=1` do?
- It encrypts the download
+ It checks that each package is signed with a key that you accepted
- It checks the free disk space
! Never switch it off to make an error go away.

? After an update there is a file `app.conf.rpmnew`. What is in use now?
+ Your own `app.conf`
- The new file `app.conf.rpmnew`
- Neither
! Compare both, and take over what is new.

? Which repository usually has `htop` for AlmaLinux and Rocky? Type its short name.
~ EPEL
! Extra Packages for Enterprise Linux.

? RHEL has `openssl-3.0.7-28.el9`, and version 3.0.7 has a known hole. Is the system open?
- Yes, always
- No, never
+ You cannot tell from the version. The fix may be in the release `28.el9`
! This is called a backport. Look at the security notice or the changelog.
```

## Common mistakes

- **Installing with `rpm -i --nodeps`.** The program is there, but it does not start. Use `dnf install ./FILE.rpm`.
- **`gpgcheck=0` "for a moment".** It stays for years.
- **Adding EPEL and five other repositories to a production server.** They replace each other's packages.
- **Forgetting firewalld and SELinux** after an installation.
- **Ignoring `.rpmnew` files.** After two years, the configuration no longer fits the program.

## In production

- **Containers:** in a Dockerfile, use one step: `RUN dnf install -y nginx && dnf clean all`. Otherwise, the catalogue stays in the image. Small images have only `microdnf`.
- **Many servers:** Red Hat Satellite, or your own mirror with `dnf reposync`, gives all servers the same state.
- **Image systems:** RHEL CoreOS and Fedora CoreOS use `rpm-ostree`. The system is changed as a whole, and you can go back at the next start.
- **Cloud:** Amazon Linux 2023 locks the repository to a version of the system. `dnf upgrade --releasever=VERSION` moves to a newer one.

## Oral questions

1. *What happens when you run `dnf install nginx`?* Strong answer: catalogue, dependencies, plan, download, signature check, test, rpm unpacks and runs scripts, database and history. ([Install a package](#install-a-package-and-read-the-output))
2. *An update at night broke a service. What do you do?* Strong answer: `rpm -qa --last`, history, undo, restart, lock, find the cause. ([History and undo](#history-and-undo))
3. *How do you add a third-party repository safely?* Strong answer: source, https, `gpgcheck`, fingerprint, priority or exclude. ([Repositories](#repositories))
4. *How do you find out if a program file was changed?* Strong answer: `rpm -V`, the letters, configuration or not, limits of this check. ([Were files changed?](#were-files-changed-rpm--v))
5. *Explain the main differences between Ubuntu and Red Hat for an administrator.* Strong answer: tools, services not started, SELinux and firewalld, names and paths, backports, history. ([From apt to dnf](#from-apt-to-dnf))

## Cheat sheet

| Task | Command |
| --- | --- |
| Install, remove | `sudo dnf install X`, `sudo dnf remove X` |
| Who owns this file? | `rpm -qf FILE` |
| Which package has this program? | `dnf provides '*/bin/NAME'` |
| Files, configuration files | `rpm -ql X`, `rpm -qc X` |
| Changed files | `rpm -V X` |
| Newest packages | `rpm -qa --last \| head` |
| Security updates | `sudo dnf upgrade --security` |
| History, undo | `dnf history`, `sudo dnf history undo ID` |
| All versions, older version | `dnf --showduplicates list X`, `sudo dnf downgrade X` |
| Hold | `sudo dnf versionlock add X` |
| Repositories | `dnf repolist --all` |

## Primary sources

- [`dnf(8)`](https://dnf.readthedocs.io/en/latest/command_ref.html), [`dnf.conf(5)`](https://dnf.readthedocs.io/en/latest/conf_ref.html)
- [rpm documentation](https://rpm.org/docs/), `man rpm`
- [Red Hat: managing software with DNF](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/managing_software_with_the_dnf_tool/index)
- [EPEL](https://docs.fedoraproject.org/en-US/epel/)

```next
You speak both dialects. A server that knows no `apt` does not frighten you any more.
Saturday, 11 o'clock, the café is full. The cash desk needs ten seconds for each coffee. You look at the CPU: it is doing **nothing**. And still, the machine reports a load of 9. How can a computer be overloaded and bored at the same time?
/linux/05-processes/ | Processes
```
