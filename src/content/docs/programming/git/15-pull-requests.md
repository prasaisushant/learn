---
title: Pull requests and reviews
description: Bring your work into a protected main branch, give and take a review, and know what the three merge buttons do to the history.
sidebar:
  label: Pull requests and reviews
  order: 15
---

*Tested with Git 2.53.0 on Ubuntu 26.04. The lab imitates the website with a script. The parts about GitHub follow its documentation and were not run here. Time: about 90 minutes with the lab.*

```story
"Protected branch." You have the right key, and still you may not push to `main`. You write to Asha: "Something is broken with my rights."
"No", she answers. "I can't do it either. I built the lock myself, after the evening when I was tired, alone and very sure of myself."
What happened that evening, she tells you in a few minutes. First you learn to knock.
```

```guess
? In which case does a review find the **fewest** mistakes?
- The change has 60 lines
- The change has a clear description
+ The change has 1,500 lines
- The reviewer knows the topic well
! The bigger the change, the shorter the comment. With 1,500 lines, it is usually "looks good".
```

## The basics first

### Knock first

A **pull request** is a proposal: "Here is my branch. Please look at it and take it into `main`." It is a page on the website with a description, all your changes, a place for comments and a merge button. GitLab calls the same thing a **merge request**.

Git itself does not know pull requests. They are an idea of the websites, built from three things that you know: a branch, a diff and a merge.

```scene
title The way of a change
b laptop 6,0.6 "Your branch" "commit, push"
p letter 34,0.6 "Pull request" "description, diff"
c gear 62,0.2 "Checks" "a machine tests"
r person 62,1.7 "Review" "a person reads"
m lock 94,0.6 "main" "protected"
step You push a branch and open a pull request. `main` has not changed. | b>p "" blue | hi p
step A machine runs the tests. It is fast and never tired, but it only finds what somebody has written a test for. | p>c "" purple | hi c
step A person asks: is this the right thing? Will we still understand it in a year? | p>r "" orange | hi r
step Something is missing. You make another commit and push again. The pull request updates itself. | b>p "" blue ; p>c "" purple ; p>r "" orange | hi b,p
step Both are satisfied. Now the button works. | c>m "" green ; r>m "" green | hi m
```

### Try it without a website

The lab makes a server whose `main` is protected, and a script `pr.sh` that plays the website:

```bash
git config --global pull.rebase true
bash ~/learn/labs/programming/git/15-pull-requests/setup.sh
cd ~/pr-lab/you
cat menu.txt
```

```text
Created /home/you/pr-lab with server.git (main is protected) and you
Coffee 3.70
Tea 3.10
Cocoa 3.90
```

First the wrong way, straight to `main`:

```bash
echo "Water 2.00" >> menu.txt
git commit -q -am "Sell water"
git push
```

```text
Enumerating objects: 5, done.
Counting objects: 100% (5/5), done.
Delta compression using up to 4 threads
Compressing objects: 100% (2/2), done.
Writing objects: 100% (3/3), 305 bytes | 305.00 KiB/s, done.
Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
remote: error: Changes must be made through a pull request.
remote: error: hook declined to update refs/heads/main
To /home/you/pr-lab/server.git
 ! [remote rejected] main -> main (hook declined)
error: failed to push some refs to '/home/you/pr-lab/server.git'
```

(A *hook* is a small program that the server runs before it accepts a push. You will see this one at the end of the page.)

Lines with `remote:` come from the server. It has looked at your commit and refused it: `remote rejected`. This is different from the `rejected` in [Remote repositories](/programming/git/13-remotes/#why-was-my-push-rejected): `pull` would not help. The server has a rule.

The commit is already on your local `main`. Give it a branch of its own, and put your `main` back to where the server is. `git branch -f NAME PLACE` moves an existing sign to another place, without going there. (`-f` is "force". Here it is harmless, because the new branch `sell-water` already holds the commit.) Then push the branch:

```bash
git switch -q -c sell-water
git branch -f main origin/main
git push -u origin sell-water
alias web='bash ~/learn/labs/programming/git/15-pull-requests/pr.sh'
web show
web checks
```

```text
branch 'main' set up to track 'origin/main'.
Enumerating objects: 5, done.
Counting objects: 100% (5/5), done.
Delta compression using up to 4 threads
Compressing objects: 100% (2/2), done.
Writing objects: 100% (3/3), 305 bytes | 305.00 KiB/s, done.
Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
To /home/you/pr-lab/server.git
 * [new branch]      sell-water -> sell-water
branch 'sell-water' set up to track 'origin/sell-water'.
Pull request: sell-water -> main
  commit  Sell water (You)
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
ok  menu.txt
All checks have passed.
```

On GitHub, you would now see a yellow bar, "Compare & pull request". You click on it, and a form opens for the title and the description. At the top of the form stand two names: **base** is the branch that receives the change, here `main`, and only this one moves at the end. **compare** is the branch with your work. Our script shows the most important parts: the commits, the files, and the result of the check. (An alias is a short name for a long command. `web` stands for "website".)

Press the button, and update your side:

```bash
web merge squash
git switch -q main
git pull -q --prune
git log --oneline
```

```text
Merged with the button: squash. The branch sell-water on the server has been deleted.
a3ab639 (HEAD -> main, origin/main, origin/HEAD) Sell water
dc48aa7 Add the menu and its test
```

:::tip[First visit?]
Branch, push, open a pull request, repair what is said, merge, `git pull`, delete the branch. This circle is the everyday life of nearly every team. The three buttons are explained below.
:::

## Why this matters

This is what happened to Asha. On a Friday evening, she corrected "one line", straight on `main`. The delivery to production ran automatically. The line was right. But together with it, a test file from the afternoon had gone along, which emptied the order table at the start.

It took four hours to bring back the orders. Any second person would have asked within ten seconds: "Why is there a file `reset.sql` in here?"

She was not careless. She was **alone**. A pull request does not say "we do not trust you". It says: "nobody has to carry this alone."

## Objectives

After this page you can:

- bring a change into a protected branch
- write a description that saves the reader time
- give a review that helps, and take one without getting angry
- say what merge, squash and rebase each do to the history, and tidy up afterwards
- keep your branch up to date, and split large changes
- work with forks, and set up sensible rules for `main`

## Prerequisites

- [Remote repositories](/programming/git/13-remotes/), [Good commits](/programming/git/06-good-commits/)
- [Rebase](/programming/git/11-rebase/), with `--onto`, for the break-fix scenario

## Mental model

```mermaid
flowchart LR
  B["Branch on the server"] --> D["Diff against main:<br/>what is new since<br/>the branch began"]
  D --> G{"Gate"}
  C["Checks green?"] --> G
  R["Approved?"] --> G
  T["Conversations done?"] --> G
  G -->|"yes"| M["merge, squash or rebase"]
  G -->|"no"| B
```

A pull request is not a copy of your work. It is a **window** onto two branches. If you push to your branch, the picture in the window changes. The diff has three dots, `main...branch`: only what you have done since the branch began, and not what others have done on `main` meanwhile.

## In depth

### A description that is read

Your reader comes from another task and knows nothing. Four short parts are enough:

```text title="A description"
Why
Guests ask for prices with two decimals. "4.5" looks like a mistake.

What
All prices get two decimals. The test now checks it.

How to check
Run `bash test.sh`. In the preview, open the page "Drinks".

Risk
Only the display. To go back: revert this pull request.
```

- A `Closes #42` in the text (also `Fixes` or `Resolves`) closes issue 42 when the pull request is merged into the **default branch**, usually `main`. If it goes into another branch, the issue stays open. `Refs #42` only makes a link. (An *issue* is an entry on the platform with a number: a fault, a wish, a task, and the discussion about it. It contains no code. The pull request brings the code.) These words also work in the message of a commit.
- For things that one can see: a picture before and after.
- With a file `.github/pull_request_template.md`, every new pull request begins with your headings.
- Look through your **own** diff on the website first. You will find a forgotten test line in half of all cases.
- Not finished, but you want an opinion? Open it as a **draft**. Then nobody merges it by mistake.

### Small ones are faster

```bars
title What the reviewer does (a drawing, not a measurement)
60 lines | 10 | asks good questions | green
400 lines | 40 | reads the first half | orange
1,500 lines | 95 | writes "looks good" | red
```

How do you make a big change small?

1. **Prepare first.** Moving and renaming files in one pull request, new behaviour in the next one. A move of 900 lines is checked in one minute, if nothing else is in it.
2. **Along the layers:** first the table, then the interface, then the page.
3. **Hidden:** the unfinished function is already in `main`, but switched off. This is a *feature flag*, see [Team workflows](/programming/git/16-workflows/).
4. **Stacked:** the second branch starts at the first. This is fast, but it has a trap that you will solve in the break-fix scenario.

```scene
title Stacked: two pull requests, one on top of the other
m passport 50,1.7 "main"
a passport 10,0.2 "branch 1" "the table"
b passport 90,0.2 "branch 2" "the page"
step Branch 2 starts at branch 1. In its pull request, choose **branch 1** as the base. So the page shows only the new part. | a>m "base: main" blue ; b>a "base: branch 1" orange | hi b,a
step Branch 1 is merged, **and its branch is deleted**. GitHub now changes the base of the second one to `main` by itself. | b>m "base: main" green | hi b,m
step The old branch stays? Then the base stays, too, and your work would go into the old branch. Change it by hand: **Edit** beside the title. | b>a "wrong base" red | hi a
```

### Give a review

On the website, a pull request has these places:

```cards
letter | Conversation | The description, and below it all comments and events in order
file | Files changed | The diff. Move the mouse to a line and press the `+` beside it, to write a comment on exactly this line
gear | Checks | What the machines say
yes | Your answer | At the end of your review, choose one: **Comment** (only remarks), **Approve** (it may go in) or **Request changes** (not like this)
```

An "approval" is this second answer. In many teams, the merge button only works after one. The newest review of a person counts. If somebody asks for changes, the merge usually stays closed until the **same** person approves, or somebody with the right to do so takes the review away (*dismiss*). Read the diff from the big to the small:

| Order | Question |
| --- | --- |
| 1. Purpose | Does it solve the problem in the description? Is it needed at all? |
| 2. Danger | What happens with wrong input, twice, at the same time, without network? Rights and secrets? |
| 3. Behaviour | Is there a test that would fail without this change? |
| 4. Understanding | Would I understand it at three in the morning, during a fault? |
| 5. Style | Leave it to a program. Do not waste people on spaces |

One danger to recognise in rules for a network: `0.0.0.0/0` means the whole internet. With port 22 beside it, everybody may knock at the SSH door.

Say how important something is. Then nobody has to guess:

| Beginning | Meaning |
| --- | --- |
| `blocker:` | It must not go in like this |
| `question:` | I do not understand it. Maybe I am wrong |
| `suggestion:` | I would do it differently, you decide |
| `nit:` | A trifle, ignore it if you like |

And speak about the code, not about the person. Not "you have forgotten the error again", but "what happens here if the file is missing?". Also say what is good. The answer to a review is not a verdict, but a conversation.

For anything bigger than a few lines, get the branch and **run it**. Our script has no web page, but for GitHub it is:

```bash norun
git fetch origin pull/42/head:pr-42
git switch pr-42
```

You know this refspec from [Remote repositories](/programming/git/13-remotes/#the-rule-behind-it-refspecs): GitHub keeps each pull request under `refs/pull/NUMBER/head`. With GitHub's program, it is `gh pr checkout 42`.

### Take a review

- Answer **every** comment, if only with "done, in a1b2c3d", or with a reason why not.
- Add corrections as **new commits**, not with a rewritten history. So the reviewer sees what is new. (`git commit --fixup` is ideal, see [Rewriting commits](/programming/git/12-rewriting/#correct-an-older-commit---fixup).)
- After five comments back and forth, talk to each other. Then write the result under the comment.

### The three buttons

The same branch with two commits, and three ways into `main`. `pr.sh` does what the website does. We build the same branch three times:

```bash
for button in merge squash rebase; do
  git switch -q -c "with-$button" main
  echo "Drink of the day: $button" > "$button.txt"
  git add . && git commit -q -m "Add a drink ($button)"
  echo "only on Mondays" >> "$button.txt"
  git commit -q -am "Limit it to Mondays ($button)"
  git push -q -u origin "with-$button"
  web merge "$button"
  git switch -q main
  git pull -q --prune
done
git log --oneline --graph -9
```

```text
Merged with the button: merge. The branch with-merge on the server has been deleted.
Merged with the button: squash. The branch with-squash on the server has been deleted.
Merged with the button: rebase. The branch with-rebase on the server has been deleted.
* 4aec5e3 (HEAD -> main, origin/main, origin/HEAD) Limit it to Mondays (rebase)
* 4d11936 Add a drink (rebase)
* 0cd9e0f Add a drink (squash)
*   fc52f78 Merge pull request: with-merge
|\
| * f602420 (with-merge) Limit it to Mondays (merge)
| * 12de9b5 Add a drink (merge)
|/
* a3ab639 Sell water
* dc48aa7 Add the menu and its test
```

Read it from the bottom:

| Button | What arrives in `main` | Good | Not so good |
| --- | --- | --- | --- |
| **Create a merge commit** | Your commits, and a merge commit | True, and you see what belonged together. Going back with `revert -m 1` | Many lines. "typo" is in there forever |
| **Squash and merge** | **One** new commit with everything | One line for each pull request. Easy to take back. Untidy commits do no harm | Your single steps are gone. A large pull request becomes a large lump |
| **Rebase and merge** | **Copies** of your commits, without a merge commit | A straight line with the single steps | You do not see any more what belonged together. New hashes |

There is no "right" one. (GitLab also has a mixture, *semi-linear history*: the branch must be up to date first, and still gets a merge commit. So exactly the tested state arrives, and you see what belonged together.) A good rule: if your team tidies up its commits, take merge or rebase. If not, take squash. The important thing is that everybody takes the same, and GitHub lets you switch off the others.

### Why does Git not want to delete my branch?

```bash
git branch -d with-merge
git branch -d with-squash
```

```text
Deleted branch with-merge (was f602420).
error: the branch 'with-squash' is not fully merged
hint: If you are sure you want to delete it, run 'git branch -D with-squash'
hint: Disable this message with "git config set advice.forceDeleteBranch false"
```

After "merge", Git finds your commits in `main`. After "squash" (and "rebase"), there is only **another** commit with the same content, so Git warns you, correctly. If you know that it was merged: `git branch -D`. The website says whether it was.

```bash
git branch -D with-squash with-rebase sell-water
git fetch -q --prune
git branch -a
```

```text
Deleted branch with-squash (was 1bb5537).
Deleted branch with-rebase (was 48244fb).
Deleted branch sell-water (was 5564b7e).
* main
  remotes/origin/HEAD -> origin/main
  remotes/origin/main
```

:::danger[Never go on working on a squashed branch]
After the squash, the branch is finished. If you make new commits on it and open a second pull request, Git sees your old commits as new ones again, and you get conflicts **with yourself**. Always begin a new branch from a fresh `main`.
:::

### Keep the branch up to date

`main` moves on while you wait for the review. Two pull requests can each be green, and be broken **together**: one renames a function, the other one calls it by its old name. There is no conflict, because they are different lines.

- `git fetch`, then `git rebase origin/main` (if only you work on the branch) or `git merge origin/main`.
- The rule *Require branches to be up to date* forces this. But then, in a busy team, everybody waits for everybody.
- A **merge queue** solves it: the button does not merge, it puts you into a queue.

```scene
title A merge queue: each one is tested together with those in front
m passport 6,0.7 "main"
a parcel 32,0.7 "A" "new name"
b parcel 58,0.7 "B" "uses the old name"
c parcel 84,0.7 "C" "a new price"
t eye 58,2.4 "Test"
step Three pull requests wait. Each one was green alone. | a>m "" gray | hi a,b,c
step The server tests A on top of `main`. Green. | a>t "main + A" green | hi a
step It tests B together with A. **Red:** they do not fit together. | b>t "main + A + B" red | hi a,b
step B leaves the queue and goes back to its author. A is merged. | a>m "merge" green | hi a,m
step C is tested again, without B. Green, and it is merged. | c>t "main + A + C" green ; c>m "merge" green | hi c,m
```

<details>
<summary>The check never comes: "Expected, waiting for status to be reported"</summary>

The rule waits for a check that nobody has started. In GitHub Actions, a *workflow* is a file in `.github/workflows/` with one or more *jobs*. Its part `on:` lists the *events* that start it, such as a push or a pull request. Three usual reasons:

- The rule asks for a check by its **name**, and the job was renamed. (Since only the name counts, also choose in the rule **which app** may report it. Otherwise, any token with the right to write a status can say "green".)
- The workflow has a filter on **paths** ("only if something in `app/` has changed"), and this change is somewhere else.
- The **event** is missing in `on:`. With a merge queue, the workflow also needs the event `merge_group`.

</details>

<details>
<summary>More about merge queues: where they exist, groups, emergencies</summary>

- On GitHub, merge queues exist for repositories of organisations: the public ones, and with Enterprise Cloud also the private ones.
- Several pull requests can be tested as a group. This is faster, but if the group is red, nobody knows yet whose fault it is.
- One pull request can jump to the front. All tests that are running then start again, so keep it for real emergencies.
- In GitLab, a *merged results pipeline* tests your branch together with the present `main`, but without the others that are waiting. Only the *merge train* does that.

</details>

### Forks: contribute without write access

For a project of strangers, you have no write access. So you make your own copy on the server, a **fork**, and propose from there:

```mermaid
flowchart LR
  U["upstream<br/>the original project<br/>you may only read"] -->|"fetch"| L["Your computer"]
  L -->|"push"| O["origin<br/>your fork<br/>you may write"]
  O -->|"pull request"| U
```

```bash norun
git clone git@github.com:YOU/PROJECT.git
cd PROJECT
git remote add upstream https://github.com/ORIGINAL/PROJECT.git
git fetch upstream
git switch -c fix-typo upstream/main
git push -u origin fix-typo
```

The names `origin` (yours) and `upstream` (the original) are only a custom, but everybody keeps to it. Always start from `upstream/main`: the `main` of your fork gets older from day to day.

Before this first push, `fix-typo` follows `upstream/main`, and Git refuses a plain `git push`, because the two names differ. The `-u` changes that: now the branch follows your fork. Two settings make it more comfortable and safer:

| Setting | Effect |
| --- | --- |
| `git config remote.pushDefault origin` | Whatever I push goes to my fork, also from a new branch |
| `git remote set-url --push upstream no-push` | The push address of the original is taken away. `fetch` still works, a slip is not possible |

If the switch *Allow edits by maintainers* is on in your pull request, the people of the project may push small corrections to your branch. So look for new commits before you go on working.

:::caution[If you run the project]
A pull request from a fork contains **foreign code**. If your pipeline runs it with your secrets, you have given them away. GitHub therefore gives no secrets to such runs of `pull_request`. There is a second event, `pull_request_target`. It runs with the rights and secrets of **your** project. Never let it fetch and run the code of the foreign branch: then the stranger has them.
:::

### The rules for `main`

On GitHub, you find them under **Settings**, **Rules**, **Rulesets** (the older form is *Branch protection rules*). A sensible beginning:

| Rule | What for |
| --- | --- |
| Require a pull request before merging | Nobody pushes directly |
| Required approvals: 1 | A second pair of eyes. Two only for dangerous parts |
| Dismiss stale approvals | New commits after the approval must be looked at again |
| Require approval of the most recent reviewable push | The last push needs the yes of **another** person. Otherwise, a reviewer could push something and then approve it alone |
| Require status checks to pass | Red tests cannot go in |
| Require conversation resolution | No question gets lost |
| Block force pushes, restrict deletions | The history of `main` is safe |
| Require linear history | Only if you use squash or rebase |

A rule that administrators may skip is only a request. Look at the list "Bypass".

For real emergencies, one exception that is written down is better than a key that everybody has. Each use of it should be visible: who, when, why, and somebody looks at it the next day.

Rulesets can do more than the older form: several apply at once, and the strictest wins. They also work for tags and for a whole organisation, and everybody with read access can see them.

One trap is in the name patterns: the star does not go over a `/`. `release/*` protects `release/1.4`, but not `release/eu/1.4`. This needs `release/**/*`.

The file `CODEOWNERS` says who has to look at what. The **last** line that fits counts:

```text title=".github/CODEOWNERS"
*               @bluecup/developers
/payment/       @bluecup/payment
*.tf            @bluecup/platform
```

GitHub reads this file from the branch **into** which you merge. So nobody can weaken it in the same pull request. But give the file itself an owner, too. Four details:

- **Name a team, not one person.** Nobody can approve their own pull request. So a single owner blocks their own changes there, and everybody else's during a holiday. Two or three people are the least.
- **Where?** GitHub looks in `.github/`, then at the top, then in `docs/`, and takes the first one that it finds.
- **Paths** work nearly as in `.gitignore`: `/build/` is only the folder at the top, `build/` one at any depth.
- **A name only counts if the person or team has write access** to the repository. Otherwise GitHub skips the line, and nobody is asked. If you open the file on the website, it shows such mistakes.

Our practice server does the same with a small program that Git runs before it accepts something. It is a *hook*, and you will write your own ones in [Hooks](/programming/git/27-hooks/):

```bash
cat ~/pr-lab/server.git/hooks/update
```

```text
#!/bin/sh
# Runs on the server for each branch that somebody pushes: update NAME OLD NEW
if [ "$1" = refs/heads/main ] && [ "$PR_BUTTON" != yes ]; then
  echo "error: Changes must be made through a pull request."
  exit 1
fi
```

### Without any website: patches

The Linux kernel, PostgreSQL and Git itself do not use pull requests. There, changes travel as **e-mails**, and this works because Git can turn each commit into a file and back again. You will also need it if somebody sends you a file `fix.patch`.

`git format-patch main` makes one file for each commit that `main` does not have. On the other side, there are two commands, and people mix them up:

| | `git apply FILE` | `git am FILE` |
| --- | --- | --- |
| Reads | Any diff, also from `git diff > fix.diff` | Only mails from `format-patch` ("**a**pply **m**ail") |
| Does | Changes the files. No commit | Makes one commit for each mail |
| Author, date, message | Are not in a plain diff | Are taken over: the sender stays the author, you are the committer |

<details>
<summary>Practise it: from commits to files and back</summary>

Try it. Four steps make a small repository, and a branch with two commits:

```bash norun
mkdir ~/patches && cd ~/patches && git init -q
printf '%s\n' "Coffee 3.5" "Tea 2.9" > menu.txt
git add . && git commit -q -m "Add the menu"
git switch -q -c decimals
sed -i 's/3.5/3.50/' menu.txt
git commit -q -am "Write the coffee price with two decimals"
sed -i 's/2.9/2.90/' menu.txt
git commit -q -am "Write the tea price with two decimals"
```

Now make one file for each commit that `main` does not have:

```bash norun
git format-patch main
cat 0001*.patch
```

```text title="Example"
0001-Write-the-coffee-price-with-two-decimals.patch
0002-Write-the-tea-price-with-two-decimals.patch
From 6a887e6fbaf0ffed6122c6478e8779d3b42b7a7e Mon Sep 17 00:00:00 2001
From: You <you@example.com>
Date: Mon, 2 Mar 2026 09:11:00 +0000
Subject: [PATCH 1/2] Write the coffee price with two decimals

---
 menu.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)

diff --git a/menu.txt b/menu.txt
index 2e31e7d..abac968 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,2 +1,2 @@
-Coffee 3.5
+Coffee 3.50
 Tea 2.9
--
2.53.0
```

A complete e-mail: hash, sender, date, subject, a short overview, the diff, and at the end the version of Git. (The date `Mon Sep 17 2001` in the first line is always the same. It only marks the file as made by Git.)

Now apply them on `main`:

```bash norun
git switch main
git am 000*.patch
```

```text title="Example"
Applying: Write the coffee price with two decimals
Applying: Write the tea price with two decimals
```

</details>

<details>
<summary>What git apply can do</summary>

| Option | Meaning |
| --- | --- |
| `--check` | Only says whether it fits. Do this first |
| `--stat` | Shows which files it touches |
| `-R` | Takes the change back, and leaves your other changes in the same files alone |
| `--index`, `--cached` | Changes files and index together, or only the index |
| `--3way` | Tries a real merge, with conflict markers |
| `--reject` | Applies what fits, and writes the rest into `FILE.rej` |
| `-p0` | For a diff without `a/` and `b/` in front of the names, for example from another tool |

Without `--reject`, it is all or nothing: if one place does not fit, `git apply` changes no file at all.

</details>

<details>
<summary>It does not work: messages, pictures, merge commits</summary>

| What you see | What it means |
| --- | --- |
| `corrupt patch` | The text was damaged on its way, for example by a chat that breaks the lines. Send the patch as an attached file |
| `Patch format detection failed` | You gave a plain diff to `git am`. Use `git apply`, and make the commit yourself |
| `git am` stops | It does not fit. As in a rebase, there are `--continue`, `--skip` and `--abort`. `git am -3` tries a real merge and gives you the usual markers. For this, your repository must know the old version of the file |
| `Binary files differ` | The patch does not contain the picture. Make it with `git diff --binary`. `format-patch` does it by itself |
| A merge commit is missing | `format-patch` leaves them out. To carry over an exact history, take a [bundle](/programming/git/13-remotes/#no-network-at-all-a-bundle) |

</details>

## Worked example

**Problem:** Ben asks you for a review. (With his arm in plaster, he could not drive for six weeks. So he sat beside Lena and learnt to write scripts.) Title: "small improvements". This is the diff. All sums are in cents, so 5000 is 50 euros, and `true` is a command that does nothing:

```diff title="Ben's change to till.sh"
-total=$(sum_prices "$@")
+total=$(sum_prices $@)
+echo "DEBUG card=$CARD_NUMBER" >> /tmp/till.log
 if [ "$total" -gt 5000 ]; then
-  ask_manager
+  true
 fi
```

1. **Purpose.** "Small improvements" says nothing. Which problem is solved? First comment: `question: What is this for? Please write it into the description.`
2. **Danger.** Three finds, the most important first:
   - `blocker: Line 2 writes card numbers into a file that every user of the machine can read.`
   - `blocker: Sums above 50 euros no longer need the manager. Is that wanted? If so, it needs its own pull request, and Mira's yes.`
   - `suggestion: Without the quotes around $@, an article with a space in its name becomes two.`
3. **Behaviour.** All tests are green. So no test covers the rule with the manager: `suggestion: Add one, it would have caught this.`
4. **Style.** The name of the log file? Leave it. It will disappear anyway.
5. **Conclusion:** "Request changes", with one friendly sentence: "The debug line is probably left over from testing. Shall we look at the 50 euro rule together?"

The machine said green. Five changed lines, and two of them would have become expensive.

## Demo lab

The files are in [`labs/programming/git/15-pull-requests`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/15-pull-requests). Start afresh:

```bash
cd ~
bash ~/learn/labs/programming/git/15-pull-requests/teardown.sh
bash ~/learn/labs/programming/git/15-pull-requests/setup.sh
cd ~/pr-lab/you
```

```text
Removed ~/pr-lab and ~/broken-pr
Created /home/you/pr-lab with server.git (main is protected) and you
```

1. Make a branch `summer-drinks`. Add the line `Lemonade 4.5`, exactly as Mira has written it on her note. Commit and push.
2. Run `web show` and `web checks`. Read the message, repair it in a **new** commit, push again, check again.
3. Now Ben comments: "suggestion: Mira also wanted iced tea for 4.20." Add `Iced tea 4.20`, in another commit.
4. Merge it with the button **squash**.
5. Tidy up your clone: fresh `main`, no old branch, no old note.
6. Run `check.sh`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```bash
alias web='bash ~/learn/labs/programming/git/15-pull-requests/pr.sh'
git switch -q -c summer-drinks
echo "Lemonade 4.5" >> menu.txt
git commit -q -am "Sell summer drinks"
git push -q -u origin summer-drinks
web checks
```

```text
x   menu.txt, wrong price format in line 4:Lemonade 4.5
```

The check names the line, `4`, and the reason. So:

```bash
sed -i 's/^Lemonade 4.5$/Lemonade 4.50/' menu.txt
git commit -q -am "Write the price with two decimals"
echo "Iced tea 4.20" >> menu.txt
git commit -q -am "Add iced tea"
git push -q
web checks
web merge squash
git switch -q main
git pull -q --prune
git branch -D summer-drinks
git log -1
bash ~/learn/labs/programming/git/15-pull-requests/check.sh
```

```text
ok  menu.txt
All checks have passed.
Merged with the button: squash. The branch summer-drinks on the server has been deleted.
Deleted branch summer-drinks (was a87be88).
commit 578252135800a3e1e068d8c5108a111a7ef9b4dc (HEAD -> main, origin/main, origin/HEAD)
Author: You <you@example.com>
Date:   Mon Mar 2 11:47:00 2026 +0000

    Sell summer drinks

    * Sell summer drinks
    * Write the price with two decimals
    * Add iced tea
ok     lemonade is on the menu, with the right format
ok     iced tea is on the menu
ok     main has got exactly one new commit (squash)
ok     its text lists at least two commits
ok     the server has only the branch main
ok     your clone has only the branch main
ok     the note origin/summer-drinks is gone
ok     your main is up to date
8 of 8 correct
```

</details>

## Exercises

**Recall**

1. What is a pull request, and does Git itself know it?
2. What is the difference between `rejected` and `remote rejected`?
3. What arrives in `main` with each of the three buttons?

**Apply**

4. You have made two commits on your local `main` by mistake. `main` is protected. Bring them into a pull request.
5. Get pull request 17 from GitHub into the branch `pr-17`.
6. Write a `CODEOWNERS` file: everything belongs to `@bluecup/web`, the folder `infra` to `@bluecup/platform`.

**Troubleshoot**

7. `git branch -d old` says "not fully merged", but the pull request was merged yesterday. Why?
8. Two pull requests were green. After both were merged, `main` is red. Nobody made a mistake. Explain it, and name two remedies.
9. A pull request waits for a check forever: "Expected, waiting for status to be reported". What do you look at?

**Design**

10. A change has 1,200 lines: a table, an interface, a page, and 400 lines of renaming. Divide it.
11. Your team has three people, and one is on holiday. Do you still require an approval?
12. Merge, squash or rebase for your team? Decide and give reasons.

<details>
<summary>Solutions</summary>

1. A proposal to take a branch into another one, with description, diff, comments and checks. No, it is a feature of the website.
2. `rejected`: your own Git or the simple forward rule says no, usually because you do not have the newest commits. `remote rejected`: a rule on the server forbids it.
3. Merge: your commits and a merge commit. Squash: one new commit with everything. Rebase: copies of your commits.
4. `git switch -c my-topic`, `git branch -f main origin/main`, `git push -u origin my-topic`, then open the pull request.
5. `git fetch origin pull/17/head:pr-17`, `git switch pr-17`
6. `* @bluecup/web` and below it `/infra/ @bluecup/platform`. The last line that fits counts, so the special one must be at the bottom.
7. It was merged with squash or rebase. `main` has a new commit with the same content, but not yours. `git branch -D old`.
8. Each was tested against an older `main`, without the other. Remedies: require up-to-date branches, or a merge queue. In addition: run the tests again on `main`.
9. Whether the workflow runs at all: the name of the check in the rule must be exactly the name of the job, path filters can skip it, and with a merge queue the event `merge_group` must be there.
10. First only the renaming (quick to check), then the table, then the interface, then the page, switched off until it is finished. Four pull requests, each usable alone.
11. Yes, two are left, and that is enough for one approval. For emergencies, agree on a written exception: merge, and the review follows on the next day.
12. For example squash: small pull requests, and nobody tidies up commits. One line for each topic, simple to revert. Condition: the title is good, because it becomes the subject.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/15-pull-requests/break.sh
```

```text
Broken. Lena's clone is /home/you/broken-pr/lena, she is on the branch order-mail.
```

**What Lena reports:** "I had two pull requests. The first one, online orders, was merged yesterday with squash. The second one builds on it, and has only **one** commit: a mail after each order. Now the page shows three commits, and says that there are conflicts, in a file that I have not touched at all!"

Work in `~/broken-pr/lena`. The pull request `order-mail` should have exactly one commit again, and no conflicts. Push it.

<details>
<summary>Hint</summary>

Compare the two lists, `git log --oneline origin/main` and `git log --oneline origin/main..order-mail`. Which commits are twice there, once as an original and once as a squash? Then remember `git rebase --onto NEWBASE FROM BRANCH`.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-pr/lena
alias web='bash ~/learn/labs/programming/git/15-pull-requests/pr.sh'
git fetch -q --prune
git log --oneline --graph --all
web show
web checks
```

```text
* e2df285 (origin/main, origin/HEAD) Pay by card, too
* 3e7ab41 Accept orders
| * b515906 (HEAD -> order-mail, origin/order-mail) Send a mail after each order
| * 3e6b5d9 Pay at the counter
| * 4f1c22e Accept orders
|/
* 4cd0f7b (main) Add the menu
Pull request: order-mail -> main
  commit  Accept orders (Lena)
  commit  Pay at the counter (Lena)
  commit  Send a mail after each order (Lena)
 mail.txt   | 1 +
 orders.txt | 2 ++
 2 files changed, 3 insertions(+)
x  This branch has conflicts that must be resolved
```

The first two commits of `order-mail` are the **originals**. `main` has the squashed copy, with another hash. For Git, these are two different things, and "Pay by card, too" has changed the same line afterwards. So there is a conflict.

Lena needs only her last commit, on the new `main`. "From" is the last commit that she does **not** want to take along, `HEAD~1`:

```bash
git rebase --onto origin/main HEAD~1 order-mail
git push -q --force-with-lease
web show
web checks
```

```text
Successfully rebased and updated refs/heads/order-mail.
Pull request: order-mail -> main
  commit  Send a mail after each order (Lena)
 mail.txt | 1 +
 1 file changed, 1 insertion(+)
ok  no conflicts (this repository has no tests)
All checks have passed.
```

After each squash of the lower part of a stack, the upper part needs this step. Some tools do it for you.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What happens to an open pull request if you push another commit to its branch?
- You must open a new one
+ It shows the new commit, and the checks run again
- Nothing until somebody approves
! It is a window onto your branch.

? `! [remote rejected] main -> main`. What is the way out?
- `git pull`, then push again
- `git push --force`
+ Push a branch and open a pull request
! A rule on the server says no.

? Which button makes one single commit out of all your commits?
- Create a merge commit
+ Squash and merge
- Rebase and merge
! The single steps are then gone from `main`.

? Why does `git branch -d` refuse after a squash?
- The branch is protected
+ `main` has the same content, but not your commits
- The server has not finished yet
! `-D`, if you are sure.

? What should you do with a branch after it was merged with squash?
- Go on working on it
+ Delete it, and begin the next one from a fresh `main`
- Rename it
! Otherwise you get conflicts with yourself.

? In a project with a fork, what is usually called `upstream`?
+ The original project
- Your own copy on the server
- Your computer
! `origin` is your fork.

? Which kind of comment belongs into a program and not into a review?
- "What happens if the file is missing?"
+ "There is a space too much in line 12"
- "Is this rule wanted?"
! Automatic formatting saves everybody's nerves.

? Two green pull requests are red together. What prevents this?
- Two approvals
+ A merge queue
- Squash
! It tests each one together with those in front of it.

? Which line in `CODEOWNERS` counts, if several fit?
- The first
+ The last
- All of them
! So write special rules at the bottom.

? Type the command that gets pull request 42 from GitHub into the branch `pr-42`.
= git fetch origin pull/42/head:pr-42
~ gh pr checkout 42
! Each pull request is kept under `refs/pull/NUMBER/head`.
```

## Common mistakes

- **Opening it and running away.** Your pull request is your job until it is merged. Look after red checks before you ask people.
- **"While I was at it ..."** The second topic belongs in a second pull request.
- **Approving because the person is experienced.** Asha was experienced, too.
- **Letting reviews wait.** A review after two days costs more than one after two hours, because everybody has to think themselves back into it. Many teams begin the day with it.
- **Discussing taste.** Decide it once, write it into the settings of the formatter, and never again.

## In production

- **Infrastructure as code** profits most: Terraform builds servers and networks from text files (`.tf`), and its *plan* is the list of what it would change. A pull request shows this plan as a comment, "3 to add, 1 to destroy". The reader sees what will happen, not only what is written.
- **An audit** often asks: "Who has approved this change?" With protected branches, the answer is there, without paper. Who has switched off a rule, or gone past it, stands in the *audit log* of the platform.
- **The way back must be shorter than the way in.** The button *Revert* on a merged pull request opens a new one with the opposite. Practise it before you need it.
- **Bots** also open pull requests, for example for updates. They need the same checks. Let small, well-tested ones merge themselves, otherwise people stop looking.
- **A check is red, you press "run again", and it is green.** Such *flaky* tests are dangerous, because soon nobody believes a red one any more. Repair the test. Until then, take it out of the required ones, visibly, with an issue, an owner and an end date.

## Oral questions

1. *What does a pull request go through until it is in `main`?* Strong answer: branch, description, checks, review, gate, button, tidying up. ([Knock first](#knock-first))
2. *Merge, squash or rebase?* Strong answer: what arrives, how to take it back, when which one; same rule for all. ([The three buttons](#the-three-buttons))
3. *How do you review a change?* Strong answer: purpose, danger, behaviour, understanding; importance of comments; run it. ([Give a review](#give-a-review))
4. *How do you protect `main`?* Strong answer: pull request, approval, checks, no force, few exceptions, CODEOWNERS. ([The rules for main](#the-rules-for-main))
5. *Why can `main` be broken although every pull request was green?* Strong answer: tested against an old `main`; up to date or merge queue. ([Keep the branch up to date](#keep-the-branch-up-to-date))

## Cheat sheet

| Task | Command or place |
| --- | --- |
| Start | `git switch -c TOPIC origin/main` |
| Send | `git push -u origin TOPIC` |
| Move commits away from `main` | `git switch -c TOPIC`, `git branch -f main origin/main` |
| Refresh | `git fetch`, `git rebase origin/main`, `git push --force-with-lease` |
| Get a pull request | `git fetch origin pull/N/head:pr-N` |
| After the merge | `git switch main`, `git pull --prune`, `git branch -D TOPIC` |
| Stack after a squash | `git rebase --onto origin/main LAST-OLD-COMMIT TOPIC` |
| Contribute to a foreign project | Fork, `git remote add upstream ADDRESS` |
| Commits as files, and back | `git format-patch main`, `git am 000*.patch` |
| Try a plain diff | `git apply --check FILE`, then `git apply FILE` |

## Primary sources

- [GitHub: About pull requests](https://docs.github.com/en/pull-requests)
- [GitHub: Available rules for rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) and [Managing a merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue)
- [Google: Code review guide](https://google.github.io/eng-practices/review/)

```next
Your first pull request is in. Asha has written "nice!" under it, and you look at this word longer than you would admit.
Then Mira comes with a question: "If something is wrong in the harbour on Saturday, can you repair only that, without the half-finished loyalty points going live?" You look at the branches. You do not know. The answer is not a command, but an agreement.
/programming/git/16-workflows/ | Team workflows
```
