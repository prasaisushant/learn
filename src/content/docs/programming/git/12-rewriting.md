---
title: Rewriting commits
description: Join, reorder, rename, split and drop commits with an interactive rebase, use fixup commits, and copy single commits with cherry-pick.
sidebar:
  label: Rewriting commits
  order: 12
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 90 minutes with the lab.*

```story
Mira has hired a web developer, Asha. In ten minutes, Asha will read your branch for the first time. You look at it: "Sell vouchers", "more", "debug, remove later!!", "typo".
The code is good. The story it tells is a mess. It is like inviting guests while the dishes of the whole week stand in the kitchen.
Ten minutes. That is enough, if you know one list with seven lines. Tom's old laptop has to wait. (Yesterday, Mira baked the buns from memory. They were good. They were not **the** buns.)
```

```guess
? A team delivers perfect, small, clean commits. How did they write them?
- They plan each commit before they begin
- They are simply very good
+ Untidily, like everybody. They tidied up before showing them
! Nobody works in the order in which the result should be read. An author does not publish the first draft either.
```

## The basics first

### A shopping list for the history

The **interactive rebase** is an ordinary rebase with one step more. Before Git copies your commits, it shows you the list and says: "**This is what I will do. Change it if you like.**"

```bash
mkdir ~/vouchers
cd ~/vouchers
git init -q
echo "Coffee 3.50" > menu.txt
git add . && git commit -q -m "Add the menu"
git switch -q -c vouchers
echo "Voucher 10" > vouchers.txt
git add . && git commit -q -m "Sell vouchers"
echo "Voucher 20" >> vouchers.txt
git commit -q -am "more"
echo "Valid for two years" > rules.txt
git add . && git commit -q -m "Explain the rules"
git log --oneline
```

```text
42e5bbe (HEAD -> vouchers) Explain the rules
1604668 more
f16c030 Sell vouchers
5619c9a (main) Add the menu
```

Now start it:

```bash norun
git rebase -i main
```

`-i` stands for "interactive". Your editor opens with this text:

```text title="Example run"
pick f16c030 # Sell vouchers
pick 1604668 # more
pick 42e5bbe # Explain the rules
```

Below it, there is a long help text with `#`. Read the list like a recipe, **from top to bottom, the oldest first**. This is the other way round than `git log`! `pick` means: take this commit as it is.

You change the words at the beginning. "more" should be a part of the commit above it. So write `fixup` instead of `pick`:

```text title="Example run"
pick f16c030 # Sell vouchers
fixup 1604668 # more
pick 42e5bbe # Explain the rules
```

Save and close the editor. Git works through the list:

```bash
git log --oneline
git show --stat --oneline HEAD~1
```

```text
626a65a (HEAD -> vouchers) Explain the rules
cd3c415 Sell vouchers
5619c9a (main) Add the menu
cd3c415 Sell vouchers
 vouchers.txt | 2 ++
 1 file changed, 2 insertions(+)
```

```boxes
title The list before and after
row Before: three commits
seg Sell vouchers | voucher 10 | blue
seg more | voucher 20 | red
seg Explain the rules | rules.txt | green
row After: two commits
seg Sell vouchers | voucher 10 and 20 | blue
seg Explain the rules | rules.txt | green
```

Two commits instead of three, and "Sell vouchers" has both lines. The guests may come.

:::tip[First visit?]
Learn `git rebase -i main` with the three words `pick`, `fixup` and `drop`. And `git cherry-pick HASH`. The other words are in the table when you need them.
:::

## Why this matters

A review of 900 lines, in 23 commits: "wip", "wip2", "fix", "fix fix", "really fix". The reviewer opens the first one and comments on a mistake. Six commits later, it is already repaired. After half an hour, they give up, look only at the total diff, and write "looks good".

In line 612, there was a test access without a password. It had come in with "wip2" and should have been removed with "really fix". That one repaired something else. The access was in production for four months.

The same work in four clean commits would have had a commit named "Add a test access for the local environment". It would have been the first thing that everybody saw. **Tidying up is not politeness. It is what makes a review possible.**

## Objectives

After this page you can:

- join, rename, reorder, split and drop commits with an interactive rebase
- prepare corrections with `--fixup`, and let Git sort them in
- copy single commits to another branch with `cherry-pick`
- check that only the history has changed, and not the content
- decide when rewriting is not allowed any more

## Prerequisites

- [Rebase](/programming/git/11-rebase/): the golden rule, `--continue`, `--abort`
- [Good commits](/programming/git/06-good-commits/)

## Mental model

```mermaid
flowchart LR
  L["The list:<br/>pick, fixup, drop, ..."] --> G["Git takes line by line"]
  G --> C["and makes new commits<br/>on the base"]
  C --> S["The sign of your branch<br/>moves to the last one"]
  O["The old commits"] -.->|"stay in the reflog"| R["safety net"]
```

You do not edit commits. You write a **list of instructions**, and Git builds a new series from it. The old series stays, without a sign. So everything from the page about rebase is true here, too: new hashes, the golden rule, `--abort`, and the way back through `BRANCH@{1}`.

## In depth

### All words of the list

| Word | Short | What Git does |
| --- | --- | --- |
| `pick` | `p` | Take the commit as it is |
| `reword` | `r` | Take it, but open the editor for a new message |
| `edit` | `e` | Take it, then **stop**, so that you can change or split it |
| `squash` | `s` | Join it with the one above. The editor opens with both messages |
| `fixup` | `f` | Join it with the one above, throw away its message |
| `drop` | `d` | Leave it out. Deleting the line has the same effect |
| `exec` | `x` | Run a command, for example `exec ./test.sh`. If it fails, stop |
| `break` | `b` | Stop here, between two commits, to look around |

The first six stand in front of a commit. `exec` and `break` are lines of their own, which you add between the others:

```text title="Example"
pick 1a2b3c4 Offer delivery
exec ./test.sh
pick 5d6e7f8 Write the help page
break
```

If you **change the order of the lines**, the commits change their order. If you delete all lines, Git stops and does nothing. And if you delete **one** line by accident, this commit is gone without a word. Protect yourself with `git config --global rebase.missingCommitsCheck error`. Then Git stops and names the missing commit, and leaving out needs a clear `drop`. (`git rebase --edit-todo` opens the list again.)

### Which base?

`git rebase -i X` shows everything **after** X.

- `git rebase -i main`: all commits of your branch. If `main` has moved on, they also get the new base.
- `git rebase -i HEAD~3`: the last three commits, on the same base as before.
- `git rebase -i --root`: everything, from the very first commit.

### Rename an older commit

The last one is easy, `git commit --amend`. An older one needs `reword`. In the list, you change only the **word**. The new message is asked for afterwards. Changing the text behind the hash has no effect, it is only there for you.

```text title="Example run"
reword cd3c415 # Sell vouchers
pick 626a65a # Explain the rules
```

```bash
git log --oneline
```

```text
e7ec702 (HEAD -> vouchers) Explain the rules
3fef7a5 Sell vouchers for 10 and 20
5619c9a (main) Add the menu
```

**Both** hashes are new, although you have changed only the older one. The younger one has another parent now.

### Correct an older commit: `--fixup`

While you are writing the third commit, you find a mistake in the first one. You could write "typo" and sort it later by hand. But Git can note down what it belongs to:

```bash
echo "Voucher 50" >> vouchers.txt
git add vouchers.txt
git commit --fixup HEAD~1
git log --oneline
```

```text
[vouchers 0a8254f] fixup! Sell vouchers for 10 and 20
 1 file changed, 1 insertion(+)
0a8254f (HEAD -> vouchers) fixup! Sell vouchers for 10 and 20
e7ec702 Explain the rules
3fef7a5 Sell vouchers for 10 and 20
5619c9a (main) Add the menu
```

The message begins with `fixup!` and the subject of the commit to which it belongs. Now go on working. At the end, one command sorts everything in:

```bash
git rebase -i --autosquash main
git log --oneline
git show --oneline --stat HEAD~1
```

```text
Successfully rebased and updated refs/heads/vouchers.
49813df (HEAD -> vouchers) Explain the rules
570bd79 Sell vouchers for 10 and 20
5619c9a (main) Add the menu
570bd79 Sell vouchers for 10 and 20
 vouchers.txt | 3 +++
 1 file changed, 3 insertions(+)
```

`--autosquash` writes the list for you: it puts each `fixup!` line below its target and changes the word to `fixup`. You only have to save. `git config --global rebase.autoSquash true` turns it on for always, but only for `git rebase -i`. A plain `git rebase main` leaves the `fixup!` commits as they are.

- `git commit --fixup=reword:HASH` changes only the message of an older commit. `--fixup=amend:HASH` changes both, the content and the message.
- During a review, this is ideal: push `fixup!` commits, so the reviewer sees what is new. Sort them in just before the merge.

### Split a commit

Two more commits. The first one does two things at once, a rule and a price:

```bash
echo "No money back" >> rules.txt
echo "Voucher 100" >> vouchers.txt
git commit -q -am "Add a rule and a voucher"
echo "Coffee is on the house on 1 May" > may.txt
git add . && git commit -q -m "Celebrate 1 May"
```

Only the last two commits are interesting now, so start with `git rebase -i HEAD~2`. In the list, write `edit` instead of `pick` before the first one:

```text title="Example run"
edit 28fcbe2 # Add a rule and a voucher
pick e7cb859 # Celebrate 1 May
```

Save and close. Git stops **after** this commit and says so:

```text title="Example run"
Stopped at 28fcbe2...  # Add a rule and a voucher
You can amend the commit now, with

  git commit --amend

Once you are satisfied with your changes, run

  git rebase --continue
```

You are standing on it. Open it, as you know it from [the last commit](/programming/git/06-good-commits/#divide-a-commit-afterwards), and commit in pieces:

```bash
git reset -q HEAD~1
git add rules.txt
git commit -q -m "Do not give money back"
git add vouchers.txt
git commit -q -m "Sell vouchers for 100"
git rebase --continue
git log --oneline -4
```

```text
Successfully rebased and updated refs/heads/vouchers.
63825b0 (HEAD -> vouchers) Celebrate 1 May
7937086 Sell vouchers for 100
92732c8 Do not give money back
49813df Explain the rules
```

To **change** a commit and not to split it, the stop is even simpler: change the file, `git add FILE`, `git commit --amend`, `git rebase --continue`. (You may even leave out `--amend`: `--continue` puts what is staged into this commit. If you forget `git add`, Git says `You must edit all merge conflicts`, although there is none.)

### Copy one commit: `cherry-pick`

"Pick the cherries" means: take only what you want. `git cherry-pick` takes the **change** of a commit and applies it here, as a new commit. It is the same step that a rebase does many times.

```scene
title Cherry-pick: one change, not the whole branch
m tower 8,0.6 "Menu" "the beginning"
h tower 45,0.6 "Hours" "a new page"
k tower 85,0.6 "Price" "the repair"
c tower 85,1.9 "Price'" "the copy"
r passport 45,1.9 "release-1" "in production"
step On `main`, there are two new commits: the new page and the repair. | m>h "" blue ; h>k "main" blue | hi h,k
step `release-1` began at the menu. It needs the repair, but not the new page. | m>r "" gray | hi r
step `git cherry-pick` takes only the change of the repair and makes a new commit out of it on `release-1`. | k>c "" green ; r>c "" gray | hi c
```

The classic case: a repair was made on `main`, and the old version in production needs it, too, but nothing else from `main`:

```bash
git switch -q main
git switch -q -c release-1
git switch -q main
echo "Opening hours" > hours.txt
git add . && git commit -q -m "Add an hours page"
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
git commit -q -am "Correct the coffee price"
git switch -q release-1
git cherry-pick -x main
git log -1 --format=%B
ls
```

```text
[release-1 fc44d86] Correct the coffee price
 Date: Mon Mar 2 09:42:00 2026 +0000
 1 file changed, 1 insertion(+), 1 deletion(-)
Correct the coffee price

(cherry picked from commit 7d22c50f1dd593a3d3caaf8a1e5e89655760ef91)

menu.txt
```

The price is corrected, and the hours page did not come along. (`git cherry-pick main` copies **one** commit, not the whole branch. For Git, the name of a branch means here only the commit to which the sign points, the newest one. You can also write its hash.) `-x` writes into the message where the commit comes from. Always use it for release branches. `%B` prints the complete message.

| Command | Meaning |
| --- | --- |
| `git cherry-pick A B` | Two single commits, in this order |
| `git cherry-pick A..B` | Everything after A, up to B |
| `git cherry-pick -n X` | Only change the files and the index, no commit |
| `--continue`, `--skip`, `--abort` | As in a rebase, if there is a conflict |
| `--quit` | Stop here, but keep the copies that are already made (`--abort` takes them all back) |
| `git cherry-pick -m 1 MERGE` | Copy a merge commit: everything that it has brought, as one commit |

Without `-m 1`, Git refuses a merge commit: `is a merge but no -m option was given`. You know this from [revert](/programming/git/08-merging/#take-back-a-merge): "the change" compared with which parent?

And a warning: "no conflict" does not mean "it works". The repair may use a function that only exists on `main`, because an earlier commit has added it. Then the old version is broken by your repair. Either pick this earlier commit first, or write the repair a little differently for the old version. In any case, run the tests **on the release branch**.

A copy has another hash. Git does not know that both are "the same". `git cherry` compares the changes (as a hash of the change alone, without line numbers, which `git show HASH | git patch-id --stable` prints. If the change or the lines around it are different, for example after a conflict, it does not recognise the copy) and tells you what is still missing over there:

```bash
git cherry -v release-1 main
```

```text
+ 6e87a0d11091957f17ffbeaa8b367a477615a8c9 Add an hours page
- 7d22c50f1dd593a3d3caaf8a1e5e89655760ef91 Correct the coffee price
```

First comes the branch that shall receive the commits, then the one that has them. If you mix up the two, you get a wrong answer and no error. `-v` also prints the subject. `-` means: this change is in `release-1` already, as a copy. `+` means: it is missing there.

:::caution[Cherries are not a way of life]
If you regularly copy ten commits between two long-lived branches, you will forget one some day. For the normal way, use merge. Cherry-pick is for the exception.
:::

### Prove that nothing got lost

After tidying up, the history is another one, but the **files** must be the same as before. This is one command:

```bash norun
git diff vouchers@{1} vouchers
```

No output: identical content. This works if you have used only `pick`, `reword`, `squash`, `fixup` and reordering, on the same base. If you have dropped something, exactly this must be shown, and nothing else.

If you want to be completely safe, put `exec` lines between the commits, or let Git do it: `git rebase -i --exec "./test.sh" main`. Then you know that **each** of the new commits works.

## Worked example

**Problem:** Asha arrives in ten minutes, and will also read a second branch, `delivery`. (The one from the story is your task in the demo lab.) This is `delivery`, in `git log` order. (`main..` with nothing behind the dots means `main..HEAD`.)

```bash
mkdir ~/review
cd ~/review
git init -q
printf '%s\n' "name: shop" "port: 8443" > shop.yaml
git add . && git commit -q -m "Add the shop"
git switch -q -c delivery
echo "delivery: true" >> shop.yaml && git commit -q -am "Offer delivery"
echo "fee: 3.0" >> shop.yaml && git commit -q -am "wip"
echo "test_user: admin" >> shop.yaml && git commit -q -am "test access"
echo "Fee: 3.00, free from 40 on" > delivery.md && git add . && git commit -q -m "docs"
sed -i 's/fee: 3.0$/fee: 3.00/' shop.yaml && git commit -q -am "fix"
git log --oneline main..
```

```text
d378b48 (HEAD -> delivery) fix
f12fd4b docs
cfd7109 test access
bc115da wip
9a8395a Offer delivery
```

1. **Who has it?** Only you. Good. Make a net: `git branch delivery-backup`.
2. **What is the story that Asha should read?** Two commits: "Offer delivery", with the fee, and "Document the delivery fee". The test access must not be in it at all.
3. **Write the list.** `git rebase -i main`, and change it. "fix" belongs to the fee, so it moves up:

   ```text title="Example run"
   pick 9a8395a # Offer delivery
   fixup bc115da # wip
   fixup d378b48 # fix
   drop cfd7109 # test access
   reword f12fd4b # docs
   ```

4. **A conflict!** Git stops at "fix". The line `test_user` stood directly beside the fee when you made the commit, and now it is not there yet.

   ```bash
   git status | head -9
   cat shop.yaml
   ```

   ```text
   interactive rebase in progress; onto b5e599b
   Last commands done (3 commands done):
      fixup bc115da # wip
      fixup d378b48 # fix
     (see more in file .git/rebase-merge/done)
   Next commands to do (2 remaining commands):
      drop cfd7109 # test access
      reword f12fd4b # docs
     (use "git rebase --edit-todo" to view and edit)
   name: shop
   port: 8443
   delivery: true
   <<<<<<< HEAD
   fee: 3.0
   ||||||| parent of d378b48 (fix)
   fee: 3.0
   test_user: admin
   =======
   fee: 3.00
   test_user: admin
   >>>>>>> d378b48 (fix)
   ```

   What did the commit "fix" want? Compare its two versions, the middle and the lower part: `3.0` should become `3.00`, and nothing else. `test_user` stands in both, so it is only a neighbour. So:

   ```bash
   printf '%s\n' "name: shop" "port: 8443" "delivery: true" "fee: 3.00" > shop.yaml
   git add shop.yaml
   git rebase --continue
   ```

   ```text title="Example run"
   Successfully rebased and updated refs/heads/delivery.
   ```

   Before this last line appears, your editor opens **twice**:

   1. For the commit in which "Offer delivery", "wip" and "fix" were joined. The first line that is no comment is "Offer delivery". This is right, so save and close.
   2. For the `reword`: the file begins with "docs". **Now** is the moment to replace it by "Document the delivery fee". Save and close.

5. **Prove it.** The only difference to the state before must be the test access:

   ```bash
   git log --oneline main..
   git diff delivery-backup delivery
   ```

   ```text
   7e2b935 (HEAD -> delivery) Document the delivery fee
   259a45c Offer delivery
   diff --git a/shop.yaml b/shop.yaml
   index f4e9444..212df9c 100644
   --- a/shop.yaml
   +++ b/shop.yaml
   @@ -2,4 +2,3 @@ name: shop
    port: 8443
    delivery: true
    fee: 3.00
   -test_user: admin
   ```

   Exactly one line. Delete the backup, and Asha may come in.

Conflicts can happen if you change the order, because each commit was made for its neighbours. If it gets too much: `--abort`, and do it in two rounds, first the easy joins, then the reordering.

## Demo lab

The files are in [`labs/programming/git/12-rewriting`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/12-rewriting). The script creates `~/tidy-lab`:

```bash
bash ~/learn/labs/programming/git/12-rewriting/setup.sh
cd ~/tidy-lab
git log --oneline
```

```text
Created /home/you/tidy-lab. You are on vouchers.
75df566 (HEAD -> vouchers) Correct the tea price
0d0fefe typo
84e9842 Explain the rules for vouchers
5e199a3 Limit vouchers to two years
c38166e debug, remove later!!
a10c2eb more
b4dbb75 Sell vouchers
eff7c4d (main) Add the menu
```

1. Make a safety net: the branch `vouchers-backup`.
2. "Correct the tea price" has nothing to do with vouchers. Copy this commit to `main` with `cherry-pick`.
3. On `vouchers`, `git rebase -i main`. In the end, there must be exactly these three commits, from old to new: "Sell vouchers" (with both prices), "Limit vouchers to two years" (without the typing mistake), "Explain the rules for vouchers".
4. The debug commit must disappear without a trace. What happens to the tea commit? Look at the messages of Git.
5. Compare the result with the backup.
6. Run `check.sh`. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

```bash
git branch vouchers-backup
git switch -q main
git cherry-pick vouchers
git switch -q vouchers
```

```text
[main cd87df0] Correct the tea price
 Date: Mon Mar 2 10:20:00 2026 +0000
 1 file changed, 1 insertion(+), 1 deletion(-)
```

`git rebase -i main` shows a list with six lines, without the tea. Git also prints why:

```text title="Example run"
warning: skipped previously applied commit 75df566
hint: use --reapply-cherry-picks to include skipped commits
hint: Disable this message with "git config set advice.skippedCherryPicks false"
```

It has seen that this change is in `main` already, as a copy, and leaves it out. (The hint names the option for the rare case that you want it nevertheless.) The new list:

```text title="Example run"
pick b4dbb75 # Sell vouchers
fixup a10c2eb # more
drop c38166e # debug, remove later!!
pick 5e199a3 # Limit vouchers to two years
fixup 0d0fefe # typo
pick 84e9842 # Explain the rules for vouchers
```

```bash
git log --oneline
git diff vouchers-backup vouchers
bash ~/learn/labs/programming/git/12-rewriting/check.sh
```

```text
5d19209 (HEAD -> vouchers) Explain the rules for vouchers
2f97d5e Limit vouchers to two years
bd6bf16 Sell vouchers
cd87df0 (main) Correct the tea price
eff7c4d Add the menu
diff --git a/debug.conf b/debug.conf
deleted file mode 100644
index c00a613..0000000
--- a/debug.conf
+++ /dev/null
@@ -1 +0,0 @@
-debug=true
ok     the tea price is on main
ok     main has no vouchers yet
ok     vouchers has exactly three commits with good messages
ok     vouchers.txt has the right content
ok     the typing mistake is in no commit
ok     debug.conf never existed on this branch
ok     there is a branch vouchers-backup
7 of 7 correct
```

The only difference to the backup is the debug file.

</details>

## Exercises

**Recall**

1. In which order does the list of `git rebase -i` stand?
2. What is the difference between `squash` and `fixup`?
3. What does `cherry-pick` copy, the state or the change?

**Apply**

4. Change the message of the commit three before the newest. Which commands, and which word?
5. You have found a mistake that belongs to the commit `a1b2c3d`. Save the correction so that it sorts itself in later.
6. Bring the last two commits of `main` to `release-2`, with a note where they come from.

**Troubleshoot**

7. You changed the text of a message directly in the list, but the commit still has the old message. Why?
8. After `git rebase -i`, a commit is missing. You did not write `drop`. What may have happened?
9. `git cherry-pick 4f5e6d7` says: `The previous cherry-pick is now empty`. What does it mean?

**Design**

10. The review is running, and three people have already commented on your commits. Do you tidy up now?
11. Your company supports versions 3, 4 and 5. In which direction do you bring repairs: old to new, or new to old? Give reasons for one.
12. Some teams squash everything into one commit when merging. Is tidying up before it still worth the effort?

<details>
<summary>Solutions</summary>

1. The oldest at the top, the newest at the bottom, so reversed compared with `git log`.
2. Both join with the commit above. `squash` offers both messages for editing, `fixup` throws the second one away.
3. The change, so the difference to its parent, applied to the present place.
4. `git rebase -i HEAD~4` (the fourth from the top in `git log`, `HEAD~3`, must be inside), then `reword` in its line, save, and write the new message.
5. `git add FILE`, `git commit --fixup a1b2c3d`, later `git rebase -i --autosquash main`.
6. `git switch release-2`, then `git cherry-pick -x main~2..main`.
7. The text behind the hash is only information for you. Use the word `reword`.
8. The line was deleted by accident (this means `drop`), or the change is already in the new base, so Git left it out. `git reflog` and `BRANCH@{1}` have the old state.
9. The change is already here. After applying it, there is no difference, so nothing to commit. `git cherry-pick --skip`.
10. Better not. The comments hang on the old commits. Add `fixup!` commits, so that everybody sees what is new, and sort them in after the approval, just before the merge.
11. For example from new to old: repair on `main`, then `cherry-pick -x` to 5, 4, 3. So no repair can be missing in the next version. The other way (repair in the oldest one, then merge upwards) keeps a real connection, but needs discipline, and conflicts with every step.
12. Less for `main`, but still for the review: the reviewer reads your commits one by one. And the text of the squashed commit is made from them.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/12-rewriting/break.sh
```

```text
Broken. Your repository is /home/you/broken-rewrite
```

**What Lena reports:** "I wanted to tidy up the plan for the party. There was a list, and I deleted a line in it that I did not understand. Now there will be no music at the party!"

Work in `~/broken-rewrite`. Bring the commit about the music back, **between** the balloons and the cake, as it was. All four commits must be there.

<details>
<summary>Solution</summary>

```bash
cd ~/broken-rewrite
git log --oneline
git reflog show party
```

```text
9fd3867 (HEAD -> party) Plan: Invite the neighbours
f840474 Plan: Cake for 40 people
3c670f2 Plan: Balloons
67fe74e (main) Add the menu
9fd3867 (HEAD -> party) party@{0}: rebase (finish): refs/heads/party onto 67fe74e35a3c377657b1eaaf8607f150848e6136
b981301 party@{1}: commit: Plan: Invite the neighbours
98be7a9 party@{2}: commit: Plan: Cake for 40 people
485551d party@{3}: commit: Plan: Music from 18 on
3c670f2 party@{4}: commit: Plan: Balloons
67fe74e (main) party@{5}: branch: Created from HEAD
```

Nothing else has been done since, so the simplest way is the best one: set the branch back to where it was before the rebase.

```bash
git reset -q --hard party@{1}
git log --oneline
cat party.txt
```

```text
b981301 (HEAD -> party) Plan: Invite the neighbours
98be7a9 Plan: Cake for 40 people
485551d Plan: Music from 18 on
3c670f2 Plan: Balloons
67fe74e (main) Add the menu
Balloons
Music from 18 on
Cake for 40 people
Invite the neighbours
```

If Lena had already made new commits after it, you would take the lost one with `git cherry-pick HASH`, and then move it to its place with `git rebase -i`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? In the list of an interactive rebase, where is the oldest commit?
+ At the top
- At the bottom
! Git works from top to bottom.

? Type the word that joins a commit with the one above and throws away its message.
~ fixup
~ f
! `squash` keeps both messages for editing.

? What happens if you delete a line from the list?
- Git asks what you mean
+ The commit is left out
- The commit is joined with the next one
! The same as `drop`.

? Type the command that shows the list for the last four commits.
= git rebase -i HEAD~4
= git rebase --interactive HEAD~4
! Everything after `HEAD~4`.

? You only change the message of the third newest commit. How many hashes change?
- One
+ Three
- All in the repository
! This one, and the two after it.

? What does `git commit --fixup a1b2c3d` do?
- It changes the commit `a1b2c3d` immediately
+ It makes a new commit that is marked as a correction for `a1b2c3d`
- It deletes `a1b2c3d`
! `--autosquash` sorts it in later.

? A repair from `main` is needed on `release-1`, and nothing else. What do you use?
- `git merge main`
+ `git cherry-pick -x HASH`
- `git rebase main`
! `-x` notes where it comes from.

? How do you prove that tidying up has not changed the content?
+ `git diff` between the old and the new state is empty
- `git log` shows fewer commits
- Git would have reported it
! For example `git diff BRANCH@{1} BRANCH`.

? Which word stops after a commit, so that you can split it?
- `break`
+ `edit`
- `reword`
! Then `git reset HEAD~1`, commit in pieces, `git rebase --continue`.

? Colleagues have already started new work from your commits. What do you do with the untidy history?
- Tidy up quickly
- Tidy up and use `--force`
+ Leave it as it is
! The golden rule. Next time, tidy up before you share.
```

## Common mistakes

- **Reading the list like `git log`.** The order is reversed. `fixup` in the first line cannot work: there is nothing above it.
- **Doing everything in one round.** Join first, then reorder. After each round, look at it.
- **Forgetting that `cherry-pick` makes copies.** The same change with two hashes confuses people and can lead to conflicts later.
- **Making it perfect.** Three understandable commits are enough. Nobody frames them and hangs them on the wall.

## In production

- **Backports:** projects such as Kubernetes and PostgreSQL bring repairs to old versions with cherry-pick. Bots do it if somebody writes a comment, and open a pull request for each version.
- **Hotfix rule:** a repair made directly on the release branch must also go to `main`, on the same day. `git cherry -v main release-1` shows what is missing there.
- **`git absorb`** is an additional tool that finds out by itself to which commit each correction belongs, and makes the `fixup!` commits.
- **Changing the history of everybody**, for example because a password is in it, is another matter. It needs `git filter-repo` and an announcement: [Secrets in the history](/programming/git/21-secrets/).

## Oral questions

1. *How do you prepare a branch for a review?* Strong answer: check who has it, backup, `rebase -i`, one purpose per commit, prove it with `diff`, test. ([A shopping list for the history](#a-shopping-list-for-the-history))
2. *What is `--fixup` with `--autosquash`?* Strong answer: marked corrections that sort themselves in; its use during a review. ([Correct an older commit](#correct-an-older-commit---fixup))
3. *When do you use `cherry-pick`, and what is its disadvantage?* Strong answer: single changes for other branches; copies with new hashes, easily forgotten; `-x`, `git cherry`. ([Copy one commit](#copy-one-commit-cherry-pick))
4. *How do you split a commit that is five commits old?* Strong answer: `rebase -i`, `edit`, `reset HEAD~1`, several commits, `--continue`. ([Split a commit](#split-a-commit))
5. *When do you not rewrite any more?* Strong answer: others build on it, a running review, tested and documented hashes.

## Cheat sheet

| Task | Command |
| --- | --- |
| Tidy up my branch | `git rebase -i main` |
| Only the last N commits | `git rebase -i HEAD~N` |
| Join, rename, split, leave out | `fixup`, `reword`, `edit`, `drop` |
| Correction for an older commit | `git commit --fixup HASH` |
| Sort all of them in | `git rebase -i --autosquash main` |
| Test each commit | `git rebase -i --exec "TEST" main` |
| Copy one commit here | `git cherry-pick -x HASH` |
| What is not over there yet? | `git cherry -v THERE HERE` |
| Is the content the same? | `git diff BRANCH@{1} BRANCH` |
| Back to before | `git reset --hard BRANCH@{1}` |

## Primary sources

- [Pro Git: Rewriting history](https://git-scm.com/book/en/v2/Git-Tools-Rewriting-History)
- [git-rebase: interactive mode](https://git-scm.com/docs/git-rebase#_interactive_mode)
- [git-cherry-pick](https://git-scm.com/docs/git-cherry-pick), [git-cherry](https://git-scm.com/docs/git-cherry)

```next
Your history reads like a good recipe, although the kitchen looked terrible. Stage 2 is done.
But Asha sits at another table, with another computer. Everything that you have built so far is on **your** disk. She asks: "Can you send it to me?" You already have your hand on the mouse, to put the folder into an e-mail. Stop.
/programming/git/13-remotes/ | Remote repositories
```
