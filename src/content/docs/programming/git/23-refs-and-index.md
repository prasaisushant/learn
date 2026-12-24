---
title: References and the index
description: What branches, tags, HEAD and the index are on the disk, how to read any revision expression, and what add, commit, reset and switch really move.
sidebar:
  label: References and the index
  order: 23
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
Lena opens the file manager, by accident with hidden files. There is `.git`. She has been told a hundred times: "Never touch it!" She double-clicks.
`refs`, `heads`, `main`. The editor opens a file with one line. She calls: "Is this **all**? The branch on which five people have been working for a year is a text file with one line?"
"Yes", you say. "And HEAD is even shorter."
```

```guess
? How large is a branch on the disk?
- As large as all of its files
- As large as its commits
+ 41 bytes
! 40 characters and a line break. That is why making a branch takes no time, however large the project is.
```

## The basics first

### Signs are files

Objects have hashes as names, and no human being can remember those. So there are signs with readable names, the **references** or *refs*. Each one is a small file with a hash in it:

```bash
mkdir ~/signs
cd ~/signs
git init -q
echo "Coffee 3.70" > menu.txt
git add . && git commit -q -m "Add the menu"
echo "Tea 3.10" >> menu.txt
git commit -q -am "Sell tea"
git tag v1.0.0
cat .git/refs/heads/main
cat .git/refs/tags/v1.0.0
cat .git/HEAD
```

```text
673631e922ea5a7855657d4c24c53ca935e75f9e
673631e922ea5a7855657d4c24c53ca935e75f9e
ref: refs/heads/main
```

- `refs/heads/` holds the branches. (*Head* is the old word for the end of a branch.)
- `refs/tags/` holds the tags. A lightweight tag looks exactly like a branch. The only difference is that Git does not move it.
- `HEAD` contains no hash, but the name of **another** sign: "you are on `main`". This is a *symbolic* reference.

```scene
title From HEAD to the files
h eye 5,0.6 "HEAD" "ref: refs/heads/main"
m passport 38,0.6 "main" "41 bytes"
c letter 68,0.6 "Commit" "Sell tea"
t folder 97,0.6 "Tree" "the files"
step `HEAD` says on which branch you are. | h>m "" purple | hi h,m
step The branch says which commit is the newest. | m>c "" green | hi m,c
step The commit says which files belong to it, and which commit came before. | c>t "" orange | hi c,t
step A new commit: Git writes one new hash into **one** file, the one of `main`. `HEAD` stays unchanged. | h>m "" purple ; m>c "new hash" green | hi m
```

### Proof

Is it really that simple? Make a branch without Git:

```bash
git rev-parse HEAD~1 > .git/refs/heads/yesterday
git branch
git log --oneline yesterday
```

```text
* main
  yesterday
1abd14b (yesterday) Add the menu
```

`git rev-parse` translates every notation into a hash. With this command and `>`, you have made a branch. In real life, use `git update-ref`: it checks the content, locks the file, and writes the diary. But now you know that there is no magic.

:::tip[First visit?]
Remember the chain: `HEAD` → branch → commit → tree. If you know which of these four a command changes, you know the command.
:::

## Why this matters

A build server has deleted "old files" from a folder, `.git` included, by a clean-up script. Now `git status` says: `No commits yet`. The team wants to restore the backup from Sunday. That would be four days of work.

Somebody looks inside: all objects are there, 180,000 of them. Only one file is missing, `refs/heads/main`. 41 bytes. The hash is in the log of the last build. `git update-ref refs/heads/main HASH`, and everything is back.

They had taken a missing **signpost** for a destroyed **city**. Who knows how small a branch is does not get such a fright.

## Objectives

After this page you can:

- show what branches, tags, `HEAD` and remote-tracking branches are on the disk
- read and write every way of naming a commit
- explain the index as the third state between commit and folder
- say for `add`, `commit`, `reset`, `restore` and `switch` what they move
- prepare something in the index that is not in the folder
- repair damaged references

## Prerequisites

- [Blobs, trees and commits](/programming/git/22-objects/)
- [The three places](/programming/git/02-three-places/), [Undoing changes](/programming/git/05-undo/)

## Mental model

| | Folder | Index | Commit of `HEAD` |
| --- | --- | --- | --- |
| What is it? | Normal files | A list: name, mode, hash | A tree |
| Where? | On your desk | `.git/index` | `.git/objects` |
| Question | What am I working on? | What will the **next** commit be? | What was the **last** one? |

Three pictures of the same project. Nearly every command copies something from one to another, or moves a sign. `git diff` compares the first two, `git diff --staged` the last two.

## In depth

### All that is under `refs`

| Place | Content | Moved by |
| --- | --- | --- |
| `refs/heads/NAME` | Your branches | `commit`, `merge`, `rebase`, `reset` |
| `refs/tags/NAME` | Tags | Nobody |
| `refs/remotes/origin/NAME` | Your notes about the server | `fetch`, `push` |
| `refs/stash` | The newest stash | `stash` |
| `refs/pull/42/head` | Only on GitHub: pull requests | GitHub |

In addition, there are some single ones directly in `.git`: `HEAD`, `ORIG_HEAD` (before the last large jump), `MERGE_HEAD` (what is being merged in), `FETCH_HEAD` (what was fetched last).

```bash
git for-each-ref
git show-ref --head
```

```text
673631e922ea5a7855657d4c24c53ca935e75f9e commit	refs/heads/main
1abd14b0bd5b90a604e66a361f9b8b9136788df6 commit	refs/heads/yesterday
673631e922ea5a7855657d4c24c53ca935e75f9e commit	refs/tags/v1.0.0
673631e922ea5a7855657d4c24c53ca935e75f9e HEAD
673631e922ea5a7855657d4c24c53ca935e75f9e refs/heads/main
1abd14b0bd5b90a604e66a361f9b8b9136788df6 refs/heads/yesterday
673631e922ea5a7855657d4c24c53ca935e75f9e refs/tags/v1.0.0
```

`git for-each-ref` lists hash, type and full name. `git show-ref` prints nearly the same, and `--head` adds the line for `HEAD`. (Does **one** branch exist? `git show-ref --verify --quiet refs/heads/NAME` answers a script with its exit code, 0 for yes.) In scripts, use `git for-each-ref` instead of `git branch`: with `--format`, you decide what comes out. `--sort` takes the name of a field, a minus in front turns the order round, and `--count` limits the number. So this shows the branch with the newest commit:

```bash
git for-each-ref --sort=-committerdate --count=1 --format='%(refname:short), last commit on %(committerdate:short)' refs/heads
```

```text
main, last commit on 2026-03-02
```

If you write only `main`, Git searches in this order: `.git/main`, `refs/main`, `refs/tags/main`, `refs/heads/main`, `refs/remotes/main`. The first hit wins, so tags win over branches. This is the solution of Lena's riddle in [Troubleshooting](/programming/git/20-troubleshooting/#break-fix-scenario).

### Move a sign without a race

A nightly job reads `main`, calculates for a minute, and then moves `main` to its new commit. In this minute, Lena has pushed. If the job simply writes, her work is gone. `git update-ref` has a third value for this, the **expected old one**:

```bash norun
git update-ref refs/heads/main NEW OLD
```

"Put `main` to NEW, but only if it still is at OLD." Git checks and writes in **one** step, so nobody can come in between. If somebody was quicker, you read:

```text title="Example"
fatal: update_ref failed for ref 'refs/heads/main': cannot lock ref 'refs/heads/main': is at 31299b4... but expected 26f3b4b...
```

Then the job reads `main` again and starts from the beginning. It never forces. Forty zeros as OLD mean "this name must not exist yet". (This is the same idea as `--force-with-lease`, only on your own disk.) Several signs at once, all or none? `git update-ref --stdin` reads the lines `start`, `create REF NEW`, `update REF NEW OLD`, `delete REF`, `commit`. If one of them fails, none is changed.

### Many signs in one file: `packed-refs`

A repository with 20,000 tags would have 20,000 tiny files. So Git packs them together from time to time:

```bash
git pack-refs --all
find .git/refs -type f
cat .git/packed-refs
```

```text
# pack-refs with: peeled fully-peeled sorted
673631e922ea5a7855657d4c24c53ca935e75f9e refs/heads/main
1abd14b0bd5b90a604e66a361f9b8b9136788df6 refs/heads/yesterday
673631e922ea5a7855657d4c24c53ca935e75f9e refs/tags/v1.0.0
```

The folder is empty, and all are in one list. (The first line is a note for Git about the format. "peeled" means: for an annotated tag, the commit behind it is written down, too. It then stands in the line below, with a `^` in front.) If a branch moves afterwards, there is a new single file, and it wins over the old line in the list. This is important for scripts: never read `.git/refs/heads/main` directly. Ask `git rev-parse main`.

A newer way of storing them is the **reftable**, a small binary database for very many references. It has no strange cases with upper and lower case on Windows and macOS:

```bash
git init -q --ref-format=reftable ~/signs-new
ls ~/signs-new/.git/refs ~/signs-new/.git/reftable
cat ~/signs-new/.git/HEAD
```

```text
/home/you/signs-new/.git/refs:
heads

/home/you/signs-new/.git/reftable:
0x000000000001-0x000000000001-0adff78c.ref  tables.list
ref: refs/heads/.invalid
```

The `.ref` file is the database with the signs, and `tables.list` says which of these files are valid. `refs/heads` is only a dummy here. `HEAD` contains a deliberately invalid name, so that old programs do not misunderstand it. For Git 3.0, this is planned as the standard for new repositories. Your commands stay the same, only `cat` no longer helps.

### The language of revisions

Every place where a commit is needed understands these forms.

**One commit:**

| Notation | Meaning |
| --- | --- |
| `main`, `v1.0.0`, `a1b2c3d` | Sign or beginning of a hash |
| `@` | Short for `HEAD` |
| `HEAD~3` | Three steps back, always along the **first** parent |
| `HEAD^2` | The **second** parent of a merge |
| `main@{1}`, `main@{yesterday}` | From the diary of `main` |
| `@{u}`, `main@{upstream}` | The branch that is followed |
| `@{push}` | Where a plain `git push` would go. With a fork, this is another place than `@{u}` |
| `:/Sell tea` | The newest commit whose message contains this |
| `v1.0.0^{commit}` | Follow the tag until you reach a commit |

```mermaid
flowchart RL
  H["HEAD<br/>a merge"] --> P1["HEAD~1 = HEAD^1<br/>first parent"]
  H --> P2["HEAD^2<br/>second parent"]
  P1 --> G1["HEAD~2<br/>also a merge"]
  G1 --> G2["HEAD~3"]
  G1 --> G3["HEAD~2^2"]
```

**A file or a folder:**

| Notation | Meaning |
| --- | --- |
| `HEAD:menu.txt` | The file in this commit |
| `:menu.txt` | The file in the **index** |
| `HEAD^{tree}` | The main folder of this commit |

**Several commits:**

| Notation | Meaning |
| --- | --- |
| `A..B` | In B, but not in A. If one side is empty, `HEAD` is meant: `@{u}..` is what you have not pushed yet |
| `A...B` | In one of the two, but not in both |

```bash
git rev-parse HEAD~1 HEAD^1 ':/Add the menu'
git rev-parse --abbrev-ref HEAD
```

```text
1abd14b0bd5b90a604e66a361f9b8b9136788df6
1abd14b0bd5b90a604e66a361f9b8b9136788df6
1abd14b0bd5b90a604e66a361f9b8b9136788df6
main
```

The first three lines are three ways to the same commit. `--abbrev-ref` prints the short name of the sign instead of the hash, so the last line is your branch. `~` and `^` can be combined: `HEAD~2^2` is the second parent of the commit two steps back.

### Look into the index

The index, also called *staging area*, is **one** binary file. `git ls-files -s` shows it readably:

```bash
echo "Cocoa 3.90" >> menu.txt
git ls-files -s
git add menu.txt
git ls-files -s
git ls-tree HEAD
```

```text
100644 6f610e2b3a5ba7fda4899c82dd3017d947f98ef2 0	menu.txt
100644 0bd027a7ccefb4a850e5eeeaa803aa3770b010e2 0	menu.txt
100644 blob 6f610e2b3a5ba7fda4899c82dd3017d947f98ef2	menu.txt
```

Mode, hash, a number, and the name. The number is the *stage*: 0 is normal. During a conflict, there are 1, 2 and 3 instead: common ancestor, ours, theirs. You saw this in [Conflicts](/programming/git/09-conflicts/).

After `git add`, there is another hash. So `git add` has done two things: written a blob into the archive, and put its hash into the list. The tree of `HEAD` still has the old one. **The commit then only has to turn the list into a tree.** This is why it is so fast.

Notice: the index is not "the changes". It is a complete list of **all** files, as they will be in the next commit. Follow one file through a change. The numbers are the first characters of the hash of its content:

```scene
title menu.txt in three places, and the hash of its content
w folder 8,0.7 "Folder" "your file"
i box 50,0.7 "Index" "the list"
r lock 92,0.7 "Commit" "the last photo"
step Before: all three say `6f61`. `git status` has nothing to tell you. | w>i "6f61" gray ; i>r "6f61" gray | hi r
step You add the cocoa in the editor. Only the folder has the new content, `0bd0`. Index and commit still say `6f61`, so `git diff` shows something. | w>i "0bd0, not the same" red ; i>r "6f61" gray | hi w
step `git add`: the index gets `0bd0`. Now folder and index are the same, but the commit is behind. `git diff --staged` shows it. | w>i "0bd0" green ; i>r "not the same" red | hi i
step `git commit`: the list becomes a commit. All three say `0bd0`. | w>i "0bd0" green ; i>r "0bd0" green | hi r
```

It also remembers size and time of each file. So `git status` does not have to read 50,000 files, but only compares these numbers.

### Prepare without touching the folder

Because the index is its own state, you can prepare something that is not in your folder at all:

```bash
git restore --staged menu.txt
git restore menu.txt
new=$(printf 'Coffee 3.80\nTea 3.10\n' | git hash-object -w --stdin)
git update-index --cacheinfo 100644,$new,menu.txt
git diff --staged | tail -3
head -1 menu.txt
```

```text
-Coffee 3.70
+Coffee 3.80
 Tea 3.10
Coffee 3.70
```

`git update-index` changes the list directly, without looking into the folder. `--cacheinfo` writes one line into it. It wants three things, with commas and no spaces: the mode, the hash of the content, and the name.

The next commit will have 3.80, your file says 3.70. `git add -p` does exactly this: it builds a new blob from some of the pieces. A useful relative of it:

```bash
git restore --staged menu.txt
echo 'echo "delivered"' > deliver.sh
git add deliver.sh
git update-index --chmod=+x deliver.sh
git ls-files -s deliver.sh
```

```text
100755 f3232b7644cfebfca9eb7654b750d30890beb923 0	deliver.sh
```

`--chmod=+x` makes the script executable in the commit, also on Windows, where files do not have this property.

<details>
<summary>For scripts: more plumbing for the index</summary>

**A commit without a file.** `git update-index --add --cacheinfo 100644,HASH,menu.txt` writes a line into the index without any file, and `git write-tree` makes the trees out of the index and prints the hash of the top one. After that, it goes on with `commit-tree` as in the [last lesson](/programming/git/22-objects/#a-commit-by-hand).

**The plumbing has its own diffs:**

| Command | Compares |
| --- | --- |
| `git diff-tree A B` | Two commits |
| `git diff-index HEAD` | A commit with the folder |
| `git diff-index --cached HEAD` | A commit with the index |
| `git diff-files` | The index with the folder |

Their output does not depend on anybody's settings. (`diff-index` and `diff-files` trust the times in the index. In a script, first run `git update-index -q --refresh`.)

</details>

**A second index.** A script wants to take a picture of your whole folder, new files included, but must not touch your index or your branch. It simply uses another file as the index:

```bash norun
export GIT_INDEX_FILE=/tmp/other-index
git read-tree HEAD
git add -A
tree=$(git write-tree)
unset GIT_INDEX_FILE
commit=$(git commit-tree "$tree" -p HEAD -m "Snapshot")
git update-ref refs/snapshots/now "$commit"
```

`read-tree` fills the index from a commit, `write-tree` makes a tree out of it. `-m` gives the message of `commit-tree` directly, instead of through the pipe. Afterwards, `git status` looks exactly as before, and the picture lies under a sign of its own.

**Two marks in the index.** With `git update-index --assume-unchanged FILE`, you **promise** Git: "I will not change this file, you need not look." This is for slow disks. `--skip-worktree` says: "The file on the disk is different or missing, and this is intended." Sparse checkout uses it. Neither is made for hiding your own settings: `pull` and `switch` can then stop because of a change that nobody sees ([Ignoring files](/programming/git/04-ignoring-files/#a-trick-that-is-no-solution)).

### What does which command move?

Now the table that explains everything in stage 1 and 2:

| Command | Sign | Index | Folder |
| --- | --- | --- | --- |
| `git add FILE` | | ✓ from the folder | |
| `git commit` | The branch moves on | | |
| `git reset --soft X` | The branch to X | | |
| `git reset X` (mixed) | The branch to X | ✓ from X | |
| `git reset --hard X` | The branch to X | ✓ from X | ✓ from X |
| `git switch NAME` | **`HEAD`** to NAME | ✓ from NAME | ✓ from NAME, but your own changes stay, or it refuses |
| `git restore FILE` | | | ✓ from the index |
| `git restore --staged FILE` | | ✓ from `HEAD` | |
| `git branch -f NAME X` | NAME to X | | |

The last one is refused if NAME is open somewhere, also at the place where you stand: `cannot force update the branch 'main' used by worktree at ...`. Otherwise, folder and index would no longer fit to the sign.

`reset` moves the **branch** on which you stand. `switch` moves **`HEAD`** to another branch. This is the whole difference between the two, and one of the most popular interview questions.

### `HEAD` as a pointer to a pointer

```bash
git symbolic-ref HEAD
git switch -q --detach
cat .git/HEAD
git symbolic-ref HEAD
git switch -q main
```

```text
refs/heads/main
673631e922ea5a7855657d4c24c53ca935e75f9e
fatal: ref HEAD is not a symbolic ref
```

Detached means nothing else than: in `HEAD`, there is a hash instead of a name. A new commit would then write its hash directly into `HEAD`, and no branch would know about it.

You can make symbolic references of your own, for example a name `current` that always means the present release branch:

```bash
git branch release/1.0
git symbolic-ref refs/heads/current refs/heads/release/1.0
git branch
```

```text
  current -> release/1.0
* main
  release/1.0
  yesterday
```

### Names that do not fit together

A sign is a file, so `feature` and `feature/tea` cannot exist at the same time: `feature` would be a file **and** a folder.

```bash
git branch feature
git branch feature/tea
```

```text
fatal: cannot lock ref 'refs/heads/feature/tea': 'refs/heads/feature' exists; cannot create 'refs/heads/feature/tea'
```

The same message appears in a `fetch` if somebody has deleted `feature` on the server and made `feature/tea` instead. Then your old note is in the way: `git fetch --prune`.

**Two files that are one.** Somebody on Linux has added `README.md` and `Readme.md`. On Windows and macOS, both have only **one** place on the disk. There, one of them is always shown as changed, and no `git restore` helps. Find such pairs, and take one of them out:

```bash norun
git ls-files | sort -f | uniq -di
git rm --cached Readme.md
```

`sort -f` and `uniq -i` ignore upper and lower case, `-d` prints only what is there twice. Compare the two contents before (`git show :README.md`, `git show :Readme.md`), then commit and push.

### Another object in place of this one: `git replace`

`git replace OLD NEW` says: "Whenever somebody asks for OLD, show NEW." The hash stays the same, and the history looks different. With it, you can hang an old archive in front of a new repository, for example. It is a sign as well, under `refs/replace/`, and a normal clone does not get it. If something looks strange, `git --no-replace-objects log` shows the truth, and `git replace -d OLD` ends it.

## Worked example

**Problem:** a script must find out whether there is something to build. It should run only if the folder `drinks/` has changed since the last build.

1. **What is the state of a folder?** One hash, the one of its tree:

   ```bash
   mkdir drinks
   echo "Juice 3.30" > drinks/juice.txt
   git add drinks && git commit -q -m "Sell juice"
   git rev-parse HEAD:drinks
   ```

   ```text
   0ddd8254fd83d2e5c0755b5f65c788d520c1abeb
   ```

2. **Remember it** after each build. A reference of your own is a good place, it can also point to a tree:

   ```bash
   git update-ref refs/builds/drinks HEAD:drinks
   ```

3. **Compare it** the next time:

   ```bash
   echo "Water 2.00" >> menu.txt
   git commit -q -am "Sell water"
   [ "$(git rev-parse HEAD:drinks)" = "$(git rev-parse refs/builds/drinks)" ] && echo "nothing to do"
   ```

   ```text
   nothing to do
   ```

The menu has changed, the folder has not. One comparison of 40 characters, no matter how many files are in it. Large build systems work in the same way.

## Demo lab

The files are in [`labs/programming/git/23-refs-and-index`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/23-refs-and-index). The script creates `~/signs-lab`:

```bash
bash ~/learn/labs/programming/git/23-refs-and-index/setup.sh
cd ~/signs-lab
git log --oneline --all
```

```text
Created /home/you/signs-lab
c92a375 (HEAD -> main) Sell cocoa
dcb93b1 (old-idea) Sell tea
043c070 Add the menu
```

Use the tools of this page (`update-ref`, `symbolic-ref`, `update-index`):

1. Make the branch `night` on the first commit, with `git update-ref`.
2. Make a symbolic reference `refs/heads/current` that points to `main`.
3. The branch `old-idea` is only in `packed-refs`. Delete it, and look at the file before and after.
4. Make a commit "Raise the price" on `main`, in which `deliver.sh` is executable and the coffee costs `3.70`, **without changing** `menu.txt` in your folder.
5. Run `check.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash
git update-ref refs/heads/night HEAD~2
git symbolic-ref refs/heads/current refs/heads/main
grep old-idea .git/packed-refs
git branch -D old-idea
grep -c old-idea .git/packed-refs
blob=$(sed 's/Coffee 3.50/Coffee 3.70/' menu.txt | git hash-object -w --stdin)
git update-index --cacheinfo 100644,$blob,menu.txt
git update-index --chmod=+x deliver.sh
git commit -q -m "Raise the price"
git status -s
bash ~/learn/labs/programming/git/23-refs-and-index/check.sh
```

```text
dcb93b1f8992318e5ac937ec30039a5ab6235d1a refs/heads/old-idea
Deleted branch old-idea (was dcb93b1).
0
 M deliver.sh
 M menu.txt
ok     the branch night stands on the first commit
ok     current is a symbolic reference to main
ok     old-idea is deleted, also in packed-refs
ok     deliver.sh is executable in the commit
ok     the commit has the coffee for 3.70 ...
ok     ... but the file in your folder still says 3.50
6 of 6 correct
```

(Why is `deliver.sh` shown as changed? In the commit it is executable, and in your folder it is not. `chmod +x deliver.sh` would make them equal.)

`git status` now shows both files as changed. From its view, **you** have set the price back to 3.50 in the folder.

</details>

## Exercises

**Recall**

1. What is in `.git/HEAD`, normally and detached?
2. Which three kinds of information does the index have for each file?
3. What do `reset` and `switch` each move?

**Apply**

4. Print the full hash of `main` in a script, in a way that also works with `packed-refs`.
5. Show the version of `menu.txt` that is in the index.
6. Show the last three branches on which something was committed.

**Troubleshoot**

7. `git branch feature/login` says `'refs/heads/feature' exists; cannot create`. What do you do?
8. A script reads `.git/refs/heads/main` and says one morning "No such file", but `git log` works. Explain it.
9. After `git reset --soft HEAD~1`, `git status` shows everything as prepared. Why?

**Design**

10. What does it mean for speed that `git status` compares size and time first? When could it be wrong?
11. You want to store the last delivered commit for each environment in the repository. A branch, a tag or your own reference?
12. Why does Git have an index at all? Name an advantage and a price.

<details>
<summary>Solutions</summary>

1. `ref: refs/heads/NAME`, or a hash.
2. Mode, hash of the content, name. In addition: stage, size, times.
3. `reset`: the branch on which you stand. `switch`: `HEAD`.
4. `git rev-parse main`
5. `git show :menu.txt`
6. `git for-each-ref --sort=-committerdate --count=3 --format='%(refname:short)' refs/heads`
7. Rename or delete `feature`: `git branch -m feature feature/main`.
8. Git has packed the references. The line is in `packed-refs` now. Use `git rev-parse`.
9. Only the branch has moved. Index and folder still have the content of the commit that was taken back, so it differs from the new `HEAD`.
10. It has to read only few files. It could be wrong if a file is changed within the same moment and has the same size. Git knows this case and then reads the content anyway.
11. A reference of your own, `refs/deployed/production`: it may move, does not disturb anybody in the lists, and can be pushed on purpose. A branch would also work, but people could commit to it. A tag should not move.
12. Advantage: you decide exactly what comes into the commit, and it is fast. Price: a third state, which confuses beginners.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/23-refs-and-index/break.sh
```

```text
Broken. The repository is /home/you/broken-signs
```

**What Lena reports:** "I looked around in `.git` and maybe pressed a key. Now Git says that there are no commits yet! And I wanted to make a branch `harbour/fish`, this doesn't work either."

Work in `~/broken-signs`. Both commits must be visible again, and the branch `harbour/fish` must exist, without losing the commit of the branch `harbour`. (You may rename `harbour`.)

<details>
<summary>Solution</summary>

```bash
cd ~/broken-signs
git status
cat .git/HEAD
git for-each-ref
```

```text
On branch mian

No commits yet

Changes to be committed:
  (use "git rm --cached <file>..." to unstage)
	new file:   menu.txt

ref: refs/heads/mian
a2722558b680ed8a0a06ffef9c0ba28969505ddf commit	refs/heads/harbour
aa5c3f43c5ebf7085fc95d06bf1b146bff2cc748 commit	refs/heads/main
```

All signs are there, but `HEAD` points to `mian`. This is not an error for Git: a branch without a commit is the normal state of a new repository. So "No commits yet" means "no commits on `mian`".

```bash
git symbolic-ref HEAD refs/heads/main
git status -s
git log --oneline
git branch harbour/fish
git branch -m harbour harbour/main
git branch harbour/fish
git branch
```

```text
aa5c3f4 (HEAD -> main) Sell tea
a272255 (harbour) Add the menu
fatal: cannot lock ref 'refs/heads/harbour/fish': 'refs/heads/harbour' exists; cannot create 'refs/heads/harbour/fish'
  harbour/fish
  harbour/main
* main
```

The first attempt at `harbour/fish` fails, because `harbour` is a file. After the renaming, there is a folder with two files in it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is in the file of a branch?
- A list of its commits
+ The hash of its newest commit
- The names of its files
! The rest follows from the parents.

? What does `.git/HEAD` contain if you are on `main`?
~ ref: refs/heads/main
! The name of a branch, not a hash.

? Which command moves the branch on which you stand?
- `git switch`
+ `git reset`
- `git restore`
! `switch` moves `HEAD`.

? What is the index?
- The changes since the last commit
+ A complete list of the files for the next commit
- A search index
! With mode, hash and name of each file.

? Type the command that shows the content of the index with hashes.
= git ls-files -s
= git ls-files --stage
! The number in the middle is the stage.

? What does `git add` do inside?
- It marks the file for later
+ It writes a blob and puts its hash into the index
- It makes a commit
! So content that was added can be found with `fsck`.

? What is the difference between `HEAD~2` and `HEAD^2`?
- None
+ Two steps back, and the second parent of a merge
- Two commits forward, and two back
! `~` goes along the first parents.

? Why should a script not read `.git/refs/heads/main` directly?
- It is forbidden
+ The branch may stand in `packed-refs` or in a reftable
- It is encrypted
! `git rev-parse main` always works.

? Type the notation for the file `menu.txt` in the index.
= :menu.txt
~ :0:menu.txt
! `HEAD:menu.txt` is the one in the last commit.

? What does `git reset --soft HEAD~1` change?
+ Only the branch
- The branch and the index
- The branch, the index and the folder
! So everything is prepared for a new commit.
```

## Common mistakes

- **Seeing the index as a list of changes.** It is a complete state. Then `git diff` and `git diff --staged` become clear.
- **Editing `.git` by hand** in a repository that matters. For learning: yes, in a copy. Otherwise the tools.
- **Branch names that differ only in upper and lower case.** On macOS and Windows, `Fix` and `fix` are the same file.
- **`HEAD` and `head`.** On Linux, `git log head` fails, because the file is called `HEAD`. (The shell command `head` has nothing to do with it.) On macOS, it seems to work, sometimes with the wrong result in worktrees.

## In production

- **Atomic pushes:** `git push --atomic origin main v1.2.0` moves all signs or none. So there is never a tag without its branch.
- **Own references** are a good place for data of tools: GitHub uses `refs/pull`, Gerrit `refs/changes`, `git notes` uses `refs/notes`. A normal clone does not get them.
- **Thousands of old branches** make each `fetch` slow, because the server lists them. Delete them after the merge, automatically.

## Oral questions

1. *What is a branch in Git?* Strong answer: a file with a hash, moves with commits; making one costs nothing. ([Signs are files](#signs-are-files))
2. *What is the difference between `reset` and `checkout` or `switch`?* Strong answer: branch against `HEAD`; index and folder depending on the option. ([What does which command move?](#what-does-which-command-move))
3. *What is the index good for, and what is in it?* Strong answer: complete state for the next commit; mode, hash, name, stage; times for speed. ([Look into the index](#look-into-the-index))
4. *What does "detached HEAD" mean on the disk?* Strong answer: a hash instead of a name in `HEAD`; new commits without a branch. ([HEAD as a pointer](#head-as-a-pointer-to-a-pointer))
5. *Explain `HEAD~2`, `HEAD^2`, `main@{1}` and `A...B`.* Strong answer: the four meanings, with an example each. ([The language of revisions](#the-language-of-revisions))

## Cheat sheet

| Task | Command |
| --- | --- |
| Name into hash | `git rev-parse NAME` |
| On which branch am I? | `git branch --show-current`, `git symbolic-ref HEAD` |
| List all signs | `git for-each-ref --format='%(refname) %(objectname:short)'` |
| Set a sign | `git update-ref refs/heads/NAME HASH` |
| Only if it still is at OLD | `git update-ref refs/heads/NAME HASH OLD` |
| Show another object instead | `git replace OLD NEW`, end it with `git replace -d OLD` |
| Delete a sign | `git update-ref -d refs/heads/NAME` |
| Show the index | `git ls-files -s` |
| File from the index | `git show :FILE` |
| Executable in the commit | `git update-index --chmod=+x FILE` |
| Several signs or none | `git push --atomic origin A B` |

## Primary sources

- [Pro Git: Git references](https://git-scm.com/book/en/v2/Git-Internals-Git-References) and [Reset demystified](https://git-scm.com/book/en/v2/Git-Tools-Reset-Demystified)
- [gitrevisions](https://git-scm.com/docs/gitrevisions), [git-update-ref](https://git-scm.com/docs/git-update-ref), [git-update-index](https://git-scm.com/docs/git-update-index)

```next
You know that a branch is 41 bytes, and can say for each command what it moves.
Then you clone the old repository of the advertising agency that made the posters of the café. 40 small text files. `Receiving objects: 3 percent, 212 MiB ...` The files together are 90 kilobytes. Where is all the rest?
/programming/git/24-packs-and-transfer/ | Packs, garbage collection and transfer
```
