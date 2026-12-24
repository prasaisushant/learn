---
title: systemd services
description: How systemd starts, orders, restarts and limits services, and how to debug one that will not run.
sidebar:
  order: 7
---

*Tested on Ubuntu 26.04.1 LTS, systemd 259.*

```story
After the thunderstorm, everything comes back. Almost everything.
The website runs. The cash desk runs. The orders do not. You log in and type one line, and they are there again. "Will this happen at each thunderstorm?" asks Mira.
Tom had started the service, two years ago. It never stopped until today, so nobody noticed that he had forgotten one word.
```

```guess
? A service has been running for two years. Can you be sure that it comes back after a reboot?
- Yes, it has proved it
+ No. Running now and starting at boot are two different settings
- Yes, if there is no error in the log
! `start` means "now". `enable` means "at every boot". You can have one without the other. A server that has not been restarted for two years is not reliable. It is untested.
```

## The basics first

A restaurant needs somebody who comes first in the morning, switches on the ovens, lets the cooks in, and opens the door only when everything is ready. On Linux, this is **systemd**, process number 1.

```scene
title What happens when you say "start"
y person 0,0.6 "You" "systemctl"
s gear 36,0.6 "systemd" "the manager"
u file 36,1.8 "clock.service" "the instructions"
p run 80,0.6 "Program"
j book 80,1.8 "Journal" "the diary"
step You say: `systemctl start clock`. | y>s "start" blue | hi s
step systemd looks at the instructions from the **unit file**. It has them in its memory. Which program? As which user? What must run first? | u>s "how?" orange | hi u
step It starts the program. | s>p "start" green | hi p
step Everything that the program prints lands in the diary. | p>j "output" gray | hi j
step If the program falls over, the manager looks at the instructions again. Do they say `Restart=`? Then it goes on. | s>p "again" orange | hi s,p
```

Note one thing at once: systemd works with its **copy in memory**. If you change the file, tell the manager: `sudo systemctl daemon-reload`. Otherwise it goes on with the old text.

Four commands are enough for a long time:

| You want | You type |
| --- | --- |
| How is it? | `systemctl status NAME` |
| Start it now | `sudo systemctl start NAME` |
| Start it at every boot | `sudo systemctl enable NAME` |
| New settings, start again | `sudo systemctl restart NAME` |

```boxes
title start and enable are two different switches
row only start
seg today | runs | green
seg after a reboot | gone | red
row only enable
seg today | does not run yet | red
seg after a reboot | runs | green
row enable --now
seg today | runs | green
seg after a reboot | runs | green
```

:::tip[First visit?]
Write [your first service](#your-first-service-step-by-step). It takes ten minutes, and after that, half of this page explains itself. Then read [status, line by line](#every-line-of-systemctl-status).
:::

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

### What systemd does, in plain words

You know the manager of the restaurant already. This is what each job is called in systemd. In the evening, by the way, everything is closed in the opposite order: first the doors, then the cooks, and the ovens last.

| In the restaurant | In systemd |
| --- | --- |
| A job description on paper | A **unit file**, for example `ssh.service` |
| "Start the ovens before the cooks" | `After=` and `Requires=` |
| "This person works every day" | `systemctl enable` |
| "Come in now" | `systemctl start` |
| Calling a new cook | `Restart=on-failure` |
| The book | The [journal](/linux/08-logs/) |

It is the first process (PID 1). The kernel starts it, and it starts all others.

The things that it looks after are mostly **daemons**. A daemon is a program that runs in the background and waits for work, such as `sshd` or `cron`. It has no terminal: nobody types into it, and closing a window does not end it. A program that you start in your shell belongs to your terminal, and usually ends with it. Many daemons have a `d` at the end of the name. In systemd, the word for this is **service**. In `ps`, a daemon has a `?` in the column `TTY`.

**What was there before?** Until about 2015, most systems used **SysV init**. Each service had a shell script in `/etc/init.d`. They were started one after the other, and the process ID was written into a file. If a service died, nobody noticed. systemd starts many things at once, watches them, and starts them again.

Not everybody loves it. The critics say: it is very big and does too many different things. Its logs are not simple text files. And it exists only for Linux. It is good to know both sides. On nearly all servers that you meet, it is the standard.

**Old names in old guides:**

| Old | Today |
| --- | --- |
| **Upstart**, the init of Ubuntu until 14.10 | systemd |
| `update-rc.d NAME defaults` (Debian), `chkconfig NAME on` (Red Hat) | `systemctl enable NAME` |
| `chkconfig --list` | `systemctl list-unit-files` |
| `inetd`, `xinetd`: start a service when a guest comes | `.socket` units |

### Your first service, step by step

Here is a program that never ends. It writes the time every five seconds:

```bash
sudo tee /usr/local/bin/clock.sh > /dev/null <<'EOT'
#!/bin/bash
while true; do
  echo "It is $(date +%T)"
  sleep 5
done
EOT
```

If you start it in a terminal, it ends when you log out. So we give it to systemd. This is the smallest useful unit file:

```bash
sudo tee /etc/systemd/system/clock.service > /dev/null <<'EOT'
[Unit]
Description=Write the time every 5 seconds

[Service]
ExecStart=/usr/local/bin/clock.sh

[Install]
WantedBy=multi-user.target
EOT
sudo systemctl daemon-reload
sudo systemctl start clock
```

| Line | Meaning |
| --- | --- |
| `[Unit]` | About the unit itself: a description, and what it needs. All types of units have this part |
| `Description=` | The text for people. You see it in `status` and in the log |
| `[Service]` | How to run the program. Only `.service` files have this part |
| `ExecStart=` | The command. Use the full path. There is no shell, so `>`, `\|`, `&&`, `*`, `~` and `$(...)` do not work here. Only variables from `Environment=` and `EnvironmentFile=` are filled in, by systemd itself: `${NAME}`. Write `%%` for a real `%`, and `$$` for a real `$` |
| `[Install]` | What `enable` should do. `start` does not read it |
| `WantedBy=multi-user.target` | "Start me when the machine starts normally" |

**Targets** are names for groups of units, like stations on the way up. The common ones, in the order of the start:

| Target | Reached when |
| --- | --- |
| `sysinit.target` | Disks are mounted, devices are there, the journal runs |
| `sockets.target`, `timers.target` | All sockets listen, all timers run |
| `basic.target` | The base is ready. Normal services start now |
| `network-online.target` | The network has an address. Only reached if a unit asks for it |
| `multi-user.target` | A normal server is ready |
| `graphical.target` | The same, plus a desktop |

[Boot](/linux/10-boot/) shows how to change the target.

`daemon-reload` tells systemd to read the files again. The name `clock` is short for `clock.service`.

`start` printed nothing. Did it work? **`start` without an error does not prove it.** Look:

```console
$ systemctl status clock
× clock.service - Write the time every 5 seconds
     Loaded: loaded (/etc/systemd/system/clock.service; disabled; preset: enabled)
     Active: failed (Result: exit-code) since Wed 2026-12-23 02:41:52 UTC; 1s ago
   Duration: 229ms
 Invocation: d89eea0cd83346f5aecd8226b107bd44
    Process: 7074 ExecStart=/usr/local/bin/clock.sh (code=exited, status=203/EXEC)
   Main PID: 7074 (code=exited, status=203/EXEC)
   Mem peak: 2M
        CPU: 205ms

Dec 23 02:41:52 lab systemd[1]: Started clock.service - Write the time every 5 seconds.
Dec 23 02:41:52 lab (clock.sh)[7074]: clock.service: Unable to locate executable '/usr/local/bin/clock.sh': Permission denied
Dec 23 02:41:52 lab (clock.sh)[7074]: clock.service: Failed at step EXEC spawning /usr/local/bin/clock.sh: Permission denied
Dec 23 02:41:52 lab systemd[1]: clock.service: Main process exited, code=exited, status=203/EXEC
Dec 23 02:41:52 lab systemd[1]: clock.service: Failed with result 'exit-code'.
```

It failed: `Permission denied`. We forgot to make the script executable. Repair it and start again:

```console
$ sudo chmod +x /usr/local/bin/clock.sh
$ sudo systemctl start clock
$ systemctl status clock
● clock.service - Write the time every 5 seconds
     Loaded: loaded (/etc/systemd/system/clock.service; disabled; preset: enabled)
     Active: active (running) since Wed 2026-12-23 02:41:55 UTC; 6s ago
 Invocation: 07c4b6fbefcc4a6eadd0a1b2c418072f
   Main PID: 7084 (clock.sh)
      Tasks: 2 (limit: 2604)
     Memory: 1.7M (peak: 2.3M)
        CPU: 841ms
     CGroup: /system.slice/clock.service
             ├─7084 /bin/bash /usr/local/bin/clock.sh
             └─7089 sleep 5

Dec 23 02:41:55 lab systemd[1]: Started clock.service - Write the time every 5 seconds.
Dec 23 02:41:55 lab clock.sh[7084]: It is 02:41:55
Dec 23 02:42:01 lab clock.sh[7084]: It is 02:42:01
```

What the program prints goes to the journal. You need no log file and no `nohup`.

### Every line of `systemctl status`

This is the output that you will read most often. Here is a longer example, from `ssh`:

```console
$ systemctl status ssh
● ssh.service - OpenBSD Secure Shell server
     Loaded: loaded (/usr/lib/systemd/system/ssh.service; disabled; preset: enabled)
     Active: active (running) since Wed 2026-12-23 02:02:20 UTC; 5min ago
 Invocation: aef3544bc9f445d2a8aa770d8fe83da8
TriggeredBy: ● ssh.socket
       Docs: man:sshd(8)
             man:sshd_config(5)
    Process: 1152 ExecStartPre=/usr/sbin/sshd -t (code=exited, status=0/SUCCESS)
   Main PID: 1207 (sshd)
      Tasks: 1 (limit: 2604)
     Memory: 9.6M (peak: 13.1M)
        CPU: 7.729s
     CGroup: /system.slice/ssh.service
             └─1207 "sshd: /usr/sbin/sshd -D [listener] 0 of 10-100 startups"
```

The text after the program in the last line was written by `sshd` itself: `0 of 10-100 startups` means that nobody is in the middle of a login now. From 10 such unfinished logins on, it refuses some, and from 100 on all.

| Line | Meaning |
| --- | --- |
| The sign at the start | `●` green: active. `○` inactive. `×` red: failed. `↻` starting or reloading |
| `Loaded:` first word | `loaded`: the file was read. `not-found`: no such file. `bad-setting`: an error in the file. `masked`: blocked |
| `Loaded:` path | **Which file** counts. `/etc/...` is yours, `/usr/lib/...` comes from the package |
| `disabled` or `enabled` | Does it start at boot by itself? Here `disabled`, because `ssh.socket` starts it |
| `preset: enabled` | What the distribution recommends. It is only information |
| `Drop-In:` | Files that change the unit, if there are any |
| `Active:` | The state now, and since when. See the next table. **A very short time after a problem means that it restarted** |
| `Duration:` | How long it ran the last time. Only for a unit that has stopped |
| `Invocation:` | A number for this one run. `journalctl _SYSTEMD_INVOCATION_ID=...` shows only the log of this run |
| `TriggeredBy:` | Another unit starts this one: a socket, a timer or a path |
| `Docs:` | Where the manual is |
| `Process:` | Helper commands that have ended, such as `ExecStartPre=`, with their result |
| `Main PID:` | The process that systemd watches. If it ends, the service has ended |
| `Tasks: 1 (limit: 2604)` | Number of processes and threads, and the most that are allowed |
| `Memory: 9.6M (peak: 13.1M)` | Memory of the whole service now, and the highest value. With a limit, `max:` and `available:` are here too |
| `CPU:` | Computing time since the start, not a percentage |
| `CGroup:` | The group in the kernel, and **all** processes in it. See [Control groups](/linux/15-cgroups/) |
| The lines below | The last 10 lines of the log. `-n 50` shows more, `-l` does not cut long lines |

**The states after `Active:`**

| State | Meaning |
| --- | --- |
| `active (running)` | A process runs |
| `active (exited)` | It did its work and ended well. Normal for `oneshot` units with `RemainAfterExit=yes`, such as firewall rules |
| `active (listening)` | A socket waits for the first connection |
| `active (waiting)` | A timer or path waits |
| `inactive (dead)` | Not running, and this is no error |
| `activating (start-pre)`, `(start)` | It is starting now |
| `activating (auto-restart)` | It ended, and systemd waits for `RestartSec` before the next attempt. **If you see this, it crashes again and again** |
| `deactivating (stop-sigterm)` | It got SIGTERM and has not ended yet |
| `failed` | It ended with an error |

**The word after `Result:`**

| Result | What happened | Look at |
| --- | --- | --- |
| `exit-code` | The program ended with a number that is not 0 | Its last log lines |
| `signal` | A signal killed it | `code=killed, signal=KILL`: who sent it? |
| `core-dump` | It crashed | `coredumpctl info` |
| `oom-kill` | It used too much memory | [Memory](/linux/23-memory/) |
| `timeout` | It did not start or stop in time | `TimeoutStartSec=`, `Type=` |
| `start-limit-hit` | Too many restarts in a short time | The **first** error in the log, not the last one |
| `resources` | systemd could not even prepare it, for example a missing `EnvironmentFile` | The log |

**PostgreSQL says `active (exited)`.** On Debian and Ubuntu, `postgresql.service` is only an umbrella for all databases. It starts `/bin/true` and is done. The real one is called, for example, `postgresql@16-main.service`. `pg_lsclusters` lists them, and `pg_isready` asks whether the database answers.

### Lists: what runs, what is installed

```console
$ systemctl list-units --type=service
  UNIT                      LOAD   ACTIVE SUB     DESCRIPTION
  apparmor.service          loaded active exited  Load AppArmor profiles
  auditd.service            loaded active running Security Audit Logging Service
  chrony.service            loaded active running chrony, an NTP client/server
```

`LOAD` says whether the file was read, `ACTIVE` is the state in one word, and `SUB` is the detail, the same as in the brackets of `status`.
This list has only units that systemd has in memory. `--all` adds the inactive ones.

```console
$ systemctl list-unit-files --type=service
UNIT FILE                          STATE           PRESET
apparmor.service                   enabled         enabled
apport-autoreport.service          static          -
```

This list has the **files**, also of units that never ran. `STATE` answers "does it start at boot?":

| State | Meaning |
| --- | --- |
| `enabled` | Yes |
| `disabled` | No, but you can start it |
| `static` | It has no `[Install]` part. Another unit starts it. You cannot enable it |
| `masked` | Nobody can start it |
| `generated` | A program wrote it at boot, for example from `/etc/fstab` |
| `alias` | A second name for another unit |
| `indirect` | `enable` works on another unit instead, for example a socket |

`systemctl --failed` shows only what failed. It should print `0 loaded units listed`. This is a good first command on any
machine with a problem.

**Is the whole system fine?** One word is the answer:

```console
$ systemctl is-system-running
running
```

| Word | Meaning |
| --- | --- |
| `running` | All fine |
| `starting` | The boot is not finished yet |
| `degraded` | The boot is finished, but at least one unit has failed. `systemctl --failed` lists them |


### Unit types

```cards
gear | .service | A program that runs
clock | .timer | An alarm clock for a service
internet | .socket | A door. Whoever knocks starts the service
disk | .mount | A disk that gets a place in the tree
list | .target | A group with a name, such as "everything for normal work"
eye | .path | Watches a file and reacts
```

The end of the name says what kind of unit it is:

| Type | Purpose |
| --- | --- |
| `.service` | A program |
| `.socket` | Listens on a socket and starts a service when a connection arrives |
| `.timer` | Starts a unit at a time |
| `.path` | Starts a unit when a file appears or changes |
| `.mount` | A mounted filesystem. `/etc/fstab` lines become these |
| `.device` | A device that the kernel found |
| `.target` | A named group of units, such as `multi-user.target` |
| `.slice` | A group for resource limits |
| `.scope` | Processes that systemd did not start itself, such as your login session |

**A mount as a unit.** `/etc/fstab` is enough for most cases. systemd makes units out of it. But you can also write such a unit yourself, for example to give it dependencies:

```ini
# /etc/systemd/system/srv-web.mount
[Unit]
Description=Web data

[Mount]
What=/dev/disk/by-uuid/57a381aa-c720-445b-af59-1ac2b6efcc8b
Where=/srv/web
Type=ext4
Options=noatime

[Install]
WantedBy=multi-user.target
```

**The name of the file must be the path**, with `-` in the place of `/`: `/srv/web` becomes `srv-web.mount`. If the path itself has a hyphen, ask systemd:

```console
$ systemd-escape -p --suffix=mount /srv/my-data
srv-my\x2ddata.mount
```

`-p` means that it is a path. Then `sudo systemctl daemon-reload` and `sudo systemctl enable --now srv-web.mount`.

A name with a backslash needs quotes in the shell: `sudo systemctl enable --now 'srv-my\x2ddata.mount'`. Without them, the shell removes the backslash, and systemd looks for another name.

**Mount only when somebody comes.** Write a second file with the same name and the ending `.automount`, and enable **this one** instead. First switch off the mount from above with `sudo systemctl disable --now srv-web.mount`, because systemd does not start an automount where something is already mounted (`already a mount point, refusing start`). The file:

```ini
# /etc/systemd/system/srv-web.automount
[Automount]
Where=/srv/web
TimeoutIdleSec=10min

[Install]
WantedBy=multi-user.target
```

We tried it. Before the first `ls /srv/web`, nothing was mounted. After it, `findmnt` showed two lines: `autofs`, the guard who waits at the door, and `ext4`, the real filesystem.

**A printer.** Printing is done by the service **CUPS** (`cups.service`). On a server, install it first: `sudo apt install cups cups-bsd` (`cups-bsd` brings the commands `lpr`, `lpq` and `lprm`). Its web page is `http://localhost:631`, the settings are in `/etc/cups/`, and the logs in `/var/log/cups/`.

| Task | Command |
| --- | --- |
| Add a printer that needs no driver | `sudo lpadmin -p office -E -v ipp://10.0.5.20/ipp/print -m everywhere` |
| Which printers are there, what is waiting? | `lpstat -t` |
| Print two copies | `lpr -P office -# 2 FILE`, or `lp -d office -n 2 FILE` |
| The queue with the job numbers | `lpq -P office`, or `lpq -a` for all |
| Delete one job, or all of yours | `lprm 42`, or `lprm -` (also `cancel 42`) |
| The normal printer | `lpoptions -d office` |
| Stop and start a printer | `sudo cupsdisable office`, `sudo cupsenable office` |

In `lpadmin`, `-p` is the name that you choose, `-E` switches the printer on, `-v` is the address, and `-m everywhere` means "a modern printer that describes itself". After a paper jam, a printer often stays *disabled*. Then `cupsenable` helps.

### A complete service

Now a unit as you would write it at work:

```ini
[Unit]
Description=Lab web server
Requires=lab-prepare.service
After=lab-prepare.service network.target

[Service]
DynamicUser=yes
WorkingDirectory=/srv/lab-web
EnvironmentFile=-/etc/default/lab-web
ExecStartPre=/usr/bin/test -r /srv/lab-web/index.html
ExecStart=/usr/bin/python3 -m http.server 8080
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
```

The settings that you need most, by question:

| Question | Setting | Explanation |
| --- | --- | --- |
| Who runs it? | `User=app`, `Group=app` | Without this, it is **root** |
| | `DynamicUser=yes` | systemd invents a user while it runs. Good for programs that own no files |
| | `User=nobody` | Do not use this. All such services share one user. systemd warns: `this is not safe!` |
| Where? | `WorkingDirectory=/srv/app` | The current directory. Without it, it is `/` |
| With which variables? | `Environment=MODE=prod` | One variable |
| | `EnvironmentFile=/etc/app.env` | Lines of `NAME=value`. A `-` before the path means "no error if it is missing" |
| What before and after? | `ExecStartPre=` | Runs first. If it fails, the service does not start. Good for a check of the configuration |
| | `ExecStartPost=`, `ExecStopPost=` | After the start, and after the end, also after a crash |
| How to reload? | `ExecReload=/bin/kill -HUP $MAINPID` | This is what `systemctl reload` does |
| Which directories? | `StateDirectory=app` | Creates `/var/lib/app` with the correct owner |
| | `RuntimeDirectory=app` | Creates `/run/app`, and deletes it when the service stops |
| | `LogsDirectory=`, `CacheDirectory=` | The same in `/var/log` and `/var/cache` |
| If it ends? | `Restart=`, `RestartSec=` | See below |
| How long to wait? | `TimeoutStartSec=`, `TimeoutStopSec=` | 90 seconds by default. After the stop time, it gets SIGKILL. With `Type=oneshot`, there is **no** limit for the start |
| How much may it use? | `MemoryMax=500M`, `CPUQuota=50%`, `TasksMax=100` | See [Control groups](/linux/15-cgroups/) |

**The environment is almost empty.** Your service does not read your `.bashrc`. `PATH` is short, and variables from your
terminal are not there. "It works when I start it by hand" has nearly always one of these reasons: another user, another
directory, another environment, or a sandbox setting. Do not put passwords into `Environment=`, because every user can read
them with `systemctl show`. Use a file with mode `600`, or `LoadCredential=`.

**A secret with `LoadCredential=`.** systemd reads the file as root and gives the service a private copy. The service itself needs no right to read the original:

```ini
[Service]
User=app
LoadCredential=dbpass:/etc/app/dbpass
ExecStart=/usr/local/bin/app
```

The program finds the copy in the directory `$CREDENTIALS_DIRECTORY`. We tried it with a file that only root may read:

`systemd-run` starts one command as a service, without a unit file. Each `-p` sets one line of the unit. `--wait --pipe` shows the output here in the terminal, and `-q` leaves out the remarks:

```console
$ sudo systemd-run --wait --pipe -q -p DynamicUser=yes -p LoadCredential=dbpass:/etc/lab-dbpass \
    bash -c 'cat $CREDENTIALS_DIRECTORY/dbpass; cat /etc/lab-dbpass'
s3cret
cat: /etc/lab-dbpass: Permission denied
```

The copy could be read, and the original not. The copy disappears when the service stops.

**Do you need a shell?** Write it down: `ExecStart=/bin/bash -c 'a | b'`. Better, put the lines into a script.

**`EnvironmentFile=` is no shell script.** systemd reads the file by itself. `DIR=$HOME/data` stays exactly this text, and `$(date)` too. Write complete values.

**A minus sign in front of the command.** `ExecStartPre=-/usr/bin/rm /run/shop.lock` means: if this command fails, go on anyway. Without the minus, the service would not start. It works for `ExecStart=` and `ExecStop=` too.

**A reload that lies.** `ExecReload=/bin/kill -HUP $MAINPID` only sends a signal and is done. `systemctl reload` then says "success", even if the program finds a mistake in its configuration a moment later. Put a check in front. If it fails, the signal is not sent:

```ini
ExecReload=/usr/sbin/nginx -t
ExecReload=/bin/kill -HUP $MAINPID
```

The other way is `Type=notify-reload`. There, the program itself reports when it is ready.

**Values with spaces.** `Environment=` can hold several values in one line, separated by spaces. If one value contains a space, put quotes around the **whole** thing:

```ini
Environment="JAVA_OPTS=-Xms512m -Xmx2g" MODE=prod
```

In `ExecStart=`, there are two ways to use it, and they differ. We tried both with a variable `O` that holds `-a -b`:

| Written | The program gets |
| --- | --- |
| `$O` | Two arguments: `-a` and `-b` |
| `${O}` | One argument: `-a -b` |

If a variable is in `Environment=` **and** in the file of `EnvironmentFile=`, the file wins.

**One more group.** `SupplementaryGroups=adm` gives the service an extra group, for example to read logs. Its user stays the same.

**One command as root.** The service runs as `User=shop`, but before the start, something must be done with the rights of root. A plus sign does it, for this line only:

```ini
ExecStartPre=+/usr/bin/chown shop /run/shop
```

**Several commands.** Only `Type=oneshot` may have several `ExecStart=` lines. They run one after the other. If one fails, the rest is skipped, and the unit is `failed`. With a `-` in front, a failure does not count.

**No comments at the end of a line.** `Restart=always   # keep it alive` looks good, but the whole text becomes the value. systemd writes `Failed to parse ... ignoring` into the log, and there is no restart. A comment needs a line of its own, with `#` at the beginning.

### Restart: which ends count?

| `Restart=` | Exit code 0 | Exit code not 0 | Killed by a signal, timeout |
| --- | --- | --- | --- |
| `no` (default) | no | no | no |
| `on-failure` | no | yes | yes |
| `always` | yes | yes | yes |

Rare values are `on-success` (only after a clean end), `on-abnormal` (signals and timeouts, but not exit codes), `on-abort` (only a crash) and `on-watchdog`. Two settings change what counts: `SuccessExitStatus=143` says that 143 is also a clean end, which many Java programs need after a normal stop. `RestartPreventExitStatus=2` says "after code 2, do not try again", for example for a wrong configuration.

There are two exceptions. `systemctl stop` is a decision of a person, so systemd does not restart after it. And SIGTERM, SIGINT, SIGHUP and SIGPIPE
count as a clean end. So after a plain `kill PID`, `on-failure` does nothing.

Test it. We killed our clock two times, before and after adding `Restart=always` and `RestartSec=2`:

```console
$ sudo systemctl kill -s KILL clock; sleep 1; systemctl show clock -p Result -p NRestarts
Result=signal
NRestarts=0
```

```console
$ sudo systemctl kill -s KILL clock; sleep 1; systemctl show clock -p NRestarts -p ActiveState
ActiveState=activating
NRestarts=0
$ sleep 6; systemctl show clock -p NRestarts -p ActiveState
ActiveState=active
NRestarts=1
```

One second after the kill, the unit is still in its pause of 2 seconds (`RestartSec=2`), and this state is called `activating`. A few seconds later, it is `active` again. If you see `activating` **each time** you look, the service crashes again and again.

`NRestarts` is the number of automatic restarts. A service that looks healthy but has `NRestarts=348` is not healthy. Put this
value into your monitoring.

### When does "started" mean ready?

```scene
title The cook is in the kitchen. Can the guests order?
s gear 0,0.7 "systemd"
d db 50,0.7 "Database" "needs 8 s"
w server 100,0.7 "Web shop"
step systemd starts the database. The process exists at once. | s>d "start" blue | hi d
step With `Type=simple`, this is already "started" for systemd. So it starts the shop, too. | s>d>w "go!" orange | hi w
step The shop asks the database. It is still reading its files. **Error.** | w>d "hello?" red | hi d
step With `Type=notify`, the database reports by itself: "I am ready." Only then does the shop start. | d>s "READY=1" green ; s>d>w "now" green | hi s
```

The cook has arrived in the kitchen. Can the guests order already? Not yet: the cook must put on the apron and heat the pan first. In the same
way, a database process exists long before it can answer. `Type=` tells systemd which moment counts:

| `Type=` | systemd treats the unit as started when | Use it for |
| --- | --- | --- |
| `simple` (default) | The process was created, even if the program file is missing | Only small things |
| `exec` | The program file was executed successfully | Normal programs. Better than `simple`, because `start` then reports a wrong path |
| `notify` | The program itself says "I am ready" | PostgreSQL, sshd, Docker: programs that can do it |
| `oneshot` | The program has finished | Scripts that do one thing. Add `RemainAfterExit=yes` to keep the unit active |
| `forking` | The first process exits and leaves a child | Old programs that go to the background |

This explains our first test: `Type=simple` was the default, so `systemctl start clock` printed no error although the file could not run.

**How does a program say "I am ready"?** It sends the text `READY=1` to systemd. In a script, `systemd-notify` does it:

```bash
#!/usr/bin/env bash
# /usr/local/bin/lab-notify
echo "loading"; sleep 3
systemd-notify --ready --status="serving"
while true; do
  systemd-notify WATCHDOG=1       # "I am still alive"
  sleep 5
done
```

```ini
[Service]
Type=notify
NotifyAccess=all
WatchdogSec=20
ExecStart=/usr/local/bin/lab-notify
```

`systemctl start` now waits until the script has loaded, and only then returns. `systemctl status` shows the text: `Status: "serving"`. `NotifyAccess=all` allows the message also from a child process, here the tool `systemd-notify`.

**The watchdog** finds a program that still runs but hangs. With `WatchdogSec=20`, the program must send `WATCHDOG=1` at least every 20 seconds. We froze the script to test it:

```console
$ journalctl -u lab-notify -o cat
...
lab-notify.service: Watchdog timeout (limit 20s)!
lab-notify.service: Killing process 11057 (bash) with signal SIGABRT.
...
lab-notify.service: Failed with result 'watchdog'.
```

systemd ended it with `SIGABRT`. Together with `Restart=on-failure`, the service comes back by itself.

A unit ordered after a `simple` service can start before that service is ready to
answer. Use `notify` when the program supports it.

A common mistake is `Type=forking` for a program that stays in the foreground. systemd waits 90 seconds for it to go to the background, and
then kills it with `Result: timeout`. The other direction is as bad: a program that goes to the background with `Type=simple` looks as
if it had ended at once.

**Two rules for the types.**

- `Type=oneshot` does not accept `Restart=always` and `Restart=on-success`: a job that ends well should not start again at once. `on-failure` is allowed. For a job that repeats, use a [timer](/linux/08-logs/#systemd-timers).
- `Type=forking` should have `PIDFile=` with the right path. Such a program starts a child and leaves. Without the file, systemd can only guess which process is the main one. With a wrong path, it watches the wrong one or none.

**A job that hangs forever.** For `Type=oneshot`, there is no time limit at the start (`TimeoutStartSec=infinity`). If such a job hangs, it stays `activating`, and its timer never starts it again. Nobody gets an error. So set a limit yourself, for example `TimeoutStartSec=1h`. (`RuntimeMaxSec=` does not work for this type.)

**A program that goes to the background by itself, with `Type=simple`.** Its first process ends, and systemd thinks that the service has ended. Then it also kills all processes that remain in the group, so your daemon is dead. Switch the background mode off in the program (often `--foreground` or `daemon off`), or use `Type=forking`.

### Dependencies and order are separate

```guess
? In the unit of the shop stands `Requires=database.service`. Does the database start first?
- Yes, that is what "requires" means
+ Not necessarily. Both may start at the same time
- Only if both belong to the same user
! `Requires=` only says: "I want it, too." The order is another question, and it needs another line: `After=database.service`. Nearly everybody falls into this hole once, and it works on most days. That is what makes it so nasty.
```

```boxes
title Two questions, two settings
row Do I need it?
seg Wants= | nice to have | green
seg Requires= | not without it | orange
row Who goes first?
seg After= | I go behind it | blue
seg Before= | I go ahead of it | blue
```

This is the point that most people get wrong. There are two different questions:

1. **Do I need it at all?** That is `Wants=` or `Requires=`.
2. **Who goes first?** That is `After=` or `Before=`.

An example from a kitchen: "for this dish I need rice" does not say whether you cook the rice first. And "wash your hands before cooking" does
not say that you must cook.

| Setting | Meaning |
| --- | --- |
| `Wants=B` | Start B too. If B fails, go on |
| `Requires=B` | Start B too. With `After=B`, do not start if B fails. Stopping B also stops this unit |
| `BindsTo=B` | Like `Requires`, and stop when B stops for any reason |
| `PartOf=B` | A stop or restart of B also stops or restarts this unit. Starting B does not start it |
| `After=B` | Order only. It does not start B |
| `Conflicts=B` | Both cannot run. Starting one stops the other |

| What you write | What happens |
| --- | --- |
| Only `Requires=B` | Both start **at the same moment**. Your service may ask B before it is ready |
| Only `After=B` | If somebody else starts B, you wait for it. If nobody does, you start without it |
| `Requires=B` and `After=B` | B starts, then yours. This is what you normally want |

**`network.target` does not mean "the network works".** It only means that network management has started. A service
that needs a working address at start uses both `Wants=` and `After=` with
`network-online.target`. Better still, the program itself should try again, because the network can also fail later.

To see what is in memory:

```console
$ systemctl list-dependencies cron
cron.service
● ├─system.slice
● └─sysinit.target
●   ├─apparmor.service
●   ├─blk-availability.service
```

Read it from the outside to the inside: `cron` needs `sysinit.target`, and that needs `apparmor.service`. The sign has the same meaning as in `status`.
With `--reverse`, you see the opposite: **who needs me?** This is the question before you stop something.

```console
$ systemctl list-dependencies --reverse ssh.socket
ssh.socket
● ├─ssh.service
● └─sockets.target
●   └─basic.target
○     ├─initrd.target
●     └─multi-user.target
●       └─graphical.target
```

You can also see many lines that you did not write: `systemctl show ssh -p After`. systemd adds the usual ones for you, for example "after
`basic.target`" and "stop before `shutdown.target`". These are the **default dependencies**.

If A is after B, B after C, and C after A, there is no possible order. systemd then leaves one unit out and writes
`Found ordering cycle` to the log. So one service is missing after some boots and nobody knows why. Search the journal for this text.

**What happens if the other one stops?** Service A needs B. There are two cases:

| In the unit of A | Somebody stops or restarts B | B crashes by itself |
| --- | --- | --- |
| `Requires=B` | A stops or restarts too | A goes on. But if `Restart=` starts B again, A is restarted too |
| `PartOf=B` | A stops or restarts too | A goes on. But if `Restart=` starts B again, A is restarted too |
| `BindsTo=B` with `After=B` | A stops or restarts too | **A stops too** |
| `Wants=B` | A goes on | A goes on |

**Start only if ...** `ConditionPathExists=/etc/shop.conf` checks something before the start. If it is not true, the start is **skipped quietly**, and the unit is `inactive`. `AssertPathExists=` checks the same, but then the start **fails** with an error. If a service "does not start and there is no error", look for a line with `Condition`.

**A service that waits for itself.** `prepare.service` has `After=`-relations, so that `app` comes after it. Its script calls `systemctl restart app`. This command waits until `app` runs, and `app` waits until `prepare` has finished. Nothing goes on. Remove the call, or write `systemctl --no-block restart app`.

### Start, enable, mask

| Command | Now | At the next boot |
| --- | --- | --- |
| `start` | Runs | No change |
| `enable` | No change | Runs |
| `enable --now` | Runs | Runs |
| `stop` | Stops | No change |
| `disable` | No change | Does not run |
| `disable --now` | Stops | Does not run |
| `restart` | Stops, then starts. Open connections break | No change |
| `reload` | Reads its configuration again and keeps running, if it can | No change |
| `try-restart` | Restarts only if it runs | No change |
| `mask --now` | Stops, and nobody can start it | Does not run |

**"It worked until the reboot"** means that somebody used `start` and forgot `enable`.

`enable` is no secret switch. It creates one link:

```console
$ sudo systemctl enable clock
Created symlink '/etc/systemd/system/multi-user.target.wants/clock.service' → '/etc/systemd/system/clock.service'.
```

1. At boot, systemd wants to reach `multi-user.target`.
2. It looks into the directory `multi-user.target.wants`, and finds our link.
3. So it starts `clock.service`. The name of the directory comes from `WantedBy=` in the file.

`mask` links the unit name to `/dev/null`. Then not even another unit can start it. Use it when `disable` is not enough, because something
starts the service again and again. It does not work for a file that you wrote in `/etc/systemd/system`, because the link would need the same place:

```console
$ sudo systemctl mask clock
Failed to mask unit: File '/etc/systemd/system/clock.service' already exists
```

`systemctl is-active NAME` and `is-enabled NAME` print one word and set the exit code. They are made for scripts.

**Undo a mask.** `sudo systemctl unmask NAME` removes the link to `/dev/null`:

```console
$ sudo systemctl mask uuidd.service
Created symlink '/etc/systemd/system/uuidd.service' → '/dev/null'.
Masking 'uuidd.service', but its triggering units are still active:
uuidd.socket
$ sudo systemctl unmask uuidd.service
Removed '/etc/systemd/system/uuidd.service'.
```

(The two lines in the middle are a hint: a socket that would start this service is still active.) After the `unmask`, the service is allowed again, but it does not run yet. Start it, and enable it if you want it at every boot.

**Old guides say `service nginx restart`.** Before systemd, each service had a script in `/etc/init.d`. This command still works, but today you write `systemctl restart nginx`.

**Why do `ssh` and `sshd` both work on Ubuntu?** On Ubuntu 26.04, the package contains a link: `/usr/lib/systemd/system/sshd.service` points to `ssh.service`. On older versions, only the line `Alias=sshd.service` in the part `[Install]` does this. There, `enable` makes the link, so without `enable`, the name `sshd` is unknown. On Red Hat, `sshd.service` is the real name.

**Is it active? For scripts:** `systemctl is-active NAME` ends with 0 if yes, and with 3 if it is stopped or has failed. For a name that does not exist, we got 4.

**`start` on a service that already runs** does nothing, prints nothing, and ends with 0. So after a change of its configuration, you need `reload` or `restart`.

**A unit file in `/opt`.** `systemctl enable /opt/app/app.service` makes only a link to it. If `/opt` is a filesystem of its own, it is not there yet when systemd reads its units at the boot, and the service does not start. Copy the file to `/etc/systemd/system`.

**A signal only for the main process:** `sudo systemctl kill --kill-whom=main -s HUP NAME`. Without `--kill-whom`, all processes of the service get it.

### Changing units: the three directories

```scene
title Three notes, one above the other. The upper one wins
e file 50,0 "/etc" "you" 
r file 50,1.2 "/run" "until the reboot"
u file 50,2.4 "/usr/lib" "the package"
note 72,0.05 "this one wins" green
note 72,2.45 "never edit this" red
u -- r
r -- e
```

| Directory | Who writes there | Priority |
| --- | --- | --- |
| `/usr/lib/systemd/system` | Packages | Lowest |
| `/run/systemd/system` | Programs while the system runs. Gone after a reboot | Middle |
| `/etc/systemd/system` | You | Highest |

If the same name is in two of them, only the file with the higher priority counts.

Never edit files in `/usr/lib/systemd/system`, because an update replaces them. A full copy in `/etc` works, but then you do not get
improvements from later updates. The best way is a **drop-in**: a small file with only your changes. Run
`sudo systemctl edit NAME`. It opens an editor and creates this file:

```ini
# /etc/systemd/system/lab-web.service.d/override.conf
[Service]
ExecStart=
ExecStart=/usr/bin/python3 -m http.server 9090
```

**Why is there an empty `ExecStart=`?** Some settings are lists. A second line **adds** to the list and does not replace it. An empty value deletes the list
first. Without it, you get `Service has more than one ExecStart= setting, which is only allowed for Type=oneshot services. Refusing.`
Settings with one value, such as `User=` or `RestartSec=`, do not need this. The last line wins.

Dependencies such as `After=` and `Requires=` are an exception: an empty line in a drop-in
**cannot** remove them. For that, copy the whole unit with
`systemctl edit --full`.

```bash
systemctl cat NAME               # all files that apply, in order
systemctl show NAME -p User      # the value that counts in the end
sudo systemctl revert NAME       # delete your changes, back to the package
systemd-delta --type=extended    # all units on this machine that have drop-ins
```

`systemctl cat` prints the path of each file as a comment before its contents. It is the first command when a service does something that its unit file does not explain.

**After editing a file by hand, run `sudo systemctl daemon-reload`, then restart the service.** These are two different things:

| Step | What it does |
| --- | --- |
| `daemon-reload` | systemd reads the unit files. No service is touched |
| `restart NAME` | The program starts with the new settings |

If you forget the first one, `status` warns you: `The unit file, source configuration file or drop-ins of clock.service changed on disk. Run 'systemctl daemon-reload' to reload units.`

**Which small file wins?** systemd puts the drop-ins from all three directories into **one** list and sorts it by **file name**. The directory does not count here. For a single value, the last one wins. So `50-vendor.conf` from `/usr/lib` beats your `10-local.conf` from `/etc`. Call yours `90-local.conf`. Or use exactly the same name in `/etc`: then it replaces the file of the vendor.

`systemd-delta` without an option shows everything that differs from the original: extended units, units that are replaced completely by a copy in `/etc`, and masked ones.

**`daemon-reload` or `daemon-reexec`?** The first one reads the unit files again. The second one starts the program systemd **itself** again, for example after an update of its libraries. The services keep running in both cases.

**The lines of `systemctl edit`.** The editor shows the present unit as comments. Write your lines at the top, **between** the two marker comments. Everything below `### Edits below this comment will be discarded` is thrown away.

### Restarts and limits

```story
The new version of the orders program has a typing mistake in its settings.
It falls over. systemd picks it up. It falls over. Five times in two seconds. Then systemd folds its arms: `start-limit-hit`. "Now it is **your** turn," it says, in a way.
The unit has a long memory: `StartLimitIntervalSec=1h`. You repair the typing mistake and type `start`. And systemd still refuses. Do you know which word is missing?
```

A program with an error in its configuration fails at once. With `Restart=`, it would start and fail thousands of times per hour. So systemd has a brake:

> More than 5 starts (`StartLimitBurst`) within 10 seconds (`StartLimitIntervalSec`): stop trying.

Both settings belong into **`[Unit]`**, not into `[Service]`:

```ini
[Unit]
StartLimitIntervalSec=5min
StartLimitBurst=10

[Service]
Restart=on-failure
```

This allows 10 starts in 5 minutes. `StartLimitIntervalSec=0` turns the brake off. In the wrong part, the line is ignored, and only `systemd-analyze verify` or the log tells you:

```text
/etc/systemd/system/lab-l.service:3: Unknown key 'StartLimitIntervalSec' in section [Service], ignoring.
```

When the limit is reached, the unit stays `failed` with `start-limit-hit`. **Within the interval**, your own `systemctl start` is refused, too. With the default of 10 seconds, this is soon over. With an interval of 5 minutes or one hour, you would have to wait that long. After you have repaired the cause,
`sudo systemctl reset-failed NAME` clears the counter, and you can start at once.

For a service that waits for something else, use a longer pause:

```ini
[Service]
Restart=on-failure
RestartSec=5s
```

Let us calculate: five starts with 5 seconds between them take more than 20 seconds. In any 10 seconds, there are at most 3 starts. So the limit is never reached, and the service tries forever.
With the default pause of 100 ms, five starts take less than one second, and it gives up. After an outage of a database for one minute, the first service
comes back by itself, and the second one does not.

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

```bars
title The exposure value of a service. 10 is the worst. Rough values, yours will differ
A unit without protection | 96 | 9.6 | red
With five good lines | 45 | about 4 to 5 | orange
With all that fits | 15 | below 2 | green
```

If an attacker takes over your web server, they can do what the service may do. So take away what it does not need. These settings need no change in the program:

```ini
[Service]
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/lib/myapp
CapabilityBoundingSet=
```

| Setting | What the service sees or may do |
| --- | --- |
| `NoNewPrivileges=yes` | It can never get more rights. `sudo` and set-UID programs do not work |
| `ProtectSystem=strict` | The whole filesystem is read-only. `full` protects only `/usr`, `/boot` and `/etc` |
| `ReadWritePaths=` | The exceptions |
| `ProtectHome=yes` | `/home` and `/root` look empty |
| `PrivateTmp=yes` | Its own `/tmp`. **If you look for its files in `/tmp`, you will not find them.** They are in `/tmp/systemd-private-...` |
| `PrivateDevices=yes` | No disks, only `/dev/null` and similar |
| `CapabilityBoundingSet=` | Empty: none of the [special rights of root](/linux/03-permissions/#root-and-capabilities) |
| `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX` | Only IPv4, IPv6, and connections inside the same machine |
| `SystemCallFilter=@system-service` | Only the kernel functions that a normal service needs |

`systemd-analyze security NAME` checks a unit. Each line is one possible protection:

```console
$ systemd-analyze security clock
  NAME                                    DESCRIPTION                                              EXPOSURE
✗ RootDirectory=/RootImage=               Service runs within the host's root directory                 0.1
✗ CapabilityBoundingSet=~CAP_SYS_TIME     Service processes may change the system clock                 0.2
✗ NoNewPrivileges=                        Service processes may acquire new privileges                  0.2
✓ AmbientCapabilities=                    Service process does not receive ambient capabilities
...
→ Overall exposure level for clock.service: 9.2 UNSAFE :-{
```

`✓` is set, `✗` is not. `EXPOSURE` is how much this point adds. At the end, 0 is best and 10 is worst. The number does not say that your service has a
hole. It says how much an attacker could do **after** getting in. Most services of Ubuntu have more than 8, so do not try to reach 0.

Add settings one at a time and test after each. If the service fails with `226/NAMESPACE`, a path in the settings does not exist.
If it says `Read-only file system` or `Permission denied`, it needs one more `ReadWritePaths=`.

**All levels, side by side:**

| Setting | Values |
| --- | --- |
| `ProtectSystem=` | `yes`: `/usr` and the boot directories are read-only. `full`: also `/etc`. `strict`: everything except `/dev`, `/proc` and `/sys` |
| `ProtectHome=` | `yes`: `/home` is empty for the service. `read-only`: it may look, but not change |
| `ProtectProc=` | `invisible`: it does not see the processes of other users |

**No network, or only a little:**

| Setting | Effect |
| --- | --- |
| `PrivateNetwork=yes` | The service has its own network with nothing in it except `lo` |
| `IPAddressDeny=any` with `IPAddressAllow=localhost 10.0.5.0/24` | It reaches only these addresses |
| `RestrictAddressFamilies=AF_UNIX AF_INET` | Only these **kinds** of connections. It does not limit addresses |

**Capabilities: upper limit or gift?** `CapabilityBoundingSet=` is a ceiling. The service and its children can never get more, not even as root. `AmbientCapabilities=` is a gift: a service without root gets this one right, for example to use port 80.

**`status=31/SYS`.** The service used a system call that is not on its list, and the kernel ended it. `SystemCallFilter=` is a list that grows with each line. Add the missing call in a drop-in: `SystemCallFilter=NAME`. With `~` in front, you take one away.

**Leave out one setting for Java and Node.js.** `MemoryDenyWriteExecute=yes` forbids memory that is writable and executable at the same time. These programs translate their code while they run and need exactly this. They would crash.

**A user only for the time of the run.** With `DynamicUser=yes`, systemd invents a user at the start. The number can be another one each time. If you also write `StateDirectory=shop`, the data is in `/var/lib/private/shop`, and systemd gives it to the new number at each start.

**Three ways to close a directory:**

| Setting | The service may |
| --- | --- |
| `InaccessiblePaths=/srv/private` | Not see anything in it |
| `ReadOnlyPaths=/srv/data` | Read, but not write |
| `NoExecPaths=/srv/upload` | Read and write, but not start programs from it |

**The settings of the kernel.** `ProtectKernelTunables=yes` makes `/proc/sys` and `/sys` read-only for the service, even if it is root. `sysctl -w` then says `Read-only file system`.

**Allowed list or forbidden list?** `SystemCallFilter=@system-service` allows only this group of calls. If the first word begins with `~`, it is the other way round: `SystemCallFilter=~@mount @reboot` forbids only these. The allowed list is safer. The forbidden list breaks fewer programs.

**Only one device.** `PrivateDevices=yes` takes away all real devices. If the service needs one, use `DevicePolicy=closed` with `DeviceAllow=/dev/sdb r`.

**Look around in the cage.** `systemd-run --pty` opens a shell with the same settings. So you can try what the service may do:

```bash
sudo systemd-run --pty -p ProtectSystem=strict -p PrivateTmp=yes bash
```

| Line | Effect |
| --- | --- |
| `ProtectKernelModules=yes` | The service cannot load kernel modules, not even as root. If it needs one, let the system load it at the boot, with a file in `/etc/modules-load.d/` |
| `RestrictSUIDSGID=yes` | It cannot make files with set-UID or set-GID |
| `TemporaryFileSystem=/srv:ro` and `BindReadOnlyPaths=/srv/public` | An empty `/srv`, in which only this one directory is visible |

### More systemctl commands

```bash
systemctl --failed                     # units that have failed
systemctl list-dependencies NAME       # what the unit pulls in, as a tree
sudo systemctl set-property NAME MemoryMax=256M
```

`set-property` changes a limit of a running service at once and writes a drop-in for you, so it is
still there after a restart. With `--runtime`, it lasts only until the next reboot.

**Socket activation.** Normally a program opens its port itself. With a `.socket` unit, systemd opens the port and waits. When the first connection arrives, it starts the service with the same name. In plain words: systemd is the doorman. He sits at the door, and calls the expert only when a visitor comes.

A complete example that you can try. Two files, connected by the name `lab-hello`:

```ini
# /etc/systemd/system/lab-hello.socket
[Socket]
ListenStream=7777
Accept=yes

[Install]
WantedBy=sockets.target
```

```ini
# /etc/systemd/system/lab-hello@.service
[Service]
ExecStart=/bin/echo hello from systemd
StandardOutput=socket
```

```console
$ sudo systemctl daemon-reload
$ sudo systemctl start lab-hello.socket
$ sudo ss -tlnp 'sport = :7777'
State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess
LISTEN 0      4096               *:7777            *:*    users:(("systemd",pid=1,fd=90))
$ nc -w 3 127.0.0.1 7777
hello from systemd
```

Two tools that the [networking page](/linux/11-networking/) teaches: `ss -tlnp` lists the programs that wait at a port, and `'sport = :7777'` picks only port 7777. `nc` connects to a port and prints what comes, and `-w 3` ends it after 3 seconds of silence.

You start the **socket**, not the service. `ss` shows that `systemd` (PID 1) holds the port. With `Accept=yes`, systemd accepts each connection itself and starts one copy of the service for it, so the name needs the `@`. This works with any program that reads and writes text. With `Accept=no`, the default, there is one `lab-hello.service` for all connections. It gets the open socket as file descriptor 3, and the program must be written for that. nginx, Docker and sshd can do it.

This gives you three things: rarely used services use no memory until somebody needs them, new connections wait during a restart instead of failing, and the program can use a low port without root.

**Who listens for whom?** With socket activation, systemd opens the port, and the service starts at the first guest:

```console
$ systemctl list-sockets
LISTEN          UNIT              ACTIVATES
0.0.0.0:22      ssh.socket        ssh.service
0.0.0.0:111     rpcbind.socket    rpcbind.service
```

`LISTEN` is the address, `UNIT` is the socket unit, and `ACTIVATES` is the service that it starts.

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

**All of them at once.** `sudo systemctl restart 'job@*'` restarts all running instances. The quotes are important: `systemctl` should see the star, not the shell.

**Paths as names.** A `/` is not allowed in the name of a unit, so it becomes a `-`. `systemd-escape --path --template=check@.service /srv/data` builds the whole name for you: `check@srv-data.service`. Inside the unit, `%i` is the name as it is written, `%I` is translated back, and `%f` is translated back with a `/` in front: `/srv/data`.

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

**When exactly does a path unit start?**

| Line | It reacts when |
| --- | --- |
| `PathExists=` | The file is there |
| `PathChanged=` | Somebody has written to the file **and closed it** |
| `PathModified=` | At every single write |

**A socket without a port.** A service that is used only on this machine can listen on a file:

```ini
[Socket]
ListenStream=/run/api.sock
SocketUser=api
SocketGroup=www-data
SocketMode=0660
```

The three last lines say who may connect: here `api` and the group `www-data`. Do not forget them. The default mode is 0666, so everybody on the machine could connect.

**On which address does a socket unit listen?** `ListenStream=9000` listens on **all** addresses, and `ListenStream=127.0.0.1:9000` only for this machine. The address in the configuration of the service itself no longer counts, because systemd opens the port.

### Units for one user, and one-time timers

You can have your own services without root. Put the file into `~/.config/systemd/user/` and add `--user` to each command:

```bash
systemctl --user daemon-reload
systemctl --user enable --now mine.service
journalctl --user -u mine
```

They stop when you log out. Why? They do not belong to PID 1. They belong to a **second systemd**, your own one, which is the service `user@1000.service` (1000 is your number). It starts with your first login and ends with your last session, and it takes your services with it. `sudo loginctl enable-linger NAME` starts this second systemd already at boot and keeps it, so your services run without a login.

"Run this once in 30 minutes" needs no file at all:

```console
$ sudo systemd-run --unit=lab-once --on-active=30min /usr/bin/touch /var/tmp/once
Running timer as unit: lab-once.timer
Will run service as unit: lab-once.service
```

This is useful before a risky change of a firewall: plan a command that removes the rules, and stop the timer when all is well.
Timers can be up to one minute late. If you need more precision, add `--timer-property=AccuracySec=1s`.

**`WantedBy=default.target`.** The systemd of a user has no `multi-user.target`. If you copy a unit from the system to `~/.config/systemd/user`, change this line. Otherwise it does not start at login.

**`Failed to connect to bus`.** You used `systemctl --user` from cron, or after `su`. There is no real login, so the variable `XDG_RUNTIME_DIR` is missing, or the systemd of this user does not run at all. As root, ask from outside:

```bash
sudo systemctl --user -M app@ status shop.service
sudo loginctl enable-linger app      # the systemd of app runs also without a login
```

**One user unit for everybody.** Put it into `/etc/systemd/user`. (Packages use `/usr/lib/systemd/user`.) `sudo systemctl --global enable NAME` switches it on for all users, from their next login.

### Directories that must exist: `/run` and systemd-tmpfiles

A service writes its PID or its socket into `/run/myapp`. You create the directory by hand, all is well, and after the next reboot the service fails: `No such file or directory`. The reason: `/run` is a **tmpfs**, a filesystem in memory. It is empty after every boot. So something must create the directory each time.

**Way 1: the unit does it.** This is the best way when only one service needs it:

```ini
[Service]
User=myapp
RuntimeDirectory=myapp
RuntimeDirectoryMode=0750
```

systemd creates `/run/myapp` for the user `myapp` before the start, and removes it when the service stops. `StateDirectory=` does the same below `/var/lib`, `CacheDirectory=` below `/var/cache` and `LogsDirectory=` below `/var/log`. These three are kept.

**Way 2: systemd-tmpfiles.** In plain words: this is the caretaker who puts out the chairs each morning, and clears away what people have left behind. It reads lists from `/etc/tmpfiles.d/`. We wrote one line:

```text
# /etc/tmpfiles.d/myapp.conf
# type  path        mode  user     group    age
d       /run/myapp  0750  student  student  10m
```

| Field | Meaning |
| --- | --- |
| `d` | Create a **d**irectory if it is missing. `f` is a file, `L` a symbolic link. `D` also empties the directory at boot |
| Path, mode, user, group | As for `mkdir`, `chmod` and `chown` |
| Age | What is older than this may be deleted from it. `10m` is 10 minutes, `10d` is 10 days, and `-` means never |

```console
$ sudo systemd-tmpfiles --create /etc/tmpfiles.d/myapp.conf
$ ls -ld /run/myapp
drwxr-x--- 2 student student 40 Dec 23 05:28 /run/myapp
```

**Careful with the age.** We used `10m` only to show the field. If a service writes its PID file or its socket into this directory once and never touches it again, the cleaning would delete it while the service is running. For directories below `/run`, write `-`. Use an age only where old files are really rubbish, such as a directory for uploads that were not finished.

You need this command only the first time. At each boot, `systemd-tmpfiles-setup.service` does it. Cleaning is a separate job: `systemd-tmpfiles-clean.timer` runs once a day, and by hand it is `sudo systemd-tmpfiles --clean`. A file counts as old only when **all** its times are old: read, changed, and created. So a file whose date you set back with `touch -d` is not deleted.

`/tmp` is cleaned in the same way. The lists of the packages are in `/usr/lib/tmpfiles.d/`:

```console
$ systemd-tmpfiles --cat-config | grep -E '^[dDq].*/(tmp|var/tmp) '
q /tmp 1777 root root 10d
q /var/tmp 1777 root root 30d
```

After 10 days without use, a file in `/tmp` disappears, and in `/var/tmp` after 30. (`q` is like `d`, and makes a subvolume on Btrfs.) Do not keep work there.

**Protect something from the cleaning.** A line `x /tmp/keep` tells it to leave this directory and everything in it alone. With a big `X`, only the directory itself is protected, not its contents.

**Write one value at the boot.** The type `w` writes the text of the last column into a file that exists:

```text
w /sys/kernel/mm/transparent_hugepage/enabled - - - - madvise
```

The four `-` are mode, user, group and age. They are not needed here.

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
3. Kill it: `sudo kill -9 $(systemctl show -p MainPID --value lab-web)`. (`--value` prints only the value, without `MainPID=`.) Wait 3 seconds and run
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

### More practice: read the output

1. `systemctl status app` shows `activating (auto-restart)` and `NRestarts=212`. What is going on, and where do you look?
2. A unit has `Active: active (exited)`. Is it broken?
3. `Loaded: loaded (/etc/systemd/system/nginx.service; enabled)`. The package update brought a new unit file, but it has no effect. Why?

<details>
<summary>Solutions</summary>

1. The program ends again and again, and systemd starts it each time. Look at the log for the reason of **one** end: `journalctl -u app -n 50`.
2. No. It is a `oneshot` unit with `RemainAfterExit=yes`. It did its work and ended with 0.
3. A full copy in `/etc` hides the file of the package in `/usr/lib`. Remove the copy, and use a drop-in.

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

1. *Explain `Wants`, `Requires` and `After`.* Strong answer: dependency and order are separate, what happens on failure, and an example. ([Dependencies and order](#dependencies-and-order-are-separate))
2. *A service will not start. What do you do?* Strong answer: status, exit code, journal, `systemctl cat`, run the command as the same user, check sandbox and security module. ([Every line of status](#every-line-of-systemctl-status))
3. *How does systemd know which processes belong to a service?* Strong answer: cgroups, not PIDs or PID files. ([Every line of status](#every-line-of-systemctl-status))
4. *How do you change a vendor unit?* Strong answer: drop-in, empty list values, `daemon-reload`, never edit `/usr/lib`. ([Changing units](#changing-units-the-three-directories))
5. *How would you make a service survive a slow dependency?* Strong answer: retries in the program, `Restart` with a pause, start limits, and no false trust in ordering. ([Restarts and limits](#restarts-and-limits))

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
| Boot time by unit (see [Boot](/linux/10-boot/)) | `systemd-analyze blame` |

Defaults: `RestartSec` 100 ms, start limit 5 in 10 s, stop timeout 90 s.

## Primary sources

- [`systemd.unit(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html): dependencies, drop-ins, start limits
- [`systemd.service(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html), [`systemd.exec(5)`](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html): types, sandboxing, exit codes
- [`systemctl(1)`](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html)
- [Network configuration synchronization points](https://systemd.io/NETWORK_ONLINE/)

```next
You can write a service that survives thunderstorms, and you know the word that Tom forgot.
And now, finally, you have the tools for the oldest riddle in this café. `systemctl list-timers` shows alarm clocks. But at 3:14, there is **nothing** in this list. So who is waking up beans every night?
/linux/08-logs/ | Logs and scheduled jobs
```
