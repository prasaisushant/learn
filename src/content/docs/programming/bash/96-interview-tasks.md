---
title: Interview tasks
description: Practical Bash tasks as in an interview, each with a setup, a way to check the result, and a full solution.
sidebar:
  label: Interview tasks
  order: 96
---

*For Bash 5.3 on Ubuntu 26.04 LTS. The setup, the solution and the check of every task were run on such a machine.*

In many interviews, you get a terminal and a sentence such as "Please write a small script that ...". People then watch **how** you work. Each task here has five parts: the goal, a setup if you need one, your task, a way to check the result, and a closed solution.

```cards
clock | Set a clock | 10 minutes for a basic task, 20 for an intermediate one, 30 for an advanced one
person | Speak aloud | Say what you expect before you press Enter. This is what the other person wants to hear
eye | Ask first | "May names contain spaces? What should happen if the file is missing?" Good questions count as much as good code
shield | Test the bad case | Show without being asked what happens with an empty file, a wrong argument, a second start
```

| Task | Level | Topic |
| --- | --- | --- |
| [1. Count errors in a log](#1-count-errors-in-a-log) | Basic | awk, sort, a script with an argument |
| [2. Put photos in order](#2-put-photos-in-order) | Basic | Loops, names, dry run |
| [3. Wait for a file, but not forever](#3-wait-for-a-file-but-not-forever) | Basic | Loops, exit codes |
| [4. Repair a script](#4-repair-a-script) | Intermediate | Quoting, options, errors |
| [5. Read settings without running them](#5-read-settings-without-running-them) | Intermediate | Reading, checking, security |
| [6. Keep the last logs](#6-keep-the-last-logs) | Intermediate | Files, safe changes |
| [7. From JSON to a table](#7-from-json-to-a-table) | Intermediate | jq, CSV |
| [8. Review a script](#8-review-a-script) | Advanced | Security, reading |
| [9. Change a block in a file](#9-change-a-block-in-a-file) | Advanced | Idempotent, atomic, lock |
| [10. Keep a program alive](#10-keep-a-program-alive) | Advanced | Processes, signals |

Work in an empty directory, for example `mkdir -p ~/tasks && cd ~/tasks`. The files have the number of the task in their names, so nothing gets mixed up. Make each script executable with `chmod +x NAME.sh` before you start it.

## 1. Count errors in a log

**Basic** · awk, sort, a script with an argument

**Goal.** You can turn a question about a log into a small script that behaves well.

**Setup.**

```bash
cat > t1.log <<'END'
2031-03-14T10:00:01 INFO  till started
2031-03-14T10:00:07 ERROR printer no paper
2031-03-14T10:01:12 ERROR network timeout
2031-03-14T10:02:44 INFO  printer ERROR lamp is off
2031-03-14T10:03:09 ERROR printer no paper
2031-03-14T10:05:31 WARN  network slow
2031-03-14T10:06:00 ERROR printer cover open
END
```

**Your task.** `errors.sh FILE` prints for each part of the system (third column) how many lines have the level ERROR (second column), the most frequent first. If there are none, it prints nothing, code 0. If the file is missing: a message on the error channel, code 2.

**How to check.**

```text
3 printer
1 network
```

<details>
<summary>Show the solution</summary>

```bash title="errors.sh"
#!/usr/bin/env bash
set -euo pipefail
if (( $# != 1 )) || [[ ! -r $1 ]]; then
  echo "usage: errors.sh FILE (readable)" >&2
  exit 2
fi
awk '$2 == "ERROR" { n[$3]++ } END { for (part in n) print n[part], part }' < "$1" | sort -k1,1nr -k2
```

```bash
./errors.sh t1.log
./errors.sh /dev/null; echo "code $?"
./errors.sh none.log; echo "code $?"
```

```text
3 printer
1 network
code 0
usage: errors.sh FILE (readable)
code 2
```

- The trap in the data is the fourth line: an INFO line whose text contains ERROR. `grep ERROR | wc -l` would count it. So compare the **column**.
- `< "$1"` and not `"$1"` as an argument: `awk` takes a name such as `a=b.log` for a variable.
- `sort -k1,1nr -k2`: by the number, backwards, and with equal numbers by name. So the order is always the same.

**What they look for:** you look at the data first, and you ask what should happen without a hit. More in [Text tools](/programming/bash/15-text-tools/).

</details>

## 2. Put photos in order

**Basic** · Loops, names, dry run

**Goal.** You move files without losing one, whatever they are called.

**Setup.**

```bash
mkdir t2 && cd t2
touch "2031-03-14 opening.jpg" "2031-03-15 cake.jpg" "2031-04-01 -n.jpg" notes.txt "2031-04 no day.jpg"
mkdir 2031-03 && echo "other photo" > "2031-03/2031-03-15 cake.jpg"
cd ..
```

**Your task.** `sort-photos.sh [-n] DIR` moves each `YYYY-MM-DD NAME.jpg` into the directory `YYYY-MM`. It never overwrites anything: if there is already a file with this name, it stays, with a message, and the code at the end is 1. `-n` only shows what would happen. Everything else is not touched.

**How to check.** (Before each new try, do `rm -rf t2` and the setup again, because the run moves the files.) After the run, `notes.txt`, `2031-04 no day.jpg` and `2031-03-15 cake.jpg` are still there, and the "other photo" has its old content.

<details>
<summary>Show the solution</summary>

```bash title="sort-photos.sh"
#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
dry=
if [[ ${1:-} == -n ]]; then dry=yes; shift; fi
(( $# == 1 )) && [[ -d $1 ]] || { echo "usage: sort-photos.sh [-n] DIR" >&2; exit 2; }
cd -- "$1"

code=0
for f in [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]\ *.jpg; do
  month=${f:0:7}
  if [[ -e $month/$f ]]; then
    echo "already there, not moved: $month/$f" >&2
    code=1
  elif [[ -n $dry ]]; then
    echo "would move: $f -> $month/"
  else
    mkdir -p -- "$month"
    mv -n -- "$f" "$month/"
  fi
done
exit "$code"
```

```bash
./sort-photos.sh -n t2 || echo "code $?"
echo "--"
./sort-photos.sh t2 2> /dev/null || echo "code $?"
(cd t2 && find . -type f | sort); cat "t2/2031-03/2031-03-15 cake.jpg"
```

```text
would move: 2031-03-14 opening.jpg -> 2031-03/
already there, not moved: 2031-03/2031-03-15 cake.jpg
would move: 2031-04-01 -n.jpg -> 2031-04/
code 1
--
code 1
./2031-03-15 cake.jpg
./2031-03/2031-03-14 opening.jpg
./2031-03/2031-03-15 cake.jpg
./2031-04 no day.jpg
./2031-04/2031-04-01 -n.jpg
./notes.txt
other photo
```

- `A && B || { ...; exit; }` in the check of the arguments: you have learned to be careful with this form. Here, it is right, because the block shall run if **either** test fails.
- The wildcard describes the name exactly, so no second check is needed. `\ ` is the space.
- `mv -n` is the second wall if a file appears between the check and the move.
- "Go on with the others, but remember the error" is what people want with many files.

**What they look for:** quotes, `--`, a dry run, and the question "what if it already exists?". More in [Files and wildcards](/programming/bash/11-files-and-wildcards/).

</details>

## 3. Wait for a file, but not forever

**Basic** · Loops, exit codes

**Goal.** You write a loop with an end, and useful exit codes.

**Your task.** `wait-file.sh FILE SECONDS` returns with code 0 as soon as FILE exists and is not empty. If this does not happen within SECONDS, code 1 and a message. Wrong arguments: code 2.

**How to check.** Remove `t3.txt` from the last try. Start your script, create the file one second later in the background, and measure the time.

<details>
<summary>Show the solution</summary>

```bash title="wait-file.sh"
#!/usr/bin/env bash
set -euo pipefail
(( $# == 2 )) && [[ $2 =~ ^[0-9]{1,5}$ ]] || { echo "usage: wait-file.sh FILE SECONDS" >&2; exit 2; }
deadline=$(( SECONDS + 10#$2 ))
until [[ -s $1 ]]; do
  if (( SECONDS > deadline )); then
    echo "wait-file: $1 did not come within $2 s" >&2
    exit 1
  fi
  sleep 0.2
done
```

```bash
rm -f t3.txt; SECONDS=0
(sleep 1; echo data > t3.txt) &
./wait-file.sh t3.txt 5; echo "code $? after $SECONDS s"
./wait-file.sh none.txt 1; echo "code $?"
./wait-file.sh t3.txt soon; echo "code $?"
```

```text
code 0 after 1 s
wait-file: none.txt did not come within 1 s
code 1
usage: wait-file.sh FILE SECONDS
code 2
```

- `SECONDS` counts by itself. Adding up the pauses would be wrong, because the check takes time, too.
- `SECONDS=0` in the test sets the counter of your terminal back. Otherwise, it shows how long the terminal has been open.
- The counter knows only whole seconds. With `>`, the script waits a little too long (less than a second). With `>=`, it would give up a little too early, and break its promise.
- `-s` instead of `-e`: a file exists as soon as somebody opens it, but may still be empty.

**They may ask next:** *How do you know that the file is complete?* Not at all in this way. The writer must write next to it and rename it at the end. More in [Safe changes](/programming/bash/21-safe-changes/).

</details>

## 4. Repair a script

**Intermediate** · Quoting, options, errors

**Goal.** You find faults by reading, and prove each one.

**Setup.** This script should copy all `.conf` files of a directory into a backup directory, and print how many there were.

```bash title="save-conf.sh"
#!/bin/sh
src=$1
dst=$2
count=0
mkdir $dst
ls $src/*.conf | while read f; do
  cp $f $dst
  let count++
done
if [ $? == 0 ]; then
  echo "saved $count files"
fi
```

**Your task.** Name the faults first, and only then repair the script. The new one is called `save-conf2.sh`. It must work with spaces in names, a second start, and an empty directory, and it must end with an error if a copy fails.

**How to check.**

```bash
mkdir "t4 in"; echo a > "t4 in/one.conf"; echo b > "t4 in/two words.conf"
./save-conf.sh "t4 in" t4out 2>&1 | tail -n 3
```

```text
ls: cannot access 't4': No such file or directory
ls: cannot access 'in/*.conf': No such file or directory
./save-conf.sh: 10: [: 0: unexpected operator
```

Your script must say `saved 2 files`, and the files must really be there.

<details>
<summary>Show the solution</summary>

1. No quotes around `$src`, `$dst`, `$f`: names with spaces break.
2. The loop is in a pipeline, so `count` counts in a subshell and stays 0 outside.
3. The output of `ls` is used as a list. A wildcard does it directly.
4. `#!/bin/sh`, but `let` and `==` are not in the standard. On Ubuntu, this is `dash`.
5. `$?` is the code of the loop, so of the last command in it. A failed copy before it is not noticed.
6. `mkdir` fails at the second start.
7. No check of the arguments. With an empty `$1`, it would take the files from `/`.

```bash title="save-conf2.sh"
#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
(( $# == 2 )) && [[ -d $1 ]] || { echo "usage: save-conf2.sh SOURCE TARGET" >&2; exit 2; }
files=("$1"/*.conf)
mkdir -p -- "$2"
if (( ${#files[@]} > 0 )); then
  cp -p -- "${files[@]}" "$2/"
fi
echo "saved ${#files[@]} files"
```

```bash
./save-conf2.sh "t4 in" t4new; ./save-conf2.sh "t4 in" t4new; ls t4new
mkdir t4empty; ./save-conf2.sh t4empty t4new
chmod 500 t4new; rm -f "t4 in/one.conf"; echo c > "t4 in/three.conf"
./save-conf2.sh "t4 in" t4new; echo "code $?"
```

```text
saved 2 files
saved 2 files
one.conf
two words.conf
saved 0 files
cp: cannot create regular file 't4new/three.conf': Permission denied
code 1
```

**What they look for:** that you do not only repair the first fault. And that you say "ShellCheck would have found most of these". More in [Quoting](/programming/bash/03-quoting/) and [Errors](/programming/bash/18-errors/).

</details>

## 5. Read settings without running them

**Intermediate** · Reading, checking, security

**Goal.** You read a file of settings from somebody whom you do not trust completely.

**Setup.**

```bash
cat > t5.conf <<'END'
# settings of the till
PORT = 8080
NAME=Blue Cup = best café
LEVEL=info   
COLOR=blue
PATH=/tmp/evil
touch HACKED
PORT_FILE=$(touch HACKED)
END
```

**Your task.** `read-conf.sh FILE` reads `KEY=VALUE` and prints the known keys as `KEY=[VALUE]` in the order PORT, NAME, LEVEL. Known are only these three. Spaces around the key and the value are removed, and the value may contain `=`. Unknown keys and lines without `=` cause a warning with the number of the line, but not a stop. PORT must be a number, otherwise code 1. Nothing from the file may ever be run.

**How to check.** There is no file `HACKED`, and `PATH` still works.

<details>
<summary>Show the solution</summary>

```bash title="read-conf.sh"
#!/usr/bin/env bash
set -euo pipefail
[[ $# == 1 && -r $1 ]] || { echo "usage: read-conf.sh FILE" >&2; exit 2; }

shopt -s extglob
trim() {                      # without spaces at both ends. Result in REPLY
  REPLY=${1##+([[:space:]])}
  REPLY=${REPLY%%+([[:space:]])}
}

declare -A conf=([PORT]=80 [NAME]= [LEVEL]=warn)      # known keys with defaults
number=0
while IFS= read -r line || [[ -n $line ]]; do
  number=$(( number + 1 ))
  trim "$line"; line=$REPLY
  [[ -z $line || $line == \#* ]] && continue
  if [[ $line != *=* ]]; then echo "line $number: no '='" >&2; continue; fi
  trim "${line%%=*}"; key=$REPLY
  trim "${line#*=}"; value=$REPLY
  case $key in
    PORT | NAME | LEVEL) conf[$key]=$value ;;
    *) printf 'line %d: unknown key %q\n' "$number" "$key" >&2 ;;
  esac
done < "$1"

[[ ${conf[PORT]} =~ ^[0-9]{1,5}$ ]] || { echo "PORT is not a number" >&2; exit 1; }
for key in PORT NAME LEVEL; do echo "$key=[${conf[$key]}]"; done
```

```bash
./read-conf.sh t5.conf
ls HACKED 2>&1
echo "PORT=abc" | ./read-conf.sh /dev/stdin; echo "code $?"
```

```text
line 5: unknown key COLOR
line 6: unknown key PATH
line 7: no '='
line 8: unknown key PORT_FILE
PORT=[8080]
NAME=[Blue Cup = best café]
LEVEL=[info]
ls: cannot access 'HACKED': No such file or directory
PORT is not a number
code 1
```

- `source t5.conf` would have been one line, and would have run `touch HACKED`.
- The keys go into an array, not into variables of the same name. So a key `PATH` cannot do any harm, not even if somebody forgets the list.
- `trim`: `+([[:space:]])` is a pattern of `extglob` and means "one or more spaces or tabs". `##` cuts it away at the front, `%%` at the end. The result is in `REPLY`, so no `$( )` is necessary.
- `${line%%=*}` cuts at the first `=` from the front, `${line#*=}` keeps everything behind it.

**What they look for:** you say "no `source`" before anybody asks. More in [Options and settings](/programming/bash/20-options/) and [Security](/programming/bash/32-security/).

</details>

## 6. Keep the last logs

**Intermediate** · Files, safe changes

**Goal.** You rotate a file without losing lines of a program that keeps writing.

**Your task.** `rotate.sh FILE KEEP`: `FILE` becomes `FILE.1`, the old `FILE.1` becomes `FILE.2`, and so on. At most KEEP old ones stay. Then there is a new, empty `FILE` with the same rights. An empty or missing FILE changes nothing. Explain aloud what a program does that still has the old file open.

**How to check.** Write one word into the log each day, and rotate it each evening, four days long. Afterwards, `t6.log` must be empty, `t6.log.1` must contain `thu`, `t6.log.2` must contain `wed`, and there is no `t6.log.3`:

```bash norun
for day in mon tue wed thu; do echo "$day" >> t6.log; ./rotate.sh t6.log 2; done
head t6.log*
```

<details>
<summary>Show the solution</summary>

```bash title="rotate.sh"
#!/usr/bin/env bash
set -euo pipefail
(( $# == 2 )) && [[ $2 =~ ^[1-9][0-9]?$ ]] || { echo "usage: rotate.sh FILE KEEP" >&2; exit 2; }
file=$1 keep=$2
[[ -s $file ]] || exit 0

rights=$(stat -c %a -- "$file")
for old in "$file".[0-9] "$file".[0-9][0-9]; do          # too old, if KEEP was larger before
  if [[ -e $old ]] && (( ${old##*.} > keep )); then rm -f -- "$old"; fi
done
for (( i = keep; i > 1; i-- )); do
  [[ ! -e $file.$((i - 1)) ]] || mv -f -- "$file.$((i - 1))" "$file.$i"
done
mv -f -- "$file" "$file.1"
install -m "$rights" -- /dev/null "$file"
```

```bash
for day in mon tue wed thu; do echo "$day" >> t6.log; chmod 640 t6.log; ./rotate.sh t6.log 2; done
head t6.log*; ls -l t6.log | cut -d' ' -f1
```

```text
==> t6.log <==

==> t6.log.1 <==
thu

==> t6.log.2 <==
wed
-rw-r-----
```

```scene
title Rotate with KEEP 2
a file 0,1 "t6.log" "thursday"
b file 45,1 "t6.log.1" "wednesday"
c file 90,1 "t6.log.2" "tuesday"
step Begin at the end. `t6.log.1` takes the place of `t6.log.2`. Tuesday is gone. | b>c "1. rename" orange | hi b,c
step Now the place 1 is free. The log itself moves there. | a>b "2. rename" blue | hi a,b
step And a new, empty `t6.log` with the old rights is created. | | hi a
```

- From the back to the front: 1 to 2 first, then the file to 1. The other way round, everything would end in one file.
- `install -m RIGHTS /dev/null FILE` creates an empty file with the right rights in one go.
- A program that has the old file open **goes on writing into `t6.log.1`**, because it holds the number and not the name. It must open the file again: `systemctl reload`, or a signal such as HUP or USR1. If it cannot do this, one copies and empties (`copytruncate`), and may lose lines between the two steps.

**They may ask next:** *Would you use this script on a server?* No, `logrotate` can do all this, and is already there. The question behind the task is whether you know what happens with open files. More in [File descriptors](/programming/bash/29-file-descriptors/).

</details>

## 7. From JSON to a table

**Intermediate** · jq, CSV

**Goal.** You read JSON safely, also with missing fields.

**Setup.**

```bash
cat > t7.json <<'END'
{"orders": [
  {"id": 17, "table": 4, "items": [{"name": "Tea", "cents": 280, "n": 2}]},
  {"id": 18, "items": [{"name": "Cake, \"grandma\"", "cents": 420, "n": 1}, {"name": "Tea", "cents": 280, "n": 1}]},
  {"id": 19, "table": 2, "items": []}
]}
END
```

**Your task.** `orders.sh FILE` prints CSV with the header `id,table,total`. The total is in euros with two decimals. `table` is always a number, or it is missing. Then write `take away`. An order without `items` costs 0. Then, on the error channel, the best-selling item by number.

**How to check.** Three orders, `7.00` for order 18, and `0.00` for order 19.

<details>
<summary>Show the solution</summary>

```bash title="orders.sh"
#!/usr/bin/env bash
set -euo pipefail
[[ $# == 1 && -r $1 ]] || { echo "usage: orders.sh FILE" >&2; exit 2; }
jq -e '.orders | type == "array"' "$1" > /dev/null || { echo "orders: no list of orders in $1" >&2; exit 1; }

echo "id,table,total"
jq -r '.orders[]
  | [.id, (.table // "take away"), ([.items[]? | .cents * .n] | add // 0)]
  | @tsv' "$1" |
  while IFS=$'\t' read -r id table cents; do
    printf '%s,%s,%d.%02d\n' "$id" "$table" $(( cents / 100 )) $(( cents % 100 ))
  done

jq -r '[.orders[].items[]?] | group_by(.name) | map({name: .[0].name, n: (map(.n) | add)})
  | max_by(.n) // empty | "best: \(.name) (\(.n))"' "$1" >&2
```

```bash
./orders.sh t7.json
echo '{"error": "closed"}' > t7b.json; ./orders.sh t7b.json; echo "code $?"
```

```text
id,table,total
17,4,5.60
18,take away,7.00
19,2,0.00
best: Tea (3)
orders: no list of orders in t7b.json
code 1
```

- `// "take away"` is the default for a missing field, and `add // 0` for an empty list.
- Calculated in cents, and turned into text only at the end.
- `.items[]?` with a question mark: if there are no items at all, go on without an error.
- The last `jq` step by step: `[.orders[].items[]?]` puts the items of all orders into one list. `group_by(.name)` makes one small list for each name. `map({name: ..., n: ...})` turns each of them into one object with the name and the sum. `max_by(.n)` takes the largest one, and `// empty` prints nothing if there was no item. (All of this is in [`jq` in scripts](/programming/bash/16-json-and-apis/#jq-in-scripts).)
- If the texts could contain commas or quotes, let `jq` write the lines with `@csv`.
- The first `jq -e` checks the structure: `type` gives the kind of a value as a text, and `-e` turns "true" into the code 0. An error message of a service is also JSON, and without the check you would get an empty table and code 0.

**What they look for:** no `grep` on JSON, and the question "what if the field is missing?". More in [Questions to JSON](/programming/bash/16b-more-json/) and [JSON and web services](/programming/bash/16-json-and-apis/).

</details>

## 8. Review a script

**Advanced** · Security, reading

**Goal.** You read a script as an attacker would, and explain risks to a colleague.

**Setup.** A colleague asks for a review. The script is called by a web form, with the name of a guest and the number of seats. It runs as root "because of the rights".

```bash title="reserve.sh" norun
#!/bin/bash
NAME=$1
SEATS=$2
TOKEN=8f3a99c1
if [[ $SEATS -gt 12 ]]; then echo "too many"; exit; fi
echo "$(date) $NAME $SEATS" >> /tmp/reservations.log
eval "mysql -u root -p$DBPASS cup -e \"INSERT INTO seats VALUES ('$NAME', $SEATS)\""
curl -k -s "https://sms.example/send?token=$TOKEN&text=Table for $NAME"
chmod 777 /tmp/reservations.log
```

(About `mysql`: `-u` is the user, `-p` with the password directly behind it is the password, `cup` is the database, and `-e` is the SQL text to run. `DBPASS` comes from the environment.)

**Your task.** Find at least eight problems. Sort them: which two would you repair today, and which can wait? For each one, one sentence with an example of what can happen.

**How to check.** Compare with the list. Do not only look at the lines, but also at what is missing.

<details>
<summary>Show the solution</summary>

**Today:**

1. **`eval` with `$NAME`.** A guest called `x'); $(reboot)` runs commands as root. The same text is also an injection into SQL.
2. **`[[ $SEATS -gt 12 ]]`.** Arithmetic evaluates the text: `a[$(command)]` runs, before anything else is checked.

**Soon:**

3. The script runs as root, and is reached from the web. It needs a user of its own that can write one table.
4. The token is in the script, so in Git and in each copy. It must be replaced, not only moved.
5. The password is an argument of `mysql` (`-p...`) and visible in `ps`. The user is `root` of the database as well.
6. `curl -k` switches off the check of the certificate. Then somebody in between can read the token, which is also in the address, and therefore in logs.
7. `/tmp/reservations.log` has a fixed name in a directory for everyone. On systems without a special protection (`fs.protected_symlinks`, which Ubuntu has switched on), a link placed there makes root write elsewhere. And with `777` everyone may change it. Names and numbers of guests are also personal data.
8. A line break in the name invents a line in the log.

**Quality:**

9. No error handling: if the database is down, the guest still gets the message.
10. "Too many" ends with code 0, so the web form believes that it worked.
11. The text in the address is not encoded: a name with a space or `&` breaks the request. `curl --data-urlencode`.

The better structure, in words: check both values with a list of what is allowed, hand them over as data (`mysql` with a file of settings for the password, and a stored statement with placeholders, or better a small program in Python with a database library), and send the message only after the database said yes.

**What they look for:** that you sort by damage instead of by line number, that you stay friendly, and that you say when Bash is the wrong place for something. More in [Security](/programming/bash/32-security/).

</details>

## 9. Change a block in a file

**Advanced** · Idempotent, atomic, lock

**Goal.** You maintain a part of a file that others also edit, such as `/etc/hosts`.

**Setup.**

```bash
printf '127.0.0.1 localhost\n\n# by hand\n10.0.0.9 printer\n' > t9.hosts
printf '10.0.0.1 web1\n10.0.0.2 web2\n' > t9.new
```

**Your task.** `block.sh FILE NAME < CONTENT` puts the content between the lines `# BEGIN NAME` and `# END NAME`. If the block exists, it is replaced at its place, otherwise added at the end. Everything outside stays as it is. A second run changes nothing, not even the time of the file, and says `unchanged`. Never half a file, two at the same time do not harm each other, and if there is a BEGIN without an END, stop with code 1 and change nothing. The same if the content is empty, or contains one of the two marker lines itself.

**How to check.** Run it twice, then with other content, and look at the lines around it.

<details>
<summary>Show the solution</summary>

```bash title="block.sh"
#!/usr/bin/env bash
set -euo pipefail
die() { echo "block: $1" >&2; exit "${2:-1}"; }
(( $# == 2 )) && [[ -f $1 && $2 =~ ^[A-Za-z0-9_-]+$ ]] || die "usage: block.sh FILE NAME < CONTENT" 2
file=$(realpath -- "$1") begin="# BEGIN $2" end="# END $2"
content=$(cat)
[[ -n $content ]] || die "the content is empty"
if grep -qxF -e "$begin" -e "$end" <<< "$content"; then die "the content contains a marker line"; fi

exec 9> "$file.lock"
flock -w 10 9 || die "somebody else is working on $file" 75
tmp=$(mktemp "$file.XXXXXX")
trap 'rm -f "$tmp"' EXIT

state=before
{
  while IFS= read -r line || [[ -n $line ]]; do
    case $state:$line in
      before:"$begin") state=inside; printf '%s\n' "$begin" "$content" "$end" ;;
      inside:"$end") state=after ;;
      inside:*) ;;
      *) printf '%s\n' "$line" ;;
    esac
  done < "$file"
  if [[ $state == before ]]; then printf '%s\n' "$begin" "$content" "$end"; fi
} > "$tmp"
[[ $state != inside ]] || die "'$begin' without '$end' in $1"

if cmp -s "$tmp" "$file"; then echo "unchanged"; exit 0; fi
chmod --reference="$file" "$tmp"
if (( EUID == 0 )); then chown --reference="$file" "$tmp"; fi
sync "$tmp"
mv -f "$tmp" "$file"
echo "changed"
```

```bash
./block.sh t9.hosts servers < t9.new
./block.sh t9.hosts servers < t9.new
echo "# last line, by hand" >> t9.hosts
echo "10.0.0.7 web7" | ./block.sh t9.hosts servers
cat t9.hosts
sed -i '/END servers/d' t9.hosts
./block.sh t9.hosts servers < t9.new; echo "code $?"
```

```text
changed
unchanged
changed
127.0.0.1 localhost

# by hand
10.0.0.9 printer
# BEGIN servers
10.0.0.7 web7
# END servers
# last line, by hand
block: '# BEGIN servers' without '# END servers' in t9.hosts
code 1
```

```mermaid
stateDiagram-v2
  [*] --> before
  before --> inside: line is BEGIN, so print the new block
  inside --> after: line is END
  before --> before: print the line
  inside --> inside: old content, print nothing
  after --> after: print the line
```

- The braces `{ ... } > "$tmp"` are no subshell, so `state` is known afterwards.
- `case $state:$line` is a small machine with three states. This is easier to read than three nested `if`.
- Why refuse a marker line in the content? With `# END servers` in the middle, the next run would believe that the block ends there. The rest would stay outside, and the file would grow with each run.
- `EUID` is the number of the user with whose rights the script runs. 0 is root, and only root may give a file to somebody else. So only then is `chown` tried.
- `cmp` before `mv`: no change, no new time, and no restart of a service that watches the file.
- `realpath` first: if the file is a link, `mv` would otherwise replace the link instead of the file.
- In a container, `/etc/hosts` itself is mounted, and a `mv` over it fails ("Device or resource busy"). There, one must write into it.

**What they look for:** idempotent, atomic, and that you think of the damaged case. Ansible has this as `blockinfile`. Say so. More in [Safe changes](/programming/bash/21-safe-changes/).

</details>

## 10. Keep a program alive

**Advanced** · Processes, signals

**Goal.** You start a program again when it crashes, and end it cleanly when you are told to.

**Setup.** This program crashes twice, and then it runs:

```bash title="shaky.sh"
#!/usr/bin/env bash
trap 'echo "shaky: tidying up"; exit 0' TERM
n=$(( $(cat t10.count 2> /dev/null || echo 0) + 1 )); echo "$n" > t10.count
echo "shaky: start number $n"
(( n > 2 )) || exit 9
while true; do sleep 0.1; done
```

**Your task.** `keep.sh COMMAND [ARG...]` runs the command. Code 0: end with 0. Another code: start it again, with a pause of 1, 2, 4 ... seconds, at most 30. If it ran for more than 60 seconds, the pause begins again at 1. After 5 crashes in a row: give up, with the code of the program. At TERM: hand it on, wait until the program has ended, and end with 0. Also during a pause, it reacts to TERM at once.

**How to check.** Do `rm -f t10.count` before each try, otherwise the program believes that it has crashed often enough. Start your script in the background, wait 4 seconds, send TERM. You must see three starts and "tidying up".

<details>
<summary>Show the solution</summary>

```bash title="keep.sh"
#!/usr/bin/env bash
set -uo pipefail
(( $# > 0 )) || { echo "usage: keep.sh COMMAND [ARG...]" >&2; exit 2; }
say() { echo "keep: $*" >&2; }

child='' stopping=''
trap 'stopping=yes; [[ -z $child ]] || kill -TERM "$child" 2> /dev/null' TERM INT

wait_child() {                # waits until the child is really gone. Code in REPLY
  wait "$child"; REPLY=$?
  while kill -0 "$child" 2> /dev/null; do wait "$child"; REPLY=$?; done
  child=
}

pause=1 crashes=0
while true; do
  started=$SECONDS
  "$@" & child=$!
  [[ -z $stopping ]] || kill -TERM "$child"      # TERM came just before the start
  wait_child; code=$REPLY
  [[ -z $stopping ]] || { say "stopped"; exit 0; }
  (( code != 0 )) || exit 0

  if (( SECONDS - started > 60 )); then pause=1 crashes=0; fi
  crashes=$(( crashes + 1 ))
  (( crashes < 5 )) || { say "5 crashes in a row, giving up"; exit "$code"; }
  say "ended with code $code, again in $pause s"
  sleep "$pause" & child=$!
  [[ -z $stopping ]] || kill -TERM "$child"      # the same gap before the pause
  wait_child
  [[ -z $stopping ]] || { say "stopped"; exit 0; }
  pause=$(( pause * 2 > 30 ? 30 : pause * 2 ))
done
```

```bash
rm -f t10.count
./keep.sh ./shaky.sh 2>&1 & pid=$!
sleep 4; kill -TERM "$pid"; wait "$pid"; echo "code $?"
```

```text
shaky: start number 1
keep: ended with code 9, again in 1 s
shaky: start number 2
keep: ended with code 9, again in 2 s
shaky: start number 3
shaky: tidying up
keep: stopped
code 0
```

```scene
title From the first crash to the clean end
a person 0,0.8 "systemd" "or you"
b eye 50,0.8 "keep.sh" "waits"
c gear 100,0.8 "shaky.sh" "works, or not"
step `keep.sh` starts the program. | b>c "start 1" blue | hi b,c
step It crashes. `wait` returns with code 9. | c>b "code 9" red | hi c
step One second of pause, then again. After the next crash, two seconds. | b>c "start 2, start 3" blue | hi b
step Somebody sends TERM, but to `keep.sh`. The trap hands it on. | a>b "TERM" orange ; b>c "TERM" orange | hi a,b
step The program tidies up and ends. Only then does `keep.sh` end, too, with code 0. | c>b "code 0" green ; b>a "code 0" green | hi b,c
```

- Bash runs a trap only between commands. Therefore both the program and the pause run in the background, and `wait` is interrupted by the signal.
- After the trap, `wait` returns, although the child is still tidying up. So look with `kill -0` and wait again.
- Limit and growing pause: a program that crashes at once would otherwise start 50 times per second, and fill the log.

**They may ask next:** *And in real life?* systemd: `Restart=on-failure` (start again after a crash) and `RestartSec=1` (the pause) in the part `[Service]`, and `StartLimitBurst=5` (give up after 5 starts) in the part `[Unit]`. Three lines, tested by millions. The task shows whether you understand what is behind them. More in [Clean up](/programming/bash/19-clean-up-and-signals/) and [Containers](/programming/bash/36-containers-and-pipelines/).

</details>

## What to do after the tasks

```cards
eye | Go through your solution again | Would you still understand it in half a year? Does ShellCheck have something to say?
gear | Break it | Empty input, spaces, a full disk, two at the same time. Whatever breaks is your next lesson
person | Explain it to somebody | In two minutes, without reading. If you get stuck, you have found the place to learn
```

Then take the labs of the [projects](/programming/bash/38-project-job-queue/) once more, without looking at the solution.

```next
You have written, repaired and reviewed scripts under the eyes of somebody else.
One page is left. It is the one that stays open in a tab when the course has long been closed.
/programming/bash/99-cheat-sheet/ | Cheat sheet
```
