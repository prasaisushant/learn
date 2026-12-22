---
title: Logs and scheduled jobs
description: How to search the journal, rotate log files without losing lines, and run jobs on a timer.
sidebar:
  order: 8
---

*Tested on Ubuntu 26.04.1 LTS, systemd 259, with rsyslog and logrotate from the default server image.*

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

### Searching the journal

| Goal | Command |
| --- | --- |
| One service, this boot | `journalctl -b -u nginx` |
| Follow | `journalctl -fu nginx` |
| Time range | `journalctl --since '10 min ago'`, `--since 02:00 --until 03:00` |
| Errors and worse | `journalctl -p err` |
| Kernel | `journalctl -k` |
| Previous boot | `journalctl -b -1` |
| By program | `journalctl /usr/sbin/sshd` |
| Text in the message | `journalctl -u nginx -g 'timeout'` |

Members of the groups `adm` and `systemd-journal` can read everything. Other users
see only their own messages, with a hint that says so. Do not read "No entries" as
"no errors" before you check that.

Priorities go from 0 (`emerg`) to 7 (`debug`). `-p err` shows 0 to 3.

Each entry has more fields than the default view shows:

```bash
journalctl -u lab-app -n 1 -o json-pretty
journalctl _PID=1234 --since today
```

Fields that start with `_` are added by journald and cannot be faked by the
program.

### Storage

With the default `Storage=auto`, the journal is kept on disk if
`/var/log/journal` exists. Ubuntu creates it. Otherwise logs live in `/run` and
disappear at reboot.

```console
$ journalctl --disk-usage
Archived and active journals take up 8M in the file system.
$ journalctl --list-boots
IDX BOOT ID                          FIRST ENTRY                 LAST ENTRY
  0 35f70fb1b3cb4528a15044dc58b75da3 Tue 2026-12-22 05:56:38 UTC Tue 2026-12-22 06:17:10 UTC
```

By default the journal uses at most 10% of the filesystem and never more than
4 GB. Set `SystemMaxUse=` in a file under `/etc/systemd/journald.conf.d/` to
change it.

journald also limits each service to 10,000 messages in 30 seconds. After that it
drops messages and records "Suppressed N messages".

### Rotating text files

```text
/var/log/lab-app/app.log {
    size 1k
    rotate 3
    missingok
    notifempty
    create 0640 root adm
    postrotate
        systemctl reload lab-app
    endscript
}
```

Rotation renames `app.log` to `app.log.1` and creates a new file. The program
still has the old inode open, so it must open the file again. `postrotate` tells
it to.

| Method | How | Risk |
| --- | --- | --- |
| Reload in `postrotate` | The program reopens its log | Needs support in the program |
| `copytruncate` | Copy the file, then empty the original | Lines written between the two steps are lost |
| Log to standard output | journald stores it | No files to manage |

`logrotate -d FILE` shows what would happen and changes nothing. `-f` forces a
rotation. On Ubuntu, `logrotate.timer` starts it every day.

### Timers

A timer starts the unit with the same name.

```ini
# lab-tidy.timer
[Unit]
Description=Run the lab tidy job every night

[Timer]
OnCalendar=*-*-* 02:30:00
RandomizedDelaySec=10min
Persistent=true

[Install]
WantedBy=timers.target
```

- `Persistent=true` runs a missed job soon after boot.
- `RandomizedDelaySec` spreads the start, so that many servers do not hit one target together.
- Enable the **timer**, not the service: `systemctl enable --now lab-tidy.timer`.

Always check a time expression:

```console
$ systemd-analyze calendar 'Mon..Fri 02:30' --iterations=2
  Original form: Mon..Fri 02:30
Normalized form: Mon..Fri *-*-* 02:30:00
    Next elapse: Wed 2026-12-23 02:30:00 UTC
       From now: 20h left
   Iteration #2: Thu 2026-12-24 02:30:00 UTC
       From now: 1 day 20h left
```

### cron

```text
# minute hour day-of-month month day-of-week command
30 2 * * 1-5 /usr/local/bin/backup >> /var/log/backup.log 2>&1
```

`crontab -e` edits your jobs. Files in `/etc/cron.d/` have an extra user field
before the command. In a crontab, `%` means a new line, so write `\%`. When both
day fields are set, the job runs if **either** matches.

| | cron | systemd timer |
| --- | --- | --- |
| Setup | One line | Two files |
| Log | You must redirect it | In the journal |
| Overlapping runs | Possible | Not possible: one unit runs once |
| Missed runs | Skipped | `Persistent=true` |
| Limits and dependencies | No | Yes |

### Settings that are easy to forget

**Where the journal is kept.** `Storage=` in a file under `/etc/systemd/journald.conf.d/` decides:

| Value | Meaning |
| --- | --- |
| `auto` | On disk if `/var/log/journal` exists, otherwise in memory |
| `persistent` | On disk. The directory is created |
| `volatile` | Only in memory. Everything is gone after a reboot |

After a change, run `sudo systemctl restart systemd-journald`.

**A service that logs too much.** The journal drops messages when one service writes too many in a
short time, and notes "Suppressed ... messages". `RateLimitIntervalSec=` and `RateLimitBurst=` set the
limit.

**Compress one round later.** With `compress`, logrotate packs the old file at once. A program that
still writes to it would lose lines. `delaycompress` waits until the next rotation.

**Which file does the program write to?** `sudo ls -l /proc/PID/fd` shows its open files. After a
rotation, you may see `app.log.1` there: the program still uses the renamed file and needs a reload.

**Timers without a next run.** `systemctl list-timers` hides inactive ones. Add `--all`. To write
every minute, use `OnCalendar=minutely`. Check every expression with `systemd-analyze calendar`.

### Is the clock right?

You compare the logs of two servers, and the answer comes before the question. One clock is wrong. A wrong clock also
breaks certificates, logins with codes, and databases.

```console
$ timedatectl
               Local time: Tue 2026-12-22 14:41:40 UTC
                 RTC time: Tue 2026-12-22 14:41:40
                Time zone: Etc/UTC (UTC, +0000)
System clock synchronized: no
              NTP service: active
```

Read the two last lines together. The service runs, but the clock is **not** synchronized. Why?

```console
$ chronyc sources
MS Name/IP address         Stratum Poll Reach LastRx Last sample
===============================================================================
^? 185.125.190.122               0   6     0     -     +0ns[   +0ns] +/-    0ns
```

`^?` and `Reach 0` mean that no answer came from this server. Our lab machine has no way to UDP port 123. On a healthy
machine, one line begins with `^*`. This is the server in use. `chronyc tracking` then shows how far away your clock is.

- Ubuntu 26.04 uses **chrony**. Older versions used `systemd-timesyncd`.
- Keep servers in UTC. Then no hour is missing or doubled when the clocks change. `sudo timedatectl set-timezone Etc/UTC`.
- `journalctl --utc` shows a log in UTC, whatever the machine uses.

### Write to the log yourself

```console
$ logger -t lab 'hello from logger'
$ journalctl -t lab -n 1
Dec 22 14:41:40 lab lab[7759]: hello from logger
```

`-t` sets the name. `logger -p user.err TEXT` also sets the priority. Use it in scripts that cron runs, so that their messages
are not lost.

Each entry in the journal has many hidden fields. `-o json` or `-o verbose` shows them, and you can search for each one:

```bash
journalctl -t lab -n 1 -o json-pretty
journalctl _UID=1000 --since today
journalctl -F _SYSTEMD_UNIT          # all values of one field
```

### Send logs to another machine

If a server dies or is attacked, its local logs are gone. With `rsyslog`, one line sends a copy to a central server:

```text
# /etc/rsyslog.d/60-forward.conf
*.* @@logs.example.com:514
```

`@@` means TCP, and one `@` means UDP, which loses messages under load. Both send plain text. Use TLS outside of a trusted
network. Then `sudo rsyslogd -N1` checks the file, and `sudo systemctl restart rsyslog` activates it. Other common senders are Grafana
Alloy, Fluent Bit and Vector. *(The syntax comes from the rsyslog documentation. We did not run a second server for it.)*

## Worked example

**Problem:** users saw errors "around 6 this morning". Find the cause.

Start wide, then narrow down:

```bash
journalctl --since 05:50 --until 06:20 -p warning
```

One unit stands out. Read everything from it, including the normal lines before
the first error, because the cause usually comes before the symptom:

```bash
journalctl -u app --since 05:55 --until 06:05
```

Then ask what else happened at that moment, without a unit filter, since the cause
can be in another unit:

```bash
journalctl --since '05:59:50' --until '06:00:10'
```

A job at exactly 06:00 is a common answer. `systemctl list-timers` and
`grep -r . /etc/cron.d` show what starts then.

## Demo lab

Files are in
[`labs/linux/08-logs`](https://github.com/prasaisushant/learn/tree/main/labs/linux/08-logs).

1. `sudo ./setup.sh`. It starts an application and a timer that fires every minute.
2. `journalctl -u lab-app -p warning -n 3`. Expected: "slow request" lines only.
3. Rotate and check that both files make sense:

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
6. `./teardown.sh`.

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
11. Alert on the absence of success: the job reports to a monitor after it finishes, and the monitor raises an alarm when no report arrives.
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

? What does `journalctl -p warning` show?
- Only warnings
+ Warnings and everything more serious
- Warnings and everything less serious
! It shows levels 0 to 4.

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

1. *Where do a service's logs go on Ubuntu?* Strong answer: stdout to journald, forwarded to rsyslog, own files, and how long each lasts.
2. *Explain log rotation and how it can lose data.* Strong answer: rename and open inode, reload or copytruncate, disk space of deleted files.
3. *cron or timer?* Strong answer: logging, overlap, missed runs, limits, simplicity.
4. *How do you investigate an incident with logs?* Strong answer: time window, wide then narrow, first error, correlate other units, clock and zone.
5. *How do you know that a job did not run?* Strong answer: monitor success, not only failure.

## Cheat sheet

| Task | Command |
| --- | --- |
| Service log, this boot | `journalctl -b -u NAME` |
| Errors since a time | `journalctl -p err --since '1 hour ago'` |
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
