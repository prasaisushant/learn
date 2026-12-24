---
title: Merging
description: How two branches become one. Fast-forward, merge commits, the common ancestor, and how to take a merge back.
sidebar:
  label: Merging
  order: 8
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
Mira tastes the third matcha. "This goes on the real menu. Today."
Lena is quick. She copies `menu.txt` from the branch `trial` over the file on `main` and commits. The matcha is there. Ten minutes later, a guest pays the old price for his tea.
Lena's own correction, from this morning, is gone. She has overwritten it herself. "But I only wanted to **add** something," she says.
```

```guess
? `main` changed line 1 of a long file, and `trial` added a line at the end. You merge. What does Git do?
- It takes the newer file
- It asks you which file to take
+ It takes both changes, without asking
! Git does not compare the two files with each other only. It also looks at the file as it was **before** the two ways divided. So it knows who has changed what. This third version is the whole trick.
```

## The basics first

### Two people correct the same letter

You write a letter, and give a copy to Mira and one to Lena. Mira corrects the first paragraph, and Lena the last one. Both come back. You lay **three** papers on the table: your original, Mira's copy, and Lena's copy.

```scene
title Three papers on the table
o letter 50,0 "Original" "before both"
m letter 8,1.1 "Mira" "paragraph 1 changed"
l letter 92,1.1 "Lena" "paragraph 3 changed"
r letter 50,2.1 "Result" "both changes"
step Paragraph 1: Mira's is different from the original, Lena's is not. So Mira has changed it. Take hers. | o>m "different" blue ; o>l "same" gray | hi m
step Paragraph 3: this time, only Lena's is different. Take hers. | o>l "different" green ; o>m "same" gray | hi l
step Paragraph 2: nobody has touched it. Keep it. The result has both corrections. | m>r "1" blue ; l>r "3" green | hi r
```

Without the original, you could not do it. You would see two different papers, and would have to ask at each place: "who is right?" Copying the file, as Lena did, means: throw away one of the papers.

This is called a **three-way merge**. The original is the commit where the two branches divided, the **merge base**.

### Do it

```bash
git config --global alias.lg "log --oneline --graph --all"
mkdir ~/merge
cd ~/merge
git init -q
printf '%s\n' "Coffee 3.50" "Tea 2.90" "Cocoa 3.90" "Cake 3.80" > menu.txt
git add menu.txt
git commit -q -m "Add the menu"
git switch -q -c trial
echo "Matcha 4.80" >> menu.txt
git commit -q -am "Add matcha"
git switch -q main
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
git commit -q -am "Raise the coffee price"
git lg
```

```text
* 3fadbde (HEAD -> main) Raise the coffee price
| * 0198928 (trial) Add matcha
|/
* c33fcac Add the menu
```

(The menu is a little longer than on the last page, on purpose. In `~/prices`, the two changes stand in neighbouring lines, and this is a case for the [next page](/programming/git/09-conflicts/).)

Two ways. Now stand on the branch that shall **receive** the changes, and merge the other one into it:

```bash
git switch main
git merge trial --no-edit
cat menu.txt
```

```text
Already on 'main'
Auto-merging menu.txt
Merge made by the 'ort' strategy.
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
Coffee 3.70
Tea 2.90
Cocoa 3.90
Cake 3.80
Matcha 4.80
```

Coffee costs 3.70 **and** the matcha is there. "Auto-merging" means: both sides have changed this file, and Git puts the changes together. `ort` is the name of the method for a normal merge. You do not have to choose it. (`--no-edit` takes the message that Git suggests. Without it, an editor opens. Save and close it.)

```bash
git lg
```

```text
*   f139a5e (HEAD -> main) Merge branch 'trial'
|\
| * 0198928 (trial) Add matcha
* | 3fadbde Raise the coffee price
|/
* c33fcac Add the menu
```

The two ways meet in a new commit, a **merge commit**. It has two parents. In the picture, `|\` is the place where the second way comes in, and the left column is the way on which you stood. (If you ever see `|/|`, two lines simply cross there.)

:::tip[First visit?]
Learn the order: go to the branch that receives, then `git merge OTHER`. And remember that "Fast-forward" is not an error, but the easy case. Taking back a merge is for later.
:::

## Why this matters

Two teams worked on the same configuration of a payment service, each in its own copy of the repository. On the evening of the release, a person "merged" them in an editor: two windows, side by side, copy and paste. 1,400 lines, until two in the morning.

One line was forgotten: the address of the second database. The service ran for eleven days. Then the first database failed, and the switch to the second one did not work, because nobody had told the service about it. The outage lasted four hours.

`git merge` would have taken this line in a fraction of a second, because only one side had changed it. It would have asked about three places, where both sides had changed the same thing. **A machine does not get tired at line 900.**

## Objectives

After this page you can:

- merge a branch, in the right direction
- explain fast-forward and merge commit, and choose between them
- explain the merge base and the three-way merge
- check before a merge what will happen, and stop it
- take back a merge, and say what happens to the branch afterwards

## Prerequisites

- [Branches](/programming/git/07-branches/): signs, `HEAD`, `main..trial`
- [Undoing changes](/programming/git/05-undo/): `reset` and `revert`

## Mental model

```mermaid
flowchart RL
  M["M merge commit"] -->|"first parent"| C["C Raise the coffee price"]
  M -->|"second parent"| D["D Add matcha"]
  C --> B["B Add the menu<br/>merge base"]
  D --> B
  main(["main"]) -.-> M
  trial(["trial"]) -.-> D
```

- **A merge is not symmetrical.** You stand on `main` and take `trial` in. Only `main` moves. `trial` does not notice anything.
- **The first parent** is the place where you stood. The second is what came in. `git log` shows both in a line of its own, `Merge: 3fadbde 0198928`, in this order.
- **Git calculates only three states:** the merge base, *ours* (the branch on which you stand) and *theirs* (the branch that comes in). The steps between them do not matter. Whether `trial` has one commit or fifty, the result is the same.

## In depth

### The easy case: fast-forward

If `main` has not moved since the branch began, there is nothing to calculate:

```bash
git switch -q -c bakery
echo "Bun 2.40" >> menu.txt
git commit -q -am "Add buns"
echo "Muffin 2.90" >> menu.txt
git commit -q -am "Add muffins"
git switch -q main
git merge bakery
git lg -5
```

```text
Updating f139a5e..2a36d85
Fast-forward
 menu.txt | 2 ++
 1 file changed, 2 insertions(+)
* 2a36d85 (HEAD -> main, bakery) Add muffins
* 75f778a Add buns
*   f139a5e Merge branch 'trial'
|\
| * 0198928 (trial) Add matcha
* | 3fadbde Raise the coffee price
|/
```

`main` was directly behind `bakery` on the same way. So Git only moves the sign forward. No new commit, no two parents:

```scene
title Fast-forward: the sign moves, nothing else
a tower 8,0.7 "M"
b tower 45,0.7 "Add buns"
c tower 85,0.7 "Add muffins"
m passport 8,1.7 "main"
k passport 85,1.7 "bakery"
step `main` still stands where `bakery` began. | m>a "" blue ; k>c "" orange | hi m
step Every commit of `bakery` comes after `main`. So `main` can simply walk forward. | m>c "" blue ; k>c "" orange | hi m,c
```

`Updating 1a2b..3c4d` shows from where to where the sign moves.

### Do you want a merge commit or not?

You can decide it:

| Option | What happens | Good for |
| --- | --- | --- |
| (none) | Fast-forward if possible, otherwise a merge commit | The normal case |
| `--no-ff` | Always a merge commit | You want to see later that these commits belonged together, and take them back as one |
| `--ff-only` | Fast-forward, or stop with an error | You never want a surprise. Good for `git pull` |
| `--squash` | All changes go into the index, as if you had made them yourself. **No** merge commit. You then type `git commit` yourself | One clean commit instead of ten small ones |

If you always want the same, make it a setting. Without `--global`, it counts only for this repository:

| Setting | Effect |
| --- | --- |
| `git config merge.ff false` | Always a merge commit |
| `git config merge.ff only` | Never one |
| `git config branch.main.mergeOptions --no-ff` | Only for the branch `main` |

What you type in a command beats the setting.

`--no-ff` in a picture:

```bash
git switch -q -c lunch
echo "Soup 5.90" >> menu.txt
git commit -q -am "Add soup"
echo "Salad 6.50" >> menu.txt
git commit -q -am "Add salad"
git switch -q main
git merge -q --no-ff --no-edit lunch
git lg -5
```

```text
*   7246071 (HEAD -> main) Merge branch 'lunch'
|\
| * 3090e13 (lunch) Add salad
| * a52308f Add soup
|/
* 2a36d85 (bakery) Add muffins
* 75f778a Add buns
```

You see at one glance: two commits, one task. With a fast-forward, they would stand in the line like all others.

`--squash` needs a warning. It leaves no connection between the branches. Git does not know afterwards that the branch was merged. `git branch -d` refuses, and if you merge the same branch again later, there are conflicts with its own changes. So the rule is: squash once, then delete the branch.

### Who is merged already?

```bash
git branch --merged main
git branch --no-merged main
git branch -d trial bakery lunch
```

```text
  bakery
  lunch
* main
  trial
Deleted branch trial (was 0198928).
Deleted branch bakery (was 2a36d85).
Deleted branch lunch (was 3090e13).
```

(The second command prints nothing: no branch is left that is not merged.) Now the signs can go. The commits stay, because `main` reaches all of them.

### Look before you jump

```bash
git switch -q -c rain HEAD~1
echo "Umbrella 9.00" >> shop.txt
git add . && git commit -q -m "Sell umbrellas"
git switch -q main
git log --oneline main..rain
git diff --stat main...rain
```

```text
1d6fc90 (rain) Sell umbrellas
 shop.txt | 1 +
 1 file changed, 1 insertion(+)
```

These are the two questions before each merge: which commits will come in, and which files do they change? If you want to try it without a commit:

```bash
git merge --no-commit --no-ff rain
git status -s
git merge --abort
git status -s
```

```text
Automatic merge went well; stopped before committing as requested
A  shop.txt
```

`--no-commit` stops before the last step. You can look, test, and then either commit or run `git merge --abort`, which brings back the state before the merge.

:::caution[Commit first]
Start a merge only with a clean `git status`. If you have changes that are not committed, `--abort` cannot always bring them back. Git itself is a little more patient: it merges anyway if your changes are in **other** files and not added yet. If they are in the way, or if they are staged and a real merge commit is needed (no fast-forward), it stops with `Your local changes to the following files would be overwritten by merge`, and does nothing.
:::

### "No conflict" does not mean "correct"

Git compares lines. It does not understand them. On one branch, somebody renames `menu.txt` to `drinks.txt`. On the other one, somebody writes a new script that reads `menu.txt`. Different files, so no conflict. And after the merge, the script finds no menu. (In programs, it is the same: one branch renames a function, the other one uses it once more under its old name.)

This is called a **semantic conflict**. No tool sees it, only a test. So: **run the tests after the merge, not only before it.**

### Take back a merge

**Nobody has it yet?** Then simply go back:

```bash
git merge -q --no-edit rain
git reset -q --hard ORIG_HEAD
git log --oneline -1
```

```text
7246071 (HEAD -> main) Merge branch 'lunch'
```

Before each merge and each reset, Git writes the present place under the name `ORIG_HEAD`. So this is the state of `main` directly before the merge. (`git reset --merge ORIG_HEAD` goes back, too, but keeps your changes in files that the merge did not touch, as long as they are **not staged**. Staged changes are thrown away.) Do it at once, because the next reset or merge overwrites the name.

Often you read `git reset --hard HEAD~1` for this. It is right only if there **is** a merge commit: then, `HEAD~1` is its first parent. After a fast-forward with two commits, it would take back only the second one.

**Others have it already?** Then you need `revert`. But a merge commit has two parents. "The opposite" compared with which one? You must say it. `-m 1` means: the first parent is the main line, take away what the second one has brought.

```bash
git merge -q --no-edit rain
git revert --no-edit -m 1 HEAD
ls
git log --oneline -3
```

```text
[main fdb2920] Revert "Merge branch 'rain'"
 Date: Mon Mar 2 09:45:00 2026 +0000
 1 file changed, 1 deletion(-)
 delete mode 100644 shop.txt
menu.txt
fdb2920 (HEAD -> main) Revert "Merge branch 'rain'"
030063e Merge branch 'rain'
1d6fc90 (rain) Sell umbrellas
```

The umbrellas are gone, the merge is still in the history.

:::danger[The trap after a reverted merge]
Next week, `rain` is repaired, and you merge it again. The old umbrellas do **not** come back!
:::

```scene
title What does Git bring at the second merge?
r1 parcel 6,1.4 "Sell umbrellas" "on rain"
m1 box 28,0 "Merge" "on main"
rv no 50,0 "Revert" "on main"
r2 parcel 62,1.4 "Repair" "new, on rain"
m2 box 88,0 "Merge again" "on main"
step The branch is merged. The umbrellas are in `main`. | r1>m1 "" blue | hi r1,m1
step The revert takes their **effect** away. But the commit stays in the history. | m1>rv "" red | hi rv
step On `rain`, somebody adds a repair. | r1>r2 "" orange | hi r2
step You merge again. Git asks: "Which commits does `main` not have yet?" Only the repair! | rv>m2 "" blue ; r2>m2 "only this" orange | hi r2,m2
step "Sell umbrellas" is in the history already, so Git does not bring it a second time. | r2>m2 "" orange | hi r1,rv
```

What you see depends on the new commits:

| You see | Why |
| --- | --- |
| `Already up to date.` | There is no new commit |
| Only the new changes, the old ones are missing | The picture above |
| `CONFLICT (modify/delete)` | The revert has deleted a file, and a new commit changes it |

**The way out:** first revert the revert (`git revert HASH_OF_THE_REVERT`), then merge.

:::note[It works in the other direction, too]
If you merge `main` **with** the revert into the branch `rain`, your work disappears from the branch, without a conflict. Revert the revert there.
:::

The break-fix scenario below is exactly this trap. It is a favourite question in interviews.

### More than two: octopus

`git merge a b c` merges several branches at once, with one commit of four parents. The Linux kernel does it. It works only without conflicts, and you will rarely need it. But now you know why commits speak of "parents" and not of "two parents".

## Worked example

**Problem:** the branch `delivery` is ready. Is it safe to merge it into `main`, today at 16:00?

```bash
mkdir ~/web
cd ~/web
git init -q
printf '%s\n' "name: shop" "port: 8080" "delivery: false" > shop.yaml
echo "Welcome to the Blue Cup" > index.html
git add . && git commit -q -m "Add the web shop"
git switch -q -c delivery
sed -i 's/delivery: false/delivery: true/' shop.yaml
git commit -q -am "Switch delivery on"
echo "We deliver to your door" >> index.html
git commit -q -am "Tell the guests about the delivery"
git switch -q main
sed -i 's/port: 8080/port: 8443/' shop.yaml
git commit -q -am "Use port 8443"
```

1. **Is my folder clean, and am I in the right place?** `git status -sb` shows the branch and all changes:

   ```bash
   git status -sb
   ```

   ```text
   ## main
   ```

2. **What will come in?**

   ```bash
   git log --oneline main..delivery
   git diff --stat main...delivery
   ```

   ```text
   d069e15 (delivery) Tell the guests about the delivery
   eb77fd9 Switch delivery on
    index.html | 1 +
    shop.yaml  | 2 +-
    2 files changed, 2 insertions(+), 1 deletion(-)
   ```

   Two commits, two files. That fits the task.
3. **What has happened on `main` meanwhile?** This is the place where a surprise can come from:

   ```bash
   git log --oneline --stat delivery..main
   ```

   ```text
   02f6c25 (HEAD -> main) Use port 8443
    shop.yaml | 2 +-
    1 file changed, 1 insertion(+), 1 deletion(-)
   ```

   `shop.yaml` was changed on both sides. Perhaps there will be a conflict.
4. **Merge, but look before the commit:**

   ```bash
   git merge --no-commit --no-ff delivery
   cat shop.yaml
   ```

   ```text
   Auto-merging shop.yaml
   CONFLICT (content): Merge conflict in shop.yaml
   Automatic merge failed; fix conflicts and then commit the result.
   name: shop
   <<<<<<< HEAD
   port: 8443
   delivery: false
   =======
   port: 8080
   delivery: true
   >>>>>>> delivery
   ```

   Lines 2 and 3 are neighbours, and both sides changed one of them. Git cannot be sure here and asks. You solve this on the [next page](/programming/git/09-conflicts/). For today, step back:

   ```bash
   git merge --abort
   git status -sb
   ```

   ```text
   ## main
   ```

5. **Decide.** Everything is as before. You know now what you are getting into: one place, two lines, five minutes of work. 16:00 is fine. If it had been 40 files, tomorrow morning would be better.

## Demo lab

The files are in [`labs/programming/git/08-merging`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/08-merging). The script creates `~/merge-lab` with three branches:

```bash
bash ~/learn/labs/programming/git/08-merging/setup.sh
cd ~/merge-lab
git lg
```

```text
Created /home/you/merge-lab
* 96ac418 (idea) Write down an idea
| * 3cf9ac7 (prices) Raise the coffee price
|/
| * f710d08 (hours) Open on Sunday
| * 214cb10 Add the opening hours
|/
* ccfea0c (HEAD -> main) Add the menu
```

1. Before each merge, write down what you expect: fast-forward or merge commit?
2. Merge `hours` into `main`.
3. Merge `prices` into `main`.
4. Look at the picture with `git lg`. Which of the two made a commit with two parents, and why?
5. `idea` shall **not** be merged.
6. Delete the branches that are merged, with `-d`, not with `-D`.
7. Run `check.sh`. Expected: `5 of 5 correct`.

<details>
<summary>Solution</summary>

```bash
git merge hours
git merge --no-edit prices
git branch -d hours prices
git lg
bash ~/learn/labs/programming/git/08-merging/check.sh
```

```text
Updating ccfea0c..f710d08
Fast-forward
 hours.txt | 2 ++
 1 file changed, 2 insertions(+)
 create mode 100644 hours.txt
Merge made by the 'ort' strategy.
 menu.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
Deleted branch hours (was f710d08).
Deleted branch prices (was 3cf9ac7).
*   f581f46 (HEAD -> main) Merge branch 'prices'
|\
| * 3cf9ac7 Raise the coffee price
* | f710d08 Open on Sunday
* | 214cb10 Add the opening hours
|/
| * 96ac418 (idea) Write down an idea
|/
* ccfea0c Add the menu
ok     main has the opening hours and the new price
ok     there is exactly one merge commit
ok     the commits of hours are in main
ok     only the branches main and idea are left
ok     idea is not merged
5 of 5 correct
```

`hours` was a fast-forward, because `main` had not moved. After it, `main` had moved, so `prices` was no longer directly in front of it, and a merge commit was needed. In the other order, `prices` would have been the fast-forward.

</details>

## Exercises

Where a repository is needed, work in `~/merge-lab` from the demo lab.

**Recall**

1. What are the three versions of a three-way merge?
2. When does Git make a fast-forward?
3. Which branch moves in `git merge x`?

**Apply**

4. Make a branch with one commit, and merge it so that a merge commit appears although a fast-forward would be possible.
5. List all branches that are not merged into `main` yet.
6. Start a merge without committing it, look at the result, and stop it.

**Troubleshoot**

7. `git merge fix` says "Already up to date." But the repair is not there. Name two possible reasons.
8. A colleague merged `main` into `feature` instead of `feature` into `main`. What does the picture look like now, and is it a catastrophe?
9. The merge had no conflict, but the program does not start. How can that be, and how do you find the reason?

**Design**

10. Your team discusses "always `--no-ff`" against "always `--squash`". Name one strength of each.
11. In which order do you merge three finished branches, if one is tiny and one is huge?
12. A release must be possible at any time. Which rule for merging into `main` do you write down?

<details>
<summary>Solutions</summary>

1. The merge base (the last common commit), ours (where I stand), theirs (what comes in).
2. If the present branch is a direct ancestor of the other one, so if it has no commits of its own since they divided.
3. Only the branch on which you stand.
4. ```bash
   git switch -q -c small
   echo "Closed on Sunday" > note.txt
   git add . && git commit -q -m "Add a note"
   git switch -q main
   git merge --no-ff --no-edit small
   git log --oneline --graph -3
   ```

   ```text
   Merge made by the 'ort' strategy.
    note.txt | 1 +
    1 file changed, 1 insertion(+)
    create mode 100644 note.txt
   *   30f7f6f (HEAD -> main) Merge branch 'small'
   |\
   | * 63e0faa (small) Add a note
   |/
   *   f581f46 Merge branch 'prices'
   |\
   ```

5. `git branch --no-merged main`.
6. `git merge --no-commit --no-ff NAME`, then `git diff --staged`, then `git merge --abort`.
7. The repair was never committed on `fix`, or on another branch. Or it was merged before and then taken back with `revert`: the commits are in the history, only their effect is gone.
8. `feature` now has a merge commit and everything from `main`. `main` is unchanged. It is no catastrophe: this is even a normal way to keep a long branch fresh. Now go to `main` and merge `feature`.
9. A semantic conflict: both sides are correct alone, and together they are not. Run the tests on the merge commit. Then look at `git log --oneline --stat HEAD^1...HEAD^2` for files that have to do with each other. `HEAD^1` and `HEAD^2` are the two parents of the merge commit, and with three dots, you see the commits of both sides.
10. `--no-ff`: you see which commits belong together, and one `revert -m 1` takes all of them back. `--squash`: `main` has one clean commit per task, also if the work on the branch was untidy.
11. The tiny one first. It is ready immediately, and the huge one then has to adapt to one small thing more. The other way round, the tiny one waits, or has to adapt to a huge change.
12. For example: "Only what has been reviewed and has passed the tests **together with the present `main`** is merged. Unfinished work stays on its branch, or is switched off by a setting."

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/08-merging/break.sh
```

```text
Broken. Your repository is /home/you/broken-merge
```

**What Mira reports:** "We had the delivery on `main`. Then Ben broke his arm, and you took the merge back, correct. Now Ben is here again, and Lena has added his name on the branch. She tried to merge it once more, Git complained about something, and she stopped. The page about the delivery is not there."

In `~/broken-merge`, `main` must have the file `delivery.txt` with all three lines at the end.

<details>
<summary>Hint</summary>

Look at the picture and find the commit that begins with "Revert". Why does Git think that it has the first two commits already?

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-merge
git log --oneline --graph --all
ls
```

```text
* b11e73c (delivery) Name the driver
| * a4f4648 (HEAD -> main) Revert "Merge branch 'delivery'"
| *   3ed9be5 Merge branch 'delivery'
| |\
| |/
|/|
* | 6543369 Free delivery from 40 on
* | b020ea0 Offer delivery
| * 1e7383d Add the opening hours
|/
* c34f108 Add the menu
hours.txt  menu.txt
```

The two old commits are in the history of `main`, and a later commit took away their effect. If you now merge, Git looks for the merge base, and this is "Free delivery from 40 on", **after** both. So on one side, the file was deleted (by the revert), and on the other side, a line was added. This does not fit together, and Git says so. This is what Lena saw:

```bash
git merge --no-edit delivery
git merge --abort
```

```text
CONFLICT (modify/delete): delivery.txt deleted in HEAD and modified in delivery.  Version delivery of delivery.txt left in tree.
Automatic merge failed; fix conflicts and then commit the result.
```

`left in tree` means: Git has left the file in your folder, in the version of `delivery`, so that you can look at it before you decide.

"modify/delete": one side has changed the file, the other side has deleted it. `git merge --abort` brings you back.

First take back the taking back, then merge the rest:

```bash
git revert --no-edit :/"^Revert"
git merge -q --no-edit delivery
cat delivery.txt
git log --oneline --graph -4
```

```text
[main 1b0ca54] Reapply "Merge branch 'delivery'"
 Date: Mon Mar 2 10:58:00 2026 +0000
 1 file changed, 2 insertions(+)
 create mode 100644 delivery.txt
Delivery from 20 on
Delivery is free from 40 on
Driver: Ben
*   3701912 (HEAD -> main) Merge branch 'delivery'
|\
| * b11e73c (delivery) Name the driver
* | 1b0ca54 Reapply "Merge branch 'delivery'"
* | a4f4648 Revert "Merge branch 'delivery'"
```

(`:/"^Revert"` is the newest commit whose message begins with "Revert". You can write the hash instead.) Git calls the revert of a revert "Reapply".

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You want to bring `fix` into `main`. Where do you have to stand?
+ On `main`
- On `fix`
- It does not matter
! The branch under your feet receives the changes.

? What is the merge base?
- The first commit of the repository
+ The last common commit of both branches
- The merge commit
! `git merge-base A B` prints it.

? `main` has no new commits since `fix` began. What does `git merge fix` do?
- A merge commit
+ A fast-forward
- Nothing
! The sign moves forward. `--no-ff` forces a merge commit.

? Type the option that stops with an error if a fast-forward is not possible.
= --ff-only
! Useful for `git pull`.

? How many parents does a normal merge commit have? Type the number.
= 2
~ two
! The first one is where you stood.

? One side has changed a line, the other side has not. What does Git take?
- It asks
- The unchanged line
+ The changed line
! It sees in the merge base that only one side has changed it.

? The merge had no conflict. What is still necessary?
- Nothing
+ Run the tests
- `git push --force`
! Git compares lines, not meaning.

? Type the command that stops a merge which has begun, and goes back to the state before.
= git merge --abort
! Start with a clean `git status`, so that it works reliably.

? What does `-m 1` mean in `git revert -m 1 COMMIT`?
- Take back one commit
+ The first parent is the main line
- Message number 1
! Without it, `revert` refuses to take back a merge commit.

? You took back a merge with `revert`. The branch gets new commits and is merged again. What comes to `main`?
- Everything from the branch
+ Only the new commits, if at all
- Nothing, ever again
! The old commits are in the history already. Revert the revert first.
```

## Common mistakes

- **Merging in the wrong direction.** Read `git status -sb` before.
- **Merging with uncommitted changes.** First commit or stash.
- **Thinking that the newer change wins.** Time does not play any role in a merge. Only the three versions count.
- **Squashing a branch and going on with it.** Then its changes come twice.
- **Being afraid of merging, and waiting.** Ten small merges are easy. One large one after six weeks is the thing to be afraid of.

## In production

- **Merge queues** (GitHub, GitLab "merge trains") solve the problem of semantic conflicts: each change is tested **together** with everything that is before it in the queue, and only then merged.
- **Merge commits as an audit trail:** `git log --first-parent main` shows only the main line. This is one line per finished task, with the number of the pull request.
- **Rolling back a feature** of ten commits is one `git revert -m 1`, if it was merged with `--no-ff`. Or a normal `git revert`, if it was squashed.
- **Terraform and Kubernetes files** (texts from which a program creates servers and networks) merge without conflicts and are wrong afterwards more often than people think: two people take the same IP address or port, in two different files. Check with `terraform plan` or `kubectl diff` after the merge.

<details>
<summary>For later: ask the merges of a repository</summary>

| Question | Command |
| --- | --- |
| Only merge commits, or none of them? | `git log --merges`, `git log --no-merges` |
| What has each merge brought? | `git log -p --first-parent` ("compared with the main line") |
| With which merge did this commit come to `main`? | `git log --oneline --merges --ancestry-path --reverse HASH..main \| head -1` |

With `git log -p` alone, a merge commit shows **no** changes: compared with which parent? `--ancestry-path` keeps only what descends from the commit. If the answer is `Merge branch 'main' into ...`, somebody had only updated the branch in between: leave out `| head -1`, and take the first merge that also stands in `git log --first-parent main`. On the website, the page of the commit has the link to its pull request.

</details>

## Oral questions

1. *What does Git do in a merge?* Strong answer: finds the base, compares both sides with it, takes what only one side has changed, asks where both have; the steps between do not matter. ([Two people correct the same letter](#two-people-correct-the-same-letter))
2. *Fast-forward or merge commit?* Strong answer: what each one is; readable history against grouping; the options. ([Do you want a merge commit or not?](#do-you-want-a-merge-commit-or-not))
3. *How do you take back a merge that is on the server?* Strong answer: `revert -m 1`, what `-m` means, and the trap at the next merge. ([Take back a merge](#take-back-a-merge))
4. *Can a merge without conflicts break the program?* Strong answer: yes, with an example; tests on the result; merge queue. (["No conflict" does not mean "correct"](#no-conflict-does-not-mean-correct))
5. *What is the price of `--squash`?* Strong answer: single steps are lost, the branch does not count as merged, going on with it makes conflicts. ([Do you want a merge commit or not?](#do-you-want-a-merge-commit-or-not))

## Cheat sheet

| Task | Command |
| --- | --- |
| Bring `x` into `main` | `git switch main`, `git merge x` |
| What will come? | `git log --oneline main..x`, `git diff --stat main...x` |
| Always a merge commit | `git merge --no-ff x` |
| Never a merge commit | `git merge --ff-only x` |
| Everything as one commit | `git merge --squash x`, then `git commit` |
| Try, look, stop | `git merge --no-commit --no-ff x`, `git merge --abort` |
| Merged, not merged | `git branch --merged`, `git branch --no-merged` |
| Take back, not shared | `git reset --hard ORIG_HEAD` |
| Take back, shared | `git revert -m 1 MERGE` |
| Only the main line | `git log --first-parent --oneline` |

## Primary sources

- [Pro Git: Basic branching and merging](https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging)
- [git-merge](https://git-scm.com/docs/git-merge)
- [How to revert a faulty merge](https://github.com/git/git/blob/master/Documentation/howto/revert-a-faulty-merge.adoc), by the developers of Git

```next
You bring two lines of work together, and nothing falls under the table. And you know the trap of the reverted merge, which many seniors do not.
But in the last example, Git stopped and wrote strange signs into your file: `<<<<<<<`, `=======`, `>>>>>>>`. Lena sees them and closes the laptop. What do they mean, and who is right if both are right?
/programming/git/09-conflicts/ | Conflicts
```
