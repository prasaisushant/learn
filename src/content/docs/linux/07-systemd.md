---
title: systemd services
description: How systemd starts, orders, restarts and limits services, and how to debug one that will not run.
sidebar:
  order: 7
---

*Tested on Ubuntu 26.04.1 LTS, systemd 259.*

## Why this matters

After a power cut, an application server comes back but the application does not.
It started before the database, failed five times in two seconds, and systemd
stopped trying. Starting it by hand worked, so the fault looked random. Three
settings decide this outcome: ordering, dependency and restart limits.

## Objectives

After this page you can:

- write a service unit from memory
- explain the difference between `Wants=`, `Requires=` and `After=`
- explain the difference between starting and enabling a unit
- change a packaged unit safely with a drop-in
- diagnose a failed service from its status, exit code and log
- limit what a service can do to the rest of the system

## Prerequisites

- [Signals](/linux/06-signals/)
- [Users and permissions](/linux/03-permissions/)

## Mental model

systemd is PID 1. It keeps a graph of units. When you start one, systemd collects
everything it needs, puts it in order, and starts what it can at the same time.

```mermaid
flowchart LR
  F1["/usr/lib/systemd/system<br/>from packages"] --> M[Merged unit]
  F2["/run/systemd/system<br/>temporary"] --> M
  F3["/etc/systemd/system<br/>yours, wins"] --> M
  D["NAME.d/*.conf<br/>drop-ins"] --> M
  M -->|daemon-reload| G[Graph of units in memory]
  G --> J[Start and stop jobs]
  J --> C[Service in its own cgroup]
  C --> L[Output to the journal]
```

## In depth

### Unit types

| Type | Purpose |
| --- | --- |
| `.service` | A program |
| `.socket` | Listens on a socket and starts a service when a connection arrives |
| `.timer` | Starts a unit at a time |
| `.mount` | A mounted filesystem. `/etc/fstab` lines become these |
| `.target` | A named group of units, such as `multi-user.target` |
| `.slice` | A group for resource limits |

### A complete service

```ini
[Unit]
Description=Lab web server
Requires=lab-prepare.service
After=lab-prepare.service network.target

[Service]
DynamicUser=yes
WorkingDirectory=/srv/lab-web
ExecStart=/usr/bin/python3 -m http.server 8080
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
```

- `ExecStart` is not run by a shell. Pipes, `&&` and `>` do not work unless you start `/bin/sh -c`.
- `DynamicUser=yes` creates a temporary user while the service runs.
- `Restart=on-failure` restarts after a non-zero exit code, a signal such as SIGKILL, or a timeout. It does not restart after a clean exit.

### When does "started" mean ready?

| `Type=` | systemd treats the unit as started when |
| --- | --- |
| `simple` (default) | The process was created, even if the program file is missing |
| `exec` | The program was executed successfully |
| `notify` | The program says that it is ready |
| `oneshot` | The program has finished. Add `RemainAfterExit=yes` to keep the unit active |
| `forking` | The first process exits and leaves a child. For old daemons |

A unit ordered after a `simple` service can start before that service is ready to
answer. Use `notify` when the program supports it.

### Dependencies and order are separate

| Setting | Meaning |
| --- | --- |
| `Wants=B` | Start B too. If B fails, go on |
| `Requires=B` | Start B too. With `After=B`, do not start if B fails. Stopping B also stops this unit |
| `BindsTo=B` | Like `Requires`, and stop when B stops for any reason |
| `After=B` | Order only. It does not start B |

`Requires=` without `After=` starts both at the same moment, so the dependent
service can run before the other is ready. You usually want both lines.

`After=network.target` only means that network management has started. A service
that needs a working address at start uses `Wants=` and `After=` with
`network-online.target`.

### Start and enable

```console
$ systemctl is-enabled lab-web
enabled
$ ls -l /etc/systemd/system/multi-user.target.wants/lab-web.service
lrwxrwxrwx 1 root root 35 Dec 22 06:14 ... -> /etc/systemd/system/lab-web.service
```

`start` runs it now. `enable` creates this link, so that the target starts it at
boot. `enable --now` does both. `mask` links the unit to `/dev/null`, so that
nothing can start it.

### Changing units

Never edit files in `/usr/lib/systemd/system`, because an update replaces them.
Run `sudo systemctl edit NAME`, which creates a drop-in:

```ini
# /etc/systemd/system/lab-web.service.d/override.conf
[Service]
ExecStart=
ExecStart=/usr/bin/python3 -m http.server 9090
```

Settings that are lists, such as `ExecStart`, must be emptied first. Dependencies
such as `After=` and `Requires=` are an exception: an empty line in a drop-in
**cannot** remove them. For that, copy the whole unit with
`systemctl edit --full`.

After editing files by hand, run `sudo systemctl daemon-reload`, then restart the
service. `systemctl cat NAME` shows every file that applies, in order.

### Restarts and limits

`RestartSec` is the pause before each restart, 100 ms by default. If a unit starts
more than `StartLimitBurst` times (5) within `StartLimitIntervalSec` (10 s),
systemd stops trying and the unit stays failed. `systemctl reset-failed NAME`
clears the counter.

For a service that waits for something else, use a longer pause:

```ini
[Service]
Restart=on-failure
RestartSec=5s
```

Five starts then take more than 10 seconds, so the limit is never reached.

### Exit codes

`systemctl status` shows the reason. Low numbers come from the program. Numbers
from 200 come from systemd, before the program ran:

| Code | Meaning |
| --- | --- |
| `200/CHDIR` | `WorkingDirectory` is missing |
| `203/EXEC` | The program could not be executed: wrong path, no `x`, bad interpreter |
| `217/USER` | The user does not exist |
| `226/NAMESPACE` | Sandbox setup failed, often a missing path |

### Making a service safer

```ini
[Service]
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/lib/myapp
CapabilityBoundingSet=
```

`ProtectSystem=strict` makes almost the whole filesystem read-only for the
service. `systemd-analyze security NAME` scores a unit:

```console
$ systemd-analyze security lab-web | tail -1
→ Overall exposure level for lab-web.service: 8.2 EXPOSED :-(
```

Add settings one at a time and test after each.

### More systemctl commands

```bash
systemctl --failed                     # units that have failed
systemctl list-dependencies NAME       # what the unit pulls in, as a tree
sudo systemctl set-property NAME MemoryMax=256M
```

`set-property` changes a limit of a running service at once and writes a drop-in for you, so it is
still there after a restart. With `--runtime`, it lasts only until the next reboot.

**Socket activation.** Normally a program opens its port itself. With a `.socket` unit, systemd opens
the port and starts the service when the first connection arrives:

```ini
# hello.socket
[Socket]
ListenStream=80

[Install]
WantedBy=sockets.target
```

This gives you three things: rarely used services use no memory until somebody needs them, new
connections wait during a restart instead of failing, and the program can use a low port without
root. The program must support it, because it receives an open socket.

### Templates: one file, many services

You need the same service three times, with different names. Do not copy the file. Write a **template**. Its name ends
with `@`:

```ini
# /etc/systemd/system/say@.service
[Unit]
Description=Say hello to %i

[Service]
Type=oneshot
ExecStart=/usr/bin/echo hello from %i
```

```console
$ sudo systemctl daemon-reload
$ sudo systemctl start say@mia say@ben
$ journalctl -u 'say@*' -o cat
Starting say@mia.service - Say hello to mia...
hello from mia
...
hello from ben
```

What you write after `@` replaces `%i` in the file. You already use such a unit: `getty@tty1.service` is the login on
the first console. A typical use is `EnvironmentFile=/etc/app/%i.env`, with one file for each instance.

| Placeholder | Becomes |
| --- | --- |
| `%i` | The text after `@` |
| `%n` | The full name of the unit |
| `%H` | The host name |
| `%t` | `/run` |

Names that stand for a path are written differently: `systemd-escape --path /srv/my-data` prints `srv-my\x2ddata`.
You need this for `.mount` units, whose name must be the path.

### Path and socket units

A **path unit** starts a service when a file appears:

```ini
# /etc/systemd/system/import.path     (starts import.service)
[Path]
PathExistsGlob=/srv/inbox/*

[Install]
WantedBy=multi-user.target
```

The service must move or delete the file. If the file stays, systemd starts the service again and again, until it
stops with `start-limit-hit`.

A **socket unit** listens on a port **instead of** the program. The program starts with the first connection. Ubuntu
uses this for SSH (`ssh.socket`). So on Ubuntu, a changed `Port` in `sshd_config` needs `sudo systemctl daemon-reload` and
`sudo systemctl restart ssh.socket`.

### Units for one user, and one-time timers

You can have your own services without root. Put the file into `~/.config/systemd/user/` and add `--user` to each command:

```bash
systemctl --user daemon-reload
systemctl --user enable --now mine.service
journalctl --user -u mine
```

They stop when you log out. `sudo loginctl enable-linger NAME` lets them run without a login, also after a reboot.

"Run this once in 30 minutes" needs no file at all:

```console
$ sudo systemd-run --unit=lab-once --on-active=30min /usr/bin/touch /var/tmp/once
Running timer as unit: lab-once.timer
Will run service as unit: lab-once.service
```

This is useful before a risky change of a firewall: plan a command that removes the rules, and stop the timer when all is well.
Timers can be up to one minute late. If you need more precision, add `--timer-property=AccuracySec=1s`.

### Check a unit before you use it

```bash
systemd-analyze verify /etc/systemd/system/app.service
systemctl cat app.service            # the file and all drop-ins that apply
systemctl show app.service -p Restart -p User
```

`verify` finds typing errors, wrong paths and missing units. Without it, systemd only writes a warning such as `Unknown key`
to the log and ignores the line.

## Worked example

**Problem:** `lab-web` does not answer after a configuration change.

```console
$ systemctl status lab-web
     Active: active (running) since Tue 2026-12-22 06:15:31 UTC; 1s ago
   Main PID: 5197 (python3)
             └─5197 /usr/bin/python3 -m http.server 8O80
```

"Active" one second after a start proves little, so look closer. The process
list shows the real command line, and the port is `8O80` with a letter O. The unit
file does not contain that:

```console
$ systemctl cat lab-web | grep -A3 override
# /etc/systemd/system/lab-web.service.d/override.conf
...
EnvironmentFile=/etc/lab-web.env
ExecStart=/usr/bin/python3 -m http.server ${LAB_PORT}
```

`systemctl cat` led from the unit to the drop-in and then to the environment file.
Correct the value there and restart. No `daemon-reload` is needed, because
systemd reads the environment file at each start.

## Demo lab

Files are in
[`labs/linux/07-systemd`](https://github.com/prasaisushant/learn/tree/main/labs/linux/07-systemd).

1. `sudo ./setup.sh`, then `curl http://localhost:8080/`. Expected: `hello from lab-web`.
2. `systemctl status lab-web`. Find the main PID, the memory use and the cgroup.
3. Kill it: `sudo kill -9 $(systemctl show -p MainPID --value lab-web)`. Wait 3 seconds and run
   `systemctl show lab-web -p NRestarts,ActiveState`. Expected: `NRestarts=1`, `active`.
4. Run `sudo systemctl edit lab-web` and set port 9090 with a drop-in. Restart and test.
5. Stop the dependency: `sudo systemctl stop lab-prepare`. Expected: `lab-web` stops too, because of `Requires=`.
6. `./teardown.sh`.

## Exercises

**Recall**

1. What does `enable` change on disk?
2. What is the default `TimeoutStopSec`?
3. What does exit status `203/EXEC` mean?

**Apply**

4. Write a unit that runs `/usr/local/bin/worker` as user `worker` and always restarts it after 5 seconds.
5. List all failed units and all units that a service depends on.
6. Limit a service to 256 MB of memory without editing its main file.

**Troubleshoot**

7. A unit reports "Start request repeated too quickly". What do you do?
8. A command works in your shell but gives `203/EXEC` or "not found" in a unit. Why?
9. You changed a unit file, but the service still behaves the old way. What did you forget?

**Design**

10. An application needs a database on another host. Should the unit depend on it?
11. When is socket activation useful?
12. What would you put in a standard unit template for your team?

<details>
<summary>Solutions</summary>

1. It creates symbolic links in a `.wants` or `.requires` directory, as described in `[Install]`.
2. 90 seconds.
3. The program could not be executed.
4. `[Service]` with `User=worker`, `ExecStart=/usr/local/bin/worker`, `Restart=always`, `RestartSec=5`, plus `[Install]` with `WantedBy=multi-user.target`.
5. `systemctl --failed` and `systemctl list-dependencies NAME`
6. `sudo systemctl set-property NAME MemoryMax=256M`, or a drop-in with `MemoryMax=256M`.
7. Read the log to find the first failure and fix that. Then `systemctl reset-failed` and start.
8. No shell and a different environment: aliases, your `PATH` changes and shell syntax do not exist. Check the interpreter line and execute permission too.
9. `daemon-reload`, or the restart after it.
10. No. systemd cannot see other hosts. The program should retry the connection, and the unit should restart with a sensible pause.
11. To start rarely used services on demand, to keep the port open during a restart, or to bind a low port without root.
12. A dedicated user, `Restart=on-failure` with a pause, sandbox settings, memory and task limits, and documentation links.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "Since yesterday's change, `http://localhost:8080/`
doesn't answer. `systemctl start lab-web` doesn't help."

There are two faults. Fix the cause of each.

<details>
<summary>Solution</summary>

1. `systemctl status lab-web` shows `status=203/EXEC`, and the log says "Unable to locate executable '/usr/local/bin/python3'". `systemctl cat lab-web` shows a drop-in that changes `ExecStart`. Correct the path or remove the drop-in, then run `sudo systemctl daemon-reload`.
2. Now the status is `200/CHDIR`: changing to `/srv/lab-web` failed, because the directory does not exist. `lab-prepare.service` creates it, but the unit no longer has `Requires=lab-prepare.service`, and `After=` does not name it. Add both back and run `daemon-reload`. Creating the directory by hand would only hide the fault.
3. If the start limit was reached, run `sudo systemctl reset-failed lab-web`. Then start it and test with `curl`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A unit has `After=B`. Does this start B?
- Yes
+ No
! It only sets the order if both are started. `Wants=` or `Requires=` starts B.

? Type the directory for your own unit files.
= /etc/systemd/system
= /etc/systemd/system/
! Units from packages are in `/usr/lib/systemd/system`.

? A service has `Restart=on-failure` and exits with code 0. What happens?
- systemd restarts it
+ It stays stopped
! Zero is a clean exit.

? What does `systemctl mask NAME` do?
- Hides the unit from the list
- Stops it until the next boot
+ Makes it impossible to start the unit
! It links the unit to `/dev/null`.

? Type the command that shows the unit `nginx` with all its drop-ins.
= systemctl cat nginx
= systemctl cat nginx.service
! `systemctl show` prints the resulting properties instead.

? Why do you write an empty `ExecStart=` first in a drop-in?
+ It clears the value from the original unit
- It stops the service
- It is only a comment
! Values add up. Without the empty line, there would be two commands.

? Which service type waits until the program itself reports that it is ready?
- `simple`
- `exec`
+ `notify`
! The program sends `READY=1` to systemd.

? Can a drop-in remove an `After=` line of the original unit?
- Yes, with an empty `After=`
+ No
! Dependencies cannot be reset. Copy the whole unit to `/etc` and edit the copy.

? A service is stopped. What happens to its child processes by default?
- They keep running
+ They are stopped as well
! systemd signals the whole control group.

? You changed a file that is used with `EnvironmentFile=`. What is needed?
- `daemon-reload` only
+ A restart of the service
- A reboot
! systemd reads this file each time the service starts.
```

## Common mistakes

- **Using `Requires=` without `After=`.**
- **Trusting "active (running)" right after a start.** Test the service itself.
- **Starting programs with `nohup ... &` inside a unit.** Let systemd run the program in the foreground.
- **Putting secrets in `Environment=`.** Local users can read unit properties. Use `LoadCredential=`.

## In production

- **Containers:** the container runtime does this job, so images normally run one program and no systemd.
- **Kubernetes:** the `kubelet` and the container runtime are systemd services on each node. When a node is `NotReady`, start with `systemctl status kubelet` and `journalctl -u kubelet`.
- **Cloud:** first-boot scripts run from the `cloud-init` units. Order your service after `cloud-final.service` only if it needs their result, and check for ordering loops.

## Oral questions

1. *Explain `Wants`, `Requires` and `After`.* Strong answer: dependency and order are separate, what happens on failure, and an example.
2. *A service will not start. What do you do?* Strong answer: status, exit code, journal, `systemctl cat`, run the command as the same user, check sandbox and security module.
3. *How does systemd know which processes belong to a service?* Strong answer: cgroups, not PIDs or PID files.
4. *How do you change a vendor unit?* Strong answer: drop-in, empty list values, `daemon-reload`, never edit `/usr/lib`.
5. *How would you make a service survive a slow dependency?* Strong answer: retries in the program, `Restart` with a pause, start limits, and no false trust in ordering.

## Cheat sheet

| Task | Command |
| --- | --- |
| State and last log lines | `systemctl status NAME` |
| Log since boot | `journalctl -b -u NAME` |
| Full definition | `systemctl cat NAME` |
| One property | `systemctl show NAME -p Restart` |
| Edit safely | `sudo systemctl edit NAME` |
| Failed units | `systemctl --failed` |
| Check a file for errors | `systemd-analyze verify FILE` |
| Boot time by unit | `systemd-analyze blame` |

Defaults: `RestartSec` 100 ms, start limit 5 in 10 s, stop timeout 90 s.

## Primary sources

- [`systemd.unit(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html): dependencies, drop-ins, start limits
- [`systemd.service(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html), [`systemd.exec(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html): types, sandboxing, exit codes
- [`systemctl(1)`](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)
- [Network configuration synchronization points](https://systemd.io/NETWORK_ONLINE/)
