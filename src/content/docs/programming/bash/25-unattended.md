---
title: Scripts that run alone
description: Start scripts with cron and systemd timers, understand their strange environment, keep logs, notice failures, and notice when nothing ran at all.
sidebar:
  label: Scripts that run alone
  order: 25
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. The outputs from `cron` and `systemd-analyze` are real. The unit files were checked, but not run on this page. Time: about 2 hours with the lab.*

```story
Two o'clock in the night. In the empty café, the server wakes up, reads a line, and starts Lena's script. It searches for `jq` in two directories. But Lena has put hers into a third one, `~/.local/bin`. The script says "not found", and dies. The message goes to a mailbox that nobody has ever opened.
At eight, Lena starts the script by hand. It works.
"It is haunted," she says. "No," says Omar. "At night, it is only *alone*. You bring a lot with you when you type: your paths, your directory, your language. And two eyes that see an error."
```

```guess
? A backup job has sent no error message for three weeks. What does this mean?
- The backups are good
- The disk is full
+ You do not know. Perhaps it has not run at all for three weeks
! A job that does not start cannot report anything. Silence is no proof. This page ends with a way to hear the silence.
```

## The basics first

### Two clocks

Linux has two services that start programs at a time:

| | `cron` | systemd timer |
| --- | --- | --- |
| Since | 1975 | about 2012 |
| You write | One line in a table | Two small files |
| Output goes | Into a mail, often to nowhere | Into the journal (`journalctl`) |
| Computer was off | The run is lost | `Persistent=true` catches up |
| Twice at the same time | Possible | Not possible |
| In containers and old systems | Often there | Rarely |

A line for `cron` has five times and a command. You edit the table with `crontab -e`, and see it with `crontab -l`:

```boxes
title At 02:30, on every weekday
row the line in the table
seg 30 | minute 0-59 | blue
seg 2 | hour 0-23 | green
seg * | day of the month | gray
seg * | month | gray
seg 1-5 | weekday, 0 or 7 is Sunday | orange
seg report.sh | the command | purple | 2
```

`*` means every. `*/15` in the first place means every 15 minutes. `1,15` is a list.

**Try it now, it takes two minutes.** Type `crontab -e`, and add this line at the end (five stars: every minute of every hour of every day):

```text title="Example run"
* * * * * date >> $HOME/tick.txt
```

Save, close the editor, and wait for two minutes. Do nothing. Then look:

```bash norun
cat ~/tick.txt
```

```text title="Example run"
Thu Dec 24 13:28:01 UTC 2026
Thu Dec 24 13:29:01 UTC 2026
```

Nobody has typed anything, and a clock has worked for you. (No file? Then `cron` is not running: `sudo apt install cron`, `systemctl status cron`.) Now type `crontab -e` again and **remove the line**, otherwise the file grows until next year.

### What is different at night

We asked `cron` itself. The command in the table was `(env | sort; pwd; tty) > night.txt 2>&1`: all variables, the directory, and the name of the terminal. It wrote down:

```text title="Example run"
HOME=/home/mira
LOGNAME=mira
PATH=/usr/bin:/bin
PWD=/home/mira
SHELL=/bin/sh
/home/mira
not a tty
```

This is **all**. None of the variables from your `.bashrc`, a short `PATH` without `/usr/local/bin`, no `LANG`, and `sh` instead of Bash for the line in the table. There is no terminal (`not a tty`), so nobody can answer a question.

(We ran this `cron` in a container. An installed Ubuntu gives a little more: a longer `PATH`, and `LANG` from `/etc/default/locale`. Debian keeps the short `PATH`. So the rule is: rely on nothing.)

So a script for the night brings everything itself:

```bash title="night.sh"
#!/usr/bin/env bash
set -euo pipefail
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export LC_ALL=C.UTF-8
umask 022
cd / || exit 1

echo "user $(id -un), directory $PWD, $(command -v jq)"
```

You do not have to wait for the night to test it. `env -i` gives the same empty world:

```bash
env -i HOME="$HOME" LOGNAME=mira PATH=/usr/bin:/bin SHELL=/bin/sh /bin/sh -c "$PWD/night.sh" < /dev/null
```

```text
user mira, directory /, /usr/bin/jq
```

What does each of the lines at the top protect against?

| Line | What it gives you |
| --- | --- |
| `set -euo pipefail` | Nobody is watching, so an error must stop the script |
| `export PATH=...` | Your own list of directories, no matter how short the one of the clock is |
| `export LC_ALL=C.UTF-8` | The same language for sorting, for messages and for letters such as `é` |
| `umask 022` | New files: everybody may read them, only the owner may change them. Without this line, it depends on who started the script. (For secrets, take `077`) |
| `cd /` | A known place. Files with a short name do not land somewhere by accident, and full paths are now necessary |

**And Lena's riddle?** Her `jq` lies in `~/.local/bin`, and this directory is in no list of the night, also not in ours. She has two ways. She can add it: `export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"`. Or, better, she installs `jq` for the whole computer (`sudo apt install jq`). Then it lies in `/usr/bin`, and it does not disappear when somebody tidies up a home directory.

:::tip[First visit?]
The lines at the top of `night.sh`, the test with `env -i`, and the table with the two clocks. Then "Hear the silence". It is the part that most people learn too late.
:::

## Why this matters

GitLab, a large company, lost a database in 2017. They had five ways to make backups. In this night, they found out that none of the five worked. One had failed for a long time, and its warning mails had been refused by the mail server. Nobody had noticed that they did not come.

A script that runs alone needs three things that a script for people does not need: it brings its world with it, it writes down what it did, and **somebody notices if it does not run**.

## Objectives

After this page you can:

- write a script that does not depend on your terminal
- start it with `cron` or with a systemd timer, and choose between them
- write logs that answer questions afterwards
- report failures without disturbing people for nothing
- notice that a job did not run at all

## Prerequisites

- [Errors](/programming/bash/18-errors/), [Safe changes](/programming/bash/21-safe-changes/)
- Helpful: the Linux pages about [systemd](/linux/07-systemd/) and [logs](/linux/08-logs/)

## Mental model

```mermaid
flowchart LR
  C["Clock"] --> J["Job"]
  J --> L["Log: what happened"]
  J -->|"error"| A["Alarm"]
  J -->|"success"| S["Sign of life:<br/>last success"]
  S --> W["Watcher:<br/>is it too old?"]
  W -->|"yes"| A
```

There are two ways to the alarm. The upper one reports "it went wrong". The lower one reports "it has not gone right for too long", and it also works if the clock, the server or the script is dead.

## In depth

### `cron`: five traps

1. **`%` is a line break.** `date +%F` in a crontab does not work. Write `\%`, or put the command into a script. We tried it: the job with `date +%F > file` did not even create the file.
2. **The output** goes by mail to `MAILTO`. Without a mail server on the machine, it is lost. So send it somewhere yourself:
   `30 2 * * * /usr/local/bin/report.sh 2>&1 | logger -t report`. (`logger` writes into the system log.)
3. **Day of the month and weekday** together mean **or**: `0 8 13 * 5` runs on each 13th **and** on each Friday.
4. **`sh`, not Bash.** `[[ ]]` or `<( )` directly in the table fail. A script with its own first line is fine.
5. **The last line needs a line break.** Otherwise, some versions of `cron` ignore it.

You may write settings such as `PATH=/usr/local/bin:/usr/bin:/bin` above the jobs in the table. But no shell reads these lines, so `PATH=$PATH:/opt/bin` does not work: `$PATH` stays there as text. Write the full list.

Files in `/etc/cron.d/` have a sixth column before the command, the user. And put your jobs into files under version control, not into the head of a user with `crontab -e`. Nobody will find them there.

### A systemd timer

Two files in `/etc/systemd/system/`. The first says **what**, the second says **when**. How does the clock know what to start? **By the name.** `report.timer` starts `report.service`, because both have the same name in front of the dot. No line in the file says this:

```scene
title Three files, one night
t clock 0,0.6 "report.timer" "when"
s gear 50,0.6 "report.service" "what"
a bell 100,0.6 "alarm@.service" "if it fails"
step At 02:30, the timer looks for a service with the same name, and starts it. | t>s "same name" blue | hi t,s
step The service runs `report.sh`. If everything works, this is the end of the night. | | hi s
step If it fails, `OnFailure=` starts the third file, and hands over the name of the job. | s>a "OnFailure" red | hi a
```

```ini title="report.service"
[Unit]
Description=Nightly sales report
OnFailure=alarm@%n.service

[Service]
Type=oneshot
User=cup
ExecStart=/usr/local/bin/report.sh
TimeoutStartSec=15min
Nice=10
```

```ini title="report.timer"
[Unit]
Description=Nightly sales report, clock

[Timer]
OnCalendar=Mon..Fri 02:30
RandomizedDelaySec=5min
Persistent=true

[Install]
WantedBy=timers.target
```

`OnFailure=` starts a third unit, and **you must write it**. One file is enough for all jobs, because of the `@` in its name. Whatever stands behind the `@` when it is started arrives in `%i`:

```ini title="alarm@.service"
[Unit]
Description=Alarm for %i

[Service]
Type=oneshot
ExecStart=/usr/local/bin/alarm.sh "%i failed on %H"
```

`alarm.sh` is your own small script that sends a message to people. (`%H` is the name of the computer.)

| Line | Means |
| --- | --- |
| `Type=oneshot` | A job that ends, not a service that stays |
| `ExecStart=` | The command. A full path, and no shell around it |
| `Nice=10` | Be polite: other programs get the processor first. (0 is normal, 19 is the most polite) |
| `[Install]`, `WantedBy=timers.target` | Where to hang the timer when you switch it on, so that it is there after each start of the computer |
| `User=cup` | An own user for these jobs, with few rights. Not `root`, and also not `nobody`, which many services share. The user must exist: `sudo useradd --system cup`. And it must be allowed to read the script and to write where the results go |
| `TimeoutStartSec` | A job that hangs is stopped after this time |
| `OnFailure=` | Start this unit if the job fails. `%n` is the full name of this one |
| `RandomizedDelaySec` | A random pause up to this length, so that 50 servers do not all ask at once. With `FixedRandomDelay=true`, each server gets one pause and keeps it: the servers are spread, but each one starts at the same time every night. Its logs are easier to compare |
| `Persistent=true` | Was the computer off at 02:30? Then run it after the start |

After writing or changing the files, tell systemd to read them again: `sudo systemctl daemon-reload`. Then switch it on with `sudo systemctl enable --now report.timer`. (The timer, not the service.) `systemctl list-timers` shows the next and the last run, `systemctl start report.service` runs it once by hand, in the same world as at night. This is the best test. `journalctl -u report.service` shows everything that it said.

Before that, ask systemd whether it understands your time:

```bash
systemd-analyze calendar --base-time='2026-12-24 12:00' --iterations=2 'Mon..Fri 02:30' | grep -vE 'in UTC|From now'
```

```text
  Original form: Mon..Fri 02:30
Normalized form: Mon..Fri *-*-* 02:30:00
    Next elapse: Fri 2026-12-25 02:30:00 UTC
   Iteration #2: Mon 2026-12-28 02:30:00 UTC
```

`--iterations=2` shows the next two runs. `--base-time` pretends that it is this moment, only so that the output on this page stays the same. The `grep -v` removes two kinds of lines that we do not need here. (24 December is a Thursday, so there is a Friday, and then the weekend is left out.) For yourself, `systemd-analyze calendar 'Mon..Fri 02:30'` is enough. It prints the clean form and the next run.

The full form is `weekday year-month-day hour:minute:second`. You may leave out what does not matter. `*` means every, `..` means from to, and `/10` means in steps of 10:

| `OnCalendar=` | When |
| --- | --- |
| `Mon..Fri 08..17:00/10` | On weekdays, every 10 minutes from 08:00 to 17:50 |
| `*:0/15` | Every quarter of an hour, day and night |
| `*-*-01 06:00` | On the first day of each month at six |
| `Sun 04:30` | Each Sunday |

**The same fixed pause in `cron`.** Compute it from the name of the computer. The same name always gives the same number, and another name gives another one:

```bash title="spread.sh"
#!/usr/bin/env bash
for name in beans milk sugar; do
  sum=$(cksum <<< "$name")
  echo "$name waits $(( ${sum%% *} % 1800 )) seconds"
done
```

```bash
./spread.sh; ./spread.sh | head -n 1
```

```text
beans waits 192 seconds
milk waits 490 seconds
sugar waits 293 seconds
beans waits 192 seconds
```

`cksum` makes a large number out of any text. (It prints a second number, the length, so `${sum%% *}` keeps only the first.) `% 1800` makes it smaller than half an hour. In your script: the same with `$HOSTNAME`, and then `sleep`.

### When the computer was off for four days

`Persistent=true` starts the job once afterwards, **not once for each missed night**. A script that always makes "the report of yesterday" then leaves out three days, for ever. So let the job ask what is missing:

```bash title="catch-up.sh"
#!/usr/bin/env bash
set -euo pipefail
mkdir -p daily
today=${1:-$(date +%F)}
for (( back = 7; back >= 1; back-- )); do
  day=$(date -d "$today - $back days" +%F)
  [[ -e daily/$day.txt ]] && continue
  echo "report of $day" > "daily/$day.new"     # here, the real work
  mv "daily/$day.new" "daily/$day.txt"
  echo "made: $day"
done
```

```bash
./catch-up.sh 2026-12-20 | wc -l
echo "-- the computer was off for three nights"
./catch-up.sh 2026-12-24
```

```text
7
-- the computer was off for three nights
made: 2026-12-20
made: 2026-12-21
made: 2026-12-22
made: 2026-12-23
```

Why four, after three nights off? The nights of the 21st, 22nd and 23rd were missed, so the reports of the 20th, 21st and 22nd are missing. The fourth one, of the 23rd, is the normal work of this night.

Each night, it looks at the last seven days, and makes only those whose result does not exist yet. A finished file is the proof, and it gets its name only at the end.

### Daylight saving time

Twice a year, the night is strange. In spring, 02:30 does not exist. In autumn, it happens twice. A job may be left out or run two times. Three ways out: run the server in UTC (most do), choose a time such as 04:30, and make the job idempotent. The third one is always right.

### Logs that answer questions

```bash title="logged.sh"
#!/usr/bin/env bash
set -euo pipefail
log() { printf '%(%FT%T%z)T %s[%d] %s\n' -1 "${0##*/}" "$$" "$*" >&2; }

log "start, files from /srv/cup"
SECONDS=0
files=3 bad=1
sleep 1
log "end, files=$files bad=$bad seconds=$SECONDS"
```

```bash
./logged.sh
```

```text title="Example run"
2026-12-24T10:46:52+0000 logged.sh[11] start, files from /srv/cup
2026-12-24T10:46:53+0000 logged.sh[11] end, files=3 bad=1 seconds=1
```

- **Time with time zone**, name, number of the process. `printf '%(...)T' -1` is the present time, without a process. Tom uses it in line 8.
- **One line at the start, one at the end.** If the second one is missing, the script was killed, or `set -e` stopped it after an error. If you want an end line in every case, write it in a [trap for EXIT](/programming/bash/19-clean-up-and-signals/), with the exit code.
- **Numbers as `name=value`.** Then `grep` and other programs can work with them.
- Nothing else, unless there is something unusual. A log of 10,000 lines per night is not read by anybody.

If systemd starts the job, leave the time out: the journal adds it. If you write into a file, somebody must cut it from time to time (`logrotate`).

To send **everything** that a script and its children say into a file, one line at the beginning is enough:

```bash
bash -c 'exec >> job.log 2>&1; echo "hello"; ls /none'; echo "code $?"; cat job.log
```

```text
code 2
hello
ls: cannot access '/none': No such file or directory
```

### An alarm that people take seriously

- **Only if somebody must do something.** An alarm each night becomes a rule in the mailbox, "delete".
- **With everything that is needed:** which job, which computer, exit code, the last lines of the log, and where to read more.
- **Once, not each minute.** Remember the state, and report the change: "broken since 02:30", "good again".
- **Not at the first cough.** A check that asks a server every minute fails once in a while, and a minute later all is well. Count the failures in a row in a file, set the count to 0 after each success, and send the alarm at the third one. The price: you hear of a real failure three minutes later.
- **The alarm itself may fail.** The network that is down is perhaps the reason. Never let the alarm hide the exit code.

### Hear the silence

Let the job write a **sign of life** after each success. Another one looks at how old it is:

```bash title="too-old.sh"
#!/usr/bin/env bash
# too-old.sh FILE HOURS: is the last success too long ago?
set -euo pipefail
file=$1 hours=$2
if [[ ! -e $file ]]; then
  echo "ALARM: $file: never successful"
  exit 1
fi
age=$(( ($(date +%s) - $(stat -c %Y "$file")) / 3600 ))
if (( age >= hours )); then
  echo "ALARM: $file: last success $age hours ago, allowed are $hours"
  exit 1
fi
echo "ok: $file: $age hours ago"
```

```bash
touch -d '3 hours ago' report.ok; touch -d '50 hours ago' backup.ok
for f in report backup mail; do ./too-old.sh "$f.ok" 26 || true; done
```

```text
ok: report.ok: 3 hours ago
ALARM: backup.ok: last success 50 hours ago, allowed are 26
ALARM: mail.ok: never successful
```

(`stat -c %Y` prints the time of the last change in seconds since 1970, as `date +%s` does for now.)

The watcher must live **somewhere else**. If the server is dead, a watcher on the same server is dead, too. In practice, this is Prometheus (a program that collects numbers from many servers and sends alarms) with a rule on the age, or a service on the internet that waits for a call: `curl -fsS https://.../my-job` at the end of the script, and an alarm if the call does not come. This idea is called a **dead man's switch**. It comes from trains: the driver must press a pedal again and again, and if they do not, the train stops.

### Not all at the same time

If 200 servers start at exactly 02:00, the backup server gets 200 connections in one second. `RandomizedDelaySec` or, in a script, `sleep $(( RANDOM % 300 ))`. And avoid the full hour, because everybody takes it. 02:17 is a good time.

### A checklist for the night

```cards
folder | World | `PATH`, `LC_ALL`, `umask`, full paths, `cd` to a known place
person | Nobody is there | No questions. `-y`, `< /dev/null`, `ssh -o BatchMode=yes` (never asks for a password, but fails at once)
lock | Only one | `flock`, or a systemd timer
clock | Not forever | `timeout`, `TimeoutStartSec`, `curl --max-time`
list | Log | Start, end, numbers, reasons
bell | Alarm | On failure, and if nothing comes
key | Rights | Its own user, only what it needs, secrets not in the table
run | Again | May run twice, may be stopped
```

## Worked example

**Problem:** many jobs, and each one should get all of this. Do not build it into each script. Write a **wrapper** once, and let it start the jobs.

1. **What does it do for every job?** Lock, time limit, log, sign of life, alarm.
2. **What stays the same?** The exit code of the job.

   ```bash title="job.sh"
   #!/usr/bin/env bash
   # job.sh NAME COMMAND...: runs a job with lock, time limit, log and alarm
   set -euo pipefail
   (( $# >= 2 )) || { echo "usage: job.sh NAME COMMAND..." >&2; exit 2; }
   name=$1
   shift
   dir=${JOB_DIR:-/var/lib/jobs}
   limit=${JOB_TIMEOUT:-3600}
   log=$dir/$name.log

   say() { printf '%(%FT%T%z)T [%s] %s\n' -1 "$name" "$*" >> "$log"; }

   exec 9> "$dir/$name.lock"
   if ! flock -n 9; then
     say "still running, this run is left out"
     exit 75
   fi

   say "start: ${*@Q}"
   SECONDS=0
   code=0
   timeout -k 10 "$limit" "$@" >> "$log" 2>&1 < /dev/null 9>&- || code=$?
   say "end: code=$code seconds=$SECONDS"

   if (( code == 0 )); then
     touch "$dir/$name.ok"
   elif [[ -n ${JOB_ALARM:-} ]]; then
     tail -n 20 "$log" | "$JOB_ALARM" "$name failed on ${HOSTNAME}, code $code" || say "the alarm failed, too"
   fi
   exit "$code"
   ```

3. **A small alarm for the test**, which writes into a file instead of sending something:

   ```bash title="alarm.sh"
   #!/usr/bin/env bash
   { echo "ALARM: $1"; tail -n 2; } >> alarms.txt
   ```

4. **Three jobs: good, bad, and one that hangs:**

   ```bash
   export JOB_DIR=$PWD/jobs JOB_ALARM=$PWD/alarm.sh JOB_TIMEOUT=1
   mkdir -p jobs
   ./job.sh report echo "12 lines"; echo "code $?"
   ./job.sh backup ls /none; echo "code $?"
   ./job.sh sync sleep 60; echo "code $?"
   ls jobs/*.ok
   sed 's/^[0-9]*-[^ ]* //' jobs/backup.log
   grep ALARM alarms.txt
   ```

   ```text
   code 0
   code 2
   code 124
   jobs/report.ok
   [backup] start: 'ls' '/none'
   ls: cannot access '/none': No such file or directory
   [backup] end: code=2 seconds=0
   ALARM: backup failed on beans, code 2
   ALARM: sync failed on beans, code 124
   ```

   Now tidy up. `export` is valid for the whole terminal, and with `JOB_TIMEOUT=1`, each later job would be stopped after one second:

   ```bash
   unset JOB_DIR JOB_ALARM JOB_TIMEOUT
   ```

5. **In the table of `cron`.** Create the directory once, and give it to the user of the jobs. (`install -d` creates a directory, and `-o` sets its owner.)

   ```bash norun
   sudo install -d -o "$USER" /var/lib/jobs
   ```

   The `alarm.sh` from step 3 only writes into a file. At night, this would be one more silence. So first write one that reaches a person. Many chat programs give you an address for this (a **webhook**), and whoever sends a text to it writes into the channel:

   ```bash title="alarm-chat.sh" norun
   #!/usr/bin/env bash
   # alarm-chat.sh TEXT < last lines of the log. The address is secret, so it is in a file
   set -euo pipefail
   url=$(< /etc/cup/chat-url)
   text="$1"$'\n'"$(tail -n 5)"
   jq -n --arg t "$text" '{text: $t}' |
     curl -fsS --max-time 10 --json @- -K <(printf 'url = "%s"\n' "$url")
   ```

   (`-K` reads options from a file. So the secret address is not on the command line, where everybody could see it with `ps`.) Write the address into a file `chat-url`, and put it where only you can read it. Then delete the first file:

   ```bash norun
   sudo install -D -m 600 -o "$USER" chat-url /etc/cup/chat-url
   rm chat-url
   ```

   (The field `text` is the one that Slack and Mattermost expect. Other programs want another name.) Copy both scripts to their place:

   ```bash norun
   sudo install -m 755 job.sh /usr/local/bin/job.sh
   sudo install -m 755 alarm-chat.sh /usr/local/bin/alarm.sh
   ```

   Then `crontab -e`. The first line sets a variable for all jobs below it. Without it, nobody is called:

   ```text title="Example run"
   JOB_ALARM=/usr/local/bin/alarm.sh
   17 2 * * * /usr/local/bin/job.sh report /usr/local/bin/report.sh
   ```

   All jobs behave the same, and the watcher looks at `*.ok`.

Two details: `9>&-` closes the lock for the job, so that a program that it leaves in the background does not keep the lock. And `< /dev/null` means: whoever asks a question gets "end of the input" instead of waiting forever.

## Demo lab

Files are in
[`labs/programming/bash/25-unattended`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/25-unattended), on your computer `/labs/25-unattended` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

The wrapper from above has a weakness: a job that fails every five minutes sends an alarm every five minutes. Write `~/bash/job2.sh NAME COMMAND...` with a memory:

1. `JOB_DIR` (must exist, otherwise code 2) has the files `NAME.log`, `NAME.lock`, `NAME.ok` (sign of life) and your own ones.
2. The exit code is that of the command. If the job is still running: 75, and no alarm.
3. `JOB_ALARM` is a program. It is called with one argument, the text:
   - `NAME failed, code N`, only when the job was good before (or never ran before)
   - `NAME is good again`, when it was broken before
   - nothing in all other cases
4. The alarm program gets the last 5 lines of the log on its standard input, if the job failed.
5. If the alarm program itself fails, the exit code of the job stays the same. And the message is not lost: the next failure tries again.
6. `JOB_TIMEOUT` in seconds, default 3600. After it, the code is 124 (or 137, if the job ignored TERM and had to be killed).
7. The job must not see your `PATH`: it gets `/usr/local/bin:/usr/bin:/bin`.
8. Check it: `bash /labs/25-unattended/check.sh ~/bash/job2.sh`. Expected: `11 of 11 correct`.

<details>
<summary>Solution</summary>

```bash title="job2.sh"
#!/usr/bin/env bash
# job2.sh NAME COMMAND...: like job.sh, but reports only when the state changes
set -euo pipefail
(( $# >= 2 )) || { echo "usage: job2.sh NAME COMMAND..." >&2; exit 2; }
export PATH=/usr/local/bin:/usr/bin:/bin
name=$1
shift
dir=${JOB_DIR:-/var/lib/jobs}
[[ -d $dir ]] || { echo "job2.sh: no directory $dir" >&2; exit 2; }
log=$dir/$name.log
broken=$dir/$name.broken

say() { printf '%(%FT%T%z)T [%s] %s\n' -1 "$name" "$*" >> "$log"; }
alarm() {
  [[ -n ${JOB_ALARM:-} ]] || return 0
  "$JOB_ALARM" "$1" && return
  say "the alarm failed: $1"
  return 1
}

exec 9> "$dir/$name.lock"
flock -n 9 || { say "still running, this run is left out"; exit 75; }

say "start: ${*@Q}"
SECONDS=0
code=0
timeout -k 10 "${JOB_TIMEOUT:-3600}" "$@" >> "$log" 2>&1 < /dev/null 9>&- || code=$?
say "end: code=$code seconds=$SECONDS"

if (( code == 0 )); then
  touch "$dir/$name.ok"
  if [[ -e $broken ]]; then
    if alarm "$name is good again" < /dev/null; then rm "$broken"; fi
  fi
elif [[ ! -e $broken ]]; then
  tail -n 5 "$log" > "$dir/$name.tail"
  if alarm "$name failed, code $code" < "$dir/$name.tail"; then touch "$broken"; fi
fi
exit "$code"
```

The state is a file: `NAME.broken` exists or not. This is the simplest memory that a script can have.

</details>

## Exercises

**Recall**

1. What are the five columns in a crontab?
2. Name four things that are different at night.
3. What is a dead man's switch?

**Apply**

4. Write a line for `cron`: every 10 minutes between 8 and 18 o'clock on weekdays.
5. The same as `OnCalendar`. Check it with `systemd-analyze calendar`.
6. Compare your environment with the one of the night: write both into files with `env | sort`, and show only the names that are missing at night.

**Troubleshoot**

7. A job in `cron` does nothing. In which order do you look?
8. In a crontab stands `0 4 * * * pg_dump shop > /backup/shop-$(date +%F).sql`. Nothing arrives. Why?
9. A timer was created and enabled, but `systemctl list-timers` does not show it. What was perhaps enabled?

**Design**

10. `cron` or timer? A script for your own team on 30 Ubuntu servers, once each night, must be caught up after a restart.
11. A job normally needs 20 minutes, and runs every 15. What can happen, and what do you do?
12. Your alarm mails go to a group of eight people. Nobody reacts. Why, and what do you change?

<details>
<summary>Solutions</summary>

1. Minute, hour, day of the month, month, weekday.
2. `PATH`, directory, language, no terminal, another shell, another user, nobody who sees messages.
3. An alarm that comes if a regular sign does **not** come.
4. `*/10 8-17 * * 1-5 command`. (`8-17` includes 17:50.)
5. ```bash
   systemd-analyze calendar 'Mon..Fri 08..17:00/10' | head -n 2
   ```

   ```text
     Original form: Mon..Fri 08..17:00/10
   Normalized form: Mon..Fri *-*-* 08..17:00/10:00
   ```

6. ```bash title="diffenv.sh" norun
   #!/usr/bin/env bash
   comm -23 <(env | cut -d= -f1 | sort -u) <(env -i PATH=/usr/bin:/bin env | cut -d= -f1 | sort -u)
   ```

7. Did it start? (`journalctl -u cron`, or `grep CRON` in the log.) Under which user? With which output? (Send it into a file.) Then by hand with `env -i`. Then rights and paths.
8. The `%`. `date +\%F`, or better a script.
9. The service instead of the timer. `systemctl enable --now report.timer`.
10. A timer: `Persistent=true`, the journal, no second run at the same time, a time limit, all without extra code.
11. Two runs at the same time, and then three. A lock, so that the second one gives up. And ask why it takes so long, or start it less often. A log line with `seconds=` shows how it grows.
12. Everybody thinks that somebody else is doing it, and most mails are not important. One person on duty per week, only alarms that need an action, everything else into a log or a chart.

</details>

## Break-fix scenario

Time limit: 15 minutes. In the crontab stands `0 2 * * * ~/bin/broken.sh`, and nothing happens.

```bash title="broken.sh"
#!/bin/bash
source ~/.bashrc
cd backups
read -p "Really? " answer
[ "$answer" = "y" ] || exit 0
tar czf shop-$(date +%F).tar.gz shop
upload-tool shop-*.tar.gz
rm shop-*.tar.gz
echo "done" > /dev/null
```

**What Lena reports:** "By hand, it asks, I say `y`, and all is good. At night: no error, no archive, exit code 0. I know the code because I started it with `< /dev/null`."

<details>
<summary>Solution</summary>

1. The question. Without a terminal, `read` gets the end of the input, `answer` stays empty, and the script says goodbye with `exit 0`, "all is well". A script for the night asks nobody.
2. `.bashrc` stops at once on Ubuntu if the shell is not interactive. So the `PATH` for `upload-tool` never comes. Set `PATH` yourself.
3. `cd backups` depends on the directory. A full path, with a check.
4. No checks: if the upload fails, `rm` deletes the archives anyway.
5. No message about anything.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
export PATH=/usr/local/bin:/usr/bin:/bin LC_ALL=C.UTF-8
base=${1:-$HOME/backups}
upload=${2:-upload-tool}
log() { printf '%(%FT%T%z)T backup: %s\n' -1 "$*" >&2; }
die() { log "$*"; exit 1; }

cd -- "$base" || die "no directory $base"
command -v "$upload" > /dev/null || die "program is missing: $upload"
archive=shop-$(date +%F).tar.gz
tar czf "$archive.new" shop || die "cannot pack"
mv -- "$archive.new" "$archive"
timeout 600 "$upload" "$archive" < /dev/null || die "upload failed, $archive stays here"
rm -- "$archive"
log "done: $archive"
```

```bash
mkdir -p b/shop; echo x > b/shop/a
env -i HOME="$HOME" PATH=/usr/bin:/bin ./fixed.sh "$PWD/b" false < /dev/null 2>&1 | cut -d' ' -f2-
env -i HOME="$HOME" PATH=/usr/bin:/bin ./fixed.sh "$PWD/b" true < /dev/null 2>&1 | cut -d' ' -f2-
```

```text title="Example run"
backup: upload failed, shop-2026-12-24.tar.gz stays here
backup: done: shop-2026-12-24.tar.gz
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `15 6 * * 1`. When does it run?
- On the 1st of each month at 6:15
+ Every Monday at 6:15
- At 15:06 every day
! Minute, hour, day, month, weekday.

? Which `PATH` can you rely on in a job of `cron`, on any system?
- The same as yours
+ Only a short one, `/usr/bin:/bin`
- None
! Some systems give more, but not all. Set it in the script.

? What does `%` mean in a crontab?
- Percent
- Any number
+ A line break
! Write `\%`, or put the command into a script.

? How do you test the environment of the night by day?
+ `env -i PATH=/usr/bin:/bin ./script.sh < /dev/null`
- `bash -x script.sh`
- `sudo ./script.sh`
! An empty environment, and no input.

? Type the systemd line that catches up a missed run.
= Persistent=true
! It belongs into the part `[Timer]`.

? What does `OnFailure=` do?
- It starts the job again
+ It starts another unit if the job fails
- It stops the timer
! For example, one that sends an alarm.

? A job has been silent for weeks. What proves that it works?
- That there is no error mail
+ A sign of the last success that is young enough
- That the timer is enabled
! And a restore test, if it is a backup.

? Why should a watcher live on another computer?
- It is faster there
+ If the server dies, the watcher on it dies, too
- Because of the time zone
! The dead cannot report anything.

? What does `RandomizedDelaySec` prevent?
+ Many servers starting in the same second
- The job running twice
- Daylight saving time
! In a script: `sleep $(( RANDOM % 300 ))`.

? A script asks "Are you sure?" and runs in `cron`. What happens at the `read`?
- It waits until the morning
+ It gets the end of the input at once
- `cron` answers yes
! There is no terminal. Questions belong only into scripts for people.
```

## Common mistakes

- **`source ~/.bashrc`** in a script. On Ubuntu, it returns at once without a terminal, and otherwise it brings aliases and colours. Set what you need.
- **`> /dev/null 2>&1`** behind each job, because somebody showed it like this. It switches off the only witness.
- **Jobs in the crontab of a person** who leaves the company. When their account is removed, the jobs disappear.
- **Testing only by hand.** Start it once through the real way: `systemctl start`, or a line in `cron` two minutes from now.

## In production

- **Kubernetes** has `CronJob`: `concurrencyPolicy: Forbid` is the lock, `activeDeadlineSeconds` the time limit, `startingDeadlineSeconds` the catching up. You recognize every part of this page.
- **Metrics:** many teams write the time of the last success into a file for the Prometheus node exporter. The rule "older than 26 hours" then stands at one place for all jobs.
- **One overview** of all jobs, with owner, purpose, and what to do if it fails. Otherwise, one day somebody finds a `friday.sh`.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: logging](/programming/python/21-logging/) | Levels, forms and targets for logs are built in |
| [Go: metrics and traces](/programming/go/33-metrics-and-traces/) | A program that runs always shows its state at an address, and the watcher asks |

## Oral questions

1. *A script works by hand, but not in `cron`. How do you proceed?* Strong answer: started at all? output, environment, `env -i`, user, terminal. ([What is different](#what-is-different-at-night))
2. *`cron` or systemd timer?* Strong answer: journal, catching up, no second run, time limit; `cron` for simple and old systems. ([Two clocks](#two-clocks))
3. *How do you notice that a nightly job does not run any more?* Strong answer: sign of life, age, another computer, dead man's switch. ([Hear the silence](#hear-the-silence))
4. *What belongs in a log of a job?* Strong answer: start, end, numbers, duration, reasons, time zone; no secrets. ([Logs](#logs-that-answer-questions))
5. *What makes a good alarm?* Strong answer: action needed, complete, once, state changes. ([An alarm](#an-alarm-that-people-take-seriously))

## Cheat sheet

| Task | How |
| --- | --- |
| World | `export PATH=/usr/local/bin:/usr/bin:/bin LC_ALL=C.UTF-8; umask 022` |
| Test | `env -i HOME="$HOME" PATH=/usr/bin:/bin ./s.sh < /dev/null` |
| Edit, show the table | `crontab -e`, `crontab -l` |
| Table to the log | `... 2>&1 \| logger -t name` |
| Check a time | `systemd-analyze calendar 'Mon..Fri 02:30'` |
| Next runs | `systemctl list-timers` |
| Run now | `systemctl start x.service` |
| What did it say? | `journalctl -u x.service --since today` |
| Time in a log line | `printf '%(%FT%T%z)T %s\n' -1 "$*"` |
| Sign of life | `touch /var/lib/jobs/name.ok` |
| Everything into a file | `exec >> job.log 2>&1` |

## Primary sources

- `man 5 crontab`, `man systemd.timer`, `man systemd.time`
- [GitLab: Postmortem of the database outage of January 31, 2017](https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/)

```next
The script runs at night, writes down what it did, and somebody notices if it does not.
Now you have all parts: errors, cleaning up, options, locks, tests, structure, night. Mira brings a cardboard box with old photos of the café on a USB disk. "These exist only once," she says. "Can you take care of them?"
/programming/bash/26-project-backup/ | Project: backup tool
```
