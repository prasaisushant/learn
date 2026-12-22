---
title: The shell and the command line
description: How Bash finds and runs commands, connects them with pipes, and reports failure.
sidebar:
  order: 1
---

*Tested on Ubuntu 26.04.1 LTS, Bash 5.3.9, uutils coreutils 0.10.0.*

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

None. You need a terminal on an Ubuntu virtual machine that you can break safely.

## Mental model

The shell is a program that reads a line, rewrites it, and starts other
programs. Most surprises come from the rewriting step, because the program only
sees the result.

```mermaid
flowchart TD
  A[Read the line] --> B[Split it into words and operators]
  B --> C[Expand variables and command substitutions]
  C --> D[Split unquoted results on spaces]
  D --> E[Expand wildcards into file names]
  E --> F[Set up redirections]
  F --> G{What is the first word?}
  G -->|builtin or function| H[Run inside the shell]
  G -->|program| I[Find it in PATH and start a new process]
```

## In depth

### Getting around

| Command | What it does |
| --- | --- |
| `pwd` | Prints the current directory |
| `cd dir`, `cd ..`, `cd -` | Goes into a directory, up one level, or back to the previous one |
| `ls -la` | Lists files: `-l` long format, `-a` includes names that start with a dot |
| `cp -a src dst` | Copies: `-a` keeps modes, owners, times and links |
| `mv old new` | Renames or moves |
| `rm -r dir` | Deletes a directory and everything in it. There is no undo |
| `less file` | Views a file. `/word` searches, `q` quits |
| `head -n 5`, `tail -n 5`, `tail -f` | First lines, last lines, follow new lines |

A path that starts with `/` is absolute. Any other path is relative to the
current directory. `.` is the current directory and `~` is your home directory.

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

### Quoting

**The problem in one sentence:** the shell uses spaces to separate words, but file names
can contain spaces too. Quotes tell the shell which spaces belong to a name.

#### Spaces separate arguments

To see what a program receives, define a small helper. It prints each argument in its own
brackets:

```bash
show() { printf '[%s]\n' "$@"; }
```

```console
$ show old report.txt
[old]
[report.txt]
$ show "old report.txt"
[old report.txt]
```

Without quotes there are two arguments. With quotes there is one. The quotes themselves
are not passed on. They are only a message to the shell.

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

#### Loops over files

The directory `logs` contains three files: `access.log`, `notes.txt` and `old report.txt`.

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

### Streams, redirection and pipes

Every process starts with three open files: 0 is standard input, 1 is standard
output and 2 is standard error.

| Syntax | Effect |
| --- | --- |
| `cmd > f` | Output to `f`, replacing its contents |
| `cmd >> f` | Output added to the end of `f` |
| `cmd 2> f` | Errors to `f` |
| `cmd > f 2>&1` | Both to `f`. Order matters: point 1 at `f`, then make 2 a copy of 1 |
| `a \| b` | Output of `a` becomes input of `b`. Errors still go to the terminal |

The shell empties the target of `>` before the command starts, so
`sort f > f` destroys `f`.

### Exit codes

Every command returns a number. Zero means success.

| Code | Usual meaning |
| --- | --- |
| 0 | Success |
| 1 to 125 | Failure, defined by the program |
| 126 | Found but could not be run |
| 127 | Command not found |
| 128 + n | Killed by signal n, so 137 is SIGKILL and 143 is SIGTERM |

A pipeline returns the code of its last command, which hides earlier failures:

```console
$ false | true; echo $?
0
$ set -o pipefail
$ false | true; echo $?
1
```

`${PIPESTATUS[@]}` holds the code of every part of the last pipeline.

### A safe start for scripts

```bash
#!/usr/bin/env bash
set -euo pipefail
```

- `-e` stops at the first command that fails. It is ignored inside `if`, `while`, `&&` and `||`.
- `-u` treats an unset variable as an error.
- `-o pipefail` makes a pipeline fail if any part fails.

These catch many mistakes, but they do not replace checking errors yourself.

### Finding help offline

- `man ls` opens the manual. `man 5 passwd` picks section 5, file formats.
- `man -k word` searches manual titles.
- `help cd` documents shell builtins, which have no page of their own.
- `command --help` prints a short summary.

Section 1 is commands, 2 is system calls, 5 is file formats, 7 is overviews and
8 is administration.

## Worked example

**Problem:** a web log shows errors. Which status codes appear, and which path
causes the 500s?

Look at the data before choosing a tool:

```console
$ head -2 logs/access.log
192.0.2.11 10:00:01 GET /login 200 337
192.0.2.12 10:00:02 GET /api/orders 200 374
```

The status is field 5. Count each value. `sort` puts equal lines together,
because `uniq -c` only counts neighbouring lines. `sort -rn` sorts by number,
largest first.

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

1. Run `./setup.sh`, then `cd ~/lab-shell`. Expected: `Lab ready in /home/you/lab-shell`.
2. Run the two counting pipelines above. Expected: the same counts.
3. Send output and errors to different files:

   ```console
   $ ls /nope logs > out.txt 2> err.txt; echo $?
   2
   $ cat err.txt
   ls: cannot access '/nope': No such file or directory
   ```

4. Count lines in every `.txt` file safely. `-print0` and `-0` separate names
   with a zero byte, so spaces are harmless:

   ```console
   $ find logs -name '*.txt' -print0 | xargs -0 wc -l
    1 logs/notes.txt
    1 logs/old report.txt
    2 total
   ```

5. Clean up with `./teardown.sh`.

## Exercises

**Recall**

1. What are file descriptors 0, 1 and 2?
2. Which exit codes mean "not found" and "found but could not run"?
3. What is the difference between `>` and `>>`?

**Apply**

4. Print the three addresses with the most requests in `access.log`.
5. Save only the errors of a command to a file, and discard its output.
6. Rename every `.txt` file in a directory to `.md`, including names with spaces.

**Troubleshoot**

7. A script works when you run it, but cron says "command not found". Why?
8. `sudo echo 1 > /etc/test` says "Permission denied". Why, and what works?
9. `backup.sh | tee log` reports success although the backup failed. Fix it.

**Design**

10. A nightly job copies a database dump to another host. What should the script check, and what should it do when a check fails?
11. When would you stop using Bash and move to Python or Go?
12. How would you make a script safe to run twice?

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
program called `bash\r`. `file errors.sh` confirms it with "CRLF line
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

1. Why is `cd` a builtin?
2. What does `echo '$HOME'` print?
3. True or false: `cmd 2>&1 > f` sends errors to `f`.
4. What exit code does a process killed by SIGKILL give?
5. Which is safer in a loop: (a) `$(ls)` (b) `*`?
6. What does `set -u` do?
7. Why does `uniq -c` need sorted input?
8. What does `sort f > f` leave in `f`?
9. Which manual section describes `/etc/passwd`?
10. How do you run `script.sh` from the current directory, and why?

<details>
<summary>Answers</summary>

1. The current directory belongs to the process, so a child cannot change the shell's.
2. `$HOME`. Single quotes stop all expansion.
3. False. 2 is copied from 1 while 1 is still the terminal.
4. 137, which is 128 + 9.
5. (b). Wildcards give one word per name, and `$(ls)` splits on spaces.
6. It makes using an unset variable an error.
7. It only compares neighbouring lines.
8. Nothing. The shell empties the file before `sort` reads it.
9. Section 5, file formats.
10. `./script.sh`, because the current directory is not in `PATH`.

</details>

## Common mistakes

- **"Quotes are only for strings with spaces."** They also stop wildcards and empty values causing damage.
- **"The script printed nothing, so it worked."** Check `$?`.
- **"`&&` and `;` are the same."** `;` always continues. `&&` continues only after success.
- **Reading `ls` output in scripts.** Use wildcards or `find -print0`.

## In production

- **Containers:** many images have only `sh`, which is `dash` or BusyBox. Arrays and `[[ ]]` do not work there.
- **Kubernetes:** a container with exit code 137 was killed with SIGKILL, often for using too much memory. Code 127 means the command in the manifest does not exist in the image.
- **CI:** a step fails only when its shell returns non-zero. A pipeline without `pipefail` can hide a failed test.

## Oral questions

1. *What happens when I type `ls *.log` and press Enter?* Strong answer: the shell expands the wildcard, finds `ls` in `PATH`, creates a process, runs the program, waits and stores the exit code. `ls` never sees the `*`.
2. *Why does redirection with sudo fail?* Strong answer: the shell opens the file before sudo starts.
3. *What are the limits of `set -e`?* Strong answer: ignored in conditions and in most of a pipeline, and it surprises people in functions called from `if`.
4. *How do you debug a script you did not write?* Strong answer: `bash -n` for syntax, `bash -x` to trace, then check the interpreter line, variables and exit codes.
5. *How do you handle file names safely?* Strong answer: quoting, wildcards, `--`, and zero-byte separators.

## Cheat sheet

| Task | Command |
| --- | --- |
| What will run? | `type -a name` |
| Both streams to a file | `cmd > f 2>&1` |
| Count values | `sort \| uniq -c \| sort -rn` |
| Exit codes of a pipeline | `echo "${PIPESTATUS[@]}"` |
| Trace a script | `bash -x script.sh` |
| Find text in files | `grep -rn 'text' dir` |
| Find large files | `find / -xdev -size +100M 2>/dev/null` |
| Search the manual | `man -k word` |

## Primary sources

- [Bash Reference Manual](https://www.gnu.org/software/bash/manual/bash.html): expansion order, redirection, exit status, `set`
- [POSIX Shell Command Language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html)
- `man 1 bash`, `man 1 find`, `man 1 xargs`, `man 7 man-pages`
- [Ubuntu 26.04 release notes](https://documentation.ubuntu.com/release-notes/26.04/): Rust core utilities
