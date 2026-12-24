---
title: Many servers
description: Run commands on other computers from a script, quote for the far side, send whole scripts, work on many servers at once, and report who failed.
sidebar:
  label: Many servers
  order: 35
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3 and OpenSSH. The servers are four small SSH servers on your own computer. Time: about 90 minutes with the lab.*

```story
Lena has written a loop: for each of the forty servers, ask for the version. It answers for the first one, and ends. No error. Just one line.
"Maybe the other 39 are down?" she says.
"No," says Omar. "The first one has eaten your list."
```

```guess
? You run `ssh web1 cat "my file.txt"`. The file exists on web1. What happens?
- The file is shown
+ `cat: my: No such file or directory`
- SSH asks for the password again
! Your shell removes the quotes, SSH glues the words together with spaces, and the shell on the **other** side splits them once more. Two shells read each command. This explains most of the faults with SSH in scripts.
```

## The basics first

### A command on another computer

`ssh SERVER COMMAND` runs one command on another computer and comes back. Its output appears on your screen, as if it had run here. If SSH is new for you, read [the Linux page about SSH](/linux/12-ssh/) first: keys, `known_hosts`, and `~/.ssh/config`.

For practice, the lab folder has a script that starts four tiny servers on your own computer. They listen only on `127.0.0.1`, need no root, and live in the directory `~/servers`. (You need the package `openssh-server`.)

```bash
bash /labs/35-many-servers/servers.sh start
mkdir -p ~/.ssh && touch ~/.ssh/config
{ echo "Include ~/servers/ssh_config"; cat ~/.ssh/config; } > ~/.ssh/new
chmod 600 ~/.ssh/new && mv ~/.ssh/new ~/.ssh/config
ssh web1 hostname
ssh till1 'hostname; cat app/version'
```

```text
running: web1 web2 web3 till1
web1
till1
1.2.0
```

`Include` at the top of your configuration loads the names `web1`, `web2`, `web3` and `till1`. There is a fifth name, `broken1`. It leads to a door behind which nobody listens. We need it to practise failure. (`chmod 600`: SSH refuses a configuration that others may change.) (Run this block only once. At the end of the page, you will find the commands that remove everything again.)

### The exit code comes back

```bash
ssh web1 true; echo "code $?"
ssh web1 'exit 7'; echo "code $?"
ssh broken1 true; echo "code $?"
```

```text
code 0
code 7
ssh: connect to host 127.0.0.1 port 1: Connection refused
code 255
```

| Code | Means |
| --- | --- |
| 0 to 254 | The code of the command on the other side |
| 255 | SSH itself failed: not reachable, wrong key, connection broken |

This difference is worth gold in a report. "The check failed" and "nobody is there" are two different phone calls.

### The loop that ends after one round

```bash title="hosts"
web1
web2
web3
```

```bash title="one-only.sh"
#!/usr/bin/env bash
while read -r host; do
  ssh "$host" hostname
done < hosts
echo "-- and now with -n"
while read -r host; do
  ssh -n "$host" hostname
done < hosts
```

```bash
./one-only.sh
```

```text
web1
-- and now with -n
web1
web2
web3
```

SSH hands its standard input on to the other side, in case the command there wants to read. In the loop, the standard input is the list. So the first `ssh` takes all other names with it. `-n` gives it `/dev/null` instead. You know this trap from `read` with `< /dev/null`.

:::tip[First visit?]
`ssh -n`, code 255, single quotes around the far command, and `BatchMode`. With them, a simple loop over ten servers works well. Come back for the parallel version when you have more.
:::

## Why this matters

Sooner or later, one computer becomes many. What you do by hand on one costs forty times as much on forty, and on each one, you can make a different mistake.

A loop with SSH is the simplest tool for this. It needs nothing on the other side except SSH. And tools such as Ansible do the same underneath, so whoever understands this page also understands their error messages.

## Objectives

After this page you can:

- run commands on other computers and tell apart the kinds of failure
- quote so that values arrive whole on the other side
- send a script or a function with arguments
- set the options without which SSH hangs in scripts
- ask many servers side by side, and print an orderly report
- make changes step by step: one, some, all
- say when a loop is no longer enough

## Prerequisites

- [Quoting](/programming/bash/03-quoting/), [Work in parallel](/programming/bash/30-parallel/), [Security](/programming/bash/32-security/)
- Keys and configuration of SSH: [SSH](/linux/12-ssh/)

## Mental model

```mermaid
sequenceDiagram
  participant A as Your shell
  participant S as ssh
  participant B as Shell on web1
  participant C as Command
  A->>S: words, quotes already removed
  S->>B: ONE text, joined with spaces
  B->>C: splits, expands, starts
  C-->>A: output, errors, exit code
```

SSH does not send a list of words, but **one text**. On the other side, a shell reads it as if you had typed it there. Watch the quotes disappear:

```boxes
title You type: ssh web1 cat "price list.txt"
row your shell makes 4 words
seg ssh | | gray
seg web1 | | gray
seg cat | | blue
seg price list.txt | one word, quotes are gone | green | 2
row SSH sends 1 text
seg cat price list.txt | joined with spaces | orange
row the far shell makes 3 words
seg cat | | blue
seg price | a file? | red
seg list.txt | another one? | red
```

```boxes
title You type: ssh web1 "cat ${file@Q}"
row SSH sends 1 text
seg cat 'price list.txt' | with new quotes in it | orange
row the far shell makes 2 words
seg cat | | blue
seg price list.txt | one word | green | 2
```

## In depth

### Two shells read

Who expands the `$`?

```bash
name=laptop
ssh web1 "echo $name on $(hostname)"
ssh web1 'echo $name on $(hostname)'
```

```text
laptop on beans
on web1
```

- Double quotes: your shell expands before sending. (`beans` is the name of the test computer.)
- Single quotes: the text is sent as it is, and the other side expands. `name` does not exist there.

So the rule: **single quotes for the program, and values by themselves.** And how do values get across whole? With `${x@Q}`, which wraps a value so that a shell reads it back as the same value:

```bash title="quote-far.sh"
#!/usr/bin/env bash
file='price list.txt'
ssh -n web1 "echo 'tea 2.80' > ${file@Q}"
echo "-- without protection"; ssh -n web1 cat "$file"
echo "-- with @Q";            ssh -n web1 "cat ${file@Q}"
args=(printf '[%s]\n' 'a  b' '$HOME' 'x;y')
echo "-- a whole array";      ssh -n web1 "${args[*]@Q}"
```

```bash
./quote-far.sh 2>&1
```

```text
-- without protection
cat: price: No such file or directory
cat: list.txt: No such file or directory
-- with @Q
tea 2.80
-- a whole array
[a  b]
[$HOME]
[x;y]
```

`"${args[*]@Q}"` protects each element and joins them with spaces. This one line sends any command safely. (On the other side there must be Bash, because `@Q` can write forms such as `$'\n'` that a small `sh` does not know.)

### Send a script

More than one line? Then do not play with quotes. Send a program through the standard input:

```bash title="far-check.sh"
#!/usr/bin/env bash
# runs on the other side: far-check.sh MIN_VERSION
set -euo pipefail
have=$(cat app/version)
if [[ $have == "$1" ]]; then echo "$(hostname): up to date"; else echo "$(hostname): has $have, needs $1"; fi
```

```bash
ssh web1 bash -s -- 1.2.0 < far-check.sh
ssh web2 bash -s -- 1.3.0 < far-check.sh
```

```text
web1: up to date
web2: has 1.2.0, needs 1.3.0
```

- `bash -s` reads the program from the standard input, and what comes after `--` are its arguments.
- Nothing is copied, nothing stays behind.
- Arguments with spaces need `${x@Q}`, because they travel in the command line.
- The far program has no free standard input any more. If something in it reads (`apt`, `ssh`, `read`), it eats the rest of the script. Give those `< /dev/null`.

A function goes across with its definition: `declare -f` prints it as text.

```bash
greet() { echo "$1 from $(hostname)"; }
ssh -n web3 "$(declare -f greet); greet 'good morning'"
```

```text
good morning from web3
```

### Options for scripts

SSH was made for people. It asks questions, and it waits. In scripts, you must forbid both:

| Option | Why |
| --- | --- |
| `-o BatchMode=yes` | Never ask for a password or a passphrase, fail instead |
| `-o ConnectTimeout=5` | Not two minutes for a server that is switched off |
| `-o ServerAliveInterval=15 -o ServerAliveCountMax=3` | Notice after 45 seconds that the other side is gone |
| `-n` | Leave my standard input alone |
| `-T` | No terminal. This is already so if there is a command. It avoids a warning with `ssh host < script` |

They fit into an array: `ssh_options=(-n -o BatchMode=yes -o ConnectTimeout=5)`, then `ssh "${ssh_options[@]}" "$host" ...`. Or into `~/.ssh/config` of the user who runs the script.

**Unknown host keys:** never switch off the check with `StrictHostKeyChecking=no`. Then you do not notice if somebody else answers. Collect the keys once in a trusted way, or use `accept-new`: new servers are accepted, but a **changed** key is still an alarm.

### A list of servers

A text file goes a long way. With a second column, you have groups:

```bash title="servers.txt"
# name  role
web1    web
web2    web
web3    web
till1   till
```

```bash title="group.sh"
#!/usr/bin/env bash
# group.sh ROLE: prints the names
while read -r name role _; do
  [[ -z $name || $name == \#* ]] && continue
  [[ $1 == all || $role == "$1" ]] && echo "$name"
done < servers.txt
```

```bash
./group.sh web | paste -sd' '
./group.sh till
```

```text
web1 web2 web3
till1
```

(`paste -sd' '` joins all lines into one, with a space between.) The best list is the one that already exists: from the cloud provider, the monitoring, or the inventory. A list that must be kept by hand is wrong after a month.

### Many at once

You know the parts from the page about parallel work: a limit, a file for each, collecting at the end.

```bash title="ask-all.sh"
#!/usr/bin/env bash
# ask-all.sh 'COMMAND' < names
set -uo pipefail
max=20
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mapfile -t hosts
for i in "${!hosts[@]}"; do
  (( i >= max )) && wait -n
  { ssh -n -o BatchMode=yes -o ConnectTimeout=5 "${hosts[i]}" "$1" > "$tmp/$i" 2>&1
    echo $? > "$tmp/$i.code"; } &
done
wait
for i in "${!hosts[@]}"; do
  case $(< "$tmp/$i.code") in
    0)   printf '%-8s ok           %s\n' "${hosts[i]}" "$(tail -n 1 "$tmp/$i")" ;;
    255) printf '%-8s UNREACHABLE  %s\n' "${hosts[i]}" "$(tail -n 1 "$tmp/$i")" ;;
    *)   printf '%-8s FAILED       %s\n' "${hosts[i]}" "$(tail -n 1 "$tmp/$i")" ;;
  esac
done
```

```bash
printf '%s\n' web1 broken1 till1 | ./ask-all.sh 'cat app/version'
printf '%s\n' web1 till1 | ./ask-all.sh 'cat app/versoin'
```

```text
web1     ok           1.2.0
broken1  UNREACHABLE  ssh: connect to host 127.0.0.1 port 1: Connection refused
till1    ok           1.2.0
web1     FAILED       cat: app/versoin: No such file or directory
till1    FAILED       cat: app/versoin: No such file or directory
```

```scene
title One command, three answers
a terminal 0,0.8 "ask-all.sh" "your computer"
b server 100,0 "web1" "works"
c bad 100,0.8 "broken1" "nobody there"
d server 100,1.6 "till1" "works"
step All start at the same time, each with its own output file. | a>b "ssh" blue ; a>c "ssh" blue ; a>d "ssh" blue | hi a
step web1 and till1 answer. Code 0 and one line of text. | b>a "1.2.0" green ; d>a "1.2.0" green | hi b,d
step broken1 does not answer. After 5 seconds at most, SSH gives up: code 255. | c>a "255" red | hi c
step Only when all are finished does the report appear, in the order of the list. | | hi a
```

### One connection for many commands

Each `ssh` greets, checks keys, and logs in. That costs time. If a script needs several commands on the same server, keep the connection open. (`mktemp -u` only invents a free name, and creates nothing, because `ssh` wants to create this file itself.)

```bash title="reuse.sh"
#!/usr/bin/env bash
ms() { echo $(( (${EPOCHREALTIME/./} - start) / 1000 )); }
start=${EPOCHREALTIME/./}
for i in {1..10}; do ssh -n web1 true; done
echo "10 connections: $(ms) ms"

socket=$(mktemp -u ~/.ssh/mux.XXXXXX)
ssh -n -M -S "$socket" -f -N web1            # open the main connection
start=${EPOCHREALTIME/./}
for i in {1..10}; do ssh -n -S "$socket" web1 true; done
echo "one connection, used 10 times: $(ms) ms"
ssh -S "$socket" -O exit web1 2> /dev/null   # close it
```

```bash title="Example run"
./reuse.sh
```

```text
10 connections: 1031 ms
one connection, used 10 times: 105 ms
```

| Option | Means |
| --- | --- |
| `-M`, `-S FILE` | Be the main connection, others find it through this file |
| `-f`, `-N` | Go into the background, run no command |
| `-O exit` | Tell the main connection to end |

This was on one computer. Over the internet, the greeting takes several round trips, so there the difference is larger. In the configuration, the same is called `ControlMaster auto`, `ControlPath` and `ControlPersist 60`. The simplest way is still: put several commands into one `ssh`.

### Copy files

`scp` for a file, `rsync` for directories, because it transfers only the differences and can resume. Both use SSH and your configuration.

```bash
mkdir -p site; echo "<h1>Blue Cup</h1>" > site/index.html
for h in web1 web2; do rsync -a --delete site/ "$h:site/" && ssh -n "$h" 'echo "$(hostname): $(cat site/index.html)"'; done
```

```text
web1: <h1>Blue Cup</h1>
web2: <h1>Blue Cup</h1>
```

### One, some, all

A read-only question can go to all at once. A **change** never should. Go in waves, and look after each wave:

```bash title="waves.sh"
#!/usr/bin/env bash
# waves.sh VERSION HOST...: one server, then half of the rest, then all others
set -euo pipefail
version=$1; shift
update() { ssh -n -o BatchMode=yes "$1" "echo ${version@Q} > app/version"; }
healthy() { [[ $(ssh -n -o BatchMode=yes "$1" 'cat app/version') == "$version" ]]; }

hosts=("$@") finished=0
for size in 1 $(( ($# - 1) / 2 )) "$#"; do
  wave=("${hosts[@]:finished:size}")
  (( ${#wave[@]} )) || continue
  echo "wave: ${wave[*]}"
  for h in "${wave[@]}"; do
    if ! update "$h" || ! healthy "$h"; then
      echo "STOP at $h. Untouched: ${hosts[*]:finished + 1}" >&2
      exit 1
    fi
    finished=$(( finished + 1 ))
  done
done
echo "all $# have $version"
```

```bash
./waves.sh 1.3.0 web1 web2 web3
echo "-- with a broken one"
./waves.sh 1.4.0 web1 broken1 web2 web3 2>&1
```

```text
wave: web1
wave: web2
wave: web3
all 3 have 1.3.0
-- with a broken one
wave: web1
wave: broken1
ssh: connect to host 127.0.0.1 port 1: Connection refused
STOP at broken1. Untouched: web2 web3
```

With three servers, each wave has only one. With seven, one sees the idea:

```boxes
title Seven servers, three waves
row size 1
seg web1 | the first one | green
row size 3
seg web2 | half of | orange
seg web3 | the other | orange
seg web4 | six | orange
row size 7
seg web5 | all that | red
seg web6 | are | red
seg web7 | left | red
```

`"${hosts[@]:finished:size}"` cuts a piece out of the list: begin at the number `finished`, take `size` pieces. The third size is 7, although only three are left. This does no harm, because a piece simply ends where the list ends.

The first one is called a **canary**, after the birds that miners took with them: if it falls over, only one is affected. On the page about releases, the check becomes a real one, and there is a way back.

### If the connection breaks

If the connection breaks while the far command is running, the command may be ended in the middle, or it may go on, without anyone reading its output. You do not know which. So:

- Make the far script repeatable, as you have learned on [Change things safely](/programming/bash/21-safe-changes/). Then "once more" is always a right answer.
- `ssh web1 'long-job &'` does **not** come back at once. SSH waits until nobody holds the output of the far side open any more, and the job in the background still has it. (It is the same rule as with [`$( )`](/programming/bash/29-file-descriptors/).) Give the job its own streams: `ssh web1 'nohup long-job > job.log 2>&1 < /dev/null &'`.
- Long jobs should not hang on the connection. On a server with systemd: `ssh web1 sudo systemd-run --unit=reindex /opt/cup/reindex.sh` returns at once, and later you ask with `systemctl status reindex`. (Not run here, the practice servers have no systemd.)

### When a loop is no longer enough

| You need | Take |
| --- | --- |
| Ask something, restart, collect | The loop of this page |
| A certain **state** on many servers: packages, files, services | Ansible or similar. It describes the state, knows the differences, and repeats without harm |
| Servers that come and go | Images and containers: do not change servers, replace them |

## Worked example

**Problem:** Mira's question. Which servers still have the old version? One line for each kind of answer, with the names behind it.

1. **What do I need from each server?** One word. So one short command.
2. **Three kinds of answers:** a version, a failed command, not reachable. All three belong into the result. A server that does not appear in a report is the most dangerous one.
3. **Group:** an associative array with the answer as the key, and the names as the value.

   ```bash title="versions.sh"
   #!/usr/bin/env bash
   # versions.sh < names
   set -uo pipefail
   tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
   mapfile -t hosts
   for h in "${hosts[@]}"; do
     { v=$(ssh -n -o BatchMode=yes -o ConnectTimeout=5 "$h" 'cat app/version' 2> /dev/null)
       case $? in
         0) ;;
         255) v="(unreachable)" ;;
         *) v="(no version)" ;;
       esac
       echo "${v:-(empty)}" > "$tmp/$h"; } &
   done
   wait
   declare -A names count
   for h in "${hosts[@]}"; do
     v=$(< "$tmp/$h")
     names[$v]+=" $h"
     count[$v]=$(( ${count[$v]:-0} + 1 ))
   done
   for v in "${!names[@]}"; do
     printf '%3d  %-14s%s\n' "${count[$v]}" "$v" "${names[$v]}"
   done | sort -rn
   ```

4. **Try it.** We take away the file on one server before:

   ```bash
   ssh -n web3 'rm app/version'
   printf '%s\n' web1 web2 web3 till1 broken1 | ./versions.sh | sort -k2
   ```

   ```text
     1  (no version)   web3
     1  (unreachable)  broken1
     1  1.2.0          till1
     1  1.3.0          web2
     1  1.4.0          web1
   ```

5. **What does this tell Mira?** `web1` has 1.4.0, because our second update stopped after it. That is the price of waves that stop: different versions for a while. The report makes it visible.

(Names of files under `$tmp` come from the list of hosts. If this list came from outside, you would check the names first.)

## Demo lab

Files are in
[`labs/programming/bash/35-many-servers`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/35-many-servers), on your computer `/labs/35-many-servers` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/fleet.sh HOSTSFILE COMMAND [ARG...]`:

1. Run the command on all servers in the file, side by side. Empty lines, comments (`#`, also after a name) and a missing last line break are allowed.
2. The arguments arrive exactly as they were given: spaces, `$`, `;`.
3. Print each line of the output with the name in front: `web1: text`. In the order of the file.
4. The errors of the commands go to the error channel, also with the name.
5. The last line on the error channel is the summary, with the names in brackets only if there are any:
   `fleet: 2 ok, 1 failed (web2), 0 unreachable`
6. Exit code 0 if all worked, otherwise 1. Wrong usage: 2.
7. It never asks anything, and it waits at most 5 seconds for a connection.
8. Check it: `bash /labs/35-many-servers/check.sh ~/bash/fleet.sh`. It starts its own practice servers. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```bash title="fleet.sh"
#!/usr/bin/env bash
set -uo pipefail
max=20
(( $# >= 2 )) && [[ -r $1 ]] || { echo "usage: fleet.sh HOSTSFILE COMMAND [ARG...]" >&2; exit 2; }
file=$1; shift
far="${*@Q}"

hosts=()
while read -r line || [[ -n $line ]]; do
  line=${line%%#*}
  read -r name _ <<< "$line"
  [[ -n $name ]] && hosts+=("$name")
done < "$file"

tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
for i in "${!hosts[@]}"; do
  (( i >= max )) && wait -n
  { ssh -n -o BatchMode=yes -o ConnectTimeout=5 "${hosts[i]}" "$far" \
      > "$tmp/$i.out" 2> "$tmp/$i.err"
    echo $? > "$tmp/$i.code"; } &
done
wait

show() {                      # show NAME FILE: each line with the name in front
  local line
  while IFS= read -r line || [[ -n $line ]]; do printf '%s: %s\n' "$1" "$line"; done < "$2"
}
ok=0 failed=() gone=()
for i in "${!hosts[@]}"; do
  show "${hosts[i]}" "$tmp/$i.out"
  show "${hosts[i]}" "$tmp/$i.err" >&2
  case $(cat "$tmp/$i.code" 2> /dev/null) in
    0) ok=$(( ok + 1 )) ;;
    255) gone+=("${hosts[i]}") ;;
    *) failed+=("${hosts[i]}") ;;
  esac
done
printf 'fleet: %d ok, %d failed%s, %d unreachable%s\n' "$ok" \
  "${#failed[@]}" "${failed[*]:+ (${failed[*]})}" "${#gone[@]}" "${gone[*]:+ (${gone[*]})}" >&2
(( ${#failed[@]} + ${#gone[@]} == 0 ))
```

- `"${*@Q}"` makes one safe text out of all arguments.
- `${failed[*]:+ (${failed[*]})}` prints the brackets only if there is something in the list.
- The last line is the exit code of the script: a comparison is 0 or 1.

</details>

## Exercises

**Recall**

1. What does the exit code 255 of `ssh` mean?
2. Why does a `while read` loop with `ssh` end after the first round?
3. How many shells read `ssh web1 "ls $dir"`?

**Apply**

4. Show the free space of `/` for all web servers, with one line for each.
5. Run your local script `clean.sh` with the argument `my dir` on `web1`, without copying it.
6. Find out which of the servers have a file `site/index.html`.

**Troubleshoot**

7. A nightly script hangs since Tuesday. `ps` shows an `ssh` to a server that was switched off on Tuesday. What is missing?
8. `ssh web1 "for f in *.log; do echo $f; done"` prints empty lines. Why?
9. `ssh web1 bash -s < setup.sh` stops in the middle, after a line with `apt-get install`, without an error. What has happened?

**Design**

10. You want to restart a service on 40 web servers. How do you go about it?
11. With which user and which key does your script log in?
12. Your script changes a file on 40 servers. What speaks for Ansible here?

<details>
<summary>Solutions</summary>

1. SSH itself has failed. The command has probably not run at all. (Or it ended with 255 itself, which is rare.)
2. `ssh` reads the standard input, which is the list. `-n`.
3. Two. Yours expands `$dir`, and the one on web1 splits the result again.
4. `./group.sh web | ./ask-all.sh 'df -P / | awk "NR == 2 { print \$4 }"'`. Column 4 is the free space, in units of 1024 bytes. (Column 5 would be the used part in percent.) Look at the quotes: single ones for your side, double ones and `\$` for the far shell, so that `awk` gets its `$4`.
5. `ssh web1 bash -s -- "'my dir'" < clean.sh`, or with a variable `"${arg@Q}"`.
6. `./group.sh all | ./ask-all.sh 'test -e site/index.html'`: `ok` or `FAILED`.
7. `ConnectTimeout`, and `ServerAliveInterval` for connections that die later. In addition, a time limit around the whole script.
8. `$f` was expanded by your shell, and there it is empty. Single quotes.
9. `apt-get` or one of its helpers has read the rest of the script from the standard input. `apt-get install -y ... < /dev/null`.
10. In waves: one, look at it (does it answer, are there errors in the log?), a few, then the rest, never more than a part at a time. Take each out of the load balancer before. Stop at the first problem.
11. With its own user that may only do what it needs, and a key of its own, which can be exchanged without touching people. Limited with `command=` or `from=` in `authorized_keys`, if possible.
12. Ansible knows whether the file is already right, changes only then, shows the difference before (`--check --diff`), reports the result per server, and the description of the state is in Git.

</details>

## Break-fix scenario

Time limit: 10 minutes. `broken.sh` should delete the old file `site/old page.html` on all servers and say what it has done.

```bash title="broken.sh"
#!/usr/bin/env bash
file="site/old page.html"
cat hosts | while read host; do
  ssh $host "rm -f $file"
  if [ $? = 0 ]; then
    echo "$host: deleted"
  fi
done
echo "done"
```

**What Lena reports:** "`web1: deleted`, `done`. And web1 still has the file."

<details>
<summary>Solution</summary>

1. No `-n`: the first `ssh` eats the list.
2. The quotes do not arrive. On the far side, `rm -f site/old page.html` runs, so two other names. They do not exist, and `-f` is silent about it.
3. What did not work is not mentioned, and the code at the end is 0.

And `rm -f` with a value that is not protected on another computer is a dangerous thing: with an empty or strange value, it hits something else.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -uo pipefail
file="site/old page.html"
bad=0
while read -r host; do
  if ssh -n -o BatchMode=yes -o ConnectTimeout=5 "$host" "rm -f -- ${file@Q} && ! test -e ${file@Q}"; then
    echo "$host: deleted"
  else
    echo "$host: FAILED" >&2
    bad=1
  fi
done < hosts
exit "$bad"
```

```bash
for h in web1 web2 web3; do ssh -n "$h" 'mkdir -p site; touch "site/old page.html"'; done
./broken.sh; ssh -n web1 ls site
echo "-- fixed"; ./fixed.sh; ssh -n web1 ls site
```

```text
web1: deleted
done
index.html
old page.html
-- fixed
web1: deleted
web2: deleted
web3: deleted
index.html
```

</details>

```bash
bash /labs/35-many-servers/servers.sh stop
```

```text
stopped
```

And if you do not need the practice servers any more, take back the two changes on your computer, the line in your SSH configuration and the directory:

```bash
sed -i '/^Include ~\/servers\/ssh_config$/d' ~/.ssh/config
rm -r ~/servers
```

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `ssh web1 'exit 3'; echo $?` prints what?
+ 3
- 0
- 255
! The code of the far command comes back.

? Type the exit code that says "SSH itself has failed".
= 255
! Not reachable, wrong key, broken connection.

? Type the option that keeps `ssh` away from the standard input.
= -n
= ssh -n
! Without it, a loop over a list ends after one round.

? `ssh web1 "echo $HOME"`. Whose home directory do you see?
+ The one of your computer
- The one of web1
- None
! Double quotes: your shell expands before sending.

? How does the value of `$f` arrive whole on the other side?
- `ssh web1 cat "$f"`
+ `ssh web1 "cat ${f@Q}"`
- `ssh web1 'cat $f'`
! `@Q` wraps it for the second shell.

? What does `ssh web1 bash -s -- a < x.sh` do?
- Copies `x.sh` to web1
- Runs `x.sh` here
+ Runs `x.sh` on web1 with the argument `a`, without copying it
! The program travels through the standard input.

? Why `BatchMode=yes`?
- It is faster
+ SSH fails instead of asking for a password
- It allows several servers
! Nobody is there at night to answer.

? What is a canary in a rollout?
- The last server
- A test program
+ The first server that gets the change
! If something is wrong, only one is affected.

? `StrictHostKeyChecking=no` in a script. What do you say?
- Good, no more questions
+ Dangerous: you do not notice if somebody else answers
- Necessary for `rsync`
! `accept-new` accepts new servers and still reports changed keys.

? What must a report about 40 servers always contain?
- The start time of each server
+ Also those that did not answer
- Only the successful ones
! What is missing in the report is overlooked.
```

## Common mistakes

- **Changing all at once** because "it is only a small change".
- **Escaping quotes until it works.** If you need `\\\"`, send a script with `bash -s`.
- **`ssh host sudo ...`** that waits for a password. Set up a narrow `sudo` rule, and use `sudo -n`.
- **Assuming the environment.** A command over SSH does not read your `.profile` as at a login. Full paths, or set `PATH` in the far script.
- **Ignoring 255** and retrying a change blindly. It may have run.

## In production

- **CI pipelines** deploy to servers in this way: with a key from the secret store, a fixed `known_hosts` file, and `BatchMode`.
- **Cloud providers** offer the same without SSH: AWS Systems Manager, for example, runs a command on all machines with a certain tag, and logs who did it.
- **Audit:** direct logins to servers with customers' data are often recorded or forbidden. Then the pipeline is the only way, and your script runs in there.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: servers and cloud](/programming/python/26-servers-and-cloud/) | Libraries for SSH and for the interfaces of the cloud providers, results as objects instead of text |
| [Go: patterns](/programming/go/24-patterns/) | A pool of workers for thousands of connections |

## Oral questions

1. *What happens on both sides at `ssh web1 "cat $f"`?* Strong answer: two shells, one text, expansion here, splitting there, `@Q`. ([Two shells read](#two-shells-read))
2. *Why does my loop over servers stop after the first one?* ([The loop](#the-loop-that-ends-after-one-round))
3. *How do you make SSH fit for scripts?* Strong answer: BatchMode, timeouts, `-n`, host keys, own user and key. ([Options](#options-for-scripts))
4. *How do you bring a change to 40 servers?* Strong answer: repeatable, waves, check, stop, report. ([One, some, all](#one-some-all))
5. *Loop or Ansible?* Strong answer: action or state, size, repeatability, differences. ([When a loop is no longer enough](#when-a-loop-is-no-longer-enough))

## Cheat sheet

| Task | How |
| --- | --- |
| For scripts | `ssh -n -o BatchMode=yes -o ConnectTimeout=5 host 'cmd'` |
| Value to the far side | `ssh host "cmd ${x@Q}"` |
| All arguments | `ssh host "${args[*]@Q}"` |
| Send a script | `ssh host bash -s -- arg < script.sh` |
| Send a function | `ssh host "$(declare -f f); f"` |
| Unreachable? | code 255 |
| Directory | `rsync -a --delete dir/ host:dir/` |
| Several commands | `ssh host 'a && b && c'` |
| Keep the connection | `ControlMaster auto`, `ControlPersist 60` |

## Primary sources

- `man ssh`, `man ssh_config`
- [OpenSSH manual pages](https://www.openssh.org/manual.html)
- [Bash FAQ 089: my loop only reads one line](https://mywiki.wooledge.org/BashFAQ/089)

```next
"Do not change servers, replace them." The sentence does not leave Lena alone. In a container, a script is often the very first thing that runs. It even gets a special number: 1.
And number 1 has duties that nobody has told her about. It refuses to die, for example.
/programming/bash/36-containers-and-pipelines/ | Containers and pipelines
```
