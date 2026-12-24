---
title: Rebase
description: Moving commits to a new base, step by step, conflicts on the way, and the one rule that keeps a team out of trouble.
sidebar:
  label: Rebase
  order: 11
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 90 minutes with the lab.*

```story
Lena opens the picture of the history. Eleven branches, nine merge commits, lines that cross each other like the cables behind the bar.
"Which change came first?" asks Mira. Nobody can say it.
"There is a command that makes one straight line," says Lena. "But they say it is dangerous." You nod. A kitchen knife is dangerous, too. You must only know which end to hold.
```

```guess
? What does `git rebase main` do with your three commits?
- It moves them behind `main`
+ It makes three **new** commits behind `main`, and leaves the old ones behind
- It joins them into one
! Commits never change, so they cannot be moved. Git copies them. The copies have new hashes. This one sentence explains everything that is good and everything that is dangerous about rebase.
```

## The basics first

### Begin later than you did

You started your breakfast branch on Monday. On Tuesday, somebody raised the price of the tea on `main`. Today is Friday.

`merge` tells the truth about it: "two ways, and they met on Friday." `rebase` tells another story: "**as if you had started today**, from the newest `main`." Your work is the same. Only the beginning is another one.

```scene
title Rebase: copy the commits to a new beginning
a tower 5,0.6 "A" "Monday"
b tower 38,0.6 "B" "tea price"
x tower 30,1.7 "X" "breakfast"
y tower 58,1.7 "Y" "eggs"
p tower 68,0.6 "X'" "copy"
q tower 97,0.6 "Y'" "copy"
step You began at A and made X and Y. Meanwhile, B came to `main`. | a>b "main" blue ; a>x "" orange ; x>y "breakfast" orange | hi x,y
step Git takes the **change** of X and applies it to B. The result is a new commit X'. | b>p "" green | hi p
step The same with Y, on top of X'. | p>q "" green | hi q
step The sign `breakfast` moves to Y'. X and Y have no sign any more. One straight line is left. | a>b "" blue ; b>p "" green ; p>q "breakfast" green | hi q
```

The word says it: your branch gets a new **base**.

### Do it

```bash
git config --global alias.lg "log --oneline --graph --all"
mkdir ~/line
cd ~/line
git init -q
printf '%s\n' "Coffee 3.50" "Tea 2.90" > menu.txt
git add . && git commit -q -m "Add the menu"
git switch -q -c breakfast
echo "Breakfast from 7 to 11" > breakfast.txt
git add . && git commit -q -m "Offer breakfast"
echo "Egg 1.80" >> breakfast.txt
git commit -q -am "Add eggs"
git switch -q main
sed -i 's/Tea 2.90/Tea 3.10/' menu.txt
git commit -q -am "Raise the tea price"
git lg
```

```text
* 3db17a4 (HEAD -> main) Raise the tea price
| * b9fc5ff (breakfast) Add eggs
| * 3bc8ba2 Offer breakfast
|/
* 6dec5ea Add the menu
```

Stand on **your** branch, and say what the new base is:

```bash
git switch -q breakfast
git rebase main
git lg
```

```text
Successfully rebased and updated refs/heads/breakfast.
* e198a58 (HEAD -> breakfast) Add eggs
* 303cdaa Offer breakfast
* 3db17a4 (main) Raise the tea price
* 6dec5ea Add the menu
```

One line. Compare the hashes of "Offer breakfast" and "Add eggs" with the picture above: they are different ones. And look into the menu. The tea already has the new price, although you never touched it, because your branch now begins after it.

Now `main` is directly behind your branch. So bringing it home is a fast-forward:

```bash
git switch -q main
git merge breakfast
git log --oneline
```

```text
Updating 3db17a4..e198a58
Fast-forward
 breakfast.txt | 2 ++
 1 file changed, 2 insertions(+)
 create mode 100644 breakfast.txt
e198a58 (HEAD -> main, breakfast) Add eggs
303cdaa Offer breakfast
3db17a4 Raise the tea price
6dec5ea Add the menu
```

:::tip[First visit?]
Learn the order: go to **your** branch, `git rebase main`, then `git switch main` and `git merge`. And learn the golden rule by heart. Leave `--onto` for later.
:::

### The golden rule

**Never rebase commits that somebody else already has.**

You copy your commits, and your sign moves to the copies. But your colleague still has the originals. When you both bring your work together, each commit is there twice, once in the old form and once in the new one.

```scene
title Every commit twice
o tower 8,0.6 "X" "your commit"
y laptop 45,0 "You" "rebase"
c laptop 45,1.6 "Lena" "has X"
n tower 88,0 "X'" "the copy"
m tower 88,1.6 "main" "X and X'"
step You have pushed X, and Lena has fetched it. Both of you have the same commit. | o>y "" blue ; o>c "" blue | hi o,y,c
step You rebase. Now you have the copy, X'. Lena still has X, and does not know anything about it. | y>n "copies" orange | hi n
step The server refuses a normal push, so you push with `--force`. Then Lena pulls, with a merge. For Git, X and X' are two different commits, so it joins both. The same change is there twice. | n>m "" orange ; c>m "X" red | hi m
```

```cards
yes | Allowed | Your own branch, on your own computer, before you push it
yes | Allowed, if everybody knows | A branch on the server that surely only you use
no | Never | `main`, release branches, everything on which others build
```

## Why this matters

A developer wanted to "tidy up" and ran `git rebase` on `main`, the common branch. 61 commits got new hashes. The push was refused, so they used `--force`. In the next hour, five colleagues ran `git pull`. Git saw two different histories and merged them, because that is its job. Now all 61 commits were there twice. Some conflicts were solved wrongly in the hurry. Three of the five pushed.

The history was repaired over the weekend, by hand, from the laptop of somebody who had been on holiday and had the last clean state.

Rebase was not to blame. Used on one's own branch, it makes reviews easier and `bisect` more reliable, and many of the best projects use it every day. The difference is **one question before the command: who has these commits?**

## Objectives

After this page you can:

- explain why a rebase makes new commits
- bring your branch onto the newest `main`, also with conflicts
- say when to merge and when to rebase, with reasons
- stop a rebase, skip a step, and undo a finished rebase
- move a branch with `--onto` that began in the wrong place

## Prerequisites

- [Branches](/programming/git/07-branches/), [Merging](/programming/git/08-merging/), [Conflicts](/programming/git/09-conflicts/)

## Mental model

```mermaid
flowchart LR
  subgraph m["merge: it tells what happened"]
    direction RL
    M["merge commit"] --> B1["B"] --> A1["A"]
    M --> Y1["Y"] --> X1["X"] --> A1
  end
  subgraph r["rebase: it tells it in order"]
    direction RL
    Y2["Y'"] --> X2["X'"] --> B2["B"] --> A2["A"]
  end
```

For Git, a commit is a photo, but a rebase needs the **change**. So it calculates the difference between X and its parent, and applies this difference to another place. It is as if somebody read your work aloud, and you did it again, step by step, on a new sheet of paper. If a step does not fit on the new paper, it stops and asks.

The final files are the same after a merge and after a rebase, if you solve the conflicts in the same way. Only the **story** in the history is different.

## In depth

### What Git does, step by step

`git rebase main` on the branch `breakfast`:

1. Find all commits that `breakfast` has and `main` does not: `git log main..breakfast`.
2. Put `HEAD` onto `main`, detached.
3. Take the oldest of these commits, apply its change, commit. Author and author date stay. The committer date is new.
4. The same with the next one, up to the last.
5. Put the sign `breakfast` on the result, and `HEAD` back on `breakfast`.

If the same change is already in `main`, Git leaves the commit out and says so.

:::caution[Merge commits in your branch disappear]
Only the single commits are copied. What was changed only **in** the merge commit, such as the solution of a conflict, is not. You must solve the conflict again, and an extra change is lost **without a message**. `--rebase-merges` keeps the structure, if you need it, but there, too, you solve the conflicts again.
:::

### Conflicts on the way

A merge asks all questions at once. A rebase asks **per commit**. Let us make one:

```bash
git switch -q -c offer
sed -i 's/Coffee 3.50/Coffee 3.50 (with egg: 3.00)/' menu.txt
git commit -q -am "Make coffee cheaper with an egg"
echo "Bread 1.20" >> breakfast.txt
git commit -q -am "Add bread"
git switch -q main
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
git commit -q -am "Raise the coffee price"
git switch -q offer
git config --global merge.conflictStyle zdiff3
git rebase main
```

```text
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
error: could not apply 6ac1a26... Make coffee cheaper with an egg
hint: Resolve all conflicts manually, mark them as resolved with
hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
hint: You can instead skip this commit: run "git rebase --skip".
hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
hint: Disable this message with "git config set advice.mergeConflict false"
Could not apply 6ac1a26... # Make coffee cheaper with an egg
```

Git stops at the first commit and tells you the three ways to go on. Where are we?

```bash
git status
```

```text
interactive rebase in progress; onto bdcab4e
Last command done (1 command done):
   pick 6ac1a26 # Make coffee cheaper with an egg
Next command to do (1 remaining command):
   pick cce19c4 # Add bread
  (use "git rebase --edit-todo" to view and edit)
You are currently rebasing branch 'offer' on 'bdcab4e'.
  (fix conflicts and then run "git rebase --continue")
  (use "git rebase --skip" to skip this patch)
  (use "git rebase --abort" to check out the original branch)

Unmerged paths:
  (use "git restore --staged <file>..." to unstage)
  (use "git add <file>..." to mark resolution)
	both modified:   menu.txt

no changes added to commit (use "git add" and/or "git commit -a")
```

"1 command done, 1 remaining": this is your progress. (Git uses the same machine for every rebase and calls it "interactive", although you have not asked for that. `pick` means "take this commit". You can ignore `--edit-todo` until the [next page](/programming/git/12-rewriting/).) Look at the question:

```bash
cat menu.txt
```

```text
<<<<<<< HEAD
Coffee 3.70
||||||| parent of 6ac1a26 (Make coffee cheaper with an egg)
Coffee 3.50
=======
Coffee 3.50 (with egg: 3.00)
>>>>>>> 6ac1a26 (Make coffee cheaper with an egg)
Tea 3.10
```

The middle part has a new name, `parent of 6ac1a26`: the file **before** your commit. Git applies only this one change now, so this is its base.

:::caution[Ours and theirs are reversed]
In a rebase, Git stands on the **new base** and takes your commits in, one by one. So `HEAD` and "ours" is the side of `main`, and "theirs" is **your own** commit. In a merge, it is the other way round. If you type `git checkout --ours` out of habit here, you throw away your own work.
:::

Solve it as you know it: open the file in the editor, so that it looks like the first two lines of the output below. But the last step is another command. After `git rebase --continue`, **your editor opens** with the old message of this commit. Usually it is still right: save and close. (In vi: type `:wq` and Enter.) Then Git goes on.

```bash
printf '%s\n' "Coffee 3.70 (with egg: 3.00)" "Tea 3.10" > menu.txt
cat menu.txt
git add menu.txt
git rebase --continue
git log --oneline -4
```

```text
Coffee 3.70 (with egg: 3.00)
Tea 3.10
[detached HEAD 270bc44] Make coffee cheaper with an egg
 1 file changed, 1 insertion(+), 1 deletion(-)
Successfully rebased and updated refs/heads/offer.
75fa835 (HEAD -> offer) Add bread
270bc44 Make coffee cheaper with an egg
bdcab4e (main) Raise the coffee price
e198a58 (breakfast) Add eggs
```

**Not** `git commit`, but `git rebase --continue`. When you have closed the editor, Git makes the commit and goes on with the next one. (`GIT_EDITOR=true git rebase --continue` keeps the message without asking. `true` is a command that does nothing, so this "editor" closes at once.)

If your solution looks exactly like the new base (so you took everything from `main`), nothing is left of your commit. Then `--continue` drops it. This is correct, but do not be surprised that one commit is missing afterwards.

| Command | Meaning |
| --- | --- |
| `git rebase --continue` | Solved, go on |
| `git rebase --skip` | Leave out this commit **completely**. Its change is lost. Only right if `main` has the same change already |
| `git rebase --quit` | Rarely wanted: ends the rebase, but does **not** go back. You stand on a detached `HEAD` in the middle. `git switch -f BRANCH` brings you back (`-f`: throw away the half-solved files) |
| `git rebase --abort` | Back to the state before the rebase, as if nothing had happened |
| `git rebase --show-current-patch` | Which commit is this about? |

If you must solve nearly the same conflict at every commit, stop. Either join your commits into one first ([Rewriting commits](/programming/git/12-rewriting/)), or do a merge.

### Undo a finished rebase

You are done and notice: that was wrong. The old commits have no sign, but they still exist. `ORIG_HEAD` points to the place before the rebase, and so does the reflog of the branch:

```bash
git reflog show offer -3
git log --oneline -3 offer@{1}
```

```text
75fa835 (HEAD -> offer) offer@{0}: rebase (finish): refs/heads/offer onto bdcab4e49544548070cf9da19c2763869847d0f5
cce19c4 offer@{1}: commit: Add bread
6ac1a26 offer@{2}: commit: Make coffee cheaper with an egg
cce19c4 Add bread
6ac1a26 Make coffee cheaper with an egg
e198a58 (breakfast) Add eggs
```

`offer@{1}` is the branch before its last move. `git reset --hard offer@{1}` would bring everything back. If you are not sure, make a sign **before** a difficult rebase: `git branch offer-backup`. It costs 41 bytes and gives you calm.

### Compare old and new: `git range-diff`

What has the rebase changed? `git range-diff` compares two series of commits, old and new, pair by pair. The old series began at `main~1`, because `main` had one commit less when you started `offer`. The new one begins at `main`:

```bash
git range-diff main~1..offer@{1} main..offer
```

```text
1:  6ac1a26 < -:  ------- Make coffee cheaper with an egg
-:  ------- > 1:  270bc44 Make coffee cheaper with an egg
2:  cce19c4 = 2:  75fa835 Add bread
```

Left are the old commits with their numbers, right the new ones. The sign in the middle compares them:

| Sign | Meaning |
| --- | --- |
| `=` | The same change. Only the place is another one |
| `!` | A pair, but the change is a little different. The difference is shown below it |
| `<` | Only in the old series |
| `>` | Only in the new series |

"Add bread" is unchanged. The coffee commit has changed so much, because we solved a conflict in it, that Git does not even see it as a pair. So look at this one again. Everything with `=` needs no second look. This is the best way to check a rebase.

### Merge or rebase?

| | Merge | Rebase |
| --- | --- | --- |
| History | True: who worked in parallel, when it met | Readable: one line, in order |
| Old commits | Stay as they are | Get replaced by copies |
| Conflicts | Once, all together | For each commit |
| Shared branches | Safe | Not allowed |
| `bisect`, `log`, `revert` | More work with many crossing lines | Easy |
| Was each commit tested? | Yes, as you made it | The copies are new. Nobody has run them |

A mixture that works well in many teams:

1. Your own branch: `git rebase main`, to keep it fresh and straight.
2. Bringing it to `main`: with a merge (with or without a merge commit) or as one squashed commit.
3. `main` itself: never rewritten.

The last row of the table is often forgotten. `git rebase --exec "./test.sh" main` runs a command after **each** copied commit and stops if it fails.

### After a push: force, but with care

You have pushed your branch, and only you use it. After the rebase, the server refuses the next push, because it still has the originals. Here, and only here, force is right, in its careful form:

```bash norun
git push --force-with-lease
```

`--force` overwrites, whatever is there. `--force-with-lease` overwrites **only if the server still has what you saw last**. If a colleague has pushed something meanwhile, it stops. The page about [remote repositories](/programming/git/13-remotes/) shows both.

### Start from another place: `--onto`

You began `fix` on the branch `experiment` instead of on `main`. Now the repair shall go to `main`, but without the experiment:

```bash
git switch -q main
git switch -q -c experiment
echo "Robot waiter?" > robot.txt
git add . && git commit -q -m "Think about a robot"
git switch -q -c fix
echo "Closed on 1 May" > hours.txt
git add . && git commit -q -m "Add the holiday"
git log --oneline --graph -4
```

```text
* 5e28a27 (HEAD -> fix) Add the holiday
* 49d0122 (experiment) Think about a robot
* bdcab4e (main) Raise the coffee price
* e198a58 (breakfast) Add eggs
```

`git rebase main` would do nothing here, because `experiment` already contains `main`, and the robot would come along. You must say three things: the new base, from where on, and which branch:

```bash
git rebase --onto main experiment fix
git log --oneline --graph -4
```

```text
Successfully rebased and updated refs/heads/fix.
* 740f9f6 (HEAD -> fix) Add the holiday
* bdcab4e (main) Raise the coffee price
* e198a58 (breakfast) Add eggs
* 303cdaa Offer breakfast
```

Read it as a sentence: "put onto `main` everything that comes **after** `experiment`, up to `fix`."

```boxes
title git rebase --onto NEWBASE FROM BRANCH
row The parts
seg main | the new place | green
seg experiment | the border: this and everything before it is left out | red
seg fix | the branch that is moved | blue
```

## Worked example

**Problem:** your branch `offer` is ready for the review. Meanwhile, another commit has come to `main`. The team wants a straight history. First, the news on `main`:

```bash
git switch -q main
echo "Water 2.00" >> menu.txt
git commit -q -am "Sell water"
git switch -q offer
```

1. **Who has the branch?** Only you. A rebase is allowed.
2. **Make a sign**, so that you can go back:

   ```bash
   git branch offer-backup
   ```

3. **What will be copied, and where to?**

   ```bash
   git log --oneline main..offer
   git log --oneline offer..main
   ```

   ```text
   75fa835 (HEAD -> offer, offer-backup) Add bread
   270bc44 Make coffee cheaper with an egg
   8cf60fe (main) Sell water
   ```

4. **Go**, and let a check run after each commit. Here, it is a tiny one: is there exactly one coffee on the menu?

   ```bash
   git rebase --exec 'test "$(grep -c ^Coffee menu.txt)" -eq 1' main
   ```

   ```text
   Executing: test "$(grep -c ^Coffee menu.txt)" -eq 1
   Executing: test "$(grep -c ^Coffee menu.txt)" -eq 1
   Successfully rebased and updated refs/heads/offer.
   ```

   `grep -c` counts the lines that begin with `Coffee`, and the test succeeds if the number is 1. The single quotes outside hand the whole text to Git unchanged. Each `Executing` line is one run after one copied commit. If one fails, the rebase stops there.
5. **Compare old and new:**

   ```bash
   git range-diff main offer-backup offer
   ```

   ```text
   1:  270bc44 ! 1:  d5e1c28 Make coffee cheaper with an egg
       @@ menu.txt
        -Coffee 3.70
        +Coffee 3.70 (with egg: 3.00)
         Tea 3.10
       + Water 2.00
   2:  75fa835 = 2:  45b8554 Add bread
   ```

   (`git range-diff BASE OLD NEW` is the short form of `BASE..OLD BASE..NEW`.) "Add bread" has a `=`: nothing has changed. The first pair has a `!`, so look at it: the change itself is the same, but it has a new neighbour now, the water from `main`. That is what we expected. Now the backup may go: `git branch -D offer-backup`.

   <details>
   <summary>How to read the lines below the !</summary>

   `@@ menu.txt` only names the file. After that, each line has two columns of signs in front:

   ```boxes
   title Two columns: what has changed between OLD and NEW, and the normal sign of the diff
   row Price line
   seg (space) | same in both series | gray
   seg + | the commit adds this line | green
   seg Coffee 3.70 (with egg: 3.00) | | gray
   row Water line
   seg + | only in the new series | orange
   seg (space) | a context line, not changed by the commit | gray
   seg Water 2.00 | | gray
   ```

   </details>

## Demo lab

The files are in [`labs/programming/git/11-rebase`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/11-rebase). The script creates `~/rebase-lab`:

```bash
bash ~/learn/labs/programming/git/11-rebase/setup.sh
cd ~/rebase-lab
git lg
```

```text
Created /home/you/rebase-lab. You are on breakfast.
* 8acac4e (main) Add the opening hours
* 93abfb3 Raise the tea price
| * 31a19aa (HEAD -> breakfast) Add eggs to the breakfast
| * 8675923 Give free tea with breakfast
| * 8397091 Offer breakfast
|/
* d96042e Add the menu
```

1. Draw on paper how the picture will look after the rebase. Which commits will have new hashes?
2. Make a branch `backup` as a safety net.
3. Rebase `breakfast` onto `main`. There will be **one** conflict. Think of the reversed sides. Mira wants both: the new price, and the free tea with breakfast. So the line is `Tea 3.10 (free with breakfast)`.
4. Bring `breakfast` to `main` with a fast-forward.
5. Compare with your drawing. Then delete `backup`. (`-d` refuses. Why? Use `-D`.)
6. Run `check.sh`. Expected: `5 of 5 correct`.

<details>
<summary>Solution</summary>

The three commits of `breakfast` get new hashes. `main` keeps its own.

```bash
git branch backup
git rebase main
```

```text
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
error: could not apply 8675923... Give free tea with breakfast
hint: Resolve all conflicts manually, mark them as resolved with
hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
hint: You can instead skip this commit: run "git rebase --skip".
hint: To abort and get back to the state before "git rebase", run "git rebase --abort".
hint: Disable this message with "git config set advice.mergeConflict false"
Could not apply 8675923... # Give free tea with breakfast
```

```bash
printf '%s\n' "Coffee 3.50" "Tea 3.10 (free with breakfast)" "Cocoa 3.90" "Cake 3.80" > menu.txt
git add menu.txt
git rebase --continue      # the editor opens: save and close it
git switch -q main
git merge -q --ff-only breakfast
git branch -D backup
git lg
bash ~/learn/labs/programming/git/11-rebase/check.sh
```

```text
[detached HEAD f7fb69d] Give free tea with breakfast
 1 file changed, 1 insertion(+), 1 deletion(-)
Successfully rebased and updated refs/heads/breakfast.
Deleted branch backup (was 31a19aa).
* 5135701 (HEAD -> main, breakfast) Add eggs to the breakfast
* f7fb69d Give free tea with breakfast
* f7fce21 Offer breakfast
* 8acac4e Add the opening hours
* 93abfb3 Raise the tea price
* d96042e Add the menu
ok     no rebase is running, and nothing is left
ok     main is one straight line with six commits
ok     main and breakfast point to the same commit
ok     the tea has both changes
ok     the three breakfast commits are at the top, in the old order
5 of 5 correct
```

`-d` refuses, because the original commits are in no other branch. Their **changes** are, but Git compares hashes here.

</details>

## Exercises

**Recall**

1. Why do the commits have other hashes after a rebase?
2. State the golden rule, and the reason in one sentence.
3. What is "ours" during a rebase?

**Apply**

4. You are in the middle of a rebase and do not know what to do any more. What do you type?
5. Bring the branch `docs` onto the newest `main`, and run `./test.sh` after each commit.
6. The branch `b` was started from `a`. Move only the commits of `b` to `main`.

**Troubleshoot**

7. After a rebase, `git status` says: "Your branch and 'origin/x' have diverged, and have 3 and 5 different commits each". (`origin/x` is what your computer last saw of the branch `x` on the server, and "diverged" means: both have commits that the other does not have.) Is something broken?
8. A colleague did the rebase, and now one of their commits is missing completely. What did they probably type?
9. During a rebase, somebody types `git commit --amend` after solving a conflict, and then `--continue`. Two commits have become one. Why?

**Design**

10. Your team has 4 people with little experience in Git. Do you choose merge or rebase for bringing branches home? Give reasons.
11. An open-source project demands "please rebase your pull request". Why do they want it?
12. When would you **not** rebase a branch, although only you have it?

<details>
<summary>Solutions</summary>

1. They have another parent and another committer date, and both are part of the hash. They are new commits.
2. Never rebase commits that others have. They would still have the originals, and both versions would come together again.
3. The side of the new base, so usually `main`. Your own commit is "theirs".
4. `git rebase --abort`. Everything is as before.
5. `git switch docs`, `git rebase --exec ./test.sh main`.
6. `git rebase --onto main a b`.
7. No. The server has the originals, and you have the copies. If only you use the branch: `git push --force-with-lease`. **Not** `git pull`: this would bring the originals back.
8. `git rebase --skip` instead of `--continue`. The commit is still in the reflog: `git reflog show BRANCH`, then `git cherry-pick HASH`, or repeat the rebase.
9. At a conflict, the new commit does not exist yet. `--amend` therefore changes the commit **before** it, and puts the solution into it. Only `git add` and `--continue` are needed.
10. For example squash merges by a button on the server: `main` gets straight, and nobody must rebase locally. Or normal merges. Rebase as a voluntary tool for one's own branch.
11. The maintainers do not want to solve your conflicts, they want to read a clean series of commits, and a straight history helps with `bisect`.
12. If it is long and each commit has a conflict; if the commits have been tested exactly in this form and you must be able to prove it; if hashes are already written down somewhere, for example in tickets or deployments.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/11-rebase/break.sh
```

```text
Broken. Your repository is /home/you/broken-rebase
```

**What Lena reports:** "I had three commits on the branch `card`. Then I did a rebase onto `main`. There was a question, and I took `--skip`, because it sounded friendly. Now only two are there. The one with 'from 2 cups' is missing."

Work in `~/broken-rebase`. At the end, `card` has all three commits on top of `main`, and the coffee line is `Coffee 3.70 (card: from 2 cups)`.

<details>
<summary>Hint</summary>

Bring the branch back to the state before the rebase, and do it again. Where was `card` before?

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-rebase
git log --oneline
git reflog show card
```

```text
bd17724 (HEAD -> card) Take no fee for cards
891f330 Accept cards
6aa08f7 (main) Raise the coffee price
e6246fe Add the menu
bd17724 (HEAD -> card) card@{0}: rebase (finish): refs/heads/card onto 6aa08f7992bd419b6502e9931a8dc65015ee8161
89a8c37 card@{1}: commit: Take no fee for cards
b3eab21 card@{2}: commit: Accept cards from two cups on
d50fd34 card@{3}: commit: Accept cards
e6246fe card@{4}: branch: Created from HEAD
```

`card@{1}` is the place before the rebase:

```bash
git reset -q --hard card@{1}
git log --oneline
git rebase main > /dev/null 2>&1
printf '%s\n' "Coffee 3.70 (card: from 2 cups)" "Tea 2.90" > menu.txt
git add menu.txt
git rebase --continue      # the editor opens: save and close it
git log --oneline
head -1 menu.txt
```

```text
89a8c37 (HEAD -> card) Take no fee for cards
b3eab21 Accept cards from two cups on
d50fd34 Accept cards
e6246fe Add the menu
[detached HEAD 218308c] Accept cards from two cups on
 1 file changed, 1 insertion(+), 1 deletion(-)
Successfully rebased and updated refs/heads/card.
9199beb (HEAD -> card) Take no fee for cards
218308c Accept cards from two cups on
69df8af Accept cards
6aa08f7 (main) Raise the coffee price
e6246fe Add the menu
Coffee 3.70 (card: from 2 cups)
```

`--skip` does not mean "skip the question". It means "skip this commit".

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does a rebase do with your commits?
- It changes their parent
+ It makes copies with new hashes on the new base
- It deletes them
! Commits never change.

? You want to bring `fix` onto the newest `main`. Where do you stand for `git rebase main`?
+ On `fix`
- On `main`
! The branch under your feet is moved.

? What must you never rebase?
- Branches with more than ten commits
- Branches without a merge
+ Commits that others already have
! They keep the originals, and everything comes together twice.

? Type the command that goes on after a solved conflict in a rebase.
= git rebase --continue
! Before it, `git add`. No `git commit`.

? What does `git rebase --skip` do?
- It skips the conflict and keeps both versions
+ It leaves out the whole commit
- It stops the rebase
! Its change is missing afterwards.

? In a rebase conflict, which side is under `<<<<<<< HEAD`?
- Your own commit
+ The new base
! Reversed, compared with a merge of `main`.

? Type the command that ends a running rebase and brings back the state before.
= git rebase --abort
! It works at any time during the rebase.

? Your own branch was already pushed, and you did a rebase. Which push fits?
- `git push --force`
+ `git push --force-with-lease`
- `git pull`, then `git push`
! It stops if somebody else has pushed meanwhile.

? How do you find the state of the branch `x` before the rebase?
+ `x@{1}` in the reflog
- `x~1`
- `x^2`
! `x~1` is only the parent of the newest commit.

? What does `git rebase --onto main a b` move?
- The commits of `a`
+ The commits that `b` has after `a`
- Everything from `main`
! `a` is the border and is left out.
```

## Common mistakes

- **`git pull` after your own rebase.** It merges the originals back in. You wanted `--force-with-lease`.
- **`git commit` instead of `--continue`.** It works, but then you still have to type `--continue`. `--amend` at this place damages the commit before.
- **Not testing after the rebase.** The commits are new, and the combination has never run.
- **Rebasing for beauty, five minutes before a deadline.**
- **Religious wars.** Both are tools. Agree on one way per repository and write it down.

## In production

- **`git pull --rebase`** puts your commits, which are not pushed yet, on top of the news from the server. It avoids merge commits that say only "I was not quick enough". See [Remote repositories](/programming/git/13-remotes/).
- **GitHub's button "Rebase and merge"** makes copies on `main`. Your local branch still has the originals, so delete it afterwards.
- **Signatures** are lost when others rebase your commits: the copies are not signed by you. See [Signed commits](/programming/git/28-signing/).
- **Stacks of small pull requests** (the second one builds on the first) are held together with rebase. `git rebase --update-refs` moves all signs in between, too. It does not move a branch that is open in another worktree. `rebase.updateRefs true` turns it on for always, but then it also moves a branch that you made as a safety copy. Take a tag for that.

## Oral questions

1. *What is the difference between merge and rebase?* Strong answer: joins two histories with a new commit, against copies of the commits on a new base; same files, different story; consequences for shared branches. ([Merge or rebase?](#merge-or-rebase))
2. *Why is it dangerous to rebase a shared branch?* Strong answer: new hashes, others have the originals, both come together, force push loses work. ([The golden rule](#the-golden-rule))
3. *How do you undo a rebase?* Strong answer: `--abort` while it runs; afterwards `ORIG_HEAD` or the reflog of the branch; a backup branch before. ([Undo a finished rebase](#undo-a-finished-rebase))
4. *`--force` or `--force-with-lease`?* Strong answer: compares the server with what you saw last; only for your own branch. ([After a push](#after-a-push-force-but-with-care))
5. *Your branch has twenty commits, and each one has a conflict. What do you do?* Strong answer: abort; squash first or merge; find out why the branch got so old.

## Cheat sheet

| Task | Command |
| --- | --- |
| My branch onto the newest `main` | `git switch BRANCH`, `git rebase main` |
| Go on, leave out, stop | `--continue`, `--skip`, `--abort` |
| Safety net | `git branch BACKUP` before it |
| Back after it | `git reset --hard BRANCH@{1}` |
| Test each commit | `git rebase --exec "COMMAND" main` |
| Compare old and new | `git range-diff main OLD NEW` |
| Take only a part along | `git rebase --onto NEWBASE FROM BRANCH` |
| Put local changes aside meanwhile | `git rebase --autostash main` |
| Push it again, only your own branch | `git push --force-with-lease` |

## Primary sources

- [Pro Git: Rebasing](https://git-scm.com/book/en/v2/Git-Branching-Rebasing)
- [git-rebase](https://git-scm.com/docs/git-rebase), also the chapter "Recovering from upstream rebase"
- [git-range-diff](https://git-scm.com/docs/git-range-diff)

```next
You hold the knife at the right end: your own branch gets straight, and `main` stays untouched.
Now look at your own commits: "Sell vouchers", "more", "debug, remove later!!", "typo". In ten minutes, Mira's new web developer will read them. Can you clean up **before** anybody sees it?
/programming/git/12-rewriting/ | Rewriting commits
```
