---
title: Recovering lost work
description: Find deleted branches, commits after a reset, dropped stashes and files that were only added, and repair a damaged repository.
sidebar:
  label: Recovering lost work
  order: 18
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 90 minutes with the lab.*

```story
The cellar, eleven in the evening. On the table is Tom's laptop, beside it your own, with the copy in `~/recipes-tom`. Upstairs, Mira is counting the till, for the third time. She is not counting. She is waiting.
"But nothing in Git is gone just because its name is gone", Tom wrote in his letter. He has deleted the branch with the spices. He has even deleted the diary, so that `git reflog` is empty.
You have one sentence, and Git's memory. How do you find something that has no name?
```

```guess
? You run `git branch -D spices`. What does Git delete at this moment?
- The commits of the branch
- The commits and the files
+ A small text file with the name of the branch
! The commits stay in the archive for weeks. Only the sign that led to them is gone.
```

## The basics first

### Lost and found

At a railway station, a lost umbrella does not disappear. It lies in the lost property office, without a name on it. After some weeks, somebody clears the shelves. Until then, you can get it back, if you know where to ask.

In Git, the lost property office is the archive itself, in `.git`. Everything that was **committed** stays there as long as a diary, the reflog, mentions it, normally for at least 30 days. Without a diary, the next cleaning may delete everything that is older than two weeks. What is missing is only a sign that leads to it.

```scene
title A deleted branch
m tower 10,0.6 "Buns" "main begins here"
a tower 50,0.6 "Apple cake" "a commit"
b passport 90,0.6 "main" "a sign"
s tower 50,1.8 "Spices" "a commit"
n passport 90,1.8 "spices" "a sign"
step Two branches, two signs. Everything can be reached. | m>a "" blue ; b>a "" green ; m>s "" orange ; n>s "" green | hi b,n
step `git branch -D spices` removes the sign. The commit has no name any more. | m>a "" blue ; b>a "" green ; m>s "" gray | hi s
step You find its hash and give it a new sign: `git branch spices HASH`. That is all. | m>a "" blue ; b>a "" green ; m>s "" orange ; n>s "back" green | hi s,n
```

So every rescue has two steps: **find the hash**, and **give it a name**.

### The first place to look: the diary

You know the [reflog](/programming/git/05-undo/#the-net-under-the-net-the-reflog). Git writes down each place where `HEAD` was. Usually this is enough:

```bash
mkdir ~/cellar
cd ~/cellar
git init -q
echo "Coffee 3.70" > menu.txt
git add . && git commit -q -m "Add the menu"
git switch -q -c night
echo "Midnight cake 4.20" >> menu.txt
git commit -q -am "Sell midnight cake"
git switch -q main
git branch -D night
git reflog
```

```text
Deleted branch night (was 9c60f08).
1abd14b (HEAD -> main) HEAD@{0}: checkout: moving from night to main
9c60f08 HEAD@{1}: commit: Sell midnight cake
1abd14b (HEAD -> main) HEAD@{2}: checkout: moving from main to night
1abd14b (HEAD -> main) HEAD@{3}: commit (initial): Add the menu
```

The branch is gone, but the diary still has the line "Sell midnight cake", with the hash in front. `git branch -D` itself has shown it, too: `was ...`. Give it a name again:

```bash
git branch night HEAD@{1}
git log --oneline night
```

```text
9c60f08 (night) Sell midnight cake
1abd14b (HEAD -> main) Add the menu
```

`HEAD@{1}` is the place before the last step, in this case the end of `night`.

:::tip[First visit?]
`git reflog`, then `git branch rescue HASH`. This solves nine of ten accidents. And the most important rule: **stay calm, do nothing more, never delete the folder.**
:::

## Why this matters

A developer works for eight days and does not push. In the evening, they want to "clean up" and run `git reset --hard origin/main`. All commits are gone from the log. They are shocked, delete the folder, and clone the project again, "to have a clean state".

The `reset` had destroyed **nothing**. One line, `git reset --hard HEAD@{1}`, and everything would have been back. The deletion of the folder destroyed everything: with it went the archive, the diary, and eight days.

The accident is rarely the problem. The problem is what people do in the first five minutes after it.

## Objectives

After this page you can:

- say for each kind of loss whether there is a way back, and which one
- find commits through the reflog, and without a reflog through `git fsck`
- bring back deleted branches, commits after a reset, dropped stashes and files that were only added
- say how long Git keeps things, and stop the clock in an emergency
- repair a repository that was damaged by a power cut

## Prerequisites

- [Undoing changes](/programming/git/05-undo/), [Branches](/programming/git/07-branches/)
- [Stash](/programming/git/10-stash-and-worktrees/) and [Remote repositories](/programming/git/13-remotes/), for some of the cases

## Mental model

```mermaid
flowchart TB
  Q{"Was it ever<br/>committed?"}
  Q -->|"yes"| R["reflog, then fsck"]
  Q -->|"no"| A{"Was it ever<br/>added, or stashed?"}
  A -->|"yes"| F["fsck: a file without a name"]
  A -->|"no"| E["Not in Git.<br/>Editor history, backup"]
```

Git has seen everything that you have given to it with `add`, `commit` or `stash`. It has **never** seen what was only in your files. That is why the best insurance is so simple: commit often. You can tidy up later.

## In depth

### Which way back for which loss?

| What was lost | Way back |
| --- | --- |
| Commits after `git reset --hard` | `git reset --hard HEAD@{1}`, or `ORIG_HEAD` |
| A deleted branch | `git branch NAME HASH`, the hash is in the message or in the reflog |
| After a rebase, commits are missing | `git reset --hard BRANCH@{1}` |
| After `git rebase --abort`: steps that were already done | `git reflog`, the entry `rebase (continue)` or `rebase (pick)` before the `rebase (abort)`, then `git branch rescue HASH` |
| After `commit --amend`: the old version | `HEAD@{1}` |
| A dropped stash | `git fsck`, a commit with "WIP on" or "On" |
| A file that was added, but not committed | `git fsck --lost-found`, a *blob* |
| A file deleted in an older commit | `git log --diff-filter=D -- FILE`, then `git restore --source=HASH~1 FILE` |
| Changes that were never added | Not in Git. The history of your editor, or a backup |
| The whole folder `.git` | Another clone, the server, a backup |

A word about `--diff-filter=D`: it shows only commits in which a file was **d**eleted. The letters are the ones that you know from `--name-status`: `A` added, `M` modified, `D` deleted, `R` renamed. `HASH~1` in the second command is the commit before, in which the file still existed. In Tom's repository, it looks like this. (If you do not have the folder any more: `bash ~/learn/labs/programming/git/tom/setup.sh` makes it again.)

```bash
git -C ~/recipes-tom log --oneline --diff-filter=D --name-status
```

```text
cec7d46 (HEAD -> main) Remove bun recipe. Sorry, Mira.
D	buns.txt
```

### Two sorts of diaries

There is one for `HEAD`, and one for each branch:

```bash
git reflog show night
git reflog show main --date=iso
```

```text
9c60f08 (night) night@{0}: branch: Created from HEAD@{1}
1abd14b (HEAD -> main) main@{2026-03-02 09:06:00 +0000}: commit (initial): Add the menu
```

The diary of `HEAD` shows where **you** were, also between branches. The one of a branch shows only how **its** sign has moved. After a rebase, the second one is much clearer: the rebase is one single line in it.

With `--date=iso`, you see the time instead of the number. You can also ask for a time: `git show main@{yesterday}`, or `main@{2.hours.ago}`.

Three limits that you must know:

- It is only on **your** computer. A fresh clone begins with an empty one, and nobody gets yours by `push` or `fetch`.
- Entries end: after 90 days, and after 30 days if the commit cannot be reached any more. (The settings are `gc.reflogExpire` and `gc.reflogExpireUnreachable`. If you want half a year, set **both** to `"180 days"`. Entries in the list of stashes do not end by themselves.) Why shorter for commits without a branch? Only the diary still holds them, so they take up space. The others are there anyway.
- If you delete a branch, **its** diary is deleted, too. The one of `HEAD` stays. The same happens if `git branch -M fix main` puts another branch in the place of `main`: then look for the old `main` in `git reflog`.

### Without a diary: `git fsck`

Now to Tom. His diary does not exist any more:

```bash
cd ~/recipes-tom
git reflog
git log --oneline --all
```

```text
cec7d46 (HEAD -> main) Remove bun recipe. Sorry, Mira.
15351e9 (do-not-open) For whoever finds this
f8e3f02 Add apple cake
c4b23d1 Add the cinnamon buns of Mira's grandmother
df7a2bc Add cheesecake
```

`git reflog` prints nothing at all. In the list of all branches, there are no spices. But the archive can be searched itself. `git fsck` (*file system check*) goes through every object and asks: "Does anybody lead to you?"

```bash
git fsck
```

```text
Checking ref database: 100% (1/1), done.
Checking object directories: 100% (256/256), done.
dangling commit b730e2cd0b1fb4a9ac606fcf35a8bea03a7e077b
```

(The two lines with 100% only show the progress. 256 is the number of possible folder names in `.git/objects`. They go to the error output, so you still see them if you write `> /dev/null`.)

There it is. One commit, to which nothing leads. *Dangling* means: it hangs in the air. Tom has deleted its branch long ago, and it should have been cleared away. But cleaning runs only when somebody works in the repository, and this laptop lay switched off in the cellar. Nobody has ever come to clear the shelves. Your hand is on the mouse. You call Mira down to the cellar first.

```bash
git show b730e2c
```

```text
commit b730e2cd0b1fb4a9ac606fcf35a8bea03a7e077b
Author: Tom <tom@example.com>
Date:   Sun Nov 5 19:45:00 2023 +0000

    Add the secret spice mixture

diff --git a/spices.txt b/spices.txt
new file mode 100644
index 0000000..ff9f1b0
--- /dev/null
+++ b/spices.txt
@@ -0,0 +1,5 @@
+Spice mixture for the buns
+5 parts cinnamon
+2 parts cardamom
+1 part ground almonds
+and a little orange peel. This is the secret.
```

Mira reads it, and then she reads it again. "Orange peel", she says. "She always said it was love."

Then you both see the other line: **ground almonds**. On the recipe for the buns, there was not one word about nuts, only "see spices.txt". Mira turns pale. "That winter", she says, "a guest asked Tom if there were nuts in the buns. He looked at the recipe, and said no. An hour later, the ambulance came." So this is the "somebody became ill" from his letter. Tom had not stolen the recipe. He was afraid that it would happen again, and he did not know how to say it.

Give the commit its name back:

```bash
git branch spices b730e2c
git log --oneline --graph --all
```

```text
* cec7d46 (HEAD -> main) Remove bun recipe. Sorry, Mira.
| * 15351e9 (do-not-open) For whoever finds this
|/
* f8e3f02 Add apple cake
| * b730e2c (spices) Add the secret spice mixture
|/
* c4b23d1 Add the cinnamon buns of Mira's grandmother
* df7a2bc Add cheesecake
```

The next morning, the recipe is in the repository of the Blue Cup, with a new first line: `Contains: gluten, milk, NUTS`.

### What `fsck` finds, and what not

```bash
cd ~/cellar
echo "A very good idea" > idea.txt
git add idea.txt
git rm -q --cached idea.txt
rm idea.txt
echo "half finished" >> menu.txt
git stash -q
git stash drop
git fsck
```

```text
Dropped refs/stash@{0} (5b9d8afbf2225dc3bfc158557d3c74ae28b022ac)
Checking ref database: 100% (1/1), done.
Checking object directories: 100% (256/256), done.
dangling commit 5b9d8afbf2225dc3bfc158557d3c74ae28b022ac
dangling blob 3fcf234d1751d465d82f1d387e852ce311b01daf
```

| Line | What it is | Look at it with |
| --- | --- | --- |
| `dangling commit` | A commit without a sign. A dropped stash is also a commit | `git show HASH` |
| `dangling blob` | The **content** of a file, without its name | `git show HASH` |
| `dangling tree` | A folder list | `git show HASH` |

A blob has no name, because names stand in the folder lists. (You will see why in [Blobs, trees and commits](/programming/git/22-objects/).) If you have twenty of them, let Git write them out, and search in the files:

```bash
git fsck --lost-found > /dev/null
ls .git/lost-found/other
grep -r "good idea" .git/lost-found/other
```

```text
Checking ref database: 100% (1/1), done.
Checking object directories: 100% (256/256), done.
3fcf234d1751d465d82f1d387e852ce311b01daf
.git/lost-found/other/3fcf234d1751d465d82f1d387e852ce311b01daf:A very good idea
```

The commits are in `.git/lost-found/commit`, the contents in `other`.

A dropped stash is a commit, too. Do you have its hash? `git stash apply HASH` brings the changes back into your files.

<details>
<summary>For later: more about lost stashes and commits</summary>

**Why does `git reflog` not show a dropped stash?** It shows the diary of `HEAD`, and the list of stashes is another one. Only `fsck` finds it.

**Put it back into the list:** `git stash store -m "rescued" HASH`. (Its partner is `git stash create`: it makes a stash and prints the hash, without touching your files. Good for scripts.)

**Up to three commits for one stash.** You see them with `git fsck --unreachable`:

| Subject | What it is |
| --- | --- |
| `WIP on` or `On` | The stash itself. Take this one, the others come along |
| `index on` | What was staged |
| `untracked files on` | The new files, from `git stash -u` |

Is a new file missing in `git show --stat HASH`? Do not be afraid: `git show --stat HASH^3` lists it.

**Why does `fsck` say "nothing", although a commit is lost?** By default, the reflogs count as signs. A commit that still stands in a diary is not "dangling". With `git fsck --no-reflogs`, you see also these. And only the **end** of a lost chain is reported. That is enough: the end leads to all the others.

If there are many lost commits, sort them by date and subject:

```bash
git fsck --no-reflogs --lost-found 2>/dev/null | grep commit | cut -d' ' -f3 | git log --no-walk --stdin --date=short --format='%h %ad %s'
```

```text
5b9d8af 2026-03-02 WIP on main: 1abd14b Add the menu
```

`cut` takes the third word of each line, the hash. `git log --stdin` reads its commits from there, and `--no-walk` shows only these, not their history.

</details>

### When is it really gone?

```boxes
title The life of a commit without a sign (default settings)
row In the diary
seg up to 30 days | the reflog still leads to it | green
row Afterwards
seg until the next git gc | git fsck still finds it | orange
seg at the next git gc | everything older than 2 weeks is deleted | red
```

The two weeks do **not** begin when the diary entry ends. They count from the day on which the file of the object was written, or packed for the last time. A commit that was in the diary for 30 days is usually old enough, so there is no second waiting time.

`git gc` ("garbage collection") clears the shelves. It runs by itself from time to time, after commands such as `fetch` or `commit`. So before you begin a difficult rescue, **stop the clock** and work on a copy:

```bash norun
git config gc.auto 0
cp -a ~/project ~/project-rescue
```

`gc.auto 0` turns the automatic cleaning off in this repository. `cp -a` copies everything, with dates and permissions. When you are finished, `git config --unset gc.auto`.

### It is on the server, or was

- **Somebody has overwritten `main` with force.** Everybody who fetched before still has the old state. Three steps:

  1. `git reflog show origin/main`. The line `forced-update` is the accident. The hash in the line **below** it is the state before.
  2. Look at it: `git log --oneline -5 HASH`. Is it complete?
  3. `git push --force-with-lease origin HASH:main` puts the `main` of the server back to it. This time, force is right, because the server has the wrong state. Tell all others first, so that nobody pushes in between. If somebody has pushed good commits after the accident, bring them over with `cherry-pick`.
- **A branch is gone on the server, but you still have the note** `origin/feat`: do not run `git fetch --prune` now, it would delete the note, too. Send it back with the long name: `git push origin origin/feat:refs/heads/feat`. With the short one, `origin/feat:feat`, Git complains (`not a full refname`), because it cannot know whether you want a branch or a tag.
- **A branch was deleted on GitHub:** on the page of its pull request, there is a button *Restore branch*.
- **Your own `git push --force`** shows a line `+ a1b2c3d...e4f5a6b main -> main (forced update)`. The first hash is the old state. Scroll up in your terminal before you do anything else.

### Damaged repositories

Until now, everything was still there. Rarely, the archive itself is broken: a power cut in the middle of writing, a full disk, a synchronisation program such as Dropbox that has "helped" with `.git`.

(A *pack* is one compressed file, `.pack`, into which Git puts many objects later, with a list beside it, `.idx`. [Packs](/programming/git/24-packs-and-transfer/) explains it.)

Go from the outside to the inside:

| Broken | Message | Repair |
| --- | --- | --- |
| The index | `index file smaller than expected`, `bad signature` | Delete `.git/index`, then `git reset`. Your files are not touched |
| The file `.git/HEAD` | `not a git repository`, although `.git` is there | `echo 'ref: refs/heads/main' > .git/HEAD`, with the name of the branch on which you were |
| A branch file | `No commits yet`, `your current branch appears to be broken` | Take the last hash from `.git/logs/refs/heads/NAME` |
| An object | `object file ... is empty`, `loose object ... is corrupt` | Delete the empty file, then get it again from another clone: `git fetch --refetch` |
| The list of a pack (`.idx`) | `bad tree object HEAD`, the `.pack` is still there | `git index-pack .git/objects/pack/pack-HASH.pack` makes it again. All data is in the `.pack` |
| A pack itself | `packfile ... cannot be accessed`, `bad object` | Move the bad pack out of `.git/objects/pack`. Then `git fetch --refetch`, or copy the packs of a good clone, and `git fsck` |

You will repair three of these in the break-fix scenario: the index, a branch file and an object.

Every object has its hash as its name. So Git can always find wrong content: `git fsck` compares each content with its name. Most damage also shows at once when an object is read, but only `fsck` checks everything.

## Worked example

**Problem:** Lena calls. "I wanted to discard one file and typed `git reset --hard`. My whole morning is gone!"

1. **"Do not touch anything. Do not close the editor."** An open editor still has the content, and *Undo* works there.
2. **"Have you committed this morning?"** "Once, at ten." So the state from ten o'clock is safe in any case.
3. **"Have you added anything after that?"** "The new price list, yes." Then this content is in the archive, as a blob:

   ```bash
   cd ~/cellar
   echo "Espresso 2.40" > prices.txt
   git add prices.txt
   git reset -q --hard
   ls
   git fsck 2>/dev/null | grep blob
   ```

   ```text
   menu.txt
   dangling blob 068f57947c89772d7b1f8dd1058678dfd2f93851
   dangling blob 3fcf234d1751d465d82f1d387e852ce311b01daf
   ```

4. **Which one is it?** Search in all of them, without writing them out:

   ```bash
   for blob in $(git fsck 2>/dev/null | grep 'dangling blob' | cut -d' ' -f3); do
     git show $blob | grep -q Espresso && echo $blob
   done
   ```

   ```text
   068f57947c89772d7b1f8dd1058678dfd2f93851
   ```

5. **Write it back,** under its name:

   ```bash
   git show 068f579 > prices.txt
   cat prices.txt
   ```

   ```text
   Espresso 2.40
   ```

6. **What was never added** is not in Git. But VS Code, for example, has its own list for each file (*Timeline*, *Local History*), and JetBrains programs, too.
7. **For the next time:** to discard one file, it is `git restore FILE`. And in the lunch break, a commit "wip". It costs three seconds.

## Demo lab

The files are in [`labs/programming/git/18-recovery`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/18-recovery). The script creates `~/rescue-lab`, and loses four things in it:

```bash
bash ~/learn/labs/programming/git/18-recovery/setup.sh
cd ~/rescue-lab
```

```text
Created /home/you/rescue-lab. Four things are missing.
```

1. The branch `winter-menu` was deleted. Bring it back, with both commits.
2. On `main`, a commit with the opening hours for Christmas is missing. Put it on `main` again.
3. A stash "Loyalty points, half finished" was dropped. Bring the file `loyalty.txt` to `main`.
4. `vouchers.txt` was added, but never committed. It contained the words "Coffee for a week". Bring it to `main`, too.
5. Run `check.sh`. Expected: `5 of 5 correct`.

<details>
<summary>Solution</summary>

Look into both places first. (The two upper lines `reset: moving to HEAD` come from the stash and from the lost vouchers. The hash is the same as before, so nothing was lost there.)

```bash
git reflog
git fsck
```

```text
b82333f (HEAD -> main) HEAD@{0}: reset: moving to HEAD
b82333f (HEAD -> main) HEAD@{1}: reset: moving to HEAD
b82333f (HEAD -> main) HEAD@{2}: reset: moving to HEAD~1
2c5e984 HEAD@{3}: commit: Add the opening hours for Christmas
b82333f (HEAD -> main) HEAD@{4}: checkout: moving from winter-menu to main
c4d7d7e HEAD@{5}: commit: Sell gingerbread
676c9eb HEAD@{6}: commit: Sell hot punch
b82333f (HEAD -> main) HEAD@{7}: checkout: moving from main to winter-menu
b82333f (HEAD -> main) HEAD@{8}: commit (initial): Add the menu
Checking ref database: 100% (1/1), done.
Checking object directories: 100% (256/256), done.
dangling blob 4f4a3e83fdae246d1dc91a284c4d66cc7ab834d8
dangling commit 527df679d814eb6aa3e6850ccb6f0e96956a2a34
```

The diary has the first two, `fsck` the other two. **Your hashes are different**, so take them from your own output: `git branch winter-menu HASH`, and so on. Here, four lines look them up and keep each one under a name, so that you can also copy the block as it is:

```bash
ginger=$(git reflog | grep gingerbread | cut -d' ' -f1)
hours=$(git reflog | grep Christmas | cut -d' ' -f1)
stash=$(git fsck 2> /dev/null | grep 'dangling commit' | cut -d' ' -f3)
vouchers=$(git fsck 2> /dev/null | grep 'dangling blob' | cut -d' ' -f3)

git branch winter-menu $ginger
git cherry-pick $hours
git show --stat --format='%h %s' $stash
git stash apply -q $stash
git add loyalty.txt
git commit -q -m "Begin with loyalty points"
git show $vouchers > vouchers.txt
git add vouchers.txt
git commit -q -m "Add the texts for the vouchers"
bash ~/learn/labs/programming/git/18-recovery/check.sh
```

```text
[main 43d2b96] Add the opening hours for Christmas
 Date: Mon Mar 2 10:09:00 2026 +0000
 1 file changed, 1 insertion(+)
 create mode 100644 hours.txt
527df67 On main: Loyalty points, half finished

 loyalty.txt | 1 +
 1 file changed, 1 insertion(+)
ok     the branch winter-menu is back, with both commits
ok     main has the opening hours for Christmas
ok     main has loyalty.txt from the stash
ok     main has vouchers.txt, which was never committed
ok     everything is committed
5 of 5 correct
```

`git stash apply` also takes the hash of a stash that is no longer in the list. For the opening hours, `git reset --hard $hours` would also have been right, as long as nothing new was on `main`.

</details>

## Exercises

**Recall**

1. What happens to the commits if you delete a branch?
2. Which three limits does the reflog have?
3. What does "dangling" mean?

**Apply**

4. You have run `git reset --hard HEAD~3` by mistake. One command back.
5. A file `old.txt` was deleted in some commit. Find this commit and bring the file back.
6. Show where `main` was yesterday.

**Troubleshoot**

7. `git reflog` in a fresh clone shows only one line. Why?
8. `git fsck` reports a `dangling blob`, but you do not know the name of the file. How do you find out what it is?
9. `git status` suddenly says `No commits yet`, although the project is three years old. What do you check first?

**Design**

10. A colleague has overwritten `main` on the server with `--force`. Five people have clones. Describe the rescue.
11. Is `.git` on a network drive or in Dropbox a good idea?
12. Write a rule of three sentences for your team: "What to do if work disappears."

<details>
<summary>Solutions</summary>

1. At first nothing. They have no sign any more, stay in the reflog, and may be deleted after some weeks by `git gc`.
2. Only on your own computer, limited in time (90 and 30 days), and the one of a branch disappears together with it.
3. An object to which nothing leads: no branch, no tag, no other object, no reflog.
4. `git reset --hard HEAD@{1}` (or `ORIG_HEAD`).
5. `git log --diff-filter=D --oneline -- old.txt` shows the commit that deleted it. `git restore --source=HASH~1 old.txt`: from the commit before.
6. `git log -1 main@{yesterday}`
7. The diary is not copied. It begins with the clone.
8. `git show HASH` shows the content. The name is not stored in the blob, so it must become clear from the content, or by comparing with older versions.
9. Which branch `HEAD` names (`cat .git/HEAD`), and whether the file of this branch is empty or damaged. The history itself is probably all right. Not commit anything now.
10. Tell everybody: no pull, no push. Find the last good state, in `git reflog show origin/main` of somebody who fetched shortly before, or in the output of the push. Check it, push it back. Then take over the new commits of the colleague with `cherry-pick`. Then forbid force on `main`.
11. No. Several computers write at the same time, files come in the wrong order or twice ("conflicted copy"). Use a remote for it. A bare repository or a bundle as a file is possible.
12. For example: "Stop, and delete nothing, above all not the folder. Copy the folder, then look into `git reflog`. Ask somebody after ten minutes."

</details>

## Break-fix scenario

Time limit: 30 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/18-recovery/break.sh
```

```text
Broken. The repository is /home/you/broken-files/till, the server is /home/you/broken-files/server.git
```

**What Lena reports:** "There was a power cut at the station. Since then, the till does not know its own history. `git status` gives an error. The last commit, the cocoa, was not pushed yet!"

Work in `~/broken-files/till`. Make a copy first. At the end, `git fsck` must report nothing, and all three commits must be there. Read each message completely, and repair one thing after the other.

<details>
<summary>Hint 1</summary>

The index is only the list for the next commit. It can be made anew from the last commit, so you may delete it. Then ask again.

</details>

<details>
<summary>Hint 2</summary>

"No commits yet" does not mean that the commits are gone. Look at `.git/refs/heads/main`. How long is this file? Its diary is a normal text file, and the second word of the last line is the newest hash.

</details>

<details>
<summary>Solution</summary>

```bash
cp -a ~/broken-files ~/broken-files-copy
cd ~/broken-files/till
git status
```

```text
fatal: .git/index: index file smaller than expected
```

**First, the index.** It only has four letters instead of a list:

```bash
rm .git/index
git status | head -3
```

```text

No commits yet
```

Do you miss the line `On branch main`? Git cannot read the branch. This is the next clue.

**Second, the branch.** The history is three commits long, and Git sees none, because the file with the sign is empty:

```bash
ls -l .git/refs/heads/main
cat .git/logs/refs/heads/main | cut -c1-120
```

```text title="Example run"
-rw-r--r-- 1 you you 0 Dec 24 13:18 .git/refs/heads/main
0000000000000000000000000000000000000000 81e5963339bce87d82a2011f5990a5f6a33fefb7 Lena <lena@example.com> 1772448120 +00
81e5963339bce87d82a2011f5990a5f6a33fefb7 03c1650df9ab4763ef51d2faf5ee305253e7ea36 Lena <lena@example.com> 1772448180 +00
03c1650df9ab4763ef51d2faf5ee305253e7ea36 132a2f016b20b234559800e9a2a400f16a438cb1 Lena <lena@example.com> 1772448300 +00
```

Zero bytes. The last line of the diary has the way: from the old hash (first word) to the new one (second word). Then come the person and the time, as seconds since 1 January 1970, with the time zone (`cut` has shortened it here).

```bash
tail -1 .git/logs/refs/heads/main | cut -d' ' -f2 > .git/refs/heads/main
git reset -q
git log --oneline
```

```text
132a2f0 (HEAD -> main) Sell cocoa
03c1650 (origin/main) Sell tea
81e5963 Add the menu
```

Everything is there, also the cocoa. Not finished yet: always ask `fsck` at the end.

```bash
git fsck
```

```text
Checking ref database: 100% (1/1), done.
error: object file .git/objects/6f/610e2b3a5ba7fda4899c82dd3017d947f98ef2 is empty
error: unable to mmap .git/objects/6f/610e2b3a5ba7fda4899c82dd3017d947f98ef2: No such file or directory
error: 6f610e2b3a5ba7fda4899c82dd3017d947f98ef2: object corrupt or missing: .git/objects/6f/610e2b3a5ba7fda4899c82dd3017d947f98ef2
Checking object directories: 100% (256/256), done.
missing blob 6f610e2b3a5ba7fda4899c82dd3017d947f98ef2
```

All these lines speak of the **same** object. The first two characters of its hash are the folder, `6f`, and the rest is the name of the file. The file is empty, so Git cannot read it. *Missing* is the opposite of *dangling*: something is needed and not there.

**Third, an object.** `fsck` tells only a hash. Which file is it, and in which commit? `--find-object` searches the commits in which this content came or went, and `--raw` prints the hashes of the contents before and after:

```bash
git log --oneline --raw --find-object=6f610e2
```

```text
132a2f0 (HEAD -> main) Sell cocoa
:100644 100644 6f610e2 0bd027a M	menu.txt
03c1650 (origin/main) Sell tea
:100644 100644 6b6e882 6f610e2 M	menu.txt
```

In each line, the two short hashes are "before" and "after". So `6f610e2` came with "Sell tea" and went with "Sell cocoa". It is `menu.txt` in the second commit. And `(origin/main)` stands beside this commit, so it was pushed, and the server has the content. (If only the commit "Sell cocoa" had it, no other clone could help. Then you would write the file again from memory and commit it anew. Everything before it would still be fine.)

Git does not replace a file that exists, therefore delete it first. `find` looks in the folder for files (`-type f`) of size 0 (`-size 0`), and `-delete` deletes them. An empty object is always worthless, but look first which ones will go: the same line without `-delete`. And you have the copy from the beginning.

 `--refetch` gets everything again, also what Git believes to have:

```bash
find .git/objects -type f -size 0 -delete
git fetch -q --refetch
git fsck
git log --oneline -p | grep '^+[A-Z]'
```

```text
Checking ref database: 100% (1/1), done.
Checking object directories: 100% (256/256), done.
+Cocoa 3.90
+Tea 3.10
+Coffee 3.70
```

All three lines of the menu can be read. Push now, and then delete the copy.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Something is lost. What should you never do first?
- Look into `git reflog`
+ Delete the folder and clone again
- Copy the folder
! With the folder, the archive and the diary are gone, too.

? Type the command that shows where `HEAD` was before.
= git reflog
~ git log -g
! The diary of the last 90 days.

? You have found the hash `a1b2c3d` of a deleted branch. Type the command that gives it the name `spices` again.
= git branch spices a1b2c3d
= git switch -c spices a1b2c3d
= git checkout -b spices a1b2c3d
! Find the hash, give it a name. That is the whole rescue.

? There is no reflog. Which command finds commits without a sign?
- `git log --all`
+ `git fsck`
- `git status`
! It goes through every object in the archive.

? A file was added with `git add`, and then `reset --hard`. Is there a way back?
+ Yes, its content is in the archive as a blob
- No, only commits are stored
- Only if it was pushed
! `git fsck --lost-found`. The name is missing, the content is there.

? You changed a file, never added it, and ran `git restore`. Where can you look?
- In the reflog
- With `git fsck`
+ In the history of your editor
! Git has never seen this content.

? How long does a commit stay in the diary if nothing else leads to it?
- 24 hours
+ 30 days
- For ever
! After that, the next `git gc` may delete it. Only objects that were written less than two weeks ago are spared.

? The file `.git/index` is damaged. What do you lose if you delete it?
- The history
- Your changed files
+ Only what you had prepared with `git add`
! `git reset` makes it anew from the last commit.

? Who gets your reflog if you push?
- The server
- Everybody who clones
+ Nobody
! It is only on your computer.

? Type the name that Git gives to the state before the last `reset`, `merge` or `rebase`.
= ORIG_HEAD
~ HEAD@{1}
! `git reset --hard ORIG_HEAD` goes back there.
```

## Common mistakes

- **Trying things out in the original.** Copy the folder first. Then you can make as many mistakes as you like.
- **Running `git gc --prune=now`** "to repair it". This clears the lost property office at once.
- **Waiting.** Two weeks are quickly over. Give every important find a name immediately.
- **Relying on it.** The reflog is a net and not a floor. Work that is worth something belongs in a commit, and on a server.

## In production

- **Backups** still matter: a clone has no pull requests, no issues and no reflog of the server. How to back up a server is in [Running a Git server](/programming/git/31-server/).
- **Turn on the diary on your own server:** bare repositories have none by default. `git config core.logAllRefUpdates true` there, and a push with force can always be found.
- **Checks on receipt:** `git config --global transfer.fsckObjects true` makes Git examine everything that comes in through a fetch or push. Damaged things are then refused at the door.

## Oral questions

1. *A colleague has lost commits. How do you proceed?* Strong answer: stop, copy, was it committed; reflog, `fsck`, give it a name; push. ([Mental model](#mental-model))
2. *What is the reflog, and what are its limits?* Strong answer: diary of `HEAD` and of each branch, only local, 90 and 30 days, deleted with the branch. ([Two sorts of diaries](#two-sorts-of-diaries))
3. *How do you find something without the reflog?* Strong answer: `git fsck`, dangling commits and blobs, `--lost-found`. ([Without a diary](#without-a-diary-git-fsck))
4. *When does Git really delete something?* Strong answer: not reachable, out of the reflog, older than two weeks, then `gc`; how to stop it. ([When is it really gone?](#when-is-it-really-gone))
5. *A repository is damaged after a power cut. What do you do?* Strong answer: copy, from outside to inside: index, reference, object; get objects from another clone; `fsck` at the end. ([Damaged repositories](#damaged-repositories))

## Cheat sheet

| Task | Command |
| --- | --- |
| Where was I? | `git reflog`, for a branch: `git reflog show NAME` |
| Back to before the last step | `git reset --hard HEAD@{1}` |
| Deleted branch | `git branch NAME HASH` |
| Search without a diary | `git fsck`, all: `git fsck --no-reflogs` |
| Write everything lost into files | `git fsck --lost-found`, then `.git/lost-found/` |
| Dropped stash | `git stash apply HASH` |
| Content of a blob into a file | `git show HASH > FILE` |
| Deleted file | `git log --diff-filter=D -- FILE`, `git restore --source=HASH~1 FILE` |
| Turn automatic cleaning off | `git config gc.auto 0` |
| Broken index | `rm .git/index`, `git reset` |
| Get objects again | `git fetch --refetch` |

## Primary sources

- [Pro Git: Maintenance and data recovery](https://git-scm.com/book/en/v2/Git-Internals-Maintenance-and-Data-Recovery)
- [git-reflog](https://git-scm.com/docs/git-reflog), [git-fsck](https://git-scm.com/docs/git-fsck), [git-gc](https://git-scm.com/docs/git-gc)

```next
On Saturday, the four branches smell of cinnamon and orange. On the sign it says: "Grandmother's buns. Contains nuts." Mira has written a letter, by hand, and Lena has found Tom's address. You do not ask what is in it.
On Monday, the tax office writes. The tax on the receipts is wrong, by a few cents, for months. In the repository of the till, there are about 80 commits by three people. Nobody remembers anything. Six steps are enough to know which one it was.
/programming/git/19-investigation/ | Finding the cause
```
