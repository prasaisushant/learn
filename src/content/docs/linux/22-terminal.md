---
title: Terminal, editors and jobs
description: Work fast and safely in a terminal, edit files with nano and vim, control running jobs, and keep work alive with tmux.
sidebar:
  label: Terminal, editors and jobs
  order: 1.2
---

*Tested on Ubuntu 26.04.1 LTS with Bash 5.3, vim 9.1, nano 8.7 and tmux.*

```story
Beans needs an update. You sit at home on the sofa.
You are connected over SSH: the shell of the distant server, in a window on your own laptop. It says: "about 40 minutes". At minute 25, the cat steps on the router.
The next morning, Mira calls. "The cash desk says something about a **half-finished database**." The update script died in the middle, exactly when your connection ended.
But why does a program on a server in the café care about a cat in your living room?
```

```guess
? Your connection breaks while a long command is running on the server. What happens to the command?
- It goes on. The server does not need you
- It waits until you come back
+ Normally, it is ended
! It belongs to your terminal. When the terminal disappears, the programs in it get the signal "hang up". One word before the start would have saved you: `tmux`.
```

## The basics first

Your window, your shell and your programs hang together like a chain. If you know the chain, you know what breaks when one link breaks:

```scene
title Without tmux, everything hangs on your connection
l laptop 0,0.6 "Your laptop" "at home"
t terminal 50,0.6 "Terminal" "on beans"
u gear 100,0.6 "Update" "40 minutes"
l -- t
t -- u
step You start the update. It belongs to the terminal of your connection. | l>t>u "start" blue | hi u
step The cat steps on the router. The connection is gone. | | hi l
step The terminal disappears, and the programs in it get the signal SIGHUP: "the line was hung up". | t>u "SIGHUP" red | hi t
step The update ends in the middle of its work. | | hi u
```

`tmux` puts a second terminal in between, one that lives **on the server**:

```scene
title With tmux, only the outer link breaks
l laptop 0,0.6 "Your laptop" "at home"
t terminal 34,0.6 "Terminal" "may break"
m shield 68,0.6 "tmux" "stays alive"
u gear 100,0.6 "Update" "goes on"
l -- t
t -x m
m -- u
```

You need only three things for it:

| You want | You type |
| --- | --- |
| Begin a session | `tmux` |
| Leave, and let everything run | Ctrl+B, then `d` |
| Come back | `tmux attach` |

And three keys that make you faster from today on:

```cards
bolt | Tab | Completes names. If nothing comes, you have a typing mistake
clock | Ctrl+R | Searches in the commands that you typed before
no | Ctrl+C | Stops what is running now
```

:::tip[First visit?]
If you can do these things and [open and leave an editor](#edit-a-file-with-nano), you know enough to go on to [find, grep and text tools](/linux/19-text-tools/). The rest makes you fast.
:::

## Why this matters

You start a database update over SSH. It needs 40 minutes. After 25 minutes your train enters a tunnel,
the connection breaks, and the update dies in the middle. With one extra command before the start, it
would have continued without you. This page teaches that command, and the habits that make the difference
between fighting with a terminal and using it.

## Objectives

After this page you can:

- move and correct on the command line without the arrow keys
- find an old command again in seconds
- change a file with nano, and with vim when nothing else is installed
- stop, continue and move jobs between foreground and background
- keep work running after the connection breaks
- repair a terminal that looks frozen or shows nonsense

## Prerequisites

- [The shell](/linux/01-shell/), the part [Getting around](/linux/01-shell/#getting-around)

## Mental model

Three different things are involved when you type:

```mermaid
flowchart LR
  T["Terminal program<br/>the window on your laptop"] --> S["SSH connection"]
  S --> D["Terminal device on the server<br/>/dev/pts/0"]
  D --> B["Shell"]
  B --> F["Foreground job<br/>gets your keys"]
  B --> G["Background jobs<br/>run without keys"]
```

Only **one** job is in the foreground and receives your keys. When the connection ends, the terminal
device disappears. The programs that belong to it get the signal SIGHUP ("hang up") and normally end.
`tmux` puts itself in between, so that your programs belong to `tmux` and not to the connection.

## In depth

### The terminal in plain words

Three words are often mixed up:

- The **terminal** is the window. It shows letters and sends your keys. It understands no commands.
- The **shell** (Bash) is the program that reads your line and starts programs.
- The **command** is the program that you started.

It is like a phone call: the phone (terminal), the person at the other end (shell), and the colleague whom this person calls for you (command). If the phone breaks, the person notices that nobody is there and hangs up. That is what happens to your programs when the SSH connection is lost. `tmux` is an answering service that stays on the line for you.

Why are the devices called `/dev/pts/0`? `pts` means pseudo terminal: a terminal without hardware. `tty` prints the name of yours, and `w` shows who uses which one.

```fact
"tty" stands for "teletypewriter": a real typing machine with paper.
It was connected by a telephone line. That is why the signal for a lost connection is still called "hang up" today.
```

**Write on the terminal of somebody else?** Each terminal window is a file, for example `/dev/pts/3`. `echo hello > /dev/pts/3` only makes the text **appear** there. Nothing is run. The file belongs to the user who is logged in there, with the group `tty` and usually mode 620. So other normal users may not write to it.

**A door that always leads to you: `/dev/tty`.** This name means "the terminal of this process". `ssh` and `sudo` open it directly when they ask for a password. That is why the question appears even when you redirect the output into a file, and why `echo secret | ssh ...` does not work.

### Type less

These keys work in Bash, in Python, in `mysql`, and in many other programs:

| Key | Does |
| --- | --- |
| Tab | Completes a name. Press it twice to see all possibilities |
| Ctrl+A, Ctrl+E | Go to the start or the end of the line |
| Alt+B, Alt+F | One word back or forward |
| Ctrl+W | Delete the word before the cursor |
| Ctrl+U, Ctrl+K | Delete everything before or after the cursor |
| Ctrl+Y | Put the deleted text back |
| Ctrl+L | Clear the screen |
| Ctrl+D | End of input. On an empty line, it closes the shell |
| Ctrl+X, then Ctrl+E | Open the line in your editor. Good for long commands |

**A useful habit:** you typed a long, dangerous command and are not sure. Press Ctrl+A, type `#`, and
press Enter. The line is now a comment. Nothing happens, but it is in your history.

**Tab knows even more.** The package `bash-completion` teaches Tab the parts, options and names that belong to a command. Then `systemctl restart ng` and Tab completes the name of the service. Without the package, Tab completes only commands, files and variables.

After Ctrl+X Ctrl+E (edit the line in an editor), Bash runs the text **at once** when you save and leave. To cancel, delete all the text before you leave. Bash looks at the variable `VISUAL` first, and then at `EDITOR`.

### Find an old command

1. Press **Ctrl+R**.
2. Type a part of the command, for example `tar`.
3. Press Ctrl+R again for older matches.
4. Enter runs it. The right arrow key lets you change it first.

| You type | Meaning |
| --- | --- |
| `history 20` | The last 20 commands |
| `!!` | The last command again. Often as `sudo !!` |
| `!$` | The last word of the last command |
| Alt+. | The same, but you see it before you press Enter |

The shell writes the history to `~/.bash_history` when it closes. So **never type a password in a
command**. It stays in that file. With `HISTCONTROL=ignoreboth`, the default on Ubuntu, a command with a
space in front is not saved.

**The exclamation mark.** In your terminal, `!` calls old commands: `!now` runs the last command that began with `now`. This even works inside double quotes, and then it surprises you:

```console
$ echo "Hello!now"
bash: !now: event not found
```

Use single quotes: `echo 'Hello!now'`. Scripts do not have this problem.

**Two terminals, one history.** Bash writes the history to `~/.bash_history` when a shell **closes**. Normally it replaces the file, so the last terminal wins. `shopt -s histappend` adds to the end instead (Ubuntu has it in `~/.bashrc`). If you want every command saved at once, add `PROMPT_COMMAND='history -a'`.

**You typed a password.** Remove this one line:

1. `history` shows the number of the line.
2. `history -d 512` deletes line 512 from memory.
3. `history -w` writes the list to the file.
4. Change the password anyway. Somebody may have seen it already.

**More about the history:**

| You write | What happens |
| --- | --- |
| `HISTSIZE=10000` | So many commands are kept in memory |
| `HISTFILESIZE=20000` | So many lines are kept in the file `~/.bash_history`. Raise both |
| `HISTCONTROL=ignoreboth` | Two rules together: a line that begins with a space is not saved (`ignorespace`), and a command that you repeat directly is saved only once (`ignoredups`) |
| `!523` | Runs line 523 again **at once**, without a question. `!523:p` only shows it. Do this first |
| `^old^new` | Runs the last command again, with the first `old` replaced by `new` |

### Make the shell yours

`~/.bashrc` runs each time an interactive shell starts. Put shortcuts and settings there:

```bash
alias ll='ls -alF'
export EDITOR=vim
export HISTSIZE=10000 HISTTIMEFORMAT='%F %T '
```

| Line | Means |
| --- | --- |
| `alias ll=...` | `ll` is now a short name for the long command. `-F` adds a sign to each name: `/` for a directory, `*` for a program, `@` for a link |
| `export EDITOR=vim` | Other programs open vim when they need an editor. `export` passes the variable on to the programs that you start ([The shell](/linux/01-shell/#environment-variables-export)) |
| `HISTSIZE`, `HISTTIMEFORMAT` | Remember 10000 commands, and show the date (`%F`) and time (`%T`) of each |

Load it again with `source ~/.bashrc`. A mistake in this file affects every new shell, so keep the old
one open until a new one works.

| File | Read by |
| --- | --- |
| `/etc/profile`, `~/.profile` | A login shell, for example over SSH |
| `~/.bashrc` | Every other interactive shell. On Ubuntu, `~/.profile` loads it too |
| Neither | Scripts and cron. That is why an alias does not work there |

**More about aliases.** `alias` alone lists all of them. `unalias ll` removes one for this shell. And if an alias is in your way, there are three ways to run the original:

```bash
\rm file
command rm file
/usr/bin/rm file
```

**The prompt is a variable, too.** It is called `PS1`. `\u` is the user, `\h` the host, `\w` the directory, and `\$` becomes `$` or `#`. Many teams colour the prompt of important servers red in `~/.bashrc`, so that nobody mixes up two windows:

```bash
PS1='\[\e[31m\]\u@\h\[\e[0m\]:\w\$ '
```

`\e[31m` switches to red and `\e[0m` back. The brackets `\[ \]` tell Bash that these signs take no space on the line.

**Which file is read at login?** A login Bash reads `/etc/profile`. Then it reads only the **first** of these files that exists:

1. `~/.bash_profile`
2. `~/.bash_login`
3. `~/.profile`

So if you create a new `~/.bash_profile` on Ubuntu, `~/.profile` is no longer read, and with it your `~/.bashrc` is lost at login. On Red Hat, `~/.bash_profile` is the normal file.

**A new program is "not found" until tomorrow.** `~/.profile` of Ubuntu adds `~/bin` and `~/.local/bin` to `PATH`, but only if the directory exists **when you log in**. If `pip` or `pipx` creates it now, your `PATH` does not know it yet. Log in again, or type `source ~/.profile`.

**A shell without your settings.** Is the fault in your own configuration? `bash --noprofile --norc` starts a Bash that reads none of your files. `env -i bash --noprofile --norc` also gives it an empty environment.

**Log out by itself.** `TMOUT=900` ends a Bash in which nothing was typed for 900 seconds. For all users, write this into a file in `/etc/profile.d/`, for example `timeout.sh`:

```bash
readonly TMOUT=900
export TMOUT
```

`readonly` stops users from changing it in this shell. Why do this? Somebody goes to lunch and leaves a root shell open. Everybody who passes by can sit down and use it.

**The opposite of a start file.** When a login shell ends, Bash reads `~/.bash_logout`. For example, it can clear the screen. Ubuntu puts such a file into each new home directory.

**Change the language and the signs.** `localectl` shows the settings, and `sudo localectl set-locale LANG=en_US.UTF-8` changes them for everybody, from the next login.

#### Where to set an environment variable

| For whom | Where | Form |
| --- | --- | --- |
| One command | In front of it | `LANG=C ls` |
| Your interactive shells | `~/.bashrc` | `export NAME=value` |
| All users, at login | A file `/etc/profile.d/NAME.sh`. `/etc/profile` runs all of them | `export NAME=value` |
| All users, for each login session, also without a shell | `/etc/environment`. PAM, the login system, reads it | `NAME="value"`, without `export` and without `$` |
| A systemd service | `Environment=` or `EnvironmentFile=` [in its unit](/linux/07-systemd/) | |

The last line is important: **a service sees none of the others.** It does not start from a login, so a variable in `~/.bashrc` or `/etc/environment` never reaches it. "It works in my shell, but not as a service" is often exactly this. After a change in these files, log in again.

**`ssh HOST COMMAND` finds less.** `ssh web1 deploy` starts a shell that is no login shell and has no human in front of it. It does not read `~/.profile`. So a program in `~/bin` is "not found", although it works when you log in. Four ways out:

- the full path: `ssh web1 /home/mia/bin/deploy`
- a link in `/usr/local/bin`
- a login shell: `ssh web1 'bash -lc "deploy"'`
- the variable in `/etc/environment`

**Never print something in `~/.bashrc`.** Bash reads this file also for `scp`, `sftp` and `rsync`. A friendly `echo "Hello"` then lands in the middle of their data, and they stop with `Received message too long` or `is your shell clean?`. The file of Ubuntu begins with a line that ends early if no human is there. Put your text below it:

```bash
case $- in *i*) ;; *) return;; esac
```

`$-` holds the options of the shell, and `i` means *interactive*.

#### Language: `LANG` and `LC_ALL`

These variables decide the language of messages, the form of dates and numbers, and the **order of letters**:

- `LANG` is the general setting, such as `en_US.UTF-8`.
- `LC_TIME`, `LC_COLLATE` (order) and others change one part.
- `LC_ALL` wins over all of them. Set it only for one command, to test or in a script.

The order is a real trap. The same four lines, sorted twice:

```console
$ printf 'b\nA\na\nB\n' | LC_ALL=C sort | tr '\n' ' '
A B a b
$ printf 'b\nA\na\nB\n' | LC_ALL=en_US.UTF-8 sort | tr '\n' ' '
a A b B
```

`C` is the plain language of the machine: it compares the numbers of the characters, and all capital letters come first. A real language sorts as a person does. So a script can give another result on another server. `LC_ALL=C sort` is the same everywhere and also faster. `locale` shows your settings, and `locale -a` the installed languages.

**Read the name of a language setting.** `de_AT.UTF-8` has three parts: the language (`de`, German), the country (`AT`, Austria) and the encoding.

**It must exist first.** `locale -a` lists those that are there. On Ubuntu, `sudo locale-gen de_DE.UTF-8` makes a new one, and `sudo localectl set-locale LANG=de_DE.UTF-8` sets it for the system. On Red Hat, install it with `sudo dnf install glibc-langpack-de`.

**`setlocale: LC_ALL: cannot change locale`.** You see this often after an SSH login. Your own computer has sent its language, and the server does not have it. Make it there, or use one that every system has: `C.UTF-8`.

**The keyboard.** Over SSH, the keyboard setting of **your** computer counts. Only at the console of the server, its own setting counts: `sudo dpkg-reconfigure keyboard-configuration` on Ubuntu, and `sudo localectl set-keymap de` on Red Hat. (On Ubuntu 26.04, `localectl` answers `Failed to set keymap: Access denied`, also to root.)

### Edit a file with nano

`nano FILE` is the easiest editor. The keys are at the bottom of the screen, and `^` means Ctrl:

| Key | Does |
| --- | --- |
| Ctrl+O, Enter | Save |
| Ctrl+X | Close |
| Ctrl+W | Search |
| Ctrl+K, Ctrl+U | Cut the line, paste it |
| Alt+U | Undo |

**Go to a line.** An error message says "line 87"? `nano +87 file` opens the file there. `nano -l` or Alt+N shows line numbers, and Ctrl+_ jumps to a line. In vim it is `vim +87 file` and `:set number`.

**After a crash.** If nano is killed or loses its terminal, it saves your unsaved text as `file.save`. Compare it with `diff file file.save`, take what you need, and delete it.

**Leave without saving.** Ctrl+X asks `Save modified buffer?` if you have changed something. `Y` saves, `N` throws your changes away, and Ctrl+C brings you back to the text. After `Y`, nano shows the file name. Enter accepts it. If you type another name, a new file is written, and the old one stays as it was.

**Search and replace.** Press Ctrl+\\ (or Alt+R). Type the old word, Enter, the new word, Enter. Then `Y` replaces one, and `A` replaces all.

### Edit a file with vim

```guess
? Which question about an editor have millions of people looked up on the website Stack Overflow?
- How to print a file from Vim
+ How to get out of Vim
- How to change the colours of Vim
! Press Esc, type `:q!`, press Enter. Now you know what millions of people had to look up. Read on, and you will also know **why** they were trapped.
```

On many servers and in rescue systems, `vi` is the only editor. You need the basics, even if you prefer
another one.

vim has **modes**. This is the part that confuses everybody at first: in the normal mode, keys are
commands and not text.

```mermaid
stateDiagram-v2
  Normal --> Insert: i, a or o
  Insert --> Normal: Esc
  Normal --> CommandLine: colon
  CommandLine --> Normal: Enter or Esc
```

```boxes
title The same key, two meanings. It depends on the mode
row Normal mode
seg d d | deletes a line | red
seg i | go to insert mode | green
seg :wq | save and close | blue
row Insert mode
seg d d | writes the letters dd | gray
seg i | writes an i | gray
seg Esc | back to normal mode | green
```

**The five steps that are always enough:**

1. `vim app.conf` opens the file in normal mode.
2. Move to the right place with the arrow keys and press `i`. Now you can type.
3. Press **Esc** to go back to normal mode.
4. Type `:wq` and press Enter to save and close.
5. If something went wrong, press Esc and type `:q!`. This closes without saving.

When you know these, learn some more:

| In normal mode | Does |
| --- | --- |
| `gg`, `G`, `42G` | First line, last line, line 42 |
| `0`, `$` | Start and end of the line |
| `w`, `b` | Next word, previous word |
| `x`, `dd` | Delete a character, a line |
| `yy`, `p` | Copy a line, paste it below |
| `5dd` | A number in front repeats the command: delete 5 lines |
| `u`, Ctrl+R | Undo, redo |
| `/text`, `n` | Search, next match |
| `o` | New line below, and start typing |
| `cw` | Change this word |

**Replace in the whole file.** The form is the same as in `sed`:

```text
:%s/port 80/port 8080/g
```

`%` means every line, and `g` every match in a line. Add `c` at the end, and vim asks before each change.

**Two messages that you will see:**

- **"Found a swap file"**: somebody has this file open, or vim crashed while it was open. Check with `ps aux | grep vim`: `ps aux` lists all processes, and `grep` keeps the lines with `vim`. If nobody edits it, choose `R` to recover the text, save it, and delete the `.swp` file.
- **"readonly option is set"**: you opened a file of root without `sudo`. Next time, use `sudoedit FILE`. If you have changed nothing yet, close it with `:q!`.

**You have already worked for half an hour, and `:w` says "readonly"?** Do not close it. You can save your work in two ways:

- `:w /tmp/my-version` writes it into another file. Then leave with `:q!`, compare with `diff`, and copy it with `sudo cp /tmp/my-version /etc/fstab`. This is the calm way.
- `:w !sudo tee % >/dev/null` writes it directly to the right place.

How does the second one work? `:w !COMMAND` does not write to a file. It gives the text to a command, like a pipe. The command is `sudo tee %`, and vim puts the name of the file in the place of `%`. `tee` runs as root and writes the file, and `>/dev/null` hides its second copy. vim then says that the file has changed on the disk. Press `L` to load it.

`sudoedit` is safer than `sudo vim`. It copies the file, opens your editor **without** root rights, and
copies the result back. A shell that you start from the editor is then not a root shell.

**Three more helpers:**

| Command | Effect |
| --- | --- |
| `:e!` | Throw away all changes since the last save, load the file again, and **stay** in vim |
| `:set paste` | Before you paste text: switch off the automatic indentation. Otherwise each line moves further to the right. Afterwards `:set nopaste` |
| `:set expandtab shiftwidth=2 tabstop=2` | Good for YAML: two spaces instead of a tab. Write it into `~/.vimrc` without the colon to keep it |

**The message about a swap file (E325).** While you edit, vim keeps a file `.name.swp`. If it finds an old one, it shows user, machine, date and process ID. Read these lines before you press a key:

- `(STILL RUNNING)` stands behind the process ID: somebody has the file open right now, perhaps you in another window. Quit, or open it read-only.
- It does not: vim crashed earlier. Choose *Recover*, compare the text, save it, and delete the `.swp` file.

**Six ways to begin typing:**

| Key | You type |
| --- | --- |
| `i`, `a` | Before the cursor, after the cursor |
| `I`, `A` | At the beginning of the line, at its end |
| `o`, `O` | In a new line below, in a new line above |

**Work on many lines at once.** A range of lines stands in front of the command:

| Command | Effect |
| --- | --- |
| `:10,25d` | Delete lines 10 to 25 |
| `:10,25s/a/b/` | Replace only in these lines, the first match in each |
| `:g/DEBUG/d` | Delete all lines that contain `DEBUG` |
| `:v/ERROR/d` | Delete all lines that do **not** contain `ERROR` |
| `:1,50!sort` | Send lines 1 to 50 through the program `sort` |

**Only look.** `view FILE` (or `vim -R FILE`) opens a file read-only.

**Compare two files.** `vimdiff A B` shows them side by side. `]c` jumps to the next difference and `[c` back to the previous one. `do` takes the text from the other side, and `dp` puts yours there. `:qa` closes both.

**You landed in emacs?** This is another big editor. Ctrl+X Ctrl+S saves, and Ctrl+X Ctrl+C leaves. `export EDITOR=nano` decides which editor other programs open.

**A second helping of vim:**

| Keys | What they do |
| --- | --- |
| `dw`, `cw` | Delete a word. `cw` also starts the insert mode, so that you can write the new word |
| `.` | Repeat the last change. For example: `/web1`, then `cw`, `web7`, Esc. Then `n` for the next place and `.` to do it again |
| `/error\c` | Search without looking at large and small letters. `:set ignorecase` does it for all searches |
| `:noh` | Take away the colours of the last search |
| `:r FILE`, `:r !date` | Insert a file, or the output of a command, below the cursor |
| `qa` ... `q`, then `@a` | Record what you type under the letter `a`, and play it. `50@a` plays it 50 times. Let the recording end on the next line |
| `:.,$s/^/# /` | From this line (`.`) to the last (`$`): put `# ` in front |

**A danger in web directories.** Editors leave copies beside the file: `.config.php.swp` (vim) or `config.php~`. Their names do not end with `.php`. So the web server does not run them, but sends them as text, with the passwords in them. Do not edit there, and keep secrets outside of the web directory.

### Jobs: foreground and background

Only one program can have your keyboard, just as only one guest can stand at the counter. The others may sit at the tables and go on eating:

```scene
title A job moves between the counter and the tables
k tablet 0,0.65 "Keyboard"
f run 45,0.65 "Foreground" "gets your keys"
s sleep 100,0 "Stopped" "does nothing"
b gear 100,1.3 "Background" "works without keys"
k -- f
step A program runs in the foreground. Your prompt is gone, because the program has your keys. | k>f "keys" blue | hi f
step **Ctrl+Z**: the program freezes, and the prompt is back. | f>s "Ctrl+Z" orange | hi s
step **bg**: it goes on, but at a table in the back. | s>b "bg" green | hi b
step **fg**: back to the counter. | b>f "fg" green | hi f
step If you forget the step `bg`, the program stays frozen. A website would answer nothing, and nobody would see an error. | | hi s
```

A job is a command that you started from this shell.

```console
$ sleep 300 &
[1] 1901
$ sleep 301 &
[2] 1902
$ jobs -l
[1]-  1901 Running                    sleep 300 &
[2]+  1902 Running                    sleep 301 &
```

`&` at the end starts a job in the background. The numbers in brackets are job numbers, and the long ones
are process IDs.

You started something without `&`, and it takes too long:

1. Press **Ctrl+Z**. The job stops, and you get the prompt back. It is **paused**, not ended.
2. `bg` lets it continue in the background.
3. `fg` brings it back to the foreground.

Here we fetch job 1 to the foreground, stop it with Ctrl+Z (you see `^Z`), and let it go on in the background:

```console
$ fg %1
sleep 300
^Z
[1]+  Stopped                    sleep 300
$ jobs
[1]+  Stopped                    sleep 300
[2]-  Running                    sleep 301 &
$ bg %1
[1]+ sleep 300 &
$ jobs
[1]-  Running                    sleep 300 &
[2]+  Running                    sleep 301 &
$ kill %1 %2
```

`%1` means job number 1. `+` is the current job, which `fg` and `bg` take when you give no number.

| Key | Signal | Effect |
| --- | --- | --- |
| Ctrl+C | SIGINT | Asks the job to end |
| Ctrl+Z | SIGTSTP | Pauses the job |
| Ctrl+\\ | SIGQUIT | Ends it harder, when Ctrl+C does not help |

**A forgotten Ctrl+Z is a common fault.** A paused program keeps its port, its locks and its memory, but
it does not answer. `ps` shows it in state `T`.

`jobs` shows only the jobs of this terminal. To look for a program that somebody started in **another** one, search all
processes:

```console
$ pgrep -af http.server
1821 python3 -m http.server 8099
$ ps -o pid,stat,cmd -C python3
    PID STAT CMD
   1821 S    python3 -m http.server 8099
```

`pgrep` searches processes. `-f` looks in the whole command, not only in the name, and `-a` prints the whole command after the number. `ps -C python3` selects by the name of the program, and `-o` says which columns you want.

`STAT` is the state. For now, only the first letter counts: `T` means paused, `S` means waiting, and `R` means running. Letters after it, as in `Ss+`, are details that [Processes](/linux/05-processes/) explains.

**`There are stopped jobs.`** You typed `exit`, but a job is waiting after Ctrl+Z. The shell warns you once. If you type `exit` a second time, it leaves, and the stopped jobs are ended. So look at `jobs` first.

**Commands over SSH are read twice.** `ssh HOST COMMAND` glues all words together to one text, and the shell **on the server** reads it again. Your own quotes are gone by then. So put the whole command into quotes: `ssh web1 "sudo sh -c 'echo 1 > /root/flag'"`.

### Keep work alive without the connection

**The best way: `tmux`.** It is a terminal that lives on the server.

1. `tmux new -s update` creates a session with the name `update`.
2. Start your long command in it.
3. Press **Ctrl+B**, let go, and press **d** (small, without Shift). You leave the session. It continues.
4. Later, from any computer: `tmux ls` lists the sessions, and `tmux attach -t update` brings you back.

If the connection breaks, step 3 happens by itself.

| After Ctrl+B | Does |
| --- | --- |
| `d` | Leave, and let it run |
| `c`, `n`, `p` | New window, next, previous |
| `%`, `"` | Split left and right, or top and bottom |
| An arrow key | Go to the next part |
| `[` | Scroll back. `q` ends it |
| `z` | Make one part full size, and back |

Two people can attach to the same session and see the same screen. This is good for working on a fault
together.

**You forgot tmux, and the job already runs?** Press Ctrl+Z, then:

```bash
bg
disown -h %1
```

`disown -h` tells the shell not to send SIGHUP to this job when it ends. You cannot get its screen back,
so its output is lost unless you sent it to a file.

**`nohup command > out.log 2>&1 &`** does the same from the start. For something that must always run, use a
[systemd service](/linux/07-systemd/). It also restarts after a crash or a reboot.

**Where does the output of `nohup` go?** If you do not redirect it, `nohup` writes it to `nohup.out` in the current directory. If you may not write there, the file is in your home directory.

**A trap of `disown`.** The job stays alive, but its terminal is gone. When it next prints something, it gets an error, and many programs then end. So redirect output **and** errors when you start it.

**The three words of tmux:**

- A **session** is a group of windows. You can leave it and come back.
- A **window** fills the whole screen, like a tab in the browser.
- A **pane** is a part of a window with its own shell.

| You want | Do this |
| --- | --- |
| Come back, or create it if it is not there | `tmux new -A -s work` |
| Close the current pane | Ctrl+B, then `x`, then `y`. The programs in it end |
| Scroll back | Ctrl+B, then `[`. Move with the arrows and PageUp, search upwards with Ctrl+R, leave with `q` |
| Reach the inner tmux, if one runs inside another | Ctrl+B **twice**, then the key |

For the last case, it is easier to give one of them another key: `set -g prefix C-a` in `~/.tmux.conf`.

**Record everything.** `script today.log` writes down all that appears on the terminal, until you type `exit`. `script -a` adds to an old file.

**More for tmux:**

| You want | Do this |
| --- | --- |
| End a session with all its programs | `tmux kill-session -t work` |
| Only watch, without typing by mistake | `tmux attach -r -t work` |
| Use the mouse | `set -g mouse on` in `~/.tmux.conf` |
| Keep more lines to scroll back | `set -g history-limit 50000` in the same file. It counts for new panes |
| Load this file without a restart | `tmux source-file ~/.tmux.conf` |

**`screen`, the older brother of tmux.** You find it on old servers. The keys begin with Ctrl+A:

| Command | Effect |
| --- | --- |
| `screen -S work` | A new session with the name `work` |
| Ctrl+A, then `d` | Leave it. It goes on |
| `screen -ls` | Which sessions are there? |
| `screen -r work` | Come back |

On Red Hat, it is only in EPEL. There, take `tmux`.

**More about tmux:**

- Each user has their own tmux. `sudo tmux ls` asks the one of root and says `error connecting to /tmp/tmux-0/default` or `no server running`, although yours is well. So call it without `sudo`.
- The window is suddenly small, with dots around it? A second, smaller terminal shows the same session. `tmux attach -d -t NAME` throws the others out.
- `tmux capture-pane -p -S - > out.txt` writes everything that has scrolled by into a file. By default, tmux remembers 2000 lines (`history-limit`). `tmux pipe-pane -o 'cat >> log.txt'` writes down everything from now on.
- Ctrl+B, then `:setw synchronize-panes on` sends your keys to **all** parts of the window. This is good for five servers at the same time. But a mistake also hits all five, so switch it off directly afterwards (`off`).

**The session ends, although you use tmux?** Then `KillUserProcesses=yes` is set in `/etc/systemd/logind.conf`: at the logout, all your programs are ended. The default on Ubuntu is `no`. If it must stay on, `sudo loginctl enable-linger USER` and `systemd-run --user --scope tmux` help.

### When the terminal behaves strangely

| What you see | Cause | Solution |
| --- | --- | --- |
| Nothing reacts, as if frozen | You pressed Ctrl+S, which pauses the output | Ctrl+Q |
| Strange characters, no line breaks | A program or a binary file changed the terminal | Type `reset` and press Enter, even if you cannot see it |
| Your typing is invisible | A program ended while it was reading a password | `stty echo`, or `reset` |
| SSH hangs after a network change | The connection is dead, but SSH does not know it | Enter, then `~`, then `.` |
| The prompt is only `>` | A quote or a bracket is still open | Close it, or Ctrl+C |

**`unknown terminal` or `missing or unsuitable terminal`.** The variable `TERM` holds the type of your terminal. Programs such as `vim` and `top` look this name up in a database on the **server** (*terminfo*). A new terminal program may have a name that an old server does not know.

```bash
export TERM=xterm-256color          # quick help: a name that everybody knows
infocmp -x | ssh web1 tic -x -      # lasting: run this on your OWN computer. It copies your entry to the server
```

The package `ncurses-term` also brings many more names.

**The whole desktop hangs.** Ctrl+Alt+F3 opens a text console with a login (F1 to F6 are possible). Log in there and end the program that hangs. Or restart the desktop with `sudo systemctl restart gdm`; this closes everything that is open. Ctrl+Alt+F1 or F2 brings you back.

**Copy and paste in a terminal window.** Ctrl+C already has a job: it ends the program. So in most terminal windows on Linux, Ctrl+**Shift**+C copies and Ctrl+Shift+V pastes. Or select text with the mouse and paste it with the middle button.

**`GrÃ¼n` instead of `Grün`.** The computer stores numbers, not letters. An **encoding** is the table between them. **UTF-8** is today's table for all languages of the world. It needs one byte for the simple letters and up to four for others. **ISO-8859-1** is an old table with only 256 signs, one byte each. If a program reads with the wrong table, you see such strange pairs.

```console
$ file -i l1.txt
l1.txt: text/plain; charset=iso-8859-1
$ iconv -f ISO-8859-1 -t UTF-8 l1.txt > u8.txt
$ file -i u8.txt
u8.txt: text/plain; charset=utf-8
```

`file -i` guesses the table. `iconv` translates: `-f` is *from*, and `-t` is *to*. Never write into the file that you read. `iconv -l` lists all tables.

**A desktop far away.** Most servers need only SSH. If you really need the picture of a desktop, there are these ways:

| Name | What it is |
| --- | --- |
| **VNC** | Sends pictures of the screen, port 5900 and up. Often without encryption, so put it into an SSH tunnel |
| **RDP** | The way of Windows, TCP port 3389. New versions of GNOME offer it, too. Programs for you: Remmina, `xfreerdp` |
| **SPICE** | For the screen of virtual machines, opened with `virt-viewer` |
| `ssh -X` | Only single windows of old X11 programs, see the [SSH page](/linux/12-ssh/) |

**X11 and Wayland.** With X11, each program can see the windows and the keys of all others. Wayland separates them. **Xwayland** lets old programs run in it. The settings of X11 are in `/etc/X11/xorg.conf.d/`, and usually nobody must touch them. RHEL 10 has no X.Org server any more.

**Help for people who see, hear or move differently.** GNOME has a menu *Accessibility*: a screen reader (Orca), a magnifier, high contrast, a keyboard on the screen, and *sticky keys*, so that Ctrl and C can be pressed one after the other.

**The Backspace key prints `^H` or `^?`.** Your terminal sends another sign than the one that is set for deleting. Type `stty erase`, a space, then press the Backspace key, and then Enter. `stty -a` shows the present setting.

**ASCII and UTF-8.** ASCII is the old table with 128 signs: English letters, digits and punctuation, one byte each. UTF-8 uses exactly the same bytes for them, and two to four bytes for everything else. So each ASCII file is also a right UTF-8 file.

**File names with wrong letters.** For the kernel, a name is only a row of bytes. All are allowed except `/` and the zero byte. `ls` shows what it cannot read as `$'\374'`, and you can also type it like this: `mv $'M\374ller' Müller`. For a whole directory, `convmv -f ISO-8859-1 -t UTF-8 -r DIR` shows what it would do, and with `--notest` it does it.

### Look at long output

`less FILE` shows a file page by page. `man`, `journalctl` and `git` use it too, so the keys are worth
learning:

| Key | Does |
| --- | --- |
| Space, `b` | One page forward, back |
| `/text`, `n`, `N` | Search, next, previous |
| `g`, `G` | Start, end |
| `F` | Follow new lines, like `tail -f`. Ctrl+C ends it |
| `q` | Close |

`less -S` does not wrap long lines. `watch -n 2 'df -h /'` runs a command every 2 seconds and shows the
newest result. `watch -d` marks what changed.

## Worked example

**Problem:** you must run `apt full-upgrade` on a remote server. This command installs all updates (the page about [packages](/linux/04-packages/) explains it). It takes long and also restarts the SSH
service.

1. Log in and start a session: `tmux new -s upgrade`.
2. In it: `sudo apt full-upgrade`. Answer the questions.
3. Split the window with Ctrl+B and `"`. In the second part, run `sudo tail -f /var/log/dpkg.log`. (`dpkg` is the program that puts the files in place, and it writes this log.)
4. The connection breaks. Log in again and type `tmux attach -t upgrade`. Both parts are there, and the upgrade has continued.
5. When all is done, `exit` in each part closes the session.

Without `tmux`, the lost connection could end `dpkg` in the middle of a package. You would then need the
[repair steps for apt](/linux/04-packages/#when-apt-is-stuck).

## Demo lab

Files are in
[`labs/linux/22-terminal`](https://github.com/prasaisushant/learn/tree/main/labs/linux/22-terminal).
You need `tmux`, `vim` and `python3`.

1. `./setup.sh`, then `cd ~/lab-term`. Expected: `Lab ready in /home/you/lab-term`.
2. Open `servers.conf` in vim. Change `port 80` to `port 8080` in every line with one command, and save. Expected: `grep -c 8080 servers.conf` prints `5`.
3. In vim, delete the last line with `G` and `dd`, undo it with `u`, and leave without saving.
4. Start `sleep 500`, press Ctrl+Z, then type `bg` and `jobs`. Expected: `Running`. End it with `kill %1`.
5. Start `tmux new -s test`, run `watch date`, leave with Ctrl+B and D, and come back with `tmux attach -t test`. Expected: the time has continued.
6. Press Ctrl+S, type something, and press Ctrl+Q. Expected: your text appears only after Ctrl+Q.
7. When you have finished the exercises too, run `./teardown.sh`.

## Exercises

**Recall**

1. What is the difference between Ctrl+C and Ctrl+Z?
2. Which vim mode do you need for typing text, and how do you leave it?
3. Why do programs end when your SSH connection breaks?

**Apply**

4. Replace `server` with `node` in all lines of `servers.conf`, in vim.
5. Start a job in the background and bring it to the foreground.
6. Create a tmux session called `backup`, leave it, and list all sessions.

**Troubleshoot**

7. Your terminal does not react, but other connections to the server work. What do you try first?
8. A web server holds its port but does not answer. `ps` shows state `T`. What happened?
9. vim says "Found a swap file". What do you do?

**Design**

10. A task takes 6 hours and must survive a lost connection and a reboot. What do you use?
11. Which settings would you put into `~/.bashrc` on every server, and which not?
12. Your team shares one administrator account. Why is the shell history not a good record of who did what?

<details>
<summary>Solutions</summary>

1. Ctrl+C asks the job to end. Ctrl+Z only pauses it.
2. Insert mode, with `i`. Esc leaves it.
3. The terminal disappears, and the kernel sends SIGHUP to the programs that belong to it.
4. `:%s/server/node/g`
5. `sleep 100 &`, then `fg`.
6. `tmux new -s backup`, Ctrl+B and D, `tmux ls`.
7. Ctrl+Q, because Ctrl+S pauses the output. If that does not help, Enter, `~`, `.` ends a dead SSH connection.
8. Somebody pressed Ctrl+Z. The program is paused. Use `fg` in that shell, or `kill -CONT PID`.
9. Check whether somebody edits the file. If not, recover the text, save, and delete the swap file.
10. A systemd service. tmux survives a lost connection, but not a reboot.
11. History size with time, an editor, and harmless aliases. Not: secrets, and aliases that change the meaning of a normal command, because you then miss them on another server.
12. Everybody has the same file, it can be changed or deleted, and commands from scripts are missing. Use personal accounts with `sudo`, which logs the name. The page [Hardening and auditing](/linux/26-hardening/) shows the audit system.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `./break.sh` after `./setup.sh`.

**What the user reports:** "I started a small web server on port 8066 in a tmux session, and then my
connection broke. Now `curl http://127.0.0.1:8066/` hangs (`curl` asks a web server for a page and prints it). And there is a typing error in every line of the
page. It must say `World`."

Do not start a second web server. Correct the page with **one** editor command.

<details>
<summary>Solution</summary>

1. `pgrep -af 8066` shows a Python web server with this port in its command line. `ps -o pid,stat,cmd -C python3` shows state `T`: paused.
2. `tmux ls` shows the session `lab-web`. Attach with `tmux attach -t lab-web`. `jobs` shows `Stopped`.
3. `bg` lets it continue. Leave with Ctrl+B and D. `curl` now answers.
4. `vim ~/lab-term/www/index.html`, then `:%s/Wrold/World/g` and `:wq`. The file has 200 lines, so correcting them by hand is not an option. `sed -i 's/Wrold/World/g'` does the same without an editor.

`kill -CONT PID` also works in step 3, from any shell.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You are in vim and want to leave without saving. After Esc, what do you type?
= :q!
= :qa!
! `:q` alone refuses when there are changes. `!` says that you mean it.

? Which key searches your old commands?
- Ctrl+S
+ Ctrl+R
- Ctrl+Z
! Press it again for older matches.

? You pressed Ctrl+Z. What happened to the program?
- It ended
- It continues in the background
+ It is paused
! `bg` lets it continue in the background, and `fg` brings it back.

? Type the command that lets a paused job continue in the background.
= bg
= bg %1
! It works like `command &` from the start.

? Your terminal seems frozen after you pressed Ctrl+S. Which key helps?
+ Ctrl+Q
- Ctrl+C
- Esc
! Ctrl+S pauses the output, and Ctrl+Q continues it.

? How do you leave a tmux session without ending it?
- `exit`
+ Ctrl+B, then D
- Ctrl+C
! `exit` would close it. After D, `tmux attach` brings you back.

? What does `!!` stand for?
- The last exit code
+ The last command
- Run as root
! `sudo !!` runs it again with sudo.

? In vim, what does `5dd` do?
- Goes to line 5
- Deletes 5 characters
+ Deletes 5 lines
! A number in front repeats the command.

? Why is `sudoedit FILE` safer than `sudo vim FILE`?
- It makes a backup
+ The editor runs without root rights
- It checks the syntax
! Only the copy back to the original is done as root.

? The screen shows nonsense after `cat` of a binary file. Which command repairs it? Type it.
= reset
= stty sane
! Type it even if you cannot see your text.
```

## Common mistakes

- **Closing with Ctrl+Z.** The program is still there. Check with `jobs`.
- **Long work without tmux.** Make it a habit: remote and longer than a minute means tmux.
- **Passwords on the command line.** They stay in the history, and other users can see them in `ps`.
- **Editing the only `~/.bashrc` and closing the shell.** Test in a second one first.
- **Text in vim's normal mode.** Every letter is a command. Press `u` until the file looks right, or leave with `:q!`.

## In production

- **Containers** often have no editor, no `less` and no history. Changes in a container are lost anyway. Change the image or the configuration.
- **`kubectl exec -it`** gives you a terminal in a container. If the connection breaks, your command ends as well.
- **Jump hosts** are a good place for tmux. Your sessions stay there when your laptop sleeps.
- **`kubectl edit`, `git commit`, `crontab -e` and `visudo`** open the editor from `EDITOR`. Learn to leave vim before you need it there.

## Oral questions

1. *Your SSH connection breaks during a long update. What happens, and how do you prevent it?* Strong answer: the terminal disappears, SIGHUP, tmux or a service. ([Keep work alive](#keep-work-alive-without-the-connection))
2. *What do Ctrl+C, Ctrl+Z and Ctrl+D do?* Strong answer: end with SIGINT, pause with SIGTSTP, and end of input, which is not a signal. ([Jobs](#jobs-foreground-and-background))
3. *A process is in state T. What now?* Strong answer: paused, find who did it, `fg` or `kill -CONT`. ([Jobs](#jobs-foreground-and-background))
4. *How do you change 200 lines in a file on a server with only vi?* Strong answer: `:%s/old/new/g`, look at the result, save. ([vim](#edit-a-file-with-vim))
5. *An alias works for you but not in cron. Why?* Strong answer: `~/.bashrc` is only for interactive shells. ([Make the shell yours](#make-the-shell-yours))

## Cheat sheet

| Task | Type |
| --- | --- |
| Search the history | Ctrl+R |
| Last command with sudo | `sudo !!` |
| vim: type, stop typing | `i`, Esc |
| vim: save and close | `:wq` |
| vim: close without saving | `:q!` |
| vim: replace everywhere | `:%s/old/new/g` |
| Pause, continue in background, bring back | Ctrl+Z, `bg`, `fg` |
| New tmux session | `tmux new -s NAME` |
| Leave it, come back | Ctrl+B D, `tmux attach -t NAME` |
| Repair the screen | `reset` |
| End a dead SSH connection | Enter `~` `.` |

## Primary sources

- `man 1 bash`, sections "READLINE", "HISTORY EXPANSION" and "JOB CONTROL"
- `man 1 tmux`, `man 1 less`, `man 8 sudoedit`
- `vimtutor`, a 30-minute course that is installed with vim
- [GNU nano manual](https://www.nano-editor.org/dist/latest/nano.html)

```next
A broken connection cannot kill your work any more, and you can leave vim. That puts you ahead of a few million people.
Now to the riddle of 3:14. Beans writes a diary, and it has 400,000 lines. Somewhere in it stands what happened last night at 3:14. Do you want to read all of them? One single command needs less than a second.
/linux/19-text-tools/ | find, grep and text tools
```
