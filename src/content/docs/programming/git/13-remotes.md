---
title: Remote repositories
description: Clone, fetch, pull and push, what origin/main really is, why a push is rejected, and how to send work safely to others.
sidebar:
  label: Remote repositories
  order: 13
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 100 minutes with the lab.*

```story
Asha needs your work. You could zip the folder and send it by e-mail. Tomorrow she sends back a zip, with changes. You have changed something, too. On Friday there are `menu_final.zip`, `menu_final2.zip` and `menu_REALLY.zip`, and you are back in the café of lesson 1.
Git was made for exactly this. But one of the first things it says to you is: `! [rejected]`. You have done nothing wrong. What is Git protecting?
```

```guess
? You are in a train without internet. Which of these does **not** work?
- git log
- git commit
+ git push
- git diff with last week's version
! Your repository is complete. Only the exchange with others needs a connection.
```

## The basics first

### Everybody has everything

A **remote** is another copy of the repository, at another place: on GitHub, on a server of your company, or simply in another folder. It has a short name in your repository. The first one is usually called `origin`.

```scene
title Two people and a server
you laptop 8,0.6 "You" "a full repository"
srv server 50,0.6 "origin" "a full repository"
len laptop 92,0.6 "Lena" "a full repository"
step You commit. Nobody else sees it. A commit stays on your own computer. | you>srv "not yet" gray | hi you
step `git push` sends your commits to the server. | you>srv "push" green | hi srv
step Lena does not notice it yet. Git never sends anything to her by itself. | srv>len "not yet" gray | hi len
step When she runs `git fetch`, she gets the new commits. | srv>len "fetch" blue | hi len
```

There is no automatic connection. Git exchanges data only in the moment when you say it.

### Try it without the internet

A folder can be a server, too. This has the advantage that you can look at both sides:

```bash
mkdir ~/exchange
cd ~/exchange
git init --bare server.git
```

```text
Initialized empty Git repository in /home/you/exchange/server.git/
```

`--bare` makes a repository **without a working tree**: only the archive, no files to edit. Nobody works in it. It only takes commits and gives them out. Every repository on GitHub is like this. The name ends with `.git` by custom.

Now get your copy with `git clone`:

```bash
git clone server.git you
cd you
echo "Coffee 3.50" > menu.txt
git add .
git commit -q -m "Add the menu"
git push
```

```text
Cloning into 'you'...
warning: You appear to have cloned an empty repository.
done.
Enumerating objects: 3, done.
Counting objects: 100% (3/3), done.
Writing objects: 100% (3/3), 216 bytes | 216.00 KiB/s, done.
Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
To /home/you/exchange/server.git
 * [new branch]      main -> main
```

The warning only says that there is nothing in it yet. Then comes the report of the push. You will see these lines often, so read them once:

| Line | What it says |
| --- | --- |
| `Enumerating`, `Counting objects: 3` | Git looks for what the other side does not have: here one commit, one folder list and one file |
| `Compressing`, `Delta compression` | It makes them smaller (only with more than one object to compress) |
| `Writing objects: 3/3, 216 bytes` | It sends them |
| `Total 3 (delta 0), reused 0, pack-reused 0` | Statistics for experts. You may skip this line |
| `To .../server.git` | The address |
| `[new branch] main -> main` | The important line: your `main` is new over there, and is also called `main` |
| `Receiving` or `Unpacking objects: 100% (3/3)` | When you get something: Git stores it |
| `From .../server.git` | The address, when you get something |

`100% (3/3)` means "three of three", then come the size and the speed.

Lines with `remote:` in front come from the other side.

Two things about `clone`. It never writes into a folder that has content: `fatal: destination path 'you' already exists and is not an empty directory`. So nothing is overwritten. Look what is in there, perhaps an older clone with work of yours, or give a second name: `git clone server.git you2`. And the button "Download ZIP" on GitHub is **not** a clone. You get the files of one moment, without `.git`: no history, no pull, no push.

Lena clones it, too:

```bash
cd ~/exchange
git clone -q server.git lena
cd lena
git config user.name "Lena"
git config user.email "lena@example.com"
cat menu.txt
git remote -v
```

```text
Coffee 3.50
origin	/home/you/exchange/server.git (fetch)
origin	/home/you/exchange/server.git (push)
```

(`git config` **without** `--global` counts only for this one repository, and here it wins over the global setting. You need it because you play two people on one computer.) She has everything, with the whole history. `clone` has done four things: made a folder, copied the archive, noted the address as `origin`, and checked out the main branch. `git remote -v` shows the address, once for getting (`fetch`) and once for sending (`push`).

### Get and send

Lena sells tea now:

```bash
echo "Tea 2.90" >> menu.txt
git commit -q -am "Sell tea"
git push -q
cd ~/exchange/you
git pull
cat menu.txt
```

```text
remote: Enumerating objects: 5, done.
remote: Counting objects: 100% (5/5), done.
remote: Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
Unpacking objects: 100% (3/3), 236 bytes | 236.00 KiB/s, done.
From /home/you/exchange/server
   8431215..edc054b  main       -> origin/main
Updating 8431215..edc054b
Fast-forward
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
Coffee 3.50
Tea 2.90
```

| Command | In plain words |
| --- | --- |
| `git clone ADDRESS` | Give me everything, for the first time |
| `git push` | Send my new commits |
| `git fetch` | Get the new commits, but do not touch my files |
| `git pull` | `fetch`, and then take them into my branch |

:::tip[First visit?]
`clone`, `pull` in the morning, `push` in the evening. Read also [Why was my push rejected?](#why-was-my-push-rejected), because it will happen to you this week.
:::

## Why this matters

A developer sees `! [rejected]` before a release, in a hurry. An old forum answer says: "use `git push --force`". It works, the message is gone. So are eleven commits of three colleagues.

Nobody notices it for two days, because everyone still has the old state on their own computer. Then someone clones the repository again, for the release, and builds a version without the security fix that everybody had seen on Tuesday.

The message was not an obstacle. It said: "there is something here that you don't know." After this page, you can read it, and you know the one safe answer.

## Objectives

After this page you can:

- explain what `main`, `origin/main` and the `main` on the server are, and when each one moves
- work with `clone`, `fetch`, `pull` and `push`, and choose how `pull` joins
- solve a rejected push without destroying anything
- create, follow, delete and tidy up branches on the server
- read a refspec, and work with several remotes

## Prerequisites

- [Branches](/programming/git/07-branches/), [Merging](/programming/git/08-merging/)
- [Rebase](/programming/git/11-rebase/), for `pull --rebase` and `--force-with-lease`

## Mental model

```mermaid
flowchart LR
  subgraph Your computer
    M["main<br/>your sign"]
    O["origin/main<br/>your note: there it was,<br/>when I last looked"]
  end
  subgraph Server
    S["main<br/>the real one"]
  end
  S -->|"fetch updates the note"| O
  O -->|"merge or rebase"| M
  M -->|"push"| S
```

There are **three** signs with nearly the same name. `origin/main` is not the server. It is a **note** in your repository: "when I last looked, `main` on `origin` stood here". Like the price of milk that you remember: it was right when you were in the shop.

This one idea explains most riddles: "Git says I am up to date, but Lena has pushed!" Git has compared with the note. Run `fetch`, then the note is fresh.

## In depth

### See the difference

Lena pushes something, and you ask Git before and after a `fetch`:

```bash
cd ~/exchange/lena
echo "Cocoa 3.90" >> menu.txt
git commit -q -am "Sell cocoa"
git push -q
cd ~/exchange/you
git status
```

```text
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
```

"Up to date" is not true. Now look freshly:

```bash
git fetch
git status
git log --oneline main..origin/main
git diff main origin/main
```

```text
remote: Enumerating objects: 5, done.
remote: Counting objects: 100% (5/5), done.
remote: Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
Unpacking objects: 100% (3/3), 245 bytes | 245.00 KiB/s, done.
From /home/you/exchange/server
   edc054b..91a421d  main       -> origin/main
On branch main
Your branch is behind 'origin/main' by 1 commit, and can be fast-forwarded.
  (use "git pull" to update your local branch)

nothing to commit, working tree clean
91a421d (origin/main, origin/HEAD) Sell cocoa
diff --git a/menu.txt b/menu.txt
index 964090b..3a299b5 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,2 +1,3 @@
 Coffee 3.50
 Tea 2.90
+Cocoa 3.90
```

(`origin/HEAD` is one more note: which branch is the main one over there.) The line `d..e  main -> origin/main` says: the note has moved from the first to the second commit. Your files are unchanged. So you can read first what is coming, and decide then. `main..origin/main` is what they have and you do not. The other way round, `origin/main..main`, is what you have not sent yet. Only the two numbers: `git rev-list --left-right --count origin/main...main` prints first what you are missing, then what you have not sent.

`behind by 1 commit` means: they have one more. `ahead` means: you have more. Both together is **diverged**.

```bash
git merge
```

```text
Updating edc054b..91a421d
Fast-forward
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
```

Without a name, `git merge` takes the branch that `main` follows. This is what `git pull` does in one step.

### Which branch follows which?

The connection between `main` and `origin/main` is called **upstream**. `clone` has set it for `main`. For a new branch, you do it with the first push:

```bash
git switch -q -c terrace
echo "Terrace: 6 tables" > terrace.txt
git add . && git commit -q -m "Plan the terrace"
git push
```

```text
fatal: The current branch terrace has no upstream branch.
To push the current branch and set the remote as upstream, use

    git push --set-upstream origin terrace

To have this happen automatically for branches without a tracking
upstream, see 'push.autoSetupRemote' in 'git help config'.
```

Git does not guess where it should go. It tells you the right command. `-u` is short for `--set-upstream`:

```bash
git push -u origin terrace
git branch -vv
```

```text
Enumerating objects: 4, done.
Counting objects: 100% (4/4), done.
Delta compression using up to 4 threads
Compressing objects: 100% (2/2), done.
Writing objects: 100% (3/3), 288 bytes | 288.00 KiB/s, done.
Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
To /home/you/exchange/server.git
 * [new branch]      terrace -> terrace
branch 'terrace' set up to track 'origin/terrace'.
  main    91a421d [origin/main] Sell cocoa
* terrace 4bff2d3 [origin/terrace] Plan the terrace
```

(From here on, this page leaves out the progress lines, from "Enumerating" to "Total" and "Unpacking". On your screen, they still come.)

In square brackets, you see what each branch follows. After the next `fetch`, it also says how far apart they are, for example `[origin/main: ahead 1, behind 2]`.

**From now on, `git push` and `git pull` are enough on this branch.**

| Command | What it sends |
| --- | --- |
| `git push` | Only the present branch |
| `git push --all` | **All** of yours, also the private ones |
| `git push --dry-run` | Nothing. It only says what would happen |

If you never want to type `-u` again: `git config --global push.autoSetupRemote true`.

Lena gets the branch like this:

```bash
cd ~/exchange/lena
git fetch
git switch terrace
```

```text
From /home/you/exchange/server
 * [new branch]      terrace    -> origin/terrace
branch 'terrace' set up to track 'origin/terrace'.
Switched to a new branch 'terrace'
```

There is no local `terrace` at her place, but exactly one remote has one. So `switch` makes a local branch that follows it.

- `git switch origin/terrace` is refused: `a branch is expected, got remote branch 'origin/terrace'`. A note is not a branch on which one can work. Leave out `origin/`. (Only looking: `git switch --detach origin/terrace`.)
- If **two** remotes have a `terrace`, Git does not guess: `git switch --track origin/terrace` names one. `git config checkout.defaultRemote origin` answers it for always.
- You are on another branch and only want a fresh `main`? `git fetch origin main:main` moves it forwards, without a switch. Git refuses if you are standing on `main`, or if it would not be a move forwards.

### Why was my push rejected?

You and Lena both make a commit on `main`. She is faster:

```bash
git switch -q main
echo "Water 2.00" >> menu.txt
git commit -q -am "Sell water"
git push -q
cd ~/exchange/you
git switch -q main
echo "Monday 7-19" > hours.txt
git add . && git commit -q -m "Add the opening hours"
git push
```

```text
To /home/you/exchange/server.git
 ! [rejected]        main -> main (fetch first)
error: failed to push some refs to '/home/you/exchange/server.git'
hint: Updates were rejected because the remote contains work that you do not
hint: have locally. This is usually caused by another repository pushing to
hint: the same ref. If you want to integrate the remote changes, use
hint: 'git pull' before pushing again.
hint: See the 'Note about fast-forwards' in 'git push --help' for details.
```

Read it slowly. Nothing is broken. The server says: "I have commits that you do not know. If I put my sign on your commit, they would be lost."

```scene
title Why the server says no
a tower 8,0.9 "Cocoa" "both know it"
w tower 50,0.2 "Water" "from Lena"
h tower 50,1.7 "Hours" "from you"
s passport 92,0.2 "main" "on the server"
step Lena was first. The server's `main` stands on her commit. | a>w "" blue ; s>w "" green | hi w,s
step You push. If the sign went to your commit, nothing would lead to the water any more. | a>w "" gray ; a>h "" orange ; s>h "" red | hi h
step So get her commit first, and put yours on top. Then the sign only moves forwards. | a>w "" blue ; w>h "" green | hi h
```

(`fetch first` means: I have something that you have not even fetched. If you have fetched already, but not joined, the same refusal says `non-fast-forward`.)

A normal push works only if the sign on the server can move **forwards**, a fast-forward, as you know it from [Merging](/programming/git/08-merging/). The answer is always: get, join, push again.

```bash
git pull
```

```text
From /home/you/exchange/server
   91a421d..1c606e2  main       -> origin/main
hint: You have divergent branches and need to specify how to reconcile them.
hint: You can do so by running one of the following commands sometime before
hint: your next pull:
hint:
hint:   git config pull.rebase false  # merge
hint:   git config pull.rebase true   # rebase
hint:   git config pull.ff only       # fast-forward only
hint:
hint: You can replace "git config" with "git config --global" to set a default
hint: preference for all repositories. You can also pass --rebase, --no-rebase,
hint: or --ff-only on the command line to override the configured default per
hint: invocation.
fatal: Need to specify how to reconcile divergent branches.
```

Git does not know **how** you want to join them, and asks you. You know both ways:

| Setting | `git pull` does | Result |
| --- | --- | --- |
| `pull.rebase true` | `fetch`, then `rebase` | Your commits go on top. A straight line |
| `pull.rebase false` | `fetch`, then `merge` | A merge commit "Merge branch 'main' of ..." |
| `pull.ff only` | `fetch`, and it only moves forwards | If both have something new, it stops and you decide |

For your own commits that nobody has seen, rebase is the clean way:

```bash
git config --global pull.rebase true
git pull
git push
git log --oneline --graph
```

```text
Successfully rebased and updated refs/heads/main.
To /home/you/exchange/server.git
   1c606e2..2986224  main -> main
* 2986224 (HEAD -> main, origin/main, origin/HEAD) Add the opening hours
* 1c606e2 Sell water
* 91a421d Sell cocoa
* edc054b Sell tea
* 8431215 Add the menu
```

If there is a conflict, you solve it as in [Conflicts](/programming/git/09-conflicts/), with `git rebase --continue` at the end.

Did somebody replace commits on the server in the meantime (see the next part)? `git pull --rebase` looks into the diary of `origin/BRANCH` for this: commits that stood on the server before, and were replaced there, are not taken for yours. A fresh clone has no such diary. There, the old commits can come back as conflicts.

### Force, if it must be

After a rebase of **your own** branch, the server's sign cannot move forwards, because your commits have new hashes. Then you need force. There are two sorts:

- `git push --force`: "Put the sign here, whatever is there."
- `git push --force-with-lease`: "Put the sign here, **if it is still where my note says**. Otherwise stop."

Look at the difference. You both work on `terrace`, and Lena has just pushed:

```bash
cd ~/exchange/lena
git switch -q terrace
echo "Two umbrellas" >> terrace.txt
git commit -q -am "Buy umbrellas"
git push -q
cd ~/exchange/you
git switch -q terrace
git commit -q --amend -m "Plan the terrace with 6 tables"
git push --force-with-lease
```

```text
To /home/you/exchange/server.git
 ! [rejected]        terrace -> terrace (stale info)
error: failed to push some refs to '/home/you/exchange/server.git'
```

`stale info`: your note is old, there is something new. With `--force`, Lena's umbrellas would be gone.

:::danger[A trap: fetch before the push]
If you run `git fetch` first, or your editor does it in the background, the note is fresh, and `--force-with-lease` lets you through, although you have never looked at Lena's commit. Add `--force-if-includes`: then Git also checks that you have really taken in what is there. You can turn it on for always: `git config --global push.useForceIfIncludes true`. In a script, say the expected hash yourself: `git push --force-with-lease=terrace:HASH origin terrace`. Then it does not matter who has fetched what.
:::

Take her work in, then it goes without any force problem:

```bash
git pull -q --rebase
git log --oneline -3
git push -q
```

```text
hint: use --reapply-cherry-picks to include skipped commits
hint: Disable this message with "git config set advice.skippedCherryPicks false"
3712cc0 (HEAD -> terrace, origin/terrace) Buy umbrellas
4bff2d3 Plan the terrace
91a421d Sell cocoa
```

Is "Plan the terrace" in there twice now, once with the old and once with the new message? No. Git noticed that both have the same change and skipped yours (this is the `hint` about skipped commits). Your better message is gone. That is a small price, compared with Lena's umbrellas.

On `main`, the server should forbid force. GitLab does this by itself for the main branch. On GitHub, and on a plain Git server, you must switch it on. The page about [pull requests](/programming/git/15-pull-requests/) shows how.

### Delete branches, and tidy up the notes

A branch on the server is deleted from your computer:

```bash
git switch -q main
git merge -q --no-edit terrace
git push -q
git push origin --delete terrace
git branch -d terrace
```

```text
To /home/you/exchange/server.git
 - [deleted]         terrace
Deleted branch terrace (was 3712cc0).
```

Lena still has the note:

```bash
cd ~/exchange/lena
git switch -q main
git branch -r
git fetch --prune
git pull -q
git branch -vv
```

```text
  origin/HEAD -> origin/main
  origin/main
  origin/terrace
From /home/you/exchange/server
 - [deleted]         (none)     -> origin/terrace
   1c606e2..b463f15  main       -> origin/main
* main    b463f15 [origin/main] Merge branch 'terrace'
  terrace 3712cc0 [origin/terrace: gone] Buy umbrellas
```

`-r` shows only the notes (**r**emote-tracking branches). `--prune` deletes notes for branches that no longer exist over there. Her own `terrace` stays, marked with `gone`. She can delete it with `git branch -d terrace`. Put `git config --global fetch.prune true` into your settings, so that it happens by itself.

Somebody who wants to look first: `git fetch --prune --dry-run` only says which notes would go. This can matter, because an old note is sometimes the last sign that leads to a commit.

One note is never updated by itself: `origin/HEAD`, the main branch over there. If the server changes from `master` to `main`, ask once: `git remote set-head origin -a`.

One message when you delete a branch **here**: `warning: deleting branch 'milk' that has been merged to 'refs/remotes/origin/milk', but not yet merged to HEAD`: `-d` compares with the branch on the server, if there is one. It was pushed, so nothing is lost, and Git deletes it. But it is **not** in `main` yet.

<details>
<summary>From `master` to `main`</summary>

Older repositories have a first branch `master`. Renaming it is one command, but the world around it must follow: the default branch and the protection rules on the server, pipelines, deploy scripts, links, open pull requests. Then everybody does this once in their clone:

```bash norun
git branch -m master main
git fetch --prune
git branch -u origin/main main
git remote set-head origin -a
```

`-u` says to which branch of the server `main` belongs now. `set-head -a` asks the server which one its default branch is.

</details>

### The rule behind it: refspecs

How does Git know that `main` over there is called `origin/main` here? It is written in the settings of the repository. Here are Lena's:

```bash
cat .git/config
```

```text
[core]
	repositoryformatversion = 0
	filemode = true
	bare = false
	logallrefupdates = true
[remote "origin"]
	url = /home/you/exchange/server.git
	fetch = +refs/heads/*:refs/remotes/origin/*
[branch "main"]
	remote = origin
	merge = refs/heads/main
[user]
	name = Lena
	email = lena@example.com
[branch "terrace"]
	remote = origin
	merge = refs/heads/terrace
```

`[core]` has basic settings that Git has written itself. `bare = false` means: there is a working directory. You can ignore the rest.

The line `fetch = +refs/heads/*:refs/remotes/origin/*` is a **refspec**, a translation rule. Read it like this:

```boxes
title The parts of a refspec
row The whole rule
seg + | also if it does not move forwards | red
seg refs/heads/* | from: all branches over there | blue
seg refs/remotes/origin/* | to: your notes here | green
```

`refs/heads/main` is the long name of the branch `main`. The parts `[branch "main"]` below are the upstream: `main` belongs to `origin`, and there to `refs/heads/main`.

You need not open the file to read or change this rule:

- `git config --get-all remote.origin.fetch` prints it. (`--get-all`, because a remote can have several.)
- `git remote set-branches origin '*'` writes the usual rule "all branches". With a name instead of the `*`, only this branch is fetched. `git clone --single-branch` and `git clone --depth 1` make such a narrow rule by themselves.

<details>
<summary>For later: leave out branches, or clone one exact place</summary>

| You want | Do this |
| --- | --- |
| Leave out the hundred branches of a robot | A second line in the configuration, with `^` in front: `fetch = ^refs/heads/bot/*`. Git uses **all** of these lines, not only the last one, as with other settings |
| Clone and open another branch, or a tag | `git clone -b NAME ADDRESS`. A hash does not work here: `Remote branch ... not found` |
| Open one exact commit | Clone, then `git switch --detach HASH`. Newer versions: `git clone --revision=HASH ADDRESS` |

</details>

With this, you also understand some strange commands:

| Command | Meaning |
| --- | --- |
| `git push origin main` | Short for `main:main` |
| `git push origin fix:hotfix` | My `fix` should be called `hotfix` over there |
| `git push origin :fix` | "Nothing" to `fix`: the old way to delete |
| `git fetch origin pull/42/head:pr-42` | GitHub: get pull request 42 as the branch `pr-42` |

### Several remotes

You can have as many as you like: the original project and your own copy, or two servers.

```bash
cd ~/exchange
git init -q --bare backup.git
cd you
git remote add backup ../backup.git
git push -q backup main
git remote -v
git ls-remote backup
```

```text
backup	../backup.git (fetch)
backup	../backup.git (push)
origin	/home/you/exchange/server.git (fetch)
origin	/home/you/exchange/server.git (push)
b463f1589d181f5fb7e3b8a9163dfd93183f80d3	HEAD
b463f1589d181f5fb7e3b8a9163dfd93183f80d3	refs/heads/main
```

`git ls-remote` asks a server directly which branches and tags it has, without fetching anything. You see the full hash and the long name. `HEAD` is the main branch of that server. It is also the fastest test of address and access.

| Task | Command |
| --- | --- |
| Print only the address | `git remote get-url origin` |
| Change the address | `git remote set-url origin ADDRESS` |
| Another name. The notes and the upstream settings move along | `git remote rename origin old` |
| Remove. Its notes and the upstream settings go with it, your own branches stay | `git remote remove backup` |
| Another address only for the push | `git remote set-url --push origin ADDRESS` |
| Everything about one remote | `git remote show origin` |
| Get from all | `git fetch --all` |

### The forms of an address

| Form | Example | Comes with |
| --- | --- | --- |
| HTTPS | `https://github.com/OWNER/REPO.git` | A token as the password |
| SSH, short | `git@github.com:OWNER/REPO.git` | An SSH key |
| SSH, long | `ssh://git@example.com:2222/srv/menu.git` | The same, also with a port |
| Path | `/srv/menu.git` or `../server.git` | File permissions |

How you prove who you are is the subject of the [next lesson](/programming/git/14-authentication/).

### No network at all: a bundle

Some servers must have no connection to anything. Git can pack a repository into **one file**, for a USB stick:

```bash
git bundle create /tmp/menu.bundle main
git clone -q -b main /tmp/menu.bundle ~/exchange/island
git -C ~/exchange/island log --oneline -2
```

```text
b463f15 (HEAD -> main, origin/main) Merge branch 'terrace'
3712cc0 Buy umbrellas
```

`-b main` names the branch that shall be checked out. A bundle with only one branch does not say which one is the main one, so tell it.

The file is a remote like any other: you can clone from it and fetch from it. After a month, you do not need to carry everything again. `OLD..main` packs only what came after `OLD`, the last commit that is already on the island:

```bash
echo "Cookie 1.90" >> menu.txt
git commit -q -am "Sell cookies"
git bundle create -q /tmp/new.bundle HEAD~1..main
git -C ~/exchange/island pull /tmp/new.bundle main
```

```text
From /tmp/new.bundle
 * branch            main       -> FETCH_HEAD
Updating b463f15..37fb2d9
Fast-forward
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
```

(`pull` with the name of the file and the branch, because this file is not the `origin` of the island.) For the same reason, the note `origin/main` of the island does not move. Git writes the result on a scratch paper with the name `FETCH_HEAD`: "what the last fetch has brought". `git -C FOLDER` runs a command in another folder.

## Worked example

**Problem:** Lena says: "I pushed the new cake an hour ago. You say it is not there. One of us is wrong."

This is what Lena has done, an hour ago. Play her part first:

```bash
cd ~/exchange/lena
git switch -q -c cake
echo "Cake 3.80" >> menu.txt
git commit -q -am "Sell cake"
git push -q -u origin cake
git switch -q main
```

Now you are you again, and you know nothing about it:

1. **What do I see?** Refresh the notes first, otherwise you argue about old news:

   ```bash
   cd ~/exchange/you
   git fetch
   git log --oneline main..origin/main
   ```

   ```text
   From /home/you/exchange/server
    * [new branch]      cake       -> origin/cake
   ```

   On `main`, there is nothing new. But `fetch` reports a new branch.

2. **Ask the server itself**, not the notes:

   ```bash
   git ls-remote origin
   ```

   ```text
   b463f1589d181f5fb7e3b8a9163dfd93183f80d3	HEAD
   db3d169b5a74f01310be5b224c00253eafb2d51c	refs/heads/cake
   b463f1589d181f5fb7e3b8a9163dfd93183f80d3	refs/heads/main
   ```

3. **What is the newest commit on each branch?**

   ```bash
   git branch -r --format='%(refname:short) | %(authorname) | %(subject)'
   ```

   ```text
   backup/main | You | Merge branch 'terrace'
   origin | You | Merge branch 'terrace'
   origin/cake | Lena | Sell cake
   origin/main | You | Merge branch 'terrace'
   ```

`%(...)` are placeholders: name, author and subject of the last commit. (The short name `origin` alone is `origin/HEAD`, the main branch.) There it is: `origin/cake`, from Lena. (If the commit you look for is not the newest one, ask `git branch -r --contains HASH`, as you know it from [Branches](/programming/git/07-branches/).)

Both were right. She has pushed, but to the branch `cake`, not to `main`. The three questions are always the same: *Is my note fresh? What does the server say? On which branch is it?*

## Demo lab

The files are in [`labs/programming/git/13-remotes`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/13-remotes). The script creates a server and Lena's clone in `~/remote-lab`:

```bash
bash ~/learn/labs/programming/git/13-remotes/setup.sh
cd ~/remote-lab
```

```text
Created /home/you/remote-lab with server.git and lena
```

1. Clone `server.git` into the folder `you`.
2. On `main`, change the coffee to `3.70` and commit. Do not push yet.
3. Make a branch `terrace` from `origin/main`, with a file `terrace.txt`, commit, and push it so that it follows the server.
4. Let Lena work: `bash ~/learn/labs/programming/git/13-remotes/lena-pushes.sh`
5. Push your `main`. It is rejected. Solve it so that `main` is a straight line.
6. Delete the branch `old-idea` on the server.
7. Run `check.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash
git clone -q server.git you
cd you
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
git commit -q -am "Raise the coffee price"
git switch -q -c terrace origin/main
echo "6 tables" > terrace.txt
git add . && git commit -q -m "Plan the terrace"
git push -q -u origin terrace
bash ~/learn/labs/programming/git/13-remotes/lena-pushes.sh
git switch -q main
git push -q
git pull -q --rebase
git push -q
git push -q origin --delete old-idea
git log --oneline --graph main
bash ~/learn/labs/programming/git/13-remotes/check.sh
```

```text
Lena has pushed the opening hours to main.
To /home/you/remote-lab/server.git
 ! [rejected]        main -> main (fetch first)
error: failed to push some refs to '/home/you/remote-lab/server.git'
hint: Updates were rejected because the remote contains work that you do not
hint: have locally. This is usually caused by another repository pushing to
hint: the same ref. If you want to integrate the remote changes, use
hint: 'git pull' before pushing again.
hint: See the 'Note about fast-forwards' in 'git push --help' for details.
* bd45923 (HEAD -> main, origin/main, origin/HEAD) Raise the coffee price
* ce72297 Add the opening hours
* 9241bb8 Add the menu
ok     the server has Lena's hours and your coffee price on main
ok     main on the server is a straight line
ok     the branch terrace is on the server
ok     your terrace follows origin/terrace
ok     old-idea is gone, on the server and in your clone
ok     your main and the main of the server are the same
6 of 6 correct
```

A branch that begins at `origin/main` follows `origin/main` at first. The `-u` in the push corrects this: now it follows `origin/terrace`.

</details>

## Exercises

**Recall**

1. What is `origin/main`, and when does it move?
2. What is the difference between `fetch` and `pull`?
3. What does a bare repository not have?

**Apply**

4. Show which commits you have made on `main` but not sent yet.
5. Push the branch `fix` for the first time, so that later a plain `git push` is enough.
6. The company moves to a new server. Change the address of `origin`, and test it without fetching anything.

**Troubleshoot**

7. `git status` says "up to date with origin/main", but Lena has pushed ten minutes ago. Explain.
8. `git push` says `non-fast-forward`. A colleague advises `--force`. What do you do?
9. `git branch -a` shows 60 branches of colleagues. On GitHub, there are 5. Why?

**Design**

10. Your team argues about `pull.rebase`: true or false? Give a recommendation with reasons.
11. A server without network access needs new versions regularly. How do you bring them there, and how do you make the second delivery small?
12. Is a clone on your laptop a backup of the server? What is missing?

<details>
<summary>Solutions</summary>

1. A note in your own repository about where `main` was on `origin`. It moves with `fetch`, `pull`, and after your own successful `push`.
2. `fetch` only gets commits and refreshes the notes. `pull` also joins them into your current branch and changes files.
3. A working tree, so no files to edit.
4. `git log --oneline origin/main..main`
5. `git push -u origin fix`
6. `git remote set-url origin NEW-ADDRESS`, then `git ls-remote origin`.
7. The comparison uses the note, which is older than ten minutes. After `git fetch`, it says "behind".
8. Not follow it. `git pull --rebase`, look at what came, push again. Force only on your own branch after a rebase, and with `--force-with-lease`.
9. The notes of deleted branches stay. `git fetch --prune` removes them.
10. For example `true`: no meaningless "Merge branch 'main' of ..." commits, and your own unpublished commits may be moved. Or `pull.ff only`, if people should decide each time. Important is that all use the same.
11. With `git bundle`. For the second time only the new part: `git bundle create new.bundle LAST..main`, where `LAST` is the commit that is already there. Over there: `git pull FILE main`.
12. Partly. It has the history of all branches as notes, but not the pull requests, issues, settings and permissions of the server, and nobody checks that it is fresh. For a backup: `git clone --mirror`, regularly, and test restoring it.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/13-remotes/break.sh
```

```text
Broken. Lena's clone is /home/you/broken-remote/lena
```

**What Lena reports:** "Ben has pushed the branch `harbour-menu`. He sees it on the server. I have run `git fetch` ten times, and it is not there. My colleague says: clone again. But I want to know why!"

Work in `~/broken-remote/lena`. Get the branch without cloning again, and so that all future branches come, too.

<details>
<summary>Hint</summary>

Ask the server directly. If it knows the branch, then the question is: which rule tells `fetch` what to bring?

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-remote/lena
git fetch
git branch -r
git ls-remote --heads origin
git config --get-all remote.origin.fetch
```

```text
  origin/HEAD -> origin/main
  origin/main
ed145a2496190c142b1f40c127b1aa9e89c826a3	refs/heads/harbour-menu
5d8a45913f2f7862f3ccbb12fa39054e7d8e840e	refs/heads/main
+refs/heads/main:refs/remotes/origin/main
```

The server has the branch. The refspec is the cause: it gets **only `main`**, not `refs/heads/*`. The clone was made with `--single-branch` (`--depth 1` does the same). Correct the rule:

```bash
git remote set-branches origin '*'
git config --get-all remote.origin.fetch
git fetch
git switch harbour-menu
cat menu.txt
```

```text
+refs/heads/*:refs/remotes/origin/*
From /home/you/broken-remote/server
 * [new branch]      harbour-menu -> origin/harbour-menu
branch 'harbour-menu' set up to track 'origin/harbour-menu'.
Switched to a new branch 'harbour-menu'
Coffee 3.50
Fish roll 5.90
```

You will meet this in build systems, which clone as little as possible to be fast.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is `origin/main`?
- The branch on the server
+ A note in your repository: where `main` was on the server when you last looked
- Another name for your `main`
! It moves with fetch, pull and your own push.

? Which command gets new commits without changing your files?
= git fetch
! `git pull` would also join them.

? Your push is rejected as `non-fast-forward`. What is the right first reaction?
- `git push --force`
- Clone the repository again
+ Get the other commits and join them, then push again
! There is something on the server that you do not have.

? What is a bare repository?
- A repository without commits
+ A repository without a working tree
- A repository without branches
! Servers use it, because nobody edits files there.

? Type the command that pushes the new branch `fix` to `origin` and sets the upstream.
= git push -u origin fix
= git push --set-upstream origin fix
! Afterwards, `git push` is enough.

? What does `--force-with-lease` check?
- Whether you are allowed to push
+ Whether the branch on the server is still where your note says
- Whether there are conflicts
! If somebody has pushed meanwhile, it stops.

? `git status` says "Your branch is behind 'origin/main' by 3 commits". What does it mean?
+ They have three commits that you do not have in `main`
- You have three commits to push
- Three files are different
! `ahead` is the other direction.

? Type the option of `git fetch` that removes notes for deleted branches.
~ --prune
~ -p
! Or set `fetch.prune` to true.

? What does `git pull` do with `pull.rebase true`?
- It throws your commits away
+ It fetches, then puts your own commits on top of the new ones
- It fetches and makes a merge commit
! A straight line, without a merge commit.

? What does `git push origin --delete old` delete?
- Your local branch `old`
+ The branch `old` on the server
- Both
! Your own one needs `git branch -d old`.
```

## Common mistakes

- **Believing the note.** "Up to date" means: compared with the last `fetch`.
- **`--force` as the answer to `rejected`.** Force is for your own rebased branch, never for a branch that others use.
- **`git pull` with half-finished work.** Commit or stash first, then you can always go back.
- **Working for a week and then pushing.** A commit that exists only on your laptop is lost with your laptop. Push your branch every evening, also when it is not finished.
- **Pushing into a repository with a working tree.** Git refuses it (`refusing to update checked out branch`). The branch would move, but the files and the index over there would stay as they are. For the next person on that computer, `git status` would then look as if they had taken your work back. The line that you see is `[remote rejected] main -> main (branch is currently checked out)`. Servers need `--bare`. (`receive.denyCurrentBranch updateInstead` allows it: the files are changed, too, but only if the folder there is clean.)

## In production

- **Mirrors:** `git clone --mirror` and `git push --mirror` copy all branches and tags exactly. Good for backups and for moving to another server. A mirror has the rule `+refs/*:refs/*`, so a `git remote update` every night brings it up to date. **Not** `git clone --bare`: this one writes no `fetch` line at all. A nightly `git fetch` in it ends without an error and changes no branch, and one day you notice that your "backup" is a year old. Careful: `--mirror` also deletes on the other side.
- **Build systems** clone with `--depth 1`, only the last commit. Then `git describe` and `git merge-base` do not work as expected. [Large repositories](/programming/git/30-large-repositories/) explains the choices.
- **Do not use `git pull` on production servers** to deliver software. Local changes, conflicts and a visible `.git` folder are the usual accidents. Build a package once, and deliver that.
- **Go modules, Python packages and Rust crates** can be fetched directly from Git addresses. Then a moved branch changes your build. Use tags or hashes: [Tags and releases](/programming/git/17-tags-and-releases/).

## Oral questions

1. *What is the difference between `main`, `origin/main` and `main` on the server?* Strong answer: own sign, note, real one; what moves each of them. ([Mental model](#mental-model))
2. *`fetch` or `pull`?* Strong answer: `pull` is `fetch` plus merge or rebase; when it is worth looking first. ([See the difference](#see-the-difference))
3. *A push is rejected. What has happened, and what do you do?* Strong answer: both have new commits, only fast-forward allowed, pull with rebase, push; why not force. ([Why was my push rejected?](#why-was-my-push-rejected))
4. *What makes `--force-with-lease` safer, and where is its gap?* Strong answer: compares with the note; a fetch in the background; `--force-if-includes`. ([Force, if it must be](#force-if-it-must-be))
5. *What does `+refs/heads/*:refs/remotes/origin/*` mean?* Strong answer: from, to, plus sign; single-branch clones. ([The rule behind it](#the-rule-behind-it-refspecs))

## Cheat sheet

| Task | Command |
| --- | --- |
| Get a copy | `git clone ADDRESS [FOLDER]` |
| Look at what is new | `git fetch`, `git log main..origin/main` |
| Get and join | `git pull --rebase` |
| Send a new branch | `git push -u origin BRANCH` |
| What have I not sent? | `git log origin/main..main` |
| Who follows what? | `git branch -vv` |
| Delete on the server | `git push origin --delete BRANCH` |
| Remove old notes | `git fetch --prune` |
| Ask the server | `git ls-remote origin` |
| After a rebase of my own branch | `git push --force-with-lease --force-if-includes` |
| Change the address | `git remote set-url origin ADDRESS` |

## Primary sources

- [Pro Git: Working with remotes](https://git-scm.com/book/en/v2/Git-Basics-Working-with-Remotes) and [The refspec](https://git-scm.com/book/en/v2/Git-Internals-The-Refspec)
- [git-push](https://git-scm.com/docs/git-push), [git-fetch](https://git-scm.com/docs/git-fetch), [git-bundle](https://git-scm.com/docs/git-bundle)

```next
You can send work to others, and you know why the server sometimes says no.
But your server was only a folder, and it let everybody in. Asha's is on the internet. You type your password, the correct one, and get: `Password authentication is not supported`. Nobody has hacked you. So how do you prove to a machine that you are you, without telling it a secret?
/programming/git/14-authentication/ | SSH keys, tokens and access
```
