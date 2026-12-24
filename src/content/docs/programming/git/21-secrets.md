---
title: Secrets in the history
description: What to do in which order when a password or key was committed, how to clean the history with git filter-repo, and how to keep secrets out.
sidebar:
  label: Secrets in the history
  order: 21
---

*Tested with Git 2.53.0, git-filter-repo 2.47.0 and gitleaks 8.16.0 on Ubuntu 26.04. The parts about GitHub follow its documentation and were not run here. Time: about 80 minutes with the lab.*

```story
"Remove the password." Your own commit, with your own name. You were even a little proud of it at that time.
You type `git log -S`, and there it is, two commits below, readable for everybody who has ever cloned the repository. In March, it was public for an afternoon, because Asha wanted to show it to a friend.
One afternoon. You look at the clock and at the telephone. What comes first?
```

```guess
? A password is in the history. What do you do **first**?
- Delete it from the history
- Make the repository private
+ Make the password invalid
! Everything else takes time, and you never know who has copied it already. A password that no longer works may be read by the whole world.
```

## The basics first

### The key under the doormat

Somebody has photographed your front door key. You can now search for all the photos and burn them. Or you change the lock.

A secret in Git is such a photo. Every clone has a copy of the whole history, every fork, every backup, and the machines that read new commits on GitHub around the clock. You cannot get all of them back. So the order is always the same:

```cards
bolt | 1. Change the lock | Make the password, key or token invalid at the service, and create a new one. Now, before anything else
eye | 2. Look for traces | Has somebody used it? Look into the logs of the service, from the day of the commit on
tool | 3. Clean up | Only now: take it out of the history, if that is still worth it
shield | 4. Prevent it | How did it get in? A scanner before the commit, and a place where secrets belong
```

### Why deleting is not enough

```bash
bash ~/learn/labs/programming/git/21-secrets/setup.sh
cd ~/secret-lab/you
ls -A
grep -r 4711 . --exclude-dir=.git
git log --oneline
```

```text
Created /home/you/secret-lab with server.git and you
.git  .gitignore  menu.txt  test-payment.sh
44159cd (HEAD -> main, origin/main) Sell cocoa
83b4c54 Remove the password
4d67f91 Test the payment service
9797f40 Sell tea
c4399e2 Connect the payment service
42ea796 Add the menu
```

`grep` finds nothing. There is no password in any file of today. But Git remembers everything, this is its job:

```bash
git log -S winter-harbour-4711 --oneline
git show c4399e2:config/payment.conf
```

```text
83b4c54 Remove the password
4d67f91 Test the payment service
c4399e2 Connect the payment service
server=pay.example.com
password=winter-harbour-4711
```

Three commits in which the number of occurrences has changed: it came, it came at a second place, and it went away. In the version in between, everybody can read it. **A commit that deletes a secret is a signpost to it.** Attackers search exactly for the word "Remove password".

:::tip[First visit?]
Remember one sentence: **first make it invalid, then clean up.** And from today on, look at `git diff --staged` before each commit.
:::

## Why this matters

Researchers and attackers have tested it: they put a key for a cloud account into a public repository, on purpose, and waited. The first attempt to use it usually came after **some minutes**. No person was reading there. Programs were.

A small company got a bill of tens of thousands of dollars in this way, for computers on which somebody else had been calculating over a weekend. The key had been deleted from the file after ten minutes. "But it was gone at once!" It was gone from the file.

## Objectives

After this page you can:

- act in the right order when a secret has leaked
- find secrets in the whole history
- decide whether cleaning the history is worth it
- take a file or a text out of all commits, and publish the result
- explain what the cleaning cannot reach
- keep secrets out, with four lines of defence

## Prerequisites

- [Finding the cause](/programming/git/19-investigation/), for `git log -S`
- [Rebase](/programming/git/11-rebase/#the-golden-rule), for the golden rule
- [Ignoring files](/programming/git/04-ignoring-files/)

## Mental model

```mermaid
flowchart LR
  S["Secret in a commit"] --> C1["your clone"]
  S --> C2["the server"]
  S --> C3["clones of colleagues"]
  S --> C4["forks, pull requests"]
  S --> C5["build caches,<br/>backups, robots"]
  C1 -->|"you can clean"| OK["clean"]
  C2 -->|"you can clean"| OK
  C3 -->|"only together"| OK
  C4 -->|"only the support,<br/>or nobody"| NO["assume: it is known"]
  C5 -->|"nobody"| NO
```

You control two of five places. That is why the lock comes first. Cleaning up is for order, for personal data, and for things that cannot be changed.

## In depth

### Step 1 and 2: invalid, then traces

- **Create the new secret first, then replace it, then block the old one**, if a running system depends on it. If somebody is already using it: block it at once, and accept the outage.
- **Which rights did it have?** Everything that was reachable with it counts as seen.
- **Look at the logs** from the time of the commit on: logins from unknown places, new users, new keys. Attackers like to make themselves a second entrance.
- **Tell somebody.** For personal data, there are legal deadlines in many countries, often 72 hours. Hiding it is worse than the mistake.

If it was the private key of a certificate (TLS), a renewal is not enough. Make a **new** pair of keys and a new certificate, and have the old one revoked by the office that has signed it.

### Is cleaning worth it?

After step 1, the text in the history is only a word without power. Rewriting has a price: **all** hashes from there on change, all open pull requests and all clones must be renewed. GitHub itself advises it only if the data cannot be made invalid.

| Case | Clean the history? |
| --- | --- |
| Password, token, key: made invalid | Usually no. Tell your scanner that this one is known (below) |
| Personal data, customer lists, contracts | Yes |
| A private repository is to become public | Yes, or begin with a new repository without the history |
| The key cannot be changed, for example built into devices | Yes, and look for another solution |
| The last commit, not pushed yet | Yes, simple: `git commit --amend` or a rebase |

### Find everything

Before you clean, you must know where it is. If you know the text:

```bash
git log --all -S winter-harbour-4711 --format='%h %an %ad %s' --date=short
git grep winter-harbour-4711 $(git rev-list --all) | cut -c1-8,41-
```

```text
83b4c54 You 2026-03-02 Remove the password
4d67f91 You 2026-03-02 Test the payment service
c4399e2 You 2026-03-02 Connect the payment service
4d67f91c:config/payment.conf:password=winter-harbour-4711
4d67f91c:test-payment.sh:curl --user till:winter-harbour-4711 https://pay.example.com/test
9797f408:config/payment.conf:password=winter-harbour-4711
c4399e23:config/payment.conf:password=winter-harbour-4711
```

`git rev-list --all` lists the hashes of all commits, and `git grep` searches in each of them. (`cut` only shortens the hashes.) So the secret was in **two** files: in the settings and in a test script. Who only removes the file `payment.conf` has done half of the work.

If you do not know what to look for, take a scanner. gitleaks knows the patterns of many services:

```bash norun
sudo apt install gitleaks
```

```bash
gitleaks detect --no-banner
```

```text title="Example run"
10:42AM INF 6 commits scanned.
10:42AM INF scan completed in 68ms
10:42AM INF no leaks found
```

`no leaks found`! Although we know it is there. This is an important lesson: a scanner recognises **patterns**, such as `ghp_` with 36 characters, or long random texts. `winter-harbour-4711` looks like any other word. Now a text that looks like a token of GitHub (we invent one with a checksum, it opens nothing):

```bash
echo "token=ghp_$(echo invented | sha256sum | cut -c1-36)" > notes.txt
git add notes.txt
git commit -q -m "Save my notes"
gitleaks detect --no-banner --redact -v
```

```text title="Example run"
Finding:     token=REDACTED
Secret:      REDACTED
RuleID:      github-pat
Entropy:     3.882333
File:        notes.txt
Line:        1
Commit:      3e7b15b65599c9dbfebb9eb1ec2823b03a71ea9b
Author:      You
Email:       you@example.com
Date:        2026-03-02T09:29:00Z
Fingerprint: 3e7b15b65599c9dbfebb9eb1ec2823b03a71ea9b:notes.txt:github-pat:1

10:42AM INF 7 commits scanned.
10:42AM INF scan completed in 64.4ms
10:42AM WRN leaks found: 1
```

Found, with rule, file, line and commit. `Entropy` measures how random a text looks: the higher, the more it looks like a key and not like a word. `Fingerprint` is the name of this finding. If you have made a secret invalid and leave it in the history, write its fingerprint into the file `.gitleaksignore`, and it is not reported again. Do the same with a false alarm: allow exactly this **one** finding, write the reason on a line of its own above it, beginning with `#`, and let somebody review it. Do not turn off the scanner or a whole folder. `--redact` hides the secret in the output, so that it does not also end up in the log of the pipeline. `-v` shows the details. In newer versions, the command is called `gitleaks git`.

It is not pushed yet, so the simple way is enough:

```bash
git reset -q --hard HEAD~1
```

### Clean the history: `git filter-repo`

`git filter-repo` builds the whole history anew, commit by commit, without what you name. It is not part of Git, but Git itself recommends it instead of the old, slow and dangerous `git filter-branch`.

```bash norun
sudo apt install git-filter-repo
```

Always work on a **fresh clone**. This is the only thing you can throw away without thinking:

```bash
cd ~/secret-lab
git clone -q --no-local server.git clean
cd clean
echo 'winter-harbour-4711==>REMOVED' > ../words.txt
git filter-repo --sensitive-data-removal --invert-paths --path config/payment.conf --replace-text ../words.txt
```

```text title="Example run"
NOTICE: Fetching all refs from origin to make sure we rewrite
        all history that may reference the sensitive data, via
      git fetch -q --prune --update-head-ok --refmap "" origin +refs/*:refs/*
Parsed 6 commits
New history written in 0.05 seconds; now repacking/cleaning...
You rewrote 5 (of 6) commits.

NOTE: First Changed Commit(s) is/are:
  c4399e2394e5a35adef30debc0d6e5593aee4e2a
NOTE: LFS object orphaning not checked (LFS not in use)

Repacking your repo and cleaning out old unneeded objects
HEAD is now at 938a5e7 Sell cocoa
Enumerating objects: 16, done.
Counting objects: 100% (16/16), done.
Delta compression using up to 4 threads
Compressing objects: 100% (10/10), done.
Writing objects: 100% (16/16), done.
Total 16 (delta 0), reused 9 (delta 0), pack-reused 0 (from 0)
Completely finished after 0.09 seconds.

NEXT STEPS FOR YOUR SENSITIVE DATA REMOVAL:
  * If you are doing your rewrite in multiple steps, ignore these next steps
    until you have completed all your invocations of git-filter-repo.
  * See the "Sensitive Data Removal" subsection of the "DISCUSSION" section
    of the manual for more details about any of the steps below.
  * Inspect this repository and verify that the sensitive data is indeed
    completely removed from all commits.
  * Force push the rewritten history to the server:
      git push --force --mirror origin
  * Contact the server admins for additional steps they need to take; the
    First Changed Commit(s) may come in handy here.
  * Have other colleagues with a clone either discard their clone and reclone
    OR follow the detailed steps in the manual to repeatedly rebase and
    purge the sensitive data from their copy.  Again, the First Changed
    Commit(s) may come in handy.
  * See the "Prevent repeats and avoid future sensitive data spills" section
    of the manual.
```

The report is long. These lines matter:

| Line | Meaning |
| --- | --- |
| `You rewrote 5 (of 6) commits` | The first commit is older than the secret, so it stays as it was |
| `First Changed Commit(s)` | The first commit that was changed or removed, with its **old** hash. The support of GitHub asks for it |
| `NOTE: LFS ...` | About a system for large files, which this repository does not use. Skip it |
| `NEXT STEPS` | What a program cannot do for you |

And this is what we have typed:

- `--path config/payment.conf` names a file, and `--invert-paths` turns it round: everything **except** this file.
- `--replace-text FILE` replaces texts in all files of all commits. Each line is `OLD==>NEW`. The list lies outside of the repository, for good reasons.
- `--sensitive-data-removal` also fetches references that a normal clone does not bring, and prints what still has to be done.
- Is the secret in a **message** of a commit? `--replace-text` only changes files. For messages, there is `--replace-message FILE`, with the same kind of list.
- `--no-local` in the clone makes a real copy, although the server is only a folder here. Without it, `filter-repo` complains that this is not a fresh clone.
- `filter-repo` writes a list of all old and new hashes into `.git/filter-repo/commit-map`. (Forty zeros mean: this commit is gone.) Copy it before you delete the clone. With it, you can answer later which commit a link in an old ticket meant.

Check it before anybody else gets it:

```bash
git log --oneline
git log --all -S winter-harbour-4711 --oneline
git show HEAD~2:test-payment.sh
```

```text
938a5e7 (HEAD -> main) Sell cocoa
e975dae Remove the password
665f595 Test the payment service
1fc9e38 Sell tea
42ea796 Add the menu
#!/usr/bin/env bash
curl --user till:REMOVED https://pay.example.com/test
```

The commit "Connect the payment service" is gone, because it only contained this file, and is empty now. In the test script, there is `REMOVED`. The search finds nothing.

:::caution[A renamed file has several names]
`--path` means exactly this path. If the file was called `payment.txt` earlier, name both. `git log --all --oneline --follow -- FILE` shows you the older names.
:::

### Publish it, and take everybody along

This is the breach of the golden rule, on purpose. So it needs an appointment: (And a way back: a `git clone --mirror` before it. But this copy still contains the secret. Store it encrypted, never push from it, and write down the day on which you delete it.)

```mermaid
sequenceDiagram
  participant T as Team
  participant Y as You
  participant S as Server
  Y->>T: "Push everything until 3 pm, then stop"
  T->>S: last pushes
  Y->>S: fresh clone, filter-repo, check
  Y->>S: push --force, all branches and tags
  Y->>T: "Delete your clones, clone again"
  T->>S: fresh clones
```

`filter-repo` is careful and may have removed `origin`, so that nobody pushes by accident. With `--sensitive-data-removal`, it stays. Then:

```bash
git remote -v
git push --force --mirror origin
```

```text
origin	/home/you/secret-lab/server.git (fetch)
origin	/home/you/secret-lab/server.git (push)
Enumerating objects: 16, done.
Counting objects: 100% (16/16), done.
Delta compression using up to 4 threads
Compressing objects: 100% (10/10), done.
Writing objects: 100% (16/16), 1.42 KiB | 1.42 MiB/s, done.
Total 16 (delta 0), reused 16 (delta 0), pack-reused 0 (from 0)
To /home/you/secret-lab/server.git
 + 44159cd...938a5e7 main -> main (forced update)
```

`--mirror` sends all branches and tags exactly as they are here. On GitHub, a protection of `main` must be lifted for this moment, and errors for `refs/pull/...` are normal: these belong to GitHub, and only its support can remove them.

**The most dangerous minute comes now.** Lena has an old clone. She runs `git pull`, as always, and her Git is set to merge (`pull.rebase false`). Git joins the old and the new history, she pushes, and the secret is back. So everybody has to clone **again**. Who still has unpushed work brings only the own commits over, with `git rebase --onto`, as you will do in the break-fix scenario.

### What is still there?

| Place | What to do |
| --- | --- |
| Old commits on the server without a sign | On your own server: `git reflog expire --expire=now --all` ends **all** entries of **all** diaries now. Then `git gc --prune=now` deletes at once everything to which no sign leads. **Look at `git stash list` before:** this list is a diary, too, so all stashes but the newest are deleted with it. This is exactly what must never happen by mistake ([Recovering lost work](/programming/git/18-recovery/)). Here, you want it. It cannot be undone |
| GitHub: old commits can still be opened by their hash, and pull requests show them | Ask the support, with the first changed commit that `filter-repo` prints |
| Forks | Belong to others. Only by asking. On GitHub, all forks of a project share **one** store: a commit from a deleted fork, even from a private one, may still be opened by its hash. So deleting the fork does not help |
| Packages, container images, build caches, logs | Delete and build again. An image keeps each earlier layer: `RUN rm token` in a later step does **not** remove it. Give secrets to a build with `RUN --mount=type=secret,...` |

### Keep them out: four lines of defence

```boxes
title From the keyboard to the server
row Where a secret can be stopped
seg 1 | It is never in the folder: a password store, environment variables | green
seg 2 | .gitignore for .env and key files | blue
seg 3 | A hook with a scanner, before each commit | orange
seg 4 | The server refuses the push, and scans everything | red
```

**1. The right place.** The program reads the secret when it starts, from an environment variable or a secret store (Vault, AWS Secrets Manager, Kubernetes Secrets). In the repository is only an example with invented values: `.env.example`.

**2. `.gitignore`.** Catches accidents with `git add .`. It does not help if the file is already followed: [Ignoring files](/programming/git/04-ignoring-files/).

**3. Before the commit.** Git can run a program of yours before each commit. It must have exactly the name `pre-commit`, lie in `.git/hooks/`, and be executable. If it ends with another exit code than 0, Git stops the commit. gitleaks does this if it finds something. `protect --staged` looks only at what is in the index:

```bash
cd ~/secret-lab/you
cat > .git/hooks/pre-commit <<'EOT'
#!/usr/bin/env bash
gitleaks protect --staged --redact --no-banner
EOT
chmod +x .git/hooks/pre-commit
echo "token=ghp_$(echo invented | sha256sum | cut -c1-36)" > notes.txt
git add notes.txt
git commit -m "Save my notes"
git status -s
```

```text title="Example run"
10:42AM INF 1 commits scanned.
10:42AM INF scan completed in 66.4ms
10:42AM WRN leaks found: 1
A  notes.txt
```

The commit was refused, the `A` shows that the file is only prepared. How to give a hook to the whole team is in [Hooks](/programming/git/27-hooks/).

**4. On the server.** GitHub has *secret scanning* and *push protection*: a push with a known pattern is refused before it is visible. It is free for public repositories. For your own pushes to public repositories, it is already on. It is the most important line, because nobody can forget to install it.

**Base64 is no protection.** `cGFzc3dvcmQ=` looks secret, but `echo cGFzc3dvcmQ= | base64 -d` makes `password` out of it, without any key. A Kubernetes file of the kind `Secret` contains exactly this. So if you find one in Git, it counts as **published**, like plain text.

If you really have to store encrypted secrets in Git, for example for GitOps, there are tools such as SOPS or Sealed Secrets. Then the repository has only the closed safe, and the key for it is somewhere else.

## Worked example

**Problem:** the call at 15:20. Your minutes.

1. **15:22** Log in to the payment service, make a new password for the test till, block the old one. Test: the old one does not work any more. *Now the danger is over.*
2. **15:30** The log of the service, from the day of the commit on. One login, last night at three. It has listed the test payments, nothing more. The same password was **not** used anywhere else? You check it. It was, in the harbour's camera. Also changed.
3. **15:45** A message to Mira and the team, without excuses: what, since when, what was seen, what is done, what comes.
4. **16:00** Where else is it? `git log --all -S` and `git grep` over all commits: two files.
5. **Is cleaning worth it?** The password is dead. But the repository is to become public in autumn. So yes, tomorrow at three, with an appointment.
6. **The next day** `filter-repo`, check, push, everybody clones again.
7. **Prevent it:** push protection on, the hook for everybody. And the real cause? The test script needed a password, and there was no place for it. Now there is one.

You write the report yourself. Asha reads it and adds a line: "I made the repository public on that afternoon. That was me." Mira reads it, too, and says only: "Good that you both wrote it down."

## Demo lab

The files are in [`labs/programming/git/21-secrets`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/21-secrets). If you have followed the page, only the last step is missing. To start afresh:

```bash
cd ~
bash ~/learn/labs/programming/git/21-secrets/teardown.sh
bash ~/learn/labs/programming/git/21-secrets/setup.sh
```

```text
Removed ~/secret-lab and ~/broken-secret
Created /home/you/secret-lab with server.git and you
```

1. Find all files and commits with `winter-harbour-4711`.
2. In a fresh clone, remove `config/payment.conf` from the whole history, and replace the password everywhere else.
3. Check it, and publish it on `~/secret-lab/server.git`.
4. Make a new clone `~/secret-lab/you2`, and delete the old one, `you`.
5. Run `check.sh`. Expected: `5 of 5 correct`.

<details>
<summary>Solution</summary>

```bash
cd ~/secret-lab
git clone -q --no-local server.git clean
cd clean
echo 'winter-harbour-4711==>REMOVED' > ../words.txt
git filter-repo --quiet --sensitive-data-removal --invert-paths --path config/payment.conf --replace-text ../words.txt > ../report.txt 2>&1
git log --all -S winter-harbour-4711 --oneline
git push -q --force --mirror origin
cd ..
git clone -q server.git you2
rm -rf you clean words.txt report.txt
bash ~/learn/labs/programming/git/21-secrets/check.sh
```

```text
ok     the password is in no commit on the server
ok     config/payment.conf is in no commit on the server
ok     the other commits are still there
ok     the menu is complete
ok     there is a fresh clone in you2
5 of 5 correct
```

(The long report is the same as above. This time, it went into a file.)

</details>

## Exercises

**Recall**

1. In which order do you act, and why?
2. Why does a commit that deletes the secret not help?
3. Which copies can you not reach?

**Apply**

4. Your last commit contains `.env`. Nothing is pushed. Repair it.
5. Search in all commits of all branches for the text `BEGIN OPENSSH PRIVATE KEY`.
6. Remove the folder `customers/` from the whole history.

**Troubleshoot**

7. Two days after the cleaning, the secret is in `main` again. What has happened?
8. gitleaks finds nothing, but a colleague shows you a password in `config.yaml`. Why?
9. After the cleaning, an old link to a commit on GitHub still shows the password. Why, and what now?

**Design**

10. Write the message with which you tell your team about the cleaning. Five sentences.
11. A private repository with six years of history is to become public. How do you proceed?
12. The build needs a password for the database. Where does it belong, and where not?

<details>
<summary>Solutions</summary>

1. Make it invalid, look for traces, clean up, prevent it. Because copies cannot be brought back, and the danger only ends with the first step.
2. The earlier commits are still there, and everybody can open them.
3. Forks, other people's clones, backups, build caches, and what robots have copied.
4. `git rm --cached .env`, add `.env` to `.gitignore`, `git add .gitignore`, `git commit --amend`. If the secret was important, change it anyway.
5. `git log --all -S 'BEGIN OPENSSH PRIVATE KEY' --oneline`
6. In a fresh clone: `git filter-repo --invert-paths --path customers/`
7. Somebody has gone on working with an old clone and has pushed. Clean it again, and this time make sure that all have cloned anew.
8. The password has no known pattern and is not random enough. A scanner is a net with holes. You can add your own rules.
9. The old commit has no sign any more, but the server still keeps it. Ask GitHub's support. And the password has been invalid for a long time, hasn't it?
10. For example: "On Thursday at 15:00 we clean the history of `menu`. Please push everything before that. After 15:00, do not push and do not pull. When I write 'finished', delete your clone and clone again. If you have something unfinished, come to me, do not merge it."
11. Scan the whole history, also for names, customer data and internal addresses. Often simpler: a new repository with only the present state, and keep the old one privately. Check licences, too.
12. In the secret store of the CI system or in Vault, and into the build as an environment variable or through OIDC. Not in the repository, not in the image, not in the log. And think of the branches: whoever may push any branch can change the file of the pipeline there, and print the secrets. So bind the ones for production to a protected branch or environment.

</details>

## Break-fix scenario

Time limit: 25 minutes. Run the script (it needs `git-filter-repo`):

```bash
bash ~/learn/labs/programming/git/21-secrets/break.sh
```

```text title="Example run"
Broken. The server is /home/you/broken-secret/server.git, Lena's clone is /home/you/broken-secret/lena
```

**What Asha reports:** "Yesterday, we cleaned the history. This morning, the scanner reports the password again, on the server. Lena says she has done nothing. She has only sold water."

Look at `~/broken-secret/lena`. Find out what has happened. Then get the secret off the server again, **without** losing Lena's commit "Sell water".

<details>
<summary>Hint</summary>

`git log --oneline --graph` in Lena's clone. There are two series of commits with nearly the same names. Which one is the clean one? The merge has two parents: `HEAD^1` was Lena's side, `HEAD^2` came from the server.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-secret/lena
git log --oneline --graph
git log -S winter-harbour-4711 --oneline
```

```text
*   e117737 (HEAD -> main, origin/main, origin/HEAD) Merge branch 'main' of /home/you/broken-secret/server
|\
| * 7fdcf36 Sell cocoa
| * b4faf39 Remove the password
| * 403d707 Test the payment service
| * 32f3da5 Sell tea
* | 34b6c99 Sell water
* | 71b3674 Sell cocoa
* | 67ac2ef Remove the password
* | 81ebf9e Test the payment service
* | 3e9f7b6 Sell tea
* | 3303011 Connect the payment service
|/
* 5cc0e41 Add the menu
67ac2ef Remove the password
81ebf9e Test the payment service
3303011 Connect the payment service
```

The right side is the clean history. Lena had an old clone, and `git pull` has joined the two. With her push, all old commits went back to the server.

She needs the clean side, `HEAD^2`, and of her own work only one commit, the last one before the merge. So put this one on the clean side:

```bash
git branch clean HEAD^2
git branch water HEAD^1
git rebase -q --onto clean water~1 water
git log --oneline
```

```text
18a8d12 (HEAD -> water) Sell water
7fdcf36 (clean) Sell cocoa
b4faf39 Remove the password
403d707 Test the payment service
32f3da5 Sell tea
5cc0e41 Add the menu
```

Check it, and publish it:

```bash
git log water -S winter-harbour-4711 --oneline
cat menu.txt
git push -q --force origin water:main
git --git-dir=../server.git log --oneline main
```

```text
Coffee 3.70
Tea 3.10
Cocoa 3.90
Water 2.00
18a8d12 (HEAD -> main) Sell water
7fdcf36 Sell cocoa
b4faf39 Remove the password
403d707 Test the payment service
32f3da5 Sell tea
5cc0e41 Add the menu
```

Then Lena deletes her clone and gets a new one. In future, the server can help: a hook there, or push protection, would have refused the old commits.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What comes first after a leak?
- `git filter-repo`
+ Make the secret invalid
- Tell nobody
! The danger ends at the lock, not at the photo.

? You delete the password from the file and commit. Who can still read it?
- Nobody
- Only administrators
+ Everybody with a clone
! It is in the older commits.

? Type the option of `git log` that finds commits in which the number of a text has changed.
~ -S
! Together with `--all`, over all branches.

? A token was public for ten minutes, then you deleted the repository. Is it safe?
- Yes
+ No, treat it as known
- Yes, if nobody has starred it
! Programs read new commits within minutes.

? Why does `filter-repo` need a fresh clone?
- It is faster
+ So that nothing is lost that exists only in your working clone
- Because of the network
! It rewrites everything. A fresh clone can be thrown away.

? What must colleagues do after the cleaning?
- `git pull`
- Nothing
+ Delete their clone and clone again
! A pull would bring the old commits back.

? A scanner reports "no leaks found". What does this mean?
- There is no secret in the repository
+ It has not found any known pattern
- The scanner is broken
! `winter-harbour-4711` looks like any other word.

? Which line of defence cannot be forgotten by anybody on their own laptop?
- `.gitignore`
- The hook before the commit
+ The check on the server
! For example GitHub's push protection.

? Where does an example file with invented values belong?
+ Into the repository, for example `.env.example`
- Nowhere
- Into `.gitignore`
! So everybody knows which values are needed.

? The secret has been made invalid. Must you always clean the history?
- Yes, always
+ No, often the price is higher than the use
- Only on Fridays
! Clean it for personal data, or before it is published.
```

## Common mistakes

- **Beginning with the cleaning.** It takes hours. In this time, the door is open.
- **Forgetting that a password is used twice.** Look for all places.
- **Cleaning only `main`.** Other branches and tags lead to the old commits, too.
- **Writing the secret into the ticket** while reporting it. "The password winter-..." Now it is there as well.
- **Looking for somebody to blame.** Then the next one will not report it. Whoever says it after five minutes has done something good.

## In production

- **Short-lived secrets** make most of this page unnecessary. A token that lives for one hour is not worth stealing. For pipelines, use OIDC: [SSH keys, tokens and access](/programming/git/14-authentication/#in-production).
- **Change them regularly and automatically.** If you have never replaced a password, you will do it for the first time in an emergency.
- **Canary tokens:** a false key, put there on purpose. Nobody has a reason to use it. If it is used, somebody is in the house.
- **Terraform** writes secrets into its state file. It does not belong in Git either.

## Oral questions

1. *A colleague has pushed an AWS key. What do you do?* Strong answer: invalid at once, logs, rights, inform; then decide about cleaning; prevention. ([The key under the doormat](#the-key-under-the-doormat))
2. *Why is a delete commit not enough?* Strong answer: history, clones, forks; the commit as a signpost. ([Why deleting is not enough](#why-deleting-is-not-enough))
3. *When do you rewrite the history, and what is the price?* Strong answer: data that cannot be made invalid, publication; all hashes, clones, pull requests. ([Is cleaning worth it?](#is-cleaning-worth-it))
4. *How do you clean a history?* Strong answer: appointment, fresh clone, filter-repo, check, force with mirror, everybody clones again; remains on the server. ([Clean the history](#clean-the-history-git-filter-repo))
5. *How do you prevent secrets in Git?* Strong answer: store, ignore, hook, server; short-lived ones. ([Four lines of defence](#keep-them-out-four-lines-of-defence))

## Cheat sheet

| Task | Command |
| --- | --- |
| Search for a text everywhere | `git log --all -S 'TEXT' --oneline` |
| In which files? | `git grep 'TEXT' $(git rev-list --all)` |
| Scan the whole history | `gitleaks detect --redact -v` |
| Before the commit | `git diff --staged`, `gitleaks protect --staged` |
| Not pushed yet | `git commit --amend`, or `git rebase -i` |
| Remove a file from everything | `git filter-repo --invert-paths --path FILE` |
| Replace a text everywhere | `git filter-repo --replace-text LIST` |
| Publish | `git push --force --mirror origin` |
| Really delete on your own server | `git reflog expire --expire=now --all`, `git gc --prune=now` |

## Primary sources

- [GitHub: Removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)
- [git-filter-repo](https://github.com/newren/git-filter-repo), [gitleaks](https://github.com/gitleaks/gitleaks)
- [OWASP: Secrets management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)

```next
You have found what was lost, proven what was broken, and removed what was secret. Stage 4 is done. If something with Git goes wrong in this company, they call you.
Late in the evening, Lena asks a question to which you have no answer: "The hash is calculated from the content, I know. But the content of **what**? I made the same file twice, in two repositories, with the same message. The two commits have different hashes. And could I make a commit without `git commit`, with my own hands?" You can. In the next lesson, you will.
/programming/git/22-objects/ | Blobs, trees and commits
```
