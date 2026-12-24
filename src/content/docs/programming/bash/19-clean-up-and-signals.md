---
title: Cleaning up and signals
description: Leave no temporary files behind, whatever ends your script, react to Ctrl+C and to a stop from the system, and stop child processes, too.
sidebar:
  label: Cleaning up and signals
  order: 19
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
Lena looks for the reason why the disk was full. In `/tmp`, she finds 312 directories with names like `report.k3Fz9Q`. Each one holds the sales of one night, copied, sorted, and forgotten.
The last line of the script says `rm -rf "$tmp"`. It is a good line. But 312 times, the script did not get that far: an error, a restart, or Mira, who pressed Ctrl+C because it took too long.
"Tidying up at the end is a nice idea," says Omar. "But who tells you that there will be an end?"
```

```guess
? A script ends with `rm -rf "$tmp"`. In which case is the directory removed?
- Always
- Always, except after Ctrl+C
+ Only if the script reaches this line
! An `exit` in the middle, an error with `set -e`, Ctrl+C, a stop by the system: all of them jump over it. There is another place for this line, which nobody jumps over.
```

## The basics first

### "Whatever happens, do this at the end"

```bash title="tidy.sh"
#!/usr/bin/env bash
set -euo pipefail

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"; echo "tidied up"' EXIT

echo "working in a temporary directory"
echo "data" > "$tmp/data.txt"
cp /none "$tmp"
echo "never printed"
```

```bash
./tidy.sh
echo "exit code $?"
```

```text
working in a temporary directory
cp: cannot stat '/none': No such file or directory
tidied up
exit code 1
```

`trap 'commands' EXIT` is a promise: "Bash, when this script ends, no matter how, run these commands first." The exit code stays the one of the error. (Unless you write `exit 0` into the trap yourself. Then this number wins, and each failure looks like a success. So leave `exit` out of an `EXIT` trap, or hand back the old code, as you will see below.)

```boxes
title The line that belongs directly after mktemp
row
seg trap | when this happens ... | purple
seg '...' | ... then run this, read later | blue | 2
seg EXIT | the end of the script, by any way | green
```

Two details make it right:

1. It stands **directly after** `mktemp`. Between the two lines, nothing can happen that would leave something behind.
2. The **single quotes**. The commands are kept as a text, and read only at the end.

This is line 13 of `friday.sh`: `trap 'rm -f "$tmp"' EXIT`, directly after `mktemp`. Tom knew it.

### Somebody knocks: signals

A **signal** is a short message from the system to a process. It has only a name, no text. Three of them are important for scripts:

```cards
person | `INT`, Ctrl+C | A person at the keyboard says: "Stop, please." (interrupt, number 2)
server | `TERM` | The system or an administrator says: "Please finish now." This is what `kill`, `systemctl stop`, `docker stop` and a shutdown send first (number 15)
bad | `KILL` | The system pulls the plug. The process does not get a chance to do anything (number 9)
```

If you do nothing, INT and TERM end your script. In Bash, the `EXIT` trap still runs. With KILL, it does not. There is no way to catch KILL, not in any language.

There is a fourth one, `HUP` ("hang up", number 1). It comes when the terminal closes, for example because the SSH connection is lost. It ends the script, too, with code 129, and the `EXIT` trap runs.

:::tip[First visit?]
`trap '...' EXIT` directly after `mktemp`. That is 90 percent of the matter. Read about child processes when you write your first script that starts something in the background.
:::

## Why this matters

A script that is stopped in the middle leaves traces: temporary files, a lock that blocks the next run, a server in maintenance mode, a half-finished file. Most of these traces do no harm on the first day. They collect.

And stopping is nothing unusual. Every update restarts servers. Kubernetes ends containers all day. A pipeline is cancelled because somebody pushed again. "Can be stopped at any time" is a normal demand for a script in production.

## Objectives

After this page you can:

- create temporary files safely, and have them removed in every case
- say which ends a trap catches, and which not
- react to INT and TERM quickly, and with the right exit code
- stop programs that your script has started
- undo a change if the script ends too early

## Prerequisites

- [Errors](/programming/bash/18-errors/)
- Helpful: the Linux page about [signals](/linux/06-signals/), which explains them from the side of the system

## Mental model

```mermaid
flowchart TD
  A["Last line"] --> X["EXIT trap"]
  B["exit 3"] --> X
  C["set -e, set -u"] --> X
  D["Ctrl+C: INT"] --> X
  E["kill, stop: TERM"] --> X
  X --> Z["End, with the exit code"]
  K["kill -9: KILL"] --> Z2["End, without any trap"]
  P["Power failure"] --> Z2
```

Think of the `EXIT` trap as a door at the only exit of a building. Everybody who leaves goes through it. Only if the building collapses, nobody does. For this case, you need something else: the **next** start must cope with the mess.

There is one hidden back door: `exec program` as the last line. It puts another program in the place of your script. The script does not end, it is replaced, so its trap never runs. (More about `exec` on the [page about processes](/programming/bash/28-processes/).)

## In depth

### `mktemp`

```bash
f=$(mktemp); d=$(mktemp -d); n=$(mktemp ./board.XXXXXX)
ls -ldU "$f" "$d" "$n" | cut -c1-10
echo "${n%.*}"
rm -r "$f" "$d" "$n"
```

```text
-rw-------
drwx------
-rw-------
./board
```

- `ls -U` does not sort, so the lines come in our order: the file, the directory, and the file next to the target.
- `mktemp` creates a file with a name that nobody can guess, and prints the name. `-d` creates a directory. Without a pattern, it takes `/tmp`, or the directory in `TMPDIR`.
- The `XXXXXX` are replaced. The third form makes the file **next to** the target. This is important if you want to `mv` it there later, as Tom does: inside one file system, `mv` is a single step.
- **Only you may read it** (`-rw-------`). Remember this. In the lesson about safe changes, Tom's board has a problem because of it.
- Never build the name yourself, such as `/tmp/report.$$`. (`$$` is the number of the process.) It can be guessed, and somebody can put a link with this name there before you.

For several temporary files, make **one** directory and put all of them into it. Then the trap has only one thing to do.

### One trap per signal

A second `trap ... EXIT` **replaces** the first one. If several parts of your script must tidy up, let them share one function:

```bash title="cleanup.sh"
#!/usr/bin/env bash
set -euo pipefail

tmp="" lock=""
cleanup() {
  local code=$?
  trap - EXIT
  if [[ -n $lock ]]; then rmdir "$lock"; echo "lock removed"; fi
  if [[ -n $tmp ]]; then rm -rf "$tmp"; echo "files removed"; fi
  echo "ends with code $code"
  exit "$code"
}
trap cleanup EXIT

tmp=$(mktemp -d)
mkdir my.lock
lock=my.lock
grep -q tea /none
```

```bash
./cleanup.sh
echo "exit code $?"; ls -d my.lock
```

```text
grep: /none: No such file or directory
lock removed
files removed
ends with code 2
exit code 2
ls: cannot access 'my.lock': No such file or directory
```

- The trap is set first, and the variables are empty. The function only removes what is really there. So it is right at every moment.
- `$?` at the beginning of the function is the code with which the script ends. Save it at once, because the next command changes it. And give it back at the end with `exit "$code"`.
- **One exception:** if a signal such as TERM ends the script, and you have no trap for TERM, `$?` in here is only the code of the last command. It may be 0, although the script was stopped in the middle. So never conclude "code 0, so everything is done". Either add the two traps from the section [INT and TERM](#int-and-term), or let the last line of the script set `finished=yes`, and ask for this.
- `lock=my.lock` comes **after** `mkdir`. If `mkdir` failed because somebody else has the lock, we would otherwise remove **their** lock. This fault is in many scripts.
- `trap - EXIT` removes the trap, so that the function cannot run twice.

**When there are more things to tidy up.** In a longer script, a list is easier than many variables. Each part of the script hangs its own step on the list, directly after it has made something. At the end, the list is done **backwards**:

```bash title="steps.sh"
#!/usr/bin/env bash
set -euo pipefail

steps=()
at_end() { steps+=("$1"); }
run_steps() {
  local i
  for (( i = ${#steps[@]} - 1; i >= 0; i-- )); do "${steps[i]}" || true; done
}
trap run_steps EXIT

remove_dir()  { rm -rf "$dir"; echo "3. directory removed"; }
stop_server() { kill "$server"; echo "2. server stopped"; }
say_goodbye() { echo "1. goodbye"; }

dir=$(mktemp -d);       at_end remove_dir
sleep 60 & server=$!;   at_end stop_server
at_end say_goodbye
echo "working in the directory, with the server"
sleep 0.5            # a real script works here. See below, why we need this pause
```

```bash
./steps.sh
```

```text
working in the directory, with the server
1. goodbye
2. server stopped
3. directory removed
```

What do `&`, `$!` and `kill` do here? `sleep 60 &` starts a program in the background (it plays the server). `$!` is the number of this program, and `kill` with this number stops it. The next part of the page explains the three slowly.

Why the pause? Directly after `&`, the new process is still a copy of Bash, with our `trap` in it. It needs a moment until it has become `sleep`. A `kill` in this same moment can hit the copy, and then "directory removed" appears twice, or the signal gets lost. In a real script, there is work between the start and the end, and nobody notices.

The `|| true` lets the list go on if one step fails, for example because the server has already ended. Without it, `set -e` would stop the cleaning in the middle.

Why backwards? What comes later is built on what came before. The server uses the directory, so the server must go first. It is like getting undressed: the shoes come off before the socks. (The list holds names of functions, not whole commands as text. So there is nothing to split and nothing to quote.)

### Start something and wait for it

For the next examples, you need four small tools. Each program that runs has a number, its **PID** (process ID):

| You write | Means |
| --- | --- |
| `sleep 3 &` | Start it in the **background**. The script goes on at once |
| `$!` | The number of the program that was started last in the background |
| `wait "$pid"` | Wait until the program with this number has ended, and take over its exit code |
| `kill "$pid"` | Send it the signal TERM. (`kill -INT` sends INT, but programs that a script has started with `&` ignore INT. For your own children, take TERM) |

```bash title="four.sh"
#!/usr/bin/env bash
sleep 30 &
pid=$!
echo "started, and I am already here"
kill "$pid"
wait "$pid"
echo "it ended with code $?"
```

```bash
./four.sh
```

```text
started, and I am already here
it ended with code 143
```

Nobody waited 30 seconds. `kill` stopped the `sleep`, and `wait` reported 143, which is 128 + 15, the number of TERM. (Bash may also print a line such as `Terminated`.) Background programs have a [page of their own](/programming/bash/28-processes/) later.

### INT and TERM

Often, the `EXIT` trap is enough. Take own traps for signals if you want to say something, or if the exit code matters:

```bash title="stop.sh"
#!/usr/bin/env bash
trap 'echo "tidied up"' EXIT
trap 'echo "stopped by a person"; exit 130' INT
trap 'echo "stopped by the system"; exit 143' TERM
echo "working"
sleep 3 & wait $!
echo "finished"
```

We play both roles in one line: start the script in the background, wait a second, send TERM, and ask for its exit code:

```bash
./stop.sh & sleep 1; kill -TERM $!; wait $!; echo "exit code $?"
```

```text
working
stopped by the system
tidied up
exit code 143
```

- The usual exit code is 128 + the number of the signal: 130 for INT, 143 for TERM. The caller can see that it was no error of the script. But it must look: a loop in another script that calls yours goes on with the next round after a 130. `./inner.sh || exit` stops it.
- **Always write `exit`** in such a trap. Without it, the script goes on after the trap with the next line. Ctrl+C would then only skip one step.
- `trap '' INT` (an empty text) ignores the signal. Use it only for a few lines that may not be interrupted.

### Why does my script react so slowly?

Bash runs a trap only **between** two commands. While a program is running in the foreground, the trap waits:

```bash title="slow.sh"
#!/usr/bin/env bash
trap 'echo "trap after $SECONDS s"; exit 143' TERM
if [[ $1 == direct ]]; then
  sleep 4
else
  sleep 4 & wait $!
fi
```

```bash
./slow.sh direct & sleep 1; kill $!; wait $!
./slow.sh wait & sleep 1; kill $!; wait $!
```

```text
trap after 4 s
trap after 1 s
```

```scene
title The bell rings. When does somebody open?
s server 0,0.6 "System" "sends TERM"
b person 50,0.6 "Bash" "your script"
p gear 100,0.6 "sleep 4" "the program"
step Way 1: the program runs in the foreground. Bash stands next to it and waits. | b>p "run" blue | hi p
step TERM arrives after one second. Bash notes it, but does nothing before the program has ended. | s>b "TERM" red | hi p
step After 4 seconds, the program is ready. Only now the trap runs. | p>b "end" gray | hi b
step Way 2: the program runs in the background, and Bash is in wait. TERM interrupts wait, and the trap runs at once. | s>b "TERM" green | hi b
```

(`SECONDS` counts the seconds since the start of the script.) `docker stop` waits 10 seconds, and then sends KILL. So a script with a long program in the foreground never comes to its trap. The cure: start the program in the background with `&`, and `wait` for it. A signal interrupts `wait` at once. (If your trap does **not** end the script, mind this: the interrupted `wait` returns 128 + the number of the signal, although the program is still running. To get its real code, call `wait` with the same number again.)

With Ctrl+C, it is different: the terminal sends INT to **all** programs in the foreground at the same time, also to your `sleep`. This is why nobody notices the problem by hand, only later on the server.

### Do not leave children behind

If a script ends, the programs that it started in the background live on:

```bash title="children.sh"
#!/usr/bin/env bash
set -u
pids=()
cleanup() {
  if (( ${#pids[@]} )); then
    kill "${pids[@]}" 2>/dev/null
    wait "${pids[@]}" 2>/dev/null
  fi
  echo "children stopped"
}
trap cleanup EXIT
trap 'exit 143' TERM

sleep 300 & pids+=("$!")
sleep 301 & pids+=("$!")
echo "started ${#pids[@]}"
wait
```

```bash
./children.sh & sleep 1; pgrep -fc '^sleep 30'
kill $!; wait $!; pgrep -fc '^sleep 30'
```

```text
started 2
2
children stopped
0
```

(`pgrep -fc` counts the processes whose command line fits the pattern.) First 2, then 0. `kill` asks the children, and `wait` waits until they are gone. The page about processes explains more.

### Undo

Tidying up is not only about files. Sometimes you must turn something back, but only if it went wrong:

```bash title="maintenance.sh"
#!/usr/bin/env bash
set -euo pipefail
page=maintenance.html

back() {
  if [[ -e $page ]]; then
    rm "$page"
    echo "shop is open again"
  fi
}
trap back EXIT

echo "we are back soon" > "$page"
echo "shop is closed"
"$@"
echo "update done"
```

```bash
./maintenance.sh true; echo "code $?"
./maintenance.sh false; echo "code $?"
```

```text
shop is closed
update done
shop is open again
code 0
shop is closed
shop is open again
code 1
```

Set the trap **before** the change, not after it. In between is exactly the moment in which somebody presses Ctrl+C.

### And if the plug is pulled?

After `kill -9` or a power failure, no trap has run. A robust script expects this:

- **Look at the start.** Is there an old lock whose process does not live any more? A half file `x.new`? Remove it, or stop with a message.
- **Use things that the system tidies up itself.** A lock with `flock` disappears together with the process, always. (This is lines 10 and 11 of `friday.sh`, and the topic of the page after the next one.) On a server with systemd, `PrivateTmp=yes` gives a service its own `/tmp`, which is removed when it stops.
- **Old temporary files:** on many systems, `systemd-tmpfiles` removes what has been in `/tmp` for a long time.
- **Never let a half result stand under the good name.** New file, then `mv`. If the plug is pulled before the `mv`, the old file is still good.

## Worked example

**Problem:** a script downloads a large file into a directory. It may be cancelled at any time. Nobody may ever see a half file.

1. **What can be left behind?** The half file. So it gets a temporary name in the **same** directory.
2. **What does a second start do?** It begins again. An old half file does not disturb, because each one has its own name.
3. **How quickly must it stop?** At once. So the download runs in the background, and we wait.

   ```bash title="fetch.sh"
   #!/usr/bin/env bash
   set -euo pipefail
   target=${1:?usage: fetch.sh TARGET COMMAND...}
   shift

   part="" child=""
   cleanup() {
     local code=$?
     if [[ -n $child ]]; then kill "$child" 2>/dev/null || true; fi
     if [[ -n $part ]]; then rm -f -- "$part"; fi
     exit "$code"
   }
   trap cleanup EXIT
   trap 'echo "fetch.sh: stopped, $target was not changed" >&2; exit 143' TERM
   trap 'echo "fetch.sh: stopped, $target was not changed" >&2; exit 130' INT

   part=$(mktemp "$target.XXXXXX")
   "$@" > "$part" &
   child=$!
   wait "$child"
   child=""
   chmod 644 "$part"
   mv -- "$part" "$target"
   part=""
   echo "fetch.sh: $target is complete"
   ```

4. **Test three ends:** good, an error, and a stop in the middle. A slow download can be played by a small command:

   ```bash
   ./fetch.sh a.iso echo "all data"
   ./fetch.sh b.iso false; echo "code $?"
   ./fetch.sh c.iso bash -c 'echo half; sleep 30' & sleep 1
   ls *.iso*; kill $!; wait $!; echo "code $?"
   ls *.iso*
   ```

   ```text title="Example run"
   fetch.sh: a.iso is complete
   code 1
   a.iso
   c.iso.cYKb7x
   fetch.sh: stopped, c.iso was not changed
   code 143
   a.iso
   ```

   (`chmod 644` stands in the script because `mktemp` makes a file that only you can read. 644 means: the owner may read and write, all others may read.)

5. **Read the two lists.** While it ran, there was a file `c.iso.` with six random characters. Afterwards, nothing. And nobody ever saw a `c.iso`.

## Demo lab

Files are in
[`labs/programming/bash/19-clean-up`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/19-clean-up), on your computer `/labs/19-clean-up` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/with-flag.sh FLAG COMMAND...`. While the command runs, a file FLAG exists. Other programs can see from it that work is going on.

1. If FLAG exists already: message, exit code 75, and the file **stays**.
2. The file contains the number of your process (`$$`) while the command runs.
3. The exit code is that of the command.
4. At the end, FLAG is gone: after success, after an error, after INT and after TERM.
5. After TERM, the script ends within a second with code 143, and the command is stopped, too. After INT: 130.
6. Fewer than two arguments: exit code 2.
7. Check it: `bash /labs/19-clean-up/check.sh ~/bash/with-flag.sh`. Expected: `9 of 9 correct`.

A hint for "create it, but only if it does not exist": with `set -C` (noclobber), `> file` is an error if the file exists. In round brackets, the switch is valid only for this one line. (`$$`, the number of the script, stays the same in round brackets.) The exit code 75 is an old custom for "not now, try again later".

<details>
<summary>Solution</summary>

```bash title="with-flag.sh"
#!/usr/bin/env bash
set -u
if (( $# < 2 )); then
  echo "usage: with-flag.sh FLAG COMMAND..." >&2
  exit 2
fi
flag=$1
shift

mine="" child=""
cleanup() {
  if [[ -n $child ]]; then
    kill "$child" 2>/dev/null
    wait "$child" 2>/dev/null
  fi
  if [[ -n $mine ]]; then rm -f -- "$mine"; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if ! ( set -C; echo "$$" > "$flag" ) 2>/dev/null; then
  [[ -e $flag ]] || { echo "with-flag.sh: cannot create $flag" >&2; exit 1; }
  echo "with-flag.sh: $flag exists, somebody is working" >&2
  exit 75
fi
mine=$flag

"$@" <&0 &               # <&0: a command in the background would otherwise get an empty input
child=$!
wait "$child"
code=$?
child=""
exit "$code"
```

Between the creation of the file and `mine=$flag`, there is a tiny gap. If the signal arrives exactly there, the file stays. For real locks, `flock` is better, because it has no such gap.

</details>

## Exercises

**Recall**

1. Which ends of a script does an `EXIT` trap catch, and which not?
2. Why do the commands of a trap stand in single quotes?
3. What happens if you write `trap 'a' EXIT` and later `trap 'b' EXIT`?

**Apply**

4. A script switches off the display of what you type, with `stty -echo`, for a password. Make sure that it is restored in every case. (`stty -g` prints the present settings of the terminal, and `stty "$old"` sets them again.)
5. Print at the end of each script how long it ran, without changing the rest of the script.
6. Ignore Ctrl+C during one line, and allow it again afterwards.

**Troubleshoot**

7. After Ctrl+C, a script prints `tidied up`, and then goes on with the next step. What is missing?
8. A container with a Bash script always needs 10 seconds to stop. Why?
9. `tmp=$(mktemp -d); trap "rm -rf $tmp" EXIT` works, until somebody sets `TMPDIR` to a directory with a space in its name. What happens then?

**Design**

10. A script puts 20 servers into maintenance mode, one after the other. At server 12, it is stopped. What must the cleanup know?
11. Which things should a script not remove, even after an error?
12. Your cleanup itself can fail or hang. What do you do?

<details>
<summary>Solutions</summary>

1. The last line, `exit`, errors with `set -e` or `-u`, INT, TERM. Not: KILL, a power failure, and `exec` with another program.
2. So that they are read only when the trap runs. The variable may still be empty or different when the trap is set.
3. Only `b` runs.
4. ```bash title="secret.sh" norun
   #!/usr/bin/env bash
   old=$(stty -g)
   trap 'stty "$old"' EXIT
   stty -echo
   read -r -p "Password: " secret
   ```

   `stty -g` prints the settings in a form that `stty` reads again. (For passwords, `read -s` is easier. It does the same itself.)
5. `trap 'echo "${0##*/}: $SECONDS s" >&2' EXIT`
6. `trap '' INT`, then the line, then `trap - INT`.
7. `exit 130` in the trap for INT.
8. TERM arrives, but Bash waits for the program in the foreground, or nobody has set a trap (the first process in a container ignores TERM without one). After 10 seconds comes KILL. In the background with `wait`, or `exec` for the last program.
9. In double quotes, the name is put in when the trap is set, without quotes around it. `rm -rf /my dir/tmp.x` tries to remove two other paths. Single quotes outside, double quotes inside.
10. Which servers **it** has put into this mode, in an array or, better, in a file that survives a crash. Servers that were in maintenance mode before must stay in it.
11. What one needs to find the reason: logs, the file that caused the error. Many scripts have a switch such as `KEEP=1` that keeps the temporary directory and prints its name.
12. Keep it short and simple. Commands with a time limit (`timeout 5`), `|| true` behind each part so that the others run, too, and a message about what is left.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh FILE` sorts a file in a temporary directory, protected by a lock.

```bash title="broken.sh"
#!/usr/bin/env bash
set -e
trap 'rm -rf /tmp/sort.$$; rm -rf sort.lock; echo tidied up' EXIT
trap 'echo stop' INT TERM
mkdir sort.lock
mkdir /tmp/sort.$$
sort "$1" > /tmp/sort.$$/out
sleep 2
mv /tmp/sort.$$/out "$1"
```

**What Lena reports:** "If I start it twice, the second one says that the lock exists. Good. But after this, the lock is gone, although the first one is still running! And `kill` with its number prints `stop`, but does not stop it."

<details>
<summary>Solution</summary>

1. The second script fails at `mkdir`, `set -e` ends it, and its `EXIT` trap removes the lock of the first one. Remember what is **yours**, after you have it.
2. The trap for INT and TERM has no `exit`.
3. `/tmp/sort.$$` can be guessed. `mktemp -d`.
4. `mv` from `/tmp` to another file system is a copy, not one step. The temporary file belongs next to the target.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
file=${1:?usage: fixed.sh FILE}
new="" lock=""
cleanup() {
  if [[ -n $new ]]; then rm -f -- "$new"; fi
  if [[ -n $lock ]]; then rmdir -- "$lock"; echo "tidied up"; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

mkdir sort.lock || { echo "somebody else is working" >&2; exit 75; }
lock=sort.lock
new=$(mktemp "$file.XXXXXX")
chmod --reference="$file" "$new"      # mktemp gives rights only to you, take those of the old file
sort -- "$file" > "$new"
sleep 2 & wait $!
mv -- "$new" "$file"
new=""
```

```bash
printf 'c\na\nb\n' > list.txt
./fixed.sh list.txt & sleep 1
./fixed.sh list.txt; echo "second: code $?"; ls -d sort.lock
wait; head list.txt
```

```text
mkdir: sort.lock: File exists
somebody else is working
second: code 75
sort.lock
tidied up
a
b
c
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Type the name of the trap that runs at every normal end of a script.
= EXIT
! Also after `exit`, after errors with `set -e`, and after INT and TERM.

? Which signal can no script catch?
- INT
- TERM
+ KILL
! The system ends the process without asking it.

? Where does `trap 'rm -rf "$tmp"' EXIT` belong?
- To the last line
+ Directly after `mktemp`
- Into each function
! So there is no moment in which something can be left behind.

? What does Ctrl+C send?
+ INT
- TERM
- KILL
! To all programs in the foreground of this terminal.

? A trap for TERM has no `exit`. What happens after a TERM?
- The script ends
+ The script goes on
- The script starts again
! The trap replaces the normal reaction. You must end it yourself.

? Why does a script not react to TERM while `sleep 300` runs in the foreground?
- `sleep` catches the signal
+ Bash runs traps only between two commands
- TERM works only in the terminal
! `sleep 300 & wait $!` reacts at once.

? Type the exit code for "ended by TERM" (128 + 15).
= 143
! 130 is the one for INT.

? The second start of a script removes the lock of the first one. Why?
+ Its cleanup removes the lock without asking if it is its own
- `mkdir` is too slow
- `trap` is valid for all scripts
! Set the variable only after you have the lock.

? You need five temporary files. What is best?
- Five times `mktemp` with five traps
+ One directory from `mktemp -d`
- Files with `$$` in the name
! One trap, one `rm`. And a second EXIT trap would replace the first.

? What helps against traces after a power failure?
- A trap for KILL
- `set -e`
+ A start that expects old traces, and results that appear only with `mv`
! No trap runs then. The next start must cope with it.
```

## Common mistakes

- **`trap cleanup EXIT INT TERM`.** The cleanup runs twice: for the signal, and then for the end. `EXIT` alone, or signals that only call `exit`.
- **Double quotes around the commands.** The values of now, not of later.
- **A cleanup that uses `cd`** or variables that may be empty. `rm -rf "$tmp/"*` with an empty `tmp` begins at the root of the disk. Check with `[[ -n $tmp ]]`.
- **`kill -9` as a habit.** It takes from other programs the chance to tidy up. First TERM, then wait, then perhaps KILL.

## In production

- **systemd** sends TERM and, after 90 seconds, KILL (`TimeoutStopSec`). It sends TERM to all processes of a service, also to children.
- **Kubernetes** gives 30 seconds (`terminationGracePeriodSeconds`), **Docker** 10. Test your script with `docker stop`, and look at the time.
- **CI systems** cancel jobs with INT or TERM. A script that has created cloud servers must remove them then. Somebody pays for them.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: errors](/programming/python/10-errors/) | `with` and `finally` tidy up at the end of a block, not only at the end of the program |
| [Go: context](/programming/go/23-context/) | `defer` at the end of a function, and a signal cancels all work that listens |
| [Rust: smart pointers](/programming/rust/21-smart-pointers/) | A value tidies up itself when it is no longer needed |

## Oral questions

1. *How do you make sure that temporary files disappear?* Strong answer: `mktemp -d`, `EXIT` trap directly after it, one function, what is not caught. ([The basics](#whatever-happens-do-this-at-the-end))
2. *What happens at `docker stop` with a container that runs a script?* Strong answer: TERM, foreground programs, 10 seconds, KILL; `wait` or `exec`. ([Why so slowly?](#why-does-my-script-react-so-slowly))
3. *Why must a cleanup know what belongs to it?* Strong answer: the lock of somebody else, variables set after success. ([One trap per signal](#one-trap-per-signal))
4. *What are the exit codes 130, 137 and 143?* Strong answer: 128 + 2, 9, 15; who sends them. ([INT and TERM](#int-and-term))
5. *How do you protect yourself against `kill -9`?* Strong answer: not with traps; `flock`, `mv` at the end, checks at the start. ([If the plug is pulled](#and-if-the-plug-is-pulled))

## Cheat sheet

| Task | How |
| --- | --- |
| Temporary directory | `tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT` |
| Temporary file for `mv` | `new=$(mktemp "$target.XXXXXX")` |
| Function as a trap | `trap cleanup EXIT` |
| Code in the cleanup | `local code=$?` as the first line |
| Ctrl+C, stop | `trap 'exit 130' INT; trap 'exit 143' TERM` |
| React at once | `cmd & wait $!` |
| Ignore, reset | `trap '' INT`, `trap - INT` |
| Show all traps | `trap -p` |
| Stop children | `kill "${pids[@]}"; wait` |

## Primary sources

- [Bash manual: `trap`](https://www.gnu.org/software/bash/manual/bash.html#Bourne-Shell-Builtins) and [Signals](https://www.gnu.org/software/bash/manual/bash.html#Signals)
- `man 7 signal`, `man mktemp`

```next
Your scripts stop honestly, and they leave a clean table.
Mira wants to use one of them herself. She types `./report.sh --help`. The script answers: `no such directory: --help`. She looks at Lena. Lena looks at the floor.
/programming/bash/20-options/ | Options and settings
```
