---
title: Streams and pipes
description: Send results and errors to different places, join programs with pipes, write whole texts with here-documents, and know why the order of redirections matters.
sidebar:
  label: Streams and pipes
  order: 8
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
2,000 lines ran over the screen this morning. One of them said that the harbour report could not be read. Nobody saw it.
In a good kitchen, the plates for the guests leave through one door, and the broken ones through another. Nobody would send both through the same.
Your programs have had these two doors from the beginning. Today you learn where each one leads, and how to connect the door of one program with the door of the next.
```

```guess
? `ls nothing.txt > out.txt` says that the file does not exist. Where is this message?
- In `out.txt`
+ On the screen
- Nowhere, `>` hides it
! `>` catches only the first door, the normal output. Errors leave through the second door. So `out.txt` exists, and it is empty.
```

## The basics first

### Three doors on every program

```cards
pipe | 0: standard input, **stdin** | Here, text comes **in**. Normally from the keyboard
letter | 1: standard output, **stdout** | Here, the **results** go out. Normally to the screen
bad | 2: standard error, **stderr** | Here, **messages about problems** go out. Normally also to the screen
```

Because 1 and 2 both end on the screen, they look the same. They are not:

```bash title="doors.sh"
#!/usr/bin/env bash
echo "this is a result"
echo "this is a problem" >&2
```

```bash
./doors.sh > out.txt
echo "--- in the file:"
cat out.txt
```

```text
this is a problem
--- in the file:
this is a result
```

Only the result went into the file. The problem still reached the screen, where a person can see it.

### Turn the pipes

| You write | Effect |
| --- | --- |
| `cmd > file` | Results into the file. **Old content is lost** |
| `cmd >> file` | Results at the end of the file |
| `cmd 2> file` | Problems into the file |
| `cmd > file 2>&1` | Both into the same file |
| `cmd < file` | The file is the input |
| `cmd > /dev/null` | Results away. `/dev/null` is a black hole |
| `cmd1 \| cmd2` | Results of the first become the input of the second |

```bash title="split.sh"
#!/usr/bin/env bash
./doors.sh > good.log 2> bad.log
echo "good: $(cat good.log)"
echo "bad:  $(cat bad.log)"
```

```bash
./split.sh
```

```text
good: this is a result
bad:  this is a problem
```

### Connect two programs

Here is the idea that made Unix famous. Small programs, each good at one thing, and a pipe between them:

```bash title="top.sh"
#!/usr/bin/env bash
printf 'tea\nespresso\ntea\ncake\nespresso\ntea\n' > orders.txt
sort orders.txt | uniq -c | sort -rn | head -n 2
```

```bash
./top.sh
```

```text
      3 tea
      2 espresso
```

```scene
title Each program works on the text of the one before
a file 0,0.6 "sort" "same lines together"
b gear 34,0.6 "uniq -c" "counts them"
c chart 68,0.6 "sort -rn" "largest first"
d laptop 100,0.6 "head -n 2" "first two lines"
step `sort` brings equal lines together. `uniq` needs this, because it only compares neighbours. | a>b "cake, espresso, ..." blue | hi a
step `uniq -c` prints each line once, with a number in front. | b>c "1 cake, 2 espresso" green | hi b
step `sort -rn` sorts by number (n), in reverse order (r). | c>d "3 tea, 2 espresso" green | hi c
step `head` lets only two lines through. | | hi d
```

All four programs run **at the same time**. No file is written between them.

:::tip[First visit?]
Three doors, `>`, `>>`, `2>`, `|`, and `>&2` for your own error messages. And here-documents, because they make scripts readable. The order of redirections and `tee` are for the second visit. File descriptors with other numbers have a page in the part about how Bash works inside.
:::

## Why this matters

A script for a data export printed its progress with `echo`. Somebody started it as `export.sh > customers.csv`. The file then began with `Starting export...`, and ended with `Done!`. The program that read the file at the other end counted "Done!" as a customer, for eight months.

If you send results to one door and everything else to the other, your script can be a part of something larger. If you mix them, it can never be.

## Objectives

After this page you can:

- explain the three streams, and send each to a file, to each other, or away
- say why `2>&1 > file` and `> file 2>&1` do different things
- build a pipeline step by step
- write texts of many lines with a here-document
- write a script whose output other programs can use

## Prerequisites

- [Loops](/programming/bash/07-loops/)
- For more on `sort`, `uniq` and others: [find, grep and text tools](/linux/19-text-tools/). This course explains those that it uses.

## Mental model

```mermaid
flowchart LR
  K["Keyboard or file"] -->|"0"| P["Program"]
  P -->|"1 results"| O["Screen, file or next program"]
  P -->|"2 problems"| E["Screen or log"]
```

Think of water pipes. The program has three connections, and **it does not know** where they lead. The shell screws the pipes on, before the program starts. This is why every program can do this, without a single line of code for it.

## In depth

### The shell opens the file, not the program

```bash title="same.sh"
#!/usr/bin/env bash
printf 'tea\ncake\n' > list.txt
sort list.txt > list.txt
echo "lines now: $(wc -l < list.txt)"
```

```bash
./same.sh
```

```text
lines now: 0
```

The file is empty, and the data is gone. Bash first prepares the redirections, so `>` makes the file empty. **Then** it starts `sort`, which finds nothing. The same reason explains two other things:

- `sudo echo x > /etc/file` fails. Your own shell opens the file, before `sudo` begins. Write `echo x | sudo tee /etc/file`.
- `command > file` creates an empty file, even if the command does not exist.

And the other way round: if the file **cannot** be opened, because the directory is missing or you have no rights, Bash does not start the command at all. The exit code is then 1.

To change a file, write to a second one and rename it: `sort list.txt > list.new && mv list.new list.txt`. The page about safe changes makes this perfect.

`set -o noclobber` forbids `>` to overwrite a file. If you really want it, write `>|`.

### The order matters: `2>&1`

`2>&1` means: "door 2 leads to the same place where door 1 leads **at this moment**". It copies the direction. It does not tie the two together. Bash works from left to right:

```bash title="order2.sh"
#!/usr/bin/env bash
./doors.sh > a.txt 2>&1
./doors.sh 2>&1 > b.txt
echo "a.txt has $(wc -l < a.txt) lines, b.txt has $(wc -l < b.txt)"
```

```bash
./order2.sh
```

```text
this is a problem
a.txt has 2 lines, b.txt has 1
```

```boxes
title Read it from left to right
row > a.txt 2>&1
seg 1 goes to a.txt | first | blue
seg 2 goes where 1 goes: a.txt | then | green
row 2>&1 > b.txt
seg 2 goes where 1 goes: the screen | first | red
seg 1 goes to b.txt | too late for 2 | blue
```

Bash has a short form for both: `cmd &> file`, and `cmd &>> file` to append. It does not exist in `sh`.

And `2>&1` before a pipe sends the problems through the pipe, too: `cmd 2>&1 | grep error`. The short form is `|&`.

### Several commands, one direction

```bash title="group.sh"
#!/usr/bin/env bash
{
  echo "Report"
  echo "======"
  sort orders.txt | uniq -c
} > report.txt
wc -l < report.txt
```

```bash
./group.sh
```

```text
5
```

Everything between `{` and `}` shares one redirection. The file is opened once. This is much better than `>>` in every line, where you easily forget the first `>`.

A whole script can change its direction with `exec`, without a command behind it:

```bash title="execlog.sh"
#!/usr/bin/env bash
echo "on the screen"
exec >> run.log 2>&1
echo "in the log"
ls /nowhere
```

```bash
./execlog.sh
echo "--- run.log:"
cat run.log
```

```text
on the screen
--- run.log:
in the log
ls: cannot access '/nowhere': No such file or directory
```

From this line on, everything goes into the log. It is a usual second line in scripts for the night.

### See it and save it: `tee`

`tee` is a T-piece in the pipe. The text goes into a file **and** further on:

```bash
sort orders.txt | tee sorted.txt | uniq | wc -l
wc -l < sorted.txt
```

```text
3
6
```

`tee -a` appends. `./script.sh 2>&1 | tee run.log` shows everything and also saves it. Put `tee /dev/stderr` into a long pipeline to see what flows at this point.

### Whole texts: the here-document

For many lines, `echo` after `echo` is ugly. A here-document is a text in the middle of the script, that becomes the **input** of a command:

```bash title="config.sh"
#!/usr/bin/env bash
port=${1:-8080}
cat > shop.conf <<END
# made on $(uname -n)
listen = $port
name = "Blue Cup"
END

cat > note.txt <<'END'
$port stays as it is here.
END

cat shop.conf note.txt
```

```bash
./config.sh 9090
```

```text
# made on beans
listen = 9090
name = "Blue Cup"
$port stays as it is here.
```

- `<<END` says: "the input comes now, until a line that contains only `END`". You may choose the word.
- Without quotes, variables and `$( )` are replaced.
- With `<<'END'` in quotes, nothing is replaced. Use this for texts that contain dollar signs, such as other scripts.
- `<<-END` ignores **tabs** at the beginning of the lines (not spaces), so that you can indent the text.

The most frequent mistake: a space before or after the closing `END`. Then Bash does not recognize it.

For one single line, there is the **here-string**: `<<<`. It gives a text as input, without `echo` and a pipe:

```bash
drink="flat white"
wc -w <<< "$drink"
```

```text
2
```

One thing to know: `<<<` adds a line break at the end. For counting words, this does no harm. For a checksum or a password, it does, because it is one more character:

```bash
wc -c <<< abc
printf '%s' abc | wc -c
```

```text
4
3
```

### A command as a file: `<( )`

Some programs want two files. With `<(command)`, Bash gives them the output of a command, under a name like a file:

```bash
diff <(printf 'tea\ncake\n') <(printf 'tea\ncola\n')
echo <(true)
```

```text title="Example run"
2c2
< cake
---
> cola
/dev/fd/63
```

How do you read this? `2c2`: line 2 of the first text was **c**hanged into line 2 of the second. `< cake` is the line in the first text, `> cola` the line in the second, and `---` stands between them. (These signs are no redirections.)

The second command shows the trick. Bash puts the name of a pipe there. This is called **process substitution**. You have used it already, in `while read ...; done < <(command)`.

### The exit code of a pipeline

```bash title="hidden.sh"
#!/usr/bin/env bash
cat nofile.txt | sort
echo "code: $?"
set -o pipefail
cat nofile.txt | sort
echo "code: $?"
false | true | false
echo "all: ${PIPESTATUS[*]}"
```

```bash
./hidden.sh
```

```text
cat: nofile.txt: No such file or directory
code: 0
cat: nofile.txt: No such file or directory
code: 1
all: 1 0 1
```

1. The exit code of a pipeline is that of the **last** command. `sort` was happy with its empty input. The failure of `cat` disappeared.
2. `set -o pipefail` changes this: the pipeline fails if **any** part fails. This is line 3 of `friday.sh`. Tom knew what he was doing.
3. `PIPESTATUS` holds the codes of all parts. It is a list, and `[*]` means "all values in it". (Lists have their [own page](/programming/bash/13-arrays/).) Like `$?`, it changes after **every** command, also after `echo`. If you need it twice, copy it at once: `codes=("${PIPESTATUS[@]}")`.

:::note[The last example of a surprise]
With `pipefail`, `big-command | head -n 1` can fail with code 141. `head` has seen enough and closes the pipe, and the other program is ended by a signal, because nobody listens any more. This is normal. The page about errors shows how to live with it.
:::

### Why nothing appears for a long time

Many programs collect their output if it does not go to a screen, and send it in blocks of some kilobytes. In this script, a line comes every second. The last part writes down at which second it arrives:

```bash title="late.sh"
#!/usr/bin/env bash
lines() { for i in 1 2 3; do echo "error $i"; sleep 1; done; }
arrive() { while read -r line; do echo "after $(( SECONDS - start )) s: $line"; done; }

start=$SECONDS
lines | grep error | arrive
echo "--"
start=$SECONDS
lines | grep --line-buffered error | arrive
```

```bash
./late.sh
```

```text title="Example run"
after 3 s: error 1
after 3 s: error 2
after 3 s: error 3
--
after 0 s: error 1
after 1 s: error 2
after 2 s: error 3
```

First, `grep` kept everything until its input ended. With `--line-buffered`, it hands on each line at once. (A number may be one higher on your computer, because `SECONDS` only knows whole seconds.)

This is why `tail -f log | grep error | cut -c1-80` may show nothing for minutes. (`tail -f` keeps waiting for new lines, and `cut -c1-80` lets only the first 80 characters through.) For many programs without such an option, `stdbuf -oL` in front helps: "send the output line by line". It works for some programs, but not for every one. The `cut` and the `awk` of a fresh Ubuntu 26.04 ignore it. There, let `sed` do the cutting. It has its own option `-u` for this: `sed -uE 's/^(.{80}).*/\1/'` keeps the first 80 characters of each line. (You learn these signs on the [page about patterns](/programming/bash/12-patterns/).)

## Worked example

**Problem:** a script checks the reports of the branches. The **list of good files** should be usable by another program. People want to see what happens.

1. **Decide for each line: result or message?** The names of the good files are the result: door 1. "Checking...", problems and the summary are for people: door 2.
2. **Write a small function for messages**, so that you never forget `>&2`. Tom has one, too: `say`, in line 8.

   ```bash title="check-reports.sh"
   #!/usr/bin/env bash
   set -u
   shopt -s nullglob

   say() { echo "check-reports: $*" >&2; }

   good=0 bad=0
   for f in "${1:-.}"/*.csv; do
     if [[ ! -s $f ]]; then
       say "empty: $f"
       (( bad++ ))
     else
       echo "$f"
       (( good++ ))
     fi
   done
   say "$good good, $bad bad"
   (( bad == 0 ))
   ```

3. **Test with data:**

   ```bash
   mkdir -p in
   echo "tea;5" > in/station.csv
   echo "tea;7" > in/harbour.csv
   : > in/market.csv
   ./check-reports.sh in
   ```

   ```text
   in/harbour.csv
   check-reports: empty: in/market.csv
   in/station.csv
   check-reports: 2 good, 1 bad
   ```

   `:` is a command that does nothing. `: > file` makes an empty file.

4. **Now the reward.** The script works as a part of a pipeline, and the messages still reach the person:

   ```bash
   ./check-reports.sh in | xargs -d '\n' cat | sort
   ```

   ```text
   check-reports: empty: in/market.csv
   check-reports: 2 good, 1 bad
   tea;5
   tea;7
   ```

   `xargs` makes arguments from its input: here, `cat in/harbour.csv in/station.csv`. `-d '\n'` says that each line is one argument, also with spaces in it.

## Demo lab

Files are in
[`labs/programming/bash/08-streams`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/08-streams), on your computer `/labs/08-streams` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/menu-card.sh`. It reads lines such as `espresso;250` from its **standard input**, and writes a page.

1. The first line of the output is `<ul>`, the last one is `</ul>`. For each drink, print `<li>espresso: 2.50</li>`.
2. A line whose second part is not a whole number is a problem: print `line N: bad price: ...` to the error channel, and go on.
3. At the end, print `N drinks, M problems` to the error channel.
4. The exit code is 0 without problems, otherwise 1.
5. With the option `-o FILE` as the first two arguments, the page goes into this file instead of the standard output. (Hint: `exec > "$2"`.)

   ```text title="Example run"
   $ printf 'espresso;250\ntea;?\n' | ./menu-card.sh
   <ul>
   <li>espresso: 2.50</li>
   line 2: bad price: ?
   </ul>
   1 drinks, 1 problems
   ```

6. Check it: `bash /labs/08-streams/check.sh ~/bash/menu-card.sh`. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

```bash title="menu-card.sh"
#!/usr/bin/env bash
set -u
if [[ ${1:-} == "-o" ]]; then
  exec > "${2:?name of the file is missing}"
fi

nr=0 good=0 bad=0
echo "<ul>"
while IFS=';' read -r drink price; do
  (( nr++ ))
  if [[ $price =~ ^[0-9]+$ ]]; then
    price=$(( 10#$price ))
    printf '<li>%s: %d.%02d</li>\n' "$drink" $(( price / 100 )) $(( price % 100 ))
    (( good++ ))
  else
    echo "line $nr: bad price: $price" >&2
    (( bad++ ))
  fi
done
echo "</ul>"
echo "$good drinks, $bad problems" >&2
(( bad == 0 ))
```

The loop has no `< file`. So `read` takes the standard input of the script, whatever it is connected to.

</details>

## Exercises

**Recall**

1. Which numbers do stdin, stdout and stderr have?
2. What is the difference between `>` and `>>`?
3. Which exit code does a pipeline have, with and without `pipefail`?

**Apply**

4. Run `ls /etc /nowhere` so that the list goes to `ok.txt` and the message to `bad.txt`.
5. Which three file name extensions are the most frequent in `/etc`? Build it step by step. (`find /etc -type f 2>/dev/null` lists the files. `grep -o '\.[a-z]*$'` prints only the part from the last dot on.)
6. Write a here-document that creates a script `hello2.sh` in which `$1` stays as it is.

**Troubleshoot**

7. `./job.sh 2>&1 > all.log` still shows errors on the screen. Why?
8. `grep tea menu.txt > menu.txt` makes the file empty. Why, and how do you do it right?
9. Your here-document ends with `warning: here-document at line 5 delimited by end-of-file`. What is the reason?

**Design**

10. A script prints a list, a progress display and warnings. Which one goes where? And what changes if the output goes to a file?
11. Cron sends an email if a job prints anything. How do you make this useful?
12. When is a file between two programs better than a pipe?

<details>
<summary>Solutions</summary>

1. 0, 1, 2.
2. `>` empties the file first, `>>` adds at the end.
3. That of the last command. With `pipefail`, that of the last command that failed, or 0 if none did.
4. `ls /etc /nowhere > ok.txt 2> bad.txt`
5. ```bash norun
   find /etc -type f 2>/dev/null | grep -o '\.[a-z]*$' | sort | uniq -c | sort -rn | head -n 3
   ```

   `2>/dev/null` hides the messages about directories which you may not read.

6. ```bash
   cat > hello2.sh <<'END'
   #!/usr/bin/env bash
   echo "Hello $1"
   END
   bash hello2.sh Lena
   ```

   ```text
   Hello Lena
   ```

7. At the moment of `2>&1`, door 1 still leads to the screen. `> all.log 2>&1`.
8. Bash empties the file before `grep` starts. Write to a new file, then `mv`.
9. The closing word was not found: a space before or behind it, or another spelling, or it is indented.
10. List to stdout, the rest to stderr. If stderr is not a terminal (`[[ -t 2 ]]`), leave out the progress display, because it fills logs with rubbish.
11. The job is silent if all is well, and prints only problems. Then each email means something. Details go into a log file.
12. If you want to start again in the middle, if two programs need the same data, or if you must look at it. And if the first program may fail, and the second must not begin with half of the data.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` writes the names of all drinks with a price above 300 into `expensive.txt`, for another program. Problems belong on the screen.

```bash title="broken.sh"
#!/usr/bin/env bash
printf 'espresso;250\nlatte;420\ncake;390\n' > prices.txt
echo "Searching..."
while IFS=';' read -r name price; do
  if [[ $price > 300 ]]; then
    echo "$name" > expensive.txt
  fi
done < prices.txt | sort
echo "$(cat expensive.txt | wc -l) drinks found" >> expensive.txt
cat missing.txt 2>&1 >> expensive.txt
```

**What Lena reports:** "There is only one drink in the file, and then a sentence. The other program tried to order a drink with the name `1 drinks found`."

<details>
<summary>Solution</summary>

1. `>` inside the loop empties the file in each round. Only the last drink is left. Print to stdout in the loop, and redirect the whole loop once.
2. `| sort` gets nothing, because everything goes into the file already. After the change, it does its work.
3. The sentence belongs to people: `>&2`, not into the file. The same for "Searching...".
4. `[[ $price > 300 ]]` compares by the alphabet. `(( price > 300 ))`.
5. The last line has nothing to do with the task, and its `2>&1 >>` is in the wrong order anyway. Delete it.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
printf 'espresso;250\nlatte;420\ncake;390\n' > prices.txt
echo "Searching..." >&2
while IFS=';' read -r name price; do
  if (( price > 300 )); then
    echo "$name"
  fi
done < prices.txt | sort > expensive.txt
echo "$(wc -l < expensive.txt) drinks found" >&2
```

```bash
./fixed.sh
echo "--- the file:"
cat expensive.txt
```

```text
Searching...
2 drinks found
--- the file:
cake
latte
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which number has the channel for errors?
- 0
- 1
+ 2
! 0 is the input, 1 the normal output.

? Type what you put behind an `echo` to send it to the error channel.
= >&2
= 1>&2
! It is short for `1>&2`.

? What does `cmd >> file` do?
+ It adds the output at the end of the file
- It replaces the file
- It reads the file
! With one `>`, the old content would be lost.

? Which one puts results and errors into `log`?
- `cmd 2>&1 > log`
+ `cmd > log 2>&1`
- `cmd > log > log`
! First turn door 1, then point door 2 to the same place.

? `sort a.txt > a.txt`. What happens?
- The file is sorted
+ The file is empty
- Bash reports an error
! Bash empties the file before `sort` begins.

? What does `<<'END'` do differently from `<<END`?
- It ignores spaces
- It appends to a file
+ Variables in the text are not replaced
! As with single quotes around a text.

? `false | true`. What is the exit code without `pipefail`?
+ 0
- 1
- 141
! The last command decides.

? Type the name of the program that writes to a file and also passes the text on.
= tee
! Like a T-piece in a water pipe.

? Why does `sudo echo x > /etc/f` fail?
- `echo` may not be used with `sudo`
+ Your own shell opens the file, without the rights of root
- `/etc` is always read-only
! `echo x | sudo tee /etc/f` works.

? Where do progress messages of a script belong?
- To stdout
+ To stderr
- To `/dev/null`
! So the results stay clean for the next program.
```

## Common mistakes

- **`cat file | grep x`.** It works, but `grep x file` is enough. Bash people call it a "useless use of cat".
- **Throwing errors away with `2>/dev/null`**, because they disturb. One day, you need exactly this message. Hide only what you have understood.
- **Catching the output of a program that mixes both doors.** `x=$(cmd 2>&1)` puts warnings into your value.
- **Forgetting that a pipe starts copies of the shell.** Variables that you set in it are lost.

## In production

- **Containers** should write to stdout and stderr, not into files. Docker and Kubernetes collect both, and `kubectl logs` shows them.
- **systemd** takes stdout and stderr of a service into the journal. `journalctl -u NAME` shows them, with time stamps.
- **CI logs** show both mixed. If the order looks wrong, it is because one of the two was sent in blocks, as described above.

## The same idea in other languages

<details>
<summary>Compare with Python, Go and Rust (skip this on the first visit)</summary>

| Language | What is different |
| --- | --- |
| [Python: starting other programs](/programming/python/23-other-programs/) | `subprocess.run(..., capture_output=True)` gives you stdout and stderr as two separate values |
| [Go: project disk report](/programming/go/15-project-disk-report/) | `fmt.Fprintln(os.Stderr, ...)` writes to door 2 |
| [Rust: project grep](/programming/rust/22-project-grep/) | `eprintln!` is the `>&2` of Rust |

The three doors belong to the operating system. Every language has them.

</details>

## Oral questions

1. *Explain `2>&1`, and why its place matters.* Strong answer: a copy of the direction at this moment, left to right, both examples. ([The order matters](#the-order-matters-21))
2. *What belongs to stdout, what to stderr?* Strong answer: results against everything else; use in pipelines; an example of an accident. ([Worked example](#worked-example))
3. *A pipeline fails, but the script says success. Why?* Strong answer: exit code of the last command, `pipefail`, `PIPESTATUS`. ([The exit code of a pipeline](#the-exit-code-of-a-pipeline))
4. *How do you write to a file for which you need root?* Strong answer: `| sudo tee`, and who opens the file. ([The shell opens the file](#the-shell-opens-the-file-not-the-program))
5. *How do you create a configuration file from a script?* Strong answer: here-document, with and without quotes, the trap with the closing word. ([Whole texts](#whole-texts-the-here-document))

## Cheat sheet

| Task | How |
| --- | --- |
| Results, append | `cmd > f`, `cmd >> f` |
| Problems | `cmd 2> f` |
| Both | `cmd > f 2>&1`, `cmd &> f` |
| Away | `cmd > /dev/null 2>&1` |
| Own error message | `echo "..." >&2` |
| Both through the pipe | `cmd 2>&1 \| next` |
| Several commands together | `{ a; b; } > f` |
| From here on | `exec >> log 2>&1` |
| See and save | `cmd \| tee f` |
| Text as input | `cmd <<'END'` ... `END`, `cmd <<< "$x"` |
| Command as a file | `diff <(a) <(b)` |
| Any failure counts | `set -o pipefail` |

## Primary sources

- [Bash manual: Redirections](https://www.gnu.org/software/bash/manual/bash.html#Redirections)
- [Bash manual: Pipelines](https://www.gnu.org/software/bash/manual/bash.html#Pipelines)
- [Bash manual: Process substitution](https://www.gnu.org/software/bash/manual/bash.html#Process-Substitution)
- `man 7 pipe`, `man tee`

```next
Plates through one door, broken glass through the other. Your scripts can join any pipeline.
Your longest script now has 60 lines, and in five places it does nearly the same thing. When you repair one of them, you forget the other four. It is the problem of the first pages again, but this time not with a value. This time, you need a name tag for **work**.
/programming/bash/09-functions/ | Functions
```
