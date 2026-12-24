---
title: "Everyday commands: find, grep, sed, awk"
description: Find files, search inside them, and change, sort and count text, one small step at a time.
sidebar:
  label: "find, grep and text tools"
  order: 1.5
---

*Tested on Ubuntu 26.04.1 LTS: findutils 4.10, GNU grep 3.12, GNU sed 4.9, gawk, uutils
coreutils 0.10, jq 1.8.1, rsync 3.5.2.*

```story
Beans keeps a diary: one file, 400,000 lines.
You want to know what happened last night at 3:14. "I print it for you," offers Mira. That would be about 8,000 pages.
Instead, you type one short command and press Enter. After less than a second, two lines remain. The second one says: `03:19:07 coffee: finished`. "Finished with **what**?" asks Mira.
```

```guess
? How long does `grep` need on a normal computer to search a text of 400,000 lines?
- About a minute
- About ten seconds
+ Less than one second
! And you only need to know one word of the line that you are looking for. This page is about asking the right question. The speed comes for free.
```

## The basics first

All tools on this page do one of four things. If you know which of the four you need, you know the tool:

```cards
eye | Find | Which file? `find`. Which line? `grep`
tool | Cut out | Which column? `awk` or `cut`
gear | Change | Replace a word: `sed`
chart | Count | Put in order and count: `sort`, `uniq -c`, `wc`
```

Most of them work on **lines**. Think of a table on paper. `grep` keeps some rows. `awk` keeps some columns:

```boxes
title grep chooses rows, awk chooses columns
row The file
seg 03:12 | web | gray
seg 03:14 | coffee | gray
seg 03:15 | web | gray
row grep coffee
seg 03:12 | gone | gray
seg 03:14 | coffee, stays | green
seg 03:15 | gone | gray
row awk, second column
seg 03:12 | gone | gray
seg web | stays | green
```

Each tool alone is small. The trick is to put them in a row. One gives its result to the next one:

```scene
title How often did each program write? Four small tools, one answer
f file 0,0.6 "log" "400,000 lines"
a tool 34,0.6 "awk" "one column"
s list 67,0.6 "sort" "equal together"
u chart 100,0.6 "uniq -c" "count"
f>a
a>s
s>u
```

:::tip[First visit?]
Learn `grep` well, then `find`, and the pipe `sort | uniq -c | sort -rn`. With these, you solve most daily questions. The rest of the page is there when a question becomes harder.
:::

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
type along. Some small examples use files with names of one letter, such as `c` or `t`. The lab makes them, too: they are in `~/lab-text-small`.

### find: which files?

```boxes
title A find command is a sentence: where, what, and then what to do
row
seg find | go and look | gray
seg /var/log | where? | blue
seg -name '*.log' | which name? | green | 1.4
seg -mtime +7 | how old? | green
seg -delete | and then? | red
```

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
| `-size +1M`, `-size -1024k` | Larger than 1 MiB, smaller than 1 MiB. For "smaller than", take a small unit: see [the trap](#a-trap-with--size) |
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

```guess
? Somebody types `find . -delete -name '*.tmp'`. What is deleted?
- Only the files that end with .tmp
- Nothing. This is an error
+ Everything in this directory and below
! `find` reads from left to right. It meets `-delete` first and does it, for every file. The question about the name comes too late. The order of the words is the order of the work.
```

**A trap with "or".** `-exec` and `-delete` belong only to the condition directly before them:

```console
$ find . -name '*.tmp' -o -name '*.bak' -print
./b.bak
$ find . \( -name '*.tmp' -o -name '*.bak' \) -print
./b.bak
./a.tmp
```

The first command reads as "`.tmp`, or (`.bak` and print)", so it prints one file only. Brackets keep the two names together. The shell also uses brackets, so write a backslash before each, and spaces around them. With `-delete`, the first form would leave files behind.

**Symbolic links.** `find /srv -type l` lists all of them. `find /srv -xtype l` lists only the **broken** ones, whose target is gone.

**The fast brother: `locate`.** `locate nginx.conf` answers at once, because it does not search the disk. It looks into a list that is rebuilt only from time to time. So it does not know new files, and it still shows deleted ones. `sudo updatedb` refreshes the list. The package is `plocate`. `find` is slower, but it looks at the real tree, now.

**Two old names.** `egrep` is `grep -E`, and `fgrep` is `grep -F` (search for exactly this text, without patterns). Use the forms with the option. The original GNU grep prints a warning for the old names since version 3.8. Ubuntu and Debian have switched this warning off.

**Three small things about `find`.** Without a place, it searches here: `find -name X` is `find . -name X`. The place must come first, or you see `paths must precede expression`. And `-mindepth 1` leaves out the start directory itself. This is important before `-exec rm -rf`, which could otherwise delete it as a whole.

**Where does `locate` get its answers?** From a list that `updatedb` makes once a day. `/etc/updatedb.conf` says what it leaves out: `PRUNEFS` has kinds of filesystems, and `PRUNEPATHS` directories. On a server with large network mounts, `nfs nfs4` must be in `PRUNEFS`, or all servers search through the same storage every night. The package `plocate` brings a timer for it, and `sudo systemctl disable --now plocate-updatedb.timer` switches it off.

#### A trap with `-size`

`find` counts in whole units and rounds **up**. A file with 9,500 bytes needs 10 units of 1 KiB, so for `find` it is "10k". We made three files, with 0, 9,000 and 9,500 bytes:

```console
$ find . -type f -size -10k
./f2
./f0
$ find . -type f -size -1M
./f0
$ find . -type f -size -10240c
./f2
./f0
./f1
```

`-10k` means "less than 10 units", so the file `f1` with 9,500 bytes is missing. `-1M` means "less than 1 unit of 1 MiB", and only an **empty** file has 0 units. Take a small unit for "smaller than": `c` counts bytes. For "larger than", `+1M` does what you expect.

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

**More conditions and other output:**

| You write | Does |
| --- | --- |
| `-perm -0002` | Files that everybody can write |
| `-newer FILE` | Changed later than this file |
| `-path ./cache -prune -o -type f -print` | Does not go into `./cache`. Read it as "if it is `./cache`, cut it off, or else print files" |
| `-xdev` | Stays on this filesystem |
| `-printf '%s %TY-%Tm-%Td %p\n'` | Prints only what you ask for: `%s` size in bytes, `%TY` `%Tm` `%Td` year, month and day of the last change, `%p` path, `\n` new line |

The biggest files of a disk: `sudo find / -xdev -type f -printf '%s %p\n' | sort -rn | head`.

**Several commands for each file.** Start a small shell, and give it the name as an **argument**:

```bash
find . -name '*.log' -exec sh -c 'wc -l "$1" && gzip "$1"' _ {} \;
```

The first word after the text (`_`) becomes `$0`. It is only a filler. The next one, the file name, becomes `$1`. **Never write `{}` into the text itself.** A file with the name `$(rm -rf ~)` would then run as a command, perhaps as root.

**Did it work?** `find` ends with 0, even when a command after `-exec ... \;` has failed. With `-exec ... +`, it ends with another number if a call failed.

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
| `-m 20` | Stops after 20 matches |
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

**Only yes or no.** `grep -q` prints nothing. It only sets the exit code, which is just right for scripts:

```bash
if grep -q '^deploy:' /etc/passwd; then
  echo "The user exists."
fi
```

**`binary file matches`.** The file contains bytes that are no text. `grep` then does not show the lines. `grep -a` treats it as text and shows them.

**Compressed logs.** `zgrep PATTERN file.gz` searches without unpacking, and `zgrep -l PATTERN *.gz` lists the files that match.

**Why does my `tail -f | grep | cut` show nothing?** Programs write line by line to a **terminal**. Into a **pipe**, they collect a big block first, because that is faster. So a filter in the middle holds the lines back. Tell it to send each line at once:

```bash
tail -f app.log | grep --line-buffered ERROR | cut -d' ' -f1
```

`sed` has `-u` for this. For other programs, write `stdbuf -oL` in front.

**Which files do NOT contain it?** `grep -L PATTERN *` prints the names of the files without a match. With `-r`, it searches a whole tree: `grep -rL 'Copyright' src/`.

**Why are the colours gone in a pipe?** Programs ask whether their output is a terminal. If yes, they use colours and columns. If it is a file or a pipe, they do not. This is `--color=auto`. `--color=always` writes the invisible signs for the colours even into a file, and there they disturb. `--color=never` never does. Your own script can ask the same question:

```bash
if [ -t 1 ]; then echo "a human is looking"; fi     # 1 is the standard output
```

**More options of `grep`:**

| Option | Meaning |
| --- | --- |
| `-r --include='*.py'` | Search only in these files. `--exclude-dir=.git` leaves out a directory |
| `-x` | The pattern must fit the **whole** line |
| `-h`, `-H` | Never, or always, print the name of the file in front. Without them, it appears only with several files |
| `-e one -e two` | Several patterns. (Or `-E 'one\|two'`) |
| `-f FILE` | Take the patterns from a file. An empty line in it fits **everything** |

**`grep -q` in a pipe.** It ends at the first hit and closes the pipe. The program in front of it may then die with SIGPIPE (141). With `set -o pipefail`, the test is then "false", although the word was found. Safer in scripts: `cmd | grep WORD > /dev/null`.

#### Patterns

A pattern is a description of a person whom you have never seen: "tall, red hat, starts with M". You describe the line, and `grep` finds everybody who fits:

```boxes
title Read a pattern one sign after the other: ^ERROR.*card$
row
seg ^ | the line begins | orange
seg ERROR | exactly this | blue
seg .* | then anything | gray
seg card | exactly this | blue
seg $ | the line ends | orange
```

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

**Names for groups of characters:**

| In brackets | Matches |
| --- | --- |
| `[[:space:]]` | Spaces, tabs and other empty signs |
| `[[:digit:]]` | Digits |
| `[[:alpha:]]`, `[[:upper:]]` | Letters, capital letters |

This line removes the empty space at the beginning and at the end of each line:

```bash
sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//' file
```

**Search for a tab.** `grep '\t'` does not find it, because normal patterns do not know `\t`. Take `grep $'\t' FILE` (Bash makes the tab) or `grep -P '\t' FILE`. The same is true for `\d` (a digit): only `grep -P` knows it. `[0-9]` works everywhere.

#### Extended patterns: repeat and group

With `-E`, you get more signs. They are the same in `grep -E`, `sed -E`, `awk` and most programming languages:

| Sign | Means | Example |
| --- | --- | --- |
| `+` | The sign before it, once or more | `[0-9]+` is a number |
| `?` | Once or not at all | `https?` finds `http` and `https` |
| `{2}`, `{1,3}` | Exactly 2 times, 1 to 3 times | `[0-9]{1,3}` |
| `( )` | A group. Signs after it count for all of it | `(ab)+` |
| `\` | The next sign has no special meaning | `\.` is a real point |

```console
$ cat lg
id=42 time=350ms
id=7 time=1200ms
$ grep -oE 'time=[0-9]+' lg
time=350
time=1200
$ grep -E '^id=[0-9]{2} ' lg
id=42 time=350ms
```

Read `^id=[0-9]{2} ` from left to right: at the start of the line, `id=`, then exactly two digits, then a space.

**Build a pattern slowly.** Begin with a part that surely matches, look at the result, and add one sign at a time. `10.0.0.1` as a pattern also finds `10x0y0z1`, because a point means any character. Write `10\.0\.0\.1`, or use `grep -F`.

**The trap: `+` and `*` are greedy.** You want the word between the quotes:

```console
$ cat g
user="amy" role="admin"
$ grep -oE '"(.+)"' g
"amy" role="admin"
```

Why so much? `.+` means "any characters", and a quote is a character too. `+` takes **as many as possible**, so it goes to the **last** quote in the line. This is called **greedy**. Two ways to stop at the first one:

```console
$ grep -oE '"[^"]*"' g
"amy"
"admin"
$ grep -oP '".+?"' g
"amy"
"admin"
```

1. `[^"]*` means "any characters, but no quote". So it must end before the next quote. This works everywhere and is the better habit.
2. `.+?` is the **lazy** form: as few as possible. It is not a part of `-E`. `-P` switches to the patterns of the language Perl, which know it.

`-o` prints only what matched, each on its own line. For only the first one, add `| head -1`.

```fact
The name `grep` was once a command in an old editor.
There, `g/re/p` meant: "**g**lobally, look for the **r**egular **e**xpression, and **p**rint the lines." People used it so often that it became a program of its own, in 1973.
```

**Match it, but do not print it.** With `-oP`, `\K` throws away everything that was matched before it: `grep -oP 'user=\K\S+'` prints only `amy` from `user=amy`. `(?<=user=)\S+` does the same: it means "there must be `user=` in front".

**Find a word that stands there twice.** `\1` means "the same text as in the first bracket". It also works inside the search:

```console
$ echo 'the the cat' | grep -oE '\b(\w+) \1\b'
the the
```

`\w` is a letter, a digit or `_`, and `\b` is the border of a word.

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

```scene
title sed shows the change. Only -i writes it into the file
f file 0,0.6 "app.conf" "port = 8080"
s tool 50,0.6 "sed"
t tv 100,0 "Screen" "port = 9000"
b file 100,1.3 "app.conf.orig" "the old version"
step Without `-i`, the new text only goes to the screen. The file has not changed. | f>s "read" blue ; s>t "9000" green | hi t
step With `-i.orig`, the old version is kept under a new name first. | s>b "keep" orange | hi b
step Then the new text takes the place of the file. If something is wrong, you still have the old one. | s>f "9000" green | hi f
```

Two more uses: `sed -n '2,3p' FILE` prints lines 2 to 3, and `sed '/^#/d' FILE` leaves out
the comment lines.

**From one pattern to another.** You can give `sed` two patterns with a comma. It takes the lines from the first one to the second one, both included. This cuts the certificates out of a file that also has other text:

```console
$ sed -n '/BEGIN CERT/,/END CERT/p' b.pem
-----BEGIN CERT-----
AAA
-----END CERT-----
-----BEGIN CERT-----
BBB
-----END CERT-----
```

`-n` prints nothing by itself, and `p` prints the chosen lines. After the first end, `sed` looks for the next beginning, so you get **every** block. If the end is missing, it goes on to the end of the file. This is also good for logs: `sed -n '/10:00:/,/10:05:/p' app.log`.

**`&` is what was found.** You do not have to write it again. This puts a `#` in front of a line:

```console
$ sed 's/^PermitRootLogin/#&/' s.conf
Port 22
#PermitRootLogin yes
```

**Groups can be used again.** What the first pair of brackets found is `\1`, and the second is `\2`:

```console
$ sed -E 's/id=([0-9]+) time=([0-9]+)ms/\2 \1/' lg
350 42
1200 7
```

We took the two numbers out of each line and turned their order around. This is how you make a table from a log.

**Add whole lines.** `a` adds a line **after** each match, and `i` **before** it:

```bash
sed '/^\[server\]/a port = 8080' app.conf      # after
sed '/^\[server\]/i # changed by Mia' app.conf  # before
```

With `-i` in front, `sed` changes the file itself.

**Turn it around.** `!` means "not": `sed '/^#/!d'` deletes every line that does **not** begin with `#`. Only the comments remain.

**On a Mac, `sed` is another program.** macOS and the BSD systems have their own versions of `sed`, `date`, `ls` and others, with other options than the GNU tools on Linux. There, `sed -i` needs a value behind it: `sed -i '' 's/a/b/' file`. On Linux the same line fails. If a guide from the web does not work, trust the manual page of the machine in front of you.

**The last line** has the address `$`. `sed '$d' file` leaves it out, and `sed -n '$p' file` prints only this one.

**Only the second match.** A number at the end chooses which match in each line is replaced: `echo a-b-c | sed 's/-/:/2'` prints `a-b:c`.

**Print only the lines in which something was replaced:** `sed -n 's/.*id=\([0-9]*\).*/\1/p' FILE`. `-n` prints nothing by itself, and the `p` at the end prints only where the replacement worked. Without the two, all other lines also come out, unchanged.

**In a container, `sed -i` on `/etc/hosts` fails** with `Device or resource busy`. `sed -i` writes a new file and renames it, but this file is mounted from outside. Write into the old file instead: `cat new > /etc/hosts`.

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

`sum += $3` means `sum = sum + $3`: add column 3 to what you have. In the same way, `n++` adds one.

**Sums for each name.** This is the most useful awk program. The file `c` has names and numbers:

```console
$ cat c
web 10
db 5
web 7
$ awk '{sum[$1] += $2} END {for (k in sum) print k, sum[k]}' c
web 17
db 5
```

1. `sum` is a table. `sum[$1]` is the entry with the name from column 1.
2. For each line, column 2 is added to this entry.
3. At the end, `for (k in sum)` goes through all names. The order is random, so add `| sort` if it matters.

You can answer real questions with it: bytes per address from a web log, or memory per user from `ps`:
`ps -eo user,rss | awk 'NR>1 {s[$1]+=$2} END {for (u in s) print s[u], u}' | sort -rn`. (`rss` is the memory of a process, in KiB, so the result is in KiB, too.)

| More | Does |
| --- | --- |
| `awk '/web/ {n++} END {print n}'` | Counts lines that match a pattern |
| `awk '$3 ~ /^10\./'` | Column 3 begins with `10.` |
| `awk '{printf "%-6s %5d\n", $1, $2}'` | Output in columns. `%-6s` is text with 6 places from the left, and `%5d` a number with 5 places from the right |
| `awk 'NR==5'`, `awk 'NF==0'` | Line 5, empty lines |

**A value from the shell.** `awk` does not know the variables of the shell. Hand them over with `-v`:

```bash
limit=80
awk -v limit="$limit" '$3 > limit' data.txt
```

Inside `awk`, a variable has **no** `$`. `$limit` would mean "the field with the number 80".

**Numbers with a sign behind them.** `91%` is text for `awk`, and text is compared like words in a dictionary. `+0` turns it into a number:

```bash
df -P | awk 'NR>1 && $5+0 > 80 {print $6, $5}'
```

This lists all filesystems that are more than 80% full. `NR>1` skips the headline.

**The separator of the output.** `-F:` sets only the separator for reading. As soon as you change a field, `awk` builds the line again, with spaces. `OFS` is the separator for the output:

```bash
awk 'BEGIN{FS=OFS=":"} $1=="mia"{$7="/bin/zsh"} {print}' passwd.copy
```

**Remove doubles without sorting.** This famous line prints each line only the first time:

```console
$ printf 'a\nb\na\nc\n' | awk '!seen[$0]++'
a
b
c
```

`seen` is a table that counts each line. The first time, the count is 0. `!0` means "true", so the line is printed. After that it is 1, and "not 1" is false.

**Two files at once.** `NR` counts all lines, and `FNR` starts again for each file. So `NR==FNR` is true only in the first file:

```bash
awk 'NR==FNR {ok[$1]; next} $1 in ok' allowed.txt all.txt
```

The first part puts the names of `allowed.txt` into a table, and `next` goes to the next line. The second part prints the lines of `all.txt` whose first field is in the table. A trap: if the first file is empty, the condition is true for the second one.

**With or without a comma.** `print $2, $1` puts a space between the two. `print $2 $1` glues them together: `berlinanna`.

**Several separators.** `-F` takes a pattern. `-F'[:=]'` cuts at `:` and at `=`. A field that does not exist is simply empty.

**An average.** Add up, and divide by the number of lines at the end:

```bash
awk '{s += $1} END {if (NR) print s/NR}' numbers.txt
```

`if (NR)` means "only if there was at least one line". Without it, an empty file gives `fatal: division by zero attempted`.

**`=` or `==`?** `==` compares, and `=` **sets** a value. `awk '$1="x"'` therefore writes `x` into the first field of **every** line and prints them all.

**One file for each name.** `awk` can write files itself:

```bash
awk '{print > ($1 ".log")}' all.txt
```

Each line goes into a file with the name of its first field. An old file with this name is emptied at the first write. After that, `awk` adds to it.

**Columns with tabs or commas.** Without `-F`, awk cuts at each run of spaces and tabs. Then an empty field disappears, and a field with a space falls into two. For columns with tabs, write `awk -F'\t'`. For CSV files, `-F,` is right only in simple cases, because it also cuts inside of `"Smith, John"`. Use a program that knows CSV: `mlr`, `csvkit`, Python, or `gawk --csv` from version 5.3 on.

### sort, uniq, cut, tr, wc

```guess
? A list contains: tea, latte, tea. What does `uniq -c` print, if you forget `sort` before it?
- 2 tea, 1 latte
+ 1 tea, 1 latte, 1 tea
- An error
! `uniq` compares each line only with the line directly before it. It has no memory for older ones. This is why `sort` nearly always stands in front of it.
```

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

`-t,` sets the separator, and `-n` compares numbers. `-k3` means "from column 3 **to the end of the line**". For column 3 only, write `-k3,3`. You need this form to sort by two columns:

```console
$ sort -t, -k2,2 -k3,3n s.csv
cache2,cache,2
cache1,cache,8
db1,db,16
web2,web,2
web1,web,4
```

First by column 2 as text, and inside each group by column 3 as a number (`n`).

| Command | What it does |
| --- | --- |
| `sort -h` | Sorts sizes such as `10K`, `2M`: `du -sh * \| sort -h` (`du -sh` prints the size of each directory, see [Files](/linux/02-files/)) |
| `sort -u` | Sorts and removes repeated lines |
| `wc -l` | Counts lines. `-w` counts words, `-c` bytes |
| `tr a-z A-Z` | Changes letters to upper case |
| `tr , '\n'` | Turns each comma into a new line |
| `tr -s ' '` | Turns several spaces into one |

**The other ways of `uniq`.** In a sorted list, `uniq -u` prints only the lines that occur **once**. `uniq -d` prints one copy of each line that occurs **several times**.

**Sort a file that is bigger than the memory.** `sort` can do that. It writes sorted pieces to `/tmp` and puts them together at the end. If `/tmp` is too small, name another place: `sort -T /srv/tmp big.log`. `-S 8G` allows more memory, and `--parallel=4` uses four CPUs.

**More for `cut`:**

| Option | Takes |
| --- | --- |
| `-f1,3` | Fields 1 and 3 |
| `-f2-` | From field 2 to the end |
| `-f-3` | From the beginning to field 3 |
| `-c1-10` | The first ten characters |

`cut` never changes the order. `-f3,1` prints field 1 first and then 3. To turn them around, use `awk '{print $3, $1}'`.

**Delete characters.** `tr -d` removes them. This repairs a text file from Windows: `tr -d '\r' < win.txt > clean.txt`. `tr` knows no file names, so give it the file with `<`.

**Three traps.** `sort -u -k1,1` compares only column 1, and throws away lines that differ later. `cut` prints a line without the separator completely (`-s` leaves it out). And `wc -m` of the GNU tools counts letters by the language setting: with `LC_ALL=C`, `ü` counts as two. (The new `wc` of Ubuntu 26.04 counted it as one in our test, with each setting.)

### xargs: from a list to a command

```scene
title xargs turns lines into arguments
f eye 0,0.6 "find" "prints names"
x pipe 50,0.6 "xargs" "collects them"
r gear 100,0.6 "rm a.tmp b.tmp" "gets arguments"
f>x "a.tmp, b.tmp" blue
x>r "in one line" green
```

Some commands, such as `rm` or `ls`, do not read a list from a pipe. They want names as
arguments. `xargs` translates:

```console
$ echo 'web1 web2 db1' | xargs -n1 echo check
check web1
check web2
check db1
```

`-n1` means one name for each run, so `echo check` ran three times. Without it, `xargs` puts as many names as possible into one run: `check web1 web2 db1`. If the name must stand in the middle of the command, use `-I{}`: `xargs -I{} cp {} /backup/` replaces `{}` with the name.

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

**Several at the same time.** `-P 4` runs up to four commands side by side. `gzip` uses only one CPU, so this uses four:

```bash
find logs -name '*.log' -print0 | xargs -0 -P 4 -n 1 gzip
```

The same trick asks many servers at once: `xargs -P 5 -I{} ssh -n {} uptime < hosts.txt`.

**`unmatched single quote`.** Without `-0`, `xargs` also treats quotes and backslashes in the names as special signs. A file such as `mia's list` then breaks the command. One more reason for `-print0` and `-0`.

**Ask first.** `xargs -p` shows each command and waits for your `y`. (`-t` only shows it.)

**What if one of them fails?** `xargs` goes on with the others. At the end, its own exit code is 123 if a command ended with an error (1 to 125). It does not tell you which one. Three things make it stop at once: a command ends with 255, a command is killed by a signal (`xargs` then ends with 125), or the command is not found (127).

**Long lists.** If the list is long, `xargs` starts the command **several times**. For `tar -c`, this is bad: each start overwrites the archive of the one before. Let `tar` read the list itself: `find . -name '*.log' -print0 | tar --null -T - -czf logs.tar.gz`.

`xargs -d '\n'` cuts only at the end of each line. Then spaces and quotes in a line do no harm.

### column, comm, paste, split, xxd

Five small tools that save time:

**column** makes a table from words of different length:

```console
$ column -t t
web1       10.0.0.1   up
database2  10.0.0.22  down
```

**comm** compares two **sorted** lists. `l1` contains a, b, c, and `l2` contains b, c, d:

```console
$ comm l1 l2
a
		b
		c
	d
```

Column 1 is only in the first file, column 2 only in the second, and column 3 in both. An option hides columns: `comm -23` leaves only column 1. So "which servers are in the inventory, but not in the monitoring?" is
`comm -23 <(sort inventory) <(sort monitoring)`. The form `<( )` gives the output of a command as if it were a file.

**paste** puts files next to each other, and `paste -sd, l1` makes one line `a,b,c` from many.

**split** cuts a large file into pieces: `split -l 1000 big.txt part.` makes `part.aa`, `part.ab` and so on with 1000 lines each. `cat part.* > big.txt` puts them together again.

**xxd** shows the real bytes. Use it when a file looks correct and a program still complains:

```console
$ echo hi | xxd
00000000: 6869 0a                                  hi.
```

On the left is the position, then the bytes in hexadecimal, then the text. `0a` is the end of the line. `0d0a` would be a Windows line ending.

`comm` (and its relative `join`) needs **sorted** files. Otherwise the result is wrong, and it warns `file 1 is not in sorted order`. Sort them first: `comm <(sort a) <(sort b)`.

**Cut a file by size.** Some USB sticks have the old filesystem FAT32. A file there must be smaller than 4 GiB. `split -b 3G big.img part.` makes pieces of 3 GiB, and `cat part.* > big.img` puts them together again.

**Numbers in front of the lines.** `nl FILE` numbers only the lines with text. `nl -ba FILE` and `cat -n FILE` number all.

**`od`: like `xxd`, but on every machine.** It shows the bytes of a file:

```console
$ od -An -tx1 u8.txt
 67 72 c3 bc 6e 0a
$ od -c u8.txt
0000000   g   r 303 274   n  \n
0000006
```

`-An` leaves out the positions, and `-tx1` means "hexadecimal, one byte each". `-c` shows letters where it can. The `ü` needs two bytes here, `c3 bc`, and `0a` is the end of the line.

**Two files side by side.** `sdiff -s A B` shows only the lines that differ. In the middle, `|` means changed, `<` only left, and `>` only right.

### diff, tar, rsync, curl, jq

**diff** shows what changed between two files:

```console
$ diff -u o1 o2
--- o1	2026-12-23 03:15:20.205023606 +0000
+++ o2	2026-12-23 03:15:20.205023606 +0000
@@ -1,3 +1,4 @@
-port = 80
+port = 8080
 host = a
 user = x
+mode = b
```

| Part | Meaning |
| --- | --- |
| `--- o1`, `+++ o2` | The old and the new file |
| `@@ -1,3 +1,4 @@` | This part begins in line 1 and has 3 lines in the old file, and 4 lines in the new one |
| `-` | Only in the old file: removed |
| `+` | Only in the new file: added |
| A space | The same in both, shown so that you find the place |

A changed line appears as one removed and one added line. `git diff` uses the same format. `diff -r dir1 dir2` compares whole directories.

Without `-u`, you see an older format: `1c1` means that line 1 was **c**hanged into line 1, `3a4` that after line 3 a line was **a**dded, and `5d4` that line 5 was **d**eleted. `<` is the old file, and `>` the new one.

**Compare the output of two commands.** `diff` wants two files. With `<(COMMAND)`, you do not need to create them:

```console
$ diff <(sort a.txt) <(sort b.txt)
2c2
< b
---
> c
```

This is **process substitution**. What does `diff` really get? Ask `echo`:

```console
$ echo <(sort a.txt)
/dev/fd/63
```

It gets the **name of a file**. The shell starts `sort`, connects its output to a pipe, and puts the name of this pipe into the line. `diff` opens it like any file. So this works with every program that wants a file name. It is a function of Bash, not of `sh`. A common use: `diff <(ssh web1 cat /etc/app.conf) <(ssh web2 cat /etc/app.conf)`.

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

With `-v`, tar prints details as in `ls -l`: mode, owner, size, date and name. Other kinds of compression: `-j` is bzip2, `-J` is xz (small and slow), and `--zstd` is fast and good. When you extract, `tar -xf` finds out by itself.

**Which compression?** We packed the same 40 MB of documents and programs. The machine is slow, so compare only the relation:

| Command | Size | Time to pack | Time to unpack |
| --- | --- | --- | --- |
| `gzip` | 11.9 MB | 3.5 s | 1.5 s |
| `zstd` | 10.1 MB | **2.3 s** | **0.9 s** |
| `xz` | 8.6 MB | 46 s | 1.4 s |
| `zstd -19` | **8.3 MB** | 88 s | 0.8 s |

Read it like this: small costs time, and you pay it when you **pack**.

- **A backup every night, 500 GB:** you pack every day and unpack almost never. Take `zstd`. It was faster and smaller than gzip. `zstd -T0` uses all CPUs.
- **A file that you pack once, and thousands of people download:** size counts, and the time to pack does not. Take `xz` or `zstd -19`.
- **You do not know what the other side has:** `gzip`. It is everywhere.

Pictures, videos and files that are already compressed do not get smaller. Do not waste time on them.

**An archive from a stranger is dangerous.** Never unpack it as root. What can be in it?

| Danger | What happens |
| --- | --- |
| Paths with `../`, or paths that begin with `/` | Files land outside of your directory, for example in `/etc/cron.d` |
| A link that points to another place, and then a file "in" this link | The same in a hidden way |
| Existing files | They are overwritten without a question |
| Owners and set-UID bits | A program with the set-UID bit runs with the rights of its **owner**, whoever starts it ([Permissions](/linux/03-permissions/#special-bits)). As root, `tar` keeps owner and bit. Then a program in your directory gives root rights to everybody |
| A small archive with 1000 GB of zeros | The disk is full |

GNU `tar` stops the first kind by itself. We built such an archive:

```console
$ tar -xvf evil.tar -C out
tar: Removing leading `../' from member names
tar: ../d/f: Member name contains '..'
tar: Removing leading `/' from member names
/etc/hostname
tar: Exiting with failure status due to previous errors
```

It refused the first file and put the second one into `out/etc/hostname`, not into the real `/etc`. Other programs are not always so careful. The set-UID bit is different. The same archive, unpacked first as root and then as a normal user:

```console
$ sudo tar -xf suid.tar -C out; ls -l out/five
-rwsr-xr-x 1 root root 10 Dec 23 05:24 out/five
$ rm -f out/five; tar -xf suid.tar -C out; ls -l out/five
-rwxr-xr-x 1 student student 10 Dec 23 05:24 out/five
```

See the `s` and the owner `root` in the first case. As a normal user, both are gone. So: list it first (`tar -tvf`), make a new empty directory, and unpack it there as a **normal user**. For a really suspicious file, use a virtual machine that you delete afterwards.

**rsync** copies only what is different, on one machine or over SSH:

```bash
rsync -an etc/ copy/               # -n: only show what would happen
rsync -a etc/ copy/                # copy
rsync -a etc/ user@host:/backup/   # to another machine
```

The `/` at the end of the source matters. `etc/` copies the **contents**. `etc` copies the
directory itself, so you get `copy/etc`.

`--delete` also removes files from the target that are not in the source. So **always test with `-n` first**. `-i` shows the reason for each file:

```console
$ rsync -avin --delete src/ dst/
sending incremental file list
*deleting   z
>f+++++++++ a
>f+++++++++ b

sent 93 bytes  received 30 bytes  82.00 bytes/sec
total size is 4  speedup is 0.03 (DRY RUN)
```

`-a` keeps permissions, times and links, `-v` prints each file, `-i` adds the code in front, and `-n` only pretends. `sending incremental file list` just says that the work begins. The last lines count the bytes that went over the network.

| Part | Meaning |
| --- | --- |
| `*deleting` | This file would be deleted in the target |
| `>f` | A file goes to the target. `cd` is a directory that is created |
| `+++++++++` | It is new. For a changed file, letters show what differs: `s` size, `t` time, `p` permissions, `o` owner, `g` group |
| `sent`, `received` | Bytes over the network |
| `speedup` | Total size divided by what was sent. A high number means that rsync saved much |
| `DRY RUN` | Nothing was changed |

`-a` stands for "archive": with subdirectories, links, permissions, times, owner and group. `-z` compresses on the way, `-P` shows the progress and continues a broken transfer, and `--exclude '*.tmp'` leaves files out.

**curl** requests a web address. You need four words for it. A **client** (curl or a browser) asks, and a **server** answers. In `http://127.0.0.1:8077/t`, `127.0.0.1` is the machine, `8077` is the **port**, the number of one service on this machine, and `/t` is the path of what you want. **Headers** are lines `Name: value` that come before the content, for example its type and size.

| Command | What it does |
| --- | --- |
| `curl URL` | Prints the content |
| `curl -I URL` | Prints only the headers |
| `curl -v URL` | Shows the connection in detail |
| `curl -fsSL -o FILE URL` | Downloads to a file. `-f` fails on an HTTP error, `-s` shows no progress, `-S` still shows errors, `-L` follows a redirect, `-o` names the file |

`curl -v` shows the whole conversation (shortened):

```console
$ curl -v http://127.0.0.1:8077/t
*   Trying 127.0.0.1:8077...
* Established connection to 127.0.0.1 (127.0.0.1 port 8077) from 127.0.0.1 port 43882
> GET /t HTTP/1.1
> Host: 127.0.0.1:8077
> User-Agent: curl/8.18.0
> Accept: */*
>
< HTTP/1.0 200 OK
< Server: SimpleHTTP/0.6 Python/3.14.4
< Content-type: application/octet-stream
< Content-Length: 42
< Last-Modified: Wed, 23 Dec 2026 03:15:17 GMT
<
web1 10.0.0.1 up
database2 10.0.0.22 down
```

| Sign | Meaning |
| --- | --- |
| `*` | What curl does itself: name, connection, certificate |
| `>` | What it sends: the method (`GET`), the path, and headers |
| `<` | What comes back: the **status code**, headers, then an empty line and the content |

| Code | Meaning |
| --- | --- |
| 200 | OK |
| 301, 302 | Go to another address, in the header `Location` |
| 400, 401, 403, 404 | Your mistake: bad request, not logged in, not allowed, not found |
| 500, 502, 503, 504 | A fault of the server: error in the program, bad answer from behind, not available, no answer in time |

More options: `-X POST -d 'a=1'` sends data, `-H 'Name: value'` adds a header, `-u USER` logs in, and `-k` ignores a wrong certificate. Use `-k` only for a test.

**jq** reads JSON, a text form for data that most APIs (programs that answer other programs) return. `[ ]` is a list, `{ }` is an object, and an object has fields with a name and a value:

```json
[
  {"name": "mia", "role": "admin", "active": true},
  {"name": "leo", "role": "user", "active": false},
  {"name": "sam", "role": "user", "active": true}
]
```

This is `data/users.json`: a list with three objects.

```console
$ jq -r '.[].name' data/users.json
mia
leo
sam
$ jq -r '.[] | select(.active) | .name' data/users.json
mia
sam
```

Read the second one from left to right. The `|` inside the quotes is a pipe of `jq`, not of the shell:

1. `.[]` takes each object out of the list, one after the other.
2. `select(.active)` lets only those through whose field `active` is `true`.
3. `.name` prints this field of what is left.

**The list is often inside an object.** Many APIs answer like this:

```console
$ cat j
{"items":[{"name":"web1","state":"running","ip":"10.0.0.4"},{"name":"web2","state":"stopped","ip":"10.0.0.5"}]}
$ jq -r '.items[] | select(.state == "running") | .ip' j
10.0.0.4
$ jq -r '.items[] | [.name, .state] | @tsv' j
web1	running
web2	stopped
```

1. `.items` goes to the field with the list, and `[]` takes its objects out one by one. If the outer brackets are `{ }`, begin with the name of a field. If they are `[ ]`, begin with `.[]`.
2. `==` compares. A text must be in **double** quotes, and that is why the whole filter is in single quotes.
3. `[.name, .state]` builds a new small list, and `@tsv` prints it as a line with tabs. `column -t` makes a nice table of it.

Why not `grep` and `cut`? JSON has no fixed lines. Today, the answer is one long line, and tomorrow, the same data is on fifty lines, or the fields are in another order. For `jq`, all of these are the same. A command with `cut` breaks, and often it gives a wrong value without an error.

`-r` prints plain text without quotes. `jq length FILE` counts the items in a list, here `3`. `jq .` prints any JSON nicely. Install it with `sudo apt install jq` if it is missing.

**The exit code of `diff`** is useful in scripts: 0 means equal, 1 means different, and 2 means an error, for example a missing file.

#### More about compressed files

`gzip file` **replaces** the file: `file` is gone, and `file.gz` is there. `gzip -k` keeps the original. `gunzip file.gz` (or `gzip -d`) unpacks.

You can work with such a file without unpacking it:

| Command | Does the same as |
| --- | --- |
| `zcat f.gz` | `cat` |
| `zless f.gz` | `less` |
| `zgrep WORD f.gz` | `grep` |

To change something inside, let it run through a pipe into a new file:

```bash
zcat dump.gz | sed 's/oldname/newname/g' | gzip > new.gz
```

**One file: `bzip2`, `xz`, `zstd`.** They all work like `gzip`. The original disappears, if you do not say `-k` (*keep*):

```console
$ bzip2 -k n
$ xz -k n
$ zstd -q -k n
$ ls -l n*
-rw-rw-r-- 1 student student 3893 Dec 23 16:45 n
-rw-rw-r-- 1 student student  918 Dec 23 16:45 n.bz2
-rw-rw-r-- 1 student student  568 Dec 23 16:45 n.xz
-rw-rw-r-- 1 student student 1725 Dec 23 16:45 n.zst
```

(`zstd` always keeps the original. `-q` is quiet.) Each family has the same helpers:

| | gzip | bzip2 | xz | zstd |
| --- | --- | --- | --- | --- |
| Unpack | `gunzip` | `bunzip2` | `unxz` | `unzstd` |
| Only print | `zcat` | `bzcat` | `xzcat` | `zstdcat` |
| Search in it | `zgrep` | `bzgrep` | `xzgrep` | `zstdgrep` |
| Read page by page | `zless` | `bzless` | `xzless` | `zstdless` |

**A zip file from a Windows user.** `zip` packs **and** compresses in one step. The packages are `zip` and `unzip`:

```console
$ zip -r site.zip site
  adding: site/ (stored 0%)
  adding: site/a.txt (stored 0%)
  adding: site/index.html (stored 0%)
$ unzip -l site.zip
Archive:  site.zip
  Length      Date    Time    Name
---------  ---------- -----   ----
        0  2026-12-23 16:45   site/
        2  2026-12-23 16:45   site/a.txt
        3  2026-12-23 16:45   site/index.html
---------                     -------
        5                     3 files
$ unzip -q site.zip -d out
```

| Option | Meaning |
| --- | --- |
| `zip -r` | With all directories below. Without it, the archive holds only an empty directory |
| `unzip -l` | Only list. **Always look first**: some archives have no directory of their own and spread their files everywhere |
| `unzip -d out` | Unpack into the directory `out` |
| `unzip -t` | Test whether the archive is whole |
| `(stored 0%)` | Too small to compress |

For a backup of a Linux system, take `tar`. It knows owners, links and special files better.

**A `.7z` file.** The package is `7zip` (older: `p7zip-full`). `7z l FILE` lists, `7z t FILE` tests, `7z x FILE` unpacks, and `7z a new.7z DIR` packs. Take `x`, not `e`: `e` throws all files into one directory. It does not store the owners of Linux.

#### More about tar

**Leave something out, and store short paths:**

```bash
tar -czf app.tgz --exclude='app/cache' --exclude='*.log' -C /srv app
```

`-C /srv` means: go to `/srv` first. The names in the archive then begin with `app/`, not with `srv/app/`.

**Take out one single file.** Name it exactly as `tar -t` shows it:

```bash
tar -xzf backup.tgz -C /tmp etc/nginx/nginx.conf
```

**Copy a tree through a pipe.** As the name of the archive, `-` means "the standard output" when you pack, and "the standard input" when you unpack. So no archive ever lies on a disk:

```bash
tar -czf - /srv/app | ssh backup1 'tar -xzf - -C /restore'
```

**What plain `tar` forgets.** ACLs, SELinux labels and capabilities are extra notes on a file. Ask for them, when you pack **and** when you unpack:

```bash
tar --acls --selinux --xattrs --xattrs-include='*' -cpzf full.tgz /srv
```

**Who owns the files after a rescue?** `tar` stores the names of the owners. When root unpacks, it looks up each name in the running system. In a rescue system, `postgres` may have another number or not exist. `--numeric-owner` takes the stored numbers instead.

**When something is wrong:**

- `gzip -t file.tgz` tests an archive quickly.
- A cut-off archive is not lost. Everything before the cut can still be unpacked. Only the last file is incomplete.
- `file changed as we read it` with exit code 1: somebody wrote to a file while `tar` read it. For a log this does not matter. For a database the copy is worthless, so use its own backup tool or a snapshot. Exit code 2 is a real error.

**Everything is in one directory that you do not want.** An archive often begins with `tool-1.4/`. `--strip-components=1` cuts off the first part of each path. (The directory after `-C` must exist.)

```bash
sudo tar -xzf tool-1.4.tgz -C /opt/tool --strip-components=1
```

**Strange owners after unpacking as root.** Root keeps the owners that are stored in the archive, even if they mean nothing here. With `--no-same-owner`, the files belong to root.

**Has something changed since the backup?** `tar -df backup.tgz` compares the archive with the disk and prints lines such as `Size differs`. Start it in the same directory in which the archive was made.

| Question | Answer |
| --- | --- |
| Why does `tar -cfz x.tar.gz DIR` make a file named `z`? | `f` takes what comes directly after it. So `f` must be the **last** letter: `-czf` |
| How do I unpack without destroying newer files? | `--skip-old-files` leaves all existing files alone. `--keep-newer-files` leaves those that are newer |
| Can I add something to an archive? | `tar -rf a.tar FILE`, but only when it is **not** compressed. So compress at the end |
| What about symbolic links? | `tar` stores the link, not the target. `-h` packs the target instead. After unpacking, the links are then real files |
| `Unexpected EOF in archive`? | The archive is cut off: the disk was full, or the copy was broken off. Copy it again, and test with `gzip -t` |

**Compress and encrypt:** first compress, then encrypt. Encrypted data looks like noise, and noise cannot be made smaller: `tar -czf - DIR | gpg -c -o DIR.tgz.gpg`.

#### More about rsync

**What `-a` does not copy.** Its name is *archive*, but some things are missing:

| Option | Also keeps |
| --- | --- |
| `-H` | Hard links. Without it, each name becomes a full copy |
| `-A` | ACLs |
| `-X` | Extended attributes: SELinux labels, capabilities |
| `-S` | Holes in sparse files |
| `--numeric-ids` | The numbers of the owners instead of their names |

So a complete move of a disk is `rsync -aHAXS --numeric-ids OLD/ NEW/`. Run it once while the programs still work. Then stop them, and run it again with `--delete`. The second run is short, because only the changes are left.

**How does it decide what to copy?** If size and time are equal, it skips the file. A change that keeps both is missed. `-c` compares the content, but it must read every file completely, on both sides.

**Another port or key** goes to ssh with `-e`:

```bash
rsync -a -e 'ssh -p 2222 -i ~/.ssh/backup_key' /srv/data/ bk@backup1:/srv/data/
```

**A backup for each day that looks complete.** With `--link-dest`, files that did not change become hard links to the backup of yesterday:

```bash
rsync -a --delete --link-dest=/backup/monday /srv/data/ /backup/tuesday/
```

Every day looks like a full copy, but costs only the changes. The price: all days share **one** real copy of each file. If this copy is damaged, it is damaged in all of them. So you still need a second disk.

**Three details.** In `--exclude=/logs/`, the first `/` means the top of the copied tree, not the root of the system. Excluded files at the target are safe from `--delete`, unless you add `--delete-excluded`. And only over a network does `rsync` send just the changed parts of a file. On one machine it copies whole files: to find the changes, it must read both files completely, so a simple copy is faster there. `--inplace` writes into the existing file instead of a new one; this saves space, but until the end the file is half old and half new. It also helps if the target makes snapshots: only the changed blocks are new, and the snapshots stay small. (On one machine, add `--no-whole-file` for this.)

**The exit code tells you whether the backup is good:**

| Code | Meaning |
| --- | --- |
| 0 | All good |
| 23 | Some files were **not** copied, for example `Permission denied`. The backup has holes. Repair it |
| 24 | Some files disappeared while it was copying. On a living system this is usually harmless |

**Only certain files.** The rules are read in order, and the first match decides. This copies only `*.conf`, but from the whole tree:

```bash
rsync -am --include='*/' --include='*.conf' --exclude='*' /etc/ /backup/etc/
```

`'*/'` allows all directories. Without it, `rsync` would never look into one. `-m` leaves out directories that stay empty.

**Move instead of copy.** `--remove-source-files` deletes each file at the source after it has arrived. The empty directories stay.

**Do not use the whole line.** `--bwlimit=2M` limits the speed to 2 MiB per second.

**One colon or two?** `HOST:PATH` goes over SSH. `HOST::MODULE` (or `rsync://HOST/MODULE`) speaks to an rsync service on port 873, **without encryption**. Over the internet, use the first form.

**Set owner and mode on the way:** `rsync -a --chown=www-data:www-data --chmod=D755,F644 site/ web1:/srv/site/`. To change the owner, rsync must be root on the other side. `--rsync-path='sudo rsync'` does this, but the needed `sudo` rule is nearly full root.

**To a USB stick with FAT**, rsync copies everything again each time. FAT keeps times only in steps of two seconds, and knows no owners. Use `rsync -rt --modify-window=1` in place of `-a`.

#### More about curl

| Option | Effect |
| --- | --- |
| `-C - -O URL` | Continue a broken download. The server must allow it (it answers with status 206) |
| `--retry 5` | Try again after an error that may pass, five times |
| `--retry-connrefused` | Also if nobody listens yet |
| `--connect-timeout 10` | At most 10 seconds for the connection |
| `-m 60` | At most 60 seconds for **each try**, with everything in it |
| `--retry-max-time 300` | With `--retry`: no new try after 300 seconds. So this limits the whole time |

(We tried it with a server that never answers. `-m 2` ended after 2 seconds, but `-m 2 --retry 2` only after 9: three tries of 2 seconds, and pauses of 1 and 2 seconds between them.)

**Do not write a password into the command.** Everybody can see it in `ps`. Put it into a file with mode 600:

| Option | What the file holds |
| --- | --- |
| `-K FILE` | Options of curl, one in each line, for example `user = "anna:secret"` |
| `-H @FILE` | A header, for example `Authorization: Bearer ...` |
| `--netrc-file FILE` | Names and passwords for each server |

`--limit-rate 2M` limits the speed.

**And `wget`?** It is made for downloads. It saves into a file by itself and follows redirections. `curl` prints to the screen and needs `-O` and `-L` for the same. `wget -r` loads a whole tree of pages. For questions to an API, `curl` is better.

**Send data.** `-d` alone already makes a POST, and it says that the data comes from a form. For JSON, write `curl --json '{"a":1}' URL`. (In old versions: `-H 'Content-Type: application/json' -d ...`.)

**A proxy on the way.** `curl` and many programs read the variables `http_proxy` and `https_proxy`. `no_proxy=localhost,10.0.0.5,.lab.internal` lists the exceptions. For one test without the proxy: `curl --noproxy '*' URL`. `curl -v` shows with whom it really talks.

**Load only what is new:** `curl -z FILE -o FILE URL` asks "has it changed since the time of my file?". The server answers 304 if not.

#### More about jq

```bash
jq '.servers[0].name' f.json         # the first item: lists begin with 0
jq '.servers[-1]' f.json             # the last one
jq -r '.[] | [.name, .cpu] | @csv' f.json    # lines for a spreadsheet
jq --arg h "$host" '.[] | select(.name == $h)' f.json
jq -s 'length' lines.json            # many single objects: read them as one list
```

- `--arg h "$host"` hands over a value of the shell as text. Never glue it into the filter yourself: a quote in it would break everything.
- `-s` (*slurp*) holds everything in memory, so be careful with huge files.
- A field that does not exist gives `null`, and the exit code is still 0. `jq -e` ends with an error for `null` and `false`. That is what a script needs.
- `.port // 80` means "80, if there is no port". A trap: it also takes 80 if the value is `false`. To ask whether a field exists, use `has("port")`.
- `parse error` means: this was no JSON. Look at the text. Often it is an error page in HTML.

**Change a value:**

```bash
jq '.port = 8080' cfg.json > new.json && mv new.json cfg.json
```

A number stands without quotes, a text in double quotes: `.host = "db1"`. Never write directly into the file that you read.

**You do not know the names?** `jq 'keys' file` lists them. `to_entries[]` gives each name as `.key` and its value as `.value`:

```console
$ jq -r 'to_entries[] | "\(.value) \(.key)"' j
80 port
x content-type
```

Inside a text, `\( )` is replaced by the value.

**A minus in the name.** `.content-type` would mean "`content` minus `type`". Write `."content-type"`.

**A number from the shell.** `--arg` always hands over a text, and a text is never equal to a number. `--argjson id 42` hands over a number.

**The three biggest:** `jq -r 'sort_by(.size) | reverse | .[0:3] | .[].name' files.json`. `.[0:3]` takes the first three items.

`jq -c` prints each object on one line. `jq -n` reads no input, which is good for making new JSON. To find a field at any depth: `jq '.. | objects | select(has("name")) | .name'`. `..` walks through all levels. A `?` after `[]` ignores places where there is no list.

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

1. `./setup.sh`, then `cd ~/lab-text`. Expected: `Lab ready in /home/you/lab-text and /home/you/lab-text-small`.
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
10. Use logrotate if you can (a tool that renames and deletes old logs, see [Logs](/linux/08-logs/)). If not: print the list first, limit the path and use `-type f`, test on one server, then roll out in steps, and log what was deleted.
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

```next
You can answer a question about 400,000 lines in one second. Few skills in this trade pay back so fast.
On beans, the disk is 100% full. You delete the largest log file, 40 GB. You look again: still 100% full. The file is gone, but the space is not. Where is it?
/linux/02-files/ | Files and links
```
