---
title: Working directory, index and commits
description: The three places where a file can be, how status, add, commit and diff move and compare versions, and how to read a diff.
sidebar:
  label: Working directory, index and commits
  order: 2
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
Lena changes the price of the tea, saves the file, and types `git commit -m "New prices"`. Git answers: "no changes added to commit".
She looks at the screen. The new price is there. She types the command again, slower this time. The same answer.
"Your program does not see my change," she says. But it does see it. It even says so, in the line above. It is waiting for something.
```

```guess
? You run `git add menu.txt`, and then you change `menu.txt` once more. What will `git commit` save?
- The newest version of the file
+ The version at the moment of `git add`
- Nothing, Git reports an error
! `git add` puts a copy aside. Later changes to the file do not reach this copy. This surprises nearly everybody once. On this page, you will see it happen.
```

## The basics first

### Pack a parcel

You want to send a parcel to Lena. Things lie on your table. You take some of them, **not all**, and put them into the box. You look into the box once more. Then you close it, write a note on it, and send it. A closed parcel is not opened again.

Git works the same way, with three places:

```scene
title Three places, and the commands that move things between them
w folder 5,0.7 "Working directory" "the table"
i box 50,0.7 "Index" "the open box"
r lock 95,0.7 "Repository" "closed parcels"
step You edit files. The change is only on the table. | | hi w
step `git add` puts a copy of the file into the box. The file stays on the table, too. | w>i "git add" blue | hi i
step `git commit` closes the box and stores it, with your message on it. | i>r "git commit" green | hi r
step `git restore` goes the other way. It takes the version from the box back to the table. | i>w "git restore" orange | hi w
```

The box has three names in the Git world, and all mean the same: **index**, **staging area** and **cache**. To "stage" a change means to `git add` it.

### See it happen

A new folder for this page. (Git remembers your name from [the first page](/programming/git/01-what-is-git/). If you have skipped it, do that step first.)

```bash
mkdir ~/bluecup2
cd ~/bluecup2
git init -q
echo "Coffee 3.50" > menu.txt
echo "Monday 7-18" > hours.txt
```

The most useful command of all asks "where am I, and what is where?":

```bash
git status
```

```text
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	hours.txt
	menu.txt

nothing added to commit but untracked files present (use "git add" to track)
```

Git sees two files that it does not know yet. They are **untracked**: on the table, never in a box. And in brackets, it says what you can do next. Get used to reading this. `git status` tells you the way out of nearly every situation.

Put one file into the box:

```bash
git add menu.txt
git status
```

```text
On branch main

No commits yet

Changes to be committed:
  (use "git rm --cached <file>..." to unstage)
	new file:   menu.txt

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	hours.txt
```

(The hint `git rm --cached` looks dangerous, but it only takes the file out of the box. The file on the disk stays. It is only shown before the **first** commit, because there is no older version yet to go back to. Later, you will see `git restore --staged` here.)

Now there are two groups. "Changes to be committed" is the content of the box. `hours.txt` is still on the table. Close the box:

```bash
git commit -m "Add the menu"
git status
```

```text
[main (root-commit) 2b86688] Add the menu
 1 file changed, 1 insertion(+)
 create mode 100644 menu.txt
On branch main
Untracked files:
  (use "git add <file>..." to include in what will be committed)
	hours.txt

nothing added to commit but untracked files present (use "git add" to track)
```

The commit has only the menu. `hours.txt` waits, and nobody has forgotten it.

### The mistake of Lena

Now change the menu, and commit without `git add`:

```bash
echo "Tea 2.90" >> menu.txt
git commit -m "New prices"
```

```text
On branch main
Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
	modified:   menu.txt

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	hours.txt

no changes added to commit (use "git add" and/or "git commit -a")
```

"Changes not staged for commit: modified: menu.txt". Git **sees** the change. But the box is empty, and an empty box is not sent. "no changes added to commit" means exactly this. The missing step:

```bash
git add menu.txt
git commit -m "Add tea"
```

```text
[main 3bfeb13] Add tea
 1 file changed, 1 insertion(+)
```

:::tip[First visit?]
Learn the parcel picture, and the circle `git status`, `git add`, `git commit`. Then learn `git diff` and `git diff --staged`. You can read the parts about hunks and the short status later.
:::

## Why this matters

An engineer was in the middle of rebuilding a firewall script when a small urgent fix came in: one line in another file. They changed the line, typed `git add .` and `git commit -m "Fix DNS server"`, and pushed, which means: they sent the commit to the common server. With the DNS fix, the half-finished firewall script went out, too. The pipeline, a program that installs every new commit automatically, did its job and installed both. Twelve servers could not be reached any more.

The commit was made without looking into the box. `git status` and `git diff --staged` take five seconds. They show **exactly** what the next commit will contain. People who work with production systems type them before every single commit.

## Objectives

After this page you can:

- name the three places, and say which command moves a file between them
- say in which state a file is: untracked, modified, staged or unmodified
- read `git status`, in the long and the short form
- choose between `git diff`, `git diff --staged` and `git diff HEAD`
- read a diff line by line
- commit a part of your changes and leave the rest

## Prerequisites

- [What is Git?](/programming/git/01-what-is-git/): repository, commit, hash

## Mental model

```mermaid
flowchart LR
  W["Working directory<br/>your files"] -->|git add| I["Index<br/>the next commit"]
  I -->|git commit| R["Repository<br/>HEAD, the last commit"]
  W <-.->|git diff| I
  I <-.->|git diff --staged| R
```

Think of three complete versions of your project, not of a list of changes: the version of the **last commit** (Git calls it `HEAD`), the version of the **next commit** (the index), and the version **on the disk**. Everything that `git status` says is a comparison of two neighbours:

- Index different from `HEAD`: "Changes to be committed".
- Disk different from the index: "Changes not staged for commit".
- On the disk, but not in the index: "Untracked files".

So the parcel from the beginning was a simplification. The box always holds the **complete** project. "Empty" only means: nothing in it is different from the last commit.

```boxes
title Directly after a commit: all three are the same, and complete
row HEAD
seg menu.txt | | gray
seg hours.txt | | gray
row Index
seg menu.txt | | gray
seg hours.txt | | gray
row Disk
seg menu.txt | | gray
seg hours.txt | | gray
```

After a commit, all three are equal: "nothing to commit, working tree clean". (**Working tree** is another word for working directory.)

## In depth

### The life of a file

```mermaid
stateDiagram-v2
  [*] --> Untracked: you create it
  Untracked --> Staged: git add
  Staged --> Unmodified: git commit
  Unmodified --> Modified: you edit it
  Modified --> Staged: git add
```

| State | What it means |
| --- | --- |
| Untracked | Git has never been told about it. No commit has it, and Git cannot bring it back |
| Staged | Its present version is in the index and will be in the next commit |
| Unmodified | The same in all three places. `git status` does not mention it |
| Modified | The disk has another version than the index |

"Tracked" is every file that is in the index. Directly after a commit, these are all files of this commit.

### One file, three versions

Back to the question from the top. Change the file, add it, and change it again:

```bash
echo "Cake 3.80" >> menu.txt
git add menu.txt
echo "Bun 2.40" >> menu.txt
git status
```

```text
On branch main
Changes to be committed:
  (use "git restore --staged <file>..." to unstage)
	modified:   menu.txt

Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
	modified:   menu.txt

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	hours.txt
```

The same file is in both groups. This is no mistake. There are three versions of it now: the last commit has two lines, the index three and the disk four:

```boxes
title The same file in three places
row Last commit
seg Coffee | | gray
seg Tea | | gray
row Index
seg Coffee | | gray
seg Tea | | gray
seg Cake | git add | blue
row Disk
seg Coffee | | gray
seg Tea | | gray
seg Cake | | blue
seg Bun | after git add | orange
```

You can look at each one. `git show` can print a file from a place. `HEAD:menu.txt` is the file in the last commit, and `:menu.txt`, with nothing before the colon, is the file in the index:

```bash
git show HEAD:menu.txt
echo ---
git show :menu.txt
echo ---
cat menu.txt
```

```text
Coffee 3.50
Tea 2.90
---
Coffee 3.50
Tea 2.90
Cake 3.80
---
Coffee 3.50
Tea 2.90
Cake 3.80
Bun 2.40
```

If you commit now, the cake is in it and the bun is not. If you want both, run `git add menu.txt` again.

### What is different? Three questions

```bash
git diff
```

```text
diff --git a/menu.txt b/menu.txt
index 09b31fa..7d86323 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,3 +1,4 @@
 Coffee 3.50
 Tea 2.90
 Cake 3.80
+Bun 2.40
```

```bash
git diff --staged
```

```text
diff --git a/menu.txt b/menu.txt
index 964090b..09b31fa 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,2 +1,3 @@
 Coffee 3.50
 Tea 2.90
+Cake 3.80
```

| Command | Compares | The question |
| --- | --- | --- |
| `git diff` | Disk with index | What have I **not** added yet? |
| `git diff --staged` | Index with last commit | What will my next commit contain? |
| `git diff HEAD` | Disk with last commit | What have I changed in total since the last commit? |

`--cached` is an older name for `--staged`. Both work.

:::caution[An empty `git diff` does not mean "no changes"]
After `git add`, `git diff` prints nothing, because the disk and the index are equal. The changes are in `git diff --staged`. Many people think at this point that their work has gone.
:::

Untracked files are not in any of these outputs. Only `git status` shows them.

### Read a diff

Take a file that is a little longer, and change three things in it:

```bash
git add menu.txt
git commit -q -m "Add cake and bun"
printf '%s\n' "# Blue Cup" "Coffee 3.50" "Cappuccino 4.20" "Espresso 2.80" "Tea 2.90" "Cocoa 3.90" "Water 2.00" "Juice 3.40" "Cake 3.80" "Bun 2.40" > menu.txt
git add menu.txt
git commit -q -m "Write the complete menu"
sed -i -e 's/Coffee 3.50/Coffee 3.70/' -e '/Juice/d' -e 's/Bun 2.40/Bun 2.40\nMuffin 2.90/' menu.txt
git diff
```

```text
diff --git a/menu.txt b/menu.txt
index 214a101..90b85b3 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,10 +1,10 @@
 # Blue Cup
-Coffee 3.50
+Coffee 3.70
 Cappuccino 4.20
 Espresso 2.80
 Tea 2.90
 Cocoa 3.90
 Water 2.00
-Juice 3.40
 Cake 3.80
 Bun 2.40
+Muffin 2.90
```

(In the `sed` command, `-e` gives one of several instructions, and `/Juice/d` deletes the lines with "Juice".) From top to bottom:

- `diff --git a/menu.txt b/menu.txt`: two versions of `menu.txt` are compared. `a/` stands for the old one, and `b/` for the new one. They are no real directories.
- `index 214a101..90b85b3 100644`: the hashes of the two contents, and the kind of the file. You nearly never need this line.
- `--- a/menu.txt` and `+++ b/menu.txt`: minus is the old side, and plus is the new side.
- `@@ -1,10 +1,10 @@`: here begins a **hunk**, one changed place with its surroundings. The next picture shows how to read it.
- Then the lines. A space at the beginning: unchanged, only for orientation. `-`: only in the old version. `+`: only in the new version.

```boxes
title The line that begins a hunk
row Old side
seg -1 | from line 1 | red
seg ,10 | 10 lines are shown | red
row New side
seg +1 | from line 1 | green
seg ,10 | 10 lines are shown | green
```

Git shows three unchanged lines around each change, the **context**. Changes that are close together share one hunk, as here. If they are far apart, each gets a hunk of its own. The two lengths are equal here, because one line went away (juice) and one came (muffin). If they are different, the file became longer or shorter in this place.

Sometimes there is a strange line below a change:

```text title="Example"
-Water 2.00
\ No newline at end of file
+Water 2.00
```

Both lines look the same, and still Git shows a change. The backslash line belongs to the line above it, and says: at the end of this version, the last line has no line break. Somebody's editor has added it. This is harmless, and no error. Let your editor always write the last line break, then you will not see it again.

In long lines, it is hard to see which word is different. `--word-diff` shows it within the line, as `[-old-]` and `{+new+}`:

```bash
git diff --word-diff -U0
```

```text
diff --git a/menu.txt b/menu.txt
index 214a101..90b85b3 100644
--- a/menu.txt
+++ b/menu.txt
@@ -2 +2 @@
Coffee [-3.50-]{+3.70+}
@@ -8 +7,0 @@ Water 2.00
[-Juice 3.40-]
@@ -10,0 +10 @@ Bun 2.40
{+Muffin 2.90+}
```

`-U0` sets the number of context lines to 0, so you see only the changed places. The rest of the output you know already.

<details>
<summary>For later: hunks with length 0</summary>

`U` stands for "unified", the name of this format. Without context, there are three small hunks, and their headers have some new details:

- `-2 +2`: without a comma, the length is 1. Line 2 became another line 2.
- `-8 +7,0`: length 0 on the new side. One line was here, and now there is none. With length 0, the number is the line **after which** the place is: after the new line 7.
- `-10,0 +10`: the same the other way round. After the old line 10 there was nothing, and now a new line 10 is there.
- `Water 2.00` behind the second `@@`: Git repeats a line from above the hunk that looks like a heading or the start of a function, so you know where you are. In a program, this is very useful. In a menu, it is not.

</details>

Did somebody move a whole block to the right, and 80 lines are red and green? `git diff -w` hides changes that are only spaces, and the one real change is left. `-w` also works with `git show` and `git log -p`. But be careful with YAML and Python: there, the spaces at the beginning have a meaning. So read such a diff without `-w`, too.

And if you need only a summary:

```bash
git diff --stat
```

```text
 menu.txt | 4 ++--
 1 file changed, 2 insertions(+), 2 deletions(-)
```

`4` is the number of changed lines, and `++--` draws them: the plus signs are new lines, the minus signs are lines that went away.

### The short status

```bash
git add menu.txt
echo "Closed on Sunday" >> menu.txt
echo "call the baker" > notes.txt
git status -s
```

```text
MM menu.txt
?? hours.txt
?? notes.txt
```

Two columns stand before each name. The **left** one is the index, the **right** one is the disk:

```boxes
title The two letters of git status -s
row MM menu.txt
seg M | index: staged | green
seg M | disk: changed again after it | red
row ?? hours.txt
seg ? | untracked | gray
seg ? | untracked | gray
```

| Letters | Meaning |
| --- | --- |
| `M ` (letter, space) | Changed and staged |
| ` M` (space, letter) | Changed, but not staged |
| `MM` | Both: staged, and changed again |
| `A ` | New file, staged |
| `D ` | Deletion, staged |
| `R ` | Renamed, staged |
| `??` | Untracked |

`git status -sb` adds a first line with the branch. If a script reads the output, use `git status --porcelain`. This form is promised to stay the same in future versions.

<details>
<summary>Three things that may surprise you</summary>

- `git status` always reports on the whole repository, also if you stand in a folder below. Then the paths begin with `../`, seen from you.
- The letter `T` says that the type has changed, for example from a file to a *symbolic link* (a small file that only points to another path).
- `use -u to show untracked files` means that somebody has turned off the untracked ones. `git config --global --unset status.showUntrackedFiles` turns them on again.

</details>

### Add several things

| Command | What it adds |
| --- | --- |
| `git add menu.txt hours.txt` | These two files |
| `git add branches/` | Everything in this directory |
| `git add '*.txt'` | All files that fit. The quotes give the pattern to Git instead of the shell, so subdirectories are included |
| `git add .` | Everything below the current directory: changed, new and deleted |
| `git add -A` | The same for the whole repository, no matter where you stand |
| `git add -u` | Only files that Git knows already. New files stay outside (`u` stands for "update") |
| `git add -n .` | Nothing. It only says what it would do (`n` stands for "dry run") |

`git add .` is quick and dangerous: it also takes the notes, the password file and the half-finished script. If you use it, look at `git status` afterwards, always.

Something wrong is in the box? Take it out again. The file on the disk does not change:

```bash
git restore --staged menu.txt
git status -s
```

```text
 M menu.txt
?? hours.txt
?? notes.txt
```

The `M` moved from the left column to the right one.

### Skip the box: `git commit -a`

```bash
git commit -a -m "Update the menu and close on Sunday"
git status -s
```

```text
[main 63b0583] Update the menu and close on Sunday
 1 file changed, 3 insertions(+), 2 deletions(-)
?? hours.txt
?? notes.txt
```

`-a` stands for "all": first add all changed files **that are already tracked**, then commit. The two options can be joined: `git commit -am "MESSAGE"` is the same as `-a -m`. It is fine for small changes to one file. Notice what it did not take: `hours.txt` and `notes.txt` are untracked, so they stay. "I committed with `-a`, but my new file is missing" is a very common question.

You can also name files directly: `git commit -m "Change the hours" hours.txt` commits only this file, as it is on the disk now. It goes past the box. What else is in there stays in there, and waits for a later commit. The file must be tracked already.

### Why is there a box at all?

Other systems have no index. They save everything that has changed. Git gives you a chance to **choose** instead. Real work is not tidy. While you repair one thing, you see a typing mistake in another file, and write a note into a third one. With the index, you make three clean commits out of this, although you did everything at the same time. Later, each of them can be understood, tested or taken back alone. [Good commits](/programming/git/06-good-commits/) shows how to add only a part of **one** file.

## Worked example

**Problem:** you have changed two things at the same time: the opening hours, which are finished, and the menu, which is not. Mira needs the hours now.

```bash
git add hours.txt
git commit -q -m "Add the opening hours"
echo "Monday 7-19" > hours.txt
sed -i 's/Cake 3.80/Cake ?.??/' menu.txt
```

1. **Look first.** What is different, and is it all from me?

   ```bash
   git status -s
   ```

   ```text
    M hours.txt
    M menu.txt
   ?? notes.txt
   ```

2. **Choose one thing.** Only the hours go into the box:

   ```bash
   git add hours.txt
   ```

3. **Look into the box.** This is the step that people skip:

   ```bash
   git diff --staged
   ```

   ```text
   diff --git a/hours.txt b/hours.txt
   index a9673d1..5558551 100644
   --- a/hours.txt
   +++ b/hours.txt
   @@ -1 +1 @@
   -Monday 7-18
   +Monday 7-19
   ```

   One file, one line. Exactly what Mira needs.
4. **Close it**, and check that the rest is still on the table:

   ```bash
   git commit -m "Open until 19 on Mondays"
   git status -s
   ```

   ```text
   [main 711f9e5] Open until 19 on Mondays
    1 file changed, 1 insertion(+), 1 deletion(-)
    M menu.txt
   ?? notes.txt
   ```

The unfinished menu is **not** in the commit. With `git commit -a`, it would be, and everybody who gets this commit later would get the `?.??`, too.

## Demo lab

The files are in [`labs/programming/git/02-three-places`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/02-three-places).

You bring a repository into an exact state, and one file has a different version in each of the three places.

1. Create a repository in `~/office`.
2. Create `hours.txt` with the line `Monday 7-18`, `phones.txt` with a number, and `notes.txt` with any text.
3. Make a first commit with **only** `hours.txt`.
4. Make a second commit that adds **only** `phones.txt`. (Its picture then shows both files. Only `phones.txt` is new.)
5. Change `hours.txt` to `Monday 7-19`, and stage it. Do not commit.
6. Change `hours.txt` to `Monday 7-20`. Do not stage it.
7. `notes.txt` stays untracked. `git status -s` must now show `MM hours.txt` and `?? notes.txt`.
8. Predict what `git diff`, `git diff --staged` and `git diff HEAD` will show. Then run them.
9. Run `bash ~/learn/labs/programming/git/02-three-places/check.sh`. Expected: `5 of 5 correct`.

<details>
<summary>Solution</summary>

```bash
mkdir ~/office
cd ~/office
git init -q
echo "Monday 7-18" > hours.txt
echo "Station 555-0101" > phones.txt
echo "buy milk" > notes.txt
git add hours.txt
git commit -q -m "Add the opening hours"
git add phones.txt
git commit -q -m "Add the phone numbers"
echo "Monday 7-19" > hours.txt
git add hours.txt
echo "Monday 7-20" > hours.txt
git status -s
bash ~/learn/labs/programming/git/02-three-places/check.sh
```

```text
MM hours.txt
?? notes.txt
ok     there are exactly two commits
ok     the first commit holds only hours.txt
ok     the second commit changes only phones.txt
ok     hours.txt has three different versions
ok     notes.txt is untracked
5 of 5 correct
```

`git diff` shows 19 to 20, `git diff --staged` shows 18 to 19, and `git diff HEAD` shows 18 to 20.

</details>

To remove the lab: `rm -rf ~/office`.

## Exercises

**Recall**

1. Name the three places, and the command that moves a change from the first to the second, and from the second to the third.
2. Which two versions does `git diff` compare? And `git diff --staged`?
3. What does `??` mean in `git status -s`?

**Apply**

4. In a new repository, create `a.txt` and `b.txt`. Commit only `b.txt`. Prove with `git show --stat` that `a.txt` is not in it.
5. Stage a change, and take it out of the index again, without losing it.
6. Print the version of a file that will be in the next commit, although the disk has a newer one.

**Troubleshoot**

7. `git diff` prints nothing, but `git status` says "Changes to be committed". Where are the changes?
8. A colleague used `git commit -am "Add deploy script"`, but the script is not in the commit. Why?
9. Your commit has an older version of your file than the disk. What did you do, and in which order?

**Design**

10. A team wants to forbid `git add .`. What do you suggest instead of a ban?
11. A script commits generated files each night. Which form of `git status` does it use to find out whether there is anything to commit, and why this one?
12. You have repaired a bug, corrected a comment and renamed a variable in three files. How many commits do you make?

<details>
<summary>Solutions</summary>

1. Working directory, index, repository. `git add`, then `git commit`.
2. Disk and index. Index and last commit.
3. The file is untracked: Git sees it, but was never told to keep it.
4. ```bash
   mkdir ~/ex4 && cd ~/ex4 && git init -q
   touch a.txt b.txt
   git add b.txt
   git commit -q -m "Add b"
   git show --stat --oneline
   ```

   ```text
   600b471 (HEAD -> main) Add b
    b.txt | 0
    1 file changed, 0 insertions(+), 0 deletions(-)
   ```

5. ```bash
   echo "new" > b.txt
   git add b.txt
   git restore --staged b.txt
   git status -s
   cat b.txt
   ```

   ```text
    M b.txt
   ?? a.txt
   new
   ```

6. `git show :b.txt`, with a colon and nothing before it.
7. In the index. `git diff --staged` shows them.
8. The script was a new file, so it was untracked. `-a` takes only files that Git knows already. `git add` is needed once.
9. `git add`, then edited again, then `git commit`. The commit takes the version from the moment of `git add`.
10. Look instead of a ban: `git status` and `git diff --staged` before each commit, a good `.gitignore` (a list of files that Git shall leave alone, see [Ignoring files](/programming/git/04-ignoring-files/)), and an automatic check for secrets. `git add -u` or explicit names are good habits.
11. `git status --porcelain`. Its format is promised to stay stable. If the output is empty, there is nothing to commit.
12. Three, if they are independent. Each one has a different "why", and each one can be taken back alone.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/02-three-places/break.sh
```

```text
Broken. Your repository is /home/you/broken-prices
```

**What Mira reports:** "Lena wanted to correct the price of the cappuccino. In the file, I read 4.40, and this is right. But I do not trust it. Please make sure that the **commit** has 4.40 and nothing else has changed."

Work in `~/broken-prices`. Find out what the next commit would contain **before** you make it. At the end, `git show` must show a change from 4.20 to 4.40.

<details>
<summary>Hint</summary>

Compare neighbours: `git status -s`, then `git diff --staged`, then `git diff`.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-prices
git status -s
git diff --staged -U0
```

```text
MM prices.txt
diff --git a/prices.txt b/prices.txt
index 95090fb..6606a5d 100644
--- a/prices.txt
+++ b/prices.txt
@@ -2 +2 @@ Coffee 3.50
-Cappuccino 4.20
+Cappuccino 0.42
```

`MM` is the warning. In the index, there is 0.42, a typing mistake that Lena staged and then corrected only on the disk. A plain `git commit` would save 0.42, although everybody sees 4.40 in the file. Stage the present version, look again, and commit:

```bash
git add prices.txt
git diff --staged -U0
git commit -q -m "Raise the cappuccino to 4.40"
git show HEAD:prices.txt
```

```text
diff --git a/prices.txt b/prices.txt
index 95090fb..906e219 100644
--- a/prices.txt
+++ b/prices.txt
@@ -2 +2 @@ Coffee 3.50
-Cappuccino 4.20
+Cappuccino 4.40
Coffee 3.50
Cappuccino 4.40
Tea 2.90
```

So this is how a 0.42 can reach four branches **even with Git**. Nobody lied. The file on the screen was right, and the box was wrong.

Clean up with `bash ~/learn/labs/programming/git/02-three-places/teardown.sh`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is the index?
- A list of all commits
+ The place where the next commit is prepared
- A backup of your files
! Also called staging area. `git add` writes to it.

? You run `git add a.txt`, edit `a.txt` again, and commit. What is in the commit?
+ The version at the time of `git add`
- The newest version
- Both versions
! The index holds a copy. `git status` shows the file in both groups.

? Type the command that shows what the next commit will contain, line by line.
= git diff --staged
= git diff --cached
! It compares the index with the last commit.

? `git diff` prints nothing after `git add`. Why?
- The changes are lost
+ The disk and the index are equal now
- Git needs a commit first
! `git diff` compares only these two.

? In `git status -s`, what does the right column show?
- The index compared with the last commit
+ The disk compared with the index
- The server
! The left column is the index.

? Type the command that takes `x.txt` out of the index, but leaves the file as it is.
= git restore --staged x.txt
= git restore -S x.txt
= git reset x.txt
= git reset HEAD x.txt
= git reset -- x.txt
! `git reset x.txt` is the older way and does the same.

? What does `git commit -a` leave out?
- Changed files
- Deleted files
+ New files that were never added
! `-a` takes only tracked files.

? A hunk begins with `@@ -10,4 +10,6 @@`. What happened in this place?
+ Two more lines are there now than before
- Two lines are missing now
- Six lines were deleted
! 4 lines on the old side, 6 on the new side.

? Which command adds changes and deletions of known files, but no new files?
- `git add .`
- `git add -A`
+ `git add -u`
! `u` stands for "update".

? What do you do immediately before every commit?
+ Look at `git status` and `git diff --staged`
- Run `git add .` once more
- Restart the terminal
! You see exactly what will be saved.
```

## Common mistakes

- **`git add .` without looking.** Notes, logs and passwords come along.
- **Editing after `git add`**, and forgetting the second `git add`.
- **Expecting `git diff` to show new files.** Untracked files are not in it. After `git add`, `git diff --staged` shows them.
- **Not reading `git status`.** The solution is often printed in brackets.
- **Mixing up `git restore FILE` and `git restore --staged FILE`.** The first one throws away your change on the disk, for good. The second one only empties the box.

## In production

- **Nightly jobs** that commit the configuration of routers or databases use `git add -A`, and then `git diff --staged --quiet || git commit -m "..."`. `--quiet` prints nothing and only sets the exit code: 1 if there is a difference. So no empty commits are tried. Before `git add`, remove lines that change by themselves, such as a time stamp. Otherwise every night has a "change".
- **Pipelines** check generated files with the same trick: create the files again, then run `git diff --exit-code`. If the exit code is not 0, somebody forgot to commit the new version.
- **Checks before a commit** (hooks) should look at the index and not at the disk, because the index is what will be saved. The page about [hooks](/programming/git/27-hooks/) shows it.

## Oral questions

1. *What is the staging area for?* Strong answer: choosing what the next commit contains; several clean commits from one untidy hour; a last check. ([Why is there a box at all?](#why-is-there-a-box-at-all))
2. *Explain `git diff`, `git diff --staged` and `git diff HEAD`.* Strong answer: names the two compared versions for each; says why `git diff` is empty after `add`. ([What is different?](#what-is-different-three-questions))
3. *Can one file be staged and not staged at the same time?* Strong answer: yes, three versions; `MM`; the commit takes the one from the index. ([One file, three versions](#one-file-three-versions))
4. *How do you read a hunk header?* Strong answer: old start and length, new start and length, three lines of context. ([Read a diff](#read-a-diff))
5. *Your fix was committed together with something unfinished. How do you avoid it next time?* Strong answer: explicit names in `git add`, `git diff --staged` before the commit, small commits.

## Cheat sheet

| Task | Command |
| --- | --- |
| What is where? | `git status`, short: `git status -s` |
| Prepare a file | `git add FILE` |
| Prepare all known files | `git add -u` |
| Take out of the index | `git restore --staged FILE` |
| Not yet added | `git diff` |
| In the next commit | `git diff --staged` |
| Everything since the last commit | `git diff HEAD` |
| Only a summary | `git diff --stat` |
| Words instead of lines | `git diff --word-diff` |
| A file from the last commit, from the index | `git show HEAD:FILE`, `git show :FILE` |
| Add known files and commit | `git commit -am "WHY"` |
| For scripts | `git status --porcelain`, `git diff --quiet` |

## Primary sources

- [Pro Git: Recording changes to the repository](https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository)
- [git-status](https://git-scm.com/docs/git-status), [git-add](https://git-scm.com/docs/git-add), [git-diff](https://git-scm.com/docs/git-diff)
- [The format of a diff](https://git-scm.com/docs/diff-generate-patch)

```next
You always know what is on the table, what is in the box, and what was sent.
After half a year, the repository has many commits. Mira asks: "What did a cocoa cost before Christmas? And since when do we sell muffins?" The answer is in there. But who wants to read every photo?
/programming/git/03-history/ | Reading the history
```
