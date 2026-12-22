---
title: Troubleshooting method
description: A repeatable way to find a fault on a Linux server under pressure, with a final lab that combines everything.
sidebar:
  order: 18
---

*Tested on Ubuntu 26.04.1 LTS, kernel 7.0, systemd 259.*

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

### 1. Define the symptom

"It doesn't work" cannot be tested. Ask:

- What exactly do you see? The full error text and the time.
- Who is affected? One user, one server, everybody?
- When did it last work?
- Can you repeat it? Find **one command** that shows the fault. You will use it after every change.

### 2. What changed?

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

### 4 and 5. One hypothesis, one cheap test

Say it as a sentence that can be wrong: "The service cannot write, because the
filesystem is full." Then choose a test that would prove it wrong. `df -h` takes a
second.

Prefer tests that split the problem in half. Checking the port locally on the server
divides everything into "the service" and "the way to it".

Change one thing at a time, and undo a change that did not help.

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

- **Workaround:** restores service, and the cause remains. Good in an outage, if you record it.
- **Fix:** removes the cause.
- **Cover-up:** hides the symptom and removes protection, such as `chmod 777`, `setenforce 0`, or a restart every hour from cron.

In an outage, restore service first. But save the evidence: copy logs, `ps`, `ss` and
`dmesg` output **before** you restart.

### 7. Verify

Use the command from step 1, from the user's side. Then ask whether the repair survives a
restart of the service and a reboot.

### 8. A five-line incident review

```text
Impact:      Orders failed for 24 minutes for all users.
Cause:       A metrics job filled the data volume and kept a deleted file open.
Detection:   A customer called. No alert fired.
Fix:         Stopped the job. The volume went from 100% to 1%.
Prevention:  Separate volume for metrics. Alert at 80% for space and inodes.
```

Write about systems, not people. "The script had no check for an empty variable" can be
fixed. "Sam made a mistake" cannot.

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
diff good/packages.txt bad/packages.txt
```

**Give a file to a service.** If a service runs as its own user, it must be able to read its files.
`chown USER:GROUP FILE` changes the owner, and `chgrp GROUP FILE` only the group. Mode 640 with the
group of the service is usually right for a configuration file.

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
5. For example `{ date; uptime; ps -eo pid,ppid,stat,pcpu,rss,cmd; ss -tunap; df -h; df -i; free -m; journalctl -p err -n 100 --no-pager; } > "/tmp/state-$(date +%s).txt" 2>&1`, run as root.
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

1. *Tell me about a hard fault that you solved.* Strong answer: symptom, wrong ideas and how you ruled them out, cause, proof, prevention.
2. *A site is slow for some users. Where do you start?* Strong answer: which users, what they share, measurement from their side, then halving the path.
3. *How do you work when you do not know the system?* Strong answer: outside in, logs, unit files, open ports, comparison with a healthy one, and saying what is unknown.
4. *When do you ask for help?* Strong answer: early with a summary of facts, a time limit, the impact on users.
5. *How do you stop a fault from coming back?* Strong answer: cause and not symptom, an alert, a test, automation, and a review without blame.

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
