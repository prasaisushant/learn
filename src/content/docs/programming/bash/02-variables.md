---
title: Variables
description: Store a value under a name, use the output of a command, give default values, and decide what other programs may see.
sidebar:
  label: Variables
  order: 2
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 75 minutes with the lab.*

```story
Your script greets "Blue Cup". Now the harbour branch wants it too, and the airport, and the market. Lena copies the file three times and changes the name in each copy.
On Monday, Mira wants another greeting. Lena opens four files. In one, she forgets it.
"Can I not write it down **once**?" she asks. Of course. You only need a place with a name on it.
```

```guess
? What does this print? `count=5` and then `count=$count+1` and then `echo "$count"`
- `6`
+ `5+1`
- An error
! For Bash, a value is a text until you say otherwise. It puts `5` and `+1` next to each other. Calculating has its own notation, on a later page.
```

## The basics first

### A name tag for a value

A variable is a name tag. You tie it to a value, and later you ask for the value by its name:

```bash title="greet.sh"
#!/usr/bin/env bash
branch="harbour"
echo "Good morning, $branch"
echo "Closing time in $branch is 18:00"
```

```bash
./greet.sh
```

```text
Good morning, harbour
Closing time in harbour is 18:00
```

```boxes
title Two different things: tie the tag, and ask for the value
row Tie
seg branch | the name, no $ | blue
seg = | no spaces around it | red
seg "harbour" | the value | green
row Ask
seg $ | "give me the value of" | orange
seg branch | the name | blue
```

Without `$` when you **set** it, with `$` when you **use** it. Everybody mixes this up in the first week.

### No spaces around `=`

```bash
branch = "harbour"
```

```text
bash: branch: command not found
```

Why so strict? Bash splits a line at the spaces, and the **first word is the command**. So it looks for a program with the name `branch`, with the arguments `=` and `harbour`. The message is right, from its point of view.

### Put values into a text

```bash title="price.sh"
#!/usr/bin/env bash
drink="flat white"
price=4.20
echo "One $drink costs $price"
echo "Two ${drink}s, please"
echo 'One $drink costs $price'
```

```bash
./price.sh
```

```text
One flat white costs 4.20
Two flat whites, please
One $drink costs $price
```

1. In **double** quotes, Bash replaces `$drink` with the value.
2. If a letter follows directly, use curly brackets. Without them, Bash looks for a variable with the name `drinks`, finds nothing, and prints nothing.
3. In **single** quotes, nothing is replaced. The text stays as it is.

### Keep the answer of a command

This is what makes the shell strong. The output of any program can become a value:

```bash title="stock.sh"
#!/usr/bin/env bash
today=$(date +%F)
files=$(ls /etc | wc -l)
echo "On $today there are $files entries in /etc"
```

```bash
./stock.sh
```

```text title="Example run"
On 2026-12-24 there are 105 entries in /etc
```

`$( )` is called **command substitution**: "run this, and put the output here". `date +%F` prints the date as year-month-day. `ls /etc | wc -l` lists the directory and counts the lines. (`|` gives the output of the first program to the second one.)

```scene
title $( ) puts the answer of a program into your line
b person 0,0.6 "Bash" "today=$(date +%F)"
d clock 60,0.6 "date" "a program"
v letter 100,0.6 "today" "the name tag"
step Bash sees `$( )`. It first runs what is inside. | b>d "date +%F" blue | hi d
step The program does not print to the screen. Its output comes back to Bash. | d>b "2026-12-24" green | hi b
step Now the line reads `today=2026-12-24`, and the tag is tied. | b>v "2026-12-24" green | hi v
```

:::tip[First visit?]
Learn to set, to use, `"$name"` in double quotes, and `$( )`. Then `${name:-default}`. `export` and `readonly` can wait until you need them.
:::

## Why this matters

A clean-up script contained `rm -rf "$target/"*`. The variable `target` was set in a file with settings, and one day this file was missing. An unknown variable is no error in Bash. It is simply **empty**. So the line tried to delete the whole machine, from the root directory `/` on.

A well-known game platform for Linux had this kind of fault in 2015. It deleted the files of users. After this page you know three ways to prevent it.

## Objectives

After this page you can:

- set and use variables, and say when curly brackets are needed
- use the output of a command as a value
- give a default value, or stop with a message if a value is missing
- explain the difference between a variable of the shell and an environment variable
- find a mistake that comes from an empty or misspelled variable

## Prerequisites

- [Your first script](/programming/bash/01-first-script/)

## Mental model

Before Bash runs a line, it **rewrites** it. First all values are put in. Only then it looks what the command is:

```mermaid
flowchart LR
  A["You write:<br/>cp $file $target"] --> B["Bash puts the values in:<br/>cp menu.txt /srv"]
  B --> C["Then it runs it"]
```

The program `cp` never sees a dollar sign. If something strange happens, ask: "how did the line look **after** the values were put in?" You can see it, by writing `echo` in front of the line.

## In depth

### Names

A name consists of letters, digits and `_`, and does not begin with a digit. `Branch` and `branch` are two different names.

Use **small letters** for your own variables. Names in capitals belong to the system and to settings for other programs: `PATH`, `HOME`, `USER`. This is more than taste:

```bash title="path.sh"
#!/usr/bin/env bash
PATH="/srv/reports"
ls "$PATH"
```

```bash
./path.sh
```

```text
./path.sh: line 3: ls: command not found
```

The script wanted its own variable for a path, and destroyed the list in which Bash looks for programs. Now it cannot find `ls` any more. With `path=...` nothing would have happened.

### An unknown variable is empty

```bash title="typo.sh"
#!/usr/bin/env bash
branch="harbour"
echo "Deleting old reports of: $brnach"
echo "Path: /srv/$brnach/reports"
```

```bash
./typo.sh
```

```text
Deleting old reports of: 
Path: /srv//reports
```

No message, no stop. The most dangerous behaviour of the whole language, and it has a cure. `set -u` (u for unset) makes an unknown variable an error:

```bash title="typo2.sh"
#!/usr/bin/env bash
set -u
branch="harbour"
echo "Deleting old reports of: $brnach"
echo "This line is never reached"
```

```bash
./typo2.sh
```

```text
./typo2.sh: line 4: brnach: unbound variable
```

Put `set -u` into the second line of every script. You will learn its two companions, `-e` and `pipefail`, on the page about errors.

### Default values

Now you can read line 6 of Tom's script: `src=${1:-/srv/cup/sales}`. (`$1` is the first argument of the script. The page after the next one is about it.)

```bash title="default.sh"
#!/usr/bin/env bash
set -u
echo "Branch: ${branch:-station}"
echo "Port:   ${port:-8080}"
```

(In the second line below, there is no semicolon and no line break between the two parts. This gives the value to this one start only. "Who else can see a variable?" explains why.)

```bash
./default.sh
branch=airport ./default.sh
```

```text
Branch: station
Port:   8080
Branch: airport
Port:   8080
```

`${name:-value}` says: "the value of `name`, but if it is not set or empty, take this". The second call puts a variable in front of the command. It is valid only for this one command.

There are four relatives. They differ in what happens if the value is missing:

| You write | If `x` has a value | If `x` is not set or empty |
| --- | --- | --- |
| `${x:-abc}` | The value | `abc`. `x` itself stays empty |
| `${x:=abc}` | The value | `abc`, and `x` **is set** to it |
| `${x:?message}` | The value | The script **stops** with the message |
| `${x:+abc}` | `abc` | Nothing |

The last one is good for an option that is only sometimes there: `backup ${user:+--user "$user"}`. If `user` has a value, the command gets two more words, `--user` and the name. If not, it gets nothing at all. This is one of the few places **without** quotes around the whole. With them, an empty `user` would hand over an empty word.

Leave out the colon, as in `${x-abc}`, and an empty value counts as a value. Only "not set at all" is then replaced.

The third one is the seat belt for dangerous lines. It ends the script with exit code 1, so whoever called it sees that it failed. The message goes to the error channel, the way for messages that are not a result. (Both terms come in the next pages. For now: the message is not lost, even if somebody saves the normal output in a file.)

```bash title="clean.sh"
#!/usr/bin/env bash
echo "Cleaning ${target:?is not set, I do not delete anything}/old"
echo "Finished"
```

```bash
./clean.sh
target=/srv/station ./clean.sh
```

```text
./clean.sh: line 2: target: is not set, I do not delete anything
Cleaning /srv/station/old
Finished
```

The fourth one looks strange, and is useful to add something only when needed: `echo "Hello${name:+, $name}"` prints the comma only if there is a name.

### What `$( )` does to the end of a text

Command substitution removes **all line breaks at the end**. Usually this is what you want, because otherwise every value would end with a new line. Line breaks in the middle stay, but you see them only with quotes:

```bash title="lines.sh"
#!/usr/bin/env bash
menu=$(printf 'espresso\nchai\nmint tea\n\n\n')
echo $menu
echo "--"
echo "$menu"
```

```bash
./lines.sh
```

```text
espresso chai mint tea
--
espresso
chai
mint tea
```

`printf` prints a text, and `\n` in it is a line break. Without quotes, the line breaks became spaces. Why? This is the topic of the next page, and it is the most important one of the course. Until then: **always write `"$name"` with double quotes.**

You also see an older notation with backticks: `` today=`date` ``. It does the same. It is hard to read, and hard to put into each other. Use `$( )`.

Substitutions may stand in each other:

```bash
echo "This is the directory: $(basename "$(pwd)")"
```

```text
This is the directory: bash
```

First `pwd` prints the whole path, then `basename` takes its last part. The quotes inside of `$( )` are independent of those outside.

### Constants

Settings that nobody may change get `readonly`. By custom, they are written in capitals if they stand at the top of the script:

```bash title="const.sh"
#!/usr/bin/env bash
readonly MAX_TABLES=12
echo "We have $MAX_TABLES tables"
MAX_TABLES=13
echo "Is this reached?"
```

```bash
./const.sh
```

```text
We have 12 tables
./const.sh: line 4: MAX_TABLES: readonly variable
Is this reached?
```

The change is refused, and the old value stays. But look at the last line: the script **goes on**. A constant protects the value, not the rest of your script.

### Who else can see a variable?

A variable belongs to your shell. Programs that you start do **not** see it. `export` puts it into the **environment**, a set of values that each new program gets as a copy:

```bash title="child.sh"
#!/usr/bin/env bash
echo "child: drink=${drink:-?} sugar=${sugar:-?}"
drink="cola"
```

```bash
drink=espresso
export sugar=yes
./child.sh
echo "me: drink=$drink sugar=$sugar"
```

```text
child: drink=? sugar=yes
me: drink=espresso sugar=yes
```

1. The child got only `sugar`. Nobody exported `drink`.
2. The child set `drink=cola` for itself. You do not notice it. It worked on its own copy.

```scene
title The environment goes down, never up
p person 0,0.6 "Your shell" "drink, sugar"
c gear 70,0.6 "child.sh" "a new process"
step When a program starts, it gets a **copy** of all exported values. | p>c "sugar=yes" green | hi c
step What it changes, it changes in its copy. When it ends, the copy is thrown away. | | hi c
step Only two things come back: its output and its exit code. | c>p "text, 0" blue | hi p
```

There are three ways to give a value to a program:

| You write | Valid for |
| --- | --- |
| `export port=8080` | Everything that you start from now on, until this shell ends |
| `port=8080 ./app.sh` | This one start |
| `env port=8080 ./app.sh` | The same, done by the program `env` |

And if a file has ten settings, and all of them should reach the programs? Then switch on "export everything" for a moment. `set -a` says: from now on, each variable that gets a value is exported. `set +a` ends this. In between, `source` reads the file:

```bash
printf 'color=green\nsize=large\n' > settings.env
set -a; source ./settings.env; set +a
bash -c 'echo "the child sees: $color, $size"'
```

```text
the child sees: green, large
```

Do this only with a file that you trust: `source` runs whatever stands in it.

`env` without anything prints the whole environment. `unset port` removes a variable completely.

:::caution[Passwords in the environment]
Every program that you start gets all exported values, and so do its children. Your own processes and root can read them in `/proc/PID/environ`. This is better than a password on the command line, which everybody can see with `ps`. But a file with tight rights is better still. More on the page about security.
:::

### See what a variable really contains

A value can contain spaces or characters that you cannot see. Several tools show the truth:

```bash title="show.sh"
#!/usr/bin/env bash
name=$'Lena \r'
echo "[$name]" | cat -v
declare -p name
printf '%q\n' "$name"
echo "length: ${#name}"
```

```bash
./show.sh
```

```text
[Lena ^M]
declare -- name=$'Lena \r'
$'Lena \r'
length: 6
```

- `cat -v` shows invisible characters. `^M` is the `\r` from Windows files.
- `declare -p name` prints the variable so that you could type it in again. The best tool of the four. (`--` says that the variable has no special properties.)
- `%q` of `printf` prints a value as you would have to quote it.
- `${#name}` is the number of characters.
- `$'...'` in the line `name=` is a quote in which `\r`, `\n` and `\t` have their special meaning.

### Variables that are there already

| Name | Content |
| --- | --- |
| `HOME`, `USER`, `PWD` | Home directory, user name, current directory |
| `HOSTNAME` | Name of the machine |
| `RANDOM` | A new random number from 0 to 32767 each time (not for passwords) |
| `SECONDS` | Seconds since the script started |
| `EPOCHSECONDS` | Seconds since 1 January 1970 |
| `LINENO` | The line number in the script |
| `$$` | The number of this shell process |
| `$?` | The exit code of the last command |

`$USER` is set by the login, not by Bash. In containers and in cron jobs it is often missing. There, use `$(id -un)`.

## Worked example

**Problem:** a script writes a note into a file, one file per day and branch. It must work for all four branches, and it must never write to a wrong place.

1. **What changes from run to run?** The branch and the date. So these are variables. The directory is a setting with a default.
2. **What if the branch is missing?** Writing to a file without a name would be bad. So stop with a message: `:?`.
3. **Write it:**

   ```bash title="note.sh"
   #!/usr/bin/env bash
   set -u

   branch=${branch:?please set it, for example branch=harbour}
   dir=${dir:-$HOME/bash/notes}
   today=$(date +%F)
   file="$dir/$branch-$today.txt"

   mkdir -p "$dir"
   echo "Milk is empty" >> "$file"
   echo "Written to ${file##*/}"
   ```

   `>>` appends a line to a file. `${file##*/}` removes everything up to the last `/`. You will learn it on the page about text.

4. **Test the good case and the bad one:**

   ```bash
   branch=harbour ./note.sh
   ./note.sh
   ```

   ```text title="Example run"
   Written to harbour-2026-12-24.txt
   ./note.sh: line 4: branch: please set it, for example branch=harbour
   ```

5. **Look at `"$dir/$branch-$today.txt"`.** Why does `$branch-` need no curly brackets? Because `-` cannot be part of a name. With `_` it would be different: `$branch_$today` looks for a variable `branch_`.

## Demo lab

Files are in
[`labs/programming/bash/02-variables`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/02-variables), on your computer `/labs/02-variables` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/sign.sh`. It prints the sign for the door of a branch.

1. Begin with the shebang and `set -u`.
2. The branch comes from the variable `branch`. The default is `station`.
3. The closing time comes from `closes`. The default is `18:00`.
4. If `note` is set and not empty, a third line `Note: ...` appears. Otherwise there is **nothing**, not even the word `Note`. (An empty line at the end is allowed.)
5. The name of the machine comes from the command `uname -n`.

   ```bash norun
   ./sign.sh
   branch=airport closes=22:00 note="No milk today" ./sign.sh
   ```

   ```text title="Example run"
   Blue Cup station, open until 18:00
   Printed by beans

   Blue Cup airport, open until 22:00
   Printed by beans
   Note: No milk today
   ```

6. Check it: `bash /labs/02-variables/check.sh ~/bash/sign.sh`. Expected: `5 of 5 correct`.

<details>
<summary>Solution</summary>

```bash title="sign.sh"
#!/usr/bin/env bash
set -u
branch=${branch:-station}
closes=${closes:-18:00}
echo "Blue Cup $branch, open until $closes"
echo "Printed by $(uname -n)"
echo "${note:+Note: $note}"
```

`branch=${branch:-station}` sets the variable to itself or to the default. This is the usual way to begin a script with settings.

</details>

## Exercises

**Recall**

1. When do you write a variable with `$`, and when without?
2. What do you get from a variable that was never set?
3. Which programs see an exported variable?

**Apply**

4. Print `file_2026.txt`, with the year from a variable `year` and the name `file` from a variable `name`.
5. Write one line that prints how many users are in `/etc/passwd`. (`wc -l < FILE` counts the lines of a file and prints only the number.)
6. Start `./child.sh` so that it sees `drink=tea`, without changing your own shell.

**Troubleshoot**

7. `total = 5` gives `total: command not found`. Why?
8. `echo "$price€"` works, `echo "$price_eur"` prints an empty line. Why?
9. In a cron job, a script writes its files to `/reports` instead of `/home/mira/reports`. It uses `$REPORT_HOME/reports`, and the variable is set in `~/.bashrc`, a file that Bash reads when you open a terminal. Explain.

**Design**

10. A script has five settings. Where do you put them, and how can a user change one for a single run?
11. Which of the four forms `:-`, `:=`, `:?`, `:+` do you take for: the directory of a backup, an optional comment, a port?
12. A colleague uses `export` for every variable, "to be sure". What do you say?

<details>
<summary>Solutions</summary>

1. Without when you set it (also in `export x`, `readonly x`), with when you want the value.
2. An empty text, and no error, unless `set -u` is on.
3. All programs that this shell starts afterwards, and their children. Not the program that started the shell.
4. `echo "${name}_$year.txt"`. The brackets are needed because `_` may be part of a name.
5. `echo "$(wc -l < /etc/passwd) users"`
6. `drink=tea ./child.sh`
7. Because of the spaces, `total` is taken as a command.
8. `€` cannot be in a name, `_` can. Bash looks for `price_eur`. Write `${price}_eur`.
9. Cron does not read `~/.bashrc`. So the variable is empty, and `/reports` is left. With `set -u` or `${REPORT_HOME:?}`, the script would have stopped with a clear message.
10. All at the top of the script, in the form `name=${name:-default}`. A user writes `name=value ./script.sh`. Better for other people are options such as `--port`, which come on a later page.
11. Backup directory: `:?` if there is no safe default. Comment: `:+`. Port: `:-`.
12. Every program then gets every value, also secrets. And a variable such as `LANG` or `TMPDIR` can change how other programs behave. Export only what a child process needs.

</details>

## Break-fix scenario

Time limit: 10 minutes. `broken.sh` should print the name of a file and create it in `~/bash/orders`.

```bash title="broken.sh"
#!/usr/bin/env bash
branch= "market"
dir=~/bash/orders
Date=$(date +%Y)
mkdir -p $dir
file="$dir/$branch_$date.txt"
echo "Order for $Branch" > "$file"
echo 'Created: $file'
```

**What Lena reports:** "It creates a file that is only called `.txt`. I cannot even see it with `ls`. And at the end, it says `$file`."

<details>
<summary>Solution</summary>

1. `branch= "market"` has a space. Bash runs the program `market` with an empty `branch`, and says `market: command not found`.
2. `Date` is set, `date` is used. Two different names.
3. `$branch_` is another name. Write `${branch}_$date`.
4. `$Branch` with a capital letter does not exist.
5. Single quotes in the last line. Nothing is replaced in them.

With `set -u`, Bash would have found the faults 2, 3 and 4 by itself. That is the real repair.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
branch="market"
dir=~/bash/orders
date=$(date +%Y)
mkdir -p "$dir"
file="$dir/${branch}_$date.txt"
echo "Order for $branch" > "$file"
echo "Created: $file"
```

A file whose name begins with a dot is hidden. `ls -a` shows it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which line sets the variable `cups` to 5?
+ `cups=5`
- `$cups=5`
- `cups = 5`
! No dollar sign and no spaces when you set it.

? `name=Lena`. What does `echo '$name'` print?
- `Lena`
+ `$name`
- Nothing
! Single quotes keep everything as it is.

? What does an unknown variable give without `set -u`?
- An error
- The text `null`
+ An empty text
! And the script goes on. This is why `set -u` belongs into each script.

? Type the expression that gives the output of the command `date`.
= $(date)
= "$(date)"
! Command substitution. The old form with backticks does the same.

? `x` is not set. What does `${x:-7}` do?
+ It gives 7 and leaves `x` as it is
- It gives 7 and sets `x` to 7
- It stops the script
! `:=` would also set it, `:?` would stop.

? Which form stops the script if `dir` is empty?
- `${dir:-stop}`
+ `${dir:?is empty}`
- `${dir:+stop}`
! The text after the question mark is the message.

? A child process changes an exported variable. What do you see in your shell?
- The new value
+ Your old value
- An error
! The child has only a copy.

? Type the command that makes a variable visible for programs that you start.
= export
! It goes into the environment, and each child gets a copy.

? Which name is a bad choice for your own variable?
- `path`
+ `PATH`
- `my_path`
! It is the list in which Bash looks for programs.

? Type the option of `set` that makes an unknown variable an error, for example `-x`.
= -u
! u stands for unset.
```

## Common mistakes

- **`$name=value`.** The dollar sign asks for a value. When you set, you do not ask.
- **Numbers that are texts.** `08` and `8` are different values for Bash, and `5+1` is not calculated.
- **Hidden second meaning:** `UID`, `SECONDS`, `RANDOM` and `LINENO` have a special meaning in Bash. Do not use them for your own values.
- **`export` in a script to change the caller.** This can never work. Use `source`, or print the value and catch it with `$( )`.

## In production

- **Settings for containers** come through the environment. `docker run -e PORT=80` and `env:` in Kubernetes both end in variables that your start script reads with `${PORT:-8080}`.
- **CI systems** hand over secrets as environment variables. They hide the value in the log, but only if it appears there unchanged. `echo "$TOKEN" | base64` shows it: `base64` writes the same text with other letters. The filter does not recognize it, and everybody can turn it back.
- **`env -i ./script.sh`** starts a script with an empty environment. This is a good test before you give it to cron.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: values and variables](/programming/python/03-values-and-variables/) | Values have a type: number, text, list. `5 + 1` is 6, and an unknown name is an error |
| [Go: values and types](/programming/go/02-values-and-types/) | The type is fixed for each variable, and an unused variable is not even translated |
| [Rust: variables](/programming/rust/03-variables/) | A variable cannot be changed unless you say `mut`. In Bash, `readonly` is the exception |

## Oral questions

1. *What is the difference between a shell variable and an environment variable?* Strong answer: `export`, a copy for each child, never back to the parent. ([Who else can see a variable?](#who-else-can-see-a-variable))
2. *A script deletes everything below `$dir`. How do you protect it?* Strong answer: `set -u`, `${dir:?}`, a check of the path before it, and that empty variables are no error by default. ([Default values](#default-values))
3. *Why `$( )` and not backticks?* Strong answer: nesting, quotes, reading; and that both cut line breaks at the end. ([What `$( )` does to the end of a text](#what---does-to-the-end-of-a-text))
4. *A script works at the prompt, but not in cron. What do you think of first?* Strong answer: another environment, `PATH`, no `~/.bashrc`; test with `env -i`. ([In production](#in-production))
5. *How do you find an invisible character in a value?* Strong answer: `declare -p`, `printf %q`, `cat -v`. ([See what a variable really contains](#see-what-a-variable-really-contains))

## Cheat sheet

| Task | How |
| --- | --- |
| Set, use | `x=5`, `"$x"`, `"${x}abc"` |
| Output of a command | `x=$(command)` |
| Default | `${x:-default}` |
| Default, and keep it | `${x:=default}` |
| Stop if missing | `${x:?message}` |
| Only if set | `${x:+text}` |
| Unknown is an error | `set -u` |
| Constant | `readonly X=5` |
| For other programs | `export X=5`, or `X=5 command` |
| Remove | `unset x` |
| Look closely | `declare -p x` |
| Length | `${#x}` |

## Primary sources

- [Bash manual: Shell parameters](https://www.gnu.org/software/bash/manual/bash.html#Shell-Parameters)
- [Bash manual: Shell parameter expansion](https://www.gnu.org/software/bash/manual/bash.html#Shell-Parameter-Expansion)
- [Bash manual: Bash variables](https://www.gnu.org/software/bash/manual/bash.html#Bash-Variables)

```next
One script, four branches, and a missing value stops the script instead of deleting the disk. And you can read lines 6 and 7 of `friday.sh`.
Lena calls. "I made a branch with the name `old town`. Now your script creates two directories, `old` and `town`." One little space, and everything falls apart. How can a space be so powerful?
/programming/bash/03-quoting/ | Quoting
```
