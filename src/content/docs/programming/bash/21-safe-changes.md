---
title: Safe changes
description: Replace files in one step, let only one copy of a script run, make scripts that can run twice without harm, and show changes before making them.
sidebar:
  label: Safe changes
  order: 21
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 2 hours with the lab.*

```story
Friday, 17:00. Mira starts the script by hand, because she wants to see the board early. In the same second, the clock of the server starts it as well.
Both sort. Both write. The board on the wall says: `Saturday special: mint tSaturday special: chai latte. Half price!`
Lena wants to laugh, but then she sees Tom's lines 10 and 11, and gets quiet. He had thought of it. A lock, a number 9, and an exit code that nobody can explain. "So why did it happen?" Omar points at the clock. "Because on Tuesday, you replaced his script with yours."
```

```guess
? Two scripts write into the same file with `>` at the same moment. What protects the file?
- Linux lets only one program open a file for writing
- Bash waits until the file is free
+ Nothing
! Both may write as they like. Linux keeps order inside of a single write, but not between two programs. If you want order, you must agree on it.
```

## The basics first

### Three questions before every change

A script that only reads can be wrong, and nothing happens. A script that **changes** something needs three answers:

```cards
person | What if somebody looks **now**, in the middle? | The new file appears in **one step**. Nobody ever sees a half one
run | What if it runs **twice**, at the same time? | A **lock** lets only one through
clock | What if it runs **again**, after an error or tomorrow? | It checks first, and does only what is missing. This is called **idempotent**
```

### One step: write next to it, then `mv`

```bash title="swap.sh"
#!/usr/bin/env bash
set -euo pipefail
target=board.txt
new=$(mktemp "$target.XXXXXX")
trap 'rm -f "$new"' EXIT

echo "Saturday special: chai latte" > "$new"
chmod 644 "$new"
mv "$new" "$target"
```

```bash
./swap.sh
cat board.txt
```

```text
Saturday special: chai latte
```

```scene
title The name jumps from the old content to the new one
a file 0,0.2 "old content" "complete"
b file 0,1.5 "new content" "being written"
c list 60,0.8 "board.txt" "the name"
d person 100,0.8 "Reader" "at any time"
step The reader opens the name, and gets the old content. It is complete. | c>a "" blue | hi a,c
step We write the new content under another name. Nobody looks there. | | hi b
step `mv` changes only the name. This is one single step for the system. | c>b "mv" green | hi b,c
step From now on, every reader gets the new content. It is complete, too. | c>b "" green | hi b,d
```

Inside **one** file system, `mv` does not copy anything. It only changes to which content the name leads. There is no moment in between. This is called **atomic**, "cannot be divided".

If the temporary file is on another file system (often `/tmp` is one), `mv` must copy, and the magic is gone. So: always **next to** the target.

### Only one: `flock`

```bash title="lock.sh"
#!/usr/bin/env bash
set -euo pipefail
exec 9> my.lock
if ! flock -n 9; then
  echo "$1: somebody else is working" >&2
  exit 75
fi
echo "$1: I have the lock"
sleep 1
echo "$1: done"
```

```bash
./lock.sh first & sleep 0.3
./lock.sh second; echo "code $?"
wait
./lock.sh third
```

```text
first: I have the lock
second: somebody else is working
code 75
first: done
third: I have the lock
third: done
```

Imagine a toilet with one key on the door. Who takes the key goes in. The next one sees that the key is missing, and goes away or waits.

1. `exec 9> my.lock` opens a file, and keeps it open with the number 9 until the script ends. You know the numbers 0, 1 and 2. The numbers from 3 to 9 are free. Tom could have taken a 3 as well. He took the last one. So **the 9 is only a door number**.
2. `flock -n 9` asks the system for the lock on this file. `-n` means: do not wait, say no at once.
3. If the script ends, no matter how, the file is closed, and the lock is free. Also after `kill -9`. Nothing is left that somebody must tidy up.
4. The file `my.lock` itself stays there, and this is right. It is only the hook on which the key hangs. **Do not delete it**, otherwise two people hold two keys for two different doors.

And the 75? It comes from an old list of exit codes (`/usr/include/sysexits.h`). There it means `EX_TEMPFAIL`, "it does not work now, try later". So now you can read the lines 10 and 11 of `friday.sh` completely.

:::tip[First visit?]
Take two patterns with you: "write next to it, then `mv`", and the four lines with `flock`. Read "Run it twice" as well, because this is how administrators think. Dry runs belong to every script that deletes.
:::

## Why this matters

These faults do not appear in a test. Your test runs once, alone, on a quiet afternoon. In production, a job takes longer one day because of a large file, and the next run starts while the first one is still working. Then they delete each other's files. It happens twice a year, and nobody can repeat it.

You do not find such faults by searching. You prevent them with a handful of habits.

## Objectives

After this page you can:

- replace a file in one step, and keep its rights
- let only one copy of a script run, or let the others wait
- write changes that may run again and again
- show all changes before they happen
- keep a way back

## Prerequisites

- [Cleaning up and signals](/programming/bash/19-clean-up-and-signals/), [Options and settings](/programming/bash/20-options/)

## Mental model

```mermaid
flowchart TD
  S["Start"] --> L{"Lock free?"}
  L -->|"no"| Q["Go away, code 75, or wait"]
  L -->|"yes"| C{"Is it already as it should be?"}
  C -->|"yes"| N["Do nothing, say so"]
  C -->|"no"| W["Write the new one next to it"]
  W --> K{"Check: is it good?"}
  K -->|"no"| X["Stop. The old one is still there"]
  K -->|"yes"| M["Keep a copy, then mv"]
```

## In depth

### The board that nobody could read

Here is a fault of Tom that you can find now. Let his script write a board, and look at its rights:

```bash
/labs/friday/friday.sh /labs/friday/sales "$PWD/tom-board.txt" 2>/dev/null
ls -l tom-board.txt | cut -d' ' -f1
```

```text
-rw-------
```

`mktemp` creates files that only the owner may read. `mv` keeps the rights. So the board belongs to the user of the script, and the web server, which runs as another user, gets "Permission denied". In the café, they solved it long ago: a second job runs one minute later and does a `chmod`. Nobody knows why it exists.

| You want | Write, before the `mv` |
| --- | --- |
| Fixed rights | `chmod 644 "$new"` |
| The same as the old file | `chmod --reference="$target" "$new"` |
| Also the same owner (needs root) | `chown --reference="$target" "$new"` |

If the target is a **symbolic link**, `mv` replaces the link itself. Find the real file first: `target=$(realpath -- "$target")`.

And for settings: check the new file **before** the `mv`, with the program that will read it: for example `sshd -t -f "$new"`. `-t` means "only test, do not start", and `-f` names the file to read. Others work in the same way: `nginx -t -c "$new"`, `visudo -c -f "$new"`, `jq . "$new" > /dev/null`.

### Locks in detail

```bash title="wait.sh"
#!/usr/bin/env bash
set -euo pipefail
exec 9> my.lock
flock -w "$2" 9 || { echo "$1: waited $2 s, giving up" >&2; exit 75; }
echo "$1: working"
sleep 1.5
```

```bash
./wait.sh A 5 & sleep 0.2; ./wait.sh B 5 & sleep 0.2; ./wait.sh C 1; echo "C: code $?"
wait
```

```text
A: working
C: waited 1 s, giving up
C: code 75
B: working
```

| Form | Behaviour |
| --- | --- |
| `flock -n 9` | Give up at once. Right for jobs that run again soon anyway |
| `flock -w 60 9` | Wait at most 60 seconds |
| `flock 9` | Wait as long as necessary. If the first one hangs, all others hang behind it |
| `flock -s 9` | Shared: many readers at the same time, but no writer |
| `flock -n file command` | The short form for a single command, for example in `crontab` |

- **Where?** A lock belongs to **one computer**. Two servers with one network drive need something else, such as a database or a lock service. A good place is `/run/lock/NAME.lock`, or next to the target, as Tom does.
- **Children inherit the 9.** If your script starts a program in the background that lives on, this one holds the lock, too. Close the number for it: `long-program 9>&- &`.
- **Two locks:** script A holds lock 1 and waits for lock 2. Script B holds lock 2 and waits for lock 1. Both wait for ever. This is a **deadlock**. Three ways out: all scripts take the locks in the same order, or one lock is enough for both, or they wait only for a limited time (`flock -w`) and give up.

**Why not simply look whether a lock file exists?** Many scripts do it: `if [[ ! -e lock ]]; then touch lock; ...`. It works in every test. Here is the day on which it does not:

```scene
title Looking and creating are two steps
a gear 0,0 "Script A" ""
b gear 0,1.4 "Script B" "started at the same moment"
l lock 100,0.7 "lock" "does the file exist?"
step A looks: there is no lock. Good. | a>l "look" blue | hi a
step Before A creates the file, B looks. There is still no lock. Good. | b>l "look" red | hi b
step A creates the file, and goes in. | a>l "touch" blue | hi a,l
step B creates the file, too. `touch` does not complain, because the file may exist. Now both are in, and each one thinks that it is alone. | b>l "touch" red | hi a,b,l
step With `flock`, looking and taking is **one** step. The system gives the key to A, and B hears "no" at once. | a>l "flock" green ; b>l "no" red | hi a
```

(`mkdir lock` has no gap either, because it is one step and fails if the directory exists. But the directory stays after a crash, and then nobody gets in any more.)

### Run it twice: idempotent

A light switch with "on" and "off" is idempotent: pressing "on" twice changes nothing. A button that switches between both is not. Write scripts as switches with two sides:

| Only once | Again and again |
| --- | --- |
| `mkdir dir` | `mkdir -p dir` |
| `ln -s a b` | `ln -sfn a b` |
| `rm file` | `rm -f file` |
| `echo "line" >> file` | Look first: `grep -qxF "line" file \|\| echo "line" >> file` |
| `useradd tom` | `id tom > /dev/null 2>&1 \|\| useradd tom` |
| `cat part >> all` | Write the whole file new |

Try the most common fault yourself, a line that is added again in each run:

```bash title="line.sh"
#!/usr/bin/env bash
set -euo pipefail
ensure_line() {   # ensure_line FILE LINE
  if grep -qxF -- "$2" "$1" 2>/dev/null; then
    echo "ok, is there: $2"
  else
    if [[ -s $1 && -n $(tail -c 1 -- "$1") ]]; then echo >> "$1"; fi     # the last line has no end
    printf '%s\n' "$2" >> "$1"
    echo "added: $2"
  fi
}
ensure_line hosts.txt "10.0.5.17 harbour"
```

```bash
./line.sh; ./line.sh; wc -l < hosts.txt
```

```text
added: 10.0.5.17 harbour
ok, is there: 10.0.5.17 harbour
1
```

`-x` compares the whole line, `-F` takes the text literally, `-q` prints nothing. The `tail -c 1` looks at the last character. If a file ends without a line break, the new line would otherwise be glued to the old one. (The short forms in the table and in the cheat sheet do not have this protection.)

The next step is to describe the **goal** and not the way. "The file should look like this", and the script compares:

```bash title="ensure.sh"
#!/usr/bin/env bash
set -euo pipefail
# ensure_file TARGET: the standard input is how the file should look
ensure_file() {
  local target=$1 new
  new=$(mktemp "$target.XXXXXX")
  cat > "$new"
  if [[ -e $target ]] && cmp -s "$new" "$target"; then
    rm "$new"
    echo "unchanged: $target"
    return 0
  fi
  chmod 644 "$new"
  if [[ -e $target ]]; then diff -u "$target" "$new" | tail -n +3 || true; fi
  mv "$new" "$target"
  echo "changed: $target"
}
printf 'port=%s\nname=Blue Cup\n' "$1" | ensure_file shop.conf
```

```bash
./ensure.sh 80; ./ensure.sh 80; ./ensure.sh 8080
```

```text
changed: shop.conf
unchanged: shop.conf
@@ -1,2 +1,2 @@
-port=80
+port=8080
 name=Blue Cup
changed: shop.conf
```

`cmp -s` compares two files and answers only with the exit code. `diff -u` shows the differences: lines with `-` go, lines with `+` come. This is a small version of what Ansible and Terraform do all day: compare "is" and "should be", and change only the difference. The answer `changed` or `unchanged` is useful, too: restart the service only if something changed.

### Show it first: the dry run

```bash title="clean-old.sh"
#!/usr/bin/env bash
set -euo pipefail
dry=yes
if [[ ${1:-} == --really ]]; then dry=no; shift; fi
dir=${1:?usage: clean-old.sh [--really] DIR}
[[ -d $dir ]] || { echo "clean-old.sh: no such directory: $dir" >&2; exit 1; }

run() {
  if [[ $dry == yes ]]; then
    echo "would run: ${*@Q}"
  else
    "$@"
  fi
}

while IFS= read -r -d '' f; do
  run rm -- "$f"
done < <(find "$dir" -type f -name '*.tmp' -print0 | sort -z)
if [[ $dry == yes ]]; then echo "Nothing was changed. Use --really."; fi
```

```bash
mkdir -p work; touch work/a.tmp "work/b c.tmp" work/good.txt
./clean-old.sh work
./clean-old.sh --really work; ls work
```

```text
would run: 'rm' '--' 'work/a.tmp'
would run: 'rm' '--' 'work/b c.tmp'
Nothing was changed. Use --really.
good.txt
```

- All changes go through **one** function, `run`. So the dry run and the real one use the same way, and the dry run tells the truth.
- For dangerous scripts, the dry run is the **default**, and you must ask for the real one.
- `run cmd > file` is a trap. The `>` is done by Bash, before `run` is called. The file would be emptied even in a dry run. Write such steps as a function of their own: `run write_config file`.
- Many tools have it built in: `rsync -n`, `make -n`, `apt -s`, `git clean -n`.

### Ask before you do harm

```bash title="limit.sh"
#!/usr/bin/env bash
set -euo pipefail
max=3
mapfile -d '' -t files < <(find "$1" -type f -print0)
if (( ${#files[@]} > max )) && [[ ${2:-} != --force ]]; then
  echo "This would delete ${#files[@]} files, more than $max. Use --force if this is right." >&2
  exit 3
fi
echo "deleting ${#files[@]} files"      # here, the real rm would stand
```

```bash
mkdir -p many; touch many/{1..9}
./limit.sh many; echo "code $?"
```

```text
This would delete 9 files, more than 3. Use --force if this is right.
code 3
```

A limit saves you from the day on which the variable is empty, the date is wrong, or the list comes from the wrong server. The script behaves "strangely", and stops before it does harm.

### A way back

- **Keep the old one:** `cp -p "$target" "$target.old"`, or with the date in the name. `cp -p` keeps rights and times.
- **Move instead of delete:** `mv` into a directory `trash/2026-12-24/`, and really delete it after 30 days.
- **Small steps.** One server first, then ten, then all. The page about many servers is built on this.
- **Know the point of no return.** Databases, sent e-mails and deleted snapshots do not come back. Put a check in front of such a step, and a clear message.

### Safe on the disk?

After `mv`, the new file is visible to everybody. But it may still be only in the memory of the system. If the power fails in this second, a file system may be left with an empty file. For data that must never be lost, write `sync "$new"` before the `mv`: it waits until the content is really on the disk. For the special of the week, nobody needs this. For a job queue, you do, and we will come back to it there.

## Worked example

**Problem:** the board, done right. It may start at any time, also twice, and the web server can always read it.

1. **Lock**, so that only one is working. Give up at once, because the other one is doing the same work.
2. **Compute**, and check: is there really a result?
3. **Compare**: if the board is already right, leave it. Then its date says when the special really changed.
4. **Replace** in one step, with the right rights.

   ```bash title="board.sh"
   #!/usr/bin/env bash
   set -euo pipefail
   shopt -s nullglob
   die() { echo "board.sh: $2" >&2; exit "$1"; }

   src=${1:?usage: board.sh SALESDIR BOARD}
   out=${2:?usage: board.sh SALESDIR BOARD}

   exec 9> "$out.lock"
   flock -n 9 || die 75 "already running"

   files=("$src"/*.csv)
   (( ${#files[@]} > 0 )) || die 1 "no sales in $src"
   new=$(mktemp "$out.XXXXXX")
   trap 'rm -f -- "$new"' EXIT

   least=$(awk -F';' '$3 ~ /^[0-9]+\r?$/ { n[$2] += $3 } END { for (d in n) print n[d] "\t" d }' \
     "${files[@]}" | sort -k1,1n -k2 | awk -F'\t' 'NR == 1 { print $2 }')
   [[ -n $least ]] || die 1 "no usable line in $src"
   echo "Saturday special: $least. Half price!" > "$new"

   if cmp -s "$new" "$out"; then
     chmod 644 "$out"                    # an old board may have wrong rights
     echo "board.sh: no change"
     exit 0
   fi
   chmod 644 "$new"
   mv -- "$new" "$out"
   echo "board.sh: new special: $least"
   ```

5. **Test: five at the same time, and then once more.**

   ```bash
   for i in 1 2 3 4 5; do ./board.sh /labs/friday/sales live.txt & done 2>&1 | sort | uniq -c
   ./board.sh /labs/friday/sales live.txt
   cat live.txt; ls -l live.txt | cut -d' ' -f1
   ```

   ```text title="Example run"
         4 board.sh: already running
         1 board.sh: new special: chai latte
   board.sh: no change
   Saturday special: chai latte. Half price!
   -rw-r--r--
   ```

   The long line with `least=` has three stations. The first `awk` adds the cups for each drink, and prints `NUMBER tab DRINK`. `sort` puts the smallest number first, and among equal numbers it takes the alphabet. The second `awk` prints the name in line 1. (`head -n 1` would leave early, and with `pipefail`, `sort` could then end with code 141.)

   One made the board, the others went away or found that there was nothing to do. How many of each kind you see is different every time. The board is always right.

## Demo lab

Files are in
[`labs/programming/bash/21-safe-changes`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/21-safe-changes), on your computer `/labs/21-safe-changes` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/setkey.sh [--dry-run] FILE KEY VALUE`. It sets `KEY=VALUE` in a file with settings, and it may be started by many at the same time.

1. If the key is there, its line is replaced, at the same place. If it is there twice, both are replaced. If not, a new line is added at the end. All other lines and comments stay as they are.
2. The value may contain anything except a line break: `&`, `|`, `/`, backslashes. KEY consists of letters, digits, `_` and `.`; otherwise code 2.
3. The file is replaced in one step, and keeps its rights. The old content stays in `FILE.old`.
4. If everything is already right: print `unchanged`, touch nothing. After a change: `changed`.
5. `--dry-run` prints `would change` or `unchanged`, and changes nothing.
6. Twenty calls at the same time with twenty keys: afterwards, all twenty are in the file. (Waiting for the lock, not giving up.) The lock file is `FILE.lock`.
7. If FILE does not exist: code 1.
8. Check it: `bash /labs/21-safe-changes/check.sh ~/bash/setkey.sh`. Expected: `10 of 10 correct`.

<details>
<summary>Solution</summary>

```bash title="setkey.sh"
#!/usr/bin/env bash
set -euo pipefail
die() { echo "setkey.sh: $2" >&2; exit "$1"; }

dry=no
if [[ ${1:-} == --dry-run ]]; then dry=yes; shift; fi
(( $# == 3 )) || die 2 "usage: setkey.sh [--dry-run] FILE KEY VALUE"
file=$1 key=$2 value=$3
[[ $key =~ ^[A-Za-z0-9_.]+$ ]] || die 2 "bad key: '$key'"
[[ $value != *$'\n'* ]] || die 2 "the value must be one line"
[[ -f $file ]] || die 1 "no such file: $file"
file=$(realpath -- "$file")             # if it is a link, change the real file

exec 9> "$file.lock"
flock -w 60 9 || die 75 "somebody else holds $file.lock"

new=$(mktemp "$file.XXXXXX")
trap 'rm -f -- "$new"' EXIT

found=no same=yes
while IFS= read -r line || [[ -n $line ]]; do
  if [[ $line == "$key="* ]]; then
    found=yes
    [[ $line == "$key=$value" ]] || same=no      # one wrong line is enough
    line="$key=$value"
  fi
  printf '%s\n' "$line"
done < "$file" > "$new"
if [[ $found == no ]]; then printf '%s\n' "$key=$value" >> "$new"; fi

if [[ $found == yes && $same == yes ]]; then
  echo "unchanged"
  exit 0
fi
if [[ $dry == yes ]]; then
  echo "would change"
  exit 0
fi
chmod --reference="$file" "$new"
cp -p -- "$file" "$file.old"
mv -- "$new" "$file"
echo "changed"
```

With a loop instead of `sed`, there are no special characters in the value to protect.

The lock is taken **before** the file is read. If it were taken only for writing, two scripts could read the same old content, and the second one would throw away the change of the first.

</details>

## Exercises

**Recall**

1. Why must the temporary file be on the same file system as the target?
2. Why does nobody have to remove a lock of `flock` after a crash?
3. What does "idempotent" mean? Give an example from daily life.

**Apply**

4. Make this idempotent: `echo 'export EDITOR=vim' >> ~/.bashrc`.
5. Start a command in `crontab` only if the last run has finished, without changing the command.
6. Extend `ensure_file` with a check command: replace only if the command accepts the new file.

**Troubleshoot**

7. A script reads a file with a lock, computes for a minute, and writes with a lock. Changes get lost anyway. Why?
8. `sudo` is used for one command: `sudo echo "x" > /etc/app.conf`. It says "Permission denied". Why, and what works?
9. After a script has started a server in the background, the next run says "already running", for days. Why?

**Design**

10. When should a second start wait, and when should it give up?
11. A script works with 500 files, and may be stopped at any time. How does the next run know where to go on?
12. A dry run shows 12 changes. An hour later, somebody starts the real one, and it makes 340. What went wrong in the design?

<details>
<summary>Solutions</summary>

1. Only there, `mv` is a change of a name, and one step. Otherwise it copies.
2. The lock belongs to the open file of the process. When the process ends, the system closes the file.
3. Doing it again changes nothing any more. An elevator button: pressing it five times calls the elevator once.
4. `line='export EDITOR=vim'; grep -qxF "$line" ~/.bashrc || echo "$line" >> ~/.bashrc`. This is enough if the file surely ends with a line break. Otherwise take the function `ensure_line` from this page.
5. `*/5 * * * * flock -n /run/lock/report.lock /usr/local/bin/report.sh`
6. The command as further arguments, `ensure_file TARGET COMMAND ARG...`, because such commands often have options (`nginx -t -c`). After `target=$1`, do a `shift`, and before `mv`: `if (( $# > 0 )); then "$@" "$new" || { rm "$new"; echo "refused" >&2; return 1; }; fi`.
7. Between reading and writing, the lock was free. Somebody else changed the file in this minute. Hold the lock from reading to writing.
8. The `>` is done by your own shell, without `sudo`. `echo "x" | sudo tee /etc/app.conf > /dev/null`. (Better: write next to it, and `sudo mv`.)
9. The server inherited the open number 9, and with it the lock. Start it with `9>&-`.
10. Give up, if the running one does the same work anyway (reports, cleaning). Wait, if each start brings its own work (a new setting, a job).
11. Each file shows its state itself: done files are moved into `done/`, or the result exists. Not a counter in memory. This also works if somebody adds files.
12. The real run computed everything new. For important things, the dry run writes a **plan** into a file, and the real run executes exactly this plan, and stops if the world has changed. A limit for the number of changes would have helped as well.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.sh` adds 1 to a counter in a file. It is started by every order.

```bash title="broken.sh"
#!/usr/bin/env bash
file=${1:-count.txt}
if [ -e "$file.lock" ]; then
  exit 0
fi
touch "$file.lock"
n=$(cat "$file")
echo $((n + 1)) > "$file"
rm "$file.lock"
```

**What Lena reports:** "50 orders came at the same time, and the counter says 17. No error. And yesterday, after a restart of the server, it did not count at all any more, until I found a file with the name `count.txt.lock`."

<details>
<summary>Solution</summary>

1. Between `[ -e ]` and `touch` is a gap. Two scripts can both pass.
2. If the lock is taken, the script gives up, silently and with code 0. But each order must be counted. Here, one must **wait**.
3. After a crash, the file stays, and everybody gives up forever.
4. `>` empties the file first. If the script is stopped then, the counter is empty.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
file=${1:-count.txt}
exec 9> "$file.lock"
flock -w 30 9 || { echo "fixed.sh: no lock for 30 s, not counted" >&2; exit 75; }
n=0
if [[ -s $file ]]; then n=$(< "$file"); fi
[[ $n =~ ^[0-9]+$ ]] || { echo "fixed.sh: $file is damaged" >&2; exit 1; }
echo "$(( 10#$n + 1 ))" > "$file.new"
mv -- "$file.new" "$file"
```

```bash
for (( i = 0; i < 50; i++ )); do ./fixed.sh count.txt & done; wait
cat count.txt
```

```text
50
```

The fixed name `$file.new` is fine here, because only the one with the lock writes it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Why is "write a new file, then `mv`" safe?
- `mv` makes a copy
+ The name changes in one single step
- `mv` waits for all readers
! Readers see the old file or the new one, never a half one.

? Where does the temporary file belong?
+ Next to the target
- Always into `/tmp`
- Into the home directory
! Only on the same file system is `mv` one step.

? Which rights does a file from `mktemp` have?
- Everybody may read it
+ Only the owner may read and write it
- Those of the directory
! For a public file, use `chmod` before the `mv`.

? What does `flock -n 9` do if the lock is taken?
- It waits
- It takes the lock away from the other one
+ It returns an error at once
! `-n` stands for nonblock. With `-w 10`, it waits up to 10 seconds.

? What is the 9 in `exec 9> file`?
- The number of the process
+ A free channel number, chosen by the author
- The strength of the lock
! 3 to 9 are free for you.

? Type the option of `mkdir` that makes it idempotent.
= -p
! If the directory exists, this is no error.

? Which one may run a hundred times without harm?
- `echo "a" >> list`
+ `ln -sfn v2 current`
- `mv a a.old`
! The link always leads to `v2` afterwards.

? `run rm "$f" > log` in a dry run. What happens with `log`?
- Nothing
+ It is emptied or created
- It gets the name of the file
! The `>` belongs to Bash, and is done before `run`.

? The lock file is still there after the script has ended. What do you do?
+ Nothing
- Delete it at the end of the script
- Restart the server
! With `flock`, the lock is free. Deleting the file can even break the lock.

? Two scripts read a counter, add 1, and write. Which part needs the lock?
- Only the writing
- Only the reading
+ Everything from reading to writing
! Otherwise, both can read the same old number.
```

## Common mistakes

- **`sort f > f` and `sed ... f > f`.** You know it: empty.
- **`cp` for the last step.** `cp new target` writes slowly into the target. Readers see half of it. `mv`.
- **A dry run that has its own code.** Then it shows something else than what will happen.
- **Locks on network drives.** On NFS, `flock` depends on version and settings. Test it, or do not rely on it.

## In production

- **systemd timers** never start a service that is still running. This is one lock less to think about. The page about scripts that run alone has more.
- **Two servers for safety:** as soon as the same job can start on both, `flock` is not enough. PostgreSQL has `pg_try_advisory_lock`, Kubernetes has leases.
- **Ansible, Terraform, Puppet** are built from the idea "compare, then change the difference". If your script consists only of `ensure_...` functions, it is time to look at one of them.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: files and paths](/programming/python/09-files-and-paths/) | `os.replace()` is the `mv`, and `fcntl.flock` is the same lock |
| [Go: shared memory](/programming/go/22-shared-memory/) | Inside of one program, a lock is called a mutex, and the lost counter is the first example there, too |

## Oral questions

1. *How do you replace a file that others are reading?* Strong answer: next to it, check, rights, `mv`, why it is one step. ([One step](#one-step-write-next-to-it-then-mv))
2. *How do you prevent two copies of a script?* Strong answer: `flock` on an open file, why not a file with `touch`, what happens after a crash. ([Only one](#only-one-flock))
3. *What is an idempotent script? Give three examples.* Strong answer: goal instead of way, `-p`, `grep || echo`, compare and change. ([Run it twice](#run-it-twice-idempotent))
4. *How do you build a dry run that tells the truth?* Strong answer: one function for all changes, redirections, plan. ([The dry run](#show-it-first-the-dry-run))
5. *A script may delete files. How do you protect others from it?* Strong answer: dry run as default, limit, move instead of delete, checks of variables. ([Ask before you do harm](#ask-before-you-do-harm))

## Cheat sheet

| Task | How |
| --- | --- |
| One step | `new=$(mktemp "$t.XXXXXX"); ... > "$new"; chmod 644 "$new"; mv -- "$new" "$t"` |
| Keep the rights | `chmod --reference="$t" "$new"` |
| Lock | `exec 9> x.lock; flock -n 9 \|\| exit 75` |
| Lock for one command | `flock -n x.lock command` |
| Child without the lock | `command 9>&- &` |
| Line once | `grep -qxF -- "$l" f \|\| echo "$l" >> f` |
| Same content? | `cmp -s a b` |
| Show the change | `diff -u old new` |
| Dry run | `run() { if [[ $dry == yes ]]; then echo "${*@Q}"; else "$@"; fi; }` |

## Primary sources

- `man 1 flock`, `man 2 rename`, `man mktemp`
- [Bash manual: Redirections](https://www.gnu.org/software/bash/manual/bash.html#Redirections)

```next
One at a time, in one step, as often as you like. The board is right again, and the 9 has no more secrets.
On Monday, a script of Lena prints the wrong number. No error, no message, only 40 instead of 52. She stares at the code. It looks right. It looked right yesterday, too. How do you find a fault that says nothing?
/programming/bash/22-debugging/ | Debugging
```
