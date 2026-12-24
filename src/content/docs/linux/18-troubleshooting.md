---
title: Troubleshooting method
description: A repeatable way to find a fault on a Linux server under pressure, with a final lab that combines everything.
sidebar:
  order: 18
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, systemd 259.*

```story
3:20 in the morning. The phone. "The shop is down."
A year ago, you would have restarted everything and prayed. Now you sit up, switch on the light, and take a pen. Not a keyboard. **A pen.**
You know that beans does something every night at 3:14. You know that this is six minutes ago. And you know that this is exactly the moment when most people make their biggest mistake: they **believe** that they already know it.
```

```guess
? What do good people do first in an outage?
- Restart everything
- Look for the most frequent cause
+ Ask what exactly is broken, and since when
! It sounds too slow for an emergency. But whoever begins with the wrong assumption runs very fast in the wrong direction. The first five minutes with a pen save the next five hours.
```

## The basics first

You remember "higher or lower"? Somebody thinks of a number between 1 and 100. Nobody asks "Is it 37?". You ask "Is it above 50?". Each answer cuts the rest in half. You search for a fault in exactly the same way:

```scene
title Always cut in the middle
u laptop 0,0.6 "Customer"
n internet 25,0.6 "Network"
w server 50,0.6 "nginx"
a gear 75,0.6 "Shop"
d db 100,0.6 "Database"
step Somewhere in this chain, it is broken. There are five places. You do not begin at the left, and not at the right. | | hi u,n,w,a,d
step You ask in the **middle**: does nginx answer? It does, with "502". So everything on the left is healthy. | w>u "502" green | hi w
step Now the middle of the rest: does the shop run? It does. But its log says: "database: no answer". | w>a "ok" green ; a>d "no answer" red | hi a
step Two questions, and only **one** place is left. | | hi d
```

The whole method fits on a note that you can stick to your screen:

```boxes
title Eight steps
row Understand
seg 1 Symptom | what exactly? | blue
seg 2 Change | what is new? | blue
seg 3 Facts | look, do not touch | blue
row Test
seg 4 Idea | one sentence | orange
seg 5 Test | one cheap one | orange
row Finish
seg 6 Repair | the cause | green
seg 7 Check | as the user | green
seg 8 Write | cause, prevention | green
```

:::tip[First visit?]
This page has little to learn by heart, but much to practise. Read as far as [the paths](#paths-for-the-most-common-reports), then do the lab. The paths themselves are for looking up, when it happens.
:::

## Why this matters

Two engineers get the same outage. The first tries things: restarts, permission
changes, a rollback. After an hour the service works, and nobody knows why. It breaks
again the next day. The second one writes down each observation, tests one idea at a
time, and finds the cause in 20 minutes. Knowledge was equal. The method was not.

## Objectives

After this page you can:

- turn a vague report into a precise symptom
- follow a request through the layers of a host and find the first broken one
- form a hypothesis, and choose the test that rules out the most
- tell a workaround from a fix
- repair a server with several faults within 20 minutes
- write a short, blameless incident review

## Prerequisites

All earlier Linux pages. This one connects them.

## Mental model

```mermaid
flowchart TD
  A[1. Define the symptom] --> B[2. What changed?]
  B --> C[3. Collect facts without changing anything]
  C --> D[4. Form one hypothesis]
  D --> E[5. Test it with the cheapest test]
  E -->|wrong| C
  E -->|right| F[6. Make the smallest fix]
  F --> G[7. Verify from the user's side]
  G -->|symptom changed| C
  G -->|solved| H[8. Write down cause and prevention]
```

A changed symptom is progress. The first fault is gone, and you now see the next.

## In depth

### Troubleshooting in plain words

A doctor does not start with an operation. The doctor asks where it hurts and since when, measures the temperature, thinks of two or three possible illnesses, and does the test that separates them. Only then comes the treatment, and later a check whether it helped.

Bad troubleshooting looks different: change something, restart, change something else, restart, search the internet, copy a command. Sometimes it works. But then nobody knows why, and it comes back.

The whole method in one sentence: **find a test that cuts the possible causes in half, and repeat.** With 1000 possible causes, you need only about 10 good tests. For example, "does it work on the server itself?" divides the world into "the service" and "the way to it".

### The first five minutes on an unknown machine

These commands change nothing. Run them in this order and read each result before the next one:

| Command | Question | A bad sign |
| --- | --- | --- |
| `uptime` | Did it restart? How is the load? | Up since 5 minutes. A load far above the number of CPUs |
| `systemctl --failed` | Did something fail? | Any line |
| `df -h`, `df -i` | Is a disk full? | 100% |
| `free -m` | Is there memory? | `available` near 0 |
| `vmstat 1 5` | Who works: CPU, disk, swap? | High `wa`, or `si` and `so` above 0 in every line. Ignore the first line |
| `sudo ss -tlnp` | What does this machine do at all? | The expected port is missing |
| `sudo dmesg -T \| tail` | Does the kernel complain? | `I/O error`, `oom`, `link is down` |
| `journalctl -p err --since '1 hour ago'` | What do the services say? | A message that repeats |
| `journalctl --list-boots` | When did it restart? | A restart that nobody planned |


### 1. Define the symptom

"It doesn't work" cannot be tested. Ask:

- What exactly do you see? The full error text and the time.
- Who is affected? One user, one server, everybody?
- When did it last work?
- Can you repeat it? Find **one command** that shows the fault. You will use it after every change.

**Three alarms, and only one of you?** Ask two questions for each: **How many people** does it hit, and how badly? And **does it get worse**, or is there a way around it? A printer for one person waits. A disk that is full in twenty minutes does not.

### 2. What changed?

```story
You write down: "Symptom: every order ends with 502. Since 3:18."
What is new? The history of `apt`: nothing. The restarts: none. `journalctl --since 03:10` shows two lines. 03:14:00, cron starts the backup. 03:18:41, the database: `No space left on device`.
Four minutes lie between these two lines. You look at them, and you feel how your hands become calm.
```

Most faults follow a change.

```bash
journalctl --list-boots | tail -3                    # restarts
tail -20 /var/log/apt/history.log                     # packages
sudo find /etc -mmin -120 -type f                     # configuration, last 2 hours
journalctl --since '2 hours ago' -p warning           # new warnings
```

### 3. Collect facts, from the outside in

| Question | Command |
| --- | --- |
| Does the name resolve, and to what? | `getent hosts NAME` |
| Can I reach the port? | `curl -v`, `nc -vz HOST PORT` |
| Is something listening, and what? | `sudo ss -tlnp` |
| Is the service running? | `systemctl status NAME` |
| What does it say? | `journalctl -u NAME -n 50` |
| Is there space, are there inodes? | `df -h`, `df -i` |
| Is there memory? | `free -m`, `journalctl -k -g oom` |
| May it access its files? | `namei -l PATH`, `sudo -u USER cat FILE` |
| Is a security module involved? | `journalctl -k -g DENIED` |
| Is a firewall involved? | `sudo nft list ruleset` |

**Ask the internet, but ask well.** You have an error message:

```text
Dec 23 16:01:07 web1 myapp[4711]: user anna: SSL routines::wrong version number (10.0.5.7)
```

Search only for the part that is the same for everybody, in quotes, together with the program: `"wrong version number" openssl curl`. Leave out the time, the process ID, the host, the user and the address. They exist only at your place, so nobody else has them. And they are nobody's business.

Then look at the results in this order: the official documentation, the list of known faults of the project, and only then forums. Compare the version and the date. An answer from 2014 can be wrong today. Never run a command that you do not understand.

**Eighty alarms in one minute** are not eighty faults. Do not start at the top of the list. Look for the **first** alarm, and ask what all these machines share: a switch, a rack, a storage, the DNS server, a host for virtual machines. Test the idea: do machines **without** this part work well? Then call the team that is responsible, and check at the end that all alarms are gone.

### 4 and 5. One hypothesis, one cheap test

```guess
? Your idea was wrong. The test shows it clearly. How good is this result?
- Bad, you have lost time
+ Very good, you have crossed out half of the possibilities
- It means nothing
! Whoever only looks for proof of their own idea finds some, always. So choose a test that could **prove you wrong**. If the idea survives such a test, you can rely on it.
```

Say it as a sentence that can be wrong: "The service cannot write, because the
filesystem is full." Then choose a test that would prove it wrong. `df -h` takes a
second.

Good and bad hypotheses:

| Bad | Good | Test |
| --- | --- | --- |
| "Something is wrong with the network" | "The firewall of the server drops port 443" | `tcpdump` on the server: does the SYN arrive? |
| "The database is slow" | "The queries wait for the disk" | `iostat -xz 1`: `r_await` |
| "It is probably the update" | "The update changed the library X" | `history.log`, then test with the old version |

If a test shows that you were wrong, this is **progress**. You have crossed out something.

Prefer tests that split the problem in half. Checking the port locally on the server
divides everything into "the service" and "the way to it".

Change one thing at a time, and undo a change that did not help.

### Paths for the most common reports

Each path starts with the report, and every question divides the causes. Follow it from the top.

**"The website does not open."**

1. `getent hosts NAME`: is the address correct? If not: DNS.
2. `curl -v https://NAME/` from outside. **Refused:** the machine lives, the service does not listen there. **Timeout:** the way or a firewall. **An HTTP code:** the way is fine, go to step 5. **Certificate error:** see below.
3. On the server: `sudo ss -tlnp`. Does it listen, and on which address? `127.0.0.1` is not reachable from outside.
4. On the server: `curl http://127.0.0.1/`. If this works, the fault is between the client and the server: firewall, security group, load balancer.
5. **502 or 504** come from the proxy: the application **behind** it is away or too slow. **500** comes from the application: read its log. **403**: permissions. **404**: the wrong path, or the wrong **virtual host** (one web server can have several websites, and it chooses by the name in the request).

**502, and the application runs.** A proxy such as nginx often talks to the application over a [Unix socket](/linux/11-networking/#listening-sockets-ss), which is a file. The number at the end of its error line tells you which of three faults it is:

| Error in the log of nginx | What it means | What to check |
| --- | --- | --- |
| `(2: No such file or directory)` | The file is not there | Does the application run? Do both use the same path? Is the directory in `/run` missing after a reboot? |
| `(13: Permission denied)` | The file is there, but nginx may not use it | To connect, you need the right to **write** to the socket, and `x` on every directory above it: `namei -l /run/app/app.sock`. The user of nginx is often `www-data`. Then SELinux |
| `(111: Connection refused)` | The file is there, but nobody listens | The application crashed and left the file behind. `sudo ss -xlp` does not show it. Restart the application |

We checked two of them with a small program whose socket has the mode `0600`: another user got `Permission denied`, and after the end of the program `ls` still showed the file, but `curl --unix-socket /tmp/app.sock http://x/` said `Connection refused`.

**"A service does not start."**

1. `systemctl status NAME`: the result and the exit code.
2. `journalctl -u NAME -b`: go up to the **first** error, not the last one.
3. `systemctl cat NAME`: which command, which user, which files?
4. Is there a check of the configuration? `nginx -t`, `sshd -t`, `apachectl configtest`.
5. Start the same command by hand, as the same user: `sudo -u USER COMMAND`. If this works, the difference is the environment: variables, directory, sandbox, SELinux.

**"The server is slow."**

1. For all, or only for one program? Since when?
2. `vmstat 1 5`. `r` above the number of CPUs: CPU. `wa` or `b`: disk. `si`/`so`: memory. `st`: the host of the virtual machine takes time away.
3. CPU: `top`, then `perf top`. Disk: `iostat -xz 1`, then `sudo pidstat -d 1` for the process. Memory: `ps aux --sort=-rss | head`.
4. Nothing of that? Then the program **waits**: for a database, for DNS, for a lock. `strace -p PID`, `ss -tnp`.

All details are on the [Performance page](/linux/16-performance/).

**"No space left on device."**

1. `df -h PATH`: is the disk full?
2. No? `df -i PATH`: are the inodes full?
3. No? A quota, or the limit of `inotify` (then the message comes from a tool that watches files).
4. Full? `sudo du -xh --max-depth=1 /var | sort -h`: where?
5. `du` finds much less than `df` says? A deleted file is still open: `sudo lsof +L1`. Or files under a mount point.

**"I cannot log in with SSH."**

1. Timeout, refused, or `Permission denied`? The first two are the network.
2. `ssh -v`: which keys does the client offer?
3. On the server, over the console: `journalctl -u ssh -n 20`. The server writes the real reason, and the client hides it.
4. Usual reasons: wrong user name, permissions of `~/.ssh`, an expired account, `AllowGroups`, a full disk.

**"It worked yesterday, and nobody changed anything."**

Something did change. Ask these questions:

1. A restart? `journalctl --list-boots`. Somebody used `start` without `enable`, or `sysctl -w` without a file.
2. An automatic update? `/var/log/apt/history.log`.
3. Did something **expire**? A certificate, a password, a license, a token, a lease.
4. Did something **fill up**? A disk, inodes, a table, a queue.
5. Did something change **elsewhere**? DNS, a firewall, the other side.

**Certificate errors.** This asks a server for its certificate, and prints the important parts:

```bash
echo | openssl s_client -connect HOST:443 -servername HOST 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

| Part | Meaning |
| --- | --- |
| `echo \|` | Send an empty line, so that the first command ends and does not wait for your keyboard |
| `s_client` | A test client for encrypted connections |
| `-connect HOST:443` | Where to connect |
| `-servername HOST` | Which website you want. One address can serve many names, each with its own certificate |
| `2>/dev/null` | Throw messages about the connection away |
| `x509 -noout` | Read the certificate, and do not print it in its encoded form |
| `-subject`, `-issuer` | For whom it is, and who signed it |
| `-dates` | First and last day |
| `-ext subjectAltName` | The list of names for which it is valid |

```text
subject=CN=www.lab.test
issuer=CN=Lab Intermediate CA
notBefore=Dec 23 03:49:13 2026 GMT
notAfter=Mar 23 03:49:13 2027 GMT
X509v3 Subject Alternative Name:
    DNS:www.lab.test
```

Now go through the possible causes:

1. **Expired?** `notAfter` is in the past.
2. **Wrong name?** The name that you called must be in the list `Subject Alternative Name`. Do not look at `subject`: programs ignore it.
3. **Unknown issuer, or a missing intermediate certificate?** Run `s_client` again without the second command, and read the line `Verify return code`. `0 (ok)` is good. `21 (unable to verify the first certificate)` means that the server sends an incomplete chain. Browsers often hide this, and scripts fail.
4. **Wrong clock?** Everything looks correct, but the client says "expired" or "not yet valid". Run `date` on the client.

The repair for each case is on the [networking page](/linux/11-networking/#certificates-who-is-on-the-other-side).

**The shell itself is slow.** The prompt needs seconds to appear, or each key waits:

| What is slow? | Look at |
| --- | --- |
| Only the login over SSH | `ssh -v`: where does it wait? Often DNS or a login directory |
| Each new window | Your own start files. `time bash -i -c exit` measures them, and `time bash --norc -i -c exit` is without them. `bash -xi -c exit` shows the line that waits |
| Every command | Load, memory, or a home directory on a dead network disk |
| Only typing over SSH | The way there. `ping` and `mtr` show delay and loss |

### Faults that come and go

These are the hardest, because you look and everything is fine. Do not wait for luck:

1. **Write down the times** of the last three failures. Every full hour? A cron job. Every 30 days? A certificate or a lease. Only at peak hours? A limit.
2. **Let the machine watch.** A small loop writes one line per minute, so that you have data from the bad moment:

   ```bash
   while true; do
     echo "$(date '+%F %T') $(curl -so /dev/null -m 5 -w '%{http_code} %{time_total}' http://127.0.0.1/) load=$(cut -d' ' -f1 /proc/loadavg)"
     sleep 60
   done >> /tmp/watch.log
   ```

In `date`, `%F` is the date (2026-12-23), and `%T` the time (04:39:50). `%s` is the number of seconds since 1970, which is useful in file names.

3. **Use the history** that is already there: `sar -q -f /var/log/sysstat/sa23`, the journal, the monitoring.
4. **One of several servers?** If about every third request fails, one of three machines behind the load balancer is broken. Ask each one directly.
5. **DNS with several addresses** behaves the same way: `dig +short NAME`, and test each address with `curl --resolve NAME:443:ADDRESS https://NAME/`. This means: for this name and this port, use this address, and do not ask DNS. The name stays the same, so the certificate still fits.

### Is the hardware at fault?

Software is guilty nearly always. But a dying part gives very strange faults: programs crash in different places, files are damaged, or a server restarts without a reason. The kernel usually says it in `sudo dmesg -T` or `journalctl -k`:

| Part | Search for | Then |
| --- | --- | --- |
| Memory | `EDAC`, `CE`, `UE`, `Hardware Error` | See below |
| CPU | `mce`, `Machine check`, `thermal`, `throttled` | Too hot: fans, dust. Otherwise the maker |
| Disk | `I/O error`, `critical medium error`, `ata... failed command`, `nvme... timeout` | `smartctl -a`, see [Storage in depth](/linux/25-storage-advanced/) |
| Network card | `Link is Down`, `tx timeout` | Cable, port of the switch, `ethtool -S` |

**Memory errors.** Servers have **ECC memory**. In plain words: each number is stored together with a check digit, so that the memory can notice a wrong bit and repair it. The part of the kernel that reports this is called **EDAC**:

```text
EDAC MC0: 1 CE memory read error on CPU_SrcID#0_Channel#1_DIMM#0
```

- **CE**, corrected error: one bit was wrong and was repaired. **No data is damaged.** One CE in a year is normal. Many from the same place mean that the module is dying.
- **UE**, uncorrected error: too much was wrong. The data is lost. The kernel ends the program, or stops the whole machine, so that wrong data does not spread.

The line names the place: memory controller 0, channel 1, module (DIMM) 0. So plan to replace exactly this module in the next days, count the errors (`ras-mc-ctl --summary` from the package `rasdaemon`), and move important services away. Computers without ECC show no message at all. There, `memtest86+` from the GRUB menu tests the memory. *(The line is an example from the documentation style of the kernel. We have no broken memory here.)*

**Two messages that people mix up:**

| Message | Meaning |
| --- | --- |
| `soft lockup - CPU#2 stuck for 22s!` | A **CPU** works in the kernel without a break and lets nobody else in. A mistake in a driver. In a virtual machine: the host gave it no time |
| `task X blocked for more than 120 seconds` | A **task** sleeps and waits, usually for a disk or for NFS |

The first one works too much, and the second one cannot work at all.

**Too hot?** `sensors` (package `lm-sensors`) shows temperatures and fans. On a server, `sudo ipmitool sensor` asks the BMC. If a CPU is too hot, it slows itself down. This is called **throttling**.

**`soft lockup - CPU#3 stuck for 22s! [name:1234]`.** This is only a warning. The program in brackets was on this CPU and did not let go of it for a long time. The kernel does not kill it. If it happens once in a virtual machine, the host was often overloaded. If it comes again and again with the same name, look at this program or its driver.

**The server does not answer at all.** Go from the power to the network:

1. **Does it have power?** Servers have a small second computer for this, the **BMC** (names: iDRAC, iLO, IPMI). It has its own address and works also when the server is off.
2. **What does the BMC say?** `ipmitool` asks it, from the server itself or from another machine:

   | Command | Shows or does |
   | --- | --- |
   | `sudo ipmitool chassis status` | Is it on? Why did it switch off the last time? |
   | `sudo ipmitool sel list` | The diary of the hardware: power supplies, memory errors, temperature |
   | `sudo ipmitool chassis power on` | Switch it on. `soft` asks the system to shut down properly, so try this first. **Careful:** `cycle` (off and on again) and `off` cut the power at once, like pulling the plug. Data that is not yet written is lost |
   | `sudo ipmitool lan print` | The address of the BMC |
   | `ipmitool -I lanplus -H BMC -U admin sel list` | The same from another machine. It asks for the password |

3. **What is on its screen?** `ipmitool ... sol activate` brings the serial console over the network. (Enter and then `~.` ends it. If you are connected over SSH, type `~~.`, because a single `~.` ends your SSH session.) The web page of the BMC often shows the screen, too.
4. **It has booted, but nobody reaches it.** Then it is the network. Test from a machine in the same network.

**Temperatures.** `sensors` (package `lm-sensors`) prints them. Run `sudo sensors-detect` once before. `+78.0°C (high = +80.0°C, crit = +100.0°C)` means: now 78, a warning from 80, and at 100 the machine protects itself.

*Our machine is a virtual one, so we ran none of this.*

| Message or sign | Meaning and first step |
| --- | --- |
| `rejecting I/O to offline device` | After many errors, the kernel has given the disk up. First bring the device back (cable, controller, storage), then save the data, and only then run `fsck` |
| `ata5: ...` Which disk is this? | `ls -l /sys/block/` shows links, and one of them contains `ata5`. Or compare the model with `lsblk -o NAME,MODEL,SERIAL` |
| The network goes away and comes back, all the time | The connection *flaps*. Check the cable, the plug and the port of the switch first |
| `PCIe Bus Error: severity=Corrected` | A card had transmission errors, and the hardware has repaired them. No data is lost. Check the seat of the card, the slot and the firmware. `pci=noaer` only hides the message |
| `sha256sum` of one file gives another result each time | Bad **memory**. It damages the data on the way to the disk, and RAID and backup then store the wrong data faithfully. After the exchange, compare your data with old checksums |

**How long does the kernel wait for a disk?** `cat /sys/block/sda/device/timeout` shows it, usually 30 seconds. After this, it begins to repair or gives up. For disks from a storage network, the maker often recommends a higher number.

**After a power cut, the server stays off.** Linux cannot decide this. It is a setting in the firmware: *Restore on AC power loss*. Set it to "always on" or "last state". Over the management card: `ipmitool chassis policy always-on`.

**When is a restart not enough?** A normal restart does not take the power away. A card that hangs, or a new firmware, often needs a real power cycle: off, wait, on.

### Errors and their first suspects

| Error text | First suspects | Page |
| --- | --- | --- |
| No such file or directory | Path, missing interpreter, missing mount | [Shell](/linux/01-shell/) |
| Permission denied | Parent directory, ACL, security module | [Permissions](/linux/03-permissions/), [SELinux and AppArmor](/linux/14-mandatory-access/) |
| No space left on device | Blocks, inodes, deleted open files | [Files](/linux/02-files/) |
| Read-only file system | Disk errors, mount options, sandbox | [Storage](/linux/09-storage/) |
| Address already in use | Another process on the port | [Networking](/linux/11-networking/) |
| Cannot assign requested address | Bound to an address that this host does not have | [Networking](/linux/11-networking/) |
| Connection refused | Not running, or listening elsewhere | [Networking](/linux/11-networking/) |
| Connection timed out | Firewall, routing, host down | [Firewalls](/linux/13-firewalls/) |
| Too many open files | Limits, or a leak | [Tracing](/linux/17-tracing/) |
| Killed, exit code 137 | OOM killer or a stop timeout | [Control groups](/linux/15-cgroups/) |
| Start request repeated too quickly | Read the first failure | [systemd](/linux/07-systemd/) |

### 6. Fix, workaround, or cover-up?

```story
`df -h`: `/` is 100% full. `findmnt /mnt/backup`: nothing. The backup disk is not there. **Again.**
You remember. In the back room lies the cable, beside a vacuum cleaner. Last time, you plugged the disk in again and were content. That was a workaround. The cause was still there: a script that never asks whether its disk exists, and a `nofail` that says nothing.
This time, you do four things. You delete tonight's wrong copy, and the shop is back at 3:41. You plug the disk in. You turn the old `$OLD/*` into `"${OLD:?}"/*`, so that an empty word can never delete everything. And you write **one line** at the top of the script:
`mountpoint -q /mnt/backup || { logger -t backup -p user.err "backup disk missing"; exit 1; }`
`mountpoint -q` asks without a word: "Is something mounted here?" If not, `logger` writes an error into the journal, and the script stops. A simple `echo` would not be enough: cron throws the output away if the server has no mail. And your monitoring now looks each morning for the line "backup finished". If it is missing, your phone rings. **This** was the repair.
```

- **Workaround:** restores service, and the cause remains. Good in an outage, if you record it.
- **Fix:** removes the cause.
- **Cover-up:** hides the symptom and removes protection, such as `chmod 777`, `setenforce 0`, or a restart every hour from cron.

In an outage, restore service first. But save the evidence: copy logs, `ps`, `ss` and
`dmesg` output **before** you restart.

### 7. Verify

```scene
title "The service is running" is not a proof
s gear 0,0.6 "Service" "active"
p phone 50,0.6 "Port" "answers"
u person 100,0.6 "User" "can order"
s>p "not enough" red
p>u "not enough" orange
```

Use the command from step 1, from the user's side. "The service is running" is not a verification. "The user can order" is one. Then ask four questions:

1. Does it survive a restart of the service?
2. Does it survive a reboot? Is everything `enabled`, in `fstab`, in a file and not only in memory?
3. Did the repair break something else? Look at the errors of the last 10 minutes: `journalctl -p err --since '10 min ago'`.
4. Did I take back all temporary changes: debug logs, open firewall rules, `setenforce 0`?

### 8. A five-line incident review

```story
You write it at breakfast.
Five lines, and no name of a guilty person. Here they are:
```

```text
Impact:      The shop refused all orders for 23 minutes, at night.
Cause:       The backup disk was not mounted. The backup filled the system disk instead.
Detection:   A customer called. No alert fired.
Fix:         Deleted the wrong copy. Connected the disk.
Prevention:  The script checks the mount and fails loudly. Alert at 80% disk use.
```

Not one word about the person with the vacuum cleaner. A cable that one can pull out by accident **will** be pulled out. The fault is a system that says nothing about it.

A second example, from another shop:

```text
Impact:      Orders failed for 24 minutes for all users.
Cause:       A metrics job filled the data volume and kept a deleted file open.
Detection:   A customer called. No alert fired.
Fix:         Stopped the job. The volume went from 100% to 1%.
Prevention:  Separate volume for metrics. Alert at 80% for space and inodes.
```

Write about systems, not people. "The script had no check for an empty variable" can be
fixed. "Sam made a mistake" cannot.

**Ask "why?" five times.** The disk was full. Why? The logs were not turned. Why? The rule was missing. Why? It was forgotten when the server was built. Why? The server was built by hand. Now you have something that you can really change: build servers with a script. The first answer would only have given you a clean disk.

**Write a runbook.** This is a short page for **one** known alarm: how do I check it, how urgent is it, what can I do safely, what must I **not** do, and whom do I call? The person who reads it at 3 o'clock in the night will thank you.

### Before a change: write a plan

Most outages come from changes. A pilot with 20 years of experience still reads a checklist before each start. A **change plan** is this checklist. It fits on one page:

| Part | Question | Example: new version of PostgreSQL |
| --- | --- | --- |
| **What and why** | What changes, and what stays as it is? | Version 17 to 18 on `db1`. Nothing on `db2` |
| **Risk** | Who notices if it goes wrong, and how bad is it? | The shop is offline. About 40 orders per hour |
| **Test** | Where did you try exactly these steps? | On a copy of the machine, on Monday. It took 22 minutes |
| **Steps** | Every command in order, with the expected result | 1. Stop the shop. 2. Back up, and check the backup. 3. ... |
| **Time window** | When, how long, and who has agreed? | Tuesday 22:00 to 23:30, agreed by the shop team |
| **Tell people** | Who hears of it before, and after? | Support, one day before. A message at the start and at the end |
| **Way back** | How do you undo it, and how long does this take? | Start the old version with the old data, 10 minutes |
| **Stop point** | Until when do you try, and then go back? | If it does not run at 23:00, we go back |
| **Success** | How do you know that it worked? | A test order goes through. No new errors for 15 minutes |

The two parts that people forget:

1. **The stop point.** At 23:00, everybody believes that the fault will be found in five minutes. Decide the time **before**, when you are calm. It must leave enough time for the way back.
2. **A tested way back.** "We restore the backup" is not a plan if the restore takes six hours. Ask for each step: can it be undone? After the first step that cannot be undone, for example new data in the new format, there is no simple way back. Write this line into the plan.

During the change, one person types and another one reads the plan aloud. Do not add a small extra change. Afterwards, write down what was different from the plan.

A small change needs only a small plan. But the questions "what if it fails?" and "how do I know that it worked?" are free, so always ask them.

**Not on Friday afternoon.** If something breaks slowly, you will notice it when nobody is there. Change things in the morning, when everybody is awake and the next day is a working day.

**Two ways to change a server:**

| Way | Gain | Price |
| --- | --- | --- |
| **In place**: change the running one | Simple. Good for small changes and for servers with a lot of data | The way back is work |
| **Blue/green**: build a second one beside it, test it, then send the guests there | The way back takes a second: send them back | Everything twice, and both must share the data |

**Switch off a whole rack.** The order goes from the users to the ground: web servers, applications, databases, other guests, the DNS server, then the hosts of the virtual machines, and the storage at the very end. Switch on in the opposite order, and check each step. Look for circles before: does a host need a DNS server that runs as its own guest? Then write the addresses of the base into `/etc/hosts`.

**Update two servers that stand in for each other** (active and passive):

1. Check that both are healthy and have the same data.
2. Update the **passive** one, restart it, and check it.
3. Switch over. There is a short break.
4. Update the other one.

If something goes wrong after step 3, switch back to the server that is not updated yet. So never update both at once.

### Working while others watch

- Say what you think: "It times out and is not refused, so I check the path before the service."
- Say when you do not know, and how you will find out: `man`, `--help`, a small test.
- Read the error aloud. It often contains the answer.
- Type slowly. A wrong command costs more time than a slow one.
- Sum up now and then: what is known, what is ruled out, what comes next.

### Commands for collecting facts

**What changed today?** `-newermt` compares the time of the last change with a date:

```bash
sudo find /etc -type f -newermt "$(date +%F)"
```

**Save the state before a restart.** `{ ...; }` groups commands, so that one redirection catches the
output of all:

```bash
sudo bash -c '{ date; uptime; ps -eo pid,ppid,stat,rss,cmd; ss -tunap; df -h; df -i; free -m;
  journalctl -p err -n 100 --no-pager; } > /tmp/state.txt 2>&1'
```

In `ss -tunap`, `-t` and `-u` are TCP and UDP, `-n` means numbers, `-a` all sockets, and `-p` the
process. `--no-pager` prints the log directly.

**Two of ten servers fail.** Collect the same facts on a good one and a bad one, and compare them. The
differences are your suspects:

```bash
mkdir -p good bad
for h in good bad; do
  server=web1; [ "$h" = bad ] && server=web7
  ssh "$server" 'dpkg -l'                        > "$h/packages.txt"
  ssh "$server" 'sudo sysctl -a'                 > "$h/sysctl.txt"
  ssh "$server" 'systemctl list-unit-files'      > "$h/units.txt"
  ssh "$server" 'uname -r; cat /proc/cmdline; ip route; df -h' > "$h/system.txt"
done
diff -r good bad
```

`web1` works and `web7` does not. Each line writes the answer of one server into a file on your own machine. `diff -r` compares all files of the two directories. Lines with `<` are from the good one, and lines with `>` from the bad one.

**Give a file to a service.** If a service runs as its own user, it must be able to read its files.
`chown USER:GROUP FILE` changes the owner, and `chgrp GROUP FILE` only the group. Mode 640 with the
group of the service is usually right for a configuration file.

**What was changed in the night?** `-newermt` also takes a time. For a time window, you need it twice, the second time with `!` (not):

```bash
sudo find / -xdev -type f -newermt '2026-12-20 22:00' ! -newermt '2026-12-21 02:00' -ls
```

`-newerct` asks for the ctime in place of the mtime. So it also finds files whose time was turned back with `touch`.

## Worked example

**Report:** "The shop is down."

1. **Symptom.** `curl http://shop.lab.internal:8088/` hangs. A timeout, not a refusal.
2. **Outside in.** `getent hosts shop.lab.internal` gives `203.0.113.10`. `ip -br addr` shows that this host does not have that address.
3. **Hypothesis:** the name points to the wrong machine. **Test:** `curl http://127.0.0.1:8088/`, which avoids the name. The answer is a directory listing and not the shop.
4. That answers two questions at once. The name is wrong, **and** another program holds the port. `sudo ss -tlnp 'sport = :8088'` names it.
5. Fix the name first, test with the original command, and note the new symptom.

The final scenario below begins like this and continues. Try it before you read the
solution.

## Demo lab

Files are in
[`labs/linux/18-troubleshooting`](https://github.com/prasaisushant/learn/tree/main/labs/linux/18-troubleshooting).

1. `sudo ./setup.sh`. It installs a small shop with its own data volume.
2. `curl http://shop.lab.internal:8088/`. Expected: `order saved`.
3. Learn the healthy system before it breaks. Write down the output of `systemctl cat lab-shop`, `sudo ss -tlnp`, `df -h /srv/lab-shop`, `namei -l /srv/lab-shop/orders` and `cat /etc/lab-shop/app.conf`.
4. Continue with the break-fix scenario.

## Exercises

**Recall**

1. What are the eight steps?
2. What should you save before you restart a broken service?
3. What makes a good hypothesis?

**Apply**

4. Write one command that shows files changed in `/etc` today.
5. Write a script that saves the state of a server (processes, sockets, disks, memory, last errors) to one file.
6. Turn "email is slow" into five precise questions.

**Troubleshoot**

7. A service works after a restart and fails again after about two days. How do you approach it?
8. Two of ten identical servers fail. What do you do?
9. You fixed a fault and the symptom did not change at all. What does that mean?

**Design**

10. Which five alerts would have found the faults on these pages before a user did?
11. How do you train a team in troubleshooting?
12. When should you stop investigating and rebuild the server?

<details>
<summary>Solutions</summary>

1. Symptom, changes, facts, hypothesis, test, smallest fix, verification, record.
2. Logs, process list with states, open files and sockets, memory and disk use, kernel log.
3. It is specific, can be proven wrong, and leads to a cheap test.
4. `sudo find /etc -type f -newermt "$(date +%F)"`
5. For example `{ date; uptime; ps -eo pid,ppid,stat,pcpu,rss,cmd; ss -tunap; df -h; df -i; free -m; journalctl -p err -n 100 --no-pager; } > "/tmp/state-$(date +%s).txt" 2>&1`, run as root. (`%s` gives the seconds since 1970, so each file has another name.)
6. Sending or receiving? For whom? Since when? How many seconds, against how many normally? For all messages, or only large ones?
7. Something grows: memory, open files, connections, disk use or a certificate age. Record these values over time and compare them with the moment of failure.
8. Compare a good and a bad one: packages, configuration (`diff`), kernel, load, network path. The difference is your list of suspects.
9. Your fix did not concern the cause, or was not applied. Undo it, and check that you are testing the right system.
10. Disk space and inodes, failed units, memory pressure or OOM kills, service latency and errors from outside, and missing success reports from jobs.
11. Regular break-fix sessions with a timer, a shared method, reviews without blame, and rotation of who leads.
12. When a rebuild is faster than the diagnosis and the data is safe. Keep a copy of the disk if the cause is unknown or an intrusion is possible.

</details>

## Break-fix scenario

Time limit: **20 minutes**. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "The shop is down. `curl http://shop.lab.internal:8088/`
should print `order saved`."

There are five faults. Use only man pages, `--help` and your notes from the healthy
system. Write down each hypothesis and its test.

<details>
<summary>Solution</summary>

1. **Name.** `getent hosts shop.lab.internal` gives 203.0.113.10. Correct the line in `/etc/hosts` to 127.0.0.1.
2. **Configuration not readable.** `journalctl -u lab-shop` shows `PermissionError` for `/etc/lab-shop/app.conf`. It is mode 600 and owned by root, but the service runs as `labshop`. Best fix: `sudo chgrp labshop /etc/lab-shop/app.conf && sudo chmod 640 /etc/lab-shop/app.conf`.
3. **Port taken.** The log now says `Address already in use`. `sudo ss -tlnp 'sport = :8088'` shows another Python process, and `systemctl status PID` names `lab-legacy`. Stop it, then restart `lab-shop`.
4. **Directory owner.** The shop answers `cannot save order`, and its log says "Permission denied" for `/srv/lab-shop/orders`. The directory belongs to root. Fix: `sudo chown labshop:labshop /srv/lab-shop/orders`.
5. **Disk full.** The log now says "No space left on device". `df -h /srv/lab-shop` shows 100%, but `du` finds almost nothing. `sudo lsof -a +L1 /srv/lab-shop` shows a deleted file held by `lab-metrics`. Stop that unit.

Then `curl` prints `order saved`. Write the five-line review, with one prevention for
each fault.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do you need before you change anything?
- Permission to restart the server
+ One command that shows the fault, and saved evidence
- A list of possible fixes
! You use the same command after each change.

? Why do you change only one thing at a time?
- It is a rule of systemd
+ Otherwise you do not know which change helped
- It is faster
! Undo a change that did not help.

? The error changes from "timed out" to "refused". What does it mean?
- It got worse
+ Progress: a host now answers
- Nothing changed
! Now check whether the service listens.

? Which test best separates "the service" from "the network"?
- A reboot
- A ping to the server
+ Connecting to the port on the server itself
! If it works locally, look at the way to the server.

? What is wrong with `chmod -R 777` against a 403 error?
- It is too slow
+ It hides the cause and lets every user change the files
- It works only for root
! Find the one missing permission with `namei -l`.

? When is a workaround acceptable?
- Never
+ When service must be restored first, and the cause is recorded
- Always, if users are happy
! The cause must be followed up.

? Which file shows the packages that apt changed yesterday? Type the full path.
= /var/log/apt/history.log
! Most faults follow a change.

? Why do you test file access as the user of the service and not as root?
+ Root bypasses the mode bits
- Root is slower
- Root cannot read logs
! `sudo -u USER cat FILE` shows what the service sees.

? A program logs "Cannot assign requested address". What does this mean?
- The port is in use
+ It wants to use an IP address that this host does not have
- The DNS server is down
! Compare its configuration with `ip -br addr`.

? What belongs in an incident review?
- Who made the mistake
+ How to prevent the fault next time
- Only the time of the repair
! Write about systems and not about people.
```

## Common mistakes

- **Restarting first.** It may help, but it destroys the evidence.
- **Believing the first explanation.** Look for the fact that would prove it wrong.
- **Fixing what looks odd instead of what is broken.**
- **Stopping when the symptom is gone,** without knowing the cause.

## In production

- **Containers:** the same questions apply, inside the right namespace. The image, the command and the environment are the usual changes.
- **Kubernetes:** go from the outside in: Ingress, Service, endpoints, pod, container. `kubectl describe` and `kubectl get events` answer "what changed".
- **Cloud:** the audit log (CloudTrail, Azure activity log, Google Cloud Audit Logs) shows who changed what and when. Check the provider's status page early.

## Oral questions

1. *Tell me about a hard fault that you solved.* Strong answer: symptom, wrong ideas and how you ruled them out, cause, proof, prevention. ([Define the symptom](#1-define-the-symptom))
2. *A site is slow for some users. Where do you start?* Strong answer: which users, what they share, measurement from their side, then halving the path. ([Common reports](#paths-for-the-most-common-reports))
3. *How do you work when you do not know the system?* Strong answer: outside in, logs, unit files, open ports, comparison with a healthy one, and saying what is unknown. ([The first five minutes](#the-first-five-minutes-on-an-unknown-machine))
4. *When do you ask for help?* Strong answer: early with a summary of facts, a time limit, the impact on users. ([Working while others watch](#working-while-others-watch))
5. *How do you stop a fault from coming back?* Strong answer: cause and not symptom, an alert, a test, automation, and a review without blame. ([Incident review](#8-a-five-line-incident-review))

## Cheat sheet

The first two minutes on an unknown server:

```bash
uptime; free -m; df -h; df -i
systemctl --failed
journalctl -p err --since '1 hour ago' --no-pager | tail -30
sudo dmesg -T | tail -20
sudo ss -tlnp
journalctl --list-boots | tail -3
```

## Primary sources

- `man 1 journalctl`, `man 1 systemctl`, `man 8 ss`, `man 8 lsof`, `man 1 find`
- [Google SRE Book: Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/)
- [Google SRE Book: Postmortem Culture](https://sre.google/sre-book/postmortem-culture/)

```story
A postcard lies in the letter box. A beach, and on the back a handwriting that you know.
"Dear unknown successor! Mira writes that beans is still alive. I am glad. You surely want to know why **3:14**. Two reasons.
The serious one: at 3:00, everybody starts their jobs, all over the world. At 3:14, it is quiet. And in a long log, you find such an odd minute at once.
The true one: 3.14. **Pi.** I found it funny.
PS: And why never switch it off? Because I was never sure that everything comes back by itself. Tom"
You think of the thunderstorm, of the missing `enable`, of the morning with the emergency mode. Tom was right. But today, beans comes back by itself. You have tried it. Twice.
You laugh so loudly that Mira comes out of the kitchen. Then you take the old yellow note from the server. You turn it over, and write the first line of real documentation that beans has ever had.
```

```next
You no longer look after a grey box. You understand it, from the button up to the postcard. Now prove it: do the final lab without looking anything up.
Beans is healthy. But beans is not alone in the world. How does a tap on a phone in the café find one computer among billions, and come back in half a second?
/networking/ | Networking
```
