---
title: Hooks
description: Small programs that Git runs at certain moments. Checks before a commit and a push, rules on the server that nobody can skip, and how a team shares them.
sidebar:
  label: Hooks
  order: 27
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Hooks in the configuration need Git 2.54 and are described from the documentation. Time: about 80 minutes with the lab.*

```story
Do you remember how it all began? `0.42` instead of `4.40`, on every screen in all four branches, on a Saturday. A single point in the wrong place.
"Could a program have noticed that?", asks Mira.
"Any program", says Ben. "It just would have had to **look**."
Lena opens an empty file. "Then let us write one that looks. Always. Before anybody can commit anything."
```

```guess
? Your hook on your computer refuses faulty commits. Can a colleague still push a faulty commit?
- No, the hook is in the repository
+ Yes, easily
- Only an administrator can
! Hooks are not cloned, and each person can skip their own ones. A real barrier must stand on the server.
```

## The basics first

### A program at the door

A **hook** is a program that Git starts at a certain moment. Its name says when. It lies in `.git/hooks`, and it must be executable. If it ends with an error, Git stops.

```scene
title The way of a change, and who stands there
p laptop 6,0.6 "You" "git commit"
a eye 36,0.6 "pre-commit" "is the content right?"
b eye 66,0.6 "commit-msg" "is the message right?"
r disk 95,0.6 "Archive" "the commit exists"
q eye 36,2.1 "pre-push" "do the tests pass?"
s shield 66,2.1 "pre-receive" "on the server"
o server 95,2.1 "Server" "main has moved"
step `git commit` starts `pre-commit`. If it says no, there is no commit. | p>a "" blue | hi p,a
step Then you write the message, and `commit-msg` reads it. | a>b "" blue ; b>r "yes" green | hi b,r
step At `git push`, `pre-push` comes first. All three are on **your** computer, and you can skip them. | q>s "" blue | hi q
step The last one is on the server. Nobody gets past it. Only if it says yes does the branch move. | s>o "yes" green | hi s,o
```

### The first one

A few lines against the wrong price. A program ends with a number, the *exit code*: 0 means "all right", everything else means "no".

```bash
mkdir ~/menu && cd ~/menu
git init -q
echo "Coffee 3.70" > menu.txt
git add . && git commit -q -m "Add the menu"
cat > .git/hooks/pre-commit <<'EOT'
#!/usr/bin/env bash
# No drink costs less than one euro.
if git show :menu.txt | grep -E ' 0\.[0-9]+$'; then
  echo "This price is too low. Is the point in the right place?"
  exit 1
fi
EOT
chmod +x .git/hooks/pre-commit
echo "Cappuccino 0.42" >> menu.txt
git add menu.txt
git commit -m "Sell cappuccino"
echo "exit code: $?"
git log --oneline
```

```text
Cappuccino 0.42
This price is too low. Is the point in the right place?
exit code: 1
667fa8e (HEAD -> main) Add the menu
```

No commit. `grep` found the line and printed it, the hook ended with 1, and Git stopped. (The pattern ` 0\.[0-9]+$` means: a space, a 0, a real dot, digits, and the end of the line. So 10.42 does not fit.) Repair it:

```bash
sed -i 's/0.42/4.40/' menu.txt
git add menu.txt
git commit -m "Sell cappuccino"
```

```text
[main e93caac] Sell cappuccino
 1 file changed, 1 insertion(+)
```

The fault with which this course began would have ended here, in half a second.

:::tip[First visit?]
Remember three names: `pre-commit` (check the content), `commit-msg` (check the message), `pre-receive` (check on the server). And one sentence: *hooks on your computer are a help, hooks on the server are a rule.*
:::

## Why this matters

The later a fault is found, the more expensive it gets. In the editor: a second. In the hook: ten seconds. In the pipeline: ten minutes, and you have already started with something else. In production: a Friday evening.

But a check that takes too long is worse than none. A team had put all tests into `pre-commit`, four minutes for each commit. After two weeks, everybody typed `--no-verify` without thinking, and so nobody noticed that also the search for passwords was skipped. A good hook is **fast**, gives a **clear** answer, and is right.

## Objectives

After this page you can:

- write a hook in any language, and find out why it does not run
- name the important hooks, with what they get and what they can prevent
- check the index and not the folder
- share hooks with a team, and explain why this never happens by itself
- write rules for the server: size, force pushes, names
- decide which check belongs where

## Prerequisites

- [References and the index](/programming/git/23-refs-and-index/), [Configuration](/programming/git/26-configuration/)
- A little shell: variables, `if`, `case`, `while read`. The [Bash course](/programming/bash/) explains it from the start.

## Mental model

Think of a restaurant. The cook tastes before the plate leaves the kitchen: quick, voluntary, very useful. At the door to the guest stands the head waiter: whatever does not look right does not get past, and it does not matter whether the cook has tasted it. You want both. Without the cook, too much comes back. Without the waiter, everything depends on the cook's mood.

| | On your computer | Pipeline | On the server |
| --- | --- | --- | --- |
| Example | `pre-commit` | GitHub Actions | `pre-receive`, ruleset |
| Can be skipped | Yes, `--no-verify` | Only with rights | No |
| How fast | Seconds | Minutes | Seconds |
| When | Before the commit | After the push | During the push |

## In depth

### The important hooks

| Hook | When | Gets | Can prevent |
| --- | --- | --- | --- |
| `pre-commit` | Before the message is written | Nothing | ✓ |
| `pre-merge-commit` | The same for a merge without a conflict | Nothing | ✓ |
| `prepare-commit-msg` | Before the editor opens | File with the message, its source | ✓ |
| `commit-msg` | After writing | File with the message | ✓ |
| `post-commit` | Afterwards | Nothing | |
| `pre-rebase` | Before a rebase | Base, branch | ✓ |
| `post-checkout` | After switching or restoring | Old hash, new hash, `1` for a branch or `0` for files. After `clone` and `worktree add`, the old hash is only zeros | |
| `post-merge` | After a merge or pull | `1` for a squash merge, otherwise `0` | |
| `pre-push` | Before sending | Name and address; the signs by input | ✓ |
| **`pre-receive`** | Server, once per push | All signs by input | ✓ everything |
| **`update`** | Server, once per sign | Name, old hash, new hash | ✓ this one |
| **`post-receive`** | Server, afterwards | All signs by input | |

A new repository contains examples:

```bash
ls .git/hooks
```

```text
applypatch-msg.sample	   pre-commit		    pre-receive.sample
commit-msg.sample	   pre-commit.sample	    prepare-commit-msg.sample
fsmonitor-watchman.sample  pre-merge-commit.sample  push-to-checkout.sample
post-update.sample	   pre-push.sample	    sendemail-validate.sample
pre-applypatch.sample	   pre-rebase.sample	    update.sample
```

With the ending `.sample`, they do nothing. Without it, and executable, they would work. (The names that are not in the table are for patches by e-mail and for special cases. You can skip them.)

:::caution[pre-commit does not see every commit]
A merge without a conflict starts `pre-merge-commit` instead. The example `pre-merge-commit.sample` calls your `pre-commit`, so remove the ending. And the commits that a rebase copies without a conflict are not checked at all. One more reason for a check on the server.
:::

A hook can be written in any language: the first line says which one. It runs in the top folder of the repository, on a server in the bare repository.

### Check the index, not the folder

The most common mistake in hooks written by oneself:

```bash
cat > .git/hooks/pre-commit <<'EOT'
#!/usr/bin/env bash
# WRONG: looks at the file in the folder
if grep -E ' 0\.[0-9]+$' menu.txt; then
  echo "This price is too low."
  exit 1
fi
EOT
echo "Tea 0.31" >> menu.txt
git add menu.txt
sed -i 's/0.31/3.10/' menu.txt
git commit -m "Sell tea"
git show HEAD:menu.txt
```

```text
[main f09b70d] Sell tea
 1 file changed, 1 insertion(+)
Coffee 3.70
Cappuccino 4.40
Tea 0.31
```

The file was corrected after `git add`, but not added again. The hook saw 3.10 in the folder, and in the commit is 0.31. So: `git show :FILE` reads the index. For tools that need real files, `git checkout-index` puts the prepared state into another folder:

```bash
cat > .git/hooks/pre-commit <<'EOT'
#!/usr/bin/env bash
# Checks the prepared scripts and the prices, as they are in the index.
set -uo pipefail
copy="$(mktemp -d)"
trap 'rm -rf "$copy"' EXIT
bad=0
while IFS= read -r -d '' file; do
  git checkout-index --prefix="$copy/" -- "$file"
  bash -n "$copy/$file" || bad=1
done < <(git diff --cached --name-only --diff-filter=ACMR -z -- '*.sh')
if git show :menu.txt 2> /dev/null | grep -E ' 0\.[0-9]+$'; then
  echo "This price is too low."
  bad=1
fi
exit "$bad"
EOT
printf 'if then\n' > new.sh
git add new.sh menu.txt
git commit -m "Add a script" 2>&1 | sed 's/tmp\.[^/]*/COPY/'
git rm -q -f new.sh
```

```text
/tmp/COPY/new.sh: line 1: syntax error near unexpected token `then'
/tmp/COPY/new.sh: line 1: `if then'
```

Step by step:

- `git diff --cached --name-only` lists only the files that are in **this** commit. So the hook stays fast, also with 50,000 files.
- `--diff-filter=ACMR` leaves out deleted ones (added, copied, modified, renamed).
- `-z` separates with a zero byte, and `read -d ''` reads it. So names with spaces work.
- `bash -n` only reads the script and reports mistakes in the grammar, without running it.
- `mktemp -d` makes a new, empty folder with a random name and prints the name. `trap 'COMMAND' EXIT` runs the command when the script ends, no matter how. So the copy is always cleaned up.
- `IFS=` and `-r` tell `read` to leave the name exactly as it is: no spaces cut off, no backslash interpreted.
- `bad=1` only remembers that something was wrong. So the hook checks **all** files and shows all mistakes at once, and only then ends with 1. This is also how **several checks** live in one hook: the price check from the beginning is back, and now it reads the index.

### Checking the message

`commit-msg` gets the **path** of a file in which the message is:

```bash
cat > .git/hooks/commit-msg <<'EOT'
#!/usr/bin/env bash
first="$(head -1 "$1")"
if [ "${#first}" -gt 72 ]; then
  echo "The first line has ${#first} characters. At most 72, please."
  exit 1
fi
case "$first" in
  fix|Fix|update|Update|wip)
    echo "\"$first\" says nothing. What is better now, and why?"
    exit 1 ;;
esac
EOT
chmod +x .git/hooks/commit-msg
git commit -m "fix"
git commit -q -m "Correct the price of tea" && git log -1 --format=%s
```

```text
"fix" says nothing. What is better now, and why?
Correct the price of tea
```

`${#first}` is the length of the first line. `case` compares it with the words between the `|`. `;;` ends this branch, and `esac` (`case` backwards) ends the whole.

The message is not lost if it is refused: it is in `.git/COMMIT_EDITMSG`. `git commit -e -F .git/COMMIT_EDITMSG` opens it again. `commit-msg` also sees the messages that Git writes itself. So let `Merge branch ...` and `Revert ...` pass. Otherwise a merge stays half finished: `git commit` with a good message ends it, `git merge --abort` takes it back.

### Before the push

`pre-push` gets one line per sign from its input: my name, my hash, the name over there, the hash over there. So "nobody pushes to `main` by mistake" needs few lines:

```bash norun
#!/usr/bin/env bash
while read -r my_ref my_hash server_ref server_hash; do
  if [ "$server_ref" = refs/heads/main ]; then
    echo "Please make a pull request instead of pushing to main."
    exit 1
  fi
done
```

### Skip, and why this is right

```bash
git commit --allow-empty --no-verify -m "wip"
git reset -q --hard HEAD~1
```

```text
[main de4c72a] wip
```

The commit with the bad message was made. (The second command takes it back again.)

`--no-verify` skips `pre-commit` and `commit-msg`. At `git push`, it skips `pre-push`. That checks can be skipped is not a hole, but intended: at three in the morning, a rescue must be possible, also if the spell checker does not like it. What must **never** happen has to be checked on the server. (Be careful with the short form `-n`: it means `--no-verify` only for `git commit`. For `git push`, `-n` is a dry run: it looks like a success, but **nothing is sent**.)

### Share hooks with a team

`.git/hooks` is not part of the content, so it is not cloned. This is on purpose: otherwise, every `git clone` would run strange programs on your computer. The usual way is a normal, committed folder, and **one** setting that everybody makes once:

```bash
mkdir .githooks
cp .git/hooks/pre-commit .git/hooks/commit-msg .githooks/
git add .githooks
git commit -q -m "Share our hooks"
git config core.hooksPath .githooks
git ls-files -s .githooks
```

```text
100755 9284fd13a39c34387d891da27f2ff7548b9e6815 0	.githooks/commit-msg
100755 17b670b4c8a640dc659e1ea0daa878b68927765c 0	.githooks/pre-commit
```

`100755` is important: only executable files are started. (On Windows: `git update-index --chmod=+x`.) From now on, Git uses **only** this folder. What is in `.git/hooks` is ignored. So a `pre-merge-commit` for the merges must be put into `.githooks`, too. Do not take the example for it: it still looks into `.git/hooks`, and finds nothing there, or an old version. Two lines are enough:

```bash norun title=".githooks/pre-merge-commit"
#!/usr/bin/env bash
exec "$(dirname "$0")/pre-commit"
```

`dirname "$0"` is the folder in which this script lies, and `exec` runs the other hook in its place.

So that nobody forgets it, the line goes into the command that everybody needs anyway, such as `make setup`. There are also tools that manage this for you:

| Tool | Special about it |
| --- | --- |
| [pre-commit](https://pre-commit.com/) | A list in `.pre-commit-config.yaml`, hundreds of ready-made checks with a fixed version, installs what it needs |
| Husky, lint-staged | For JavaScript projects, installed with `npm install` |
| Lefthook | One program without dependencies, runs checks at the same time |

This is how the list for `pre-commit` looks:

```yaml title=".pre-commit-config.yaml"
repos:
  - repo: https://github.com/koalaman/shellcheck-precommit
    rev: v0.10.0
    hooks:
      - id: shellcheck
```

One entry for each source: its address, the fixed version (`rev`), and which of its checks you want. (This one starts ShellCheck in a container. So Docker must be installed and running, otherwise every commit with a script fails.)

| You want | You type |
| --- | --- |
| Turn it on, once in each clone. If somebody forgets this, no check runs, and no message appears. It writes a small `.git/hooks/pre-commit`, so it refuses if `core.hooksPath` is set. Choose one of the two ways: `git config --unset core.hooksPath` | `pre-commit install` |
| Also checks before the push | `pre-commit install --hook-type pre-push` |
| Leave out one single check | `SKIP=shellcheck git commit ...` |
| The same list in the pipeline. Then it does not matter who has skipped something | `pre-commit run --all-files` |

If a check **repairs** a file, it reports `files were modified by this hook` and stops the commit. Look with `git diff`, then `git add`, and commit again.

You see it at work in [Python: Style and checks](/programming/python/20-style-and-checks/). What such a list can check for other languages is in [Go: code tools](/programming/go/18-code-tools/), [Rust: tools](/programming/rust/25-tools/) and [Bash: structure and style](/programming/bash/24-structure-and-style/).

For your own computer only, there is `init.templateDir`: Git copies the hooks from this folder into each **new** repository, at `init` and at `clone`. Repositories that already exist do not get them, and later changes do not arrive.

:::note[From Git 2.54: hooks in the configuration]
Since Git 2.54, a hook can also be a setting, for all your repositories at once, and with several for the same moment:

```ini
[hook "secrets"]
  event = pre-commit
  command = gitleaks protect --staged --redact
```

`git hook list pre-commit` then shows which ones would run, and `git config hook.secrets.enabled false` turns one off. (From gitleaks 8.19 on, its command is `gitleaks git --pre-commit --staged --redact`.) This was not tested here, because Ubuntu 26.04 has Git 2.53.
:::

### Hooks on the server

Here are the rules that nobody can skip. Three hooks run on the server, one after the other. Somebody pushes two branches:

```scene
title One push with two signs
p person 6,0.8 "You" "push main, offer"
r shield 34,0.8 "pre-receive" "once, all signs"
u key 62,0.8 "update" "once per sign"
o bell 92,0.8 "post-receive" "once, afterwards"
step The new objects arrive in a waiting room. Nothing is accepted yet. | p>r "main, offer" blue | hi p
step `pre-receive` runs **once** and reads both signs from its input. If it says no, **everything** is refused. | p>r "both" orange | hi r
step `update` runs **twice**, for `main` and for `offer`. It can refuse one, and accept the other. | r>u "main" orange ; r>u "offer" orange | hi u
step The signs are moved. `post-receive` runs once. It can no longer prevent anything. | u>o "done" green | hi o
```

Let us begin with `update`. It gets three values: name, old hash, new hash. Make a server and forbid force pushes to `main`:

```bash
git clone -q --bare ~/menu ~/menu.git
cat > ~/menu.git/hooks/update <<'EOT'
#!/usr/bin/env bash
ref="$1" old="$2" new="$3"
zero=0000000000000000000000000000000000000000
[ "$ref" = refs/heads/main ] || exit 0
if [ "$new" = "$zero" ]; then
  echo "main cannot be deleted."; exit 1
fi
if [ "$old" != "$zero" ] && ! git merge-base --is-ancestor "$old" "$new"; then
  echo "No force push to main, please. Use git revert."; exit 1
fi
EOT
chmod +x ~/menu.git/hooks/update
git remote add origin ~/menu.git
git commit -q --amend -m "Share all our hooks"
git push -q --force origin main
```

```text
remote: No force push to main, please. Use git revert.
remote: error: hook declined to update refs/heads/main
To /home/you/menu.git
 ! [remote rejected] main -> main (hook declined)
error: failed to push some refs to '/home/you/menu.git'
```

- The lines of the hook appear at the sender with `remote:` in front. So write for a human being: what is wrong, and what should they do instead?
- Forty zeros as the new hash mean "delete", as the old hash "new".
- The heart is one question: is the old state an ancestor of the new one? If not, something would be lost. You know this as *fast-forward*.

(For exactly this rule there are also ready-made settings: `receive.denyNonFastForwards` and `receive.denyDeletes`. But they apply to all branches.)

`pre-receive` reads all signs from its input, one per line. It is right for rules about the **content**, such as "no file larger than 5 MB":

```bash
cat > ~/menu.git/hooks/pre-receive <<'EOT'
#!/usr/bin/env bash
limit=5000000
zero=0000000000000000000000000000000000000000
while read -r old new ref; do
  [ "$new" = "$zero" ] && continue
  while read -r type size path; do
    if [ "$type" = blob ] && [ "$size" -gt "$limit" ]; then
      echo "$path has $((size / 1000000)) MB. At most 5 MB are allowed."
      echo "Large files: use Git LFS."
      exit 1
    fi
  done < <(git rev-list --objects "$new" --not --all |
    git cat-file --batch-check='%(objecttype) %(objectsize) %(rest)')
done
EOT
chmod +x ~/menu.git/hooks/pre-receive
git reset -q --hard HEAD@{1}
git switch -q -c party
head -c 9000000 /dev/zero > video.mp4
git add . && git commit -q -m "Add the video"
git push -q origin party
```

```text
remote: video.mp4 has 9 MB. At most 5 MB are allowed.
remote: Large files: use Git LFS.
To /home/you/menu.git
 ! [remote rejected] party -> party (pre-receive hook declined)
error: failed to push some refs to '/home/you/menu.git'
```

(`HEAD@{1}` takes back the changed commit from before.) `--not --all` is the trick: only objects that are **not** yet reachable from any sign on the server, so only the new ones. During the check, the new objects lie in a waiting room (*quarantine*). If the hook says no, they are thrown away, and the server stays clean.

One thing about safety: the name of a branch comes from a stranger, and may contain `;` or `$(...)`. So always write `"$ref"` in quotes, and never put it into `eval` or `sh -c`. Otherwise somebody runs commands on your server with the name of a branch.

Does your hook ask another service, for example for the number of a ticket? Then decide **before** what happens when this service is down:

| | Means | For |
| --- | --- | --- |
| *Fail closed* | If in doubt, refuse | Real safety rules |
| *Fail open* | If in doubt, accept, write it down, check later | Everything that is only useful |

In both cases: a time limit (`curl --max-time 5`), and a message that says that the **service** is down, and not that the push is wrong.

On GitHub, you cannot install programs of your own (except on GitHub Enterprise Server). There, the same rules are clicked together: *rulesets* for force pushes, names and required checks, and *push rules* for paths and sizes in some plans. GitLab has *push rules* and, on your own servers, *server hooks*.

### After the push

`post-receive` can no longer prevent anything. It is for consequences: start a build, write a message, publish. The simplest deployment in the world:

```bash
mkdir ~/www
cat > ~/menu.git/hooks/post-receive <<'EOT'
#!/usr/bin/env bash
while read -r old new ref; do
  if [ "$ref" = refs/heads/main ]; then
    git --work-tree="$HOME/www" checkout -q -f main
    echo "The website is now at $(git rev-parse --short main)."
  fi
done
EOT
chmod +x ~/menu.git/hooks/post-receive
git switch -q main
echo "Cocoa 3.90" >> menu.txt
git commit -q -am "Sell cocoa"
git push origin main
tail -1 ~/www/menu.txt
```

```text
Enumerating objects: 5, done.
Counting objects: 100% (5/5), done.
Delta compression using up to 4 threads
Compressing objects: 100% (2/2), done.
Writing objects: 100% (3/3), 314 bytes | 314.00 KiB/s, done.
Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
remote: The website is now at 4964b8e.
To /home/you/menu.git
   aaed00d..4964b8e  main -> main
Cocoa 3.90
```

The important line is `git --work-tree="$HOME/www" checkout -q -f main`. A bare repository has no folder with files. `--work-tree` lends it one, only for this command. `checkout main` then puts all files of `main` there, and removes files that were deleted in Git since the last time. `-f` overwrites what somebody changed there by hand.

This is fine for a small page. For more, there is a pipeline: with tests, a log, and a way back. And a hook must be finished quickly, because the person who pushes is waiting. Long work goes into a queue.

:::note[A hook that works with another folder]
During a hook, Git sets variables such as `GIT_INDEX_FILE`. On a server, `GIT_DIR` is `.`, and it stays so after a `cd`. Then the next `git` says `fatal: not a git repository: '.'`, although the folder is right. So first forget all these variables:

```bash norun
unset $(git rev-parse --local-env-vars)
cd /srv/www && git pull
```

`git rev-parse --local-env-vars` prints the names of all variables that belong to one repository. And if you use worktrees: they all share the hooks of the common repository. Each hook then runs in the top folder of the worktree in which you commit.
:::

## Worked example

**Problem:** "My hook does not run!" There is no error, simply nothing happens.

1. **Which folder does Git use?** `core.hooksPath` turns off `.git/hooks`, also if the folder does not exist:

   ```bash
   git config --show-origin core.hooksPath
   git rev-parse --git-path hooks
   ```

   ```text
   file:.git/config	.githooks
   .githooks
   ```

2. **Is the name right?** `pre-commit`, without an ending. `pre-commit.sh` is never called.
3. **Is it executable?** If not, Git says so, but only as a hint:

   ```bash
   chmod -x .githooks/commit-msg
   git commit --allow-empty -m "wip" 2>&1 | head -2
   ```

   ```text
   hint: The '.githooks/commit-msg' hook was ignored because it's not set as executable.
   hint: You can disable this warning with `git config set advice.ignoredHook false`.
   ```

4. **Is it called at all?** Two ways: call it alone, or let Git tell you. (The commit "wip" was made, because the check did not run. So take it back first.)

   ```bash
   chmod +x .githooks/commit-msg
   git reset -q --soft HEAD~1
   git hook run pre-commit; echo "exit code: $?"
   GIT_TRACE=1 git commit --allow-empty -m "Try the trace" 2>&1 | grep -o 'run_command: .*hooks.*' | cut -d' ' -f2-
   ```

   ```text
   exit code: 0
   GIT_EDITOR=: GIT_INDEX_FILE=.git/index .githooks/pre-commit
   GIT_EDITOR=: GIT_INDEX_FILE=.git/index .githooks/commit-msg .git/COMMIT_EDITMSG
   ```

   (`GIT_EDITOR=:` is not a printing error. `:` is a command that does nothing. With `-m`, no editor is needed.)

5. **Does it end with an error?** A hook that prints "wrong!" but ends with 0 stops nothing. The last command decides, if there is no `exit`.

## Demo lab

The files are in [`labs/programming/git/27-hooks`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/27-hooks). The script creates a server `~/hooks-lab/server.git` and your clone `~/hooks-lab/shop`:

```bash
bash ~/learn/labs/programming/git/27-hooks/setup.sh
cd ~/hooks-lab/shop
```

```text
Created /home/you/hooks-lab/server.git and /home/you/hooks-lab/shop
```

1. In the folder `.githooks`: a `pre-commit` that refuses prepared `*.sh` files with a wrong grammar, and a `commit-msg` that allows at most 72 characters in the first line.
2. Commit the folder, set `core.hooksPath`, and push.
3. On the server: no file larger than 5 MB, no force push to `main`, no deleting of `main`.
4. Run `check.sh`. Expected: `10 of 10 correct`. It tries out everything in copies, also with `--no-verify`.

<details>
<summary>Solution</summary>

All four programs are on this page. You can take them over from `~/menu`:

```bash
mkdir .githooks
cp ~/menu/.githooks/pre-commit ~/menu/.githooks/commit-msg .githooks/
git add .githooks
git commit -q -m "Share our hooks"
git config core.hooksPath .githooks
git push -q
cp ~/menu.git/hooks/update ~/menu.git/hooks/pre-receive ../server.git/hooks/
bash ~/learn/labs/programming/git/27-hooks/check.sh
```

```text
ok     both hooks are in .githooks in the commit, and executable
ok     your clone uses .githooks
ok     pre-commit refuses a script with a syntax error
ok     pre-commit looks at the index, not at the folder
ok     pre-commit lets a good script pass
ok     commit-msg refuses a first line with more than 72 characters
ok     the server refuses a file larger than 5 MB, also with --no-verify
ok     the server refuses a force push to main
ok     the server refuses to delete main
ok     the server accepts a normal push
10 of 10 correct
```

</details>

## Exercises

**Recall**

1. How does a hook tell Git to stop?
2. Why are hooks not cloned?
3. What is the difference between `pre-receive` and `update`?

**Apply**

4. Write the condition that prevents commits directly on `main`, for `pre-commit`.
5. Write a `prepare-commit-msg` that puts the ticket number from the branch name (`BC-17-new-menu`) at the end as `Refs: BC-17`. The hook gets the path of the message file as `$1`. Hint: `git interpret-trailers --in-place --trailer "KEY: VALUE" FILE` adds such a line at the end of a file. With `--if-exists doNothing`, it does not add the line a second time.
6. Test your `commit-msg` without making a commit.

**Troubleshoot**

7. A hook works in the terminal, but not in the graphical program: `node: command not found`. Why?
8. A `pre-commit` formats files with a program. Afterwards, the commit has the unformatted version, and the folder has changes. What is missing, and what is dangerous about the simple solution?
9. A `post-receive` that starts a build lets each push wait for four minutes. What do you change?

**Design**

10. Sort these checks: search for passwords, all tests, line endings, a second person has read it, format, no file above 5 MB. Where does each one belong?
11. Your team skips the hooks all the time. What do you ask yourself, and what do you do?
12. Should a hook change files, or only complain? Give reasons.

<details>
<summary>Solutions</summary>

1. With an exit code other than 0.
2. They are programs. Otherwise, a clone would run strange code.
3. `pre-receive`: once per push, reads all signs from the input, all or nothing. `update`: once per sign, with three arguments, can refuse single ones.
4. `[ "$(git branch --show-current)" = main ] && { echo "Please use a branch."; exit 1; }`, followed by `exit 0`.
5. ```bash
   ticket="$(git branch --show-current | grep -oE '^[A-Z]+-[0-9]+')"
   [ -n "$ticket" ] && git interpret-trailers --in-place --if-exists doNothing --trailer "Refs: $ticket" "$1"
   exit 0
   ```

   Why not simply `echo "Refs: ..." >> "$1"`? The hook also runs at `--amend`, and the line would stand there twice. And without an empty line before it, it would be ordinary text and no trailer. `interpret-trailers` takes care of both.
6. `echo "fix" > /tmp/m; .githooks/commit-msg /tmp/m; echo $?`
7. The graphical program does not read your shell's settings, so it has another `PATH`. Set the path in the hook, or use full paths.
8. `git add` after formatting is missing. Dangerous: it adds the **whole** file, also pieces that you had left out on purpose with `git add -p`. Tools such as `lint-staged` put the rest aside first. Or the hook only complains.
9. Only put the order into a queue or call a webhook, and end. The build runs elsewhere.
10. Passwords: `pre-commit` and server. All tests: pipeline, a quick selection in `pre-push`. Line endings: `.gitattributes`. Second person: rule of the platform. Format: `pre-commit` and pipeline. 5 MB: server, additionally `pre-commit`.
11. Are they too slow, wrong, or unclear? Measure the time, throw out what takes longer than a few seconds, repair false alarms. What is important goes into the pipeline and the server in addition.
12. Both can be justified. Formatting: change it, because there is nothing to discuss. Content: only complain, because a program should not decide what you meant. In any case, say loudly what was changed.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/27-hooks/break.sh
```

```text
Broken. The repository is /home/you/broken-hooks
```

**What Ben reports:** "I wrote a hook against prices of 0. The tea is in the commit for 0.00 anyway. No error message, nothing."

Work in `~/broken-hooks`. There is more than one fault. At the end, `git commit` must refuse `Juice 0`, also if the file in the folder was corrected after `git add`.

<details>
<summary>Hint</summary>

The five steps of the worked example show three faults. The fourth one is the most common mistake in hooks written by oneself.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-hooks
git config core.hooksPath
ls -ld .githooks .githooks/pre-commit | cut -c1-10
cat .githooks/pre-commit
```

```text
.githook
drwxr-xr-x
-rw-r--r--
#!/usr/bin/env bash
# No price may be 0.
if grep -qE ' 0(\.0+)?$' menu.txt; then
  echo "pre-commit: a price is 0"
fi
```

1. The setting says `.githook`, without the `s`. A folder that does not exist is not an error.
2. The file is not executable.
3. It complains, but does not end with an error.
4. It reads the folder instead of the index.

```bash
git config core.hooksPath .githooks
cat > .githooks/pre-commit <<'EOT'
#!/usr/bin/env bash
# No price may be 0.
if git show :menu.txt | grep -E ' 0(\.0+)?$'; then
  echo "pre-commit: this price is 0"
  exit 1
fi
EOT
chmod +x .githooks/pre-commit
sed -i 's/Tea 0.00/Tea 3.10/' menu.txt
git add . && git commit -q -m "Correct the price of tea, repair the hook"
echo "Juice 0" >> menu.txt && git add menu.txt
sed -i 's/Juice 0/Juice 3.30/' menu.txt
git commit -m "Sell juice"
git log --oneline
```

```text
Juice 0
pre-commit: this price is 0
60f6c2b (HEAD -> main) Correct the price of tea, repair the hook
9dc7b9c Sell tea
a31d45a Add the menu and a hook
```

Test every hook with something that it **must** refuse. A guard who never says no may be asleep.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? How does `pre-commit` prevent a commit?
- It deletes the files
+ It ends with an exit code other than 0
- It prints "error"
! Text alone stops nothing.

? What does `git commit --no-verify` skip?
+ `pre-commit` and `commit-msg`
- All hooks, also on the server
- The message
! On the server, it has no effect.

? Type the setting with which Git takes hooks from a committed folder.
~ core.hooksPath
! Everybody must set it once in their clone.

? Your hook checks `menu.txt` in the folder. What can go wrong?
- Nothing
+ In the commit, there can be another version than in the folder
- The hook is too fast
! Check the index, with `git show :menu.txt`.

? Which hook is right for "no force push to main, for anybody"?
- `pre-push`
+ `update` or `pre-receive` on the server
- `post-receive`
! `pre-push` can be skipped.

? Type the command that lists only the names of the prepared files.
= git diff --cached --name-only
= git diff --staged --name-only
! Then the hook checks only what is in this commit.

? In the `update` hook, the new hash consists only of zeros. What does this mean?
- The hash is damaged
+ The sign is to be deleted
- The push is empty
! Zeros as the old hash mean: a new sign.

? A hook with the name `pre-commit.sh` does not run. Why?
- It must be written in Python
+ The name must be exactly `pre-commit`
- It must be committed first
! And it must be executable.

? What is `post-receive` good for?
- Refusing pushes
+ Starting something after a successful push
- Checking messages
! It comes too late for refusing.

? How long may a `pre-commit` take?
+ A few seconds
- As long as all tests take
- That does not matter
! Otherwise, people skip it, and the important checks with it.
```

## Common mistakes

- **Relying on local hooks as a rule.** They are a service for the person who works, not a protection.
- **All tests in `pre-commit`.** Fast checks there, the rest in the pipeline.
- **Unclear messages.** "Error 1" helps nobody. Say what is wrong, where, and how to repair it.
- **Setting up a strange repository without looking.** `npm install`, `make setup` or `core.hooksPath` make strange programs run on your computer.

## In production

- **The same checks twice:** once as a hook for speed, once in the pipeline for certainty, from **one** list.
- **Hooks for infrastructure:** `terraform fmt`, `tflint`, `kubeconform` and a search for passwords are good candidates for `pre-commit`. See [Git for infrastructure](/programming/git/32-infrastructure/).
- **Hooks on your own server** belong in a repository themselves, and are delivered by a tool such as Ansible. Otherwise, nobody knows after two years why a push is refused.
- **An attack to know:** somebody who may write into `.git/hooks` on a build machine runs code with its rights. Never build strange pull requests on a machine that keeps its folders.

## Oral questions

1. *What are Git hooks, and which ones have you used?* Strong answer: programs at fixed moments, exit code; two or three with a purpose. ([The important hooks](#the-important-hooks))
2. *How do you make sure that nobody pushes passwords?* Strong answer: `pre-commit` for comfort, server or platform as a barrier, pipeline; skipping; what to do if it happens anyway. ([Skip, and why this is right](#skip-and-why-this-is-right))
3. *How do you distribute hooks to a team?* Strong answer: not cloned and why; `core.hooksPath` or a tool; setup command; executable. ([Share hooks with a team](#share-hooks-with-a-team))
4. *How do you prevent large files on your own server?* Strong answer: `pre-receive`, new objects with `--not --all`, quarantine, clear message. ([Hooks on the server](#hooks-on-the-server))
5. *What belongs into `pre-commit`, what into the pipeline?* Strong answer: fast and local against complete and binding. ([Mental model](#mental-model))

## Cheat sheet

| Task | Command |
| --- | --- |
| Where does Git look for hooks? | `git rev-parse --git-path hooks` |
| Shared folder | `git config core.hooksPath .githooks` |
| Run a hook by hand | `git hook run pre-commit` |
| Skip | `git commit --no-verify`, `git push --no-verify` |
| Prepared files | `git diff --cached --name-only --diff-filter=ACMR -z` |
| Read a prepared file | `git show :FILE` |
| Forbid force pushes, for all branches | `git config receive.denyNonFastForwards true` |
| New objects in a push | `git rev-list --objects NEW --not --all` |

## Primary sources

- [githooks](https://git-scm.com/docs/githooks), [git-hook](https://git-scm.com/docs/git-hook)
- [Pro Git: Git hooks](https://git-scm.com/book/en/v2/Customizing-Git-Git-Hooks) and [An example of an enforced policy](https://git-scm.com/book/en/v2/Customizing-Git-An-Example-Git-Enforced-Policy)
- [Highlights from Git 2.54](https://github.blog/open-source/git/highlights-from-git-2-54/), for hooks in the configuration

```next
You write hooks that say no at the right moment, and know which rules belong on the server.
The guards stand at the door. Prices of 0.42 do not get in any more, neither do party videos. On Tuesday, a commit comes through all of the checks: "Change the bank account for suppliers". Author: Mira. Mira is sitting beside you. She looks at the screen, then at you. "I did not write that."
/programming/git/28-signing/ | Signed commits and supply chain
```
