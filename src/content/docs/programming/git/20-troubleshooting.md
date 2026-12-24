---
title: Troubleshooting Git
description: A method for any Git problem, the most common error messages with their causes, half-finished operations, wrong branches and slow repositories.
sidebar:
  label: Troubleshooting Git
  order: 20
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 80 minutes with the lab.*

```story
Monday, 9:10. Three people stand at your desk with their laptops open, like in a waiting room.
Ben: `File exists`. Asha: `dubious ownership`. Lena: "It says I am **in the middle** of something. In the middle of what?"
You feel like a doctor who has read many books. The first patient sits down. And you notice that there is one question which helps with all three.
```

```guess
? What is the first command for nearly every problem with Git?
- `git reset --hard`
+ `git status`
- `git pull`
! It changes nothing, it says where you are, and in most cases it even names the next command.
```

## The basics first

### Look, then touch

Most accidents with Git do not happen because something is broken. They happen because somebody types three commands from the internet, one after the other, in a situation that they do not know.

A doctor does it the other way round: first look, then touch. In Git:

1. **Where am I?** `git status`
2. **What happened before?** `git reflog -5`
3. **How does it hang together?** `git log --oneline --graph --all -10`
4. **What does the message say, literally?** Read it to the end. Git often writes the solution into the lines with `hint:`. The first word tells you how bad it is: `hint` is advice, `warning` means that Git went on, `error` that something did not work, and `fatal` that Git stopped at once.
5. Only then: **change one thing**, and look again.

The first three only read. You can run them at any time, as often as you like.

```bash
git config --global alias.where '!git status -sb && echo "--" && git reflog -3 && echo "--" && git log --oneline --graph --all -5'
mkdir ~/desk20
cd ~/desk20
git init -q
echo "Coffee 3.70" > menu.txt
git add . && git commit -q -m "Add the menu"
echo "Tea 3.10" >> menu.txt
git where
```

```text
## main
 M menu.txt
--
477207f (HEAD -> main) HEAD@{0}: commit (initial): Add the menu
--
* 477207f (HEAD -> main) Add the menu
```

This alias asks all three questions at once. An alias with `!` in front runs a command of the shell. `status -sb` is the short form, with the branch in the first line.

:::tip[First visit?]
`git status`, and read the hints. Then use the table [What does this message mean?](#what-does-this-message-mean) as a reference book. You do not have to learn it by heart.
:::

## Why this matters

Somebody sees a conflict and is afraid of it. A web page says: `git checkout .`. It does not help. The next one says: `git reset --hard`. Now the conflict is gone, and also the afternoon's changes. The third one: `git push --force`. Now the problem is not only on one laptop any more.

Each of these commands is right, in some situation. Copied without the situation, they are like pills from somebody else's cupboard. With `git status`, the first web page would not have been necessary. In the third line, it said: `use "git merge --abort" to abort the merge`.

## Objectives

After this page you can:

- examine any situation with three commands that change nothing
- recognise the half-finished operations and get out of each one
- understand the twenty most common messages
- move commits that were made on the wrong branch
- explain why "everything has changed" although nobody has changed anything
- find out what Git is really doing, and why it is slow

## Prerequisites

- [Recovering lost work](/programming/git/18-recovery/)
- [Conflicts](/programming/git/09-conflicts/), [Rebase](/programming/git/11-rebase/), [Remote repositories](/programming/git/13-remotes/)

## Mental model

```mermaid
flowchart TB
  P["Something is wrong"] --> A{"git status:<br/>in the middle<br/>of something?"}
  A -->|"yes"| M["finish it:<br/>--continue or --abort"]
  A -->|"no"| B{"Which area?"}
  B --> F["Files:<br/>changed, ignored, modes"]
  B --> S["Signs:<br/>wrong branch, detached,<br/>diverged"]
  B --> N["Network:<br/>address, access, rule"]
  B --> E["Environment:<br/>lock, owner, settings, speed"]
```

Nearly every problem belongs to one of these five groups. If you know the group, you have most of the answer.

## In depth

### Half-finished operations

Git can be **in the middle** of six things. `git status` names them in the first lines:

| `git status` says | Go on | Get out | Explained in |
| --- | --- | --- | --- |
| `You have unmerged paths`, `still merging` | `git commit` | `git merge --abort` | [Conflicts](/programming/git/09-conflicts/) |
| `interactive rebase in progress` | `git rebase --continue` | `git rebase --abort` | [Rebase](/programming/git/11-rebase/) |
| `currently cherry-picking` | `git cherry-pick --continue` | `git cherry-pick --abort` | [Rewriting](/programming/git/12-rewriting/) |
| `currently reverting` | `git revert --continue` | `git revert --abort` | [Undoing](/programming/git/05-undo/) |
| `in the middle of an am session` | `git am --continue`, `--skip` | `git am --abort` | [Patches](/programming/git/15-pull-requests/#without-any-website-patches) |
| `currently bisecting` | `git bisect good` or `bad` | `git bisect reset` | [Finding the cause](/programming/git/19-investigation/) |

**What had happened to Lena?** She was in the middle of a rebase. She had begun it on Friday at 17:55.

`--abort` brings you back to where you were before. (Only `bisect` has another word for it, `reset`.) If you do not remember what you were doing on Friday, and nothing there is worth keeping, it is the right choice.

:::caution[Before `--abort`, look at `git diff HEAD`]
What you have solved by hand in the **present** step is lost with it. `git diff HEAD` also shows what you have already added. Copy what you want to keep. (Steps of a rebase that you have finished with `--continue` are commits. They are still in `git reflog`.)
:::

:::caution[Do not end a merge with `git reset`]
A plain `git reset` in the middle of a merge looks harmless: the files stay. But it also deletes the note that a merge is running. Your next commit then has only **one** parent. The content is there, but for Git, the branch was never merged, and the same conflicts come back next time. (`git merge --quit` does the same on purpose.) So end it with `git commit` or `git merge --abort`.
:::

How does Git know it? There are simply files in `.git`: `MERGE_HEAD`, `rebase-merge/`, `CHERRY_PICK_HEAD`. Do you want to see the state in your prompt all the time? Git brings a script for it. On Ubuntu, put these lines at the end of `~/.bashrc`, and open a new terminal:

```bash norun title="~/.bashrc"
source /usr/lib/git-core/git-sh-prompt
GIT_PS1_SHOWDIRTYSTATE=1
PS1='\w$(__git_ps1 " (%s)") \$ '
```

The first line loads the function `__git_ps1`. The last one builds the prompt: the folder (`\w`), then branch and state in brackets, then the `$`. In the middle of a rebase, you see for example `~/menu (offer|REBASE 1/3) $`. (Git puts branch and state in the place of `%s`.) `GIT_PS1_SHOWDIRTYSTATE` adds signs for changes: `*` for changed files, `+` for staged ones.

### Commits on the wrong branch

You wanted to begin a branch, forgot it, and made two commits on `main`. Nothing pushed yet. Three commands, and you know all of them:

```scene
title Move the signs, not the commits
s tower 5,0.6 "Menu" "on the server"
a tower 40,0.6 "Lemonade" "your commit"
b tower 75,0.6 "Iced tea" "your commit"
m passport 40,1.8 "main" "a sign"
n passport 75,1.8 "summer" "a new sign"
step You are on `main`, and `main` stands on your last commit. That is wrong. | s>a "" blue ; a>b "" blue ; m>b "" red | hi m
step `git switch -c summer`: a new sign at the same place. Nothing can be lost any more. | s>a "" blue ; a>b "" blue ; n>b "" green | hi n
step `git branch -f main origin/main`: the sign `main` goes back to the server's state. | s>a "" blue ; a>b "" blue ; n>b "" green ; m>s "" green | hi m,n
```

- Only the **last** commit belongs to another branch that exists already: `git switch other`, `git cherry-pick main`, then `git switch main`, `git reset --hard HEAD~1`.
- Already pushed to `main`? Then no reset: `git revert`.
- Not committed yet, only changed? `git switch -c summer` takes the changes along.

### "Everything has changed"

`git status` shows 400 changed files, and you have opened only one. Do not commit! Look at what the difference is:

```bash
git restore menu.txt
chmod +x menu.txt
git diff
```

```text
diff --git a/menu.txt b/menu.txt
old mode 100644
new mode 100755
```

`old mode`, `new mode`: the content is the same, only the **permission** has changed. This happens on Windows drives, USB sticks, and after `chmod -R`. The three usual causes:

| `git diff` shows | Cause | Remedy |
| --- | --- | --- |
| `old mode 100644`, `new mode 100755` | Permissions | Set them right, or `git config core.fileMode false` |
| The same lines as `-` and `+`, or `^M` at the end | Line endings of Windows (CRLF) and Unix (LF) | A `.gitattributes` with `* text=auto`: [Configuration](/programming/git/26-configuration/) |
| Really other content | A formatter in the editor, or another branch | **First save your own work:** `git add` the files that you have changed yourself. Then `git restore .` discards all other changes, **for ever**. Check the settings of the editor |

Try the remedy of the first row:

```bash
git config core.fileMode false
git status -s
git config --unset core.fileMode
chmod -x menu.txt
```

```text

```

No output from `git status -s`: with this setting, Git does not look at the permission any more.

### You changed a file, and Git says nothing

You **have** changed a file, and `git status` says nothing. Or `git pull` complains about local changes, and `git stash` finds none. First `git check-ignore -v FILE`. If this is silent, somebody has hidden the file with a mark:

```bash norun
git ls-files -v | grep -v '^H'
```

`H` is the normal case. A small `h` means *assume-unchanged*, `S` means *skip-worktree*. Copy the file away first. Then take the mark off with `git update-index --no-assume-unchanged FILE` or `--no-skip-worktree FILE`, look at `git diff`, and decide. Why people do this, and what is better, is in [Ignoring files](/programming/git/04-ignoring-files/).

### Upper and lower case, and line endings

"It runs on my laptop, and the pipeline does not find the file." Look at upper and lower case. For macOS and Windows, `Util.py` and `util.py` are the same, for Linux they are not. `git ls-files` shows the name that Git knows. Rename it with `git mv Util.py util.py`.

**Line endings:** at the end of each line stand invisible characters. On Linux and macOS, it is one, *LF* ("line feed"). On Windows, there are two, *CR* and *LF* ("carriage return"). If an editor on Windows saves the file, every line gets one more character, and for Git, every line is different. Git shows the additional CR as `^M`.

Test quickly whether it is only the spaces and line endings: `git diff --ignore-space-at-eol --stat`. If there is no output, it is.

### The lock

This is Ben's case. We play it:

```bash
touch .git/index.lock
echo "Tea 3.10" >> menu.txt
git add menu.txt
```

```text
fatal: Unable to create '/home/you/desk20/.git/index.lock': File exists.

Another git process seems to be running in this repository, e.g.
an editor opened by 'git commit'. Please make sure all processes
are terminated then try again. If it still fails, a git process
may have crashed in this repository earlier:
remove the file manually to continue.
```

While Git writes the index, it puts a file `index.lock` beside it, so that no second Git disturbs it. If Git was killed in the middle, the file stays. The message says everything. But first check whether really no Git is running, perhaps in your editor:

```bash
pgrep -a git
rm .git/index.lock
git add menu.txt
git commit -q -m "Sell tea"
```

`pgrep -a git` lists running programs whose name contains `git`. No output: nobody is there, and you may remove the file.

### `dubious ownership`

And this is Asha's:

```text title="The message"
fatal: detected dubious ownership in repository at '/srv/menu'
To add an exception for this directory, call:

	git config --global --add safe.directory /srv/menu
```

The folder belongs to **another user** than you. Git refuses it, because a foreign `.git/config` could start programs under your name. Typical in containers, and after somebody has once used `sudo git`.

- It is your folder, and only the owner is wrong: `sudo chown -R "$USER": /srv/menu`. This is the real repair. (`chown` changes the owner, `-R` for everything in the folder, and the colon also sets your group.)
- It is right that it belongs to somebody else, for example in a container: `safe.directory` as in the message.
- Never `safe.directory '*'` on your own computer.

And never use `sudo` with Git. If you need it, the owner is wrong.

### What does this message mean?

Try it first. To which group does this message belong?

```guess
? `Your branch and 'origin/main' have diverged`
+ Signs: where the names point
- Files: something is in the way
- Network and access
! Nothing is broken, and no file is in the way. Your sign and the one of the server both have commits that the other does not have.
```

All messages are sorted by the groups from the picture above. (For "in the middle of something", there is the table [Half-finished operations](#half-finished-operations).) You need not learn them. Open the group when you see one.

<details>
<summary>Signs: where you stand</summary>

| Message | Meaning | First step |
| --- | --- | --- |
| `You are in 'detached HEAD' state` | You stand on a commit and not on a branch | Only looking: fine. Otherwise `git switch -c NAME` |
| `Your branch and 'origin/main' have diverged` | Both have something new | `git pull --rebase` |
| `refusing to merge unrelated histories` | No common commit. Usually the wrong address, or a second `git init` | `git remote -v`. Only if you really want it: `--allow-unrelated-histories` |
| `no upstream branch` | The branch does not know where to go | `git push -u origin NAME` |
| `src refspec main does not match any` | There is no such branch here. No commit yet, or it is called `master` | `git branch` |
| `src refspec x matches more than one` | A branch **and** a tag have this name | You solve it in the break-fix scenario |
| `not a git repository (or any of the parent directories)` | You are in the wrong folder | `pwd`, `cd` |

</details>

<details>
<summary>Files: something is in the way</summary>

| Message | Meaning | First step |
| --- | --- | --- |
| `Your local changes ... would be overwritten` | Switching or pulling would destroy your changes | Commit, or `git stash` |
| `untracked working tree files would be overwritten` | There is a file here that the other branch also has | Move it away, then compare |
| `pathspec 'x' did not match any file(s)` | No such file or branch. Typing mistake, or not fetched yet | `git branch -a`, `git fetch` |
| `warning: LF will be replaced by CRLF` | Only information about line endings | `.gitattributes` |
| `Filename too long`, `invalid path` | Windows has other rules for names | `git config --global core.longpaths true`, or rename it |

</details>

<details>
<summary>Network, address and access</summary>

(A *proxy* is a computer of the company through which all web traffic must go. A *VPN* is a protected connection into the network of the company.)

| Message | Meaning | First step |
| --- | --- | --- |
| `! [rejected] ... (fetch first)`, `(non-fast-forward)` | The server has something that you do not know | Fetch, join, push |
| `! [remote rejected] ... (protected branch ...)` | A rule on the server | A branch and a pull request |
| `! [rejected] ... (stale info)` | Somebody has pushed since your last look | Look at it, then decide |
| `Permission denied (publickey)` | The server does not know your key | [Search in order](/programming/git/14-authentication/#permission-denied-publickey-search-in-order) |
| `Could not resolve host` | The name was not found: network, VPN, proxy | `ping`, `git remote -v` |
| `Connection timed out` | No answer at all: network, VPN, firewall, wrong address | It is not your key. Test the network |
| `Connection refused` | The computer answers, but nothing listens on this port | Port in the address, service on the server |
| `Failed to connect to ... port 443`, but the browser works | The browser knows the proxy of the company, Git does not | `git config --global http.proxy http://proxy.example.com:8080`. No password in it |
| `SSL certificate problem` | Your computer does not trust the certificate, often in company networks | Install the company's certificate in the system, or `git config --global http.sslCAInfo /path/company-ca.pem`. Never `http.sslVerify false`: then anybody on the way can read your token and give you false code |
| `Authentication failed` | The token is wrong or has expired. Git makes the helper forget it, and asks you next time | Try again with a new token. Does it come back each time? Then the old one stands in the address (`git remote -v`), or [make the helper forget it by hand](/programming/git/14-authentication/#where-does-git-keep-the-token) |
| `The requested URL returned error: 403` | You are known, but not allowed. Or an old token | Renew the token |
| `RPC failed`, `early EOF` | The connection broke off, often with large repositories | Use SSH, or fetch in small steps, see below |
| `HTTP 413` at a push | The web server in front of Git refuses the size | Raise the limit there (nginx: `client_max_body_size`), use SSH, or push in parts |

</details>

<details>
<summary>Environment: lock, owner, settings, speed</summary>

| Message | Meaning | First step |
| --- | --- | --- |
| `Unable to create '.../index.lock': File exists` | Another Git is running, or one has crashed | [The lock](#the-lock) |
| `detected dubious ownership in repository` | The folder belongs to another user | [Dubious ownership](#dubious-ownership) |
| No message, but everything is slow | Many files, large contents, a slow disk or a hook | [Git is slow](#git-is-slow) |

</details>

**A clone breaks off again and again?** It begins again at zero each time. Over a bad line, take small steps. What has arrived in one step stays:

```bash norun
git clone --depth 1 --no-single-branch ADDRESS
cd PROJECT
git fetch --deepen=500
git fetch --unshallow
```

- `--depth 1`: first only the newest commit. `--no-single-branch`: of **all** branches. Without it, Git would fetch only `main`, now and later.
- `--deepen=500`: 500 more commits into the past. Repeat this line as often as you like.
- `--unshallow` fetches the rest. If it says `--unshallow on a complete repository does not make sense`, you already have everything.

### Watch Git at work

If the message is not enough, let Git talk. This also shows **which settings and programs** it really uses:

```bash
GIT_TRACE=1 git where 2>&1 | grep -E 'exec|run_command' | cut -c17-110 | head -5
git config --show-origin --show-scope --get-regexp '^(user|core)\.'
```

```text
git.c:808               trace: exec: git-where
run-command.c:673       trace: run_command: git-where
run-command.c:673       trace: run_command: 'git status -sb && echo "--" && git reflog -3 && e
global	file:/home/you/.gitconfig	user.name You
global	file:/home/you/.gitconfig	user.email you@example.com
local	file:.git/config	core.repositoryformatversion 0
local	file:.git/config	core.bare false
local	file:.git/config	core.logallrefupdates true
```

In the first three lines, `trace:` is what Git reports: `exec` and `run_command` are programs that it starts. In front stands the place in Git's own source code. (`cut` has removed the time at the beginning of each line.)

The lines below have four columns: the scope (`global` for you, `local` for this repository), the file, the name of the setting, and its value. `--show-scope` and `--show-origin` add the first two. `--get-regexp` lists all settings whose names fit a pattern, here those that begin with `user.` or `core.`.

| Tool | Shows |
| --- | --- |
| `GIT_TRACE=1 git ...` | Which commands Git starts, also aliases and hooks |
| `GIT_SSH_COMMAND='ssh -v' git fetch` | The login with SSH |
| `GIT_CURL_VERBOSE=1`, `GIT_TRACE_CURL=1` | The network traffic with HTTPS |
| `GIT_TRACE_PERFORMANCE=1 git status` | How long each part takes |
| `git config --list --show-origin` | Every setting, and in which file it stands |
| `git check-ignore -v FILE` | Which line ignores a file |

`GIT_TRACE=1` in front of a command sets a variable only for this one call. **Careful:** the outputs of the network can contain secrets. Look at them before you send them to somebody. Git hides the usual tokens, but not everything.

### Git is slow

And your own computer, which said nothing for forty seconds? There, the project lay on a network drive. But you only know that when you have measured. Where does the time go? Measure first:

```bash
time git status
git count-objects -vH
```

```text title="Example run"
On branch main
nothing to commit, working tree clean

real	0m0.012s
user	0m0.011s
sys	0m0.000s
count: 6
size: 24.00 KiB
in-pack: 0
packs: 0
size-pack: 0 bytes
prune-packable: 0
garbage: 0
size-garbage: 0 bytes
```

From `time`:

| Field | Meaning |
| --- | --- |
| `real` | The time that you waited |
| `user`, `sys` | The computing time in the program, and in the system. If `real` is much larger, Git was waiting, usually for the disk or the network |

From `count-objects` (`-v`: all details, `-H`: sizes that people can read). Git keeps new contents as single files, the *loose* objects. Later, it puts many of them into one compressed file, a *pack*:

| Field | Meaning | Good |
| --- | --- | --- |
| `count`, `size` | Loose objects, and their size | A few thousand at most |
| `packs`, `in-pack`, `size-pack` | Number of packs, objects in them, and their size | Few packs |
| `prune-packable` | Objects that exist twice | 0, or few |
| `garbage`, `size-garbage` | Files that do not belong there | 0 |

More about it in [Packs](/programming/git/24-packs-and-transfer/). And the remedies:

| What is slow? | Cause | Remedy |
| --- | --- | --- |
| `git status` | Very many files, or a virus scanner | `git config core.untrackedCache true` (Git remembers which folders have untracked files). Also `core.fsmonitor true` (a helper that notices changed files at once): on Windows and macOS, on Linux only from Git 2.55 on |
| `git log`, `git blame` | A long history without a list of commits that is quick to search | `git maintenance start`: regular jobs in the background that build such a list. See [Packs](/programming/git/24-packs-and-transfer/) |
| `git clone`, `git fetch` | Large files in the history | [Large repositories](/programming/git/30-large-repositories/) |
| Everything | The repository is on a network drive, or in WSL (the Linux inside Windows) under `/mnt/c` | Move it to the local disk of the system |
| `git commit` | A slow hook | `git commit --no-verify` as a test: it leaves out the hooks before the commit, this one time. Then repair the hook |

## Worked example

**Problem:** Asha says: "I have pulled, and now my commit from yesterday is gone."

1. **Where am I?** She types `git status -sb` and `git reflog -3`, two of the commands in `git where`. (The alias itself exists only on your computer.)

   ```text title="Asha's screen"
   ## HEAD (no branch)
   7c21e0a HEAD@{0}: checkout: moving from payment to origin/main
   3f9d8b2 HEAD@{1}: commit: Check the card number
   51aa0c4 HEAD@{2}: checkout: moving from main to payment
   ```

2. **Read it literally.** `no branch`: a detached `HEAD`. The last step was not a pull at all, but a move **to `origin/main`**. Her commit is one line below, on `payment`.
3. **Which group?** Signs. Nothing is lost, she only stands at another place.
4. **One step:** `git switch payment`. The commit is there.
5. **Why did it happen?** She had typed `git checkout origin/main`, to "get the newest state". This leads to a commit, and not to a branch. What she wanted was: `git switch payment`, `git pull --rebase origin main`.

One minute, of which 50 seconds were reading.

## Demo lab

The files are in [`labs/programming/git/20-troubleshooting`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/20-troubleshooting). The waiting room is full. The script creates `~/clinic` with five patients:

```bash
bash ~/learn/labs/programming/git/20-troubleshooting/setup.sh
cd ~/clinic
ls
```

```text
Created /home/you/clinic with five patients.
1-lock	2-middle  3-server.git	3-wrong-branch	4-all-changed  5-push  5-server.git
```

| Patient | Complaint |
| --- | --- |
| `1-lock` | "I only want to commit the cocoa!" |
| `2-middle` | "It says I am in the middle of something." The offer should cost 2.00, on top of the new price |
| `3-wrong-branch` | "These two commits should be on a branch `summer`, and `main` should be as on the server" |
| `4-all-changed` | "Everything has changed, and it was not me." There should be no new commit |
| `5-push` | "My push does not arrive anywhere." The server is `~/clinic/5-server.git` |

For each one: look, name the group, one step, look again. (If you type `git rebase --continue`, the editor opens with the message. Save and close it.) Then run `check.sh`. Expected: `5 of 5 correct`.

<details>
<summary>Solution</summary>

```bash
cd ~/clinic/1-lock
rm .git/index.lock
git commit -q -am "Sell cocoa"
cd ../2-middle
git status | head -4
printf 'Coffee 2.00\nTea 3.10\n' > menu.txt
git add menu.txt
git rebase --continue      # the editor opens: save and close it
```

```text
interactive rebase in progress; onto 421fe9a
Last command done (1 command done):
   pick a8033ef # Offer of the week
No commands remaining.
[detached HEAD 3915a62] Offer of the week
 1 file changed, 1 insertion(+), 1 deletion(-)
Successfully rebased and updated refs/heads/offer.
```

```bash
cd ../3-wrong-branch
git status -sb
git switch -q -c summer
git branch -f main origin/main
cd ../4-all-changed
git diff | head -3
chmod 644 *.txt
git status -s
cd ../5-push
git push origin main
git remote -v
git remote set-url origin ../5-server.git
git push -q -u origin main
bash ~/learn/labs/programming/git/20-troubleshooting/check.sh
```

```text
## main...origin/main [ahead 2]
branch 'main' set up to track 'origin/main'.
diff --git a/a.txt b/a.txt
old mode 100644
new mode 100755
fatal: '../5-servr.git' does not appear to be a git repository
fatal: Could not read from remote repository.

Please make sure you have the correct access rights
and the repository exists.
origin	../5-servr.git (fetch)
origin	../5-servr.git (push)
ok     1-lock: the cocoa is committed
ok     2-middle: the rebase is finished, the offer is on top of the new price
ok     3-wrong-branch: both commits are on summer, main is as on the server
ok     4-all-changed: nothing is changed, without a new commit
ok     5-push: main has arrived on the server
5 of 5 correct
```

(With patient 1, `pgrep -a git` first showed that no other Git was running.) With patient 5, the message says `does not appear to be a git repository`. The address is wrong by one letter: `5-servr.git`.

</details>

## Exercises

**Recall**

1. Which three commands do you run first, and what do they have in common?
2. What does `--abort` do in a rebase?
3. Why is there a file `index.lock`?

**Apply**

4. You have made one commit on `main` that belongs on the existing branch `fix`. Nothing is pushed. Which commands?
5. In which file is `user.email` set, the one that is used here?
6. A file is not shown by `git status`, although it is new. Find the reason.

**Troubleshoot**

7. `git push` says `src refspec main does not match any`. Name two possible causes.
8. In a container, a build says `dubious ownership`. On your computer, everything is fine. Why, and what do you do?
9. After you unpacked a ZIP file over your folder, `git status` shows all 300 files as changed. How do you proceed?

**Design**

10. Write a "first aid" note of six lines for new colleagues.
11. A colleague always solves Git problems by cloning again. When is this right, and when is it dangerous?
12. Which information do you ask for if somebody writes: "Git doesn't work"?

<details>
<summary>Solutions</summary>

1. `git status`, `git reflog`, `git log --oneline --graph --all`. They only read.
2. It brings back the state from before the rebase.
3. So that only one Git at a time writes the index.
4. `git switch fix`, `git cherry-pick main`, `git switch main`, `git reset --hard HEAD~1`
5. `git config --show-origin user.email`
6. `git check-ignore -v FILE` shows the line in the `.gitignore`. Or it is in a folder that is ignored as a whole.
7. There is no commit yet, or the branch has another name (`master`).
8. The folder belongs to the user of your computer, the build in the container runs as another one. Either run it as the same user, or in the container `git config --global --add safe.directory /path`.
9. `git diff | head`: permissions, line endings, or content? Permissions: correct them. Line endings: `git diff --ignore-space-at-eol --stat`. In no case `git add .`. With `git restore .`, you get the old state back if the ZIP had nothing new. It also deletes your own changes that are not staged, so `git add` them first.
10. For example: 1. Delete nothing. 2. `git status`, read all lines. 3. In the middle of something? `--abort`. 4. Something gone? `git reflog`. 5. Never `--force` on `main`. 6. After ten minutes, ask somebody.
11. Right, if everything was pushed and the clone is really broken. Dangerous, if there are commits, branches or stashes that exist only there. Always first: `git stash list`, and `git log --branches --not --remotes --oneline`. This shows all commits that your branches have (`--branches`), without those that the notes of the server have, too (`--not --remotes`).
12. The exact command, the complete message, `git status`, `git reflog -5`, and what they wanted to achieve.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/20-troubleshooting/break.sh
```

```text
Broken. Lena's repository is /home/you/broken-name/lena
```

**What Lena reports:** "I want to push my branch `harbour`. Git says something about 'more than one'. And if I look at the log of `harbour`, my two commits are not there. They were there yesterday!"

Work in `~/broken-name/lena`. Push the branch, and make sure that the name is clear in future.

<details>
<summary>Hint</summary>

`git show-ref harbour` lists everything that has this name.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-name/lena
git push origin harbour
git log --oneline harbour
git show-ref harbour
```

```text
error: src refspec harbour matches more than one
error: failed to push some refs to '/home/you/broken-name/server.git'
warning: refname 'harbour' is ambiguous.
1b7b815 (HEAD -> main, tag: harbour, origin/main) Add the menu
47d833abafde52ceca86b9fd48209bf600b6a899 refs/heads/harbour
1b7b8154aa87b4e44de63bd80930d11e56ab3279 refs/tags/harbour
```

`refname 'harbour' is ambiguous`: there is a **branch** and a **tag** with this name. In `git log`, the tag wins, and it stands on an old commit. So the two commits seem to be gone. With the long name, everything is clear:

```bash
git log --oneline refs/heads/harbour
git push -q -u origin refs/heads/harbour
git tag harbour-start refs/tags/harbour
git tag -d harbour
git log --oneline harbour
```

```text
47d833a (harbour) Sell lemonade
1cfba41 Sell fish rolls
1b7b815 (HEAD -> main, tag: harbour, origin/main) Add the menu
Deleted tag 'harbour' (was 1b7b815)
47d833a (origin/harbour, harbour) Sell lemonade
1cfba41 Sell fish rolls
1b7b815 (HEAD -> main, tag: harbour-start, origin/main) Add the menu
```

The tag got a better name first, then the old name was deleted. This is why versions are called `v1.0.0`, and branches never are.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which command do you run first if something is strange?
= git status
! It changes nothing, and often names the next step.

? `interactive rebase in progress`, and you do not remember why. What is the safe way out?
- `git reset --hard`
+ `git rebase --abort`
- Delete the folder
! Back to the state from before the rebase.

? `Unable to create '.git/index.lock': File exists`. What do you do before you delete the file?
- `git pull`
+ Check whether another Git is still running
- Restart the computer
! `pgrep -a git`, and look at your editor.

? `git diff` shows only `old mode 100644` and `new mode 100755`. What has changed?
- The content
- The line endings
+ The permission
! The file was made executable.

? Two commits were made on `main` by mistake, nothing is pushed. What comes first?
+ `git switch -c summer`
- `git reset --hard origin/main`
- `git push`
! First the new sign, so that nothing can get lost. Then put `main` back.

? `dubious ownership` means:
- The author of the commit is unknown
+ The folder belongs to another user
- The certificate has expired
! Repair the owner, or use `safe.directory` with a purpose.

? Type the option of `git config` that shows in which file a setting stands.
= --show-origin
! For example `git config --show-origin user.email`.

? `refusing to merge unrelated histories`. What do you check first?
+ The address: `git remote -v`
- The internet connection
- The disk
! Usually it is another repository than you thought.

? Which variable shows what Git starts inside?
= GIT_TRACE=1
~ GIT_TRACE
! Also useful for aliases and hooks.

? A colleague wants to solve it by cloning again. What do you ask?
- "Which version of Git do you have?"
+ "Is there anything in the old folder that was not pushed?"
- "How big is it?"
! Commits, branches and stashes that exist only there would be gone.
```

## Common mistakes

- **Several steps at once.** Afterwards, nobody knows which one helped, or did harm.
- **Reading only the first line.** With Git, the solution is often at the end.
- **`git add . && git commit`** when everything seems to have changed. Then 400 false changes are in the history, and `git blame` is worthless.
- **`sudo git`.** Afterwards, some files belong to `root`, and the next normal command fails.
- **`http.sslVerify false`.** This is not a repair. You have only taken the battery out of the smoke detector.

## In production

- **In the pipeline,** the usual causes are: too little history (`--depth 1`), another user (`safe.directory`), no token for a second repository, and a detached `HEAD`, which is normal there.
- **A note for the team:** write down each problem that took longer than 30 minutes, with the message as the title. After a year, you have the best manual, because it is about **your** environment.
- **`git bugreport`** collects version, system and settings into a file, if you want to ask the developers. Read it before you send it.

## Oral questions

1. *How do you proceed with an unknown Git problem?* Strong answer: read first (status, reflog, graph), complete message, group, one step, look again. ([Look, then touch](#look-then-touch))
2. *Commits are on the wrong branch. What do you do?* Strong answer: pushed or not; new sign, put the old one back; cherry-pick; revert if it is public. ([Commits on the wrong branch](#commits-on-the-wrong-branch))
3. *`git status` shows everything as changed. What are the causes?* Strong answer: permissions, line endings, formatter; how to tell them apart. ([Everything has changed](#everything-has-changed))
4. *What is behind `safe.directory`?* Strong answer: foreign settings could run programs; owner first, exception second; containers. ([dubious ownership](#dubious-ownership))
5. *Git is slow. How do you find out why?* Strong answer: measure, which command; files, history, network, hook, disk. ([Git is slow](#git-is-slow))

## Cheat sheet

| Situation | Command |
| --- | --- |
| Overview | `git status`, `git reflog -5`, `git log --oneline --graph --all -10` |
| In the middle of something | `git merge`, `rebase`, `cherry-pick`, `revert` with `--abort` |
| Wrong branch, not pushed | `git switch -c NEW`, `git branch -f main origin/main` |
| Only permissions or line endings? | `git diff`, `git diff --ignore-space-at-eol --stat` |
| Old lock | `pgrep -a git`, then `rm .git/index.lock` |
| Where does the setting come from? | `git config --list --show-origin` |
| Why is it ignored? | `git check-ignore -v FILE` |
| What have I not pushed? | `git log --branches --not --remotes --oneline` |
| What is Git doing? | `GIT_TRACE=1 git ...` |
| Which name is it? | `git show-ref NAME` |

## Primary sources

- [Git: Environment variables](https://git-scm.com/book/en/v2/Git-Internals-Environment-Variables)
- [git-status](https://git-scm.com/docs/git-status), [git-config](https://git-scm.com/docs/git-config) with `safe.directory` and `core.fileMode`, [git-bugreport](https://git-scm.com/docs/git-bugreport)

```next
The waiting room is empty. Everybody drinks coffee, and Lena has hung a note over her desk: "Look, then touch."
At 15:20, the payment service calls. "Somebody logged in with the password of your test till last night at three. From a country where you have no café." The password is not in any file. You removed it months ago, in the commit "Remove the password". You remember what you have learned about the word "removed", and feel cold.
/programming/git/21-secrets/ | Secrets in the history
```
