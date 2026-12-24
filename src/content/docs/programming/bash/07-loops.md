---
title: Loops
description: Repeat work with for, while and until, go through files and lines, stop and skip, and wait for something without waiting forever.
sidebar:
  label: Loops
  order: 7
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 75 minutes with the lab.*

```story
Up arrow, Enter. "Connection refused." Up arrow, Enter. "Connection refused." Lena has been standing at the machine for eleven minutes.
"What are you doing?" asks Mira. "I am a loop," says Lena.
A computer can do this better. It does not get bored, it does not look at its phone, and if you tell it properly, it even knows when to go home.
```

```guess
? A directory is empty. How often does `for f in *.csv; do echo "$f"; done` run?
- Never
+ Once, and it prints `*.csv`
- It is an error
! If no file fits, Bash leaves the pattern as it is. So the loop runs once with a file that does not exist. You will see two ways to prevent it.
```

## The basics first

### For each thing in a list

```bash title="branches.sh"
#!/usr/bin/env bash
for branch in station harbour market "old town"; do
  echo "Report for $branch"
done
echo "Finished"
```

```bash
./branches.sh
```

```text
Report for station
Report for harbour
Report for market
Report for old town
Finished
```

"**For** each `branch` **in** this list, **do** the following. **Done**." Bash ties the name `branch` to the first word, runs the lines between `do` and `done`, takes the next word, and so on.

```scene
title The name tag moves from word to word
l list 0,0.6 "The list" "4 words"
b letter 50,0.6 "branch" "a name tag"
g gear 100,0.6 "do ... done" "the work"
step First round: the tag is tied to `station`. | l>b "station" blue ; b>g "" green | hi b
step At `done`, Bash goes back and takes the next word. | l>b "harbour" blue ; b>g "" green | hi b
step Words in quotes stay together. | l>b "old town" blue ; b>g "" green | hi b
step Nothing is left. Bash goes on with the line after `done`. | | hi l
```

### For each file

```bash title="files2.sh"
#!/usr/bin/env bash
rm -rf reports                 # the practice directory of an earlier page
mkdir -p reports
touch "reports/week 50.csv" reports/week51.csv reports/notes.txt
for f in reports/*.csv; do
  echo "Reading $f"
done
```

```bash
./files2.sh
```

```text
Reading reports/week 50.csv
Reading reports/week51.csv
```

Bash replaces the pattern with the names of the files, **each one as a separate word**, also if it contains a space. So the loop is safe. You only need the quotes when you use `"$f"`.

### Count

```bash title="count3.sh"
#!/usr/bin/env bash
for n in {1..3}; do
  echo "Table $n"
done
for (( i = 10; i > 0; i -= 5 )); do
  echo "$i minutes left"
done
```

```bash
./count3.sh
```

```text
Table 1
Table 2
Table 3
10 minutes left
5 minutes left
```

`{1..3}` becomes `1 2 3`. The second form has three parts: the **beginning**, the **question** before each round, and the **step** after each round. Take it if the borders are variables, because `{1..$n}` does not work.

### As long as something is true

```bash title="stock2.sh"
#!/usr/bin/env bash
beans=1000
while (( beans >= 300 )); do
  (( beans -= 300 ))
  echo "One bag sold, $beans g left"
done
echo "Not enough for another bag"
```

```bash
./stock2.sh
```

```text
One bag sold, 700 g left
One bag sold, 400 g left
One bag sold, 100 g left
Not enough for another bag
```

`while` works exactly as `if`: it runs a command and looks at the exit code. As long as it is 0, there is another round. `until` is the opposite: it goes on until the command works.

If the question can never become false, the loop never ends. Then press Ctrl+C.

:::tip[First visit?]
`for f in *.csv`, `for n in {1..5}`, `while`, and the loop that waits with a limit. The page about reading data comes back to `while read`.
:::

## Why this matters

A script waited for a database: `until nc -z db 5432; do echo waiting; done`. (`nc -z` only asks whether somebody answers at this port of the computer `db`.) No pause, no limit. One day, the database did not come back. The script asked several hundred times per second and wrote each answer into the log. In four hours, the log had filled the disk, and then the other services on this machine stopped, too. The database was back after ten minutes.

A loop multiplies. It multiplies your work, and it multiplies your mistake.

## Objectives

After this page you can:

- choose between `for`, `while` and `until`
- loop over files safely, also if there are none
- read a file line by line
- use `break` and `continue`, also in nested loops
- write a loop that waits with a limit, a pause and a clear end

## Prerequisites

- [Numbers](/programming/bash/06-numbers/) and [Decisions](/programming/bash/05-decisions/)

## Mental model

```mermaid
flowchart TB
  S["Is there a next word?<br/>or: does the command work?"] -->|Yes| B["do: the block"]
  B -->|"continue"| S
  B --> S
  B -->|"break"| E["done: go on after the loop"]
  S -->|No| E
```

`for` has a **list**. It is known before the loop begins, so it always ends. `while` has a **question**. Somebody must take care that the answer changes one day.

## In depth

### No file fits

```bash title="none.sh"
#!/usr/bin/env bash
mkdir -p empty && cd empty
for f in *.csv; do
  echo "1: $f"
done

for f in *.csv; do
  [[ -e $f ]] || continue
  echo "2: $f"
done

shopt -s nullglob
for f in *.csv; do
  echo "3: $f"
done
echo "end"
```

```bash
./none.sh
```

```text
1: *.csv
end
```

- Loop 1 worked on a file with the name `*.csv`, which does not exist.
- Loop 2 checks, and skips it.
- `shopt` switches options of Bash: `-s` (set) on, `-u` (unset) off. `shopt -s nullglob` changes the rule: a pattern without a hit becomes **nothing**. This is line 4 of `friday.sh`. So the script survives a day without a single report.

### Never loop over `ls`

```bash title="lsloop.sh"
#!/usr/bin/env bash
for f in $(ls reports); do
  echo "[$f]"
done
```

```bash
./lsloop.sh
```

```text
[notes.txt]
[week]
[50.csv]
[week51.csv]
```

`$(ls)` gives one long text, and Bash cuts it at every space. `week 50.csv` falls apart. The pattern `reports/*` does everything that you want, without another program.

The same holds for `for line in $(cat file)`. It loops over **words**, not over lines. For lines, there is another form.

### Line by line

```bash title="lines2.sh"
#!/usr/bin/env bash
printf 'station;910\nharbour;1240\nold town;300\n' > sales.txt
while IFS=';' read -r branch amount; do
  echo "$branch sold for $amount"
done < sales.txt
```

```bash
./lines2.sh
```

```text
station sold for 910
harbour sold for 1240
old town sold for 300
```

1. `read` takes one line from its input and returns 0. At the end of the file there is no line, `read` fails, and the loop ends.
2. `IFS=';'` cuts the line at the semicolon.
3. `< sales.txt` stands **after** `done`. The whole loop has the file as its input. If you put it at `read`, each round would open the file again, and read the first line forever.

This form has some fine points. The page about reading data is only about them.

### Skip and stop

```bash title="skip.sh"
#!/usr/bin/env bash
for order in espresso "" tea STOP cake; do
  if [[ -z $order ]]; then
    continue
  fi
  if [[ $order == "STOP" ]]; then
    break
  fi
  echo "Making $order"
done
```

```bash
./skip.sh
```

```text
Making espresso
Making tea
```

`continue` ends this **round**, `break` ends the **loop**. After the loop, `order` still has its last value, with `break` or without. So the variable does not tell you whether you found something. Write a hit into a variable of its own, such as `found=$order` before the `break`, and make it empty before the loop. If loops are inside each other, `break 2` leaves two of them:

```bash title="nested.sh"
#!/usr/bin/env bash
for branch in station harbour; do
  for table in 1 2 3; do
    if [[ $branch == harbour && $table == 2 ]]; then
      echo "found it: $branch, table $table"
      break 2
    fi
    echo "looked at $branch, table $table"
  done
done
```

```bash
./nested.sh
```

```text
looked at station, table 1
looked at station, table 2
looked at station, table 3
looked at harbour, table 1
found it: harbour, table 2
```

### Wait, but not forever

This is the most important loop in operations. Here, a small program `shop.sh` plays the part of a server that works only at the third try:

```bash title="shop.sh"
#!/usr/bin/env bash
n=$(cat tries 2>/dev/null || echo 0)
echo $(( n + 1 )) > tries
(( n >= 2 ))
```

```bash title="wait.sh"
#!/usr/bin/env bash
max=5
pause=1
for (( try = 1; try <= max; try++ )); do
  if ./shop.sh; then
    echo "try $try: it works"
    exit 0
  fi
  echo "try $try: failed"
  if (( try < max )); then
    sleep "$pause"
    pause=$(( pause * 2 ))
  fi
done
echo "gave up after $max tries" >&2
exit 1
```

```bash
rm -f tries
./wait.sh
```

```text
try 1: failed
try 2: failed
try 3: it works
```

Four things make it good:

1. **A limit.** After five tries, it is over.
2. **A pause.** `sleep` waits for some seconds and needs no CPU.
3. **The pause grows:** 1, 2, 4, 8 seconds. A server that is just getting up is not beaten down again. This is called **exponential backoff**.
4. **A clear end.** A message, and an exit code that is not 0. So the caller knows about it.

(`shop.sh` counts its tries in the file `tries`. The `rm -f tries` at the beginning lets the game start from zero again.)

If you prefer a limit in **time**, use `SECONDS`, which Bash counts by itself:

```bash title="deadline.sh"
#!/usr/bin/env bash
SECONDS=0
until [[ -e ready.txt ]]; do
  if (( SECONDS >= 2 )); then
    echo "not ready after 2 seconds" >&2
    exit 1
  fi
  sleep 0.5
done
echo "ready"
```

```bash
./deadline.sh
```

```text
not ready after 2 seconds
```

And if the command itself can hang, put `timeout 5` in front of it. `timeout 5 ./shop.sh` ends it after 5 seconds and returns 124.

### Forever, on purpose

```bash norun
while true; do
  ./check-in.sh
  sleep 60
done
```

`true` always succeeds, so this never ends. For a quick look it is fine. For looking at one command, `watch -n 5 df -h /` is more comfortable. For real services, use systemd or cron. They also start again after a restart of the machine.

### The output of a loop

A loop is like one large command. It can have one redirection or pipe for all rounds:

```bash title="sorted.sh"
#!/usr/bin/env bash
for branch in station harbour market; do
  echo "$branch"
done | sort > sorted.txt
cat sorted.txt
```

```bash
./sorted.sh
```

```text
harbour
market
station
```

This opens the file once. With `>> sorted.txt` inside the loop, it would be opened in every round, and at the next start, the old lines would still be there.

### The trap with the pipe

```scene
title The loop counts, but in a copy
b person 0,0.6 "Bash" "count=0"
c gear 65,0.6 "Copy" "the loop"
x bad 100,0.6 "Gone" "with its count"
step A pipe begins. Bash makes a copy of itself for the loop. The copy knows count=0. | b>c "copy" blue | hi c
step The copy counts correctly: 1, 2, 3. Your Bash does not hear of it. | c>c "count=3" green | hi c
step The loop is over. The copy ends, and its 3 disappears. | c>x "end" red | hi x
step Your Bash prints its own count, and this is still 0. | b>b "count=0" orange | hi b
```

```bash title="lost.sh"
#!/usr/bin/env bash
count=0
cat sales.txt | while read -r line; do
  (( count++ ))
done
echo "with a pipe: $count"

count=0
while read -r line; do
  (( count++ ))
done < sales.txt
echo "without:     $count"
```

```bash
./lost.sh
```

```text
with a pipe: 0
without:     3
```

Bash runs each part of a pipe in its own process, a **copy** of itself. The first loop counted correctly, in the copy. Then the copy ended, and its `count` with it. Give the file to the loop with `<`. If the lines come from a command, write `done < <(command)`.

## Worked example

**Problem:** all files in `reports` should be packed, but only those that are not packed yet. If one fails, go on with the others, and say at the end how many failed.

1. **Which loop?** A list of files is known, so `for`.
2. **What can be special?** No files. A file that was packed already. A failure.
3. **What do I count?** Packed, skipped, failed. Three counters, all begin with 0 **before** the loop.
4. **Write it:**

   ```bash title="pack.sh"
   #!/usr/bin/env bash
   set -u
   shopt -s nullglob
   packed=0 skipped=0 failed=0

   for f in reports/*.csv; do
     if [[ -e $f.gz ]]; then
       (( skipped++ ))
       continue
     fi
     if gzip --keep "$f"; then
       (( packed++ ))
     else
       (( failed++ ))
     fi
   done

   echo "packed: $packed, skipped: $skipped, failed: $failed"
   (( failed == 0 ))
   ```

   `gzip` makes a file smaller and adds `.gz`. `--keep` leaves the original.

5. **Run it twice.** This is a good test for every script that changes something:

   ```bash
   ./pack.sh
   ./pack.sh
   ```

   ```text
   packed: 2, skipped: 0, failed: 0
   packed: 0, skipped: 2, failed: 0
   ```

   The second run finds nothing to do. A script that can be run again without damage is called **idempotent**. You will meet this word often.

6. **The last line** turns the counter into the exit code: 0 only if nothing failed.

## Demo lab

Files are in
[`labs/programming/bash/07-loops`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/07-loops), on your computer `/labs/07-loops` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/retry.sh MAX COMMAND...`. It runs the command until it works, at most `MAX` times.

1. With fewer than two arguments: a usage message to the error channel, code 2.
2. After a success, end with 0 at once. Print nothing of your own.
3. After each failure, print `try N failed` to the error channel.
4. Between two tries, wait `$RETRY_PAUSE` seconds. The default is 1. After the last try, do not wait.
5. If all tries failed, end with the exit code of the **last try**.
6. The command may have arguments with spaces.

   ```bash norun
   ./retry.sh 3 cat "no such file"
   ```

   ```text title="Example run"
   cat: 'no such file': No such file or directory
   try 1 failed
   cat: 'no such file': No such file or directory
   try 2 failed
   cat: 'no such file': No such file or directory
   try 3 failed
   ```

7. Check it: `bash /labs/07-loops/check.sh ~/bash/retry.sh`. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

```bash title="retry.sh"
#!/usr/bin/env bash
set -u
if [[ $# -lt 2 ]]; then
  echo "Usage: retry.sh MAX COMMAND..." >&2
  exit 2
fi
max=$1
if [[ ! $max =~ ^[1-9][0-9]*$ ]]; then
  echo "retry.sh: not a number of tries: $max" >&2
  exit 2
fi
shift
pause=${RETRY_PAUSE:-1}

for (( try = 1; try <= max; try++ )); do
  "$@"
  code=$?
  if (( code == 0 )); then
    exit 0
  fi
  echo "try $try failed" >&2
  if (( try < max )); then
    sleep "$pause"
  fi
done
exit "$code"
```

`code=$?` must stand directly after the command. Keep this script. You will use it for the rest of your life.

</details>

## Exercises

**Recall**

1. When do you take `for`, when `while`?
2. What do `break`, `continue` and `break 2` do?
3. Which four things does a loop need that waits for a server?

**Apply**

4. Print the numbers from 1 to 20. For multiples of 3 print `fizz`, for multiples of 5 `buzz`, for both `fizzbuzz`. (A famous interview question.)
5. Rename all files `*.txt` in a directory to `*.md`. (`${f%.txt}` is the name without the end `.txt`.)
6. Print a line of 20 stars, without typing 20 stars. (`printf '*'` prints one without a line break.)

**Troubleshoot**

7. `for i in {1..$n}` runs only once and prints `{1..5}`. Why?
8. A loop reads a list of servers with `while read -r host; do ssh "$host" uptime; done < hosts`. Only the first server is asked. What takes away the rest of the file?
9. `while [ $n -lt 5 ]; do echo "$n"; done` never ends. What is missing?

**Design**

10. A loop works on 5,000 files, and number 3,000 fails. Name two ways to go on, and when each is right.
11. How do you see how far a long loop is?
12. A colleague waits for a server with `sleep 60`, without a loop. What is wrong in both directions?

<details>
<summary>Solutions</summary>

1. `for` for a known list, `while` until a condition changes.
2. End the loop; end this round; end two nested loops.
3. A limit, a pause, a growing pause (or a random part), and a clear message with an exit code at the end.
4. ```bash title="fizz.sh"
   #!/usr/bin/env bash
   for n in {1..20}; do
     if (( n % 15 == 0 )); then echo "fizzbuzz"
     elif (( n % 3 == 0 )); then echo "fizz"
     elif (( n % 5 == 0 )); then echo "buzz"
     else echo "$n"
     fi
   done
   ```

   The question for both comes first.

5. ```bash
   mkdir -p docs; touch "docs/a b.txt" docs/c.txt
   for f in docs/*.txt; do
     mv -- "$f" "${f%.txt}.md"
   done
   ls -1 docs
   ```

   ```text
   a b.md
   c.md
   ```

6. `for i in {1..20}; do printf '*'; done; echo`
7. The braces are replaced before the variables. Bash sees `{1..$n}`, which is not a range. Use `for (( i = 1; i <= n; i++ ))` or `for i in $(seq "$n")`.
8. `ssh` reads from the same input as the loop, and eats the rest of the list. Use `ssh -n`, or `ssh ... < /dev/null`.
9. Nothing changes `n`. `(( n++ ))` in the block.
10. Stop, if the files belong together or the reason hits all (disk full). Go on and count the failures, if each file stands for itself. Always say it at the end.
11. Print a line for every hundredth file to the error channel: `(( n % 100 == 0 )) && echo "$n done" >&2`. For a file, `pv` shows the progress.
12. If the server is ready after 5 seconds, 55 are wasted. If it needs 70, the script goes on too early. Ask in a loop with a limit.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` adds the numbers in the second column of all files in `sales/`.

```bash title="broken.sh"
#!/usr/bin/env bash
mkdir -p sales
printf 'tea;5\ncake;7\n' > "sales/old town.csv"
printf 'tea;10\n' > sales/station.csv
for f in $(ls sales); do
  total=0
  cat $f | while IFS=; read name n; do
    total=$(( total + n ))
  done
done
echo "Total: $total"
```

**What Lena reports:** "Three messages about files that do not exist, and then `Total: 0`. The right answer is 22."

<details>
<summary>Solution</summary>

1. `$(ls sales)` cuts names with spaces, and gives the names without the directory. Use `sales/*.csv`.
2. `total=0` is inside the loop. Each file begins from zero.
3. The pipe runs the loop in a copy. `total` is lost. Use `< "$f"`.
4. `IFS=; read` is `IFS=` (empty), and then a new command. The semicolon needs quotes: `IFS=';'`.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
shopt -s nullglob
mkdir -p sales
printf 'tea;5\ncake;7\n' > "sales/old town.csv"
printf 'tea;10\n' > sales/station.csv
total=0
for f in sales/*.csv; do
  while IFS=';' read -r _ n; do
    total=$(( total + 10#$n ))      # 10# for numbers such as 08
  done < "$f"
done
echo "Total: $total"
```

(The files here are our own. For files from other people, check first that `n` is a number, as on the page about numbers.)

```bash
./fixed.sh
```

```text
Total: 22
```

`_` is a usual name for a value that nobody needs. Tom does it as well, in line 17.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which loop fits "for each csv file"?
+ `for f in *.csv`
- `for f in $(ls *.csv)`
- `while *.csv`
! With `ls`, names with spaces fall apart.

? Type the word that ends only the current round.
= continue
! `break` ends the whole loop.

? What does `shopt -s nullglob` change?
- It hides error messages
+ A pattern without a hit becomes nothing
- It finds hidden files, too
! Then a loop over it does not run at all.

? Where does `< file` belong in a `while read` loop?
- Directly after `read`
+ After `done`
- Before `while`
! Otherwise, each round would open the file again.

? A counter in `cat f | while read ...` is 0 after the loop. Why?
+ The loop runs in a copy of the shell
- `read` resets it
- Counters work only in `for`
! Each part of a pipe is its own process.

? What does `until ping -c 1 beans; do sleep 2; done` do?
- It ends when `ping` fails
+ It ends when `ping` works
- It runs exactly twice
! `until` is the opposite of `while`. A limit is still missing.

? `n=5`. What is the list of `for i in {1..$n}`?
- `1 2 3 4 5`
+ One word: `{1..5}`
- Nothing
! Braces are replaced before variables.

? Which pause is best between tries?
- None
- Always 0.1 seconds
+ One that grows each time
! Exponential backoff gives a weak server time to recover.

? Type the command that ends another command after 10 seconds, with its argument, but without the other command.
= timeout 10
= timeout 10s
! It returns 124 if the time was over.

? What does `break 2` do?
- It ends the loop after 2 rounds
+ It leaves two nested loops
- It waits 2 seconds
! `continue 2` exists, too.
```

## Common mistakes

- **The start value inside the loop.** The counter begins again in each round.
- **Changing the list during the loop.** `for f in *.csv` is expanded once, at the beginning. New files are not seen.
- **`sleep` in a loop over 1,000 things.** One second each is a quarter of an hour.
- **A loop where one command is enough.** `rm -- *.tmp` or `gzip *.csv` handle many files by themselves, and much faster.

## In production

- **Rollouts** are loops that wait: `kubectl rollout status --timeout=120s` asks until the new version runs, with a limit. Your own scripts should follow the same pattern.
- **Retry only what may be repeated.** Reading, yes. "Transfer 100 euros", no, unless the other side recognizes the repetition.
- **A random part** in the pause, `sleep $(( RANDOM % 5 ))`, prevents 500 machines from knocking at the same second.

## The same idea in other languages

<details>
<summary>Compare with Python, Go and Rust (skip this on the first visit)</summary>

| Language | What is different |
| --- | --- |
| [Python: decisions and loops](/programming/python/05-decisions-and-loops/) | `for` goes over real lists. A `while` never loses its variables, because there is no hidden copy |
| [Go: decisions and loops](/programming/go/03-decisions-and-loops/) | Only one word for all loops: `for` |
| [Rust: decisions and loops](/programming/rust/05-decisions-and-loops/) | `loop` runs forever and can give back a value |

</details>

## Oral questions

1. *How do you go over files in a script?* Strong answer: a pattern, `nullglob` or a check, quotes, not `ls`. ([No file fits](#no-file-fits))
2. *Write a loop that waits for a service.* Strong answer: limit, growing pause, `timeout` around the command, message and exit code. ([Wait, but not forever](#wait-but-not-forever))
3. *Why is my variable empty after the loop?* Strong answer: pipe, subshell, `< file` or `< <(command)`. ([The trap with the pipe](#the-trap-with-the-pipe))
4. *`for line in $(cat file)` or `while read`?* Strong answer: words against lines, wildcards, memory. ([Never loop over `ls`](#never-loop-over-ls))
5. *A loop over servers stops after the first one. Why?* Strong answer: `ssh` reads the input of the loop, `ssh -n`. ([Exercises](#exercises))

## Cheat sheet

| Task | How |
| --- | --- |
| Words | `for x in a b "c d"; do ...; done` |
| Files | `shopt -s nullglob; for f in dir/*.csv; do` |
| Arguments | `for a in "$@"; do` |
| Numbers | `for n in {1..5}`, `for (( i = 0; i < n; i++ ))` |
| Lines | `while IFS= read -r line; do ...; done < file` (`IFS=` keeps spaces at both ends, see the page about reading data) |
| Until it works | `until command; do sleep 1; done` (with a limit!) |
| End the loop, the round | `break`, `continue` |
| Time limit for a command | `timeout 10 command` |
| Sort the output of all rounds | `done \| sort` |

## Primary sources

- [Bash manual: Looping constructs](https://www.gnu.org/software/bash/manual/bash.html#Looping-Constructs)
- [Bash manual: The shopt builtin](https://www.gnu.org/software/bash/manual/bash.html#The-Shopt-Builtin)
- `help for`, `help while`, `man timeout`

```next
You repeat, wait and give up at the right moment. Lena may go home.
Next morning, 2,000 lines are on her screen. Somewhere among them was one error. "Can the good news go to one place, and the bad news to another?" It can. For three pages, you have already used `>&2`. Now you will see the three pipes behind it.
/programming/bash/08-streams/ | Streams and pipes
```
