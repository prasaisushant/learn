---
title: Blobs, trees and commits
description: How Git stores everything as four kinds of objects, why a hash is a name and a check at the same time, and how to build a commit by hand.
sidebar:
  label: Blobs, trees and commits
  order: 22
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 80 minutes with the lab.*

```story
"So the content makes the number. But how, and the content of **what**?" You ask Asha. She takes a paper napkin, writes `Coffee 3.70` on it, and pushes it over the table to Lena. A second one, with exactly the same words, she gives to you.
"Both of you, calculate."
You do not know each other's result. You are not connected to anything. Four seconds later, you both read out loud: `6b6e8826...`. Forty characters, all the same. Lena looks at the napkin as if it had spoken.
```

```guess
? A repository has 1,000 commits. In 999 of them, the file `logo.png` did not change. How often is it stored?
- 1,000 times
- 999 times
+ Once for each different content
! Git stores contents, not files. The same content has the same name, so it is simply already there.
```

## The basics first

### A fingerprint of the content

A **hash function** takes any amount of data and makes a short number of fixed length from it. The same data always gives the same number. If one letter changes, the number is completely different:

```bash
echo "Coffee 3.70" | git hash-object --stdin
echo "Coffee 3.71" | git hash-object --stdin
echo "Coffee 3.70" | git hash-object --stdin
```

```text
6b6e88260cf7270ff9d5f39ddb4992ff6d375065
940b3a77f13417863d5efc2f29d1dd0740d6b15a
6b6e88260cf7270ff9d5f39ddb4992ff6d375065
```

The first and the third are the same, and they will be the same on your computer, too. Try it. `git hash-object` calculates the name that Git would give to this content. `--stdin` reads from the pipe.

This number is used as the **name** of the content. So nobody has to give out names, no server, no counter. The content names itself.

### Three things are enough

```boxes
title What is in a repository
row Blob
seg the content of a file | without its name | blue
row Tree
seg a folder list | names, permissions, and hashes of blobs and other trees | green
row Commit
seg one state | the hash of the tree, the parent, who, when, why | orange
```

```scene
title One commit, from top to bottom
c letter 8,0.8 "Commit" "Add the menu"
t folder 45,0.8 "Tree" "the main folder"
b file 88,0.1 "Blob" "Coffee 3.70"
d folder 88,1.5 "Tree" "folder drinks"
step A commit knows the hash of **one** tree: the main folder. | c>t "" orange | hi c,t
step The tree is a list: `menu.txt` is this blob, `drinks` is that tree. | t>b "menu.txt" green ; t>d "drinks" green | hi t
step A folder in a folder is simply another tree. So every state, however large, hangs on one single hash. | c>t "" orange ; t>b "" green ; t>d "" green | hi c
```

The fourth kind is the annotated tag, which you know from [Tags](/programming/git/17-tags-and-releases/#two-kinds-of-tags). `git cat-file -p v1.0.0` shows what is in it:

```text title="Example"
object c5a1af44e6e54919a63620f1aae35aa648537fe9
type commit
tag v1.0.0
tagger You <you@example.com> 1772442780 +0000

First version
```

The hash to which it belongs and its type, the name, who and when (in seconds since 1970), and the message.

:::tip[First visit?]
Remember: **blob** = content, **tree** = folder, **commit** = tree + parent + message. The name of each is calculated from what is in it. With this, you understand all of the next three pages.
:::

## Why this matters

A hard disk gets old and turns over one bit in a file. Most programs do not notice it. The photo gets a stripe, the number in the table is another one, and the backup faithfully copies the mistake for three years.

Git can always find it. For each object, it can calculate anew whether the content still fits the name. It does this when objects are transferred, and when you run `git fsck`. (Not at every moment: a fault on the disk waits until somebody looks. So run `git fsck` from time to time on important servers.) And because a commit contains the hash of its tree, and also the hash of its parent, the newest hash vouches for **every byte of the whole history**. Whoever tells you 40 characters over the phone has told you the exact content of a project with 20 years of history.

This one idea explains nearly everything that seemed strange before: why `--amend` makes a new hash, why a rebase copies, why branches cost nothing, and why nothing can be changed secretly.

## Objectives

After this page you can:

- explain blob, tree, commit and tag, and look at each one
- calculate a hash without Git, and say why it is a check as well
- build a commit by hand, without `git add` and `git commit`
- explain with objects why a change gives all later commits new hashes
- say what SHA-1 and SHA-256 mean for you

## Prerequisites

- [The three places](/programming/git/02-three-places/), [Branches](/programming/git/07-branches/)
- [Recovering lost work](/programming/git/18-recovery/), where you have already met blobs

## Mental model

```mermaid
flowchart RL
  C2["commit 2"] -->|"parent"| C1["commit 1"]
  C2 --> T2["tree"]
  C1 --> T1["tree"]
  T1 -->|"menu.txt"| B1["blob: 3.50"]
  T2 -->|"menu.txt"| B2["blob: 3.70"]
  T1 -->|"tea.txt"| B3["blob: tea"]
  T2 -->|"tea.txt"| B3
```

Think of a warehouse in which every box has the fingerprint of its content as its number. If you bring something that is already there, it needs no new box. If you want to change something, you cannot: you can only bring a new box, with a new number. All arrows point **backwards** or **down**: a commit knows its parent, but no parent knows its children.

## In depth

### Look at them

Make a repository with a folder and one commit:

```bash
mkdir ~/inside
cd ~/inside
git init -q
mkdir drinks
echo "Coffee 3.70" > menu.txt
echo "Tea 3.10" > drinks/tea.txt
git add .
git commit -q -m "Add the menu"
find .git/objects -type f
```

```text
.git/objects/3f/af50cd12ecf5d3d2e5db96194e60292f99116d
.git/objects/e0/f805e1b7cc5e2c13324770e800fc64d138b361
.git/objects/f0/056d1e5ac38aca7eccb224384d32c1354cdd0c
.git/objects/a3/aa81588cf9912ddf1115fee90af47941be3a80
.git/objects/6b/6e88260cf7270ff9d5f39ddb4992ff6d375065
```

Five files, and each is one object: two blobs, two trees, one commit. The first two characters are the name of a folder, so that not too many files lie in one place.

`git cat-file` is the magnifying glass: `-t` shows the type, `-p` prints the content readably. Begin at the commit:

```bash
git cat-file -p HEAD
```

```text
tree e0f805e1b7cc5e2c13324770e800fc64d138b361
author You <you@example.com> 1772442540 +0000
committer You <you@example.com> 1772442540 +0000

Add the menu
```

This is **all** that a commit is. `author` wrote it, `committer` put it into the history (after a rebase, these can be two people). Behind it is the time, in seconds since 1970, and the time zone. There is no parent, because it is the first one. Then an empty line and the message.

Follow the hash of the tree. `HEAD^{tree}` means "the tree of `HEAD`":

```bash
git cat-file -p HEAD^{tree}
git cat-file -p HEAD:drinks
git cat-file -p HEAD:menu.txt
```

```text
040000 tree 3faf50cd12ecf5d3d2e5db96194e60292f99116d	drinks
100644 blob 6b6e88260cf7270ff9d5f39ddb4992ff6d375065	menu.txt
100644 blob f0056d1e5ac38aca7eccb224384d32c1354cdd0c	tea.txt
Coffee 3.70
```

| Mode | Meaning |
| --- | --- |
| `100644` | A normal file |
| `100755` | A file that can be run |
| `120000` | A symbolic link. The blob contains the target |
| `040000` | A folder, so a tree |
| `160000` | A commit of another repository: a [submodule](/programming/git/29-submodules/) |

There are no other permissions. Git does not store the owner or `rw-------`. If a file needs them, set them when you deliver it, for example with `install -m 600`. And there is no entry for an empty folder, because a tree lists only what is there. This is why you need a `.gitkeep`.

### Calculate it yourself

No secret is in the hash. Git writes the type, a space, the length and a zero byte in front of the content, and calculates SHA-1 from it:

```bash
printf 'blob 12\0Coffee 3.70\n' | sha1sum
git rev-parse HEAD:menu.txt
```

```text
6b6e88260cf7270ff9d5f39ddb4992ff6d375065  -
6b6e88260cf7270ff9d5f39ddb4992ff6d375065
```

12 is the number of bytes of `Coffee 3.70` with the line break at the end. `\0` is the zero byte. `sha1sum` is a normal Linux command, which knows nothing about Git. The result is the same.

On the disk, exactly this is compressed with *zlib*, a common way to make data smaller, the same method as in ZIP files. You can check it with four lines of Python. They ask Git for the name, open the file under `.git/objects`, unpack it and print it. You do not have to understand Python for this:

```bash
python3 - <<'EOT'
import subprocess, zlib
name = subprocess.check_output(["git", "rev-parse", "HEAD:menu.txt"], text=True).strip()
data = open(f".git/objects/{name[:2]}/{name[2:]}", "rb").read()
print(len(data), "bytes on the disk:", zlib.decompress(data))
EOT
```

```text
28 bytes on the disk: b'blob 12\x00Coffee 3.70\n'
```

You have just read a Git object without Git. (With so little text, it does not become smaller. Long texts shrink to a third or less.)

### The same content is stored once

```bash
cp menu.txt copy.txt
git add copy.txt
git commit -q -m "Copy the menu"
git ls-tree HEAD
git count-objects
```

```text
100644 blob 6b6e88260cf7270ff9d5f39ddb4992ff6d375065	copy.txt
040000 tree 3faf50cd12ecf5d3d2e5db96194e60292f99116d	drinks
100644 blob 6b6e88260cf7270ff9d5f39ddb4992ff6d375065	menu.txt
7 objects, 28 kilobytes
```

`git ls-tree` lists a tree. Two names, but the same hash. From five objects, there are now only seven (28 kilobytes, because the disk reserves at least 4 kilobytes for each file, however small it is): a new commit and a new tree. No new blob, also if the file had a gigabyte. The unchanged `drinks` is taken over as a whole, with one line.

So a branch, a renaming or a copy costs next to nothing. And a **renaming** is not stored at all: Git only sees that one name is gone and another one is there, with the same hash. How it guesses the rest is in [Diff and merge inside](/programming/git/25-merge-engine/).

:::note[Git stores states, not differences]
Many people think that a commit is a diff. No: it is a complete picture of all files. `git show` **calculates** the diff when you look, by comparing two trees. That it still does not get large is thanks to this sharing, and to the [packs](/programming/git/24-packs-and-transfer/).
:::

### Why one change moves everything

The hash of a commit is calculated from its text. In the text are the tree, the parent, the author, the time and the message. If anything of this changes, the hash changes:

| You do | What changes in the text | Result |
| --- | --- | --- |
| `git commit --amend` | Message, tree or time | A new commit. The old one is still there |
| `git rebase` | The parent | A new commit for each one |
| Change commit 3 of 10 | Its hash, so the parent line in 4, so its hash ... | 3 to 10 are new |
| `git branch`, `git tag` | Nothing | Only a new sign |

So the history cannot be changed secretly. This is also called a *Merkle tree*, after its inventor Ralph Merkle. Container images, package lists and backup programs use the same idea.

### A commit by hand

`git add` and `git commit` are comfortable covers for a few small tools. Here is a commit without them:

```bash
mkdir ~/raw
cd ~/raw
git init -q
blob=$(echo "Coffee 3.70" | git hash-object -w --stdin)
echo "blob $blob"
tree=$(printf '100644 blob %s\tmenu.txt\n' "$blob" | git mktree)
echo "tree $tree"
commit=$(echo "By hand" | git commit-tree "$tree")
echo "commit $commit"
git update-ref refs/heads/main "$commit"
git log --stat
```

```text
blob 6b6e88260cf7270ff9d5f39ddb4992ff6d375065
tree 6286b48ae5819ce4e01dd8e8a8b88d4248a27c10
commit b62063acdfaa2b747338abda4f980bfed5a521a6
commit b62063acdfaa2b747338abda4f980bfed5a521a6 (HEAD -> main)
Author: You <you@example.com>
Date:   Mon Mar 2 09:23:00 2026 +0000

    By hand

 menu.txt | 1 +
 1 file changed, 1 insertion(+)
```

| Tool | Does |
| --- | --- |
| `git hash-object -w` | Writes a content into the archive (`-w`) and prints its name |
| `git mktree` | Makes a tree from lines like those of `git ls-tree`. Between hash and name is a tab, `\t` |
| `git commit-tree TREE -p PARENT` | Makes a commit. The message comes from the pipe. `-p` names the parent: leave it out only for the very first commit, and write it twice for a merge |
| `git update-ref` | Puts a sign on it |

These tools are called **plumbing**, the pipes in the wall. The commands of every day are the **porcelain**, the washbasin and the tap. Scripts should use the plumbing, because its output stays the same for years.

Look into the folder now:

```bash
ls
git status -s
git restore --staged --worktree .
cat menu.txt
```

```text
D  menu.txt
Coffee 3.70
```

The commit exists, but no file has ever been in the folder. So Git believes that you have deleted it (`D`). `restore` brings it out of the archive.

There is a second way, which goes through the index. You will see it in the [next lesson](/programming/git/23-refs-and-index/#prepare-without-touching-the-folder), in the part "For scripts" that you can open.

### SHA-1, SHA-256 and safety

SHA-1 has 160 bits, 40 characters. In 2017, researchers made two different PDF files with the same SHA-1, with an enormous effort. Since then, Git uses a version that recognises this kind of attack and refuses it (`SHA1_DC`, *detect collisions*). And note what they did: they prepared **both** files. To find a second content for a hash that exists already is a much harder task, and nobody can do it. So your old history is not in danger. By chance, two contents never meet: more probably, you are hit by a meteorite on the way to the next commit.

Nevertheless, Git can also use SHA-256, with 64 characters:

```bash
git init -q --object-format=sha256 ~/inside256
cd ~/inside256
echo "Coffee 3.70" | git hash-object --stdin
git config extensions.objectFormat
```

```text
ef348ce53c32808a94c171e72c4f36b46e87e7d40b9e702186f126f32c1b09f6
sha256
```

For Git 3.0, SHA-256 is planned as the standard for **new** repositories. At the end of 2026, the developers plan this version for April 2027. SHA-1 stays: old repositories keep their old hashes. Before you use it, check whether your server and your tools support it. The two sorts cannot be mixed in one repository.

A short hash such as `6b6e882` is only the beginning. Git needs as many characters as are unique in this repository, at least four. In scripts and documents, write the long one: what is unique today can have a twin next year.

## Worked example

**Problem:** Mira has got a file `menu.txt` by mail. Is it one of our versions, and which one?

1. **Not comparing, but calculating.** The name follows from the content:

   ```bash
   cd ~/inside
   echo "Coffee 3.70" > /tmp/from-mail.txt
   git hash-object /tmp/from-mail.txt
   ```

   ```text
   6b6e88260cf7270ff9d5f39ddb4992ff6d375065
   ```

2. **Do we have this content?** `cat-file -t` answers with the type, or with an error:

   ```bash
   git cat-file -t 6b6e88260cf7270ff9d5f39ddb4992ff6d375065
   ```

   ```text
   blob
   ```

3. **In which commits?** `--find-object` lists the commits in which it came or went:

   ```bash
   git log --all --oneline --find-object=6b6e88260cf7270ff9d5f39ddb4992ff6d375065 --name-status
   ```

   ```text
   8b4b32b (HEAD -> main) Copy the menu
   A	copy.txt
   a3aa815 Add the menu
   A	menu.txt
   ```

So it is byte for byte our menu, since the first commit. If only one space were different, there would be another hash. For large files, this is much faster than comparing.

## Demo lab

The check is in [`labs/programming/git/22-objects`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/22-objects). This time, you build everything yourself. Rule: **no `git add`, no `git commit`.**

1. Make a repository `~/by-hand`.
2. Build a first commit, with `menu.txt` (`Coffee 3.50`) and a folder `drinks`, in which there is `tea.txt` (`Tea 3.10`). Hint: first the inner tree. A folder has the mode `040000` and the type `tree`.
3. Build a second commit, in which the coffee costs `3.70`. It must have the first one as its parent, and it must use the same tea.
4. Put `main` on it.
5. Run `check.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash
mkdir ~/by-hand
cd ~/by-hand
git init -q
old=$(echo "Coffee 3.50" | git hash-object -w --stdin)
new=$(echo "Coffee 3.70" | git hash-object -w --stdin)
tea=$(echo "Tea 3.10" | git hash-object -w --stdin)
drinks=$(printf '100644 blob %s\ttea.txt\n' "$tea" | git mktree)
tree1=$(printf '040000 tree %s\tdrinks\n100644 blob %s\tmenu.txt\n' "$drinks" "$old" | git mktree)
tree2=$(printf '040000 tree %s\tdrinks\n100644 blob %s\tmenu.txt\n' "$drinks" "$new" | git mktree)
first=$(echo "Add the menu" | git commit-tree "$tree1")
second=$(echo "Raise the coffee price" | git commit-tree "$tree2" -p "$first")
git update-ref refs/heads/main "$second"
git log --oneline --stat
bash ~/learn/labs/programming/git/22-objects/check.sh
```

```text
c9a55c9 (HEAD -> main) Raise the coffee price
 menu.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
c1812fe Add the menu
 drinks/tea.txt | 1 +
 menu.txt       | 1 +
 2 files changed, 2 insertions(+)
ok     menu.txt in main has the new price
ok     main has a folder drinks with tea.txt
ok     main has two commits
ok     the first commit has the old price
ok     both commits use the same blob for the tea
ok     git commit was not used
6 of 6 correct
```

Three blobs, three trees, two commits. The tree `drinks` is in both states, but only once in the archive.

</details>

## Exercises

**Recall**

1. What is in a blob, and what is missing in it?
2. What are the lines of a commit object?
3. Who assigns the hashes?

**Apply**

4. Show the type and content of the object `a1b2c3d`.
5. Show the tree of the folder `src` in the version `v1.0.0`.
6. Calculate the name of the empty blob without Git.

**Troubleshoot**

7. You and a colleague make the same change with the same message on the same parent. The commits have different hashes. Why?
8. You rename a file of 2 GB and commit. How much does the archive grow?
9. A colleague says: "I corrected the typing mistake in an old message, but only this one commit has changed." Is that possible?

**Design**

10. Why is it an advantage that a parent does not know its children?
11. You have to store 10 million small sensor values each day. Is Git suitable?
12. Use the idea "the content is the name" outside of Git: name an example, and what you gain.

<details>
<summary>Solutions</summary>

1. The content of a file. Missing: name, permissions, date.
2. `tree`, none, one or several `parent`, `author`, `committer`, an empty line, the message. Possibly a signature.
3. Nobody. They are calculated from the content.
4. `git cat-file -t a1b2c3d`, `git cat-file -p a1b2c3d`
5. `git ls-tree v1.0.0:src`
6. `printf 'blob 0\0' | sha1sum` gives `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391`.
7. Author, committer and time are in the text, too.
8. By some hundred bytes: a new tree and a commit. The blob already exists.
9. No. All later ones contain the hash of the one before, so they are new, too. (Unless it was the last one.)
10. A finished object never has to be changed. New commits are only added, so many people can work at the same time without locks.
11. No. Each value would be an object, and each state a list of millions of entries. Take a database for time series.
12. For example a store for uploaded pictures, with the hash as the file name: duplicates are stored once, damage is noticed, and caches can keep a file for ever, because a name never gets another content.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/22-objects/break.sh
```

```text
Broken. The repository is /home/you/broken-history
```

**What Ben reports:** "I wrote my own release script, with these plumbing commands. It worked: `VERSION` is there. But now the log shows only **one** commit. We had twelve days in it!"

Work in `~/broken-history`. Repair it so that the release commit has the same content and message, but stands on top of "Day 12". What did Ben's script forget?

<details>
<summary>Hint</summary>

Look at the release commit with `git cat-file -p main`. Which line is missing? And where was `main` before?

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-history
git log --oneline
git cat-file -p main
git reflog show main -2
```

```text
0a616dd (HEAD -> main) Release 1.0
tree 5b2422b118ede3178eb8e8453d7e9918038981bd
author Ben <ben@example.com> 1772446920 +0000
committer Ben <ben@example.com> 1772446920 +0000

Release 1.0
0a616dd (HEAD -> main) main@{0}: release script
442c772 main@{1}: commit: Day 12
```

There is no `parent` line. So this commit is a beginning, and the twelve days before are not reachable from it. The script forgot `-p`. You cannot add it, because an object cannot be changed. Make a new one, from the same tree. (`-m` of `git update-ref` is the reason that goes into the diary of `main`. This is why you read `release script` above.)

```bash
fixed=$(git log -1 --format=%B main | git commit-tree "main^{tree}" -p "main@{1}")
git update-ref -m "add the missing parent" refs/heads/main $fixed
git log --oneline -3
git log --oneline | wc -l
git status -s
```

```text
c8a3207 (HEAD -> main) Release 1.0
442c772 Day 12
17a753d Day 11
13
```

Thirteen commits, and the folder is untouched, because the tree is the same.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Where does the name of a file stand?
- In the blob
+ In the tree
- In the commit
! So the same content can have several names.

? What is a commit?
- A list of changed lines
+ A tree, its parents, author, time and message
- A copy of the folder `.git`
! The diff is calculated when you look at it.

? Type the option of `git cat-file` that prints an object readably.
= -p
! `-t` shows the type.

? Two people save the same content in two repositories. The hashes of the blobs are:
+ The same
- Different, because of the name
- Different, because of the time
! Only the content counts, with type and length.

? You change one letter in a file with 10,000 lines and commit. What is stored?
- Only the letter
+ A new blob with the whole content, new trees, a commit
- Only a commit
! Packs make it small later.

? Why do all later commits get new hashes if you change an old one?
- Git numbers them anew
+ Each one contains the hash of its parent
- Because of the date
! One stone moves, and all behind it.

? What does the mode `100755` say?
- The owner may do everything
+ The file can be run
- It is a folder
! Git only knows "normal" and "executable".

? Type the command that makes a commit from a tree.
= git commit-tree
! The message comes from the pipe, the parent with `-p`.

? What does Git store for an empty folder?
+ Nothing
- An empty tree
- A blob of length 0
! That is why people use `.gitkeep`.

? What is meant by "plumbing"?
- Broken commands
+ Small, stable tools for scripts, such as `cat-file`
- The graphical programs
! The everyday commands are the porcelain.
```

## Common mistakes

- **"Git stores differences."** It stores states, and calculates differences.
- **Writing into `.git/objects` by hand.** You can read everything there. Write only with the tools.
- **Using short hashes in documents.** They can become ambiguous.
- **Using the porcelain in scripts.** The text of `git status` can change with each version. For programs, there is `git status --porcelain`.

## In production

- **Deduplication:** Docker and OCI images work with the same principle: a layer is named after its SHA-256. This is why `docker pull` says "Already exists".
- **Comparing two states** of any size is one comparison of two tree hashes. Build systems such as Bazel use this to build only what has changed.
- **`git fsck` in a regular job** on your own servers finds disk faults early.
- In the course on algorithms, [Hash tables](/programming/dsa/06-hash-tables/) shows what else can be done with hash functions.

## Oral questions

1. *What happens inside when you run `git add` and `git commit`?* Strong answer: blob, entry in the index, tree, commit with parent, the sign moves. ([A commit by hand](#a-commit-by-hand))
2. *Why is a branch in Git so cheap?* Strong answer: only a sign on a commit; states share their trees and blobs. ([The same content is stored once](#the-same-content-is-stored-once))
3. *Does Git store diffs or snapshots?* Strong answer: snapshots; diffs are calculated; packs are a detail of storage. ([The same content is stored once](#the-same-content-is-stored-once))
4. *Why can nobody change the history secretly?* Strong answer: hash of the content, chain through tree and parent; a new end. ([Why one change moves everything](#why-one-change-moves-everything))
5. *Is SHA-1 a safety problem in Git?* Strong answer: known collision, detection built in, SHA-256 is available, support by servers; a signature is another thing. ([SHA-1, SHA-256 and safety](#sha-1-sha-256-and-safety))

## Cheat sheet

| Task | Command |
| --- | --- |
| Type and content | `git cat-file -t HASH`, `git cat-file -p HASH` |
| List a folder of a version | `git ls-tree HEAD`, everything: `git ls-tree -r HEAD` |
| Calculate the name (after translating the line endings, as `git add` does) | `git hash-object FILE` |
| Put it into the archive | `git hash-object -w FILE` |
| Make a tree, a commit | `git mktree`, `git commit-tree TREE -p PARENT` |
| Full hash of anything | `git rev-parse HEAD:menu.txt` |
| Where does this content occur? | `git log --all --find-object=HASH` |
| All objects: hash, type, size | `git cat-file --batch-all-objects --batch-check` |

## Primary sources

- [Pro Git: Git objects](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)
- [git-cat-file](https://git-scm.com/docs/git-cat-file), [git-hash-object](https://git-scm.com/docs/git-hash-object), [git-commit-tree](https://git-scm.com/docs/git-commit-tree)
- [Git: Planned breaking changes](https://git-scm.com/docs/BreakingChanges), for SHA-256 and Git 3.0

```next
You read blobs, trees and commits, and have built a commit with your bare hands.
The objects know each other, but nobody knows the **newest** one. How does Git find `main` among thousands of boxes? The answer is a file with 41 characters. You will write into it with `echo`, and nothing will explode. Probably.
/programming/git/23-refs-and-index/ | References and the index
```
