---
title: Your first script
description: What a shell, a command and a script are, how to write and start a script, what the first line does, and how to read an error message.
sidebar:
  label: First script
  order: 1
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 75 minutes with the lab.*

```story
Mira's café, the Blue Cup, has four branches now. In a drawer in the office lies a USB stick with a paper label: "Scripts. T." Tom looked after the computers before you, and he has moved away.
On the stick is one file, `friday.sh`, 34 lines long. It has run on the old server `beans` every Friday for years. Nobody knows what it does. The second line says: "Do not ask. It is important."
"Can you read this?" asks Mira. Not yet. But on the last page of this course you will read every character of it, and you will find something in it that Tom never told anybody.
```

```guess
? You put three commands into a text file, one per line, and give the file to Bash. What happens?
- Nothing. A text file is not a program
+ Bash runs them from top to bottom, as if you had typed them
- Bash runs all three at the same moment
! This is all a script is: commands that you did not want to type again. Everything else in this course makes them safer and cleverer.
```

## The basics first

### Four words: terminal, shell, command, script

Think of a restaurant:

```cards
laptop | Terminal | The **table**. A window where text goes in and comes out. It understands nothing by itself
person | Shell | The **waiter**. A program that takes your order, understands it, and calls the kitchen. **Bash** is one shell, the usual one on Linux servers
gear | Command | One **order**: "show me the files". The shell starts a program for it, or does it by itself
file | Script | An **order written on paper**. You hand it over once, and the waiter works through it line by line
```

Open a terminal. You see something like `mira@beans:~$ `. This is the **prompt**. The shell says: I am ready, type. Here is one order:

```bash
echo "Good morning"
```

```text
Good morning
```

`echo` prints what you give it. `Good morning` is its **argument**, the thing the command works with. The quotes keep the two words together.

:::note[How to read the examples]
The first box is what you type, without the prompt. The second box is what the computer answers. Never type the second one.
:::

### Make a place to work

```bash norun
mkdir -p ~/bash
cd ~/bash
```

- `mkdir` makes a directory. `-p` means: do not complain if it exists already.
- `~` is short for your home directory, for example `/home/mira`.
- `cd` changes into it.

All examples of this course live in `~/bash`.

### Write the script

Open an editor with a new file: `nano morning.sh`. (In `nano`, Ctrl+O and Enter saves, Ctrl+X leaves.) Type this:

```bash title="morning.sh"
echo "Good morning, Blue Cup"
echo "Today is:"
date +%A
echo "Have a good day"
```

`date` prints the date. `+%A` says in which form: only the name of the weekday. Now hand the paper to the waiter:

```bash
bash morning.sh
```

```text title="Example run"
Good morning, Blue Cup
Today is:
Thursday
Have a good day
```

You have written a program. Look at what happened:

```scene
title Bash reads one line, does it, and only then reads the next
f file 0,0.6 "morning.sh" "four lines"
b person 50,0.6 "Bash" "the waiter"
d gear 100,0.1 "date" "a program"
t laptop 100,1.2 "Terminal" "your screen"
step Bash opens the file and reads the first line. | f>b "line 1" blue | hi b
step `echo` is built into Bash. So Bash does it by itself, and the text goes to the screen. | b>t "Good morning" green | hi t
step Line 3 names a program. Bash starts it and **waits** until it has ended. | b>d "start" orange ; d>t "Thursday" green | hi d
step Then it reads the next line. At the end of the file, Bash ends too. | f>b "line 4" blue ; b>t "Have a good day" green | hi b
```

:::tip[First visit?]
Learn three things here: a script is a file with commands, `bash FILE` runs it, and the first line should be `#!/usr/bin/env bash`. The parts about `PATH` and about `source` are useful later. Come back to them.
:::

## Why this matters

A company moved to a new server. A colleague had typed 40 commands by hand to set up the old one, two years ago. Nobody had written them down. The new server took three days, and one forgotten command cost a fourth: no log files were ever deleted, and the disk filled up at the weekend.

A script is the cure for this. It is the only kind of documentation that cannot be out of date without somebody noticing, because it is what really runs.

## Objectives

After this page you can:

- explain terminal, shell, command and script
- write a script, make it executable, and start it in three ways
- explain what the first line does, and why `sh file` is not the same as `bash file`
- read an error message of Bash: file, line, reason
- say why `cd` in a script does not move your terminal

## Prerequisites

A Linux machine, or Linux in a virtual machine. [Get a machine for practice](/linux/28-what-is-linux/#get-a-machine-for-practice) shows how. If you want more about working in a terminal, read [The shell and the command line](/linux/01-shell/). This course repeats what it needs.

## Mental model

```mermaid
flowchart LR
  Y["You type a line"] --> S["Bash"]
  F["Script: many lines"] --> S
  S -->|"echo, cd, type"| I["Does it itself (builtin)"]
  S -->|"date, ls, grep"| P["Starts a program and waits"]
  P --> R["Exit code: 0 is good, the rest is bad"]
  I --> R
  R --> S
```

Bash has **no special language for scripts**. What works in a file works at the prompt, and the other way round. So you can try every line of a script by hand before you trust it. No other language makes this so easy.

## In depth

### Start it like a real program

Real commands are started by their name, without `bash` in front. Try it:

```bash
./morning.sh
```

```text title="Example run"
bash: ./morning.sh: Permission denied
```

`./` means "in this directory". Linux refuses, because a new file has no right to be run. You give it this right once:

```bash
chmod +x morning.sh
ls -l morning.sh
```

```text title="Example run"
-rwxrwxr-x 1 mira mira 79 Dec 24 09:12 morning.sh
```

`chmod` changes the rights of a file, and `+x` adds the right to **execute**, to run. In the answer of `ls -l`, the three letters `x` show it. The rest of the line is: rights, number of names (1), owner, group, size in bytes, date, name. After that, `./morning.sh` works.

:::note[From now on, for every new script]
A new file never has the right to run. So do this **once** for each script that you write: `chmod +x NAME.sh`. Without it, `./NAME.sh` answers `Permission denied`. The pages do not repeat it.

And every box begins in the directory `~/bash`. If a box contains a `cd` to another place, go back afterwards with `cd ~/bash`.
:::

### The first line: `#!`

How does Linux know that this file is for Bash, and not for Python? Today, it does not know. Your own shell saw a strange file, and simply tried. Say it clearly, in the **first line**:

```bash title="morning2.sh"
#!/usr/bin/env bash
# Greets the team in the morning.
echo "Good morning, Blue Cup"
echo "I am run by: $BASH_VERSION"
```

```bash
chmod +x morning2.sh
./morning2.sh
```

```text
Good morning, Blue Cup
I am run by: 5.3.9(1)-release
```

- `#!` is called the **shebang**. It must be the very first two characters of the file. The kernel reads the rest of the line and starts this program with your file as its argument.
- `/usr/bin/env bash` means: look for `bash` in the usual places, and take the first one. You also see `#!/bin/bash`, which names one fixed place. Both are fine on Linux. `env` helps on systems where Bash lives somewhere else, for example a Mac with a newer Bash.
- After the program, there is room for **one** more word only. Linux hands over everything behind the first space as a single argument. So `#!/usr/bin/env bash -e` makes `env` look for a program with the name `bash -e`, and there is none. If you need options for Bash, write them into the script itself, as you will learn later (`set -e`).
- The second line begins with `#` and a space. This is a **comment**. Bash ignores it. It is for people. A comment can also stand behind a command: `date   # what time is it?`. The `#` must be at the beginning of a word. In the middle of a word (`a#b`), or in quotes, it is an ordinary character.
- `$BASH_VERSION` is a variable that Bash sets by itself. Variables are the topic of the next page.

You can see what the kernel does. This "script" is run by a very simple program, `cat`, which prints a file:

```bash title="self.sh"
#!/usr/bin/cat
I am not a program.
I only print myself.
```

```bash
./self.sh
```

```text
#!/usr/bin/cat
I am not a program.
I only print myself.
```

The kernel started `/usr/bin/cat ./self.sh`. That is the whole secret.

### `sh` is not Bash

On Ubuntu and Debian, `sh` is another shell with the name **dash**. It is smaller and quicker, and it knows much less:

```bash title="list.sh"
#!/usr/bin/env bash
drinks=(espresso "flat white" "mint tea")
echo "We have ${#drinks[@]} drinks"
```

```bash
./list.sh
sh list.sh
```

```text
We have 3 drinks
list.sh: 2: Syntax error: "(" unexpected
```

The first line of output comes from Bash. The second is an error, because dash does not know lists. (You will learn them on a later page. Here, only the message counts.)

| You type | Who reads the script | Needs `chmod +x`? | Looks at the first line? |
| --- | --- | --- | --- |
| `./list.sh` | The program from the first line | Yes | Yes |
| `bash list.sh` | Bash | No | No, for Bash it is a comment |
| `sh list.sh` | dash on Ubuntu | No | No |
| `source list.sh` | **Your own** shell, no new one | No | No |

So never start a script with `sh`, only because you saw it on a web page. More about the differences is on the page about portable scripts.

### Why `cd` in a script does not move you

```bash title="go.sh"
#!/usr/bin/env bash
cd /tmp
echo "in the script: $PWD"
```

```bash
cd ~/bash
./go.sh
echo "in your shell: $PWD"
source ./go.sh
echo "after source:  $PWD"
```

```text
in the script: /tmp
in your shell: /home/mira/bash
in the script: /tmp
after source:  /tmp
```

Your terminal now stands in `/tmp`. Go back with `cd ~/bash`.

`$PWD` holds the current directory. When you run a script, a **new** Bash starts, does its work, and ends. It is like a colleague who walks to the cellar for you: the colleague was in the cellar, you still stand at the bar. Directories, variables, everything the new shell changes for itself is gone with it.

`source` is different. Your own shell reads the file, and does the lines itself. So it moves. `source` has a short name, a single dot: `. ./go.sh`. You use it for files with settings, not for programs. (The file sees the `$1` and `$2` of the script that loads it. With `source f x y`, it gets words of its own.) If a file that you source contains `exit`, your terminal closes.

### Where does Bash look for a command?

Why do you type `date`, but `./morning.sh`? Bash looks for commands only in the directories of a list, which is called `PATH`:

```bash
echo "$PATH"
type date
type cd
type morning.sh
```

```text title="Example run"
/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
date is /usr/bin/date
cd is a shell builtin
bash: type: morning.sh: not found
```

- The colons separate the directories. Bash takes the first hit from the left.
- `type NAME` tells you what Bash would run. A **builtin** is a command inside Bash.
- The current directory is not in the list. This is on purpose. Otherwise somebody could put a bad program with the name `ls` into a shared directory and wait for you.

To make a script a command of your own, put it into `~/.local/bin`:

```bash norun
mkdir -p ~/.local/bin
cp morning.sh ~/.local/bin/morning
```

Ubuntu adds this directory to `PATH` at your next login, if it exists then. After that, `morning` works in every directory. A command does not need `.sh` in its name. Users should not have to know in which language it is written.

### Read the error message

An error message is not a complaint about you. It is an address. Here is a script with a typing mistake:

```bash title="oops.sh"
#!/usr/bin/env bash
echo "Opening the café"
ecoh "Lights on"
echo "Door open"
```

```bash
./oops.sh
```

```text
Opening the café
./oops.sh: line 3: ecoh: command not found
Door open
```

```boxes
title An error message is an address, read from left to right
row
seg ./oops.sh | which file | blue
seg line 3 | which line | green
seg ecoh | which word | orange
seg command not found | the reason | red | 2
```

Now look at the last line of the output. **The script went on after the error.** Most languages stop. Bash does not, unless you tell it to. This one fact is the reason for many bad accidents, and you will meet it again and again. The page about errors shows what to do.

The four messages that you will see most:

| Message | Usual reason |
| --- | --- |
| `command not found` | A typing mistake, the program is not installed, or a space too many as in `name = 5` |
| `No such file or directory` | The path is wrong, or you are in another directory than you think |
| `Permission denied` | No `chmod +x`, or the file belongs to somebody else |
| `syntax error near unexpected token` | A quote, a bracket, `then`, `do` or `fi` is missing, often in a line **above** the named one |

### Check a script before you run it

```bash title="halfdone.sh"
#!/usr/bin/env bash
echo "This runs"
echo "This text has no end
```

```bash
bash -n halfdone.sh
echo "---"
bash halfdone.sh
```

```text
halfdone.sh: line 3: unexpected EOF while looking for matching `"'
---
This runs
halfdone.sh: line 3: unexpected EOF while looking for matching `"'
```

**EOF** means "end of file". Bash looked for the second `"`, and the file was over. The signs `` ` `` and `'` around it are only the quotes of the message itself.

`bash -n` reads the script and runs **nothing**. It finds missing quotes and brackets. It cannot find `ecoh`, because that could be a real program.

Notice the second part: without `-n`, the first `echo` ran, before Bash noticed the mistake in line 3. Bash does not read the whole file first.

:::caution[Never change a script while it runs]
Because Bash reads the file bit by bit, a change in the middle of a long run can make it continue in the middle of a word. Save the new version under a new name, and move it over the old one with `mv`. Then the running script keeps the old file.
:::

### A fault that you cannot see: Windows line ends

You write a script on Windows, copy it to the server, and get a very strange message. (Here we make such a file by hand. `printf` prints a text, `\r` and `\n` in it are invisible characters, and `>` writes the result into the file `win.sh`.)

```bash
printf '#!/usr/bin/env bash\r\necho hello\r\n' > win.sh
chmod +x win.sh
./win.sh
```

```text
env: $'bash\r': No such file or directory
env: use -[v]S to pass options in shebang lines
```

Windows ends each line with two invisible characters, `\r\n`. Linux uses only `\n`. So `env` looks for a program with the name `bash\r`. Newer versions of `env` even show the `\r`. (The second line is only a guess of `env`. Ignore it here.) This removes them:

```bash
sed -i 's/\r$//' win.sh
./win.sh
```

```text
hello
```

`sed` edits text. `-i` changes the file itself, and `s/\r$//` replaces a `\r` at the end of a line (`$`) with nothing.

### Find help without the internet

| You type | You get |
| --- | --- |
| `help cd` | Help for a **builtin** of Bash. `help` alone lists all of them |
| `man date` | The manual of a program. Search with `/word`, leave with `q` |
| `date --help` | A short help of the program itself |
| `man bash` | Everything about Bash. It is long, so search in it |

## Worked example

**Problem:** each morning, Lena wants to see on the old server: the name of the machine, how long it has been running, and how full the disk is.

1. **Do it by hand first.** At the prompt, try each command alone: `hostname`, `uptime -p`, `df -h /`. `-p` means "pretty", in words. `-h` means sizes for humans, with `G` and `M`. `/` is the main disk.
2. **Write down what worked**, one command per line, with a heading for each.
3. **Add the first line and a comment** that says what the script is for.

   ```bash title="check-in.sh"
   #!/usr/bin/env bash
   # Shows the state of this machine in the morning.

   echo "== Machine"
   hostname

   echo "== Running since"
   uptime -p

   echo "== Disk"
   df -h /
   ```

4. **Test it:** `bash -n check-in.sh`, then `bash check-in.sh`.

   ```text title="Example run"
   == Machine
   beans
   == Running since
   up 5 weeks, 2 days, 3 hours
   == Disk
   Filesystem      Size  Used Avail Use% Mounted on
   /dev/vda1        39G   21G   18G  55% /
   ```

   The columns of `df` are: the device, its size, used, free, used in percent, and the directory where it appears.

5. **Make it a command:** `chmod +x check-in.sh`, and copy it to `~/.local/bin/check-in`.

The important habit is step 1. Do not write 30 lines and then run them for the first time. Write one, run it, write the next.

## Demo lab

Get the lab files once. You need them for the whole course:

```bash norun
sudo apt install -y git
git clone https://github.com/prasaisushant/learn ~/learn
```

`git clone` copies the whole collection of files from the internet into the directory `~/learn`.

**Did you do this already,** for example in the Linux course? Then `git clone` stops with `destination path already exists`. This is no problem. Bring your copy up to date instead. (`-C ~/learn` means "do it in this directory", and `pull` fetches everything that is new.)

```bash norun
git -C ~/learn pull
```

The path to the labs is long. Give it a short name, also once:

```bash norun
sudo ln -s ~/learn/labs/programming/bash /labs
ls /labs
```

You should now see a list of directories with numbers, from `01-first-script` to `39-friday`. (There are also `check-lib.sh` and `friday`. The labs use them.) `ln -s TARGET NAME` creates a **link**: a second name for a place. From now on, `/labs/01-first-script` is this lab, and all commands on the later pages that begin with `/labs` work on your computer.

1. Go to your directory with `cd ~/bash`, and write `opening.sh`. Its first line says that it is for Bash. It prints exactly these three lines, and the name of the user comes from the command `whoami`:

   ```text title="Example run"
   Blue Cup is open
   mira
   Have fun
   ```

2. Give it the right to run.
3. Start it in two ways: with `./` and with `bash`.
4. Run the check. It works from every directory: `bash /labs/01-first-script/check.sh ~/bash/opening.sh`. Expected: `4 of 4 correct`.

<details>
<summary>Solution</summary>

```bash title="opening.sh"
#!/usr/bin/env bash
echo "Blue Cup is open"
whoami
echo "Have fun"
```

Then `chmod +x opening.sh`.

</details>

## Exercises

**Recall**

1. What is the difference between a terminal and a shell?
2. What do the two characters `#!` at the beginning of a file do?
3. `./go.sh` contains `cd /tmp`. Where is your terminal after you ran it?

**Apply**

4. Write `week.sh`, which prints `Week number:` and then the number of the week. Find the right letter for `date` in `man date` or `date --help`.
5. Make a command `hello` that you can call in every directory.
6. With `type`, find out for `echo`, `ls`, `if` and `bash` what they are.

**Troubleshoot**

7. `./report.sh` says `Permission denied`, but `bash report.sh` works. Why, and what do you do?
8. A script prints `line 12: syntax error: unexpected end of file`, but the file has only 11 lines. What do you look for? (A hint: something was opened, and Bash read to the end of the file in search of the other half.)
9. A colleague says: "I start it with `sh setup.sh`, and it says `Syntax error: "(" unexpected`. For you it works." What is the reason?

**Design**

10. Which of these would you put into a script, and which not: a command that you needed once in your life, five commands that you type each Monday, a command that deletes an old customer?
11. A script is 40 lines long and nobody knows whether it still works. How do you find out without breaking something?
12. Should a script for your team end in `.sh`? Give one reason for it and one against it.

<details>
<summary>Solutions</summary>

1. The terminal shows text and takes your keys. The shell is the program that understands the line and starts commands.
2. They tell the kernel which program runs this file.
3. Where it was before. The script had its own shell, and only this one moved.
4. ```bash title="week.sh"
   #!/usr/bin/env bash
   echo "Week number:"
   date +%V
   ```

   `%V` is the ISO week number, as in most calendars in Europe. If you want the year with it, take `%G` and not `%Y`: `date +%G-W%V`. 1 January 2027 still belongs to the last week of 2026, and `%G` knows this.

5. Write the script, `chmod +x`, copy it to `~/.local/bin/hello`, and log in again if the directory is new.
6. `echo` is a builtin, `ls` is a program (or an alias on your machine), `if` is a **keyword**, a word of the language itself, and `bash` is a program.
7. The file has no right to run. `chmod +x report.sh`. With `bash report.sh`, the program that runs is `bash`, and it only has to **read** the file.
8. A block was opened and never closed: an `if` without `fi`, a `do` without `done`, or a `{` without `}`. Bash searched for the end until the file was over. Bash 5.3 often adds which one. (A missing quote has its own message: `unexpected EOF while looking for matching`.)
9. `sh` is dash on Ubuntu, and it does not know the lists of Bash. Start it with `./setup.sh` or `bash setup.sh`.
10. The five commands on Monday, clearly. The one command in your life: no, but write it down. Deleting a customer: yes, if it happens again, because a script can check first and ask. By hand, a typing mistake deletes the wrong one.
11. Read it first. `bash -n` for the form. Then run it on a practice machine, or copy single harmless lines to the prompt. The page about debugging shows more.
12. For: everybody sees at once what it is, and editors colour it. Against: if you write it again in Python later, the name is wrong and all callers must change. A usual rule: libraries and files in a repository with `.sh`, installed commands without.

</details>

## Break-fix scenario

Time limit: 10 minutes. `broken.sh` should print three lines and the date. Copy it with `cp /labs/01-first-script/broken.sh ~/bash/`, and repair it.

```bash title="broken.sh"
# Prints the sign for the door.
#!/usr/bin/env bash
echo "Blue Cup
echo "Open today:"
Date +%A
echo "See you soon"
```

**What Lena reports:** "It says something about a quote, or about the end, and it never shows the day."

<details>
<summary>Solution</summary>

`bash -n broken.sh` shows where Bash gave up:

```bash
bash -n broken.sh
```

```text
broken.sh: line 6: unexpected EOF while looking for matching `"'
```

1. The closing quote in line 3 is missing. Bash took all the following text into it, until the next quote. This is why the message names a line far below the real mistake.
2. `Date` must be `date`. Linux takes capital letters seriously.
3. The shebang is in line 2, so it is only a comment. It must be the first line.

```bash title="fixed.sh"
#!/usr/bin/env bash
# Prints the sign for the door.
echo "Blue Cup"
echo "Open today:"
date +%A
echo "See you soon"
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which program understands the line that you type?
- The terminal
+ The shell
- The kernel
! The terminal only shows text. Bash is a shell.

? Type the two characters with which the first line of a script begins.
= #!
! Together they are called the shebang.

? What must you do once before `./x.sh` works?
+ `chmod +x x.sh`
- `bash x.sh`
- Rename it
! `bash x.sh` works without the right to run, because Bash only reads the file.

? Line 2 of a script fails with `command not found`. What does Bash do?
- It stops
+ It goes on with line 3
- It tries line 2 again
! Bash stops only if you tell it to. More about this on the page about errors.

? What does `bash -n x.sh` do?
- It runs the script without output
+ It checks the form and runs nothing
- It runs the script as a normal user
! It finds missing quotes and brackets, but no wrong names.

? On Ubuntu, `sh x.sh` runs the script with...
- Bash
+ dash
- The program from the first line
! With `sh` in front, the first line is only a comment.

? Type the command that runs the lines of a file in your current shell.
= source
= .
! A single dot does the same.

? Why does the current directory not belong to `PATH`?
- It would be too slow
+ Somebody could put a false `ls` there
- Linux does not allow it
! It is possible, but dangerous.

? A script fails with `env: $'bash\r': No such file or directory`. What is wrong?
- Bash is not installed
+ The file has Windows line ends
- The script has no right to run
! Remove them with `sed -i 's/\r$//' FILE`.

? Which command shows help for the builtin `cd`?
+ `help cd`
- `cd --manual`
- `whatis bash`
! `man` is for programs, `help` for builtins.
```

## Common mistakes

- **A space or an empty line before `#!`.** Then it is a comment, and the kernel does not see it.
- **Calling your script `test` or `time`.** These names exist already in Bash. Called by its name, yours is never run. Only `./test` would find it.
- **Writing much, testing late.** One line, one test.
- **Trusting a script because it printed "done".** It prints that also after ten errors.

## In production

- **Container images** often have no Bash. Alpine Linux has only the small shell of BusyBox under `/bin/sh`. A script with `#!/usr/bin/env bash` then fails with `env: can't execute 'bash'`. Install Bash, or write for `sh`.
- **CI systems** (continuous integration: servers that test your work after each change), such as GitHub Actions and GitLab, run your `run:` or `script:` lines with a shell. They are small scripts, and everything in this course holds for them.
- **Scripts belong into Git.** Then you know who changed which line, and why.

## The same idea in other languages

<details>
<summary>Compare with Python, Go and Rust (skip this on the first visit)</summary>

| Language | What is different |
| --- | --- |
| [Python: running Python](/programming/python/02-running-python/) | Also read by an interpreter, but the whole file is checked first, and an error stops the program |
| [Go: first program](/programming/go/01-first-program/) | Is translated once into a finished program. Mistakes in names are found before it can run |
| [Rust: first program](/programming/rust/01-first-program/) | As Go, with an even stricter check |

</details>

## Oral questions

1. *What happens when you type `./x.sh` and press Enter?* Strong answer: the shell starts a new process, the kernel reads `#!` and starts that interpreter with the file as argument, the lines run one by one, the shell waits for the exit code. ([The first line](#the-first-line-))
2. *What is the difference between running and sourcing a script?* Strong answer: a new shell against your own; variables, `cd` and `exit`. ([Why `cd` in a script does not move you](#why-cd-in-a-script-does-not-move-you))
3. *`#!/bin/bash` or `#!/usr/bin/env bash`?* Strong answer: a fixed path against a search in `PATH`; other systems; that `PATH` decides which Bash runs. ([The first line](#the-first-line-))
4. *A script works with `bash x.sh` but not with `./x.sh`. What can it be?* Strong answer: the right to run, the shebang, Windows line ends, a disk mounted with `noexec`. ([A fault that you cannot see](#a-fault-that-you-cannot-see-windows-line-ends))
5. *What does Bash do after a command failed?* Strong answer: it goes on; why this is dangerous. ([Read the error message](#read-the-error-message))

## Cheat sheet

| Task | How |
| --- | --- |
| First line | `#!/usr/bin/env bash` |
| Allow to run, run | `chmod +x x.sh`, `./x.sh` |
| Run without the right | `bash x.sh` |
| Read into your own shell | `source x.sh` or `. x.sh` |
| Check the form | `bash -n x.sh` |
| What is this command? | `type NAME` |
| Help | `help BUILTIN`, `man PROGRAM`, `PROGRAM --help` |
| Remove Windows line ends | `sed -i 's/\r$//' x.sh` |
| Own commands | `~/.local/bin` |

## Primary sources

- [Bash manual: Shell scripts](https://www.gnu.org/software/bash/manual/bash.html#Shell-Scripts)
- `man bash`, `man 2 execve` (section "Interpreter scripts"), `help source`, `help type`

```next
You write a script, start it in three ways, and read its error messages like an address. You can even read the first two lines of `friday.sh`.
In line 6, Tom writes `src=${1:-/srv/cup/sales}`. A dollar sign, curly brackets, a colon and a minus. Is this still a language? Yes, and it only says: "if you told me a place, I look there."
/programming/bash/02-variables/ | Variables
```
