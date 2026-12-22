---
title: "Everyday commands: find, grep, sed, awk"
description: Find files, search inside them, and change, sort and count text, one small step at a time.
sidebar:
  label: "find, grep and text tools"
  order: 1.5
---

*Tested on Ubuntu 26.04.1 LTS: findutils 4.10, GNU grep 3.12, GNU sed 4.9, gawk, uutils
coreutils 0.10, jq 1.8.1, rsync 3.5.2.*

## Why this matters

At 3 a.m. a disk is full and a service fails. You need to know which files are big, which
log contains the error, how often it happened, and since when. Nobody has a dashboard for
exactly that. With six small commands you have the answer in two minutes.

## Objectives

After this page you can:

- find files by name, type, size and age, and run a command on each
- search text with `grep` and simple patterns
- replace text in files with `sed`, safely
- pick and add up columns with `awk`
- count and sort with `sort`, `uniq`, `cut`, `tr` and `wc`
- compare, pack and copy files with `diff`, `tar` and `rsync`

## Prerequisites

- [The shell and the command line](/linux/01-shell/), especially quoting and pipes

## Mental model

Each tool does one small job. You connect them with pipes. First decide which question you
have, and then choose the tool:

```mermaid
flowchart TD
  Q{What do I need?} -->|Which files?| F[find]
  Q -->|Which lines?| G[grep]
  Q -->|Which columns, or a sum?| A[awk or cut]
  Q -->|Change text| S[sed or tr]
  Q -->|Order and count| C[sort, uniq, wc]
  F --> X[xargs or -exec:<br/>do something with each file]
```

`find` looks at files **from the outside**: name, size, age. `grep` looks **inside**. This is
the difference that beginners mix up most often.

## In depth

The examples use the files of the lab. Run `setup.sh` from the [demo lab](#demo-lab) and `cd ~/lab-text`, and
type along.

### find: which files?

The form is always the same: **where** to look, then **what** must be true.

```console
$ find . -name '*.log'
./logs/debug.log
./logs/app.log
```

- `.` is the place: this directory and everything below it.
- `-name '*.log'` is the condition: the name ends with `.log`.

The quotes are important. Without them, the shell may replace `*.log` with file names
before `find` sees it.

| Condition | Finds |
| --- | --- |
| `-name '*.log'`, `-iname` | By name. `-iname` ignores upper and lower case |
| `-type f`, `-type d` | Only files, only directories |
| `-size +1M`, `-size -10k` | Larger than 1 MiB, smaller than 10 KiB |
| `-mtime +7`, `-mtime -1` | Changed more than 7 days ago, changed in the last day |
| `-mmin -60` | Changed in the last 60 minutes |
| `-empty` | Empty files and directories |
| `-user mia` | By owner |
| `-maxdepth 1` | Do not go deeper than this level |

With numbers, `+` means "more than" and `-` means "less than". `-mtime` counts full days, so `+7` begins
to match when a file is 8 days old.

Several conditions together mean **and**. `-not` turns one around, and `-o` means "or":

```console
$ find . -type f -name '*.log' -size +1M
./logs/debug.log
$ find . -type f -mtime +7
./logs/old report.txt
./logs/debug.log
$ find . -name '*.conf' -o -name '*.csv'
./etc/app.conf
./data/servers.csv
```

#### Do something with each file

`-exec` runs a command. `{}` stands for the file name, and `+` marks the end:

```console
$ find . -name '*.conf*' -exec wc -l {} +
  7 ./etc/app.conf
  7 ./etc/app.conf.bak
 14 total
```

`+` gives many files to one command. With `\;` in place of `+`, the command runs once for each file.

**To delete, first look, then delete.** Run `find` without an action, read the list, and only
then add `-delete` at the end:

```bash
find . -name '*.tmp' -mtime +7            # look
find . -name '*.tmp' -mtime +7 -delete    # delete
```

`-delete` must be last. At the front, it deletes everything, because `find` works from left to
right.

### grep: which lines?

`grep PATTERN FILE` prints each line that contains the pattern:

```console
$ grep ERROR logs/app.log
2026-03-01 10:00:05 ERROR db connection refused
2026-03-01 10:02:30 ERROR web GET /orders 500
```

The log has one more error, written in lower case. `-i` ignores the case:

```console
$ grep -i error logs/app.log
2026-03-01 10:00:05 ERROR db connection refused
2026-03-01 10:02:30 ERROR web GET /orders 500
2026-03-01 10:03:44 error cache timeout
```

| Option | Effect |
| --- | --- |
| `-i` | Ignores upper and lower case |
| `-v` | Shows the lines that do **not** match |
| `-n` | Shows line numbers |
| `-c` | Counts lines and does not print them |
| `-r DIR` | Searches all files in a directory |
| `-l` | Prints only the names of files that match |
| `-w` | Whole words only: `port`, but not `db_port` |
| `-o` | Prints only the matching part |
| `-A 3`, `-B 3`, `-C 3` | Also 3 lines after, before, or around the match |
| `-F` | The pattern is plain text, without special characters |
| `-E` | Extended patterns, see below |

"Which file contains this setting?" is a daily question:

```console
$ grep -r port etc
etc/app.conf:port = 8080
etc/app.conf:db_port = 5432
etc/app.conf.bak:port = 9090
etc/app.conf.bak:db_port = 5432
$ grep -rl 9090 .
./etc/app.conf.bak
```

#### Patterns

A pattern can describe text. This is called a regular expression. Six signs are enough to start:

| Sign | Means | Example |
| --- | --- | --- |
| `^` | Start of the line | `^#` finds comment lines |
| `$` | End of the line | `200$` finds lines that end with 200 |
| `.` | Any one character | `w.b` finds `web` and `w1b` |
| `[45]` | One of these characters | `[0-9]` is any digit |
| `*` | The sign before it, 0 or more times | `[0-9]*ms` finds `950ms` |
| `a\|b` with `-E` | a or b | `WARN\|ERROR` |

Put patterns in single quotes, so that the shell leaves them alone:

```console
$ grep -E 'WARN|ERROR' logs/app.log
2026-03-01 10:00:05 ERROR db connection refused
2026-03-01 10:01:12 WARN db slow query 950ms
2026-03-01 10:02:30 ERROR web GET /orders 500
$ grep -vE '^#|^$' etc/app.conf
port = 8080
host = 127.0.0.1
db_host = db1
db_port = 5432
```

The second command is a favourite. It hides comments (`^#`) and empty lines (`^$`), so only the
real settings are left.

:::caution
`*` means different things. In a file name (`*.log`), it stands for any text. In a pattern, it
repeats the sign before it. "Any text" in a pattern is `.*`.
:::

### sed: change text

`sed 's/OLD/NEW/'` replaces the first `OLD` in each line. `g` at the end replaces all:

```console
$ echo 'a a a' | sed 's/a/b/'
b a a
$ echo 'a a a' | sed 's/a/b/g'
b b b
```

`sed` only **prints** the changed text. The file stays as it is:

```console
$ sed 's/8080/9000/' etc/app.conf | grep '^port'
port = 9000
$ grep '^port' etc/app.conf
port = 8080
```

Use this to look first. When the result is right, `-i` changes the file. `-i.orig` also keeps
the old version:

```console
$ sed -i.orig 's/^port = .*/port = 9000/' etc/app.conf
$ diff etc/app.conf.orig etc/app.conf
2c2
< port = 8080
---
> port = 9000
```

Why `^port` and not `port`? Without `^`, the line `db_port = 5432` would change too.

If the text contains `/`, use another separator:

```console
$ echo '/var/log/app' | sed 's|/var/log|/srv/logs|'
/srv/logs/app
```

Two more uses: `sed -n '2,3p' FILE` prints lines 2 to 3, and `sed '/^#/d' FILE` leaves out
the comment lines.

### awk: columns and sums

`awk` splits each line into columns. `$1` is the first, `$2` the second, `$NF` the last, and
`$0` is the whole line:

```console
$ awk '{print $3, $4}' logs/app.log | head -2
INFO web
ERROR db
```

Always use single quotes, or the shell replaces `$3` before `awk` sees it.

Columns are separated by spaces. For a CSV file, name the separator with `-F`:

```console
$ awk -F, 'NR > 1 && $3 >= 8 {print $1}' data/servers.csv
web2
db1
db2
```

Read it as **condition, then action**:

- `NR > 1`: the line number is greater than 1, so skip the header.
- `$3 >= 8`: column 3 (the CPUs) is at least 8.
- `{print $1}`: print the name.

`awk` can also add up. `END` runs once, after the last line:

```console
$ awk -F, 'NR > 1 {sum += $3} END {print sum}' data/servers.csv
46
```

### sort, uniq, cut, tr, wc

**Count how often each value appears.** This pipeline is worth learning by heart:

```console
$ tail -n +2 data/servers.csv | cut -d, -f2 | sort | uniq -c | sort -rn
      2 web
      2 db
      1 cache
```

1. `tail -n +2` starts at line 2 and so skips the header.
2. `cut -d, -f2` takes field 2, separated by commas.
3. `sort` puts equal values next to each other.
4. `uniq -c` counts equal neighbours.
5. `sort -rn` puts the biggest number first.

**Numbers need `-n`.** Without it, `sort` compares characters, and 16 comes before 2:

```console
$ tail -n +2 data/servers.csv | sort -t, -k3 | head -3
db1,db,16,berlin
db2,db,16,paris
cache1,cache,2,berlin
$ tail -n +2 data/servers.csv | sort -t, -k3 -n | head -3
cache1,cache,2,berlin
web1,web,4,berlin
web2,web,8,paris
```

`-t,` sets the separator, and `-k3` sorts by column 3.

| Command | What it does |
| --- | --- |
| `sort -h` | Sorts sizes such as `10K`, `2M`: `du -sh * \| sort -h` |
| `sort -u` | Sorts and removes repeated lines |
| `wc -l` | Counts lines. `-w` counts words, `-c` bytes |
| `tr a-z A-Z` | Changes letters to upper case |
| `tr , '\n'` | Turns each comma into a new line |
| `tr -s ' '` | Turns several spaces into one |

### xargs: from a list to a command

Some commands, such as `rm` or `ls`, do not read a list from a pipe. They want names as
arguments. `xargs` translates:

```console
$ echo 'web1 web2 db1' | xargs -n1 echo check
check web1
check web2
check db1
```

It splits at spaces, so file names with spaces break:

```console
$ find . -name '*.txt' | xargs ls
ls: cannot access './logs/old': No such file or directory
ls: cannot access 'report.txt': No such file or directory
./data/empty.txt
```

The safe form separates names with a zero byte, which no file name can contain:

```bash
find . -name '*.txt' -print0 | xargs -0 -r ls -l
```

`-r` runs nothing when the list is empty. Without it, `xargs` runs the command once without
names, and `ls` then lists the current directory.

### diff, tar, rsync, curl, jq

**diff** shows what changed between two files. Lines with `-` were removed, and lines with `+`
were added:

```bash
diff -u old.conf new.conf
diff -r dir1 dir2        # whole directories
```

**tar** packs a directory into one file:

```console
$ tar -czf backup.tar.gz etc data
$ tar -tzf backup.tar.gz
etc/
etc/app.conf
etc/app.conf.bak
data/
data/servers.csv
data/empty.txt
data/users.json
$ mkdir restore && tar -xzf backup.tar.gz -C restore && ls restore
data
etc
```

`c` creates, `t` lists, `x` extracts, `z` is gzip, and `f` names the file. `-C` sets the
target directory. List an unknown archive before you extract it.

**rsync** copies only what is different, on one machine or over SSH:

```bash
rsync -an etc/ copy/               # -n: only show what would happen
rsync -a etc/ copy/                # copy
rsync -a etc/ user@host:/backup/   # to another machine
```

The `/` at the end of the source matters. `etc/` copies the **contents**. `etc` copies the
directory itself, so you get `copy/etc`.

**curl** requests a web address:

| Command | What it does |
| --- | --- |
| `curl URL` | Prints the content |
| `curl -I URL` | Prints only the headers |
| `curl -v URL` | Shows the connection in detail |
| `curl -fsSL -o FILE URL` | Downloads to a file, follows redirects, and fails on an HTTP error |

**jq** reads JSON, which most APIs return:

```console
$ jq -r '.[].name' data/users.json
mia
leo
sam
$ jq -r '.[] | select(.active) | .name' data/users.json
mia
sam
```

`.[]` means each item in the list, `.name` is a field, and `-r` prints plain text without
quotes. Install it with `sudo apt install jq` if it is missing.

## Worked example

**Problem:** "Which parts of the application have errors, and how many?"

Build the pipeline one step at a time, and look at the output after each step.

1. Find the lines:

   ```console
   $ grep -i error logs/app.log
   2026-03-01 10:00:05 ERROR db connection refused
   2026-03-01 10:02:30 ERROR web GET /orders 500
   2026-03-01 10:03:44 error cache timeout
   ```

2. Keep only the part that you want to count. It is column 4: `| awk '{print $4}'` gives `db`, `web`, `cache`.
3. Count: `| sort | uniq -c | sort -rn`.

The complete command:

```bash
grep -i error logs/app.log | awk '{print $4}' | sort | uniq -c | sort -rn
```

Never write such a line in one go. If the result is wrong, remove steps from the end until
the output is right again. The last step that you removed contains the fault.

## Demo lab

Files are in
[`labs/linux/19-text-tools`](https://github.com/prasaisushant/learn/tree/main/labs/linux/19-text-tools).

1. `./setup.sh`, then `cd ~/lab-text`. Expected: `Lab ready in /home/you/lab-text`.
2. `find . -type f -empty`. Expected: `./data/empty.txt`.
3. `grep -c INFO logs/app.log`. Expected: `4`.
4. `sed '/^#/d' etc/app.conf`. Expected: the settings without the two comment lines.
5. `awk -F, 'NR > 1 {sum += $3} END {print sum}' data/servers.csv`. Expected: `46`.
6. `jq length data/users.json`. Expected: `3`.
7. When you have finished the exercises too, run `./teardown.sh`.

## Exercises

All of them use `~/lab-text`.

**Recall**

1. What is the difference between `find` and `grep`?
2. What does `-v` do in `grep`?
3. Why must `sort` come before `uniq -c`?

**Apply**

4. List all files larger than 1 MiB that were changed more than 7 days ago.
5. Print the names of all servers in Berlin.
6. Show `etc/app.conf` with `127.0.0.1` replaced by `0.0.0.0`, without changing the file.

**Troubleshoot**

7. `grep port etc/app.conf` shows two lines, but you want only the setting `port`. Give two solutions.
8. `sort` puts 16 before 2. Why, and how do you fix it?
9. `find . -name *.log` says "paths must precede expression". What happened?

**Design**

10. How would you delete logs older than 30 days on 50 servers without an accident?
11. When is `awk` better than `cut`?
12. A log file has 20 GB. How do you look at it without loading the server?

<details>
<summary>Solutions</summary>

1. `find` searches for files by name, size, age and so on. `grep` searches for text inside files.
2. It shows the lines that do not match.
3. `uniq` only compares lines that are next to each other.
4. `find . -type f -size +1M -mtime +7`
5. `awk -F, '$4 == "berlin" {print $1}' data/servers.csv`. `grep berlin data/servers.csv | cut -d, -f1` also works here, but it would match `berlin` in any column.
6. `sed 's/127\.0\.0\.1/0.0.0.0/' etc/app.conf`. In a pattern, `.` means any character, and `\.` is a real dot.
7. `grep -w port etc/app.conf`, or `grep '^port' etc/app.conf`.
8. It compares characters, and `1` comes before `2`. Use `sort -n`.
9. The shell replaced `*.log` with several names from the current directory, so `find` received too many arguments. Write `'*.log'`.
10. Use logrotate if you can. If not: print the list first, limit the path and use `-type f`, test on one server, then roll out in steps, and log what was deleted.
11. When the separator is several spaces, or when you need a condition or a sum.
12. `less` opens it without reading it all. Use `tail`, or `grep -m 20` to stop after 20 matches. Better, copy a part to another machine.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `./break.sh` after `./setup.sh`.

**What the user reports:** "`~/lab-text/scripts/report.sh` gives nonsense. `db` appears twice,
the cache error is missing, and the list of old temporary files shows my whole directory.
There are two old `.tmp` files in `cache/`."

The correct output is:

```text
Errors per component:
      1 cache
      3 db
      1 web
Temporary files older than 7 days:
./cache/old data.tmp
./cache/upload.tmp
```

There are four faults.

<details>
<summary>Solution</summary>

1. `grep 'ERROR'` misses the line with `error`. Use `grep -i`.
2. `uniq -c` gets unsorted input, so `db` is counted in two groups. Add `sort` before it.
3. `*.tmp` has no quotes. The shell replaces it with `session.tmp`, the only match in the current directory, so `find` looks for that name only. It is new, so nothing is found. Write `'*.tmp'`.
4. With an empty list, `xargs ls` runs `ls` without names and lists the directory. After fault 3 is fixed, `old data.tmp` is split at the space. `-print0 | xargs -0 -r` solves both.

```bash
grep -i 'error' logs/errors.log | awk '{print $4}' | sort | uniq -c
find . -name '*.tmp' -mtime +7 -print0 | xargs -0 -r ls
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You want all files that end with `.conf`. Which tool do you use?
+ `find`
- `grep`
- `awk`
! `find` looks at names, size and age. `grep` looks inside files.

? You want all files that contain the text `db1`. Which command is right?
- `find . -name db1`
+ `grep -rl db1 .`
- `ls | grep db1`
! `-r` searches all files below the directory, and `-l` prints their names.

? Which `find` condition matches files changed more than 30 days ago? Type it.
= -mtime +30
! `+` means more than, `-` means less than.

? Type the `grep` option that shows the lines that do NOT match.
= -v
= --invert-match
! For example, `grep -v INFO app.log`.

? What does the pattern `^#` find?
- Every line with a `#`
+ Lines that start with `#`
- Lines that end with `#`
! `^` is the start of the line, and `$` is the end.

? You run `sed 's/80/90/' app.conf`. What happens to the file?
- 80 is replaced in the file
+ Nothing, the result is only printed
- The file is deleted
! Only `-i` changes the file.

? What does `awk -F, '{print $2}'` print?
- Line 2
+ Column 2 of a comma-separated file
- The first two columns
! `-F,` sets the separator, and `$2` is the second column.

? Which pipeline counts how often each line appears?
- `uniq -c | sort`
+ `sort | uniq -c`
- `wc -l | sort`
! `uniq` only counts equal lines that are neighbours.

? `sort` prints 1, 10, 2. Which option sorts by number? Type it.
= -n
= --numeric-sort
! Without it, `sort` compares character by character.

? Which command passes file names with spaces safely to `rm`?
- `find . -name '*.tmp' | xargs rm`
+ `find . -name '*.tmp' -print0 | xargs -0 rm`
- `rm $(find . -name '*.tmp')`
! A zero byte separates the names, so spaces do no harm. `find ... -delete` also works.
```

## Common mistakes

- **No quotes around patterns.** The shell changes `*.log` or `$3` before the tool sees it.
- **`sed -i` without a test.** Look at the output first, or keep a copy with `-i.orig`.
- **`grep` finds itself:** `ps aux | grep nginx` also shows the `grep` process. Use `pgrep -a nginx`.
- **`find / ...` without a limit.** It reads every disk. Start in the smallest directory that makes sense, and add `-xdev` to stay on one filesystem.

## In production

- **Containers:** small images may lack `curl`, `jq` or even `find`. Pipe the data out and process it on your machine: `docker exec app cat /etc/app.conf | grep port`.
- **Kubernetes:** `kubectl get pods -o json | jq ...` answers questions that the normal output does not. `kubectl logs POD | grep -i error` is often the first step.
- **Cloud:** the AWS CLI prints JSON, so `jq` helps there too. For large amounts of logs, use the search of your log platform.

## Oral questions

1. *How do you find what fills a disk?* Strong answer: `df`, then `du | sort -h`, then `find -size`, and deleted files that are still open.
2. *How do you count errors per hour in a log?* Strong answer: filter, cut the hour from the time, `sort | uniq -c`, and test each step.
3. *Explain `find ... -print0 | xargs -0`.* Strong answer: names with spaces, the zero byte, and why the simple pipe is dangerous.
4. *How do you change a setting in 100 files safely?* Strong answer: list, preview, backup or version control, one file first, `diff`, and configuration management as the better way.
5. *When do you stop using a pipeline and write a script or program?* Strong answer: when others must read it, when it needs error handling or tests, or when the data has a structure such as JSON.

## Cheat sheet

| Task | Command |
| --- | --- |
| Find by name | `find DIR -name '*.log'` |
| Big files | `find DIR -xdev -type f -size +100M` |
| Changed in the last hour | `find DIR -type f -mmin -60` |
| Search all files | `grep -rn 'text' DIR` |
| Settings without comments | `grep -vE '^#\|^$' FILE` |
| Replace, look first | `sed 's/old/new/g' FILE` |
| Replace in the file, with a copy | `sed -i.orig 's/old/new/g' FILE` |
| Print a column | `awk '{print $2}' FILE` |
| Add up a column | `awk '{s += $2} END {print s}' FILE` |
| Count values | `sort FILE \| uniq -c \| sort -rn` |
| Pack, list, extract | `tar -czf`, `tar -tzf`, `tar -xzf` |
| Copy only changes | `rsync -a SOURCE/ TARGET/` |

## Primary sources

- [GNU findutils manual](https://www.gnu.org/software/findutils/manual/html_mono/find.html)
- [GNU grep manual](https://www.gnu.org/software/grep/manual/grep.html)
- [GNU sed manual](https://www.gnu.org/software/sed/manual/sed.html) and [gawk manual](https://www.gnu.org/software/gawk/manual/gawk.html)
- [jq manual](https://jqlang.org/manual/)
- `man find`, `man grep`, `man xargs`, `man tar`, `man rsync`
