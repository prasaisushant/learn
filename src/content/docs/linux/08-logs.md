---
title: Logs and scheduled jobs
description: How to search the journal, rotate log files without losing lines, and run jobs on a timer.
sidebar:
  order: 8
---

*Tested on Ubuntu 26.04.1 LTS, systemd 259, with rsyslog and logrotate from the default server image.*

```story
3:14 in the morning. You are awake on purpose.
The laptop glows in the dark. In the window runs the diary of beans, live. 3:13:58. 3:13:59. 3:14:00. Then two lines jump onto the screen, and the disk begins to rattle.
`CRON[21834]: (root) CMD (/home/tom/do-not-touch.sh)`
There you are. Tom has gone, but **his alarm clock is still ringing**. Every night.
```

```guess
? Why 3:14, and not simply 3:00?
- Tom made a mistake
- cron does not allow full hours
+ To avoid the crowd. At full hours, thousands of other jobs start
! On many servers, everything starts at 0:00 and 3:00, and all wait for each other. An odd minute is a good habit. And Tom had another reason for exactly this number. You will read it at the very end of the Linux pages.
```

## The basics first

A server has a diary, the **journal**. Everybody who has something to say gives it to one clerk, `journald`. The clerk writes down the time, the name, and the message:

```scene
title Everybody reports to the same clerk
k chip 0,0 "Kernel" "disk, network"
s gear 0,1.1 "Services" "their output"
u person 0,2.2 "You" "logger"
j book 55,1.1 "journald" "the clerk"
q eye 100,1.1 "journalctl" "you ask"
k>j
s>j
u>j
j>q "answers" green
```

You do not read a diary with a million lines from the beginning. You ask questions. A good question has two parts: **who** and **when**.

```boxes
title A question to the diary
row
seg journalctl | the question | gray
seg -u ssh | who? | blue
seg -S 03:00 -U 03:30 | when? | green | 1.5
seg -p err | how bad? | red
```

And watching live, like in the story:

```bash
sudo journalctl -f
```

Ctrl+C ends it. Without `sudo`, a normal user may see only their own messages.

### An alarm clock in five fields

The other half of this page is about jobs that start by themselves. The old alarm clock is called **cron**, and it needs only five fields:

```boxes
title `14 3 * * *` means: every night at 3:14
row
seg 14 | minute | blue
seg 3 | hour | green
seg * | every day of the month | gray
seg * | every month | gray
seg * | every day of the week | gray
```

Change the line, and read what it means:

```try
cron
```

:::tip[First visit?]
Read [journalctl: which entries?](#journalctl-which-entries), try the lab, and look at the [timers](#systemd-timers). This is enough for daily work. The rest is there when you must prove something.
:::

## Why this matters

A payment service fails at 03:10. The team opens its log file and finds that it
stops at midnight. The service never stopped logging. Log rotation renamed the
file, and the service kept writing to the renamed file until it was compressed and
removed. The evidence was lost by a missing two-line setting.

## Objectives

After this page you can:

- filter the journal by service, time, boot and priority
- explain where log lines go on Ubuntu, and keep them after a reboot
- configure log rotation so that a running program does not lose lines
- write a systemd timer and check when it will run
- choose between cron and a timer
- find out why a scheduled job did not run
- write your own entries with a priority and extra fields
- explain each setting of journald and each option of `journalctl` that you use

## Prerequisites

- [systemd services](/linux/07-systemd/)
- [Files, inodes and links](/linux/02-files/)

## Mental model

```mermaid
flowchart LR
  S[Service output] --> J[systemd-journald]
  Y["syslog() calls"] --> J
  K[Kernel messages] --> J
  J --> V["/var/log/journal<br/>indexed, binary"]
  J --> R[rsyslog]
  R --> T["/var/log/syslog, auth.log<br/>text"]
  A[Programs with their own files] --> F["/var/log/app/*.log"]
  T --> L[logrotate]
  F --> L
```

journald limits its own size. Text files grow until something rotates them.

## In depth

### What journald is, in plain words

In the past, every program wrote its own text file, each in its own format. To find out what happened at 03:10, you had to open ten files.

`systemd-journald` is like the front desk of a hotel. Everybody who has something to report goes to the same desk. The clerk writes it into **one book** and adds what
the clerk can see: the time, who came, and from which room. The reporter cannot lie about these parts.

journald is a service that starts very early. It receives messages from five places:

| Source | Its name in the field `_TRANSPORT` (fields come [below](#read-one-line)) | Example |
| --- | --- | --- |
| Output of services (standard output and error) | `stdout` | `print("hello")` in a program that systemd started |
| The old log interface of Linux | `syslog` | `logger`, `sshd`, `cron` |
| Its own interface | `journal` | Programs that send extra fields |
| The kernel | `kernel` | "Out of memory", disk errors |
| journald itself | `driver` | "System Journal is 72M" |

So a program under systemd needs **no log file**. It only prints, and journald does the rest.

The old programs write to `/dev/log`. This is only a link, and it leads to journald:

```console
$ ls -l /dev/log
lrwxrwxrwx 1 root root 28 Dec 23 02:00 /dev/log -> /run/systemd/journal/dev-log
```

On Ubuntu, journald also gives each message to **rsyslog**. This second service writes the text files in `/var/log`:

| File | Contents |
| --- | --- |
| `/var/log/syslog` | Nearly everything |
| `/var/log/auth.log` | Logins, `sudo`, SSH |
| `/var/log/kern.log` | Kernel |
| `/var/log/apt/history.log`, `/var/log/dpkg.log` | Packages. Written by `apt` and `dpkg` themselves |

You find the same message in both places. The journal is better for searching. The text files are easy to copy, and old tools read them. Red Hat systems name them
`/var/log/messages` and `/var/log/secure`.

**Who was logged in?** On Ubuntu 26.04, the old commands `last` and `lastb` are not installed. The same questions, answered with what you have:

| Question | Command |
| --- | --- |
| Who is logged in now? | `w`, or `loginctl` |
| Who logged in over SSH, and from where? | `sudo journalctl _COMM=sshd-session -g Accepted --since yesterday` |
| Which logins failed? | `sudo journalctl _COMM=sshd-session -g 'Failed\|Invalid' --since yesterday` |
| When did sessions begin and end? | `sudo journalctl -u systemd-logind` |
| When did one user last log in? | `lslogins mia` |

```console
$ sudo journalctl _COMM=sshd-session -g Accepted -n 1
Dec 23 04:03:47 lab sshd-session[15325]: Accepted publickey for student from 10.0.2.2 port 44452 ssh2: ED25519 SHA256:n/nmwOMH...
```

You see the user, the address, the method and the fingerprint of the key. `-g` searches in the text of the messages, and `-n 1` shows only the newest. On older systems and on Red Hat, `last` lists logins and reboots, and `sudo lastb` failed logins.

**One more relative.** `syslog-ng` does the same job as `rsyslog`, with its own language in `/etc/syslog-ng/syslog-ng.conf`.

**Logins have files of their own.** They are not text, so `cat` shows only noise:

| File | Contains | Read it with |
| --- | --- | --- |
| `/var/log/wtmp` | Logins, logouts and restarts | `last` |
| `/var/log/btmp` | **Failed** logins | `sudo lastb` |
| `/run/utmp` | Who is logged in now | `who`, `w` |

On Ubuntu 26.04, `last` and `lastb` are not installed, and `/run/utmp` no longer exists. In our test, `who` printed **nothing**, although we were logged in. `w` and `loginctl` showed the login, because they ask the service `systemd-logind`. For earlier logins, use `journalctl -u ssh`. In exams and on other systems, you still need the three names.

### Read one line

```boxes
title One line of the diary
row
seg Dec 23 03:14:01 | when | blue | 1.4
seg beans | which machine | gray
seg CRON | who | green
seg [21834] | process number | orange
seg (root) CMD ... | what | purple | 1.4
```

```console
$ journalctl -u ssh -n 1
Dec 23 02:07:34 lab sshd-session[2136]: pam_unix(sshd:session): session opened for user student(uid=1000) by student(uid=0)
```

| Part | Meaning |
| --- | --- |
| `Dec 23 02:07:34` | Time, in the time zone of the machine |
| `lab` | Host name |
| `sshd-session` | The **identifier**: the name under which the program logs |
| `[2136]` | Process ID |
| The rest | The message |

That is only a small part. The same entry with all its fields (some are left out here):

```console
$ journalctl -u ssh -n 1 -o json-pretty
{
	"PRIORITY" : "6",
	"SYSLOG_IDENTIFIER" : "sshd-session",
	"SYSLOG_FACILITY" : "10",
	"MESSAGE" : "pam_unix(sshd:session): session opened for user student(uid=1000) by student(uid=0)",
	"_TRANSPORT" : "syslog",
	"_PID" : "2136",
	"_UID" : "0",
	"_GID" : "0",
	"_COMM" : "sshd-session",
	"_EXE" : "/usr/lib/openssh/sshd-session",
	"_CMDLINE" : "\"sshd-session: student [priv]\"",
	"_SYSTEMD_UNIT" : "ssh.service",
	"_HOSTNAME" : "lab",
	"_BOOT_ID" : "c6533928ce25467a914ead2bd251855d",
	"_SOURCE_REALTIME_TIMESTAMP" : "1797991654841421",
	"__REALTIME_TIMESTAMP" : "1797991654841775",
	"__CURSOR" : "s=12c502cebea14b2aab93c2ce9526bb6f;i=438d;..."
}
```

| Field | Meaning |
| --- | --- |
| `MESSAGE` | The text |
| `PRIORITY` | How serious, 0 to 7. See the next section |
| `SYSLOG_IDENTIFIER` | The name in front of the PID |
| `SYSLOG_FACILITY` | The old category. 10 is `authpriv`, logins |
| `_PID`, `_UID`, `_GID` | Process, user and group that sent it |
| `_COMM`, `_EXE`, `_CMDLINE` | Short name, program file, and full command line |
| `_SYSTEMD_UNIT` | The service |
| `_BOOT_ID` | From which start of the machine |
| `_SOURCE_REALTIME_TIMESTAMP` | When the program sent it, in microseconds since 1970 |
| `__REALTIME_TIMESTAMP` | When journald received it |
| `__CURSOR` | The exact position in the journal, like a bookmark |

**The underscore matters.** Fields with one `_` in front were added by journald and cannot be faked by the program. Fields without it come from the program itself. An attacker can write
`SYSLOG_IDENTIFIER=sshd`, but not `_EXE`.

**Who is here now?** The log shows logins of the past. `w` shows who is logged in at this moment, and what each person is doing:

```console
$ w
 16:13:22 up 11 min,  1 user,  load average: 1.55, 2.83, 2.26
USER     TTY      FROM             LOGIN@   IDLE   JCPU   PCPU  WHAT
student  pts/0    10.0.2.2         16:05    4:10   0.66s  0.02s vim notes.txt
```

(We wrote the last line by hand, so that each column has a value.) `FROM` is the other machine, and `IDLE` the time since the last key, here 4 minutes and 10 seconds. `JCPU` is the CPU time of all processes on this terminal, `PCPU` that of the current command, and `WHAT` is this command. `who` is the short list without the command, on systems that still have `/run/utmp`.

**When was each account used last?** Old guides say `lastlog`. New systems no longer have it, because it can count the time only until 2038. `lslogins -u` lists the normal accounts with their last login. An empty field means only that nothing was recorded, not that nobody logged in. So do not delete an account for this reason alone. The successor of `lastlog` is `lastlog2` (packages `lastlog2` and `libpam-lastlog2`). It counts from the day when you install it.

### Priorities: how serious is it?

```bars
title The smaller the number, the more serious it is
0 emerg | 100 | the system is dead | red
3 err | 75 | something failed | red
4 warning | 60 | look at this soon | orange
6 info | 35 | normal work | blue
7 debug | 20 | for programmers | gray
```

| Number | Name | In plain words |
| --- | --- | --- |
| 0 | `emerg` | The system is unusable |
| 1 | `alert` | Act immediately |
| 2 | `crit` | A main part has failed |
| 3 | `err` | Something did not work |
| 4 | `warning` | It still works, but look at it |
| 5 | `notice` | Normal, but important |
| 6 | `info` | Normal. Most messages |
| 7 | `debug` | Details for developers |

A **small number is more serious**. `journalctl -p warning` shows 4 **and everything more serious**, so 0 to 4. A range is possible too: `-p err..warning` shows only 3 and 4.

The program decides the priority. So do not trust it blindly. Many programs print errors as `info`, because journald gives everything from standard output the priority 6.

### journalctl: which entries?

`journalctl` without options shows everything, from the oldest entry. Always add a filter. These answer nearly every question:

| Question | Option | Example |
| --- | --- | --- |
| Which service? | `-u UNIT` | `journalctl -u nginx`. Also twice: `-u nginx -u php-fpm`, or with a pattern: `-u 'app@*'` |
| Which name? | `-t NAME` | `journalctl -t sudo` |
| Since when, until when? | `-S`, `-U` (or `--since`, `--until`) | `-S '10 min ago'`, `-S 02:00 -U 03:00`, `-S yesterday`, `-S '2026-12-22 14:00'` |
| Which start of the machine? | `-b` | `-b` is this one, `-b -1` the one before |
| How serious? | `-p LEVEL` | `-p err` |
| Which text? | `-g PATTERN` | `-g 'timeout\|refused'`. Only small letters in the pattern: upper and lower case are both found |
| Only the kernel? | `-k` | The same as `dmesg`, but with older starts: `-k -b -1` |
| Which category? | `--facility=NAME` | `--facility=authpriv`. `--facility=help` lists them |
| Which program? | A path | `journalctl /usr/bin/sudo` |
| My own user services? | `--user -u NAME` | See [systemd](/linux/07-systemd/#units-for-one-user-and-one-time-timers) |

You can combine options, and then all must be true: `journalctl -u app -p err -S today`.

**Any field is a filter too.** Write `FIELD=VALUE`:

```bash
journalctl _UID=1000 -S today            # everything from one user
journalctl _PID=2136                     # one process
journalctl _SYSTEMD_UNIT=ssh.service _PID=2136      # different fields: both must be true
journalctl _SYSTEMD_UNIT=ssh.service + SYSLOG_IDENTIFIER=backup    # + means "or"
```

`-F` lists all values that a field has. This tells you what you can search for:

```console
$ journalctl -F _TRANSPORT
syslog
stdout
journal
driver
kernel
```

### journalctl: how should it look?

| Option | Effect |
| --- | --- |
| `-n 50` | Only the last 50 |
| `-f` | Follow: show new entries as they arrive. Stop with Ctrl+C |
| `-e` | Jump to the end in the viewer |
| `-r` | Newest first |
| `--no-pager` | Print directly, without the viewer. For scripts |
| `-x` | Add an explanation from systemd, if there is one. These lines start with `░░` |
| `-q` | Without hints such as "No entries" |
| `--utc` | Times in UTC |
| `-a` | Show long and unprintable content completely |
| `-o FORMAT` | Another format |

The formats, all with the same entry:

```console
$ journalctl -t backup -n 1 -o short
Dec 23 02:10:33 lab backup[2748]: ls: cannot access '/nope': No such file or directory
$ journalctl -t backup -n 1 -o short-iso
2026-12-23T02:10:33+00:00 lab backup[2748]: ls: cannot access '/nope': No such file or directory
$ journalctl -t backup -n 1 -o short-precise
Dec 23 02:10:33.639177 lab backup[2748]: ls: cannot access '/nope': No such file or directory
$ journalctl -t backup -n 1 -o short-monotonic
[  631.886789] lab backup[2748]: ls: cannot access '/nope': No such file or directory
$ journalctl -t backup -n 1 -o cat
ls: cannot access '/nope': No such file or directory
```

| Format | Good for |
| --- | --- |
| `short` | The default |
| `short-iso` | Copying into a report. The time is complete, with year and time zone |
| `short-precise` | Order of events inside one second |
| `short-monotonic` | Seconds since the start of the machine. Good for boot problems, because this clock never jumps |
| `with-unit` | The unit instead of the name |
| `cat` | Only the message |
| `verbose`, `json-pretty` | All fields |
| `json` | One line of JSON for each entry, for `jq` and other programs |

The viewer is `less`. Useful keys: `/text` searches, `n` goes to the next match, `G` to the end, and `q` leaves. A long line continues to the right: use the arrow keys.

**"No entries" does not mean "no errors".** Check first:

1. Is the name right? `systemctl list-units 'app*'`.
2. May you read it? Without `sudo` and without the group `adm` or `systemd-journal`, you see only your own messages.
3. Does the program write to its own file? `sudo ls -l /proc/PID/fd` shows it.
4. Are the entries still there? `journalctl --list-boots` shows how far back the journal goes.

### Write your own entries

**From the command line: `logger`.**

```console
$ logger -t deploy -p local0.err 'release 42 failed'
$ journalctl -t deploy -n 1
Dec 23 02:10:38 lab deploy[2773]: release 42 failed
```

| Option | Meaning |
| --- | --- |
| `-t deploy` | The identifier. Always set it, so that you can search for it |
| `-p local0.err` | Category and priority: `FACILITY.LEVEL`. Without `-p`, it is `user.notice` |
| `-i` | Add the process ID |
| `-s` | Also print it on the terminal |
| `-f FILE` | Send the lines of a file |

**Sort into an own file.** Every message has a category, the **facility**: `auth` and `authpriv` (logins), `cron`, `daemon` (services), `kern`, `mail`, `user`, and `local0` to `local7`, which are free for your own programs. rsyslog sorts by facility and level. Its rules are in `/etc/rsyslog.d/`, and `50-default.conf` there creates the usual files:

```text
auth,authpriv.*			/var/log/auth.log
*.*;auth,authpriv.none		-/var/log/syslog
kern.*				-/var/log/kern.log
```

On the left is `FACILITY.LEVEL`, on the right the file. The second line means "everything, but not the logins". The `-` before a file means "do not force each line to the disk at once". Your own rule needs one line:

```console
$ echo 'local0.*    /var/log/deploy.log' | sudo tee /etc/rsyslog.d/30-deploy.conf
$ sudo systemctl restart rsyslog
$ logger -p local0.info -t deploy "version 7 is live"
$ sudo cat /var/log/deploy.log
2026-12-23T04:03:38.806322+00:00 lab deploy: version 7 is live
```

Such a file grows forever, so also give it a [rotation](#rotate-text-files).

**All output of a command: `systemd-cat`.** It is useful for scripts that systemd does not start:

```console
$ echo 'disk nearly full' | systemd-cat -t backup -p warning
$ systemd-cat -t backup ls /nope
$ journalctl -t backup
Dec 23 02:10:33 lab backup[2746]: disk nearly full
Dec 23 02:10:33 lab backup[2748]: ls: cannot access '/nope': No such file or directory
```

In the second form, both the normal output and the errors of `ls` go to the journal.

**From a service: simply print.** Everything on standard output gets the priority `info`. To mark a line as more serious, put the number in `<` `>` in front of it. journald removes it and
sets the priority:

```console
$ printf '<3>this is an error\n<6>this is info\nplain line\n' | systemd-cat -t levels
$ journalctl -t levels -o json | jq -r '[.PRIORITY,.MESSAGE]|@tsv'
3	this is an error
6	this is info
6	plain line
```

This works in every language, because it is only text. These lines in a unit control the rest:

| Setting in `[Service]` | Effect |
| --- | --- |
| `StandardOutput=journal`, `StandardError=journal` | The default. Also `null`, `file:/path`, `append:/path` |
| `SyslogIdentifier=app` | The name in the log. Without it, the name of the program, for example `python3` |
| `SyslogLevel=notice` | Priority for normal lines |
| `LogExtraFields=TEAM=payments` | An extra field on every entry |
| `LogRateLimitIntervalSec=`, `LogRateLimitBurst=` | Limits for this service. See below |

**A common trap:** the program prints, but nothing appears for minutes. Many languages collect output in a buffer when it does not go to a terminal. In Python, use `python3 -u`, `PYTHONUNBUFFERED=1` or `flush=True`.

**With your own fields.** Text is hard to search. "Order 4711 saved for mia" needs a pattern. A field does not. In Python (package `python3-systemd`):

```python
from systemd import journal
journal.send("order saved", PRIORITY=5, ORDER_ID="4712", SYSLOG_IDENTIFIER="shop")
```

```console
$ journalctl ORDER_ID=4712
Dec 23 02:11:04 lab shop[2960]: order saved
```

The shell can do the same with `logger --journald`. It reads lines of the form `FIELD=value`:

```console
$ logger --journald <<'EOF'
MESSAGE=order saved
PRIORITY=5
SYSLOG_IDENTIFIER=shop
ORDER_ID=4711
CUSTOMER=mia
EOF
$ journalctl ORDER_ID=4711 -o verbose
    PRIORITY=5
    MESSAGE=order saved
    SYSLOG_IDENTIFIER=shop
    ORDER_ID=4711
    CUSTOMER=mia
    _COMM=logger
    _UID=1000
```

Field names use capital letters, digits and `_`, and must not start with `_`. This idea is called **structured logging**. If your logs go to a central system, printing one JSON object per line has the same effect.

**What belongs in a log line?** What happened, to which object (order, user number, file), with which result, and how long it took. Never passwords, tokens, or personal data.

**Three places for the output of a service:**

| Line in the unit | Where the output goes |
| --- | --- |
| `StandardOutput=append:/var/log/shop.log` | To the end of this file |
| `StandardOutput=file:/var/log/shop.log` | Into this file, but it writes from the **beginning** and covers what was there |
| `StandardOutput=null` | Nowhere. If something goes wrong, you have nothing to read |

In the first two cases, the journal gets nothing, and you must rotate the file yourself.

### Where the journal is stored

```guess
? The service crashed yesterday, and then the server was restarted. Is yesterday still in the journal?
- Always
- Never
+ That depends on one setting
! The setting is `Storage=`. On Ubuntu 26.04, it is `persistent`: the diary is on the disk and survives. Many other systems have `auto`. Then it survives only if the directory `/var/log/journal` exists. If not, the diary lies in memory, and with the restart it is gone. Find this out **before** the day on which you need it.
```

```console
$ sudo ls -lh /var/log/journal/*/
-rw-r-----+ 1 root systemd-journal 8.0M Dec 23 02:10 system.journal
-rw-r-----+ 1 root systemd-journal 8.0M Dec 22 06:53 system@000663337517ccc5-b97ef3da11f5245a.journal~
```

| File | Contents |
| --- | --- |
| `system.journal` | The active file for the system |
| `user-1000.journal` | The active file for user 1000, who may read it |
| `system@....journal` | An archived file. It is complete and will not change |
| `....journal~` | A file that was not closed cleanly, for example after a power failure. journald started a new one. The old one can still be read |

The files are not text, so `cat` and `grep` do not work on them. They have an index, which makes `-u` and `-t` fast. `journalctl --file FILE` reads a single file, for example one that you copied from a dead server. `-D DIR` reads a directory.

The settings are in `/etc/systemd/journald.conf`. Do not change that file. Create your own:

```ini
# /etc/systemd/journald.conf.d/50-size.conf
[Journal]
Storage=persistent
SystemMaxUse=500M
MaxRetentionSec=1month
```

```bash
sudo systemctl restart systemd-journald
systemd-analyze cat-config systemd/journald.conf      # all files that apply, one after the other
```

| Setting | Default | Meaning |
| --- | --- | --- |
| `Storage=` | `persistent` on 26.04 | `persistent`: on disk. `volatile`: only in memory, gone after a restart. `auto`: on disk if `/var/log/journal` exists. `none`: stores nothing |
| `SystemMaxUse=` | 10% of the filesystem, at most 4G | The most space on disk |
| `SystemKeepFree=` | 15% of the filesystem, at most 4G | Leave at least this much free |
| `SystemMaxFileSize=` | An eighth of `SystemMaxUse`, at most 128M | Size at which a new file begins |
| `MaxRetentionSec=` | 0, no limit | Delete entries older than this |
| `RuntimeMaxUse=` | | The same limit for the part in memory, `/run/log/journal` |
| `SyncIntervalSec=` | 5m | How often it is written safely to the disk. Entries of level `crit` and worse are written at once |
| `RateLimitIntervalSec=`, `RateLimitBurst=` | 30s, 10000 | See below |
| `ForwardToSyslog=` | `yes` on Ubuntu | Give everything to rsyslog as well |
| `MaxLevelStore=` | `debug` | Do not store messages below this level |
| `Compress=` | `yes` | Pack large entries |
| `Seal=` | `yes` | Allows signed journals, so that later changes can be detected. Needs `journalctl --setup-keys` |

The line that journald writes at each start shows the result of these rules:

```console
$ journalctl -t systemd-journald -n 1
Dec 23 02:01:14 lab systemd-journald[622]: System Journal (/var/log/journal/e2da...) is 72M, max 1G, 1002.1M free.
```

**Look after the space:**

| Command | Effect |
| --- | --- |
| `journalctl --disk-usage` | How much space the journal uses |
| `sudo journalctl --vacuum-size=500M` | Delete archived files until 500 MB are left |
| `sudo journalctl --vacuum-time=2weeks` | Delete archived files older than two weeks |
| `sudo journalctl --rotate` | Close the active files and begin new ones |
| `journalctl --verify` | Check the files for damage. `PASS` is good |

`--vacuum` never touches the active file. That is why it sometimes says "freed 0B". Run `--rotate` first.

### When messages are missing: the rate limit

One broken service can write a million lines per minute. To protect the others, journald accepts at most 10,000 messages in 30 seconds from each service. The rest are thrown away, and you see:

```console
$ journalctl -u noisy | tail -3
Dec 23 02:20:29 lab noisy[4711]: line 17
Dec 23 02:20:42 lab systemd-journald[622]: Suppressed 383 messages from noisy.service
Dec 23 02:20:42 lab noisy[4711]: late
```

Our test service printed 400 lines at once and had the limit `LogRateLimitBurst=5`. 17 lines were stored and 383 thrown away. Why 17 and not 5? If much of the disk is free, journald multiplies the limit. And note the time: the line `Suppressed` appears only with the first message **after** the interval, not at the moment of the loss.

First ask why the service writes so much. If the messages are needed, raise the limit only for this service, with `LogRateLimitBurst=` in its unit. `LogRateLimitIntervalSec=0` turns the limit off.

**One loud service, many quiet ones.** A service that writes too much pushes the old messages of all others out of the journal. `LogNamespace=shop` gives it a journal of its own, with its own size. Read it with `journalctl --namespace=shop`. `LogLevelMax=notice` drops everything that is less important than this level.

### Keep your place: cursors

A script wants to read "everything since last time". Times are not exact enough. The cursor is a bookmark:

```bash
journalctl --cursor-file=/var/lib/myscript/cursor -u app -o json
```

The first run reads everything and saves the position in the file. Each later run continues there. Programs that send logs to a central server work like this.

### Logs from other machines

| Way | Good for |
| --- | --- |
| rsyslog, `*.* @@logs.example.com:514` | Classic. Works with everything, also with switches and firewalls |
| `systemd-journal-remote` and `systemd-journal-upload` | Sends complete entries with all fields to another journald |
| Agents: Grafana Alloy, Fluent Bit, Vector | Send to Loki, Elasticsearch or a cloud service |

A line for rsyslog:

```text
# /etc/rsyslog.d/60-forward.conf
*.* @@logs.example.com:514
```

1. `*.*` is the filter `FACILITY.LEVEL`: all categories, all levels. `authpriv.*` would be only logins, and `*.err` only errors and worse.
2. `@@` means TCP: the receiver confirms what arrived. One `@` means UDP: send and hope. It loses messages when the network is busy. `514` is the port, the number of the service on the other machine. [Networking](/linux/11-networking/) explains these words.
3. `sudo rsyslogd -N1` checks the file. Then `sudo systemctl restart rsyslog`.

**What if the central server is down?** With this short form, messages can get lost. The long form keeps them in a queue, on disk if necessary:

```text
*.* action(type="omfwd" target="logs.example.com" port="514" protocol="tcp"
           queue.type="LinkedList" queue.filename="fwd" queue.maxDiskSpace="1g"
           queue.saveOnShutdown="on" action.resumeRetryCount="-1")
```

`queue.filename` allows files in `/var/spool/rsyslog`, `queue.maxDiskSpace` limits them to 1 GB, and `resumeRetryCount="-1"` means "try again forever". The **receiver** needs two lines to listen:

```text
module(load="imtcp")
input(type="imtcp" port="514")
```

This sends plain text. Use TLS outside of a trusted network. *(The syntax was checked with `rsyslogd -N1`. We did not run a second server.)*

**What exactly is lost, and what does TLS add?**

| Question | Answer |
| --- | --- |
| The log server is down, and you use UDP | Every message of this time is lost, and nobody notices. UDP gets no answer |
| TCP without a queue | A little is kept in memory. Then messages are lost, or programs must wait |
| TCP with the queue on disk from above | They wait, and are sent later |
| Why **TLS**? | Nobody on the way can read or change the logs |
| Why certificates on **both** sides? | The client checks that it talks to the real log server. The server checks that the sender is one of your machines, so nobody can write false entries into your logs |

**How does the history stay honest?** The reason for a central server is an attacker with root on one client. They can send false **new** messages. They must not be able to change **old** ones:

1. The clients can only send. They have no account on the log server, and no key for it.
2. The log server has other administrators or at least other passwords than the clients.
3. The storage takes new data and refuses changes. `chattr +a` on a file allows only adding, and object storage has a lock for a fixed time ("object lock").

Why another machine? A dead server cannot show its logs, and an attacker with root deletes them.

**Why are some logs closed?** `/var/log/auth.log` (on Red Hat `/var/log/secure`) shows who logged in and who used `sudo`. Sometimes it even contains a password that somebody typed in the field for the name. So normal users may not read it: on Ubuntu it belongs to `syslog:adm` with mode 640, on Red Hat to root with 600.

**Sort by program.** A rule can send the lines of one program into a file of its own:

```text
:programname, isequal, "myapp" /var/log/myapp.log
& stop
```

`& stop` means: this message is finished, do not look at further rules. The files in `/etc/rsyslog.d` are read in the order of their names. So call yours `30-myapp.conf`, and it comes before `50-default.conf`.

If the file stays empty, look at `journalctl -u rsyslog`. On Ubuntu, rsyslog runs as the user `syslog`, and this user must be allowed to write in the directory.

**Read a file of a program that knows no log service.** The module `imfile` follows a text file:

```text
module(load="imfile")
input(type="imfile" File="/opt/shop/shop.log" Tag="shop:")
```

**One directory for each sender.** On the machine that collects:

```text
template(name="PerHost" type="string" string="/var/log/remote/%HOSTNAME%/syslog.log")
*.* action(type="omfile" dynaFile="PerHost")
```

A **template** is a pattern for a name. `%HOSTNAME%` is replaced for each message.

**Can TCP lose messages?** Yes, a few. When the connection breaks, everything that was on its way is gone. The protocol **RELP** (modules `omrelp` and `imrelp`) confirms each message, and it sends again what was not confirmed.

**A message on all screens.** `*.emerg  :omusrmsg:*` is a line in many configurations of rsyslog. It writes messages of the highest level to the terminals of all users who are logged in. (`om` stands for *output module*, `usrmsg` for *user message*, and `*` for everybody.)

**Test the way to the log server:** `logger -n logs.example.com -P 514 -T "test from beans"` sends one message directly there, without the local rsyslog. `-T` is TCP, `-d` is UDP.

**Throw noise away.** Write into a file with a low number, such as `/etc/rsyslog.d/10-drop.conf`: `:msg, contains, "GSSAPI keepalive ok" stop`. `stop` means "forget this message, and do not look at the next rules".

**How long does the queue last?** `queue.maxDiskSpace` is the limit of the messages that wait on the disk while the log server is away. With 30 MB per hour, 1 GB is full after about 34 hours. After that, messages are lost. `queue.saveOnShutdown="on"` also writes those in the memory to the disk when rsyslog stops.

### Is the clock right?

```scene
title Two servers, one event, two times
a server 0,0.6 "Web server" "14:05:10"
c clock 50,0.6 "Real time" "14:05:10"
b server 100,0.6 "Database" "14:03:40"
a -- c
c -x b
step The web server asks the database. In its diary stands 14:05:10. | a>c>b "query" blue | hi a
step The database writes the answer into its own diary: 14:03:40. | | hi b
step If you put both diaries next to each other, the answer came **before** the question. You search for a ghost, and it is only a wrong clock. | | hi a,b
```

You compare the logs of two servers, and the answer comes before the question. One clock is wrong. A wrong clock also breaks certificates, logins with codes, and databases.

```console
$ timedatectl
               Local time: Tue 2026-12-22 14:41:40 UTC
           Universal time: Tue 2026-12-22 14:41:40 UTC
                 RTC time: Tue 2026-12-22 14:41:40
                Time zone: Etc/UTC (UTC, +0000)
System clock synchronized: no
              NTP service: active
          RTC in local TZ: no
```

| Line | Meaning |
| --- | --- |
| `Local time` | The time in the zone of this machine |
| `Universal time` | UTC, the same everywhere in the world |
| `RTC time` | The clock on the mainboard, which runs also when the machine is off |
| `Time zone` | The zone and its distance to UTC |
| `System clock synchronized` | Has the clock been compared with a time server? |
| `NTP service` | Does the program for this run? |
| `RTC in local TZ` | Should be `no`. Windows uses `yes` |

**Wrong clock, or only another zone?** You see 14:05 on server A and 13:58 on server B for the same event. Zones differ by whole hours, and in a few countries by 30 or 45 minutes. So a difference of 7 minutes is never a zone. It is a wrong clock, or a line that was written late, because the program collects its output first. Compare `date -u` on both machines. If the clocks agree, it was the late line. Logs that write the zone with the time (`2026-12-23T14:05:00+00:00`) avoid the question.

**The clock on the mainboard (RTC).** At boot, the kernel takes the time from it, because there is no network yet. If its battery is empty, the machine wakes up in the past. Then certificates are "not yet valid", logins at a central login server (**Kerberos**) fail, and all files seem to come from the future. chrony repairs the difference only when it reaches its time servers, and after the start only slowly (see "Slew or step" below). `sudo hwclock --show` prints the RTC, and `sudo hwclock --systohc` writes the correct system time back into it. In a virtual machine, the RTC comes from the host, so look at the clock of the **host** too.

In our example, the service runs, but the clock is **not** synchronized. Why?

```console
$ chronyc sources
MS Name/IP address         Stratum Poll Reach LastRx Last sample
===============================================================================
^? 185.125.190.122               0   6     0     -     +0ns[   +0ns] +/-    0ns
```

| Column | Meaning |
| --- | --- |
| `M` | `^` is a server, `=` an equal partner, `#` a clock at this machine |
| `S` | `*` in use now, `+` good and also used, `-` good but not needed, `?` no answer, `x` probably wrong |
| `Stratum` | Distance to an exact clock. 1 has the clock itself, 2 asks a 1. 0 here: unknown |
| `Poll` | Pause between questions as a power of two: 6 is 2⁶ = 64 seconds |
| `Reach` | The last 8 tries as an octal number. 377 means that all worked, 0 none |
| `LastRx` | Seconds since the last answer |
| `Last sample` | Difference to our clock, and the possible error after `+/-` |

`^?` and `Reach` 0: no answer at all. Our lab machine cannot reach the time servers. On a healthy machine, one line begins with `^*`. `chronyc tracking` then shows in `System time` how far away your clock is, and in `Leap status` the word `Normal`. Ours says `Not synchronised`.

**How it works.** **NTP** is the protocol for asking a time server. It uses UDP port 123. `chrony` asks several servers, throws away the ones that do not fit, and corrects the clock. Older versions of Ubuntu used `systemd-timesyncd`.

**Repair it.** The servers are in files in `/etc/chrony/sources.d/`. Write your own:

```bash
echo 'server time.example.com iburst' | sudo tee /etc/chrony/sources.d/company.sources
sudo systemctl restart chrony
chronyc sources                 # wait a minute. Does a line begin with ^* ?
sudo chronyc makestep           # correct a large difference now
```

`iburst` asks a few times quickly at the start. If `Reach` stays 0, a firewall blocks UDP port 123. (Ubuntu's own servers use NTS, the signed form, which also needs TCP port 4460.)

**Slew or step?** There are two ways to correct a clock:

- **Slew:** let the clock run a little faster or slower until it is right. In plain words: you walk faster, and you do not jump. Time never goes backwards.
- **Step:** set it to the right time at once.

A step is dangerous for running programs. If the clock jumps back 5 minutes, log lines get times in the wrong order, `make` thinks that files come from the future, databases and clusters mix up what was first, and a job can run twice. So chrony normally slews. It steps only at the start: `makestep 1 3` in `/etc/chrony/chrony.conf` means "if the difference is more than 1 second, step, but only in the first 3 corrections".

**The clock of a running server is wrong by hours. What is the safe order?**

1. **Find out why**, and stop it from happening again: no time server, a wrong RTC, a wrong clock on the host. Otherwise, it is wrong again tomorrow.
2. **Stop what depends on time:** databases, cluster services, cron and timers, backups. Tell the people who use it.
3. **Set the clock in one step:** `sudo chronyc makestep`. If no time server can be reached, `sudo timedatectl set-ntp false` and `sudo timedatectl set-time '2026-12-23 14:05:00'`.
4. **Check it:** `timedatectl` must say `System clock synchronized: yes`. Then write it into the mainboard: `sudo hwclock --systohc`.
5. **Start the services again**, the database first.
6. **Look at what was written in the meantime.** Rows, files and logs have wrong times. Certificates and login tokens that were made in this time can be invalid. Backups may have the wrong date, so the cleaning of old backups could delete the wrong ones. Write down from when to when the clock was wrong.

A small difference of some seconds does not need this. Let chrony correct it slowly.

Keep servers in UTC. Then no hour is missing or doubled when the clocks change: `sudo timedatectl set-timezone Etc/UTC`.

**What happens to a job at 02:30 when the clocks change?** In Berlin, the hour from 2 to 3 does not exist on one night in spring, and it comes twice on one night in autumn. Ask systemd what a timer would do. `--base-time` pretends that it is this moment:

```console
$ systemd-analyze calendar --base-time='2027-03-27 12:00 Europe/Berlin' '*-*-* 02:30:00 Europe/Berlin'
Normalized form: *-*-* 02:30:00 Europe/Berlin
    Next elapse: Mon 2027-03-29 00:30:00 UTC
```

The clocks change on Sunday, 28 March 2027. The next run is on **Monday**: the timer skips the night. In our test for October, it ran once, in the first of the two hours.

The cron of Ubuntu behaves differently. Its manual says that a job with a fixed time in the missing hour runs soon after the change, and a job in the doubled hour is not run again. Jobs with `*` in the minute or hour simply follow the new time. Other cron programs may skip the job or run it twice.

Three ways around it: keep the server in UTC. Or plan jobs outside of 1 to 3 o'clock. Or write the job so that a missing or a second run does no harm.

**The kernel knows no time zones.** It counts the seconds since 1 January 1970 in UTC. Only when a program **shows** a time, it looks into `/etc/localtime` and calculates. So a new time zone does not change the clock.

```bash
TZ=Asia/Tokyo date            # another zone, for this command only
date -u -d @1790000000        # turn such a number of seconds into a date
```

**When a country changes its summer time**, the new rules come with the package `tzdata`. Update it, and restart programs that run for a long time. They still have the old rules in memory.

**Only one may turn the clock.** If chrony runs, `systemd-timesyncd` must be off. On Ubuntu, the package of chrony removes the other one by itself.

**On Red Hat, the names differ:** the service is `chronyd`, and the file is `/etc/chrony.conf`. On Ubuntu they are `chrony` and `/etc/chrony/`.

**How many time servers?** With two that disagree, nobody knows which one is wrong. With three, the majority decides. The fourth is a reserve. So take at least four.

**Be the time server for others.** In the configuration of chrony:

```text
allow 10.20.0.0/16
local stratum 10
```

`allow` lets this network ask. `local` goes on answering even if your own sources are gone; the high number says "I am not very exact". Open UDP port 123. `chronyc clients` shows who asks.

**Signed time: NTS.** Normal time packets can be forged. NTS signs them, with keys from a connection over TCP port 4460. A small trap: certificates have dates. If your clock is wrong by years, the certificate looks invalid, and the clock cannot be corrected.

**Virtual machines that sleep.** After a pause, their clock is far behind. `makestep 1 -1` allows chrony to jump at any time if the error is more than one second. `-1` means "without a limit on how often". By default, it jumps only during the first corrections.

**`server` or `pool`?** `server NAME` uses one single clock. `pool NAME maxsources 4` takes up to four clocks behind one name, and replaces one that dies. Use `server` for the clocks of your own company, and `pool` for public names such as `2.pool.ntp.org`.

**Is a lower stratum better?** Not always. The number only counts the steps to an exact clock. A stratum 3 in your own building can be more exact than a stratum 1 on another continent, because the way there takes long and changes.

**`systemd-timesyncd` or chrony?** `systemd-timesyncd` is a small client. It asks one server at a time and cannot give the time to others. This is enough for a laptop or a simple virtual machine. chrony compares several clocks, finds a wrong one, and can also be the time server for others.

**A service that needs the right time from the start.** Write this into its unit:

```ini
[Unit]
Wants=time-sync.target
After=time-sync.target
```

This alone does not wait for anything. Something must hold the target back until the clock is right. For chrony, this is `chrony-wait.service`, and on Ubuntu it is switched off at first: `sudo systemctl enable chrony-wait.service`. For timesyncd, it is `systemd-time-wait-sync.service`. The price: if no time server answers, your service starts late.

**Two that fight for one clock.** In a virtual machine, the tools of the hypervisor (for example VMware Tools) can also set the time. If chrony runs too, they pull in different directions. You see it in the log of chrony: `System clock wrong by ... seconds` with the same large number, again and again. Let only one of them do it. Usually you switch off the regular time setting of the guest tools.

**Find the name of a time zone:** `timedatectl list-timezones | grep Berlin` prints `Europe/Berlin`. `tzselect` finds it with questions, but it changes nothing. The zones are files in `/usr/share/zoneinfo`, and `/etc/localtime` is a link to one of them.

**Old names.** `ntpd` with `/etc/ntp.conf` was the time service of earlier years, and `ntpq -p` showed its clocks. Today, this is chrony and `chronyc sources`.

**Much more exact: PTP.** NTP reaches about a millisecond. That is not enough for telephone networks or stock exchanges. **PTP** (*Precision Time Protocol*) lets the network card write the time on the packet and reaches less than a microsecond. `ethtool -T ens3` shows whether a card can do it. The programs are in the package `linuxptp`: `ptp4l` sets the clock of the card, and `phc2sys` takes it over into the system.

**A server of time for the whole world?** If `chrony.conf` has an `allow` line, others may ask your machine. Attackers use open time servers to send large answers to a victim (*amplification*). A normal server has no `allow` line. `sudo ss -ulnp` should show nothing on `0.0.0.0:123`.

**Three more words:** `driftfile` remembers how much this clock goes wrong, so that it is right sooner after a restart. `chronyc waitsync 6` waits up to a minute until the clock is right, good for scripts. And a **leap second** is sometimes added to the world time. Some servers do this in one step, and others spread it over hours (*smearing*). Do not mix the two kinds in one configuration.

**Linux and Windows on one computer, and one of them is always wrong by some hours.** Both read the clock in the hardware. Linux expects world time (UTC) there, and Windows the local time. The quick way is `sudo timedatectl set-local-rtc 1`, but then there is trouble twice a year, when the clock changes. Better tell Windows to use UTC. `set-local-rtc 0` is the way back.

### Rotate text files

```scene
title Why the log is empty after midnight
p gear 0,0.6 "Program" "holds the file"
o file 100,0 "app.log.1" "old"
n file 100,1.3 "app.log" "new, empty"
step The program writes into `app.log`. It holds the **file**, not the name. | p>o "write" blue | hi o
step At midnight, the file gets a new name: `app.log.1`. A new, empty `app.log` is made. | | hi n
step The program notices nothing. It goes on writing into the old file. | p>o "write" red | hi o
step A small signal says: "open your file again." Now it finds the new one. | p>n "write" green | hi n
```

The journal limits its own size. A text file such as `/var/log/app/app.log` grows until the disk is full. **logrotate** solves this. Think of a notebook. When it is full, you put it on the shelf, take a new one, and throw away the oldest from the shelf.

```text
# /etc/logrotate.d/lab-app
/var/log/lab-app/app.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    create 0640 root adm
    postrotate
        systemctl reload lab-app
    endscript
}
```

| Line | Meaning |
| --- | --- |
| The path | Which files. Patterns such as `*.log` are possible |
| `daily` | How often. Also `weekly`, `monthly`, `hourly` |
| `size 100M` | Instead of a time: only when it is bigger than this. `maxsize 100M` together with `daily`: daily, or earlier when too big |
| `rotate 14` | Keep 14 old files |
| `compress` | Pack old files with gzip |
| `delaycompress` | But not the newest old one, because the program may still write to it |
| `missingok` | No error if the file does not exist |
| `notifempty` | Do nothing with an empty file |
| `create 0640 root adm` | Create the new file with this mode, owner and group |
| `dateext` | Name old files by date and not by number |
| `sharedscripts` | Run the script once, not once per file |
| `postrotate` ... `endscript` | Commands to run after the rotation |

What happens to the files:

```text
before:  app.log          app.log.1        app.log.2.gz
after:   app.log (new)    app.log.1 (was app.log)    app.log.2.gz (was app.log.1)    app.log.3.gz
```

**Why `postrotate`?** Rotation renames `app.log` to `app.log.1`. But the program has the file **open**, and an open file does not care about its name (see [Files](/linux/02-files/)). So the program continues to write into `app.log.1`, and the new
`app.log` stays empty. The program must close and open its file again. Most do this on `SIGHUP`, which `systemctl reload` sends.

| Method | How | Risk |
| --- | --- | --- |
| Reload in `postrotate` | The program opens its log again | The program must support it |
| `copytruncate` | Copy the file, then empty the original | Lines written between the two steps are lost |
| Print to standard output | journald stores it | None. This is the best way for new programs |

Test before you trust it:

```bash
sudo logrotate -d /etc/logrotate.d/lab-app      # debug: only shows what it would do
sudo logrotate -f /etc/logrotate.d/lab-app      # force: rotate now
sudo cat /var/lib/logrotate/status              # when was each file rotated the last time?
```

`logrotate.timer` starts it once a day. So `hourly` in a file has no effect, unless you make this timer run every hour.

**The common rules** are in `/etc/logrotate.conf`: for example `weekly`, `rotate 4` and `create`. Its line `include /etc/logrotate.d` reads the files of the packages. What stands there for one log is stronger than the common rule.

**A new rule does nothing at first.** At the first run, logrotate only writes today's date for this file into `/var/lib/logrotate/status`. A `weekly` rule rotates one week later. To test at once, use `sudo logrotate -f FILE`.

**A log that can only grow.** With `chattr +a`, a file can be extended, but not renamed or deleted. So the rotation fails. Take the flag away before and put it back after:

```text
prerotate
    chattr -a /var/log/shop.log
endscript
postrotate
    chattr +a /var/log/shop.log
endscript
```

**`parent directory has insecure permissions`.** logrotate runs as root. If other users may write into the directory of the log, they could trick it with links. So it refuses. Write `su USER GROUP` into the rule, and it works with these rights. Or make the permissions of the directory tighter.

**`duplicate log entry`.** Two rules name the same file, often one with a `*` and one without. logrotate then leaves out the second one, or the whole file with the rules. Look for it with `grep -r 'NAME' /etc/logrotate.d /etc/logrotate.conf`, and take one away.

**Dates in the names:** `dateext` writes `app.log-20261224` in place of `app.log.1`. `dateformat -%Y%m%d-%H` changes the form. For a rule with `hourly`, you need the hour in it. Otherwise, the second file of the day would have the same name.

#### `tail -f` or `tail -F`: the log was rotated

You watch a log with `tail -f app.log`, and after midnight it is silent. The program still writes. What happened? We started both forms, renamed the file as logrotate does, and wrote into the new one:

```console
$ tail -f t.log
a
```

```console
$ tail -F t.log
a
tail: 't.log' has become inaccessible: No such file or directory
tail: 't.log' has appeared;  following new file
new
new2
```

- `-f` follows the **open file**. It was renamed to `t.log.1`, and `tail` still looks at that one. Nobody writes there any more.
- `-F` follows the **name**. When the name leads to another file, it opens the new one.

For logs, always use `-F`. For services, `journalctl -f` does not have this problem.

### systemd timers

```scene
title An alarm clock and its sleeper: two files with the same name
t clock 0,0.5 "backup.timer" "when?"
s gear 55,0.5 "backup.service" "what?"
j book 100,0.5 "Journal" "how did it go?"
t>s "ring" orange
s>j "output" gray
```

A **timer** is an alarm clock for a service. You need two files with the same name:

```ini
# /etc/systemd/system/backup.service
[Unit]
Description=Backup of the shop database

[Service]
Type=oneshot
ExecStart=/usr/local/bin/backup
```

```ini
# /etc/systemd/system/backup.timer
[Unit]
Description=Run the backup every night

[Timer]
OnCalendar=*-*-* 02:30:00
RandomizedDelaySec=10min
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl start backup.service              # test the job itself first
sudo systemctl enable --now backup.timer         # then switch on the timer
```

Enable the **timer** and not the service. The service would otherwise also run at every start of the machine.

| Setting | Meaning |
| --- | --- |
| `OnCalendar=` | At these times |
| `OnBootSec=15min` | 15 minutes after the start of the machine |
| `OnUnitActiveSec=1h` | One hour after the last run. After a reboot there was no last run, so **write it together with `OnBootSec=`**, which starts the first one |
| `Persistent=true` | If the machine was off at that time, run it soon after the start |
| `RandomizedDelaySec=10min` | Wait a random time up to 10 minutes, so that 100 servers do not start at the same second |
| `AccuracySec=1s` | How exact. The default is one minute, which saves energy |
| `Unit=other.service` | Start a unit with another name |

**The time expression** has the form `Weekday Year-Month-Day Hour:Minute:Second`. `*` means "every". Missing parts at the end are 0:

| Expression | Means |
| --- | --- |
| `*-*-* 02:30:00` | Every day at 02:30 |
| `Mon..Fri 02:30` | Monday to Friday |
| `*-*-01 04:00` | On the first of each month |
| `*:0/15` | Every 15 minutes, beginning at minute 0 |
| `minutely`, `hourly`, `daily`, `weekly`, `monthly` | At the start of each. `daily` is midnight |
| `Mon *-*-* 03:00 Asia/Kathmandu` | In another time zone |

Never guess. Ask:

```console
$ systemd-analyze calendar 'Mon..Fri 02:30' --iterations=2
  Original form: Mon..Fri 02:30
Normalized form: Mon..Fri *-*-* 02:30:00
    Next elapse: Wed 2026-12-23 02:30:00 UTC
       From now: 20h left
   Iteration #2: Thu 2026-12-24 02:30:00 UTC
       From now: 1 day 20h left
```

`Normalized form` is how systemd understood it, and `Next elapse` is the next time.

See all timers:

```console
$ systemctl list-timers
NEXT                            LEFT LAST                              PASSED UNIT                           ACTIVATES
Wed 2026-12-23 02:10:00 UTC  2min 1s -                                      - sysstat-collect.timer          sysstat-collect.service
Wed 2026-12-23 02:28:41 UTC    20min Tue 2026-12-22 14:29:59 UTC            - fwupd-refresh.timer            fwupd-refresh.service
```

| Column | Meaning |
| --- | --- |
| `NEXT`, `LEFT` | The next time, and how long until then. `-` means never |
| `LAST`, `PASSED` | The last time, and how long ago |
| `UNIT`, `ACTIVATES` | The timer, and the service that it starts |

`--all` also shows timers that are switched off.

**If the job still runs when the timer fires again**, nothing happens. A unit can run only once at a time. If the job fails, the service is "failed", and `systemctl --failed` shows it.

**Report success, not only failure.** First the failure: `OnFailure=` in the `[Unit]` part of the service starts another unit when the job fails, and this one tells you. The last line of the example is the better half: it reports each success.

```ini
# backup.service
[Unit]
OnFailure=notify@%n.service

[Service]
Type=oneshot
ExecStart=/usr/local/bin/backup.sh
ExecStartPost=/usr/bin/curl -fsS https://monitor.example.com/ping/backup
```

```ini
# notify@.service
[Service]
Type=oneshot
ExecStart=/usr/local/bin/send-alarm "%i has failed"
```

`%n` is the name of the unit, and `%i` is what stands after the `@`. (`send-alarm` stands for your own script, for example a mail or a chat message.)

But `OnFailure=` has a hole: if the timer is disabled or the machine is off, nothing fails, and nobody hears anything. So the better way is the other one. `ExecStartPost=` runs only after success and reports to a monitor. The **monitor** raises the alarm when the report does **not** arrive in time.

**On the last day of the month:** `OnCalendar=*-*~01 02:00`. The sign `~` counts from the end. cron has nothing like this, so people let it start on four days and test the date:

```text
0 2 28-31 * * [ "$(date -d tomorrow +\%d)" = 01 ] && /usr/local/sbin/month-end
```

`WakeSystem=true` in the part `[Timer]` even wakes up a sleeping machine, if the hardware can do it.

### cron

```story
"It works when I type it. At night, it does not work." Lena has written her first cron job.
You ask only one question: "Which directory are you in when you type it?" Her face changes slowly.
At night, nobody is there who has a terminal, your settings, a long `PATH`. Your job wakes up **in a nearly empty room**.
```

cron is older and exists on every Unix system. One line is one job:

```text
# minute hour day-of-month month day-of-week command
30 2 * * 1-5 /usr/local/bin/backup >> /var/log/backup.log 2>&1
```

| Field | Values |
| --- | --- |
| Minute | 0 to 59 |
| Hour | 0 to 23 |
| Day of the month | 1 to 31 |
| Month | 1 to 12, or `jan` |
| Day of the week | 0 to 7, both 0 and 7 are Sunday, or `mon` |

| Sign | Means | Example |
| --- | --- | --- |
| `*` | Every | |
| `,` | List | `0 8,20 * * *`: at 8 and at 20 |
| `-` | Range | `1-5`: Monday to Friday |
| `/` | Steps | `*/15 * * * *`: every 15 minutes |
| `@daily`, `@reboot` | Short forms | `@reboot`: once after each start |

| Place | Whose jobs |
| --- | --- |
| `crontab -e` | Yours. `crontab -l` lists them. `crontab -r` **deletes all**, without a question |
| `/etc/cron.d/*`, `/etc/crontab` | The system's. They have a sixth field for the user, before the command |
| `/etc/cron.daily/`, `hourly`, `weekly`, `monthly` | Scripts, run in order. The name must not contain a dot: `backup.sh` is **ignored** |

**Why does it work by hand, but not from cron?** The five usual reasons:

1. **`PATH` is short.** cron does not read your `~/.bashrc`. Use full paths, or set `PATH=` in the first line of the crontab.
2. **The current directory** is your home. Use full paths for files as well.
3. **`%` is special.** The command ends at the first `%`, and the text after it becomes the input of the command. Write `\%`, for example in `date +\%F`.
4. **The output goes nowhere.** cron sends it by e-mail, and most servers have no mail. Redirect it, or use `| logger -t backup`.
5. **`sh` runs it, not Bash.** `[[ ]]` and arrays fail. Set `SHELL=/bin/bash`, or put the command into a script.

`journalctl -u cron` shows if cron started the job. Here a test job prints something and has an unescaped `%`:

```console
$ journalctl -u cron -n 3
Dec 23 02:19:01 lab CRON[4352]: pam_unix(cron:session): session opened for user student(uid=1000) by student(uid=0)
Dec 23 02:19:01 lab CRON[4355]: (student) CMD (echo "path=$PATH home=$HOME shell=$SHELL pwd=$PWD"; echo 100)
Dec 23 02:19:01 lab CRON[4352]: (CRON) info (No MTA installed, discarding output)
```

1. `CMD` is what cron really started. We wrote `echo 100%x`. Everything from the `%` on is missing.
2. `No MTA installed, discarding output`: the job printed something, and there is no mail program, so cron threw it away. This line tells you that you are losing messages.

If day of the month **and** day of the week are both set, the job runs when **either** of them matches.

| | cron | systemd timer |
| --- | --- | --- |
| Setup | One line | Two files |
| Log | You must redirect it | In the journal |
| Overlapping runs | Possible. Use `flock`, see below | Not possible |
| Missed runs | Skipped, except for `/etc/cron.daily` with anacron | `Persistent=true` |
| Limits, dependencies | No | Yes |
| Seconds, time zones | No | Yes |

**Only one run at a time: `flock`.** It takes a lock on a file while the command runs. A second run sees the lock:

```console
$ flock -n /tmp/job.lock sleep 5 &
$ flock -n /tmp/job.lock echo second; echo $?
1
```

`-n` means "do not wait". The second command did not run, and `flock` ended with code 1. Without `-n`, it would wait. The lock disappears by itself when the command ends, also after a crash. One exception: if the command leaves a child running in the background, that child still holds the lock. `flock -o` avoids this.

Two things to know:

- The lock is **advisory**, which means "a polite sign on the door". It stops only programs that ask for the lock too. A script without `flock` can still write to the same files.
- Why not a simple file such as `/run/backup.pid`? Between "is the file there?" and "create it", a second run can do the same, so both start (a **race**). And after a crash the file stays, although nobody runs. Its number may even belong to another program by now. The kernel removes a lock in every case.

In a crontab:

```text
*/5 * * * * flock -n /tmp/sync.lock /usr/local/bin/sync.sh
```

**The daily, weekly and monthly directories.** Scripts in `/etc/cron.daily`, `cron.weekly` and `cron.monthly` are started from `/etc/crontab`:

```text
25 6	* * *	root	test -x /usr/sbin/anacron || { cd / && run-parts --report /etc/cron.daily; }
```

At 6:25, `run-parts` starts every script in the directory. If the program **anacron** is installed, cron leaves this work to it, because anacron also catches up on days when the machine was off.

**For other users.** `sudo crontab -u mia -l` shows the crontab of mia, and `-e` edits it. If the file `/etc/cron.allow` exists, only the names in it may use `crontab`. If not, all may, except the names in `/etc/cron.deny`.

**Find every alarm clock on a machine.** You have taken over a server, as you did with beans. `crontab -l` shows only your **own** jobs. These are the most important places (also look at `/etc/anacrontab` and at the timers of single users, `systemctl --user list-timers`; on Red Hat, the crontabs are in `/var/spool/cron`):

```bash
sudo ls /var/spool/cron/crontabs            # who has an own crontab? One file for each user
sudo crontab -u root -l                     # read one of them, here that of root
cat /etc/crontab; ls /etc/cron.d            # the tables of the system. Here, field 6 is the user
ls /etc/cron.hourly /etc/cron.daily /etc/cron.weekly /etc/cron.monthly
systemctl list-timers --all                 # timers of systemd
atq                                         # single jobs of `at`, if it is installed
```

On beans, the second command gave the answer. In the crontab of root stood one line:

```text
14 3 * * * /home/tom/do-not-touch.sh
```

To switch such a job off without losing it, open the table with `sudo crontab -u root -e` and write a `#` in front of the line. And one question should remain in your head: why does **root** run a file that lies in the home of a normal user?

**One single run in the future:** `systemd-run --on-active=30min COMMAND`. Or install `at`: `echo '/usr/local/bin/x.sh' | at now + 5 minutes`. `atq` lists what waits, and `atrm NUMBER` deletes it.

**What would run today?** `/etc/cron.daily` contains scripts. `run-parts --test` lists the ones that would run, and starts nothing:

```console
$ run-parts --test /etc/cron.daily
/etc/cron.daily/apport
/etc/cron.daily/apt-compat
/etc/cron.daily/dpkg
/etc/cron.daily/logrotate
/etc/cron.daily/man-db
```

Is yours missing? Then it is not executable (`chmod +x`), or it has a dot in its name.

**How anacron remembers.** It writes the date of the last run into `/var/spool/anacron`. `/etc/anacrontab` says how many days may pass. If more have passed, the job runs. Only days count, so it can do a job at most once a day.

**Once, at a certain time: `at`.** Install the package `at`. Its service `atd` must run.

```bash
at 22:00                                      # type the commands, end with Ctrl+D
echo /usr/local/bin/report.sh | at 22:00      # the same in one line
at 22:00 tomorrow
atq                                           # what is waiting?
```

**More about `flock`.**

| Option | Effect |
| --- | --- |
| `-w 60` | Wait at most 60 seconds, then give up with exit code 1 |
| `-E 75` | Use this exit code for "I did not get the lock". So you can tell it from an error of the command |
| `-x` | An **exclusive** lock, the default: only one may have it |
| `-s` | A **shared** lock: many may have it at the same time |

It is like a room. Many people can sit and read in it (`-s`). But if somebody wants to paint the walls (`-x`), they must wait until **all** readers are gone, and then nobody else may come in.

**`crontab FILE` replaces everything.** With a file name, `crontab` does not add to your table. It throws the old table away and takes the file instead:

```console
$ crontab -l
5 4 * * * /bin/true
$ cat c
6 4 * * * /bin/false
$ crontab c
$ crontab -l
6 4 * * * /bin/false
```

The job at 4:05 is gone, and there was no question. To add a job from a script, save the table, add to the copy, and give the copy back:

```bash
crontab -l > cron.bak                                # the old table. Keep it
cp cron.bak cron.new
echo '6 4 * * * /usr/local/bin/report.sh' >> cron.new
crontab cron.new
```

By hand, `crontab -e` is easier. Never edit the files in `/var/spool/cron` directly. `crontab` checks the lines, sets the owner and the mode, and tells cron about the change.

**On Red Hat, the names are different.** The service is `crond`, not `cron`: `journalctl -u crond`. And its log file is `/var/log/cron`.

**A file in `/etc/cron.d` is ignored.** Jobs there can run as root. So cron accepts such a file only if it belongs to root and if nobody else may write to it. Otherwise you find this in the log, and no job runs:

```text
cron[3490]: (*system*bad1) INSECURE MODE (group/other writable) (/etc/cron.d/bad1)
```

The repair: `sudo chown root:root FILE` and `sudo chmod 644 FILE`.

**All jobs of one user have stopped.** Before each job, cron asks whether the account is still valid. If the **password** of the user has expired, the answer is no, although nobody types a password here. Look with `sudo chage -l app`. For an account that belongs to a program, switch off the ageing: `sudo chage -M -1 app`.

**A lock inside the script.** Then nobody can forget `flock` in the crontab:

```bash
#!/bin/bash
exec 9>/run/lock/report.lock      # open the file with the number 9, until the script ends
flock -n 9 || exit 1              # take the lock on number 9. Somebody else has it? Then stop
```

0, 1 and 2 are the usual three channels, so we take a free number. When the script ends, the file is closed, and the lock is free again.

**"Do it when the machine is not busy."** The package `at` also has the command `batch`. `at 22:00` starts a job once at a fixed time. `batch` starts it as soon as the load falls below a limit.

**Who may use `at`?** `/etc/at.allow` and `/etc/at.deny` work like the files of cron: if the first one exists, only the names in it may. If neither exists, only root may. Ubuntu has an `at.deny` with the names of system accounts.

**The last line needs an end.** If the file does not end with a line break, cron does not take it. We saw: `new crontab file is missing newline before EOF, can't install`. The old table stays.

**All servers at the same second.** The same line on 100 servers starts 100 jobs at once. With cron, wait for a random time first: `sleep $((RANDOM \% 3600)) && job`. `RANDOM` needs the line `SHELL=/bin/bash` at the top, and `%` needs the backslash.

**`/etc/anacrontab`** has four columns: every how many days, how many minutes to wait after the start of anacron, a name, and the command. `START_HOURS_RANGE` says in which hours it may start, and `RANDOM_DELAY` adds some minutes by chance.

**Never delete the lock file of `flock`.** The lock belongs to the inode and not to the name. If you delete the file, a waiting job gets the lock of the old one, and the next job makes a new file and locks that. Now both run. An empty lock file does no harm.

**Two jobs with two locks** can wait for each other for ever: each has one lock and wants the other one. So take them in the same order everywhere, or use `flock -w 60`, which gives up after a minute.

## Worked example

**Problem:** users saw errors "around 6 this morning". Find the cause.

1. **Start wide in time, strict in level.** What went wrong anywhere on the machine?

   ```bash
   journalctl --since 05:50 --until 06:20 -p warning
   ```

2. **One unit stands out.** Now read **everything** from it, including the normal lines before the first error, because the cause usually comes before the symptom:

   ```bash
   journalctl -u app --since 05:55 --until 06:05
   ```

   The first error is at 06:00:03: `could not write file`.

3. **What else happened at that second?** Without a unit filter, since the cause can be in another unit, and with exact times:

   ```bash
   journalctl --since '05:59:50' --until '06:00:10' -o short-precise
   ```

   At 06:00:00.112, `systemd[1]: Starting export.service`.

4. **Who starts at 06:00?** `systemctl list-timers --all` and `grep -r . /etc/cron.d` show `export.timer`.
5. **What does it do?** `journalctl -u export -S 06:00 -o cat` prints `writing 40 GB`. It filled the disk, and the application could not write.
6. **Prove it:** `journalctl -g 'No space left' -S 06:00 -U 06:10` shows the same error from three services, all after the export began.

"Around 6" had become 06:00:00.112. That is the method: wide, then narrow, then back to wide for a few seconds around the first error.

## Demo lab

Files are in
[`labs/linux/08-logs`](https://github.com/prasaisushant/learn/tree/main/labs/linux/08-logs).

1. `sudo ./setup.sh`. It starts an application and a timer that fires every minute.
2. `journalctl -u lab-app -p warning -n 3`. Expected: "slow request" lines only.
3. Rotate and check that both files make sense. (The lab rule has `size 1k`: it rotates as soon as the file is larger than 1 KB. With `daily`, you would need `-f`.)

   ```console
   $ sudo logrotate /etc/logrotate.d/lab-app; sudo ls -l /var/log/lab-app
   -rw-r----- 1 root adm   165 Dec 22 06:17 app.log
   -rw-r--r-- 1 root root 1752 Dec 22 06:17 app.log.1
   ```

   Expected: the new `app.log` grows.
4. Look at the timer:

   ```console
   $ systemctl list-timers lab-tidy.timer
   NEXT                        LEFT LAST                         PASSED UNIT           ACTIVATES
   Tue 2026-12-22 06:18:00 UTC  49s Tue 2026-12-22 06:17:00 UTC 10s ago lab-tidy.timer lab-tidy.service
   ```

5. `journalctl -t lab-tidy -n 2`. Expected: two "tidy finished" lines, one minute apart.
6. Write an entry with your own field, and find it again:

   ```bash
   printf 'MESSAGE=order saved\nPRIORITY=4\nSYSLOG_IDENTIFIER=shop\nORDER_ID=99\n' | logger --journald
   journalctl ORDER_ID=99 -o json-pretty
   ```

   Expected: `"PRIORITY" : "4"` and `"ORDER_ID" : "99"`, and fields with `_` that you did not write.
7. `./teardown.sh`.

## Exercises

**Recall**

1. Which command shows errors from the previous boot?
2. What does `Persistent=true` do?
3. What is the risk of `copytruncate`?

**Apply**

4. Limit the journal to 500 MB.
5. Write a calendar expression for 04:00 on the first day of every month, and check it.
6. Write a logrotate rule: daily, 14 files, compressed, skipping empty files.

**Troubleshoot**

7. A cron job works by hand but not from cron. Name three checks.
8. `journalctl -u app` shows "No entries". What could be the reasons?
9. After a reboot, older logs are gone. Why?

**Design**

10. Fifty servers need central logs. What do you send, and what do you do when the central system is down?
11. How do you make sure that someone notices when a nightly backup did not run?
12. What should an application write in each log line?

<details>
<summary>Solutions</summary>

1. `journalctl -b -1 -p err`
2. If the machine was off at the scheduled time, the job runs soon after the timer becomes active again.
3. Lines written between the copy and the truncate are lost.
4. A file in `/etc/systemd/journald.conf.d/` with `[Journal]` and `SystemMaxUse=500M`, then `sudo systemctl restart systemd-journald`.
5. `*-*-01 04:00:00`, checked with `systemd-analyze calendar`.
6. `daily`, `rotate 14`, `compress`, `delaycompress`, `notifempty`, `missingok`, plus a reload or `copytruncate`.
7. `PATH` and environment, relative paths, permissions of the crontab's user, unescaped `%`, and the output, which goes to local mail or nowhere. `journalctl -u cron` shows whether it started.
8. Missing rights to read the journal, a wrong unit name, the program logs to a file, or the entries were removed by the size limit.
9. The journal was in `/run`, because `/var/log/journal` did not exist or `Storage=volatile` was set.
10. Structured lines with host and service names. Buffer on disk at each server, limit the buffer, and keep local logs for a few days.
11. Alert when the success is missing: the job reports to a monitor after it finishes, and the monitor raises an alarm when no report arrives.
12. Time with zone, level, message, and a request ID. Never passwords, tokens or personal data.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "`lab-app` is running, but `/var/log/lab-app/app.log`
has stayed empty since last night's rotation. Also, the tidy job no longer runs."

<details>
<summary>Solution</summary>

**Empty log.** `sudo ls -l /proc/PID/fd` for the main PID of `lab-app` shows
that it writes to `app.log.1`. Rotation renamed the file, and nothing told the
program. `/etc/logrotate.d/lab-app` has no `postrotate` block. Add it back, as shown
above, and run `sudo systemctl reload lab-app` so that logging moves to the new
file at once.

**Timer.** `systemctl list-timers --all` shows no next run for `lab-tidy.timer`.
Its `OnCalendar` is `*-02-30`, and 30 February does not exist.
`systemd-analyze calendar` reports that it never elapses. Set it to `minutely`,
run `daemon-reload`, and restart the timer.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the option of `journalctl` that keeps showing new entries.
= -f
= --follow
! It works like `tail -f`.

? A job consists of `backup.service` and `backup.timer`. Which one do you enable?
- `backup.service`
+ `backup.timer`
- Both
! The timer starts the service.

? A program keeps writing to `app.log.1` after rotation. Why?
- The disk is full
+ It still has the old file open
- logrotate renamed it twice
! Renaming does not change open files. Tell the program to reopen its log.

? A script prints `<3>disk failed` on standard output, and systemd started it. What does the journal store?
- The text `<3>disk failed` with priority 6
+ The text `disk failed` with priority 3, an error
- Nothing, because of the `<`
! The number in front sets the priority, and journald removes it.

? What does `logrotate -d FILE` do?
- Deletes old logs
- Runs in the background
+ Shows what would happen, and changes nothing
! `-f` forces a real rotation.

? What is the sixth field in a file in `/etc/cron.d`?
- The command
+ The user
- The year
! A personal crontab has no user field.

? Which setting keeps the journal after a reboot?
+ `Storage=persistent`
- `Storage=volatile`
- `Storage=none`
! The journal is then stored in `/var/log/journal`.

? Which command explains the expression `Mon *-*-* 03:00`?
- `systemctl list-timers`
+ `systemd-analyze calendar`
- `crontab -l`
! It also prints the next time.

? A timer fires while its service is still running from the last time. What happens?
- A second copy starts
+ Nothing, no second copy starts
- The running one is killed
! A unit that is already active is not started again.

? The journal says "Suppressed 4312 messages". What happened?
- The messages are in another file
- The messages were less important
+ The service logged too fast, and journald dropped lines
! Look at `RateLimitIntervalSec` and `RateLimitBurst`.
```

## Common mistakes

- **Reading only the last error.** Find the first one.
- **Forgetting the time zone.** Servers usually use UTC. Your users do not.
- **Making a timer and starting the service at boot as well.** The service then also runs at every boot.
- **Rotating without telling the program.**

## In production

- **Containers:** write to standard output and standard error. A log file inside a container is lost with it.
- **Kubernetes:** the runtime stores container output on the node and the kubelet rotates it. `kubectl logs --previous` reads the last crashed container. CronJobs need `concurrencyPolicy` to prevent overlap.
- **Cloud:** machines disappear when they are replaced, so logs must leave the machine quickly.

## Oral questions

1. *Where do a service's logs go on Ubuntu?* Strong answer: stdout to journald, forwarded to rsyslog, own files, and how long each lasts. ([What journald is](#what-journald-is-in-plain-words))
2. *Explain log rotation and how it can lose data.* Strong answer: rename and open inode, reload or copytruncate, disk space of deleted files. ([Rotate text files](#rotate-text-files))
3. *cron or timer?* Strong answer: logging, overlap, missed runs, limits, simplicity. ([cron](#cron))
4. *How do you investigate an incident with logs?* Strong answer: time window, wide then narrow, first error, correlate other units, clock and zone. ([Worked example](#worked-example))
5. *How do you know that a job did not run?* Strong answer: monitor success, not only failure. ([systemd timers](#systemd-timers))

## Cheat sheet

| Task | Command |
| --- | --- |
| Service log, this boot | `journalctl -b -u NAME` |
| Errors since a time | `journalctl -p err --since '1 hour ago'` |
| Entries with a field | `journalctl FIELD=VALUE`, values: `journalctl -F FIELD` |
| Exact times, all fields | `journalctl -o short-precise`, `-o verbose` |
| Previous boot, kernel only | `journalctl -k -b -1` |
| Output of a command into the journal | `systemd-cat -t NAME COMMAND` |
| Journal settings in use | `systemd-analyze cat-config systemd/journald.conf` |
| Free journal space | `sudo journalctl --vacuum-size=500M` |
| Write a test line | `logger -t mytag 'message'` |
| Test rotation | `sudo logrotate -d /etc/logrotate.conf` |
| All timers | `systemctl list-timers --all` |
| Run a timer's job now | `sudo systemctl start NAME.service` |

Priorities: 0 emerg, 1 alert, 2 crit, 3 err, 4 warning, 5 notice, 6 info, 7 debug.

## Primary sources

- [`journalctl(1)`](https://www.freedesktop.org/software/systemd/man/latest/journalctl.html), [`journald.conf(5)`](https://www.freedesktop.org/software/systemd/man/latest/journald.conf.html)
- [`systemd.timer(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html), [`systemd.time(7)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.time.html)
- `man 8 logrotate`, `man 5 crontab`

```next
You have found out who wakes beans at 3:14. It is Tom's script, and it writes a **backup**, every single night.
"That is good, isn't it?" says Mira. It would be good. The script writes to `/mnt/backup`, the backup disk. Then you look at the shelf behind beans. There lies a disk with the label "backup". Next to it lies its cable.
/linux/09-storage/ | Storage
```
