---
title: Large files and large repositories
description: Git LFS for films and pictures, sparse checkout and partial clones for huge projects, the settings that make Git fast, and how to decide between one repository and many.
sidebar:
  label: Large repositories
  order: 30
---

*Tested with Git 2.53.0 and Git LFS 3.7.1 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
Asha's order: product films, print files, fonts. 60 gigabytes. Meanwhile, the developers have put their five projects together into one repository, "so that everything fits together".
Lena only wants to change the opening hours on the kiosk page. She clones. She fetches a coffee. She drinks it. She gets a second one.
"For one line?", she asks.
You look at her screen. Then you type one command, and four seconds later she can work. In a repository of 60 gigabytes.
```

```guess
? What does Git LFS put into the repository instead of a film of 3 GB?
- A smaller version of the film
- Only the first picture
+ Three lines of text
! A pointer: version, hash and size. The film itself lies in another store.
```

## The basics first

### "Large" can mean three things

Before you do anything: what is too large? Each has a different answer.

```cards
file | A few huge files | Films, pictures, models. Git LFS stores them beside Git
clock | A long history | Hundreds of thousands of commits, old contents. A partial clone brings only what is needed
folder | Very many files | One repository for everything. Sparse checkout shows only your part
```

### Git LFS in one picture

LFS stands for *Large File Storage*. It is an extension, not a part of Git. It uses the filters that you know from [Attributes](/programming/git/26-configuration/#what-else-gitattributes-can-do):

```scene
title Where does the film go?
f camera 8,0.8 "film.mp4" "3 GB, in the folder"
l gear 42,0.8 "Filter lfs" "at git add"
g folder 78,0.1 "Git" "pointer, 3 lines"
s disk 78,1.5 "LFS store" "the 3 GB"
step At `git add`, the filter takes the film out of the stream ... | f>l "" blue | hi f,l
step ... and gives Git only a **pointer**: a small text with the hash of the film. | l>g "130 bytes" green | hi g
step The film itself goes into the LFS store, at `git push` also on the server. | l>s "3 GB" orange | hi s
step At `git switch` or `clone`, the filter reads the pointer and fetches exactly **this one** version of the film. The other 40 versions stay on the server. | s>l "only the needed one" orange ; l>f "" blue | hi f
```

So a clone stays small, although the project contains 40 versions of a film.

:::tip[First visit?]
Remember which tool is for what: **LFS** for large files, **`--filter=blob:none`** for a long history, **sparse checkout** for many folders. And the cheapest way: do not put it into Git at all.
:::

## Why this matters

Everything that is once in the history stays there, for everybody, for ever. A team commits a new print file of 200 MB each week. Nobody notices anything for a year. Then a clone takes 40 minutes, the builds queue up, and the only repair is to rewrite the history with 25 people.

The decision that prevents this takes one line in `.gitattributes`. But it must be made **before** the first large file. This is why you should know the tools before you need them.

## Objectives

After this page you can:

- find out why a repository is slow, and choose the right measure
- set up Git LFS, recognise pointers, and repair the typical faults
- work in a huge repository with only your folders
- turn on the settings that speed up `git status` and `git log`
- discuss one repository or many

## Prerequisites

- [Packs and transfer](/programming/git/24-packs-and-transfer/), with the three kinds of clones
- [Configuration and attributes](/programming/git/26-configuration/)

## Mental model

A library. LFS: the films are not on the shelf, there is only a card "Film no. 2e37..., ask at the desk". Sparse checkout: you have a desk, and on it lie only the three books that you need, although the library has two million. Partial clone: you have the complete catalogue at home, and the books are brought when you open them.

| Slow is ... | Because of | Measure |
| --- | --- | --- |
| `git clone`, `git fetch` | Old, large contents | `--filter=blob:none`, LFS for the future |
| `git status`, `git add` | Many files in the folder | Sparse checkout, `core.fsmonitor`, `core.untrackedCache` |
| `git log --graph`, `merge-base` | Many commits | `commit-graph`, by `git maintenance` |
| The build | Always a full clone | `--depth 1` or `--filter`, a cache |

## In depth

### Measure first

```bash
bash ~/learn/labs/programming/git/30-large-repositories/setup.sh
cd ~/large-lab
git clone -q mono.git all
cd all
echo "files: $(git ls-files | wc -l), commits: $(git rev-list --count --all)"
git count-objects -vH | grep size-pack
du -sh --exclude=.git .
```

```text title="Example run"
Created /home/you/large-lab/mono.git (15M) and /home/you/large-lab/media.git
files: 206, commits: 6
size-pack: 14.33 MiB
8.1M	.
```

Three numbers tell you which of the three cases you have: how many files, how many commits, how much archive in comparison with the folder. In [Find what is large](/programming/git/24-packs-and-transfer/#find-what-is-large), there is the command for the largest contents.

| Number | Here | When it counts as many (roughly) |
| --- | --- | --- |
| Files | 206: few | From about 100,000 on, `git status` becomes slow |
| Commits | 6: few | From some 100,000 on, `git log --graph` becomes slow |
| Archive and folder | 14 MB against 8 MB | The archive is larger than the folder, although it is compressed: old, large contents lie in it |

So this repository has only the third problem: each clone fetches old contents that hardly anybody needs.

### Sparse checkout: only my folders

Lena works on the kiosk page and needs the `library` for it. Nothing else:

```bash
cd ~/large-lab
git clone -q --filter=blob:none --sparse "file://$PWD/mono.git" lena
cd lena
ls
git sparse-checkout set kiosk
ls
git sparse-checkout add library
git sparse-checkout list
git status
```

```text title="Example run"
remote: Enumerating objects: 1, done.
remote: Counting objects: 100% (1/1), done.
remote: Total 1 (delta 0), reused 1 (delta 0), pack-reused 0 (from 0)
Receiving objects: 100% (1/1), 72 bytes | 72.00 KiB/s, done.
README.md
remote: Enumerating objects: 41, done.
remote: Counting objects: 100% (41/41), done.
remote: Total 41 (delta 0), reused 41 (delta 0), pack-reused 0 (from 0)
Receiving objects: 100% (41/41), 1.43 MiB | 91.64 MiB/s, done.
README.md  kiosk
remote: Enumerating objects: 41, done.
remote: Counting objects: 100% (41/41), done.
remote: Total 41 (delta 0), reused 41 (delta 0), pack-reused 0 (from 0)
Receiving objects: 100% (41/41), 1.43 MiB | 81.46 MiB/s, done.
kiosk
library
On branch main
Your branch is up to date with 'origin/main'.

You are in a sparse checkout with 41% of tracked files present.

nothing to commit, working tree clean
```

- `--sparse` begins with only the files at the top.
- `set` chooses folders, `add` adds more, `list` shows them.
- `disable` brings everything back.
- You always choose whole folders. With `set shop/till`, you get `shop/till` with everything in it, and also the files that lie **directly** in `shop` and at the top. The neighbour `shop/office` stays away.
- `git status` says how much you see of it.
- The choice belongs to one [worktree](/programming/git/10-stash-and-worktrees/). Others that already exist stay complete. A new one begins with a copy of your choice: `git sparse-checkout disable` in it brings everything.

The commits still contain **everything**. You see less, but you do not have another repository. Merges of parts that you do not see run in the archive, without files. If there is a conflict in there, Git brings exactly this file out.

`git ls-files -t` shows the state of each file: `H` lies on the disk, `S` (*skip*) belongs to the commit, but is not written out. And if you add a file in a folder that you have not chosen, Git refuses:

```text title="Example"
The following paths and/or pathspecs matched paths that exist
outside of your sparse-checkout definition, so will not be
updated in the index:
b/new
```

Either you add the folder (`git sparse-checkout add b`), or, for this one time, `git add --sparse b/new`.

Compare the sizes:

```bash
cd ~/large-lab
du -sh all/.git lena/.git | cat
git -C lena log --oneline -3
```

```text title="Example run"
15M	all/.git
3.2M	lena/.git
13dba9b (HEAD -> main, origin/main, origin/HEAD) New photo 5
35c5999 New photo 4
2a18812 New photo 3
```

With `--filter=blob:none`, Git has not even fetched the photos of the other folders. The combination of both is the answer for huge repositories. This was Lena's four seconds.

In a build job, it is the same:

```yaml title="GitHub Actions"
- uses: actions/checkout@v6   # in real life the full hash, see "Signing"
  with:
    filter: blob:none
    sparse-checkout: |
      kiosk
      library
```

### Git LFS: set up

```bash norun
sudo apt install git-lfs
```

```bash
git lfs install
git config --global --get-regexp 'filter.lfs'
```

```text
Git LFS initialized.
filter.lfs.clean git-lfs clean -- %f
filter.lfs.smudge git-lfs smudge -- %f
filter.lfs.process git-lfs filter-process
filter.lfs.required true
```

`git lfs install` is needed once per person. It enters the filter, in four lines: `clean` runs at `git add`, `smudge` when taking out, and `%f` stands for the name of the file. `process` is the same for many files at once, with one program that keeps running, because this is faster. `required true` means: if the filter fails, Git stops, and does not quietly store the whole file. In the repository, you then say which files it is for:

```bash
cd ~/large-lab
git clone -q media.git media 2> /dev/null
cd media
git switch -q -C main
git lfs track "*.mp4"
cat .gitattributes
head -c 3000000 /dev/urandom > film.mp4
git add .gitattributes film.mp4
git commit -q -m "Add the film"
git show HEAD:film.mp4
git lfs ls-files --size
git push origin main
```

```text title="Example run"
Tracking "*.mp4"
*.mp4 filter=lfs diff=lfs merge=lfs -text
version https://git-lfs.github.com/spec/v1
oid sha256:932ee074f6a7ce49262196dcadec8293e83d90a4b07f590fbbe87540f01f0797
size 3000000
932ee074f6 * film.mp4 (3.0 MB)
Uploading LFS objects: 100% (1/1), 0 B | 0 B/s, done.
Enumerating objects: 4, done.
Counting objects: 100% (4/4), done.
Delta compression using up to 4 threads
Compressing objects: 100% (3/3), done.
Writing objects: 100% (4/4), 398 bytes | 398.00 KiB/s, done.
Total 4 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
To /home/you/large-lab/media.git
 * [new branch]      main -> main
```

`git show` prints what is really in Git: the pointer. The hash is a SHA-256 of the film, so once again, the name is the content. In `git lfs ls-files`, the star means that the film itself is there. A minus would mean: only the pointer. During the push, the film goes to the LFS store first, then the commit to Git. (`0 B` is no mistake: our server is only a folder on the same disk, so the film was copied and not sent. A real server shows the size. `head -c N /dev/urandom` takes the first N random bytes, so this is an invented film.) On your computer, all films lie in `.git/lfs/objects`.

:::caution[The order matters]
First `git lfs track` and `.gitattributes`, **then** `git add`. A file that is already in Git as a normal one becomes an LFS file only when it is added again, for example by the next `git add .`. The old versions stay in the history.
:::

### What LFS costs

```cards
server | The server must speak LFS | GitHub, GitLab and others can do it. The store often costs extra, by size and by download. A build that fetches 5 GB 60 times a day becomes visible on the bill
gear | A program for everybody | If `git-lfs` is not installed, people see the pointer instead of the picture
cable | Normally HTTPS | Also if your remote is SSH: SSH only gets the permission. A network that lets only port 22 out clones the commits, but not the films
letter | Files are not joined | Two people change the same picture: one version wins. Locks help, see below
no | Limits | On GitHub, a file in LFS may have 2 to 5 GB, depending on the plan. Without LFS, the end is at 100 MB
disk | Backup | A mirror of the Git repository contains only the pointers. `git lfs fetch --all` gets the films
```

For builds, first clone only pointers, then get only what is needed:

```bash norun
GIT_LFS_SKIP_SMUDGE=1 git clone ADDRESS
git lfs pull --include="images/logo*"
```

### The large files are already in Git

First look. `git lfs migrate info --everything` changes nothing, and shows how much each kind of file takes. Often one kind is guilty of nearly all of it. Then decide:

```mermaid
flowchart TD
  Q1{"Is the old history<br/>a problem?"}
  Q1 -->|"no, only the future"| T["git lfs track<br/>no new hashes"]
  Q1 -->|"no, but the present<br/>files should be small"| N["migrate import<br/>--no-rewrite<br/>one new commit"]
  Q1 -->|"yes, each clone<br/>is too large"| E["migrate import<br/>--everything<br/>all hashes new"]
```

| You want | Command | Price |
| --- | --- | --- |
| New files go into LFS, and old ones as soon as they are added again (`git status` shows them as changed at once) | `git lfs track "*.mp4"` | None. The past stays large |
| Also the files of today | `git lfs migrate import --no-rewrite FILE` | One new commit. The past stays large |
| The whole history | `git lfs migrate import --include="*.mp4" --everything` | New hashes for everybody, as in [Secrets](/programming/git/21-secrets/) |
| Back, away from LFS | `git lfs untrack "*.psd"`, `git add --renormalize .`, commit | One new commit |

With `--no-rewrite`, the rule must already be committed in `.gitattributes`. Commit all your other changes first. Because of the new rule, `git status` still shows the file as changed, so the command asks whether it may overwrite your folder (`All uncommitted changes will be lost!`). If nothing else is open, answer `y`. After both kinds of import, only the pointer lies in the folder. `git lfs checkout` brings the real file back.

:::caution[Two things that a rewrite does not do]
- **It does not empty the LFS store of the server.** The films stay there, and cost money. On GitHub, the way without help is to delete the repository and make it anew. But then its issues, pull requests, stars and forks are gone, too! If you cannot do without them, ask the support to remove the films.
- **It does not know that `LOGO.PSD` is a `*.psd`.** The rules count upper and lower case on Linux. Write a second line.
:::

<details>
<summary>When something goes wrong: missing films, locks, a strange address</summary>

| What you see or want | What it is, and what helps |
| --- | --- |
| `Smudge error: Error downloading film.mp4 ... remote missing object` | Somebody pushed the pointer, but the film never reached the store. Find a person who still has it (`git lfs ls-files` shows a star there). This person runs `git lfs push --all origin` |
| `lfs.allowincompletepush` | It only switches off the check that otherwise stops such a push. The next person gets the error above |
| "I am working on this picture" | `git lfs lock FILE`, and after the push `git lfs unlock FILE`. (The server must support locks) |
| Nobody should forget the lock | `git lfs track --lockable "*.psd"`: such files are read-only on purpose, until you lock them |
| Who has locked what? | `git lfs locks` |
| Somebody is on holiday, and the file is locked | `git lfs unlock --force FILE`, but first ask about work that is not pushed |
| `.lfsconfig` in a strange pull request | Look at it! It can contain another address for the LFS store. Whoever takes it over sends their films, and perhaps their login, to this address |

</details>

### Is it for Git at all?

Ask three questions, before you take LFS:

1. **Can it be made anew?** Then it does not belong in it (`.gitignore`): packages, compiled programs, thumbnails.
2. **Must the version fit the code exactly?** Pictures of a page, test data: LFS is good for them.
3. **Is it data?** Films for customers, backups, data sets: they belong into an *object store*, with versions turned on. (This is a service on the internet for files of any size, each with an address. S3 is the one of Amazon. It has nothing to do with the objects of Git.) In Git, there is only a small file with the address and the hash.

### Settings that speed things up

**The easiest way** is `scalar`, a program that comes with Git. It makes a partial, sparse clone, chooses good settings (most of those in the table below), and turns on the maintenance in the background:

```bash norun
scalar clone ADDRESS
scalar register
```

The first line makes a new clone. (Your files are then in `NAME/src`, and at first only those at the top. `git sparse-checkout add FOLDER` brings more.) The second one, typed in a clone that you already have, brings only the settings and the maintenance. The clone stays complete: it does not become partial or sparse.

These are the settings, one by one:

```bash
cd ~/large-lab/all
git config core.untrackedCache true
git config index.version 4
git commit-graph write --reachable --changed-paths
ls .git/objects/info/
```

```text
commit-graph
```

| Setting | Effect |
| --- | --- |
| `core.untrackedCache true` | Remembers which folders contained nothing new |
| `core.fsmonitor true` | A small helper watches the folder, so that `git status` need not look everywhere. Built in on Windows and macOS, on Linux only in newer versions |
| `commit-graph`, with `--changed-paths` | A list of all commits with parents, tree, date and a number for their depth. So Git need not unpack each commit, and knows when it can stop searching. Speeds up `log --graph`, `merge-base`, `branch --contains`, and `git log -- FILE` |
| `index.version 4` | A smaller index with long paths |
| `feature.manyFiles true` | Several of these settings at once |

One thing is easily overlooked: the index itself. With 900,000 files, it is a file of many megabytes, and nearly each command reads it, also in a sparse checkout. `git sparse-checkout set --cone --sparse-index FOLDER` writes only **one** line for each folder that you do not see. (`--cone` means: only whole folders. This is the default, and the way that you have used above. The sparse index needs it.)

### One repository or many?

| | One for everything (monorepo) | One per project |
| --- | --- | --- |
| Changing two parts together | One commit, one pull request | Several, in the right order |
| Which versions fit together? | Those in the same commit | Must be written down and tested |
| Rights | For all or nobody. `CODEOWNERS` for reviews | Exact per repository |
| Builds | Must find out what has changed | Simple |
| Tools | Need care: path filters, or build tools that know which part depends on which (Bazel, Nx, Turborepo) | Standard |
| Danger | Slow, everything gets entangled | Copies, nine blues |

There is no right answer, only one that fits. Ask: **what changes together?** This belongs together. Large companies do both successfully. What really does not work is a monorepo without a build that builds only the changed parts.

And if a folder should move out? Take a fresh clone, and then `git filter-repo --subdirectory-filter billing`. Only this folder remains, with its history, and its content is now at the top. Push it to a new, empty repository. All hashes are new, so keep the old repository for old references. The opposite, two into one with both histories: `git subtree add --prefix=api ADDRESS main` ([without `--squash`](/programming/git/29-submodules/#subtree-really-bring-the-files-in)).

And this one is simple with Git, because each folder has a hash:

```bash
git diff --name-only HEAD~1 HEAD | cut -d/ -f1 | sort -u
```

```text
website
```

The last commit has changed only `website`, so only this must be built. In pipelines, you write it as a path filter. Do not forget: if `library` changes, everything that uses it must be built.

## Worked example

**Problem:** the website shows no film, but the page works. On the server, `film.mp4` has 132 bytes.

1. **Look inside,** before you think of the camera:

   ```bash
   cd ~/large-lab
   GIT_LFS_SKIP_SMUDGE=1 git clone -q media.git server
   ls -l server/film.mp4 | cut -d' ' -f5
   head -2 server/film.mp4
   ```

   ```text title="Example run"
   132
   version https://git-lfs.github.com/spec/v1
   oid sha256:932ee074f6a7ce49262196dcadec8293e83d90a4b07f590fbbe87540f01f0797
   ```

2. **Recognise it:** a pointer. The machine cloned without fetching the films. Either LFS is not installed, or it was turned off.
3. **Repair it:**

   ```bash
   cd server
   git lfs pull
   ls -l film.mp4 | cut -d' ' -f5
   ```

   ```text
   3000000
   ```

4. **Prevent it:** install `git-lfs` in the image of the build, `lfs: true` in `actions/checkout`. And a check before the delivery: `git lfs ls-files` shows `*` for a file that is there and `-` for a pointer only.

## Demo lab

The files are in [`labs/programming/git/30-large-repositories`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/30-large-repositories). In `~/large-lab`:

1. Clone `mono.git` as `kiosk-team`: partial, and with only the folders `kiosk` and `library`. (Use the address with `file://`.)
2. In `media.git` on the server, `film.mp4` must be stored with LFS, with a rule for all `*.mp4`. If you followed the page, this is done.
3. Run `check.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash
cd ~/large-lab
git clone -q --filter=blob:none --sparse "file://$PWD/mono.git" kiosk-team
git -C kiosk-team sparse-checkout set kiosk library
bash ~/learn/labs/programming/git/30-large-repositories/check.sh
```

```text
remote: Enumerating objects: 1, done.
remote: Counting objects: 100% (1/1), done.
remote: Total 1 (delta 0), reused 1 (delta 0), pack-reused 0 (from 0)
Receiving objects: 100% (1/1), 72 bytes | 72.00 KiB/s, done.
remote: Enumerating objects: 82, done.
remote: Counting objects: 100% (82/82), done.
remote: Compressing objects: 100% (2/2), done.
remote: Total 82 (delta 0), reused 82 (delta 0), pack-reused 0 (from 0)
Receiving objects: 100% (82/82), 2.86 MiB | 108.61 MiB/s, done.
ok     kiosk-team has only kiosk, library and the files at the top
ok     kiosk-team is a partial clone
ok     kiosk-team/.git is smaller than 5 MB
ok     *.mp4 goes to LFS, also for all others
ok     in Git, film.mp4 is only a pointer
ok     the film itself is in the LFS store of the server
6 of 6 correct
```

</details>

## Exercises

**Recall**

1. Which three kinds of "too large" are there, and which tool belongs to each?
2. What is in an LFS pointer?
3. What is the difference between sparse checkout and partial clone?

**Apply**

4. Put all `*.psd` files into LFS, with the rule for everybody.
5. Bring all folders back in a sparse clone.
6. Show which files are in LFS, and whether they are really there.

**Troubleshoot**

7. `git lfs track "*.png"` was run, but the push still takes for ever, and `git lfs ls-files` is empty. Why?
8. `smudge filter lfs failed` in a clone, `This repository is over its data quota`. What do you do right now, and what afterwards?
9. In a sparse clone, `git log -- website` shows commits, but `ls website` does not find anything. Is that an error?

**Design**

10. A team trains models with 40 GB of data. They want to put everything into Git LFS. Your advice?
11. 14 websites share styles and a library. Name two arguments for a monorepo and two against.
12. Write down which measurements you would take before and after speeding up a slow repository.

<details>
<summary>Solutions</summary>

1. Large files: LFS or outside Git. Long history: partial clone. Many files: sparse checkout.
2. Version of the format, the hash of the content (`oid sha256:`), the size.
3. Sparse: which files lie in the **folder**. Partial: which contents are in the **archive** on your computer. They go well together.
4. `git lfs track "*.psd"`, `git add .gitattributes`, commit.
5. `git sparse-checkout disable`
6. `git lfs ls-files`: `*` there, `-` only the pointer.
7. The files were already in Git. The rule applies to what is added anew: `git add --renormalize .`. The old versions are only removed by `git lfs migrate import`.
8. Now: `GIT_LFS_SKIP_SMUDGE=1 git clone ...`, then you have the code. Afterwards: raise the limit or look for who downloads so much (usually a build), use a cache.
9. No. The history contains everything, the folder shows only the chosen part.
10. Data into an object store with versions, in Git a small file with address and hash. There are tools for exactly this, such as DVC. LFS would be expensive, and slow with each build.
11. For: change styles and pages in one commit, one version for all. Against: rights cannot be separated, builds need path filters and more care.
12. Time for a fresh clone, `git status`, `git fetch`, `git log -- FILE`, size of `.git`, number of files, duration of the build step. All three times, on the same machine.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/30-large-repositories/break.sh
```

```text
Broken. The website is /home/you/broken-lfs/website, the server is /home/you/broken-lfs/media.git
```

**What Asha reports:** "My film does not play on the website, but Ben's trailer does. And the odd thing is: I have done everything with LFS, as it should be. Ben does not even have LFS installed. And **his** is the one that works!"

Look into `~/broken-lfs/website`. Make the film play. Then find out what is wrong with the trailer, and repair it on the server for the future, without rewriting the history.

<details>
<summary>Solution</summary>

```bash
cd ~/broken-lfs/website
ls -l *.mp4 | cut -d' ' -f5-
cat .gitattributes
git lfs ls-files
git show HEAD:trailer.mp4 | wc -c
```

```text title="Example run"
    132 Dec 24 11:04 film.mp4
2000000 Dec 24 11:04 trailer.mp4
*.mp4 filter=lfs diff=lfs merge=lfs -text
0cc54e1d06 - film.mp4
2000000
```

The film is a pointer, because the clone was made without LFS. And the trailer lies in Git with its full size, although the rule demands LFS: on Ben's computer, no filter was installed, so nobody has replaced the file.

```bash
git lfs pull
git status -s
git add --renormalize .
git commit -q -m "Store the trailer with LFS"
git push -q
git lfs ls-files
ls -l *.mp4 | cut -d' ' -f5
```

```text title="Example run"
 M trailer.mp4
0cc54e1d06 * film.mp4
edf3d2afd5 * trailer.mp4
3000000
2000000
```

Why ` M trailer.mp4`, although nobody has touched it? The rule now works on this computer and wants a pointer, but the commit holds 2 MB. So for Git, the two are different. `--renormalize` stores the pointer. The 2 MB from Ben's commit stay in the history. For one trailer, that is all right. So that it does not happen again, the server or the pipeline should check it: `git lfs fsck --pointers` ends with an error if a file should be a pointer and is not.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does Git LFS store in the Git repository?
- The compressed file
+ A pointer with hash and size
- Nothing
! The file itself lies in the LFS store.

? In which file is it written which files go to LFS?
= .gitattributes
! `git lfs track` writes it. It must be committed.

? A picture has 130 bytes and begins with `version https://git-lfs...`. What is the matter?
- The picture is damaged
+ It is the pointer, the file was not fetched
- The server is full
! `git lfs pull` fetches it.

? What does sparse checkout change?
+ Which files lie in your folder
- Which commits you have
- What the others see
! The commits still contain everything.

? Type the command with which only the folder `kiosk` is shown.
= git sparse-checkout set kiosk
! `git sparse-checkout disable` brings back all.

? A clone is large because of old contents. Which option helps?
- `--sparse`
+ `--filter=blob:none`
- `--branch main`
! Old contents are fetched only when needed.

? You run `git lfs track "*.zip"` after the ZIP files are already in Git. What happens to the old versions?
- They move to LFS
+ They stay in the history
- They are deleted
! Only `git lfs migrate import` changes this, and rewrites the history.

? What belongs least into Git?
- Shell scripts
- Configuration
+ Finished installation packages
! They can be made anew from the source.

? What is the most important question for "one or many repositories"?
- How many people are there?
+ What changes together?
- Which language is used?
! What always changes together belongs together.

? Which program comes with Git and sets up large repositories with good settings?
= scalar
! `scalar clone` makes a partial, sparse clone with maintenance.
```

## Common mistakes

- **LFS as a cure afterwards.** It helps the future. The past stays large.
- **LFS for everything.** Small icons are fine in Git. Each LFS file is an additional download.
- **Forgetting LFS in the backup** and in the move to another server.
- **A sparse checkout without a filter,** and being surprised that the clone still takes long.

## In production

- **Build caches:** keep a mirror near the machines, and use `git clone --reference-if-able /cache/mono.git --dissociate`. Then only the difference is fetched. (See the note below.)
- **Merge queue and monorepo** belong together: with many changes per hour, everybody would otherwise be updating their branch all the time. See [Pull requests](/programming/git/15-pull-requests/).
- **Watch the growth:** a weekly job that writes down `size-pack` and the ten largest new files finds the party video in the first week.
- **Files in an object store:** turn on versions there, and store the SHA-256 in Git. Then a build can prove that it used exactly this file.

:::note[Borrowed objects]
`--reference` means: borrow the objects from the mirror. The clone then has only a path to it, in `.git/objects/info/alternates`. If the mirror is deleted or cleaned, you get `fatal: bad object HEAD`. So take `--dissociate`, too: it copies what was borrowed, and the clone stands on its own feet. Is it too late already? Put the mirror back to the same place, `git repack -a -d`, then delete the file `alternates`.
:::

## Oral questions

1. *How does Git LFS work?* Strong answer: filter, pointer, store; only the needed version; prices and typical faults. ([Git LFS in one picture](#git-lfs-in-one-picture))
2. *A clone takes 30 minutes. What do you do?* Strong answer: measure which of the three; filter, sparse, depth; then the cause. ([Measure first](#measure-first))
3. *Monorepo or many repositories?* Strong answer: what changes together; two arguments each; requirements for the build. ([One repository or many?](#one-repository-or-many))
4. *What is the difference between shallow, partial and sparse?* Strong answer: commits, contents, folder. ([Mental model](#mental-model))
5. *Which files do not belong into Git, not even with LFS?* Strong answer: can be made anew, data; object store with hash. ([Is it for Git at all?](#is-it-for-git-at-all))

## Cheat sheet

| Task | Command |
| --- | --- |
| Clone only a part | `git clone --filter=blob:none --sparse ADDRESS` |
| Choose folders | `git sparse-checkout set A B`, `add C`, `disable` |
| Set up LFS (per person) | `git lfs install` |
| Which files | `git lfs track "*.mp4"`, then commit `.gitattributes` |
| Fetch the files | `git lfs pull` (`git lfs fetch` only into the store, then `git lfs checkout` puts them into the folder) |
| Free space on your disk | `git lfs prune` deletes old films that are pushed. Git fetches them again if necessary |
| Overview | `git lfs ls-files --size` |
| Only pointers | `GIT_LFS_SKIP_SMUDGE=1 git clone ADDRESS` |
| Check | `git lfs fsck` |
| Settings for many files | `git config feature.manyFiles true`, `scalar register` |

## Primary sources

- [Git LFS](https://git-lfs.com/), [GitHub: About Git Large File Storage](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage)
- [git-sparse-checkout](https://git-scm.com/docs/git-sparse-checkout), [scalar](https://git-scm.com/docs/scalar), [Partial clone](https://git-scm.com/docs/partial-clone)

```next
You work in a huge repository with only the part you need, and keep films out of the history.
Lena has corrected the opening hours before the coffee got cold. Late in the evening, you walk past the server room of the company that you have taken over. A grey box under a desk, with a label: "Git. Do not switch off. Tom." So **this** is where he worked before the Blue Cup. All of their code is on it. There is no second one, and nobody knows the password. Then the light flickers.
/programming/git/31-server/ | Running a Git server
```
