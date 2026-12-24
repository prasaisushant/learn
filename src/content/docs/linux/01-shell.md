---
title: The shell and the command line
description: How Bash finds and runs commands, connects them with pipes, and reports failure.
sidebar:
  order: 1
---

*Tested on Ubuntu 26.04.1 LTS, Bash 5.3.9, uutils coreutils 0.10.0.*

```story
In Tom's home directory lies a script: `do-not-touch.sh`.
Of course, you want to look inside. `cat do-not-touch.sh` shows only a few lines. One of them makes you cold: `rm -r $OLD/*`.
"Is that bad?" asks Mira. "Only on the day when `OLD` is empty," you say. "Then it reads: delete everything, starting at the top."
How can a single missing word become a disaster? For this, you must know what the shell does with a line **before** it starts anything.
```

```guess
? You type `rm *.log`. Who finds out which files end with `.log`?
- The program rm
- The kernel
+ The shell, before rm even starts
! `rm` never sees the star. It gets a finished list of names. The shell rewrites your line first, and only then does it start a program. Nearly every riddle on this page has this same solution.
```

## The basics first

The shell is a very obedient, very literal waiter. You say a sentence, and the waiter does three things, always in this order:

```scene
title What the shell does with your line
y person 0,0 "You" "rm *.log"
s terminal 48,0 "Shell" "the waiter"
d folder 48,1.4 "Directory" "a.log b.log"
p gear 100,0 "rm" "the program"
y -- s
s -- d
s -- p
step You type `rm *.log` and press Enter. | y>s "rm *.log" blue | hi y
step **First, it cuts** the line at the spaces: `rm` and `*.log`. | | hi s
step **Second, it replaces.** Which names fit the star? It looks into the directory. | s>d "*.log?" orange ; d>s "a.log b.log" green | hi d
step **Third, it starts** the program and hands over the finished words. `rm` hears only "a.log, b.log". | s>p "a.log b.log" green | hi p
```

**Cut, replace, start.** If a command does something strange, ask yourself: what did the line look like after step two? (There is one exception: what comes out of a variable **without quotes** is cut a second time. That is why you need [quotes](#quoting).)

You can even look at it. Put `echo` in front:

```bash
echo rm *.log
```

It prints the line that `rm` would get, and deletes nothing. Two limits: you do not see where one name ends and the next begins if a name contains a space. And use it only for a simple command. If the line has a `>`, `|`, `;` or `&&`, the shell still carries that part out: `echo cmd > file` overwrites the file. The same is true for a command in `$( )`: it really runs.

### Three pipes on every program

Every program is born with three connections, like a coffee machine with one pipe for water, one for coffee and one for waste:

```scene
title Every program has one entrance and two exits
k tablet 0,0.6 "Keyboard" "0: input"
p gear 45,0.6 "Program"
s tv 100,0 "Results" "1: output"
e bell 100,1.3 "Errors" "2: errors"
k>p "0" blue
p>s "1" green
p>e "2" red
```

Normally, both exits end on your screen. The signs `>`, `2>` and `|` only change **where a pipe ends**. This is the whole secret of the longest command lines that you will ever see.

:::tip[First visit?]
Read [Getting around](#getting-around), [Quoting](#quoting) and [Streams](#streams-redirection-and-pipes). Then try the lab, and come back for the rest when you need it.
:::

## Why this matters

A cleanup job runs `cd $BUILD_DIR && rm -rf *` every night. One night the
variable is empty. `cd` with no argument succeeds and moves to the home
directory, and the job deletes everything in it. Nothing was broken in `rm` or
`cd`. The author did not know what the shell does with an empty, unquoted
variable.

## Objectives

After this page you can:

- explain what the shell does between pressing Enter and a program starting
- redirect output and errors separately, and build a pipeline
- predict how quoting changes the arguments a program receives
- use exit codes to tell success from failure
- diagnose "command not found", "permission denied" and "bad interpreter"
- find the answer to a command question using only the local manual

## Prerequisites

[What is Linux?](/linux/28-what-is-linux/) explains the words kernel, shell and terminal, and your first commands. You need a terminal on an Ubuntu virtual machine that you can break safely.

## Mental model

The shell is a program that reads what you type and starts other programs for you.
Before it starts them, it **rewrites your line**. The program never sees what you
typed. It only sees the result.

```console
$ name=logs
$ echo $name/*.log
logs/access.log
```

You typed `$name/*.log`, but `echo` received `logs/access.log`. The shell did this:

1. It replaced `$name` with `logs`. The line is now `echo logs/*.log`.
2. It replaced `logs/*.log` with the names of matching files.
3. It started `echo` with the result.

Most surprises in the shell come from this rewriting. These are the steps, in order. Each is explained on this page:

```mermaid
flowchart TD
  A[Read the line] --> B[Split it into words and operators]
  B --> B2["Braces: {a,b}"]
  B2 --> C["~, variables, $( ) and $(( ))"]
  C --> D[Split unquoted results on spaces]
  D --> E["Wildcards into file names: *"]
  E --> F[Set up redirections]
  F --> G{What is the first word?}
  G -->|builtin or function| H[Run inside the shell]
  G -->|program| I[Find it in PATH and start a new process]
```

## In depth

### How to read the examples

Many examples show a command together with its output:

```console
$ echo hello
hello
```

- `$` at the start stands for your prompt, such as `you@server:~$`. **Do not type it.** Type only `echo hello`.
- The lines without `$` are the output. Do not type them either.
- A line that starts with `#` inside a code block is a comment. The shell ignores it.

If you paste the `$` too, you see `$: command not found`. Blocks without a `$` contain only commands
or the content of a file, so you can copy them whole.

**When you copy from a website**, signs can change without a visible difference. A minus becomes a long dash, and then `–l` is no option any more. Straight quotes become curly ones, `“` and `”`, and the shell does not know them. A space can be a special space. If a command looks right and still fails, delete these signs and type them again.

### Getting around

You are always **in** one directory, the current directory. `pwd` prints it, and `cd`
moves you to another one:

```console
$ pwd
/home/student/demo
$ cd logs
$ pwd
/home/student/demo/logs
$ cd ..
$ pwd
/home/student/demo
```

`cd logs` went down into `logs`, and `cd ..` went one level up.

There are two ways to write a path:

- **Absolute:** starts with `/`, for example `/var/log`. It means the same place wherever you are.
- **Relative:** starts with anything else, for example `logs`. The shell begins at the current directory.

| Short form | Meaning |
| --- | --- |
| `.` | The current directory |
| `..` | The directory above |
| `~` | Your home directory |
| `cd -` | Back to the directory you were in before |

The commands you need every day:

| Command | What it does |
| --- | --- |
| `ls -la` | Lists files. `-l` shows details, `-a` includes hidden names, which start with a dot |
| `cp -a src dst` | Copies. `-a` keeps permissions, times and links |
| `mv old new` | Renames or moves |
| `rm -r dir` | Deletes a directory and everything in it. **There is no undo** |
| `less file` | Shows a file page by page. `/word` searches, `q` quits |
| `head -n 5 file` | First 5 lines |
| `tail -n 5 file` | Last 5 lines. `tail -f file` keeps showing new lines. For log files, use `tail -F` ([why](/linux/08-logs/#tail--f-or-tail--f-the-log-was-rotated)) |
| `cat file` | Shows a whole short file. `cat a b` shows two files, one after the other |
| `mkdir dir` | Creates a directory. `-p` also creates the ones above it, and does not complain if it exists |
| `touch file` | Creates an empty file |

**The home of somebody else.** `~` is your own home directory. `~bob` is the home of the user `bob`: `cd ~bob`.

**Copy or move several files.** You can name several sources. Then the **last** name must be a directory that already exists:

```console
$ cp a.txt b.txt backup
cp: target 'backup': No such file or directory
$ mkdir backup
$ cp a.txt b.txt backup/
```

A trap: with only **one** source, `cp a.txt backup` works even without the directory. It then makes a file that is called `backup`. Write the slash at the end, `backup/`, and `cp` complains instead.

**`cp` and `mv` overwrite without a question.** If the target exists, its old content is gone. Two options protect you:

| Option | Effect |
| --- | --- |
| `cp -i`, `mv -i` | Ask before a file is overwritten (*interactive*) |
| `cp -n`, `mv -n` | Never overwrite (*no clobber*) |

**Follow a link, and then go up.** `/srv/app` may be a symbolic link to `/data/app-2`. After `cd /srv/app`, the shell remembers the way that you came. `pwd` prints `/srv/app`, and `cd ..` leads to `/srv`. But `ls ..` asks the system, and there the real parent is `/data`. `pwd -P` shows the real path (*physical*), and `cd -P` goes by it.

**The last directory** is in the variable `OLDPWD`. `cd -` uses it to bring you back.

**Show what you do.** `-v` (*verbose*) lets `cp`, `mv`, `rm` and `mkdir` print the name of each file that they handle.

`head -n -1 FILE` prints everything **except** the last line. (A minus in front of the number means "without the last ones".)

### How a command is found

When you type a command, the shell first asks: can I do this myself, or do I have to
start a program? `type` shows the answer:

```console
$ type cd ls grep
cd is a shell builtin
ls is /usr/bin/ls
grep is /usr/bin/grep
```

- A **builtin**, such as `cd`, is a part of the shell. No new program starts.
- A **program**, such as `ls`, is a file on the disk. The shell has to find it and start it.

#### Why `cd` is a builtin

Two facts explain it:

1. Every running program, called a process, has its **own** current directory.
2. A program that you start gets a **copy** of the shell's current directory. If it changes its copy, the shell does not notice.

Imagine that `cd` were a separate program:

```mermaid
sequenceDiagram
  participant S as Your shell (in /home/student)
  participant C as Separate cd program
  S->>C: start, with a copy of /home/student
  C->>C: change own directory to /tmp
  C-->>S: exit
  Note over S: still in /home/student
```

The program would move itself and then end. Your shell would not have moved. Only the
shell can change the shell's own directory, so `cd` has to be built in.

You can see this yourself. Parentheses run commands in a second shell, a copy of yours:

```console
$ pwd
/home/student
$ (cd /tmp; pwd)
/tmp
$ pwd
/home/student
```

The copy moved to `/tmp` and ended. Your shell stayed where it was.

<details>
<summary>Try it: a script go.sh contains only the line cd /var/log. Where are you after ./go.sh, and where after source go.sh?</summary>

After `./go.sh` you are still in the old directory. The script ran in a new process, and
only that process moved. After `source go.sh` you are in `/var/log`, because `source` runs
the lines in your own shell.

</details>

#### How the shell finds a program

You type `ls`, but the file is `/usr/bin/ls`. The shell finds it with `PATH`, a list of
directories separated by colons. `echo "$PATH"` prints yours. A short example:

```text
/usr/local/bin:/usr/bin:/bin
```

The shell looks in these directories from left to right and runs the first match:

1. Is there a `/usr/local/bin/ls`? No, go on.
2. Is there a `/usr/bin/ls`? Yes. Run it and stop looking.

If no directory has the file, you see `command not found`.

```scene
title PATH: ask one door after the other, and stop at the first hit
s terminal 0,0 "Shell" "looks for ls"
a folder 36,0 "/usr/local/bin" "no ls here"
b folder 72,0 "/usr/bin" "here it is"
c folder 100,0 "/bin" "never asked"
s -- a
a -- b
b -- c
step You type `ls`. The shell opens its list `PATH` and goes to the first directory. | s>a "ls?" blue | hi a
step Nothing. On to the second one. | a>b "ls?" blue | hi b
step Found! It starts `/usr/bin/ls` and does not look any further. | b>s "run it" green | hi b
step So if two directories have a program with the same name, **the first one in the list wins**. | | hi a,b
```

#### Why you type `./script.sh`

The shell looks **only** in the directories in `PATH`. It does not look in the directory
that you are in, even if the file is right there:

```console
$ hello.sh
hello.sh: command not found
$ ./hello.sh
hello
```

`.` means "this directory", so `./hello.sh` means "the file `hello.sh` in this
directory". A name that contains a `/` tells the shell exactly where the file is, and it
does not search `PATH`.

This is also safer. Otherwise somebody could put a harmful program called `ls` in a shared
directory, and you might run it by accident.

#### Which `ls` is it?

On Ubuntu 26.04 the core utilities are the Rust implementation, uutils. The GNU
versions are still installed with a `gnu` prefix, such as `gnuls`:

```console
$ ls --version | head -1
ls (uutils coreutils) 0.10.0
```

**All matches, in the order of the shell.** `type` also knows aliases, and `type -a` shows everything with this name:

```console
$ type ll
ll is aliased to `ls -alF'
$ type -a ls
ls is aliased to `ls --color=auto'
ls is /usr/bin/ls
ls is /bin/ls
$ type -a echo
echo is a shell builtin
echo is /usr/bin/echo
echo is /bin/echo
```

The first line wins. The order is always: alias, word of the shell language (such as `if`), function, builtin, and then the files in `PATH`.

**The shell remembers paths.** It searches `PATH` only the first time. `type ls` then says `ls is hashed (/usr/bin/ls)`. This is fast, but it has a trap: if a program moves to another directory, your open shell still tries the old path and says `No such file or directory`. `hash -r` makes it forget everything. `hash` alone shows the list.

**`which` and `whereis`.** Many guides use `which ls`. It searches only the directories in `PATH`. So it does not know aliases, functions and commands of the shell itself: `which cd` prints nothing. `type -a` shows everything. In scripts, write `command -v ls`. `whereis` also finds the manual page:

```console
$ whereis ls
ls: /usr/bin/ls /usr/share/man/man1/ls.1.gz
```

### Quoting

**The problem in one sentence:** the shell uses spaces to separate words, but file names
can contain spaces too. Quotes tell the shell which spaces belong to a name.

**The sign `~` and quotes.** The shell replaces `~` by your home directory only when it stands without quotes at the beginning of a word. In quotes, it is a normal sign. So write `~/"my docs"` or `"$HOME/my docs"`, but not `"~/my docs"`.

#### Spaces separate arguments

```boxes
title Without quotes, the shell cuts at every space
row rm old report.txt
seg rm | program | blue
seg old | first file! | red
seg report.txt | second file! | red
row rm "old report.txt"
seg rm | program | blue
seg old report.txt | one file | green | 2
```

To see what a program receives, define a small helper:

```bash
show() { printf '[%s]\n' "$@"; }
```

This is a **function**: your own command, with a name. What stands between `{` and `}` runs when you type `show`. `"$@"` means "all arguments that I got, each one unchanged". `printf` prints with a pattern: `%s` is the place for a text, and `\n` starts a new line. It repeats the pattern for each argument, so each argument gets its own brackets.

```console
$ show old report.txt
[old]
[report.txt]
$ show "old report.txt"
[old report.txt]
```

Without quotes there are two arguments. With quotes there is one. The quotes themselves
are not passed on. They are only a message to the shell.

**Quotes that do not exist.** In a terminal, `ls` prints `'my file'` with quotes. They are not part of the name. `ls` only shows how you would have to type it. `ls -N` leaves them out.

#### The same happens with variables

```console
$ file="old report.txt"
$ show $file
[old]
[report.txt]
$ show "$file"
[old report.txt]
$ show '$file'
[$file]
```

The shell first replaces `$file` with its value, and **then** splits the result at the
spaces. Double quotes stop the splitting. Single quotes stop everything, so even `$file`
stays as it is.

| You write | What the shell does | The program receives |
| --- | --- | --- |
| `$file` | Inserts the value, splits it at spaces, expands wildcards such as `*` | `old` and `report.txt` |
| `"$file"` | Inserts the value and leaves it alone | `old report.txt` |
| `'$file'` | Nothing | The text `$file` |

This is not only about looks. `rm $file` would try to delete two files, `old` and
`report.txt`. If files with those names exist, you lose the wrong ones.

**The rule:** put double quotes around every variable: `"$file"`. Use single quotes when
you want the text exactly as you typed it.

**One character: the backslash.** `\` takes the special meaning from the next character only:

```console
$ touch a\ b; ls
a b
$ echo "cost \$5"
cost $5
```

`a\ b` is one name with a space. When you press Tab to complete such a name, the shell writes it this way. In double quotes, `\$` is a real dollar sign, and `\"` a real quote.

At the **end of a line**, a backslash means "the command goes on in the next line". Guides use it for long commands:

```bash
sudo apt-get install \
  curl \
  jq
```

After this backslash there must be no space.

```guess
? The variable `dir` is empty. What does `rm -r $dir/*` delete?
- Nothing, because the variable is empty
- The files in the current directory
+ Everything that it can reach, from the top of the tree on
! The shell replaces `$dir` with nothing, and what remains is `rm -r /*`. This has really happened to companies. `"${dir:?}"` stops the line before it runs. You find this form in the part about [variables](#more-that-you-can-do-inside-the-braces).
```

#### Loops over files

The directory `logs` contains three files: `access.log`, `notes.txt` and `old report.txt`.

A **loop** does the same work for each item of a list. `for f in LIST; do COMMAND; done` means: put the first item into `f`, run the command, then the next item. `;` only separates the parts on one line. `$(ls logs)` is replaced by the output of `ls logs`. More about it is in [Loops and conditions](#loops-and-conditions).

This loop is **wrong**:

```console
$ for f in $(ls logs); do echo "[$f]"; done
[access.log]
[notes.txt]
[old]
[report.txt]
```

Three files, but four results. What happened:

1. `$(ls logs)` runs `ls` and inserts its output as plain text.
2. The shell splits this text at spaces and line ends. It cannot know that `old report.txt` was one name.
3. The loop runs once for each piece, so `old` and `report.txt` are treated as two files.

The quotes in `"[$f]"` do not help. The name was already split before the loop started.

This loop is **right**:

```console
$ for f in logs/*; do echo "[$f]"; done
[logs/access.log]
[logs/notes.txt]
[logs/old report.txt]
```

Here the shell itself looks up the files that match `logs/*`. It knows where each name
begins and ends, so every file stays one word, whatever its name contains. Inside the
loop, still write `"$f"` with quotes.

<details>
<summary>Try it: what does for f in "logs/*"; do echo "[$f]"; done print, and why?</summary>

It prints `[logs/*]`, once. Quotes also stop wildcards, so the shell does not look for
files. Leave the `*` outside the quotes. If the directory is in a variable, write
`"$dir"/*`.

</details>

### Variables

A variable is a name for a value. Three rules cover most of it:

```console
$ name=mia
$ echo "$name"
mia
$ echo "${name}_backup"
mia_backup
$ today=$(date +%F)
$ echo "$today"
2026-12-22
```

1. **Set** it without spaces around `=` and without `$`. `name = mia` would try to run a command called `name`.
2. **Read** it with `$`, in double quotes. `$( )` runs a command and gives you its output, so `today` now holds the date.
3. Put **braces** around the name if more text follows. `"$name_backup"` looks for a variable called `name_backup`, finds none, and prints an empty line.

**The shell calculates only with whole numbers.** `echo $((17/5))` prints `3`. For the rest, there is `bc` (package `bc`), a calculator that reads from its input:

```console
$ echo 'scale=2; 17/5' | bc
3.40
```

`scale=2` means two digits after the point. `awk` can do it without another package: `awk 'BEGIN {print 17/5}'` prints `3.4`.

**Which names are allowed?** Letters, digits and `_`, and the first sign is not a digit. `backup_host` and `host2` are right. `backup-host` and `2nd_host` are wrong.

`$PPID` contains the process number of the parent, that is, the program that started your shell.

#### Environment variables: `export`

A variable belongs to your shell. A program that you start does **not** see it, unless you export it. In plain words: a normal variable is a note in your pocket, and `export` puts a copy of the note into the bag of everybody that you send away.

```console
$ x=1
$ bash -c 'echo "[$x]"'
[]
$ export x
$ bash -c 'echo "[$x]"'
[1]
```

`bash -c '...'` starts a second shell. The first time it got nothing. After `export`, it got a copy. It is only a copy: if the second shell changes `x`, yours stays the same.

| You write | Does |
| --- | --- |
| `export NAME=value` | Set and export in one step |
| `NAME=value COMMAND` | Give the variable to this one command only, such as `LANG=C ls` |
| `env` | List all exported variables |
| `unset NAME` | Remove it |

You already have some: `HOME` is your home directory, `USER` your name, `PWD` the current directory, `PATH` the list for commands, and `EDITOR` the editor that other programs open for you.

**Add a directory to your `PATH` for good.** Write this at the end of `~/.bashrc`, and open a new shell. (`nano ~/.bashrc` opens the file. Save with Ctrl+O and Enter, and leave with Ctrl+X.)

```bash
export PATH="$PATH:$HOME/tools"
```

`$PATH:` keeps the old list. Without it, the shell finds no command any more. If that happens, `/usr/bin/nano ~/.bashrc` still works, because it has a full path.

This is only for your shell. [Terminal](/linux/22-terminal/#where-to-set-an-environment-variable) shows where to set a variable for all users or for a service.

```scene
title A normal variable stays at home. An exported one travels along
s terminal 0,0.5 "Your shell" "x=1"
a gear 95,0 "Program" "sees nothing"
b gear 95,1.2 "Program" "has a copy of x"
s>a "without export" gray
s>b "with export: x=1" green
```

**Look at them.** Three commands show variables, and they do not show the same:

| Command | Shows |
| --- | --- |
| `env` or `printenv` | Only exported variables |
| `printenv HOME` | One exported variable |
| `set` | **All** variables of the shell, also the ones without `export`, and the functions |

**Suddenly no command is found.** You have made a mistake in `~/.bashrc`, for example `PATH=/opt/tool` instead of `PATH=$PATH:/opt/tool`. Now even `ls` and `vim` are gone. They are still there, only the shell does not know where to look. Give it a good `PATH` for this window, repair the file, and open a new window:

```bash
PATH=/usr/bin:/usr/sbin
nano ~/.bashrc
```

A full path always works, too: `/usr/bin/nano ~/.bashrc`.

#### Cut off a part of a value

Often you have a file name and need it without its ending. The shell can do this inside the
braces:

```console
$ file=photo.old.jpg
$ echo "${file%.jpg}"
photo.old
$ echo "${file%.jpg}.png"
photo.old.png
```

Read `${file%.jpg}` piece by piece:

| Piece | Meaning |
| --- | --- |
| `${` and `}` | Use a variable, and change the value on the way |
| `file` | The name of the variable, without `$` |
| `%` | Cut at the **end** |
| `.jpg` | The text to cut |

So it means "the value of `file`, without `.jpg` at the end". The new ending `.png` comes
after the closing brace. `"${f%.txt}"` works the same way: `f` is the variable, and `.txt` is
cut from its end.

If the value does not end with that text, nothing is cut. This only makes a new **text**. The
variable stays the same, and no file on the disk is renamed. For that, you give the old and
the new name to `mv`.

`#` does the same at the **start**. A `*` in the cut text means "anything":

| You write | Cuts | `/var/log/app.log` becomes |
| --- | --- | --- |
| `${path%.log}` | This text at the end | `/var/log/app` |
| `${path#/var/}` | This text at the start | `log/app.log` |
| `${path##*/}` | Everything up to the last `/` | `app.log` |
| `${path%/*}` | The last `/` and everything after it | `/var/log` |

To remember it: on a US keyboard, `#` is left of `%`. `#` cuts on the left, and `%` cuts on the
right.

A single sign cuts as little as possible, and a double sign as much as possible:

```console
$ f=backup.tar.gz
$ echo "${f%.*}"
backup.tar
$ echo "${f%%.*}"
backup
```

#### More that you can do inside the braces

```console
$ text="old report old.txt"
$ echo "${text/old/new}"
new report old.txt
$ echo "${text//old/new}"
new report new.txt
$ echo "${text// /_}"
old_report_old.txt
$ echo "${#text}"
18
$ word=Hello
$ echo "${word^^} ${word,,}"
HELLO hello
```

| You write | Result |
| --- | --- |
| `${x/old/new}` | Replaces the first `old` |
| `${x//old/new}` | Replaces every `old` |
| `${x// /_}` | Replaces every space with `_` |
| `${#x}` | The number of characters |
| `${x:0:3}` | 3 characters, counted from position 0 |
| `${x^^}`, `${x,,}` | All upper case, all lower case |
| `${x:-8080}` | The value, or `8080` if `x` is empty or not set |
| `${x:?message}` | Stops a script with the message if `x` is empty or not set |

The last two make scripts safer. `port="${PORT:-8080}"` gives a default value, and
`"${dir:?is not set}"` stops the script before it works with an empty path.

### Wildcards and braces: many names at once

You want to work with 50 files and do not want to type 50 names. The shell can write them for you. We make some empty files first:

```console
$ touch {a,b,c}.txt file{1..3}.log
$ ls
a.txt
b.txt
c.txt
file1.log
file2.log
file3.log
```

`touch` creates an empty file, or sets the date of an existing one to now.

There are two kinds of helpers here, and they work differently.

**Wildcards ask: which files exist?** The shell looks into the directory and writes the matching names into the command.

| You write | Means | Example |
| --- | --- | --- |
| `*` | Any text, also nothing | `*.log` |
| `?` | Exactly one character | `ls ?.txt` finds `a.txt`, but not `file1.txt` |
| `[12]` | One of these characters | `ls file[12].log` finds `file1.log` and `file2.log` |
| `[a-c]`, `[!a-c]` | One from this range, or one that is not in it | |

**Braces write a list.** They do not look at any file. That is why `touch {a,b,c}.txt` could create new ones:

| You write | Becomes |
| --- | --- |
| `{a,b,c}.txt` | `a.txt b.txt c.txt` |
| `file{1..3}.log` | `file1.log file2.log file3.log` |
| `{a,b}{1,2}` | `a1 a2 b1 b2` |
| `cp app.conf{,.bak}` | `cp app.conf app.conf.bak`, a quick copy |

If a wildcard finds nothing, Bash leaves it as it is. The program then gets the star itself:

```console
$ ls *.png
ls: cannot access '*.png': No such file or directory
```

Wildcards do not find hidden files. Use `.*` for them. And before `rm` with a wildcard, run the same line with `echo` or `ls` first. `rm * .log`, with a space by mistake, deletes everything.

```boxes
title Wildcards look at the disk. Braces only write
row You type
seg *.txt | which files exist? | blue
seg {a,b,c}.txt | write this list | orange
row The program gets
seg a.txt | exists | blue
seg a.txt b.txt c.txt | whether they exist or not | orange
```

The shell puts the names in **alphabetical order**. So `rm -rf /*` would begin with `/bin`, then `/boot`, then `/dev`. If somebody stops it after a second, the system is already broken.

### Calculate

`$(( ))` calculates with whole numbers:

```console
$ echo $((7*6)) $((17/5)) $((17%5))
42 3 2
```

17 divided by 5 is 3, and the rest is 2. `%` gives the rest. In `$(( ))`, you need no `$` in front of variables: `n=$((n+1))` adds one.

### Loops and conditions

A `for` loop runs the same commands for each item in a list:

```bash
for f in *.log; do
  cp -- "$f" "${f%.log}.bak"
done
```

In a directory with `a.log` and `b c.log`, this makes the copies `a.bak` and `b c.bak`.
Step by step, for the second file:

1. `*.log` becomes the list of matching names. `f` is now `b c.log`.
2. `"${f%.log}.bak"` becomes `b c.bak`.
3. The shell runs `cp` with these two names. The quotes keep each name together.

`--` means "no more options after this". It protects you from a file whose name starts
with `-`.

**Before a loop changes anything, test it.** Put `echo` in front of the command, look at the
list, and then remove the `echo`:

```bash
for f in *.log; do echo cp -- "$f" "${f%.log}.bak"; done
```

You can send the output of the **whole loop** to one file. `>` writes output into a file, and the
[next section](#streams-redirection-and-pipes) explains it fully. Put it after `done`:

```bash
for f in *.log; do
  echo "found $f"
done > report.txt
```

If you put `> report.txt` after the `echo` inside the loop, each round opens the file again and
empties it. Only the last line would be left.

An `if` runs commands only when a test succeeds:

```bash
if [ -e notes ]; then
  echo "it exists"
else
  echo "it does not exist"
fi
```

`[` is a command. It returns 0 for yes and 1 for no, and `if` looks at this exit code. The
spaces around `[` and `]` are required.

| Test | True when |
| --- | --- |
| `[ -e path ]` | It exists |
| `[ -f path ]`, `[ -d path ]` | It is a normal file, it is a directory |
| `[ -s path ]` | The file is not empty |
| `[ -z "$x" ]`, `[ -n "$x" ]` | The value is empty, is not empty |
| `[ "$a" = "$b" ]` | The two texts are equal |
| `[ "$a" -gt "$b" ]` | The number is greater. Also `-lt`, `-eq`, `-ge`, `-le`, `-ne` |

Bash also has `[[ ... ]]`. It is safer, because it does not split variables, and it knows patterns: `[[ $name == web* ]]` is true for every name that starts with `web`. It works only in Bash, not in the simple shell `sh`.

**What is `$( )` called?** *Command substitution*. The shell runs the command inside and puts its output in this place. Old scripts write it with backticks: `` `date` ``. Both do the same, but `$( )` can stand inside another `$( )`.

One more test for the table: `[ -x path ]` is true if you may **execute** the file, or enter the directory.

#### Read a file line by line

`for` works with a list of words or names. For the lines of a file, use `while read`. The file `t` has two lines with three words each:

```console
$ while read -r name ip state; do echo "$name is $state"; done < t
web1 is up
database2 is down
```

1. `read` takes one line, and puts the first word into `name`, the second into `ip`, and the rest into `state`.
2. It returns 0 as long as there is a line, so the loop goes on.
3. `< t` gives the file to the whole loop. `-r` leaves `\` alone. Always use it.

**The trap: a counter that is lost after a pipe.** We want to count the lines of a file. `seq 5` prints the numbers 1 to 5, one per line:

```console
$ seq 5 > five
$ n=0
$ cat five | while read -r line; do n=$((n+1)); done
$ echo $n
0
```

The loop ran five times, but `n` is still 0. Why?

1. The shell starts **every part of a pipe as a separate process**, a **subshell**. In plain words: it makes a copy of itself, and the copy does the loop.
2. The copy has its own `n`. It counts to 5.
3. When the loop ends, the copy ends too, and its `n` is gone. Your shell still has the old one.

So do not put the loop behind a pipe. Give it the data with `<`. Then it runs in your own shell:

```console
$ n=0; while read -r line; do n=$((n+1)); done < five; echo $n
5
$ n=0; while read -r line; do n=$((n+1)); done < <(cat five); echo $n
5
```

The first form reads a file. The second form reads the output of a command: `<(COMMAND)` runs the command and gives you something that can be read like a file. This is called **process substitution**. The space between the two `<` is needed. It works in Bash, not in `sh`.

The same trap exists for `cd` and for every variable that you set behind a pipe: `echo mia | read -r name` leaves `name` empty.

**The loop that runs only once.** This script should ask every server in a list for its uptime:

```bash
while read -r host; do
  ssh "$host" uptime
done < hosts.txt
```

It asks only the first one. Why? The file is the input of the **whole loop**, so `ssh` inside can read it too. It takes all the remaining lines and sends them to the first server. Give `ssh` nothing to read:

```bash
ssh -n "$host" uptime              # -n: no input
ssh "$host" uptime < /dev/null     # the same by hand
```

#### Your first script

A script is a text file with commands. You need three steps.

1. **Write the file.** Type `nano hello.sh`, enter the two lines below, then save with Ctrl+O and Enter, and leave with Ctrl+X:

   ```bash
   #!/usr/bin/env bash
   echo "Hello $1"
   ```

   The first line begins with `#!` and says which program reads the file. `env` looks for `bash` in the `PATH`, so it works even where `bash` is in another directory.

2. **Make it executable.** A new file is only text, and the system refuses to run it:

   ```console
   $ ./hello.sh Mia
   ./hello.sh: Permission denied
   $ chmod +x hello.sh
   ```

3. **Run it:**

   ```console
   $ ./hello.sh Mia
   Hello Mia
   ```

`bash hello.sh Mia` works without step 2, because then you start `bash`, and it only reads the file.

**`sh` is not `bash`.** `/bin/sh` is another program on every system: on Debian and Ubuntu it is `dash`, a small and fast shell. On Red Hat it is Bash. A script with `#!/bin/sh` that uses `[[ ]]` or lists (arrays) therefore works on Rocky and fails on Ubuntu. Write `#!/bin/bash` if you use what Bash can do. With `#!/bin/sh`, use only the basic language that all shells have in common, called **POSIX**.

**Run your script on another machine without copying it:** `ssh web1 'bash -s' < check.sh`. `bash -s` reads the commands from its input, and this is your file. Arguments come at the end: `ssh web1 'bash -s' -- one two < check.sh`. A `read` in such a script does not wait for you: it takes the next line of the script.

#### Arguments of a script

`$1` is the first argument, `$2` the second, and `$#` is how many there are. `"$@"` is all of them, each one unchanged. In the example, `[ $# -ne 1 ]` means "not exactly one":

```bash
#!/usr/bin/env bash
if [ $# -ne 1 ]; then
  echo "usage: greet.sh NAME" >&2
  exit 2
fi
echo "Hello $1"
```

```console
$ ./greet.sh
usage: greet.sh NAME
$ ./greet.sh "Mia Lee"
Hello Mia Lee
```

More special variables that the shell fills in for you:

| Variable | Holds |
| --- | --- |
| `$?` | The [exit code](#exit-codes) of the last command |
| `$$` | The number (PID) of this shell itself |
| `$!` | The number (PID) of the last program that you started in the background with `&` |
| `$0` | The name of the script |

`$!` is useful to talk to a background program later:

```console
$ sleep 300 &
[1] 1818
$ echo $!
1818
$ kill $!
```

`sleep 300 &` starts a program that waits, and you can go on typing. The shell prints the number of the job, `[1]`, and the PID. `$!` remembers its number, and `kill $!` ends exactly this one.

```fact
The first two characters of a script, `#!`, have their own name: "shebang".
The kernel really reads them. If they are missing, it refuses to run the file, and your shell quietly helps out and runs the lines itself.
```

### Streams, redirection and pipes

#### Every program has three streams

A stream is a channel for text. Each one has a number:

| Number | Name | Normally connected to |
| --- | --- | --- |
| 0 | Standard input | Your keyboard |
| 1 | Standard output: results | Your screen |
| 2 | Standard error: error messages | Your screen |

Results and errors both appear on the screen, so they look like one stream. They are not,
and you can send them to different places.

The number of a stream is called a **file descriptor**. When a program opens more files, they get the next numbers: 3, 4, and so on.

#### Send output to a file

```console
$ echo first > out.txt
$ echo second > out.txt
$ cat out.txt
second
$ echo third >> out.txt
$ cat out.txt
second
third
```

`>` replaces the content of the file, so `first` is gone. `>>` adds to the end.

**A safety catch.** `set -o noclobber` forbids `>` to overwrite a file:

```console
$ set -o noclobber
$ echo y > f
bash: f: cannot overwrite existing file
$ echo z >| f
```

`>|` overwrites anyway, this one time. `>>` still works. `set +o noclobber` switches it off again.

#### Results and errors are separate

This helper prints one line to each stream. `>&2` means "send this to stream 2":

```bash
two() { echo result; echo problem >&2; }
```

```console
$ two > out.txt
problem
$ cat out.txt
result
```

`>` catches only stream 1. The error still goes to the screen. To catch errors, name
stream 2:

```console
$ two 2> err.txt
result
$ cat err.txt
problem
```

#### Throw output away

`/dev/null` is a special file that swallows everything written to it. `two > /dev/null`
hides the results and still shows errors. `two 2> /dev/null` hides the errors, which is useful
with `find` as a normal user. You can use both kinds of redirection in one command, with a
different target for each stream.

#### Send both to one file

```console
$ two > both.txt 2>&1
$ cat both.txt
result
problem
```

Read it from left to right:

1. `> both.txt` connects stream 1 to the file.
2. `2>&1` connects stream 2 to **the place where stream 1 points now**, which is the file.

The order matters. Turned around, it does something else:

```console
$ two 2>&1 > only.txt
problem
$ cat only.txt
result
```

1. `2>&1` connects stream 2 to the place where stream 1 points now. That is still the screen.
2. `> only.txt` moves stream 1 to the file. Stream 2 stays on the screen.

```scene
title The order decides: two > both.txt 2>&1
p gear 0,0.6 "Program"
f file 95,0 "both.txt"
s tv 95,1.2 "Screen"
step At the start, both exits end on the screen. | p>s "1 and 2" gray | hi s
step `> both.txt` moves exit 1 to the file. | p>f "1" green ; p>s "2" red | hi f
step `2>&1` says: exit 2 goes to the place where exit 1 ends **now**. That is the file. | p>f "1 and 2" green | hi f
step Turned around, `2>&1` comes first. At that moment, exit 1 still ends on the screen, so exit 2 stays there. | p>f "1" green ; p>s "2" red | hi s
```

**Start something in the background completely.** Then all three streams need a new place, also the input:

```bash
./long-job.sh > job.log 2>&1 < /dev/null &
```

Who reads from `/dev/null` gets "end of input" at once. So the job can never wait for your keyboard, and it cannot take keys that you meant for something else.

**Two short forms of Bash:**

| Short | The same as |
| --- | --- |
| `cmd &> FILE` | `cmd > FILE 2>&1` |
| <code>cmd &#124;& less</code> | <code>cmd 2>&1 &#124; less</code> |

Use them only in Bash. The simple `sh` reads `cmd &> FILE` in another way: "run `cmd` in the background, and make an empty `FILE`". We tried it: the text came to the screen, and the file had 0 bytes.

#### Pipes connect programs

A pipe is a conveyor belt in a kitchen. Everybody does one small thing and pushes the plate on. Build one yourself:

```try
pipeline
```

`|` takes the results of the left program and gives them to the right one as input. The
file `f` contains the lines `b`, `a`, `b`:

```console
$ sort f
a
b
b
$ sort f | uniq
a
b
$ sort f | uniq | wc -l
2
```

`sort` puts the lines in order, `uniq` removes repeated neighbours, and `wc -l` counts what
is left. A pipe carries only stream 1. Errors still go to the screen.

`tee` sits in a pipe and writes to a file **and** to the screen: `cmd | tee out.txt`. `tee -a`
adds to the end.

**All parts of a pipe run at the same time.** They do not wait for each other. `sleep 5 | echo done` prints `done` at once. But the prompt comes back only after five seconds, because the shell waits until **all** parts have ended.

#### Who opens the file?

In `cmd > file`, the **shell** opens the file before it starts `cmd`. The program does not know
about the file. This explains a famous problem with `sudo`, which runs one command as the
administrator, called root:

```console
$ sudo echo 1 > /etc/test
bash: /etc/test: Permission denied
```

You used `sudo`, so why is it denied? Look at the order:

1. **Your** shell reads the line and sees `> /etc/test`.
2. Your shell tries to open `/etc/test`. It runs as you, and you may not write in `/etc`.
3. It stops here. `sudo` was never started.

`sudo` applies only to `echo`, and `echo` needs no special rights. The part that needs them is the
opening of the file. So let a program open the file, and start **that program** with `sudo`:

```console
$ echo 1 | sudo tee /etc/test
1
```

`tee` reads its input, writes it to the file, and also prints it. Here `tee` runs as root and
opens the file itself, so it works. `tee -a` adds to the end, like `>>`.

```scene
title Why sudo echo 1 > /etc/test is refused
y terminal 0,0.6 "Your shell" "not root"
f file 95,0 "/etc/test" "only for root"
s crown 95,1.3 "sudo" "root rights"
step The shell sees the `>` and wants to open the file **itself**. | y>f "open" blue | hi y
step It is a normal user. The kernel refuses. | f>y "denied" red | hi f
step `sudo` stands in the line, but the shell never came that far. | | hi s
step The way out: a program that runs as root opens the file. That is what `sudo tee /etc/test` does. | y>s>f "sudo tee" green | hi s,f
```

#### A trap: reading and writing the same file

```console
$ sort f > f
$ wc -c f
0 f
```

The file is now empty. The shell empties the target of `>` **before** it starts `sort`, so
`sort` finds nothing to read. Write to a new file and rename it: `sort f > f.new && mv f.new f`.

`sort` has an own option for this wish. `sort -o list.txt list.txt` is safe, because `sort` opens the output only after it has read everything.

#### Text directly in the command: here-documents

You often need to give several lines to a command, for example to create a configuration file. Many guides, and also these pages, use this form:

```bash
name=mia
cat <<EOT
Hello $name
today is $(date +%A)
EOT
```

```text
Hello mia
today is Wednesday
```

1. `<<EOT` says: "Take the following lines as input, until a line that contains only `EOT`."
2. `EOT` is a free choice. Many people write `EOF`.
3. The shell replaces variables in the text.

If you do **not** want that, for example because the text is itself a script, put the word in quotes: `cat <<'EOT'`. Then `$name` stays as it is.

To write a file of root, combine it with `tee`:

```bash
sudo tee /etc/sysctl.d/90-local.conf > /dev/null <<'EOT'
vm.swappiness = 10
EOT
```

`tee FILE` writes its input into the file **and** to the screen. `> /dev/null` hides the second one. `tee -a` adds to the end and does not overwrite. This is useful on its own: `make 2>&1 | tee build.log` shows the output and keeps it.

For one short text, there is `<<<`: `grep mia <<< "ben and mia"`.

The form with three signs, `<<<`, has a name of its own: **here-string**. It gives one short text to the input: `wc -w <<< "one two three"` prints `3`.

### Exit codes

```story
You run a command, and it prints nothing. "Did it work?" asks Mira.
You type `echo $?` and see a 0. "Yes."
"You asked it with **a question mark**?" Yes. Every program says goodbye with a number, and hardly anybody ever looks at it.
```

```try
exit
```

When a program ends, it returns a number that says how it went. **Zero means success.
Anything else means failure.**

You do not see this number, but the shell remembers it in a special variable called `$?`.
"The last command" is simply the command that ran just before. So run a command, and then
print `$?` to ask "did that work?":

```console
$ true; echo $?
0
$ false; echo $?
1
```

`true` and `false` are tiny commands that only succeed or fail, which is handy for tests. The
`;` lets you write two commands on one line.

Read `$?` **immediately**. Every command replaces it, even `echo`:

```console
$ ls /nope
ls: cannot access '/nope': No such file or directory
$ echo $?
2
$ echo $?
0
```

The first `echo $?` shows the result of `ls`, which failed with 2. The second one shows the
result of the first `echo`, which worked. To use the number later, save it: `code=$?`.

You can act on the result:

```console
$ mkdir new && echo created
created
$ false || echo failed
failed
```

`&&` runs the next command only after success. `||` runs it only after a failure.

#### The codes that you will meet

The full range is 0 to 255. First look at which part of the range a number is in:

| Code | Meaning | Group |
| --- | --- | --- |
| 0 | Success | 1: the program reports a result |
| 1 to 125 | Failure. The program decides what each number means | 1 |
| 126 | Found, but could not be run | 2: the shell could not start it |
| 127 | Command not found | 2 |
| 128 + n (129 to 192) | Ended by signal number n, from 1 to 64 | 3: a signal ended it |
| 255 | Used by some programs, such as `ssh`, for a general error | 1 |

**Group 1: the program itself reports a result (usually 0 to 125).** Each program decides what its
numbers mean, so the same number can mean different things. `grep` is a good example:

```console
$ grep root /etc/passwd > /dev/null; echo $?
0
$ grep nosuchuser /etc/passwd; echo $?
1
$ grep root /nope; echo $?
grep: /nope: No such file or directory
2
```

(`grep PATTERN FILE` prints the lines that contain the pattern. The [next pages](/linux/19-text-tools/) teach it.)

For `grep`, 0 means "found", 1 means "searched, but found nothing", and 2 means "could not
search". So 1 is not always a fault. The manual explains the numbers: `man grep`, section
EXIT STATUS.

**Group 2: the shell could not start the program (126 and 127).**

```console
$ nosuchcmd; echo $?
nosuchcmd: command not found
127
$ touch plain; ./plain; echo $?
./plain: Permission denied
126
```

- **127:** the shell did not find it. Check the spelling, `PATH`, and whether it is installed.
- **126:** the shell found it but may not run it. Usually `chmod +x` is missing.

**Group 3: a signal ended the program (128 + n).** A signal is a short message from the
system or from a user, such as "stop". The code is 128 plus the number of the signal. So
subtract 128 to find the signal: 130 - 128 = 2.

| Code | Signal | What happened |
| --- | --- | --- |
| 128 + n | n | The general rule: ended by signal n |
| 130 | 2, SIGINT | Somebody pressed Ctrl+C |
| 137 | 9, SIGKILL | Killed by force: `kill -9`, or the system ran out of memory |
| 139 | 11, SIGSEGV | The program crashed ("Segmentation fault"). This is a bug in the program |
| 141 | 13, SIGPIPE | It wrote into a pipe that nobody reads any more. Often harmless, for example with `head` |
| 143 | 15, SIGTERM | It was asked to stop: a normal `kill`, or a service that is being stopped |

You do not have to remember the names. `kill -l` translates the code:

```console
$ kill -l 137
KILL
```

Two more numbers are common, although they come from single programs:

| Code | Meaning |
| --- | --- |
| 124 | `timeout` stopped the command, because it took too long: `timeout 1 sleep 100` |
| 255 | `ssh` could not connect or log in. Other codes from `ssh` come from the remote command |

#### Return a code from your own script

`exit` ends a script with the number that you choose:

```bash
#!/usr/bin/env bash
if [ ! -f /etc/myapp.conf ]; then
  echo "configuration is missing" >&2
  exit 1
fi
```

Without `exit`, a script returns the code of its last command. Use only 0 to 125. Larger
numbers would look like the special codes above, and 256 even becomes 0, which means
success.

<details>
<summary>Try it: a container stopped with code 137, and a job in a pipeline with code 127. What do you check first for each?</summary>

137 is 128 + 9, so something killed the container by force. Check memory first. 127 means
"command not found", so a program is missing in the image of the job, or its name is wrong.

</details>

#### Pipes hide failures

A pipeline returns the code of its **last** command only:

```console
$ false | true; echo $?
0
```

`false` failed, but nobody noticed. In real life this is `mysqldump ... | gzip > backup.gz` (the first writes out a database, the second makes it smaller): the
dump fails, `gzip` succeeds, and you believe that you have a backup. Change it with
`pipefail`:

```console
$ set -o pipefail
$ false | true; echo $?
1
```

This holds until you close the shell. `set +o pipefail` turns it off.

To see the code of every part, print `"${PIPESTATUS[@]}"` directly after the pipeline. `PIPESTATUS` is a list with numbered places. `[@]` means all of them, and `[0]` only the first part of the pipeline.

### Windows line endings

A line in a text file ends with an invisible character. Linux uses one, "new line". Windows uses
two, "carriage return" and "new line". If you edit a script on Windows, the extra character stays
at the end of each line. Linux then takes it as part of the text and looks for a program with that
character in its name.

You cannot see it with `cat`, but `cat -A` shows it as `^M`. `$` marks the end of the line:

```console
$ cat -A w.sh
echo hi^M$
$ file w.sh
w.sh: ASCII text, with CRLF line terminators
$ sed -i 's/\r$//' w.sh
```

The last command repairs the file. `\r` is the carriage return, and `$` is the end of the line, so
it means "replace a carriage return at the end with nothing".

**Another gift from Windows: the BOM.** Some editors write three invisible bytes (`ef bb bf`) at the beginning of a file. Then the first line does not begin with `#!`, and Linux does not understand it. JSON and configuration files break, too. `file NAME` says `with BOM`. Remove it with `sed -i '1s/^\xEF\xBB\xBF//' FILE`, or in vim with `:set nobomb`.

### A safe start for scripts

By default, a script **continues after an error**. This one tries to enter a directory
that does not exist:

```bash
#!/usr/bin/env bash
cd /nosuchdir
echo "still running in $PWD"
```

```console
$ bash a.sh
a.sh: line 2: cd: /nosuchdir: No such file or directory
still running in /home/student/demo
```

Now imagine that the next line was `rm -r *`. It would delete the files in the wrong
directory. Add one line at the top of every script:

```bash
#!/usr/bin/env bash
set -euo pipefail
```

With this line, the same script stops at the failed `cd` and returns 1.

| Part | What it does | What it protects you from |
| --- | --- | --- |
| `-e` | Stops at the first command that fails | Continuing in the wrong state |
| `-u` | Treats an unset variable as an error | Typing errors in names |
| `-o pipefail` | A pipeline fails if any part fails | Hidden failures, as above |

An example for `-u`: a script contains `rm -r "$DIRR/tmp"`, but the variable is called
`DIR`. Without `-u`, the unknown name becomes empty, and the command is `rm -r /tmp`. With
`-u`, the script stops with `DIRR: unbound variable`.

This line does not catch everything. `-e` ignores failures inside `if`, `while`, `&&` and
`||`, because there you are testing the result yourself.

### Find the fault in a script

Somebody gives you a script that does not work, and you did not write it. Go in this order.

**Step 1. Look at the first line.** It is called the interpreter line, and it says which program
reads the script. Does that program exist?

```console
$ head -1 i.sh
#!/usr/bin/evn bash
$ ./i.sh
bash: ./i.sh: /usr/bin/evn: bad interpreter: No such file or directory
```

The missing file is not `i.sh` but `/usr/bin/evn`, a typing error for `/usr/bin/env`.

**Step 2. Check the syntax with `bash -n`.** Bash reads the script but does not run anything, so
this is always safe:

```console
$ bash -n bad.sh
bad.sh: line 3: syntax error: unexpected end of file from `if' command on line 1
```

Here an `if` was opened in line 1 and never closed with `fi`. No output means that the syntax is
fine.

**Step 3. Watch it run with `bash -x`.** Bash prints every command just before it runs it, with the
**real values** in place of the variables. This script should say "many files" for a directory with
three files, but it does not:

```bash
#!/usr/bin/env bash
dir=$1
total=$(ls $dir | wc -l)
if [ $total -gt 2 ]; then
  echo "many files"
fi
```

```console
$ bash -x count.sh "my logs"
+ dir='my logs'
++ ls my logs
++ wc -l
ls: cannot access 'my': No such file or directory
ls: cannot access 'logs': No such file or directory
+ total=0
+ '[' 0 -gt 2 ']'
```

How to read this:

1. A line with `+` is a command that Bash ran. `++` is a command inside `$( )`.
2. A line without `+` is normal output or an error.
3. Go down until a value is not what you expect. `total=0` is wrong, so the fault is just above it.
4. `ls my logs` has two names instead of one. The quotes around `$dir` are missing.

With `ls "$dir"`, the trace shows `ls 'my logs'`, then `total=3`, then `many files`.

`bash -x` **really runs** the script. If the script deletes or changes things, use a test machine.

Always give the name of a script. `bash -x` alone starts a new shell and prints hundreds of lines
from its startup files, such as `~/.bashrc`. If that happens, type `exit` to get back.

**Step 4. Look at the exit code.** Put `echo "code: $?" >&2` directly after the command that you
suspect. The table in [Exit codes](#exit-codes) tells you what the number means.

### Finding help offline

You will often work on servers without a browser. The answers are on the machine:

| You want | Use |
| --- | --- |
| A short reminder of the options | `ls --help` |
| The full manual of a program | `man ls`. Search with `/word`, next match with `n`, quit with `q` |
| Help for a builtin such as `cd` | `help cd` |
| The right command, when you know only the topic | `man -k word` |

The manual has numbered sections, because one name can mean two things. `man passwd`
explains the command (section 1), and `man 5 passwd` explains the file `/etc/passwd`. Section 1
is commands, 2 is system calls, 5 is file formats, 7 is overviews, and 8 is
administration.

**How to read a manual page.** All pages have the same parts:

```console
$ man wc
NAME
       wc  -  Print  newline,  word, and byte counts for each FILE, and a total
       line if more than one FILE is specified.

SYNOPSIS
       wc    [-c|--bytes]     [-m|--chars]     [--files0-from]     [-l|--lines]
       [-L|--max-line-length] [--total] [-w|--words] [-h|--help] [-V|--version]
       [files]
```

| In the synopsis | Means |
| --- | --- |
| `[ ]` | You can leave it out |
| `a\|b` | One or the other. Here the short and the long form of the same option |
| `...` | You can repeat it |
| CAPITALS or underlined, such as `FILE` | Replace it with your own value |

So `wc -l notes.txt` fits: one option, one file. After it come `DESCRIPTION` with each option, often `EXIT STATUS` with the numbers that it returns, `EXAMPLES`, and `SEE ALSO` with related pages. Beginners should jump to the examples: type `/EXAMPLES` and Enter.

**The documentation of a package** is in `/usr/share/doc/PACKAGE/`. There you find a README, the list of changes, and often complete example configurations. On Debian and Ubuntu, `README.Debian` tells you what the distribution does differently. Look there when the manual page has no complete example.

**One name, several sections.** Section 1 is commands, and section 3 is functions for programmers in C:

| Command | Shows |
| --- | --- |
| `man 1 printf` | The command |
| `man 3 printf` | The function in C |
| `man -f printf` (or `whatis printf`) | A list of all pages with this name |
| `man -a printf` | All of them, one after the other |

**You do not know the name?** `apropos WORD` does the same as `man -k WORD`: it searches the short descriptions. On a new system it may say `nothing appropriate`, because its index is missing. `sudo mandb` builds it.

**No manual pages at all?** Small images for clouds and containers leave them out. Ubuntu calls such a system *minimized*. `sudo unminimize` brings them back. Until then, use `--help` or the manual pages on the web.

**Help for a part of a command.** Big commands have parts, and each has its own help: `ip address help`, `nmcli connection help`, `docker run --help`. Their manual pages are often joined with a hyphen: `man ip-address`, `man docker-run`.

**Which files does it use?** Look for the heading `FILES` near the end of a manual page. It lists the configuration files.

**`info`: a third place.** Some GNU programs have a complete book, for example `info coreutils` (package `info`). It is made of pages with links. Move to a link with the arrow keys, and Enter opens it. `u` goes one level up, `n` to the next page, `/` searches, and `q` leaves.

**Search inside a help page.** The search in `man` and `less` understands patterns. `/-x` finds each place where `-x` is mentioned. `/^ *-x` finds the place where it is **explained**, because there it stands at the beginning of a line.

**Help inside of programs.** `h` in `less` and in `top` shows all keys. In vim, `:help` opens the manual, `:help :w` the page about one command, and `:q` closes it.

`apropos -a disk usage` finds only pages with both words. `apropos -s 8 disk` searches only in section 8, the commands for administrators.

## Worked example

**Problem:** a web log shows errors. Which status codes appear, and which path
causes the 500s?

Look at the data before choosing a tool:

```console
$ head -2 logs/access.log
192.0.2.11 10:00:01 GET /login 200 337
192.0.2.12 10:00:02 GET /api/orders 200 374
```

Each line has six fields, separated by spaces. The status is field 5. Now build a pipeline
with one small step at a time:

1. `awk '{print $5}'` prints only field 5 of each line. This `$5` belongs to `awk` and means "column 5". It has nothing to do with a shell variable, and the single quotes keep the shell away from it.
2. `sort` puts equal values next to each other.
3. `uniq -c` counts equal neighbours. This is why `sort` must come first.
4. `sort -rn` sorts by number (`-n`), largest first (`-r`).

```console
$ awk '{print $5}' logs/access.log | sort | uniq -c | sort -rn
    524 200
     52 404
     24 500
```

Now keep only the 500s and count paths:

```console
$ awk '$5 == 500 {print $4}' logs/access.log | sort | uniq -c
     24 /
```

Every 500 comes from `/`, so the fault is in one page and not in the whole
server. Matching the field exactly matters: `grep 500` would also match a line
whose size is 500.

## Demo lab

Files are in
[`labs/linux/01-shell`](https://github.com/prasaisushant/learn/tree/main/labs/linux/01-shell).

Go there first: `cd ~/learn/labs/linux/01-shell` (see [Get a machine for practice](/linux/28-what-is-linux/#get-a-machine-for-practice)). All scripts of a lab must be started from its own directory.

1. Run `./setup.sh`, then `cd ~/lab-shell`. Expected: `Lab ready in /home/you/lab-shell`.
2. Run the two counting pipelines above. Expected: the same counts.
3. Send output and errors to different files:

   ```console
   $ ls /nope logs > out.txt 2> err.txt; echo $?
   2
   $ cat err.txt
   ls: cannot access '/nope': No such file or directory
   ```

4. Count lines in every `.txt` file safely. `find` searches files by their name, and `xargs` hands the names to `wc` (both are on [the next page but one](/linux/19-text-tools/)). `-print0` and `-0` separate names
   with a zero byte, so spaces are harmless:

   ```console
   $ find logs -name '*.txt' -print0 | xargs -0 wc -l
    1 logs/notes.txt
    1 logs/old report.txt
    2 total
   ```

5. Clean up: go back with `cd ~/learn/labs/linux/01-shell`, then run `./teardown.sh`.

## Exercises

**Recall**

1. What are file descriptors 0, 1 and 2?
2. Which exit codes mean "not found" and "found but could not run"?
3. What is the difference between `>` and `>>`?

**Apply**

4. Print the three addresses with the most requests in `access.log`.
5. Save only the errors of a command to a file, and discard its output.
6. Rename every `.txt` file in a directory to `.md`, including names with spaces. ([Hint: cut off a part of a value](#cut-off-a-part-of-a-value))

**Troubleshoot**

7. A script works when you run it, but cron, which starts jobs at fixed times, says "command not found". Why?
8. `sudo echo 1 > /etc/test` says "Permission denied". Why, and what works?
9. `backup.sh | tee log` reports success although the backup failed. Fix it.

**Design**

10. A nightly job copies a database dump to another host. What should the script check, and what should it do when a check fails?
11. When would you stop using Bash and move to Python or Go?
12. How would you make a script safe to run twice? Try `mkdir x` twice, then look up `mkdir -p`.

<details>
<summary>Solutions</summary>

1. Standard input, standard output, standard error.
2. 127 and 126.
3. `>` empties the file first. `>>` adds to the end.
4. `awk '{print $1}' logs/access.log | sort | uniq -c | sort -rn | head -3`
5. `cmd 2> err.txt > /dev/null`
6. `for f in *.txt; do mv -- "$f" "${f%.txt}.md"; done`. The `--` stops a name that starts with `-` being read as an option.
7. Cron runs with a short `PATH` and does not read your interactive shell files. Set `PATH` in the script or use full paths.
8. Your shell opens the file before `sudo` runs, so the redirection has your permissions. Use `echo 1 | sudo tee /etc/test`.
9. Add `set -o pipefail`, or check `${PIPESTATUS[0]}`.
10. Dump command succeeded, dump is not empty, enough space, copy succeeded, checksum matches. Exit non-zero and alert. Write to a temporary name and rename at the end, so a partial file never looks complete.
11. When you need data structures, real error handling, tests or more than about 100 lines.
12. Check state before changing it, use commands that accept an existing result such as `mkdir -p`, and replace files with an atomic `mv`.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh` after `./setup.sh`.

**What the user reports:** "`~/lab-shell/errors.sh` used to write the number of
500 errors for every log file to `out/errors.txt`. Now it doesn't run at all."

It should end with one line per file, including `old report.txt`. There is more
than one fault.

<details>
<summary>Solution</summary>

The error is `/bin/bash^M: bad interpreter`, with exit code 126. `^M` is a
carriage return: the file has Windows line endings, so the kernel looks for a
program called `bash\r`. See [Windows line endings](#windows-line-endings). `file errors.sh` confirms it with "CRLF line
terminators". Fix it with `sed -i 's/\r$//' errors.sh`.

Now it runs but shows two more faults:

- `$(ls logs)` splits `old report.txt`. Use `for f in logs/*; do` and quote `"$f"`.
- `> out/errors.txt` inside the loop empties the file each time, so only the last line stays. Move the redirection after `done`.

```bash
for f in logs/*; do
  n=$(grep -c ' 500 ' "$f")
  echo "${f#logs/}: $n"
done > out/errors.txt
```

`grep -c` prints 0 and returns 1 when nothing matches. That would stop a script
that uses `set -e`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Why must `cd` be a builtin?
- Because it runs faster than a program
+ A separate program could only change its own directory, not the shell's
- Because it needs root rights
- Because it is not in `PATH`
! Every process has its own current directory, and a child cannot change the shell's.

? Type exactly what `echo '$HOME'` prints.
= $HOME
! Single quotes stop all expansion, so the text stays as you typed it.

? Where do errors go with `cmd 2>&1 > f`?
- Into the file `f`
+ To the screen
- Nowhere, they are discarded
! Stream 2 is connected to the place where stream 1 points at that moment, which is still the screen.

? Which exit code does the shell report for a process killed by SIGKILL (signal 9)? Type the number.
= 137
! 128 + 9 = 137.

? Which loop is safe for file names with spaces?
- `for f in $(ls)`
+ `for f in *`
- `for f in "$(ls)"`
! A wildcard gives one word for each name. `$(ls)` is text that is split at spaces, and in quotes it becomes one single word.

? What does `set -u` do in a script?
- Stops at the first command that fails
+ Makes the use of an unset variable an error
- Prints each command before it runs
- Runs the script as another user
! It catches typing errors in variable names. Stopping at failures is `-e`.

? Why do you run `sort` before `uniq -c`?
- `uniq` accepts only letters
- `sort` removes the empty lines
+ `uniq` only compares lines that are next to each other
! Equal lines that are apart would be counted separately.

? What is in `f` after `sort f > f`?
- The sorted lines
- The original lines
+ Nothing, the file is empty
! The shell empties the file before `sort` starts to read.

? Which manual section explains the file `/etc/passwd`? Type the number.
= 5
! Section 5 is file formats: `man 5 passwd`.

? `script.sh` is executable and in your current directory. Type the command that runs it.
= ./script.sh
= bash script.sh
= bash ./script.sh
! The current directory is normally not in `PATH`, so you write `./script.sh`.
```

## Common mistakes

- **"Quotes are only for strings with spaces."** They also stop wildcards and empty values causing damage.
- **"The script printed nothing, so it worked."** Check `$?`.
- **"`&&` and `;` are the same."** `;` always continues. `&&` continues only after success.
- **Reading `ls` output in scripts.** It breaks at spaces. Use `for f in *`.

## In production

- **Containers:** many images have only `sh`, a smaller shell than Bash. Some Bash features, such as `[[ ]]`, do not work there.
- **Kubernetes:** a container with exit code 137 was killed with SIGKILL, often for using too much memory. Code 127 means the command in the manifest does not exist in the image.
- **CI:** a step fails only when its shell returns non-zero. A pipeline without `pipefail` can hide a failed test.

## Oral questions

1. *What happens when I type `ls *.log` and press Enter?* Strong answer: the shell expands the wildcard, finds `ls` in `PATH`, creates a process, runs the program, waits and stores the exit code. `ls` never sees the `*`.
2. *Why does redirection with sudo fail?* Strong answer: the shell opens the file before sudo starts, with your rights. `| sudo tee file` lets a program with root rights open it. ([Who opens the file?](#who-opens-the-file))
3. *What does `set -euo pipefail` protect you from?* Strong answer: each of the three parts with an example. ([A safe start for scripts](#a-safe-start-for-scripts))
4. *How do you debug a script you did not write?* Strong answer: the first line, `bash -n` for the syntax, `bash -x` to see real values, the first wrong value, then exit codes. ([Find the fault in a script](#find-the-fault-in-a-script))
5. *How do you handle file names with spaces safely?* Strong answer: double quotes, `*` instead of `$(ls)`, and `--` before the names. ([Quoting](#quoting), [Loops and conditions](#loops-and-conditions))

## Cheat sheet

| Task | Command |
| --- | --- |
| What will run? | `type -a name` |
| Both streams to a file | `cmd > f 2>&1` |
| Count values | `sort \| uniq -c \| sort -rn` |
| Exit codes of a pipeline | `echo "${PIPESTATUS[@]}"` |
| Check a script without running it | `bash -n script.sh` |
| Watch a script run | `bash -x script.sh` |
| Write a file as root | `cmd \| sudo tee file` |
| Find text in files | `grep -rn 'text' dir` |
| Find large files | `find / -xdev -size +100M 2>/dev/null` |
| Search the manual | `man -k word` |

## Primary sources

- [Bash Reference Manual](https://www.gnu.org/software/bash/manual/bash.html): expansion order, redirection, exit status, `set`
- [POSIX Shell Command Language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html)
- `man 1 bash`, `man 1 find`, `man 1 xargs`, `man 7 man-pages`
- [Ubuntu 26.04 release notes](https://documentation.ubuntu.com/release-notes/26.04/): Rust core utilities

```next
You know what happens between Enter and the start of a program, and you can say why `sudo` does not help in front of a `>`.
Imagine that you work on beans from your sofa. An update is running, 40 minutes long. At minute 25, your Wi-Fi drops. Is the update dead, or does it go on? It depends on one single word that you typed before.
/linux/22-terminal/ | Terminal, editors and jobs
```
