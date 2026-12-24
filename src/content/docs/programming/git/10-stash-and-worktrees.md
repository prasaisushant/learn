---
title: Stash and worktrees
description: Put half-finished work aside with git stash, or open a second folder for another branch with git worktree, and know when each one is better.
sidebar:
  label: Stash and worktrees
  order: 10
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 60 minutes with the lab.*

```story
Passengers stand in front of a closed door at the airport. The opening hours on the website are wrong. Lena has twelve changed lines of the autumn menu on her screen, and none of them is finished.
"If I commit now, everybody sees half a menu," she says. "If I throw it away, I start again."
You type two words. Her folder is clean. She repairs the hours in one minute, types two more words, and all twelve lines are back.
```

```guess
? Where does Git put work that you "stash"?
- Into a hidden folder beside your files
- Only into the memory of the computer
+ Into a commit
! A stash is a normal commit that belongs to no branch. Git has only this one way to keep something. That is why a lost stash can often be found again.
```

## The basics first

### The drawer

You are drawing at your desk, and somebody needs the desk. You put everything into a drawer, as it is. Later, you take it out and go on.

```scene
title The drawer under the desk
d folder 8,0.5 "Your folder" "half-finished menu"
s box 50,0.5 "Stash" "the drawer"
m lock 92,0.5 "main" "the hours"
step `git stash` puts all changes into the drawer. The folder is clean, as after the last commit. | d>s "git stash" blue | hi s
step Now you have space. Repair the opening hours and commit. | d>m "urgent repair" red | hi m
step `git stash pop` takes the work out of the drawer again. | s>d "git stash pop" green | hi d
```

### Do it

```bash
mkdir ~/desk
cd ~/desk
git init -q
echo "Coffee 3.50" > menu.txt
echo "Airport 5-22" > hours.txt
git add .
git commit -q -m "Add menu and hours"
echo "Pumpkin soup ?.??" >> menu.txt
git stash
```

```text
Saved working directory and index state WIP on main: 4d65edc Add menu and hours
```

("WIP" means "work in progress". Then come the branch and the commit on which you stood.)

```bash
git status -s
cat menu.txt
```

```text
Coffee 3.50
```

The status prints nothing: clean. The soup is gone from the desk. Now the urgent repair, and then take the work out again:

```bash
echo "Airport 4-23" > hours.txt
git commit -q -am "Correct the hours of the airport"
git stash pop
```

```text
On branch main
Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
	modified:   menu.txt

no changes added to commit (use "git add" and/or "git commit -a")
Dropped refs/stash@{0} (7c7bb26e57d4425bd213acb72f8aa98da15874f2)
```

"Dropped" at the end means: the drawer is empty again. The soup is back, and the repair is in the history.

:::tip[First visit?]
Learn `git stash -u` and `git stash pop`. When you have used the drawer three times in one day, come back and read about worktrees.
:::

## Why this matters

An engineer had been searching for a fault in a deployment script since the morning. Fourteen small changes, some of them important discoveries. At 11:20, an alarm: a certificate had expired. They had to go to another branch at once, and Git refused, because of the changes. The quick answer on the internet was `git checkout -f`. It worked immediately, because `-f` threw away all fourteen changes.

The certificate was renewed after four minutes. The search of the morning started again from zero.

Interruptions are normal in operations. Whoever must choose between "answer the alarm" and "keep my work" has already lost. `git stash` takes one second.

## Objectives

After this page you can:

- put work aside and take it back, including new files
- keep several stashes apart, look into them, and apply only one
- solve a conflict that comes up while taking work back
- open a second folder for another branch with `git worktree`
- decide between stash, worktree and a temporary commit

## Prerequisites

- [Branches](/programming/git/07-branches/): what happens to changes when you switch
- [Conflicts](/programming/git/09-conflicts/)

## Mental model

```mermaid
flowchart LR
  subgraph one["One desk: stash"]
    A["task A"] -->|"into the drawer"| B["task B"]
    B -->|"out of the drawer"| A
  end
  subgraph two["Two desks: worktree"]
    C["folder 1: task A"]
    D["folder 2: task B"]
  end
```

- **Stash:** one desk, and things go into a drawer. Good for minutes.
- **Worktree:** a second desk, connected to the same archive. Good for hours and days, or if both must be open at the same time.
- **A temporary commit** on your own branch: write "WIP" on it and tidy up later. Good if you go home, because a normal push sends it to the server. A stash stays where it is.

## In depth

### What goes into the drawer, and what does not

```bash
echo "call the farmer" > ideas.txt
echo "password" > secret.env
echo "*.env" > .gitignore
git add .gitignore && git commit -q -m "Ignore env files"
git stash
git status -s
```

```text
Saved working directory and index state WIP on main: ab12a07 Ignore env files
?? ideas.txt
```

`ideas.txt` is still there. **Untracked files are not taken**, unless you say so:

| Command | Takes |
| --- | --- |
| `git stash` | Changes in tracked files |
| `git stash -u` | Also untracked files (`u` for "untracked") |
| `git stash -a` | Also ignored files (`a` for "all"). Rarely a good idea |
| `git stash push menu.txt` | Only this file |
| `git stash push -p` | Asks for each hunk |
| `git stash push --staged` | Only what is in the index |
| `git stash push --keep-index` | Everything, but leaves on the disk what is staged |

```bash
git stash -u -m "Ideas for autumn"
git status -s
ls
```

```text
Saved working directory and index state On main: Ideas for autumn
hours.txt  menu.txt  secret.env
```

`-m` gives the stash a name. (`git stash push -m "..."` is the complete form.) Do it always. In a week, "WIP on main" tells you nothing.

Is there nothing to put away, Git says `No local changes to save`, and makes **no** entry. This is dangerous in a script: the `git stash pop` at its end then takes out an older, strange entry. For scripts, there is `--autostash`, see [In production](#in-production). (And a stash needs a commit to build on. In a brand-new repository, Git says `You do not have the initial commit yet`.)

### Several drawers

The stash is a pile. The newest one lies on top and has the number 0:

```bash
git stash list
git stash show -p stash@{1}
```

```text
stash@{0}: On main: Ideas for autumn
stash@{1}: WIP on main: ab12a07 Ignore env files
diff --git a/menu.txt b/menu.txt
index 40c5ac5..5853778 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1 +1,2 @@
 Coffee 3.50
+Pumpkin soup ?.??
```

| Command | What it does |
| --- | --- |
| `git stash list` | Show all |
| `git stash show stash@{1}` | Which files? With `-p`, the diff. With `-u`, also the new files |
| `git stash pop` | Take out the newest one and delete it from the pile |
| `git stash apply stash@{1}` | Take out a certain one, and **keep** it in the pile |
| `git stash drop stash@{1}` | Delete one |
| `git stash clear` | Delete all. Without a question |
| `git stash branch NAME` | Make a branch at the place where the stash was made, and put it there. If it works, the entry is deleted |

Now take out the older one, by its number:

```bash
git stash pop --quiet stash@{1}
git stash list
cat menu.txt
```

```text
stash@{0}: On main: Ideas for autumn
Coffee 3.50
Pumpkin soup ?.??
```

The numbers **move up**. After `git stash drop stash@{1}`, the old number 2 is number 1. If you type the same command again, you delete another entry than you think. So type `git stash list` before every `drop`, or begin with the highest number.

What about the box, the index? A plain `pop` brings changes back as **not** staged, even if you had staged them. `git stash pop --index` restores this, too. Git can do it, because a stash is made of ordinary commits:

```boxes
title What is in one stash
row The entry
seg stash@{0} | tracked files as they were on the disk | blue
row Its parents
seg ^1 | the commit where you stood | gray
seg ^2 | what was in the index | orange
seg ^3 | the new files, only with -u | green
```

So you can look into each part. `git show 'stash@{0}^2:menu.txt'` prints the version that was staged.

A stash belongs to no branch. You can fill the drawer on `main` and empty it on `autumn`. This is useful if you have started on the wrong branch.

### If it does not fit any more

Between putting away and taking out, the file has changed at the same place:

```bash
git stash -q -m "The soup"
echo "Lentil soup 5.90" >> menu.txt
git commit -q -am "Add lentil soup"
git stash pop
```

```text
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
On branch main
Unmerged paths:
  (use "git restore --staged <file>..." to unstage)
  (use "git add <file>..." to mark resolution)
	both modified:   menu.txt

no changes added to commit (use "git add" and/or "git commit -a")
The stash entry is kept in case you need it again.
```

The last line is important: **"The stash entry is kept in case you need it again."** Nothing is lost. Solve the conflict like every other one. Then delete the stash yourself:

```bash
cat menu.txt
printf '%s\n' "Coffee 3.50" "Lentil soup 5.90" "Pumpkin soup ?.??" > menu.txt
git restore --staged menu.txt
git stash drop
```

```text
Coffee 3.50
<<<<<<< Updated upstream
Lentil soup 5.90
||||||| Stash base
=======
Pumpkin soup ?.??
>>>>>>> Stashed changes
Dropped refs/stash@{0} (e8db9f96f6ab40cbcd2cef92e972aebe3e668528)
```

The names at the markers are different from those of a merge. "Updated upstream" is what is in your folder now, so the newest commit. "Stash base" is the file as it was when you put your work away (you see this part because `zdiff3` from the [last page](/programming/git/09-conflicts/) is on). "Stashed changes" is what comes out of the drawer. The part of the base is empty here, because at this place there was no line yet: both soups are new.

(`git restore --staged` marks the file as solved, without preparing it for a commit.) Do you want to give up the `pop` instead? `git reset --merge` takes away the conflict and what the `pop` has changed in tracked files. The entry is still in the drawer. Two things to know:

- Your other changes stay only if they are **not staged**. (`git reset --hard` would delete those, too.)
- **New** files from a stash with `-u` stay in the folder. Delete them before the next `pop`, otherwise Git says `already exists, no checkout`. They are still in the entry.

If there are many conflicts, there is an easier way: `git stash branch autumn`. It goes back to the commit where you made the stash. There, it always fits. You then bring the branch together with `main` when you have time.

Two more messages from this corner:

- `Your local changes to the following files would be overwritten by merge`: the folder does not have to be clean for a `pop`, but there are changes in **the same file**. Git has done nothing, and the entry is still there. Commit first, then `pop`.
- `menu.txt: needs merge`: you wanted to stash in the middle of a conflict. This is not possible. Finish the merge, or stop it with `--abort`, or take a second desk (below).

### The drawer is not an archive

- A stash is only on **your** computer. A normal `push` does not take it along. If it must travel, use a branch.
- `git stash clear` and `git stash drop` delete without a question.
- After three weeks, nobody knows any more what `stash@{4}` was.

So: whatever is older than a day belongs on a branch. Dropped the wrong one? `drop` prints the hash. `git stash apply HASH` brings it back, as long as Git has not cleaned up. [Recovering lost work](/programming/git/18-recovery/) shows how to find it without the hash.

<details>
<summary>For later: a stash that travels (since Git 2.51)</summary>

You need `push` and `fetch` for this, see [Remote repositories](/programming/git/13-remotes/).

```bash norun
git stash export --to-ref refs/stashes/me
git push origin refs/stashes/me
```

On the other computer:

```bash norun
git fetch origin refs/stashes/me:refs/stashes/me
git stash import refs/stashes/me
```

`--to-ref` gives the exported stashes a name, so that `push` can send them. In `A:B`, `A` is the name on the server and `B` the name here.

</details>

### Two desks: `git worktree`

Sometimes you need two branches **at the same time**: a long test runs in one, while you go on working in the other. Or you compare two versions of a program side by side. With `switch`, the files would change under the running test.

Mira has decided: the pumpkin soup costs 6.20. So the menu is finished, and `release` may start from it:

```bash
sed -i 's/?.??/6.20/' menu.txt
git add -A && git commit -q -m "Finish the autumn menu"
git branch release
git worktree add ../desk-release release
git worktree list
```

```text
Preparing worktree (checking out 'release')
HEAD is now at cfdcbfb Finish the autumn menu
/home/you/desk         cfdcbfb [main]
/home/you/desk-release cfdcbfb [release]
```

Each line of the list is one desk: the folder, the commit, and the branch in brackets. So now there is a second folder, with the branch `release` in it:

```tree
title Two folders, one repository
folder desk | the first desk: branch main
  folder .git | the archive, for both
  file menu.txt
folder desk-release | the second desk: branch release
  file .git | a small file that says: the archive is over there
  file menu.txt
```

```bash
cat ../desk-release/.git
cd ../desk-release
sed -i 's/Coffee 3.50/Coffee 3.60/' menu.txt
git commit -q -am "Correct the coffee price"
cd ../desk
git log --oneline -2 release
```

```text
gitdir: /home/you/desk/.git/worktrees/desk-release
b0b2020 (release) Correct the coffee price
cfdcbfb (HEAD -> main) Finish the autumn menu
```

The commit was made in the second folder, and the first one knows it immediately, without `push` or `pull`. Both use the same archive. This is the difference to a second clone.

- **One branch can only be open in one worktree.** Otherwise, two desks would move the same sign. In `git branch`, a `+` marks a branch that is open on another desk.
- Ignored files, such as `.env` or `node_modules`, are not in the new folder. You must create them there.
- Remove it with `git worktree remove ../desk-release`. The branch and its commits stay. If you have already deleted the folder by hand, `git worktree prune` tidies up.
- Branches, tags and the stash are shared. A running merge, rebase or bisect belongs to one desk alone.

Other ways to open a desk:

| Command | Opens |
| --- | --- |
| `git worktree add ../login` | The branch `login` (the last part of the path). If there is none, Git makes it |
| `git worktree add -b fix/hours ../fix main` | A new branch, starting from `main` |
| `git worktree add --detach ../old HEAD~3` | An old commit, without a branch |
| `git worktree add ../rev rev`, and `rev` is only on the server | A new branch `rev` that follows `origin/rev`. (With `origin/rev` as the last word, you get no branch, but a detached `HEAD`) |

And what is still in your drawer? The stash is shared, so you can ask from each desk:

```bash
git stash list
```

```text
stash@{0}: On main: Ideas for autumn
```

"Ideas for autumn", from the beginning of this page. Nobody has missed it. This is exactly how things get lost in a drawer. Take it out with `git stash pop`, or throw it away.

<details>
<summary>Something is wrong with a desk</summary>

| What you see | Reason | What helps |
| --- | --- | --- |
| You want to move a desk | `mv` alone breaks the connection | `git worktree move ../old ../new` |
| `git worktree list` says `prunable` | Somebody has moved or deleted the folder by hand | Moved: `git worktree repair ../new`. Deleted: `git worktree prune` |
| `not a git repository` in a desk | The **main** folder was moved | `git worktree repair` in the main folder |
| The desk is on a USB disk that is not always there | It may be tidied up by mistake | `git worktree lock --reason "on usb" ../DESK`. Before you remove it: `git worktree unlock ../DESK` |
| A commit without a branch is missing after `remove` | The diary of `HEAD` belongs to the desk, and has gone with it | `git fsck` finds it, see [Recovery](/programming/git/18-recovery/) |

In all of these cases, the commits themselves are not lost at once. Only with the last one, be quick: Git may clean up a commit without a name after about two weeks.

</details>

:::danger[What `remove` deletes without a word]
If there are changed or untracked files on the desk, `git worktree remove` refuses: `contains modified or untracked files, use --force to delete it`. Good. But it does **not** count ignored files. The `.env` that you have written by hand there is deleted with the folder, without a warning, and Git cannot bring it back, because it never knew it. Look before:

```bash norun
git -C ../desk-release status -s --ignored
```

Lines with `!!` are ignored files. Copy what you still need.
:::

```bash
git worktree remove ../desk-release
git worktree list
```

```text
/home/you/desk cfdcbfb [main]
```

### Which one?

| Situation | Best choice |
| --- | --- |
| Five minutes for something urgent | `git stash -u`, then `pop` |
| You began on the wrong branch | `git stash`, `git switch`, `git stash pop`; or simply `git switch -c NAME` |
| Test only what is staged | `git stash push --keep-index` |
| Repair in the old version, while a build runs here | `git worktree` |
| Look at the branch of a colleague, your own work stays open | `git worktree` |
| End of the day | A temporary commit on your branch, and push it |

## Worked example

**Problem:** the test of the whole menu takes 20 minutes, and it is running. At this moment, Mira needs a correction on the branch `release`. If you switch the branch now, the test reads the wrong files.

1. **Stash?** No. It would also change the files under the running test.
2. **A second clone?** It would work, but it copies everything, and the commit must travel through the server.
3. **A worktree.** One command:

   ```bash
   git worktree add -q ../hotfix release
   cd ../hotfix
   git status -sb
   ```

   ```text
   ## release
   ```

4. **Repair and commit** there. The first folder is not touched:

   ```bash
   echo "Closed on 1 May" >> hours.txt
   git commit -q -am "Close on 1 May"
   cd ../desk
   git status -sb
   git log --oneline -1 release
   ```

   ```text
   ## main
   ed5f1c3 (release) Close on 1 May
   ```

5. **Bring the correction to `main`, too.** The mistake was in both versions. Merge `release` into `main` when the test has finished. And tidy up: `git worktree remove ../hotfix`.

   ```bash
   git merge -q --no-edit release
   git worktree remove ../hotfix
   cat hours.txt
   ```

   ```text
   Airport 4-23
   Closed on 1 May
   ```

Step 5 is often forgotten. Then the mistake comes back with the next release, although it "was repaired already".

## Demo lab

The files are in [`labs/programming/git/10-stash-and-worktrees`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/10-stash-and-worktrees). The script creates `~/stash-lab`:

```bash
bash ~/learn/labs/programming/git/10-stash-and-worktrees/setup.sh
cd ~/stash-lab
git status -sb
```

```text
Created /home/you/stash-lab. You are on autumn, with unfinished work.
## autumn
 M menu.txt
?? ideas.txt
```

You are on `autumn`, in the middle of something. The airport calls: it is open from 4 to 23.

1. Put everything aside, also the new file, with a name.
2. On `main`, change `Airport 5-22` to `Airport 4-23`, and commit.
3. The branch `release` needs it, too. Do it in a **worktree** in `../stash-lab-release`: merge `main` there (a fast-forward).
4. Remove the worktree.
5. Go back to `autumn` and take your work out. Nothing of it may be committed.
6. Run `check.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash
git stash -q -u -m "Autumn menu, half finished"
git switch -q main
sed -i 's/Airport 5-22/Airport 4-23/' hours.txt
git commit -q -am "Correct the hours of the airport"
git worktree add -q ../stash-lab-release release
git -C ../stash-lab-release merge -q main
git worktree remove ../stash-lab-release
git switch -q autumn
git stash pop -q
git status -s
bash ~/learn/labs/programming/git/10-stash-and-worktrees/check.sh
```

```text
 M menu.txt
?? ideas.txt
ok     main has the new hours of the airport
ok     release has them too, and no pumpkin soup
ok     the unfinished menu is back on autumn, not committed
ok     ideas.txt is back and untracked
ok     the stash is empty
ok     no second worktree is left
6 of 6 correct
```

`git -C DIRECTORY` runs a command in another directory, without `cd`.

</details>

## Exercises

Where a repository is needed, work in `~/stash-lab`.

**Recall**

1. What does `git stash` leave behind without further options?
2. What is the difference between `pop` and `apply`?
3. What do two worktrees share, and what not?

**Apply**

4. Put only the file `menu.txt` aside, and leave your other changes as they are.
5. Make two stashes. Then show the content of the second newest one, without taking it out.
6. Open the state before the last commit in a second folder, without a branch.

**Troubleshoot**

7. "I ran `git stash pop`, and my new file is not there." Two possible reasons?
8. `git switch release` says: `fatal: 'release' is already used by worktree at '/home/you/desk-release'`. What now?
9. A colleague ran `git stash clear` on Friday evening. What do you tell them?

**Design**

10. In your team, stashes are used as a to-do list. Which risk do you see, and what do you suggest?
11. You must keep versions 1, 2 and 3 of a product running at the same time and repair things in all of them. How do you set up your computer?
12. Why is a temporary commit better than a stash at the end of the day?

<details>
<summary>Solutions</summary>

1. Untracked files (`-u` takes them) and ignored files (`-a`).
2. `pop` deletes the entry if everything went well. `apply` keeps it.
3. They share the archive: commits, branches, stashes, settings. Each has its own files, its own index and its own `HEAD`.
4. `git stash push menu.txt`.
5. `git stash show -p stash@{1}`.
6. ```bash
   git worktree add -q --detach ../old HEAD~1
   git -C ../old log --oneline -1
   git worktree remove ../old
   ```

   ```text
   6cac9a5 (HEAD) Add menu and hours
   ```

7. It was untracked, and the stash was made without `-u`: then it never left the folder, so look whether it was deleted or is on another path. Or there was an older stash, and `pop` took the newest one: `git stash list`.
8. The branch is open in the other folder. Go there, or remove the worktree if nobody needs it: `git worktree remove /home/you/desk-release`.
9. Do not panic, and do not run any cleaning. The stashes were commits, and they are still in the archive for some time, without a name. `git fsck --unreachable` lists them. The page about recovering lost work shows it.
10. They are only on one disk, have no place in reviews or backups, and get old. Better: one branch per idea, pushed to the server, or an entry in the ticket system.
11. One clone, and one worktree per version (`product-v1`, `product-v2`, `product-v3`), each on its release branch. A commit is visible in all of them immediately and can be brought over.
12. It can be pushed, so it survives a broken disk, and a colleague can continue. It is on the right branch and has a message.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/10-stash-and-worktrees/break.sh
```

```text
Broken. Your repository is /home/you/broken-stash
```

**What Lena reports:** "I took my work out of the stash, and now there are signs in the file. Did I lose the plum cake? And why is the stash still there, although I said `pop`?"

Work in `~/broken-stash`. Lena wanted the tea for 3.10 and the plum cake. Meanwhile, the tea on `main` was raised to 3.00. Mira says: 3.10 is right. At the end, both changes are in the file as an uncommitted change, and the stash is empty.

<details>
<summary>Hint</summary>

Read the names at the markers: which side came out of the drawer? And remember what `pop` does with the entry if there is a conflict.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-stash
git status -s
cat menu.txt
git stash list
```

```text
UU menu.txt
Coffee 3.50
<<<<<<< Updated upstream
Tea 3.00
||||||| Stash base
Tea 2.90
=======
Tea 3.10
>>>>>>> Stashed changes
Cocoa 3.90
Plum cake 4.20
stash@{0}: WIP on main: 7adc416 Add the menu
```

The plum cake is there. `UU` means that both sides have changed the file, so there is a conflict, in the tea line. "Stashed changes" is the side that comes out of the drawer. Because of the conflict, `pop` did not delete the entry. This is a safety net and no mistake.

```bash
printf '%s\n' "Coffee 3.50" "Tea 3.10" "Cocoa 3.90" "Plum cake 4.20" > menu.txt
git restore --staged menu.txt
git diff -U0
git stash drop -q
git stash list
```

```text
diff --git a/menu.txt b/menu.txt
index 93667d6..fb9abcc 100644
--- a/menu.txt
+++ b/menu.txt
@@ -2 +2 @@ Coffee 3.50
-Tea 3.00
+Tea 3.10
@@ -3,0 +4 @@ Cocoa 3.90
+Plum cake 4.20
```

Compare before you drop: `git stash show -p` shows once more what was in the drawer. Only when everything is on the desk, the entry may go.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `git stash` not take, without further options?
- Changed files
- Staged files
+ New, untracked files
! `git stash -u` takes them, too.

? Type the command that takes out the newest stash and deletes the entry.
= git stash pop
! `apply` would keep it.

? `git stash pop` reports a conflict. What happens to the entry?
- It is deleted
+ It is kept
- It becomes a branch
! After solving the conflict, delete it with `git stash drop`.

? What is a stash, technically?
- A copy of the folder
+ A commit that belongs to no branch
- A file in your home directory
! So it has a hash, too.

? What does `git worktree add ../b release` do?
+ It opens the branch `release` in a second folder
- It copies the repository to `../b`
- It renames the branch
! Both folders share one archive.

? Can the same branch be open in two worktrees?
- Yes
+ No
! Both would move the same sign.

? Type the option that gives a stash a name, together with the text `soup`: `git stash push ...`
= -m "soup"
= -m 'soup'
= -m soup
= --message "soup"
! `git stash -m "soup"` works, too.

? A test is running and reads your files. You must work on another branch. What do you use?
- `git stash`
- `git switch`
+ `git worktree`
! The other two change the files under the running test.

? It is evening, and the work is not finished. What is the safest way?
- A stash
+ A commit on your own branch, and push it
- Leave everything open
! Only the server copy survives a broken disk.

? Type the command that lists all stashes.
= git stash list
! The newest one is `stash@{0}`.
```

## Common mistakes

- **Forgetting `-u`.** The new file stays on the desk and comes along to the other branch.
- **Forgetting that a stash exists.** Look at `git stash list` once a week. `git status --show-stash` tells you, too.
- **`git checkout -f` or `git reset --hard` to get a clean folder.** That is not putting aside, that is throwing away.
- **Deleting a worktree folder and being surprised** that the branch still counts as open. `git worktree prune`.

## In production

- **Build servers** use worktrees to check out many branches from one archive. This saves time and disk space for large repositories.
- **`git pull` with local changes:** `git pull --autostash` and `git rebase --autostash` put your changes aside and take them out again at the end. `git config --global rebase.autoStash true` makes it permanent. For `git merge --autostash`, the end is the final `git commit` (or `--abort`). If something does not fit then, you read `Applying autostash resulted in conflicts`. Do not `pop` a second time: solve the markers as in [If it does not fit any more](#if-it-does-not-fit-any-more).
- **Automatic helpers and coding agents** often get a worktree each, so that several of them can work in the same repository without disturbing each other.
- **On a server** that is configured from Git, a stash list with entries means: somebody has changed something by hand and hidden it. This is a finding, not a convenience.

## Oral questions

1. *You are in the middle of a change, and an urgent repair comes in. What do you do?* Strong answer: `stash -u` with a name, or a worktree; repair from the right base; bring it to all versions; take the work back. ([Which one?](#which-one))
2. *What are the limits of the stash?* Strong answer: only local, no untracked files without `-u`, quickly forgotten, conflicts possible. ([The drawer is not an archive](#the-drawer-is-not-an-archive))
3. *Worktree or second clone?* Strong answer: shared archive, commits visible at once, less space; one branch only once; ignored files are missing. ([Two desks](#two-desks-git-worktree))
4. *What happens with a conflict in `stash pop`?* Strong answer: markers as in a merge, the entry stays, drop it yourself; `stash branch` as a way out. ([If it does not fit any more](#if-it-does-not-fit-any-more))
5. *How do you test exactly what you are about to commit?* Strong answer: `stash push --keep-index`, test, `pop`; why: the disk has more than the index.

## Cheat sheet

| Task | Command |
| --- | --- |
| Put everything aside, with a name | `git stash -u -m "NAME"` |
| Take it back | `git stash pop` |
| List, look | `git stash list`, `git stash show -p stash@{N}` |
| Take a certain one, keep it | `git stash apply stash@{N}` |
| Only one file | `git stash push FILE` |
| Stash as a branch | `git stash branch NAME` |
| Second folder for a branch | `git worktree add ../DIR BRANCH` |
| Second folder with a new branch | `git worktree add -b NEW ../DIR START` |
| List, remove | `git worktree list`, `git worktree remove ../DIR` |

## Primary sources

- [Pro Git: Stashing and cleaning](https://git-scm.com/book/en/v2/Git-Tools-Stashing-and-Cleaning)
- [git-stash](https://git-scm.com/docs/git-stash)
- [git-worktree](https://git-scm.com/docs/git-worktree)

```next
An alarm in the middle of your work costs you one second, and not the morning.
The autumn branch is three weeks old now. In the picture of the history, lines cross each other like the cables behind the bar. Lena has heard that there is a command that makes one straight line out of it. She has also heard that a colleague of a friend destroyed a whole project with it. Both are true.
/programming/git/11-rebase/ | Rebase
```
