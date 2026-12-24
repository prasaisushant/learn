---
title: Interview questions
description: Bash interview questions from basic to advanced, each with a short answer, the details, and the question that often comes next.
sidebar:
  label: Interview questions
  order: 95
---

*For Bash 5.3 on Ubuntu 26.04 LTS. Everything here is taught in the lessons, and each answer has a link to its lesson.*

These are 70 questions that people ask about Bash in interviews for work with servers and pipelines. The answers are closed, so that you can try first.

```cards
person | 1. Say it aloud | Answer as if somebody sat in front of you. Knowing it and saying it are two different things
eye | 2. Compare | Open the block. "Short answer" is what you can say in 30 seconds
book | 3. Go deeper | Read the details, and open the lesson if something is new
clock | 4. Come back | Mark the questions that you missed, and try them again after some days
```

There are eleven topics. One topic a day is a good pace. After fifteen questions in a row, you only click.

**What does a good answer look like?** First one clear sentence. Then a small example. Then one trap that you know. And then stop talking, and let the other person ask.

```story
"What does `set -e` do?" asks the man at the table.
"It stops the script if there is an error," says the first one. That is right. The man writes down a word and goes on.
"It stops the script if there is an error, except where it does not," says Lena. "Shall I tell you about the exceptions?" The man puts his pen down.
```

| Topic | Questions | Basic | Intermediate | Advanced |
| --- | --- | --- | --- | --- |
| [First things](#first-things) | 7 | 7 | 0 | 0 |
| [Quoting and expansion](#quoting-and-expansion) | 8 | 2 | 5 | 1 |
| [Decisions, loops and text](#decisions-loops-and-text) | 7 | 2 | 4 | 1 |
| [Functions, streams and files](#functions-streams-and-files) | 7 | 2 | 4 | 1 |
| [Errors and reliability](#errors-and-reliability) | 8 | 2 | 4 | 2 |
| [Debugging, testing and style](#debugging-testing-and-style) | 4 | 1 | 2 | 1 |
| [Processes and speed](#processes-and-speed) | 5 | 0 | 3 | 2 |
| [Security](#security) | 5 | 1 | 2 | 2 |
| [Servers and operation](#servers-and-operation) | 5 | 0 | 3 | 2 |
| [What does this print?](#what-does-this-print) | 10 | 2 | 5 | 3 |
| [How you work](#how-you-work) | 4 | 0 | 3 | 1 |

After the questions, go on with the [interview tasks](/programming/bash/96-interview-tasks/). There, you write and repair scripts yourself.

## First things

Lena sits at a small table. The man opposite has a list, and he begins at the top. These questions are easy, and everybody gets them. This is why a clear answer stands out.

<details>
<summary><strong>Basic</strong> · What does the line <code>#!/usr/bin/env bash</code> do?</summary>

**Short answer.** It tells the kernel which program shall run the file. Here, `env` looks for `bash` in the `PATH` and starts it with the file as an argument.

**Go deeper.** It counts only if the file is started by its name (`./script.sh`). With `bash script.sh`, it is an ordinary comment. `#!/bin/bash` always takes this one file, `env` takes the first Bash in the `PATH`, which matters on a Mac or on NixOS. See [The first line: `#!`](/programming/bash/01-first-script/#the-first-line-).

**They may ask next.** *What happens without this line?* The calling shell usually runs the file itself. So the language depends on who calls. In a container or from `cron`, this may be `sh`.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between <code>sh</code> and <code>bash</code>?</summary>

**Short answer.** `sh` is a standard and the name of a program. `bash` is one shell that can do more. On Ubuntu and Debian, `/bin/sh` is `dash`, which knows only the standard: no `[[ ]]`, no arrays, no `<( )`.

**Go deeper.** So a script with `#!/bin/sh` may only use the standard. ShellCheck checks this. On Alpine, `sh` is BusyBox, on Fedora it is Bash. See [A family of languages](/programming/bash/33-portability/#a-family-of-languages).

**They may ask next.** *How do you find such faults?* `shellcheck` with the right first line, and running the tests with `dash`.

</details>

<details>
<summary><strong>Basic</strong> · You run a script that contains <code>cd /tmp</code>. Why are you still in your old directory afterwards?</summary>

**Short answer.** The script runs as a child process. Each process has its own current directory, and the child cannot change that of its parent.

**Go deeper.** `source script.sh` (or `. script.sh`) runs the lines in the current shell, without a child. Then the change stays, and variables as well. For a small helper, one writes a function. See [Why `cd` in a script does not move you](/programming/bash/01-first-script/#why-cd-in-a-script-does-not-move-you).

**They may ask next.** *What else does a child not hand back?* Variables, options, functions. It can only give back output, files and an exit code.

</details>

<details>
<summary><strong>Basic</strong> · What is an exit code?</summary>

**Short answer.** A number from 0 to 255 that each command hands back at its end. 0 means it worked, everything else means it did not. The last one is in `$?`.

**Go deeper.** Some numbers have a meaning: 126 not executable, 127 not found, 128 + N ended by signal N (130 is Ctrl+C, 137 is KILL, 143 is TERM). `if`, `&&` and `||` only look at this number. See [Every command says whether it worked](/programming/bash/05-decisions/#every-command-says-whether-it-worked).

**They may ask next.** *Why is 0 good?* There is one way to succeed, but many ways to fail, and each one can have its own number.

</details>

<details>
<summary><strong>Basic</strong> · What are <code>$0</code>, <code>$1</code>, <code>$#</code>, <code>"$@"</code>, <code>$?</code>, <code>$$</code> and <code>$!</code>?</summary>

**Short answer.** Name of the script, first argument, number of arguments, all arguments, last exit code, number of this shell, number of the last background job.

**Go deeper.** From the tenth argument on, one needs braces: `${10}`. `"$@"` hands over each argument as it came, `"$*"` makes one single text out of all. See [All arguments at once: `"$@"`](/programming/bash/04-input-and-arguments/#all-arguments-at-once-).

**They may ask next.** *When do you need `"$*"`?* For a message, such as `log "$*"`.

</details>

<details>
<summary><strong>Basic</strong> · What does <code>export</code> do?</summary>

**Short answer.** It marks a variable so that programs started from this shell get a copy of it.

**Go deeper.** Without `export`, only the shell itself (and its subshells) knows the value. It never goes in the other direction. `VAR=x command` hands it over for this one command. See [What a child inherits](/programming/bash/28-processes/#what-a-child-inherits).

**They may ask next.** *Would you hand over a password in this way?* Only for the one command that needs it. Children inherit it, and root and the same user can read it in `/proc`.

</details>

<details>
<summary><strong>Basic</strong> · How does Bash find a command?</summary>

**Short answer.** Aliases (only in the terminal), keywords, functions, built-in commands, and then the directories in `PATH` from left to right. If the word contains a slash, it is a path, and nothing is searched.

**Go deeper.** `type -a name` shows all hits in this order. Bash remembers found paths. After moving a program, `hash -r` helps. The current directory is not in the `PATH`, therefore `./script.sh`. See [Where does Bash look for a command?](/programming/bash/01-first-script/#where-does-bash-look-for-a-command).

**They may ask next.** *Why should `.` not be in the `PATH`?* A file with the name `ls` in a foreign directory would be run instead of the real one.

</details>

## Quoting and expansion

"Now I will write one line on the board," says the man, "and you tell me what happens to it." Keep this picture in mind. Half of the questions here are about one of its steps:

```boxes
title The way of a line, in seven steps
row
seg 1 | words | gray
seg 2 | { } | blue
seg 3 | $ | green | 2
seg 4 | split | red
seg 5 | * ? | orange
seg 6 | quotes away | gray
seg 7 | > < | purple
```

Double quotes switch off the steps 4 and 5 (and also the braces and `~`). That is the whole secret of `"$file"`.

<details>
<summary><strong>Basic</strong> · Why should you write <code>"$file"</code> and not <code>$file</code>?</summary>

**Short answer.** Without quotes, Bash splits the value at spaces and then treats `*`, `?` and `[` in it as wildcards. With quotes, it stays one word.

**Go deeper.** `rm $file` with the value `my file` deletes two other files. An empty value disappears completely. There is no splitting in `x=$y`, inside `[[ ]]` on the left, and in `case $x in`. See [The one rule](/programming/bash/03-quoting/#the-one-rule).

**They may ask next.** *Which tool finds missing quotes?* ShellCheck, with the code SC2086.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between single and double quotes?</summary>

**Short answer.** In single quotes, nothing has a special meaning. In double quotes, `$`, `$( )`, `` ` `` and `\` still work, but the result is not split.

**Go deeper.** A single quote cannot stand inside of single quotes. Write `'it'\''s'` or `"it's"`. `$'a\tb'` is a third form, which knows `\t` and `\n`. See [Three kinds of quotes](/programming/bash/03-quoting/#three-kinds-of-quotes).

**They may ask next.** *Which ones for a program for `awk`?* Single ones, because `$1` belongs to `awk`. Values go in with `-v`.

</details>

<details>
<summary><strong>Intermediate</strong> · In which order does Bash work on a line?</summary>

**Short answer.** Cut into pieces, braces, then the replacing from left to right (tilde, variables, commands, arithmetic), splitting, file names, removing quotes. Then the redirections, and the command starts.

**Go deeper.** From this follows a lot: `{1..$n}` does not work, because braces come before variables. A quote inside of a value is an ordinary character, because the pieces were already found before. See [From a line to a command](/programming/bash/27-expansion/#from-a-line-to-a-command).

**They may ask next.** *How do you count to `$n`?* `for (( i = 1; i <= n; i++ ))`, or `seq "$n"`.

</details>

<details>
<summary><strong>Intermediate</strong> · What is the difference between <code>"$@"</code>, <code>"$*"</code>, <code>$@</code> and <code>$*</code>?</summary>

**Short answer.** `"$@"` is one word for each argument, exactly as they came. `"$*"` is one single word, joined with the first character of `IFS`. Without quotes, both are split again, so both are wrong nearly always.

**Go deeper.** The same is true for arrays: `"${a[@]}"` and `"${a[*]}"`. A joined list with commas: `(IFS=,; echo "${a[*]}")`. See [`@` or `*`, with or without quotes](/programming/bash/13-arrays/#-or--with-or-without-quotes).

**They may ask next.** *What does `"$@"` give without arguments?* Nothing at all, not even an empty word.

</details>

<details>
<summary><strong>Intermediate</strong> · You want to build a command with options step by step. Why not in a text variable?</summary>

**Short answer.** Because a text loses the borders between the arguments. `opts='--name "a b"'` then `cmd $opts` hands over the pieces `"a` and `b"`. An array keeps each argument whole: `args+=(--name "a b")`, then `cmd "${args[@]}"`.

**Go deeper.** `eval` would "repair" the text, and at the same time turn each foreign value into code. With arrays, it is not necessary. See [Build a command](/programming/bash/13-arrays/#build-a-command).

**They may ask next.** *How do you print such a command so that one can copy it?* `echo "${args[*]@Q}"`, or `printf '%q ' "${args[@]}"`.

</details>

<details>
<summary><strong>Intermediate</strong> · What do <code>${f##*/}</code>, <code>${f%/*}</code>, <code>${f%.*}</code> and <code>${f##*.}</code> give for <code>f=/a/b/c.tar.gz</code>?</summary>

**Short answer.** `c.tar.gz`, `/a/b`, `/a/b/c.tar`, and `gz`. `#` cuts at the front, `%` at the back. Doubled, it cuts as much as possible, single as little as possible.

**Go deeper.** These are wildcards, not regular expressions. They need no process, so in loops they are far faster than `basename` and `sed`. See [With a star: "everything up to"](/programming/bash/10-text/#with-a-star-everything-up-to).

**They may ask next.** *How do you remember which one is which?* On an American keyboard, `#` (3) is left of `$` (4), and `%` (5) is right of it.

</details>

<details>
<summary><strong>Intermediate</strong> · Explain <code>${x:-a}</code>, <code>${x:=a}</code>, <code>${x:?a}</code> and <code>${x:+a}</code>.</summary>

**Short answer.** Use `a` if `x` is empty or missing. The same, and also store it in `x`. Stop with the message `a`. And the other way round: use `a` only if `x` has a value.

**Go deeper.** Without the colon, only "missing" counts, and an empty value is accepted. `rm -r "${dir:?}/cache"` is a well-known protection against an empty variable. See [Default values](/programming/bash/02-variables/#default-values).

**They may ask next.** *How do you add an option only if a variable is set?* `cmd ${user:+--user "$user"}`. This is one of the few places without quotes on the outside.

</details>

<details>
<summary><strong>Advanced</strong> · What does <code>eval</code> do, and when do you use it?</summary>

**Short answer.** It joins its arguments and lets Bash read the result once more, from the beginning. I use it only for text that a trusted program has made for this purpose, such as `eval "$(ssh-agent)"`.

**Go deeper.** Every value in it can become code. Most uses can be replaced: arrays for commands, `declare -A` or `local -n` for "variable variables". See [`eval`: once more, from the beginning](/programming/bash/27-expansion/#eval-once-more-from-the-beginning).

**They may ask next.** *What is `local -n`?* A reference: another name for a variable, so that a function can write into a variable of the caller.

</details>

## Decisions, loops and text

"How do you read a file?" It sounds like a question for beginners. But the man looks at your hands while you write: `IFS=`, `-r`, the quotes. Each small word tells him whether you have ever lost a space.

<details>
<summary><strong>Basic</strong> · What is the difference between <code>[ ]</code> and <code>[[ ]]</code>?</summary>

**Short answer.** `[` is an ordinary command, so its words are split, and an empty variable without quotes is a syntax error. `[[ ]]` belongs to the language: no splitting, `&&` and `||` inside, patterns with `==`, regular expressions with `=~`.

**Go deeper.** `[ ]` works in every `sh`. In Bash, take `[[ ]]`. Careful: `[[ $x == $y ]]` treats `$y` as a pattern. With quotes, it is compared literally. See [The old form: `[ ]`](/programming/bash/05-decisions/#the-old-form--).

**They may ask next.** *And `(( ))`?* For numbers: `(( a > b ))`. `[[ a > b ]]` compares as text, so 10 comes before 9.

</details>

<details>
<summary><strong>Basic</strong> · How do you read a file line by line?</summary>

**Short answer.** `while IFS= read -r line; do ... done < file`. `IFS=` keeps spaces at the borders, `-r` keeps backslashes.

**Go deeper.** For a file whose last line has no line break, add `|| [[ -n $line ]]`. Not `for line in $(cat file)`, because this splits at each space and expands wildcards. For large files, prefer `awk`. See [The loop that you know, piece by piece](/programming/bash/14-reading-data/#the-loop-that-you-know-piece-by-piece).

**They may ask next.** *The loop contains `ssh`, and ends after one round. Why?* `ssh` reads the rest of the list from the standard input. `ssh -n`.

</details>

<details>
<summary><strong>Intermediate</strong> · <code>cat f | while read -r x; do n=$((n+1)); done; echo "$n"</code> prints nothing. Why?</summary>

**Short answer.** Each part of a pipeline runs in a subshell. `n` was counted there, and is gone with it.

**Go deeper.** Better: `while ...; done < f`, or `done < <(command)`. `shopt -s lastpipe` lets the last part run in the current shell, in scripts. See [The trap with the pipe](/programming/bash/07-loops/#the-trap-with-the-pipe).

**They may ask next.** *Where else are there subshells without a visible sign?* In `$( )`, after `&`, and in `<( )`.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you go through all files safely, with any names?</summary>

**Short answer.** For one directory, a wildcard: `for f in ./*.txt`, with `nullglob`. For whole trees: `find ... -print0 | while IFS= read -r -d '' f`, or `find ... -exec cmd {} +`.

**Go deeper.** File names may contain everything except `/` and the zero byte, even line breaks. Therefore the zero byte is the only safe separator. `./` in front protects from names that begin with `-`. See [Never read the output of `ls`](/programming/bash/11-files-and-wildcards/#never-read-the-output-of-ls).

**They may ask next.** *What does the loop do without `nullglob` if nothing fits?* One round with the text `./*.txt`.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you calculate with decimals in Bash?</summary>

**Short answer.** Not at all. Bash knows only whole numbers. For money, I calculate in cents. Otherwise `awk` or `bc`: `awk -v a=5 -v b=3 'BEGIN { printf "%.2f", a / b }'`.

**Go deeper.** `$(( 5 / 3 ))` is 1, it cuts off. Numbers with a zero in front are read as octal, so `08` is an error. `10#$n` forces the normal system. See [Real decimals: ask a helper](/programming/bash/06-numbers/#real-decimals-ask-a-helper).

**They may ask next.** *What happens with very large numbers?* 64 bits, up to about 9.2 × 10^18. After that, they jump into the negative, without an error.

</details>

<details>
<summary><strong>Intermediate</strong> · When do you use <code>grep</code>, <code>sed</code>, <code>awk</code>, <code>cut</code>, <code>jq</code>?</summary>

**Short answer.** `grep` finds lines, `sed` changes lines, `awk` works with columns and sums, `cut` takes a simple column, `jq` is for JSON.

**Go deeper.** For a single value that is already in a variable, none of them: `${x#...}`, `${x//a/b}` and `[[ =~ ]]` need no process. And JSON never with `grep`, because spaces and order may change. See [Which one?](/programming/bash/15-text-tools/#which-one).

**They may ask next.** *In a log, the first column is the address of the visitor. Which three addresses come most often?* `awk '{ n[$1]++ } END { for (i in n) print n[i], i }' log | sort -rn | head -n 3`.

</details>

<details>
<summary><strong>Advanced</strong> · How do you take a version such as <code>v1.4.2</code> apart?</summary>

**Short answer.** `[[ $v =~ ^v([0-9]+)\.([0-9]+)\.([0-9]+)$ ]]`, then the parts are in `BASH_REMATCH[1]` to `[3]`.

**Go deeper.** The pattern must not be in quotes, otherwise it is compared literally. The `^` and `$` are important, because without them `xv1.4.2y` fits, too. For complicated patterns, put them into a variable first. See [Take parts out: groups](/programming/bash/12-patterns/#take-parts-out-groups).

**They may ask next.** *How do you compare two versions?* `sort -V`, or field by field with `(( ))`. Not as text, because then 1.10 comes before 1.9.

</details>

## Functions, streams and files

Draw it if you may. For most of these questions, three arrows on a piece of paper say more than ten sentences:

```scene
title cmd > file 2>&1, drawn on a napkin
a gear 0,0.9 "cmd" "1 and 2"
b file 100,0.2 "file" "results"
c terminal 100,1.6 "screen" "messages"
step At the beginning, both 1 and 2 lead to the screen. | a>c "1 and 2" blue | hi a,c
step `> file` turns 1 to the file. | a>b "1" green ; a>c "2" orange | hi b
step `2>&1` makes 2 a copy of what 1 is **now**. So both lead into the file. | a>b "1 and 2" green | hi a,b
```

<details>
<summary><strong>Basic</strong> · What does <code>2&gt;&amp;1</code> mean, and why does the order matter?</summary>

**Short answer.** Channel 2 (errors) goes to where channel 1 goes **at this moment**. `cmd > f 2>&1` writes both into `f`. `cmd 2>&1 > f` sends the errors to the screen.

**Go deeper.** A redirection copies an entry of the table of open files. It does not tie the two together. `&> f` is a short form in Bash. See [The order matters: `2>&1`](/programming/bash/08-streams/#the-order-matters-21).

**They may ask next.** *How do you send only the errors through a pipe?* `cmd 2>&1 > /dev/null | grep ...`, or `cmd 2> >(grep ...)`.

</details>

<details>
<summary><strong>Basic</strong> · What does <code>diff &lt;(sort a) &lt;(sort b)</code> do?</summary>

**Short answer.** It compares the sorted versions without temporary files. `<( )` runs a command and gives a file name from which its output can be read.

**Go deeper.** It is called process substitution, and exists only in Bash, zsh and ksh, not in `sh`. Nobody asks for the exit code of the inner command by itself: neither `set -e` nor `pipefail` notices it. Since Bash 4.4, `wait "$!"` directly afterwards gives it. See [A command as a file: `<( )`](/programming/bash/08-streams/#a-command-as-a-file--).

**They may ask next.** *And `>( )`?* The other direction: `cmd > >(tee log)`. What is written goes into the command.

</details>

<details>
<summary><strong>Intermediate</strong> · What is wrong with <code>local x=$(cmd)</code>?</summary>

**Short answer.** The exit code of `cmd` is hidden, because `local` itself is a command, and it succeeds. So `set -e` and `$?` do not notice the error.

**Go deeper.** Two lines: `local x`, then `x=$(cmd)`. The same is true for `export`, `readonly` and `declare`. ShellCheck reports it as SC2155. See [The trap of `local x=$(...)`](/programming/bash/09-functions/#the-trap-of-local-x).

**They may ask next.** *Why `local` at all?* Without it, each variable in a function is global, and overwrites that of the caller.

</details>

<details>
<summary><strong>Intermediate</strong> · How does a function give back a value?</summary>

**Short answer.** A text through its output: `x=$(func)`. "Yes or no" through its exit code: `if func; then`. `return` only takes numbers from 0 to 255.

**Go deeper.** `$( )` costs a copy of the shell. In a hot loop, let the function write into a variable (`REPLY`), or use `local -n`. For messages to people, a function must use the error channel, otherwise they land in the value. See [Give back more than one value](/programming/bash/09-functions/#give-back-more-than-one-value).

**They may ask next.** *What does a function return without `return`?* The code of its last command. Therefore `[[ -n $x ]] && echo ...` at the end is a trap.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>exec 3&gt; file</code> do?</summary>

**Short answer.** It opens `file` for the rest of the script under the number 3. `echo x >&3` writes into it, `exec 3>&-` closes it.

**Go deeper.** `exec` with a program replaces the shell, `exec` with only a redirection changes the shell's own channels. It is used for logs, for locks with `flock`, and for reading from two files at once. See [`exec` with a redirection: open and close](/programming/bash/29-file-descriptors/#exec-with-a-redirection-open-and-close).

**They may ask next.** *How do you log the whole output of a script?* `exec > >(tee -a log) 2>&1`, and wait for `tee` at the end.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you change a file so that nobody ever sees half of it?</summary>

**Short answer.** Write the new content into a temporary file in the **same directory**, check it, and then `mv` it over the old one. Inside of one file system, this is one single step.

**Go deeper.** The temporary file from `mktemp` has the rights 600, so set the right ones before. For a power failure, `sync` the file before the `mv`. `cmd file > file` is the classic fault: the shell empties the file before `cmd` starts. See [One step: write next to it, then `mv`](/programming/bash/21-safe-changes/#one-step-write-next-to-it-then-mv).

**They may ask next.** *And why not in `/tmp`?* This is often another file system. Then `mv` copies, and copying is not one step.

</details>

<details>
<summary><strong>Advanced</strong> · What exactly happens at <code>x=$(ls)</code>?</summary>

**Short answer.** Bash opens a pipe and copies itself (`fork`). The copy connects its output with the pipe and becomes `ls` (`exec`). The first Bash reads until the end, waits for the child, removes line breaks at the end, and stores the text.

**Go deeper.** Two expensive steps, one to a few milliseconds together. In Bash 5.3, `${ cmd; }` runs without a copy. Zero bytes cannot be stored in a variable, Bash drops them with a warning. See [Copy, then change: `fork` and `exec`](/programming/bash/28-processes/#copy-then-change-fork-and-exec).

**They may ask next.** *How do you make it visible?* `strace -f -e trace=clone,execve bash -c 'x=$(ls)'`.

</details>

## Errors and reliability

The man leans back. "Your script runs at night. Nobody is looking. What can go wrong?" This is the part in which people with experience are recognised. Do not list options. Tell what happened to you once. Two of the questions below are about this picture:

```scene
title The script is asked to stop
s person 0,0.6 "kill PID" "signal to the script only"
b terminal 50,0.6 "your script" "with a trap"
p gear 100,0.6 "rsync" "runs for an hour"
step The script has started a long program, and waits for it. | b>p "waits" blue | hi b,p
step TERM arrives. Bash notes it, but the trap runs only **between** two commands. | s>b "TERM" orange | hi b
step Nothing happens for a while, and then comes the plug. No trap, no tidying up. | s>b "KILL" red | hi b
step The cure: `rsync ... &` and `wait`. TERM interrupts `wait`, and the trap runs at once. | s>b "TERM" green | hi b
```

(systemd is kinder than `kill PID`: it sends TERM to **all** processes of the service, so also to `rsync`. Know the difference, they may ask.)

<details>
<summary><strong>Basic</strong> · What does <code>set -euo pipefail</code> do?</summary>

**Short answer.** `-e` ends the script if a command fails. `-u` makes unknown variables an error. `pipefail` makes a pipeline fail if any part of it fails.

**Go deeper.** It is a net, not a proof. `-e` is switched off in conditions, before `&&` and `||`, and in functions that are called there. See [The net: three switches](/programming/bash/18-errors/#the-net-three-switches).

**They may ask next.** *Do you always use it?* In scripts yes, and in addition explicit checks for the important commands. Never in files that are loaded into a terminal.

</details>

<details>
<summary><strong>Advanced</strong> · Name cases in which <code>set -e</code> does not stop the script.</summary>

**Short answer.** Inside of `if`, `while`, after `!`, and before `&&` or `||`. In functions called in such a place, for all their commands. In `local x=$(cmd)`. In `$( )`, unless `inherit_errexit` is on. And in `<( )`.

**Go deeper.** And in the other direction, it stops where one does not expect it: `(( i++ ))` with `i=0` has the code 1, and `grep` without a hit as well. See [The holes in the net](/programming/bash/18-errors/#the-holes-in-the-net).

**They may ask next.** *What do you do instead?* Check important steps explicitly: `cmd || die "..."`. And tests that let commands fail.

</details>

<details>
<summary><strong>Basic</strong> · How do you make sure that temporary files are deleted?</summary>

**Short answer.** Create them with `mktemp`, and directly after it `trap 'rm -rf "$tmp"' EXIT`. The trap runs at the normal end, after errors, and after Ctrl+C or TERM.

**Go deeper.** Single quotes, so that the value is read only when the trap runs. After KILL or a power failure, no trap runs. So the next start must be able to cope with remains. See ["Whatever happens, do this at the end"](/programming/bash/19-clean-up-and-signals/#whatever-happens-do-this-at-the-end).

**They may ask next.** *What happens with two `trap ... EXIT`?* The second one replaces the first one.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you prevent a script from running twice at the same time?</summary>

**Short answer.** With a lock of the kernel: `exec 9> /run/lock/x.lock; flock -n 9 || exit 75`. It disappears together with the process, also after a crash.

**Go deeper.** A file with the PID is worse: there is a gap between looking and writing, and after a crash it stays. `mkdir` as a lock is one step, but also stays. See [Only one: `flock`](/programming/bash/21-safe-changes/#only-one-flock).

**They may ask next.** *What if a child process keeps running?* It inherits the open number 9 and holds the lock. Close it for the child: `cmd 9>&-`.

</details>

<details>
<summary><strong>Intermediate</strong> · What does idempotent mean? Give an example.</summary>

**Short answer.** Running it twice gives the same result as once. `mkdir -p`, `ln -sfn`, `install`, "add the line only if it is missing".

**Go deeper.** It allows the simplest answer after each crash: start it again. `echo line >> file` is not idempotent, `grep -qxF line file || echo line >> file` is. See [Run it twice: idempotent](/programming/bash/21-safe-changes/#run-it-twice-idempotent).

**They may ask next.** *Why is this important for servers?* Connections break, jobs run twice, people press twice.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you build a retry?</summary>

**Short answer.** A loop with a limit, growing pauses, and only for errors that can pass. In a function: `for (( i = 1; i <= 5; i++ )); do cmd && return; (( i == 5 )) || sleep $(( 2 ** i )); done; return 1`. After the last try, it does not wait.

**Go deeper.** With many clients, add a random part to the pause. Each try needs its own time limit (`timeout`, `curl --max-time`). A request that changes something may only be repeated if it is idempotent. See [Try again](/programming/bash/18-errors/#try-again).

**They may ask next.** *Which errors are not retried?* Wrong password, "not found", wrong arguments. They do not get better by waiting.

</details>

<details>
<summary><strong>Intermediate</strong> · A script works in the terminal, but not in <code>cron</code>. What do you check?</summary>

**Short answer.** The environment: a short `PATH`, another current directory, no terminal, other variables, `sh` as the shell. Then the rights of the user, and the `%`, which is a line break in a crontab.

**Go deeper.** To rebuild it: `env -i HOME="$HOME" PATH=/usr/bin:/bin sh -c '...'`. And send the output somewhere: `>> log 2>&1`, or start it with a systemd timer, then it is in the journal. See [`cron`: five traps](/programming/bash/25-unattended/#cron-five-traps).

**They may ask next.** *How do you notice that it did not run at all?* With a sign of life that somebody watches: the age of a file, or a service that expects a ping.

</details>

<details>
<summary><strong>Advanced</strong> · You send TERM to a script, and nothing happens for a minute. Why?</summary>

**Short answer.** A foreground command is running. Bash runs the trap only after it has ended. The signal went only to the script, and not to its child.

**Go deeper.** Start the child in the background, and `wait` for it: `cmd & pid=$!; wait "$pid"`. `wait` returns at once when a signal comes. Then hand it on: `kill "$pid"`. See [Why does my script react so slowly?](/programming/bash/19-clean-up-and-signals/#why-does-my-script-react-so-slowly).

**They may ask next.** *What does Ctrl+C do differently?* The terminal sends INT to the whole foreground group, so the child gets it, too.

</details>

## Debugging, testing and style

There is no trick question here. He wants to know whether one can work with you: whether you search with a plan, and whether others can read what you write.

<details>
<summary><strong>Basic</strong> · How do you debug a Bash script?</summary>

**Short answer.** I reproduce it with the smallest input, look at the exact message and line, and then use `bash -x`, or `set -x` around the suspicious part. ShellCheck comes before all this.

**Go deeper.** `PS4='+ ${BASH_SOURCE}:${LINENO}: '` shows file and line. `declare -p x` shows hidden characters in a value. Careful: a trace writes secrets into the log. See [Let the script talk: `bash -x`](/programming/bash/22-debugging/#let-the-script-talk-bash--x).

**They may ask next.** *And below Bash?* `strace -f` shows which files and programs are really opened and started.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you test a script that calls <code>curl</code> or <code>systemctl</code>?</summary>

**Short answer.** I put a fake with the same name at the front of the `PATH`. It writes down its arguments and answers as I need it, also with errors.

**Go deeper.** With Bats, each test has its own directory `$BATS_TEST_TMPDIR`. Functions can be tested alone if the script calls `main` only when it was started directly. See [Fakes: test without doing it](/programming/bash/23-testing/#fakes-test-without-doing-it).

**They may ask next.** *What do you test first?* The dangerous cases: empty input, spaces in names, a command that fails, a second start.

</details>

<details>
<summary><strong>Intermediate</strong> · How is a good script of 200 lines built?</summary>

**Short answer.** First line, short description, switches, constants, small functions with `local`, and a last block with `main "$@"` and `exit`. Messages go to the error channel, results to the output, and there is a `--help`.

**Go deeper.** With `main "$@"` and `exit` in one block of curly brackets at the end, Bash has read everything before the work begins, and never looks into the file again. So a change of the file while it is running does no harm. (Without the `exit`, it reads on after `main`.) ShellCheck and `shfmt` run in the pipeline. See [A script has a face](/programming/bash/24-structure-and-style/#a-script-has-a-face).

**They may ask next.** *When is it too large?* When the data get a structure, when several people work on it, or when I am afraid of changing it.

</details>

<details>
<summary><strong>Advanced</strong> · How does a script find files that lie next to it?</summary>

**Short answer.** `here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)`. If it may be called through a link, `realpath` first.

**Go deeper.** `$0` is wrong if the file is loaded with `source`, and `./lib.sh` depends on the directory of the caller. See [Find your own place](/programming/bash/24-structure-and-style/#find-your-own-place).

**They may ask next.** *Why `--`?* For paths that begin with a minus.

</details>

## Processes and speed

These are fewer questions, but they go deeper. One picture is behind nearly all of them:

```scene
title The parent and its copies
a terminal 0,0.8 "Bash" "n=5"
b terminal 60,0 "copy 1" "n=5, then 6"
c gear 60,1.6 "copy 2" "becomes ls"
step For `( )`, `$( )`, `&` and each part of a pipe, Bash makes a copy of itself. | a>b "fork" blue ; a>c "fork" blue | hi a
step What a copy changes stays in the copy. | | hi b
step A copy may turn into another program. | | hi c
step What comes back is only output and an exit code. | b>a "code" green ; c>a "code" green | hi a
```

<details>
<summary><strong>Intermediate</strong> · What is a subshell, and how does it differ from a child process?</summary>

**Short answer.** A copy of the running shell: it knows all variables, also those without `export`, but changes in it do not come back. A child process such as `bash script.sh` begins fresh, and only gets the environment.

**Go deeper.** `( )`, `$( )`, parts of a pipeline, `&` and `<( )` create one. `$$` stays the same in it, `$BASHPID` changes. `{ }` does not create one. See [Subshells: copies without a mask](/programming/bash/28-processes/#subshells-copies-without-a-mask).

**They may ask next.** *What is `( cd dir && make )` good for?* The change of the directory is limited to the brackets.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you run four jobs at the same time and notice if one fails?</summary>

**Short answer.** Start with `&`, remember `$!`, and `wait` for each number separately. `wait` alone always gives 0.

**Go deeper.** For the limit: `wait -n` before each new start, or `xargs -P 4`. Each job writes into its own file, and the results are collected at the end. See [Ask each one](/programming/bash/30-parallel/#ask-each-one).

**They may ask next.** *How many at a time?* For calculating, about the number of cores. For waiting, many more, until the other side suffers.

</details>

<details>
<summary><strong>Advanced</strong> · What is a race condition? Show one in Bash.</summary>

**Short answer.** A fault that depends on who is faster. Two scripts run `n=$(<f); echo $((n+1)) > f` at the same time. Both read 7, both write 8, and one is lost.

**Go deeper.** Ways out: share nothing, only append, or put `flock` around reading and writing. Also `[[ -e f ]] || create f` is a race. See [The race](/programming/bash/30-parallel/#the-race).

**They may ask next.** *How do you find one?* Thinking about "what if somebody comes in between here?", and running it a thousand times in parallel.

</details>

<details>
<summary><strong>Intermediate</strong> · A script with a loop over 100,000 lines is slow. What do you do?</summary>

**Short answer.** Measure first. Then look for processes in the loop, such as `$(echo "$x" | cut ...)`. Replace them by `read` with `IFS` and `${x#...}`, or give the whole file to `awk` once.

**Go deeper.** 1,000 times `$(basename)` took about 3 seconds in our measurement, `${f##*/}` 2 milliseconds. `time` shows it: a lot of `sys` means many processes, much more `real` than `user` and `sys` means waiting. See [What costs time](/programming/bash/31-performance/#what-costs-time).

**They may ask next.** *When do you stop?* When it is fast enough for its purpose.

</details>

<details>
<summary><strong>Advanced</strong> · Why does a container with a start script need 10 seconds to stop?</summary>

**Short answer.** The script is process 1 and waits for the real program. TERM only goes to process 1. There, a signal without a trap has no effect. After 10 seconds, KILL comes.

**Go deeper.** The solution is `exec program "$@"` as the last line. Then the program is process 1 itself. `docker run --init` makes the stop quick, but does not hand the TERM on to the program behind the script. See [Why number 1 is different](/programming/bash/36-containers-and-pipelines/#why-number-1-is-different).

**They may ask next.** *And if something must happen after the program?* Start it with `&`, trap TERM, hand it on, and `wait` in a loop.

</details>

## Security

"I type my name into your form," says the man, and smiles. "My name is `$(reboot)`." In this part, always ask the same question first: **does this text only pass through, or does somebody read it as a program?**

```scene
title One name, two ways
n letter 0,0.8 "$(reboot)" "a name from a form"
q shield 50,0 "printf, in quotes" "passes it through"
e bad 50,1.6 "eval, bash -c" "reads it aloud"
o yes 100,0 "a strange name" "on the screen"
r bolt 100,1.6 "reboot" "the server is down"
step In quotes, the value is only a text. Bash does not look into it again. | n>q "value" green | hi n,q
step It is printed as it is. Strange, but harmless. | q>o "text" green | hi o
step But `eval` and `bash -c "... $name"` make a new program out of it. | n>e "value" red | hi n,e
step Now `$( )` is not a text any more. It runs. | e>r "runs" red | hi r
```

<details>
<summary><strong>Basic</strong> · What is command injection, and how do you prevent it in Bash?</summary>

**Short answer.** A foreign value gets to a place where it is read as code. Prevent it with quotes, `--`, never putting values into program text (`eval`, `bash -c "..$x.."`, `ssh "..$x.."`), and checking at the door.

**Go deeper.** Check with what is allowed: `[[ $name =~ ^[a-z][a-z0-9-]{0,30}$ ]]`. A list of bad characters always has a hole. See [Two kinds of text](/programming/bash/32-security/#two-kinds-of-text).

**They may ask next.** *Is `bash -c "ls \"$x\""` safe?* No. The value becomes program text. A `"` in it closes the quote, and `$(command)` runs even inside of the quotes. Hand it over as an argument: `bash -c 'ls -- "$1"' _ "$x"`.

</details>

<details>
<summary><strong>Advanced</strong> · Why is <code>[[ $n -gt 5 ]]</code> dangerous with a foreign value?</summary>

**Short answer.** `-gt` evaluates the text as arithmetic. In it, `a[$(command)]` is allowed, and the command runs. Quotes do not help.

**Go deeper.** The same is true for `(( ))`, `$(( ))`, array indices and `${x:n}`. First check for digits: `[[ $n =~ ^[0-9]{1,9}$ ]]`. See [The arithmetic trap](/programming/bash/32-security/#the-arithmetic-trap).

**They may ask next.** *And `[ "$n" -gt 5 ]`?* It reports "integer expected" and runs nothing. But a check before it is better anyway.

</details>

<details>
<summary><strong>Intermediate</strong> · How does a script get a password?</summary>

**Short answer.** From a file with the rights 600, from a secret store, or through the environment for exactly one command. Never as an argument, because `ps` shows it, and never in the script or in Git.

**Go deeper.** `curl -H @<(printf ...)` hands over a header without an argument. `set +x` before the place where it is used. See [Secrets](/programming/bash/32-security/#secrets).

**They may ask next.** *It was in Git for one minute. What now?* Replace it. Deleting is not enough.

</details>

<details>
<summary><strong>Intermediate</strong> · What do you think of <code>curl https://... | sudo bash</code>?</summary>

**Short answer.** Unchecked foreign code runs as root, and if the connection breaks, half of it runs. I download a fixed version, compare it with a checksum from my repository, read it, and then run it.

**Go deeper.** To read it in the browser first is not enough: the server can recognise `curl`, and send it another text than the browser. For tools that are needed often, a package or an image of your own is better. See [Downloads](/programming/bash/32-security/#downloads).

**They may ask next.** *Does a checksum from the same page help?* Against broken downloads yes, against an attacker no.

</details>

<details>
<summary><strong>Advanced</strong> · A user may run one script with <code>sudo</code>. What do you look at?</summary>

**Short answer.** Who can change the script, its directory, and everything it loads? Whoever can, is root. Then its arguments, its `PATH`, and the rule itself: no wildcards.

**Go deeper.** With the classic `sudo`, `/usr/bin/cat /var/log/*` in a rule also allows `/var/log/../../etc/shadow` and further files. (The new `sudo-rs` of Ubuntu 26.04 refuses such a `*`.) The script checks its arguments and sets `PATH` and `umask`. See [`sudo` in scripts](/programming/bash/32-security/#sudo-in-scripts).

**They may ask next.** *Why not let the whole script run as root?* The part with rights should be as small as possible: `sudo` for the one command inside.

</details>

## Servers and operation

From one computer to forty. The answers get longer now, and "it depends" is allowed, if you say on what.

<details>
<summary><strong>Intermediate</strong> · Why does <code>ssh host rm "my file"</code> not delete the right file?</summary>

**Short answer.** Two shells read the command. The local one removes the quotes, SSH joins the words with spaces, and the far one splits them again. So `my` and `file` arrive.

**Go deeper.** `ssh host "rm -- ${f@Q}"` protects the value for the second shell. For more than one line: `ssh host bash -s -- args < script.sh`. See [Two shells read](/programming/bash/35-many-servers/#two-shells-read).

**They may ask next.** *Which options does SSH need in scripts?* `-n`, `BatchMode=yes`, `ConnectTimeout`. Code 255 means that SSH itself failed.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you bring a change to 40 servers?</summary>

**Short answer.** The change is repeatable and has a dry run. Then in waves: one server, check, a few, check, the rest. Stop at the first problem, and a report that also names those that did not answer.

**Go deeper.** For a state on many servers (packages, files, services), take Ansible. It knows the difference between "is" and "should be". See [One, some, all](/programming/bash/35-many-servers/#one-some-all).

**They may ask next.** *Why not all at once?* Because a fault would then hit everybody at the same time.

</details>

<details>
<summary><strong>Advanced</strong> · Describe a deploy without a gap, and with a way back.</summary>

**Short answer.** Check the package, unpack it next to the old version, turn a link in one step (`mv -T`), restart, check the health. If it is not healthy, turn the link back.

**Go deeper.** `ln -sfn` alone has a short moment without a link. Settings and data lie outside of the version. Changes of the database must fit both versions. See [Mental model](/programming/bash/37-releases/#mental-model).

**They may ask next.** *What does the health check ask?* Something real, with a time limit, and whether the new version is the one that answers.

</details>

<details>
<summary><strong>Intermediate</strong> · What is different when Bash runs in a CI pipeline?</summary>

**Short answer.** Each step is a new shell without a terminal, so variables are gone after it. The switches depend on the system: in GitHub Actions, `pipefail` is only on with `shell: bash`. Foreign texts such as branch names must not get into the script text.

**Go deeper.** Keep the logic in scripts in the repository, so that one can run them on a laptop. Values for later steps go into the file `$GITHUB_OUTPUT`. See [Bash in a pipeline](/programming/bash/36-containers-and-pipelines/#bash-in-a-pipeline).

**They may ask next.** *`./tests.sh | tee log` is green, although tests fail. Why?* Without `pipefail`, only the code of `tee` counts.

</details>

<details>
<summary><strong>Advanced</strong> · How would you build a small job queue without a database?</summary>

**Short answer.** One file per job, one directory per state, and `mv` as the only change of state. Write into `tmp`, `sync`, move to `new`. A worker holds a `flock` on the job file while it works. If the lock is free, the worker is dead, and the job goes back.

**Go deeper.** This promises "at least once". So jobs must be able to run twice. After several failures, a job goes to a directory for people. See [Step 4: a worker dies](/programming/bash/38-project-job-queue/#step-4-a-worker-dies).

**They may ask next.** *When is this no longer enough?* Several computers, thousands of jobs per second, or many receivers.

</details>

## What does this print?

Say your answer before you open it. Each script was run, and the output is the real one.

**Basic**

```bash
echo $(( 010 + 1 ))
```

<details>
<summary>Show the output</summary>

```text
9
```

A zero in front means octal, and `010` is 8. See [The leading zero](/programming/bash/06-numbers/#the-leading-zero).

</details>

**Basic**

```bash
x=""
set -- $x "$x" a
echo $#
```

<details>
<summary>Show the output</summary>

```text
2
```

The empty value without quotes disappears. With quotes, it is an empty word. So 2. See [An empty value disappears](/programming/bash/03-quoting/#an-empty-value-disappears).

</details>

**Intermediate**

```bash
echo $(( -7 / 2 )) $(( -7 % 2 ))
```

<details>
<summary>Show the output</summary>

```text
-3 -1
```

Bash cuts off towards zero, and the rest has the sign of the first number. See [The rest is more useful than you think](/programming/bash/06-numbers/#the-rest-is-more-useful-than-you-think).

</details>

**Intermediate**

```bash
x=1
( x=2 )
echo "$x"
{ x=3; }
echo "$x"
```

<details>
<summary>Show the output</summary>

```text
1
3
```

Round brackets are a copy, curly ones are not. See [Subshells: copies without a mask](/programming/bash/28-processes/#subshells-copies-without-a-mask).

</details>

**Intermediate**

```bash
set -e
i=0
(( i++ )) || echo "code $?"
echo "i=$i"
```

<details>
<summary>Show the output</summary>

```text
code 1
i=1
```

`i++` gives the **old** value, 0. For `(( ))`, 0 means "false", so code 1. Without the `||`, `set -e` would have ended the script. See [And places where it stops too early](/programming/bash/18-errors/#and-places-where-it-stops-too-early).

</details>

**Intermediate**

```bash
a=("x y" z)
printf '<%s>' "${a[@]}"; echo
printf '<%s>' "${a[*]}"; echo
printf '<%s>' ${a[@]}; echo
```

<details>
<summary>Show the output</summary>

```text
<x y><z>
<x y z>
<x><y><z>
```

One word for each element, everything in one word, and split again. See [`@` or `*`, with or without quotes](/programming/bash/13-arrays/#-or--with-or-without-quotes).

</details>

**Intermediate**

```bash
[[ 10 > 9 ]] && echo yes || echo no
(( 10 > 9 )) && echo yes || echo no
```

<details>
<summary>Show the output</summary>

```text
no
yes
```

In `[[ ]]`, `>` compares as text, and `1` comes before `9`. See [Tests for texts](/programming/bash/05-decisions/#tests-for-texts).

</details>

**Advanced**

```bash
f() { local x=$(false); echo "code $?"; }
g() { local x; x=$(false); echo "code $?"; }
f; g
```

<details>
<summary>Show the output</summary>

```text
code 0
code 1
```

In `f`, you see the code of `local`. See [The trap of `local x=$(...)`](/programming/bash/09-functions/#the-trap-of-local-x).

</details>

**Advanced**

```bash
n=3
echo {1..$n} $(( n ))
```

<details>
<summary>Show the output</summary>

```text
{1..3} 3
```

Braces are worked on before variables. `1..$n` is not a range, so the text stays, and only then `$n` is replaced. See [Step 2: braces do not know any values](/programming/bash/27-expansion/#step-2-braces-do-not-know-any-values).

</details>

**Advanced**

```bash
[[ $$ == "$BASHPID" ]] && echo "same"
( [[ $$ == "$BASHPID" ]] || echo "different" )
```

<details>
<summary>Show the output</summary>

```text
same
different
```

`$$` is the number of the main shell, also in a subshell. See [Numbers: `$$`, `$BASHPID`, `$!`](/programming/bash/28-processes/#numbers--bashpid-).

</details>

## How you work

The list is finished. The man puts it away and asks the questions that he really wanted to ask. Nobody can look up the answers to these. The texts below are examples. Take a story of your own.

<details>
<summary><strong>Intermediate</strong> · You inherit an unknown script without documentation. How do you proceed?</summary>

**Short answer.** Read it without running it: what does it change, delete, call, and who starts it? Then run it with a copy of the data in a safe place, write tests for what it does today, list faults and purposes, and ask people. Only then change it.

**Go deeper.** Old and new one run side by side for a while, and I explain each difference before I switch. See [The archaeologist's rule](/programming/bash/39-project-friday/#the-archaeologists-rule).

**They may ask next.** *What if nobody knows any more what it is for?* Switch it off reversibly, with a notice, and watch. Not on the last day before a holiday.

</details>

<details>
<summary><strong>Intermediate</strong> · When do you use Bash, and when Python or Go?</summary>

**Short answer.** Bash if I connect programs: call, check, go on, with lines as data. Another language if the data have a structure, if it needs libraries, if several people build on it, or if it must be fast.

**Go deeper.** The size alone is not the reason, but from about 200 to 300 lines on, I ask myself the question. Then exit codes, arguments and output can stay, and only the inside changes. See [Step 7: when is Bash the wrong tool?](/programming/bash/39-project-friday/#step-7-when-is-bash-the-wrong-tool).

**They may ask next.** *And Ansible or Terraform?* If I want to describe a state instead of steps.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you keep the quality of scripts in a team?</summary>

**Short answer.** ShellCheck and `shfmt` in the pipeline, Bats tests for everything that can do harm, review like other code, a common template, and `--help` in each script.

**Go deeper.** A finding of ShellCheck may be switched off with a comment, but only for one line, and with the reason. See [ShellCheck for several files](/programming/bash/24-structure-and-style/#shellcheck-for-several-files).

**They may ask next.** *Which rule would you introduce first?* ShellCheck on changed files. It costs nothing, and finds the most.

</details>

<details>
<summary><strong>Advanced</strong> · Tell me about a fault in a script that you have found.</summary>

**Short answer.** They want to hear a story in four parts: what was seen, how you made it small, what the cause was, and what prevents it today.

**Go deeper.** Good examples from this course: the last line without a line break, `08` as an octal number, `local x=$(...)`, `ssh` that eats the list, a lock that a child holds. Take one that you have really had, and say honestly how long it took. See [Four steps, always the same](/programming/bash/22-debugging/#four-steps-always-the-same).

**They may ask next.** *What would you do differently today?* Name one thing: a test, a check, a message.

</details>

```next
You can answer the questions that people ask about Bash, first shortly, then in depth.
Talking is one half. Now somebody turns the laptop around, and pushes it over the table to you.
/programming/bash/96-interview-tasks/ | Interview tasks
```
