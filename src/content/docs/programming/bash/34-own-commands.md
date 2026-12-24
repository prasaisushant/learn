---
title: Commands for your team
description: Startup files, aliases and functions, a prompt that warns you, completion with the Tab key, and installing and updating your own tools.
sidebar:
  label: Commands for your team
  order: 34
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3 and bash-completion 2.16. Time: about 80 minutes with the lab.*

```story
Omar's terminal looks different from Lena's. When he is on a server with real customers, the line in front of the cursor is red. He types `cup re`, presses Tab, and `report` stands there. He presses it again, and sees the names of the branches.
"Which program did you buy for that?" asks Lena.
"Forty lines," says Omar. "Of Bash."
```

```guess
? You press the Tab key after `git chec`, and `git checkout` appears. Who knows the word `checkout`?
- The `git` program, which is running in the background
- The keyboard
+ A Bash function, which is called by the Tab key
! Bash calls a function, gives it the words so far, and gets back a list of suggestions. So you can write such a function for each command, also for your own.
```

## The basics first

### Your terminal reads a file at the start

Each time you open a terminal, Bash reads the file `~/.bashrc`. What is in there is true for each new terminal:

```bash title="my.bashrc"
alias ll='ls -lh'
mkcd() { mkdir -p -- "$1" && cd -- "$1"; }
export EDITOR=nano
```

```bash
shopt -s expand_aliases
source my.bashrc
mkcd new/deep/directory && echo "I am in: ${PWD#"$HOME"/}"
cd ~/bash
type ll mkcd | head -n 3
```

```text
I am in: bash/new/deep/directory
ll is aliased to `ls -lh'
mkcd is a function
mkcd ()
```

(The first line is only needed because this example runs without a person. In your terminal, aliases are always on.)

After a change in `~/.bashrc`: open a new terminal, or load it with `source ~/.bashrc`.

### Alias, function, or script?

| | Good for | Limits |
| --- | --- | --- |
| **alias** | A shorter word, a fixed option | No arguments in the middle, only in the terminal |
| **function** | A few lines, or something that must change **this** shell: `cd`, variables | Only where it was loaded |
| **script** | Everything else | Runs as a process of its own, cannot change your directory |

`mkcd` must be a function. As a script, it would change **its own** directory and end, and you would still be where you were.

### Your own commands

You know the place: `~/.local/bin`. What is in there and can be executed is a command, also for scripts, `cron` jobs with the full path, and other shells. So put tools there, and only comfort into `.bashrc`.

:::tip[First visit?]
Two or three aliases, one function, and the red prompt for dangerous servers. These you can have today. Completion is impressive and not difficult, but it needs an evening.
:::

## Why this matters

You spend many hours in the terminal. Small things that save two seconds are used a hundred times a day. More important: comfort prevents faults. If Tab suggests the names of the branches, nobody types a wrong one. If the line is red, nobody restarts the wrong server.

And there is a step from "my script" to "our tool". A tool can be installed, updated and removed by somebody who has never seen its code.

## Objectives

After this page you can:

- say which startup file is read when
- choose between alias, function and script
- build a prompt that shows the last error, the Git branch and the kind of server
- write completion for your own command, and test it
- write an installer that can be repeated and undone
- give a team a common set of tools

## Prerequisites

- [Functions](/programming/bash/09-functions/), [Options and settings](/programming/bash/20-options/), [Larger scripts](/programming/bash/24-structure-and-style/)

## Mental model

```mermaid
flowchart TD
  A["Bash starts"] --> B{"Is a person sitting there?"}
  B -->|"no: script, cron"| C["Reads nothing of this"]
  B -->|"no: ssh server command, scp"| H["Only ~/.bashrc"]
  B -->|yes| D{"Logged in just now?"}
  D -->|"yes: ssh, console"| E["/etc/profile, then ~/.profile"]
  E --> F["~/.profile loads ~/.bashrc"]
  D -->|"no: new window"| G["/etc/bash.bashrc, then ~/.bashrc"]
```

The most important arrow is the first one: **scripts read none of it.** So a script must never rely on something from your `.bashrc`.

And the strangest one is the second: with `ssh server command`, nobody sits there, but Bash reads `~/.bashrc` all the same. `scp` and `rsync` work in this way, too. Remember it, it explains a riddle further down.

## In depth

### Login shell or not

- A **login shell** starts when you log in: `ssh server`, the text console, `su -`, `bash -l`. It reads the first one that exists of `~/.bash_profile`, `~/.bash_login`, `~/.profile`. On Ubuntu this is `~/.profile`, and it loads `~/.bashrc`.
- Each other terminal reads only `~/.bashrc`.
- On macOS, each new terminal window is a login shell.

| Belongs in `~/.profile` | Belongs in `~/.bashrc` |
| --- | --- |
| `PATH`, `EDITOR`, `LANG`: exported once, inherited by all | Aliases, functions, prompt, completion: not inherited, needed in each shell |

The trap: if you create a file `~/.bash_profile`, `~/.profile` is not read any more. Then it must load `.bashrc` itself.

And the first lines of Ubuntu's `.bashrc` stop at once if nobody sits there:

```bash
head -n 9 /etc/skel/.bashrc | tail -n 5
```

```text
# If not running interactively, don't do anything
case $- in
    *i*) ;;
      *) return;;
esac
```

`$-` contains the options of the running shell as letters, and `i` stands for interactive. If your `.bashrc` **prints** something above these lines, `scp` and `rsync` break, because they do not expect any text.

### Aliases

```bash title="alias.sh"
#!/usr/bin/env bash
shopt -s expand_aliases
alias gs='git status --short'
alias df='df -h'
alias gs
unalias gs
alias gs 2>&1 | sed 's/.*line [0-9]*: //'
```

```bash
./alias.sh
```

```text
alias gs='git status --short'
alias: gs: not found
```

- The text is replaced before the line is run. So `alias df='df -h'` does not run in circles: a word is not replaced twice.
- `\df` or `command df` runs the original.
- An alias works only for lines that are read **after** it. A function is read as a whole when it is defined. So an alias that is defined inside of a function is not known yet in the same function, and neither on the same line. In scripts and functions, use functions, not aliases.
- Be careful with `alias rm='rm -i'`. One gets used to the question, and on the next server there is none.

### History

```bash title="history.bashrc"
HISTSIZE=50000
HISTFILESIZE=100000
HISTCONTROL=ignoreboth:erasedups   # no doubles, nothing that begins with a space
HISTTIMEFORMAT='%F %T  '           # with date
shopt -s histappend                # several terminals do not overwrite each other
```

- `HISTSIZE`: so many lines are kept in the memory of this terminal. `HISTFILESIZE`: so many lines stay in the file `~/.bash_history`.
- `ignoreboth`: the same line twice in a row is stored once, and a line that begins with a space is not stored. `erasedups` also removes older copies of the same line.

And with it the most useful key in the terminal: **Ctrl+R** searches in the history. Type a part of the command, press Ctrl+R again for older ones, Enter to run it. `!!` is the last command, so `sudo !!` repeats it with `sudo`. `Alt+.` inserts the last word of the last command.

### A prompt that warns you

The text in front of the cursor is the variable `PS1`. Bash replaces its codes:

| Code | Shows |
| --- | --- |
| `\u`, `\h` | user, computer |
| `\w`, `\W` | the whole path, only the last part |
| `\t`, `\D{%F}` | time, date in any format |
| `\$` | `#` for root, otherwise `$` |
| `\[ ... \]` | "this has no width": **must** be around colours |

You can test it without a new terminal: `${PS1@P}` shows how a prompt would look.

```bash title="prompt.bashrc"
__prompt() {
  local code=$?                      # first line, otherwise it is lost
  local red='\[\e[41;97m\]' dim='\[\e[2m\]' off='\[\e[0m\]'
  __branch=$(git branch --show-current 2> /dev/null)
  PS1=
  (( code != 0 )) && PS1+="[error $code] "
  case ${HOSTNAME%%.*} in
    *prod*) PS1+="$red \h $off" ;;
    *) PS1+='\h' ;;
  esac
  PS1+=" \W${__branch:+$dim (\$__branch)$off} \\$ "
}
PROMPT_COMMAND=__prompt
```

```bash
source prompt.bashrc
true; __prompt; echo "${PS1@P}"
(exit 3); __prompt; echo "${PS1@P}"
HOSTNAME=web-prod-1; true; __prompt; echo "$PS1"
```

```text
beans bash $ 
[error 3] beans bash $ 
\[\e[41;97m\] \h \[\e[0m\] \W \$
```

- Bash runs `PROMPT_COMMAND` before each prompt. So the text can change each time.
- The last example shows `PS1` itself, so that you see the colour codes. In a terminal, `web-prod-1` would be white on red.
- `\[` and `\]` stand around each colour. Without these marks, Bash counts the colour codes as visible characters, and long lines overwrite themselves. This is the most frequent fault in home-made prompts.
- A `$( )` in the prompt is run at each Enter. In a huge repository or on a network drive, this is noticeable.

`\e[41;97m` is a colour code: `\e[` begins it, 41 is a red background, 97 white letters, `m` the end. `2` means pale, and `0` switches everything off.

- `\\$` in double quotes becomes `\$` in `PS1`, and this is the code from the table.

**Why `\$__branch` with a backslash?** Bash reads `PS1` **once more** each time it shows the prompt, and runs each `$( )` in it. The name of a branch is foreign text: somebody else can create a branch with the name `x$(touch${IFS}HACKED)`. Git allows it. If we put the name itself into `PS1`, the command would run in your terminal, only because you have looked at this branch. With the backslash, only the **name of our variable** stands in `PS1`. The prompt fills in its value, and the value is not read again.

**Keep it, or get rid of it:** if you like the prompt, append it to your settings with `cat prompt.bashrc >> ~/.bashrc`. If not, open a new terminal, and everything is as before.

### Completion: how it works

```scene
title What happens when you press Tab
a person 0,0.8 "You" "cup re + Tab"
b terminal 100,0 "Bash" "readline"
c gear 100,1.6 "_cup" "your function"
step You press Tab after `cup re`. | a>b "Tab" blue | hi a
step Bash looks up who is responsible for `cup`, and puts the words into the array `COMP_WORDS`. | b>c "cup, re" blue | hi b
step The function writes suggestions that fit into the array `COMPREPLY`. | c>b "report, restore" green | hi c
step One suggestion: Bash completes the word. Several: it shows them. | b>a "report restore" green | hi a
```

The help program is `compgen`: it takes a list and a beginning, and prints what fits.

```bash
compgen -W "price report restore backup" -- re
echo "--"
touch march.csv may.csv notes.txt
compgen -f -X '!*.csv' -- ma
```

```text
report
restore
--
may.csv
march.csv
```

(`compgen -f` prints the files in the order in which the directory has them, not in that of the alphabet. So yours may stand the other way round. Before Bash shows them to you, it sorts them.)

| Option | Suggests |
| --- | --- |
| `-W "a b c"` | words from this list |
| `-f`, `-d` | files, directories |
| `-X '!*.csv'` | remove everything that does not match |
| `-c`, `-u`, `-v` | commands, users, variables |

### Write the function

```bash title="cup-completion.bash"
_cup() {
  local cur=${COMP_WORDS[COMP_CWORD]} prev=${COMP_WORDS[COMP_CWORD-1]}
  COMPREPLY=()
  if (( COMP_CWORD == 1 )); then
    mapfile -t COMPREPLY < <(compgen -W "price report restore backup" -- "$cur")
    return
  fi
  case ${COMP_WORDS[1]} in
    report)
      if [[ $prev == --branch ]]; then
        mapfile -t COMPREPLY < <(compgen -W "centre harbour park station" -- "$cur")
      elif [[ $cur == -* ]]; then
        mapfile -t COMPREPLY < <(compgen -W "--branch --json --help" -- "$cur")
      else
        mapfile -t COMPREPLY < <(compgen -f -X '!*.csv' -- "$cur")
      fi ;;
    backup)
      mapfile -t COMPREPLY < <(compgen -d -- "$cur") ;;
  esac
}
complete -o filenames -F _cup cup
```

| Name | Contains |
| --- | --- |
| `COMP_WORDS` | all words of the line, number 0 is the command |
| `COMP_CWORD` | the number of the word in which the cursor stands |
| `COMPREPLY` | your answer |

- `complete -F _cup cup`: for the command `cup`, ask the function `_cup`.
- `-o filenames` treats the answers as file names: spaces get a `\`, and directories get a `/`. The other way is to put the `\` in yourself, as we will do for the drinks. Take one of the two. Both together would protect twice.
- `-o default` (not used here) would fall back to file names if there is no suggestion.

### Test it without pressing a key

The function only reads and writes variables. So a test can play the keyboard:

```bash title="press-tab.sh"
#!/usr/bin/env bash
source ./cup-completion.bash
tab() {                       # tab WORD...: the cursor is at the end of the last word
  COMP_WORDS=("$@") COMP_CWORD=$(( $# - 1 ))
  _cup
  printf '%-28s -> %s\n' "$*" "${COMPREPLY[*]}"
}
tab cup ""
tab cup re
tab cup report --
tab cup report --branch h
tab cup report m
```

```bash
./press-tab.sh
```

```text
cup                          -> price report restore backup
cup re                       -> report restore
cup report --                -> --branch --json --help
cup report --branch h        -> harbour
cup report m                 -> may.csv march.csv
```

The empty word `""` is the case "space, then Tab". Rules for a good function: fast (below 0.1 s), no output, no errors on the screen, and all variables `local`, because it runs **in your shell**, and not in a copy.

### Where completion files live

- System: `/usr/share/bash-completion/completions/cup`
- For you alone: `~/.local/share/bash-completion/completions/cup`

The name of the file is the name of the command. The package `bash-completion` loads it only when you press Tab after `cup` for the first time, so a thousand of them cost nothing at the start.

Many programs print their completion themselves: `kubectl completion bash`, `gh completion -s bash`. You write the output into such a file.

### An installer

A tool for others needs three things: install, update, remove. The program `install` copies, sets the rights and creates directories in one step:

```bash title="install.sh"
#!/usr/bin/env bash
# install.sh [--uninstall]   PREFIX=/usr/local ./install.sh for everyone
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
prefix=${PREFIX:-$HOME/.local}
bin=$prefix/bin/cup
completion=$prefix/share/bash-completion/completions/cup

case ${1:-} in
  '')
    install -D -m 755 "$here/cup.sh" "$bin"
    install -D -m 644 "$here/cup-completion.bash" "$completion"
    echo "installed: $("$bin" --version) in $prefix"
    [[ :$PATH: == *:$prefix/bin:* ]] || echo "note: $prefix/bin is not in your PATH" ;;
  --uninstall)
    rm -f -- "$bin" "$completion"
    echo "removed from $prefix" ;;
  *) echo "usage: install.sh [--uninstall]" >&2; exit 2 ;;
esac
```

```bash title="cup.sh"
#!/usr/bin/env bash
version=1.2.0
case ${1:-} in
  --version) echo "cup $version" ;;
  price) echo "tea 2.80" ;;
  *) echo "usage: cup price|report|backup" >&2; exit 2 ;;
esac
```

```bash
PREFIX=$PWD/test ./install.sh | sed "s#$PWD/##"
find test -type f -printf '%m %P\n'
PREFIX=$PWD/test ./install.sh --uninstall | sed "s#$PWD/##"
find test -type f | wc -l
```

```text
installed: cup 1.2.0 in test
note: test/bin is not in your PATH
644 share/bash-completion/completions/cup
755 bin/cup
removed from test
0
```

- `-D` creates the missing directories, `-m 755` sets the rights.
- In `find ... -printf '%m %P\n'`, `%m` is the rights, and `%P` the path below the directory where the search began.
- **`PREFIX`** is an old agreement: the tree under which everything goes. `~/.local` for you, `/usr/local` for all users of the machine. And a test directory for tests, as here.
- Running it twice does no harm. This is also the way to update.
- `:$PATH:` with colons on both sides finds whole entries only, also the first and the last one.

### A set for the whole team

A Git repository with `bin/`, `completion/` and `install.sh` goes a long way: `git pull && ./install.sh`. Some more agreements:

- `--version` in each tool. The first question in case of trouble is "which version do you have?"
- A list of changes (`CHANGELOG.md`), and numbers with a meaning: 1.2.0 to 2.0.0 means "something no longer works as before".
- For many machines, a package (`.deb`) or a configuration tool such as Ansible is better, because it knows what is installed where.

## Worked example

**Problem:** `cup price` should suggest the drinks from the menu. One of them is called `flat white`.

1. **Try it naively.** `compgen -W "$(cut -d';' -f1 menu.csv)"` splits at spaces, and suggests `flat` and `white`.
2. **So filter it yourself,** line by line, as with every list:

   ```bash title="drinks-completion.bash"
   _drinks() {
     local cur=${COMP_WORDS[COMP_CWORD]} name
     COMPREPLY=()
     [[ -r ${CUP_MENU:=menu.csv} ]] || return 0
     while IFS=';' read -r name _; do
       [[ $name == "${cur//\\/}"* ]] && COMPREPLY+=("${name// /\\ }")
     done < "$CUP_MENU"
   }
   complete -F _drinks price
   ```

3. **Why the `\`?** What is completed ends up on the command line. There, a space must be protected, or two words arrive. And the way back: if you have already typed `flat\ w`, then `cur` contains the `\`, but the menu does not. So `${cur//\\/}` removes it before the comparison.
4. **Test:**

   ```bash
   printf 'flat white;420\nfilter;250\ntea;280\n' > menu.csv
   source ./drinks-completion.bash
   for cur in f 'flat\ w' t x; do
     COMP_WORDS=(price "$cur") COMP_CWORD=1; _drinks
     echo "$cur: ${#COMPREPLY[@]} -> ${COMPREPLY[*]}"
   done
   ```

   ```text
   f: 2 -> flat\ white filter
   flat\ w: 1 -> flat\ white
   t: 1 -> tea
   x: 0 ->
   ```

5. **What did we overlook?** `${CUP_MENU:=menu.csv}` creates a variable in the shell of the user. Better: `local menu=${CUP_MENU:-menu.csv}`. This is the kind of fault that nobody notices for months. The lab checks it.

## Demo lab

Files are in
[`labs/programming/bash/34-own-commands`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/34-own-commands), on your computer `/labs/34-own-commands` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/till-completion.sh`: completion for a command `till` which does not need to exist.

1. First word: `open`, `close`, `sell`, `print`.
2. After `sell`: the drinks from the file `$TILL_MENU` (or `menu.csv`), lines `name;price`. Spaces are protected with `\`, and it also works if the person has already typed `flat\ w`. If the file is missing, no suggestion and no message.
3. After `print`: options `--branch` and `--copies` if the word begins with `-`. After `--branch`: `centre`, `harbour`, `park`, `station`. After `--copies`: nothing. Otherwise: files that end in `.csv`, with spaces protected as well.
4. After `open` and `close`: nothing.
5. The function prints nothing and leaves no new variables behind.
6. Check it: `bash /labs/34-own-commands/check.sh ~/bash/till-completion.sh`. Expected: `10 of 10 correct`. Then load it in your terminal, and try it with the Tab key.

<details>
<summary>Solution</summary>

```bash title="till-completion.sh"
# shellcheck shell=bash
_till() {
  local cur=${COMP_WORDS[COMP_CWORD]} prev=${COMP_WORDS[COMP_CWORD-1]}
  local menu=${TILL_MENU:-menu.csv} plain=${cur//\\/} name _
  COMPREPLY=()

  if (( COMP_CWORD == 1 )); then
    mapfile -t COMPREPLY < <(compgen -W "open close sell print" -- "$cur")
    return 0
  fi

  case ${COMP_WORDS[1]} in
    sell)
      [[ -r $menu ]] || return 0
      while IFS=';' read -r name _; do
        [[ -n $name && $name == "$plain"* ]] && COMPREPLY+=("${name// /\\ }")
      done < "$menu" ;;
    print)
      if [[ $prev == --branch ]]; then
        mapfile -t COMPREPLY < <(compgen -W "centre harbour park station" -- "$cur")
      elif [[ $prev == --copies ]]; then
        :
      elif [[ $cur == -* ]]; then
        mapfile -t COMPREPLY < <(compgen -W "--branch --copies" -- "$cur")
      else
        mapfile -t COMPREPLY < <(compgen -f -X '!*.csv' -- "$plain")
        COMPREPLY=("${COMPREPLY[@]// /\\ }")
      fi ;;
  esac
  return 0
}
complete -F _till till
```

This file has no `#!` line and no `set -euo pipefail`: it is loaded into the terminal of a person. A `set -e` in there would close their terminal at the first error.

</details>

## Exercises

**Recall**

1. Which file is read by each new terminal window on Ubuntu?
2. Why can a script not change the directory of your terminal?
3. What are `\[` and `\]` in `PS1` for?

**Apply**

4. Write a function `up N` that goes up N directories (default 1).
5. Write a function that makes a copy of a file with the date in the name.
6. Complete the command `logs` with the names of the files in `/var/log` that end in `.log`, without path.

**Troubleshoot**

7. `scp` to a server fails with strange text, since you changed your `.bashrc`. Why?
8. Your alias `ll` works in the terminal, but in the script: `ll: command not found`.
9. In a long command line, the text jumps back to the beginning of the same line and overwrites itself.

**Design**

10. Which things do you want to see in the prompt, and which not?
11. A colleague wants to put 40 aliases on all servers. What do you say?
12. How does a user of your tool find out that there is a new version?

<details>
<summary>Solutions</summary>

1. `~/.bashrc` (and before it `/etc/bash.bashrc`).
2. It runs as a child process with its own current directory.
3. They mark characters without a width, so that Bash calculates the length of the line correctly.
4. ```bash title="up.sh"
   up() {
     local n=${1:-1} path=.
     [[ $n =~ ^[1-9][0-9]?$ ]] || { echo "usage: up [NUMBER]" >&2; return 2; }
     while (( n-- > 0 )); do path+=/..; done
     cd -- "$path" || return
   }
   ```

   ```bash
   source up.sh; mkdir -p a/b/c; cd a/b/c; up 2; echo "${PWD##*/}"
   ```

   ```text
   a
   ```
5. `keep() { cp -a --update=none -- "$1" "$1.$(date +%F)"; }`. `-a` keeps the rights and the times, and `--update=none` does not overwrite. (In older scripts, you see `-n` for this. Newer versions print a warning about it.) So the first copy of a day stays, and a second call changes nothing.
6. ```bash title="logs.sh"
   _logs() {
     local f
     COMPREPLY=()
     for f in /var/log/"${COMP_WORDS[COMP_CWORD]}"*.log; do
       [[ -e $f ]] && COMPREPLY+=("${f##*/}")
     done
   }
   complete -F _logs logs
   ```

   ```bash
   source logs.sh; COMP_WORDS=(logs d) COMP_CWORD=1; _logs; echo "${COMPREPLY[@]}"
   ```

   ```text
   dpkg.log
   ```
7. `.bashrc` prints something (an `echo`, a greeting), and `scp` reads this as a part of its conversation. Put it behind the check for `$-`.
8. Aliases are switched off in scripts, and `.bashrc` is not read. Write out the command in the script.
9. Colour codes in `PS1` without `\[` and `\]`.
10. Useful: the kind of server, the directory, the Git branch, a failed code. Not: everything that is slow or that you never look at.
11. Tools yes, as commands in a package. Aliases that change known commands (`rm`, `grep`) no: whoever is used to them makes mistakes on the machine that does not have them.
12. Best through the package manager. Otherwise `--version` and a list of changes. A tool that asks the internet at each start becomes slow and hangs without a network.

</details>

## Break-fix scenario

Time limit: 10 minutes. Lena has built her first `.bashrc`. Since then, Tab does nothing for `cup`, and the prompt always claims that everything is fine.

```bash title="broken.sh"
__lena_prompt() {
  time=$(date +%H:%M)
  code=$?
  PS1="$time [$code] \w \$ "
}
PROMPT_COMMAND=__lena_prompt
_cup() {
  COMREPLY=($(compgen -W "price report backup" $cur))
}
complete -F _cup cup
```

**What Lena reports:** "`false`, and it still says [0]. And my variable `code`, in which I had something, always disappears."

<details>
<summary>Solution</summary>

1. `code=$?` stands after `time=$(date ...)`, so it is the code of `date`. The code must be saved in the first line.
2. `time` and `code` are not `local`, and overwrite the variables of the terminal.
3. `COMREPLY`: a letter is missing. Nothing reports it.
4. `$cur` is never set, and `--` is missing before it.

```bash title="fixed.sh"
__lena_prompt() {
  local code=$? time
  printf -v time '%(%H:%M)T' -1
  PS1="$time [$code] \w \$ "
}
PROMPT_COMMAND=__lena_prompt
_cup() {
  local cur=${COMP_WORDS[COMP_CWORD]}
  mapfile -t COMPREPLY < <(compgen -W "price report backup" -- "$cur")
}
complete -F _cup cup
```

```bash
source ./fixed.sh
code=mine
(exit 7); __lena_prompt; echo "${PS1#* }"; echo "$code"
COMP_WORDS=(cup p) COMP_CWORD=1; _cup; echo "${COMPREPLY[@]}"
```

```text
[7] \w $ 
mine
price
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which file do you change for a new alias?
+ `~/.bashrc`
- `/etc/passwd`
- `~/.profile`
! Aliases are not inherited, so they belong into the file that each shell reads.

? A script needs the variable `REGION`, which you have set in `.bashrc` without `export`. What happens?
- It reads `.bashrc` first
+ It does not see it
- It asks you
! Scripts do not read this file, and only exported variables are handed over.

? `mkcd` creates a directory and goes into it. What must it be?
- A script
- An alias
+ A function
! Only a function (or `source`) runs in your own shell.

? Type the variable that Bash runs as a command before each prompt.
= PROMPT_COMMAND
= $PROMPT_COMMAND
! Its function must save `$?` in the first line.

? Into which array does a completion function write its suggestions?
- `COMP_WORDS`
+ `COMPREPLY`
- `RESULT`
! `COMP_WORDS` are the words so far.

? Type the command that connects a completion function with a command.
= complete
= complete -F
= complete -F _cup cup
! `complete -F _cup cup`.

? How do you run the original instead of an alias?
+ `\df`
- `df!`
- `"df" --original`
! Or `command df`.

? What belongs around colour codes in `PS1`?
- Quotes
+ `\[` and `\]`
- Nothing
! Otherwise, long lines overwrite themselves.

? What does `PREFIX=/usr/local ./install.sh` do?
- It installs only the prefix
+ It installs under `/usr/local`, for all users
- It needs the file `/usr/local`
! An old agreement of many installers.

? What does not belong into a completion file?
- `local`
- Comments
+ `set -e`
! It would be valid for the terminal of the user, and close it at the first error.
```

## Common mistakes

- **Changing `PATH` in `.bashrc` by adding to it.** Each shell inside of a shell adds it once more. Put it into `.profile`, or check before whether it is in there.
- **Suggestions from the internet.** A completion that needs a second is worse than none. Save the list in a file and renew it now and then.
- **Relying on your own environment:** "it works for me" often means "I have an alias".
- **`eval "$(tool init bash)"` from ten tools** in `.bashrc`: each new terminal waits for all of them.

## In production

- **Red for production** is a small habit with a large effect. Some also set `TMOUT=900` there: the terminal closes after 15 minutes without input.
- **Bastion hosts** and containers often have a bare shell without your files. So you must still be able to work without comfort.
- **`/etc/profile.d/*.sh`** is the place for settings of all users, one file per topic, brought by a package.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: command line tools](/programming/python/22-command-line-tools/) | Installed with `uv tool` or `pipx`, each in its own environment. Libraries create the completion |
| [Go: command line tools](/programming/go/27-command-line-tools/) | One file without dependencies, so "installing" is copying. Libraries create the completion here, too |

## Oral questions

1. *What is the difference between `.profile` and `.bashrc`?* Strong answer: login, each terminal, what is inherited, scripts read neither. ([Login shell or not](#login-shell-or-not))
2. *Alias, function, script: when what?* ([Alias, function, or script?](#alias-function-or-script))
3. *How does completion work?* Strong answer: `complete -F`, `COMP_WORDS`, `COMPREPLY`, runs in the shell of the user. ([Completion](#completion-how-it-works))
4. *What must a prompt function pay attention to?* Strong answer: `$?` first, `local`, `\[ \]`, fast. ([A prompt that warns you](#a-prompt-that-warns-you))
5. *How do you distribute a tool to your team?* Strong answer: repository or package, installer with prefix, repeatable, version, removing. ([An installer](#an-installer))

## Cheat sheet

| Task | How |
| --- | --- |
| Load again | `source ~/.bashrc` |
| Search the history | Ctrl+R |
| Alias, and without it | `alias ll='ls -lh'`, `\ls` |
| Show a prompt | `echo "${PS1@P}"` |
| Before each prompt | `PROMPT_COMMAND=function` |
| Suggest from a list | `compgen -W "a b" -- "$cur"` |
| Connect | `complete -F _cup cup` |
| Show, remove | `complete -p cup`, `complete -r cup` |
| Own completion file | `~/.local/share/bash-completion/completions/NAME` |
| Copy with rights | `install -D -m 755 src dest` |
| Is it in the PATH? | `[[ :$PATH: == *:$dir:* ]]` |

## Primary sources

- [Bash manual: Startup Files](https://www.gnu.org/software/bash/manual/bash.html#Bash-Startup-Files)
- [Bash manual: Programmable Completion](https://www.gnu.org/software/bash/manual/bash.html#Programmable-Completion)
- [Bash manual: Controlling the Prompt](https://www.gnu.org/software/bash/manual/bash.html#Controlling-the-Prompt)

```next
One computer obeys you perfectly now. The Blue Cup has forty.
"Which of them still have the old version?" asks Mira. Lena opens the first terminal, and logs in. Then the second one. At the sixth, Omar takes the keyboard away from her.
/programming/bash/35-many-servers/ | Many servers
```
