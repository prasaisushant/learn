---
title: Interview tasks
description: Practical Git tasks as in an interview, each with a setup, a way to check the result, and a full solution.
sidebar:
  label: Interview tasks
  order: 96
---

*Tested with Git 2.53.0 on Ubuntu 26.04. The setup, the solution and the check of every task were run.*

In many interviews, you get a terminal and a sentence such as "The push does not work. Please have a look." People then watch **how** you work. These tasks are made in the same way. Each has five parts: the goal, a setup that prepares or breaks something, your task, a way to check the result, and a closed solution.

```cards
folder | Only in ~/tasks | All tasks work in one directory. When you have finished, delete it
clock | Set a clock | 10 minutes for a basic task, 20 for an intermediate one, 30 for an advanced one
eye | Look before you repair | Do not read the setup of a repair task too closely. It tells you the fault
person | Speak aloud | Say what you expect before each command. This is what the other person wants to hear
```

Prepare your computer once. The tasks use the identity that you have already set in Git:

```bash
mkdir -p ~/tasks
git config --global user.name || git config --global user.name "You"
git config --global user.email || git config --global user.email "you@example.com"
git config --global init.defaultBranch main
```

| Task | Level | Topic |
| --- | --- | --- |
| [1. Two commits from one mess](#1-two-commits-from-one-mess) | Basic | Index |
| [2. On the wrong branch](#2-on-the-wrong-branch) | Basic | Branches, reset |
| [3. Solve a conflict properly](#3-solve-a-conflict-properly) | Basic | Merge |
| [4. The push is refused](#4-the-push-is-refused) | Basic | Remotes |
| [5. Bring back a deleted branch](#5-bring-back-a-deleted-branch) | Intermediate | Recovery |
| [6. Tidy up before the review](#6-tidy-up-before-the-review) | Intermediate | Interactive rebase |
| [7. Find the commit that broke it](#7-find-the-commit-that-broke-it) | Intermediate | bisect |
| [8. A hotfix for an old version](#8-a-hotfix-for-an-old-version) | Intermediate | Tags, cherry-pick |
| [9. Take back a merge, and bring it in again](#9-take-back-a-merge-and-bring-it-in-again) | Intermediate | revert |
| [10. The password in the history](#10-the-password-in-the-history) | Advanced | Rewriting |
| [11. A rule that nobody can skip](#11-a-rule-that-nobody-can-skip) | Advanced | Server hooks |
| [12. Main was overwritten](#12-main-was-overwritten) | Advanced | Recovery in a team |
| [13. Two repositories become one](#13-two-repositories-become-one) | Advanced | Migration |
| [14. What must be built?](#14-what-must-be-built) | Advanced | Pipelines |

## 1. Two commits from one mess

**Basic** · Index

**Goal.** You can divide changes into meaningful commits, also within one file.

**Setup.**

```bash
mkdir ~/tasks/1 && cd ~/tasks/1 && git init -q
printf 'Coffee 3.50\nTea 3.10\nCocoa 3.90\nWater 2.00\nJuice 3.30\nMilk 1.80\nLemonade 3.40\nBread 1.50\nCake 4.20\nSoup 6.90\n' > menu.txt
git add . && git commit -q -m "Add the menu"
sed -i 's/Coffee 3.50/Coffee 3.70/; s/Soup 6.90/Soup of the day 6.90/' menu.txt
echo "test 123" > scratch.txt
```

**Your task.** Make two commits: "Raise the coffee price" with only the coffee, and "Rename the soup" with only the soup. The file `scratch.txt` must not get into any commit, and must not appear in `git status` any more, without changing `.gitignore` for the others.

**How to check.**

```bash norun
git log --oneline --stat
git status -s
```

There are three commits, each of the new ones changes one line, and the status is empty.

<details>
<summary>Show the solution</summary>

`git add -p` asks for each piece. Answer `y` for the coffee and `n` for the soup:

```bash norun
git add -p menu.txt
```

```bash
git diff --staged --unified=0 | tail -2
git commit -q -m "Raise the coffee price"
git commit -q -am "Rename the soup"
echo "scratch.txt" >> .git/info/exclude
git log --oneline
git status -s
```

```text
-Coffee 3.50
+Coffee 3.70
8260cac (HEAD -> main) Rename the soup
ba69dca Raise the coffee price
0107d9d Add the menu
```

**What they want to see:** you look at `git diff --staged` before you commit. `.git/info/exclude` works like `.gitignore`, but only for you. (`-am` does not take new files along, so `scratch.txt` was safe.)

</details>

## 2. On the wrong branch

**Basic** · Branches, reset

**Goal.** You understand that branches are only names.

**Setup.**

```bash
mkdir ~/tasks/2 && cd ~/tasks/2 && git init -q
echo "Coffee 3.50" > menu.txt && git add . && git commit -q -m "Add the menu"
git switch -q -c feature
git switch -q main
echo "Tea 3.10" >> menu.txt && git commit -q -am "Sell tea"
echo "Cocoa 3.90" >> menu.txt && git commit -q -am "Sell cocoa"
echo "Water 2.00" >> menu.txt
```

**Your task.** The two last commits belong on `feature`, not on `main`. The change that is not committed yet must not get lost, and belongs on `feature`, too, still uncommitted.

**How to check.** `git log --oneline main` shows one commit, `git log --oneline feature` three, and `git diff` on `feature` shows the water.

<details>
<summary>Show the solution</summary>

`feature` is an ancestor of `main`, so its name can simply be moved. And `git switch` takes uncommitted changes along if both commits have the same files:

```bash
git branch -f feature main
git switch feature
git branch -f main HEAD~2
git log --oneline --graph --all
git diff | tail -1
```

```text
M	menu.txt
Switched to branch 'feature'
* 92b5a3b (HEAD -> feature) Sell cocoa
* 8c65299 Sell tea
* 55cafa2 (main) Add the menu
+Water 2.00
```

**What they want to see:** no `reset --hard` with uncommitted changes in the folder. With it, the water would be gone. First look with `git status`, then move.

</details>

## 3. Solve a conflict properly

**Basic** · Merge

**Goal.** You keep both intentions, and not simply one side.

**Setup.**

```bash
mkdir ~/tasks/3 && cd ~/tasks/3 && git init -q
printf '#!/usr/bin/env bash\necho "Total: $1 EUR"\n' > till.sh
git add . && git commit -q -m "Add the till"
git switch -q -c tax
printf '#!/usr/bin/env bash\necho "Total: $1 EUR, tax included"\n' > till.sh
git commit -q -am "Mention the tax"
git switch -q main
printf '#!/usr/bin/env bash\necho "Total: ${1:-0} EUR"\n' > till.sh
git commit -q -am "Show 0 without a price"
```

**Your task.** Merge `tax` into `main`. Both improvements must work afterwards.

**How to check.** `bash till.sh` prints `Total: 0 EUR, tax included`, `bash till.sh 5` prints the same with 5, and `git grep '<<<'` finds nothing.

<details>
<summary>Show the solution</summary>

```bash
git -c merge.conflictStyle=zdiff3 merge tax
cat till.sh
```

```text
Auto-merging till.sh
CONFLICT (content): Merge conflict in till.sh
Automatic merge failed; fix conflicts and then commit the result.
#!/usr/bin/env bash
<<<<<<< HEAD
echo "Total: ${1:-0} EUR"
||||||| 5604b29
echo "Total: $1 EUR"
=======
echo "Total: $1 EUR, tax included"
>>>>>>> tax
```

The part between `|||||||` and `=======` is the common ancestor. It shows what each side wanted: ours the `:-0`, theirs the `tax included`. So take both:

```bash
printf '#!/usr/bin/env bash\necho "Total: ${1:-0} EUR, tax included"\n' > till.sh
bash till.sh
bash till.sh 5
git add till.sh
git commit -q -m "Merge the tax note"
git log --oneline --graph
```

```text
Total: 0 EUR, tax included
Total: 5 EUR, tax included
*   dc84048 (HEAD -> main) Merge the tax note
|\
| * bb62fc4 (tax) Mention the tax
* | b49873f Show 0 without a price
|/
* 5604b29 Add the till
```

**What they want to see:** you run the result before you commit it.

</details>

## 4. The push is refused

**Basic** · Remotes

**Goal.** You join your work with that of the others, without a force push.

**Setup.**

```bash
mkdir ~/tasks/4 && cd ~/tasks/4
git init -q --bare server.git
git clone -q server.git ben 2> /dev/null && cd ben
echo "Coffee 3.50" > menu.txt && git add . && git commit -q -m "Add the menu" && git push -q
cd .. && git clone -q server.git you
cd ben && echo "Opens at 8" > hours.txt && git add . && git commit -q -m "Add the hours" && git push -q
cd ../you && echo "Tea 3.10" >> menu.txt && git commit -q -am "Sell tea"
```

**Your task.** You are in `~/tasks/4/you`. Bring your commit to the server. The history should be a straight line, and Ben's commit must stay.

**How to check.** `git -C ../server.git log --oneline main` shows three commits without a merge, and `git status -sb` says neither ahead nor behind.

<details>
<summary>Show the solution</summary>

```bash
git push 2>&1 | grep '\[rejected'
git fetch -q
git log --oneline --graph --all
git rebase -q origin/main
git push -q
git -C ../server.git log --oneline main
git status -sb
```

```text
 ! [rejected]        main -> main (fetch first)
* e2b6d0c (HEAD -> main) Sell tea
| * 9e34a29 (origin/main, origin/HEAD) Add the hours
|/
* fb05f46 Add the menu
56fa548 (HEAD -> main) Sell tea
9e34a29 Add the hours
fb05f46 Add the menu
## main...origin/main
```

**What they want to see:** you look at what the others have done before you join it. `git pull --rebase` would be the short way.

</details>

## 5. Bring back a deleted branch

**Intermediate** · Recovery

**Goal.** You know that commits live longer than their names.

**Setup.**

```bash
mkdir ~/tasks/5 && cd ~/tasks/5 && git init -q
echo "Coffee" > menu.txt && git add . && git commit -q -m "Add the menu"
git switch -q -c buns
echo "Flour, sugar, cinnamon" > buns.txt && git add . && git commit -q -m "Write down the buns"
echo "Bake 20 minutes at 180 degrees" >> buns.txt && git commit -q -am "Add the time"
git switch -q main
git branch -q -D buns
echo "Oven: 200 euros" > note.txt && git add note.txt && git rm -q -f --cached note.txt && rm note.txt
```

**Your task.** (a) Bring back the branch `buns` with both commits. (b) A file `note.txt` was once added with `git add`, but never committed, and then deleted. Bring back its content, too.

**How to check.** `git show buns:buns.txt` prints two lines, and `note.txt` contains the price of the oven.

<details>
<summary>Show the solution</summary>

```bash
git reflog
hash=$(git reflog --format='%h %gs' | grep 'Add the time' | cut -d' ' -f1)
git branch buns $hash
git show buns:buns.txt
```

```text
f34a3b7 (HEAD -> main) HEAD@{0}: checkout: moving from buns to main
cdacdde HEAD@{1}: commit: Add the time
301d4ab HEAD@{2}: commit: Write down the buns
f34a3b7 (HEAD -> main) HEAD@{3}: checkout: moving from main to buns
f34a3b7 (HEAD -> main) HEAD@{4}: commit (initial): Add the menu
Flour, sugar, cinnamon
Bake 20 minutes at 180 degrees
```

The note has no commit, so it is not in the diary. But `git add` wrote a blob:

```bash
git fsck --lost-found 2> /dev/null
cat .git/lost-found/other/*
cat .git/lost-found/other/* > note.txt
```

```text
dangling blob b30bc86bf0fe330435b4dd99c4146a4344920e4b
Oven: 200 euros
```

**What they want to see:** you know the difference: committed (reflog), only added (`fsck`), never added (gone for Git).

</details>

## 6. Tidy up before the review

**Intermediate** · Interactive rebase

**Goal.** You make a clean history from a real one, without changing the result.

**Setup.**

```bash
mkdir ~/tasks/6 && cd ~/tasks/6 && git init -q
echo "Coffee 3.50" > menu.txt && git add . && git commit -q -m "Add the menu"
git switch -q -c offer
echo "Offer: cake 3.00" > offer.txt && git add . && git commit -q -m "Add an offer"
echo "Tea 3.10" >> menu.txt && git commit -q -am "Sell tea"
echo "Only on Mondays" >> offer.txt && git commit -q -am "oops, forgot the day"
echo "DEBUG" > debug.log && git add . && git commit -q -m "debug"
echo "Only this month" >> offer.txt && git commit -q -am "fix again"
```

**Your task.** The branch `offer` should have exactly two commits: "Add an offer" with the complete offer, and "Sell tea". `debug.log` must not occur in any commit of the branch.

**How to check.** `git log --oneline main..offer` shows two lines, `git log --oneline main..offer -- debug.log` none, and `offer.txt` has three lines.

<details>
<summary>Show the solution</summary>

First set a safety mark. Then `git rebase -i main`, and change the list like this:

```bash norun
git branch before-tidying
git rebase -i main
```

```text title="The list in the editor"
pick ... Add an offer
fixup ... oops, forgot the day
fixup ... fix again
pick ... Sell tea
drop ... debug
```

```bash
git log --oneline --stat main..offer
git diff before-tidying offer --stat
git branch -q -D before-tidying
```

```text
23c373f (HEAD -> offer) Sell tea
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
a725e40 Add an offer
 offer.txt | 3 +++
 1 file changed, 3 insertions(+)
 debug.log | 1 -
 1 file changed, 1 deletion(-)
```

**What they want to see:** the comparison with the state before. The only difference is the file that should go away.

</details>

## 7. Find the commit that broke it

**Intermediate** · bisect

**Goal.** You let the computer search.

**Setup.** 60 commits, and in one of them the price calculation broke:

```bash
mkdir ~/tasks/7 && cd ~/tasks/7 && git init -q
echo 'echo $(( $1 * 2 ))' > double.sh
git add . && git commit -q -m "Change 0" && git tag good
for i in $(seq 60); do
  [ $i = 37 ] && echo 'echo $(( $1 * $1 ))' > double.sh
  echo "$i" >> log.txt; git add . && git commit -q -m "Change $i"
done
```

**Your task.** `bash double.sh 5` should print 10. At the tag `good`, it did. Find the first bad commit **without** testing by hand. Say how many steps it took.

**How to check.** `git show` of the commit that you found contains a change in `double.sh`.

<details>
<summary>Show the solution</summary>

```bash
bash double.sh 5
git bisect start HEAD good > /dev/null
git bisect run sh -c '[ "$(bash double.sh 5)" = 10 ]' > /tmp/out.txt
grep -c '^running' /tmp/out.txt
grep 'first bad' /tmp/out.txt
git show --format=%s refs/bisect/bad -- double.sh | tail -2
git bisect reset 2> /dev/null
```

```text
25
6
0edce8340aa10e9a9f908e7d1c48b68d90a18917 is the first bad commit
bisect found first bad commit
-echo $(( $1 * 2 ))
+echo $(( $1 * $1 ))
```

**What they want to see:** a test that ends with 0 or not 0, and `bisect reset` at the end. A trap: `bash double.sh 2` gives 4 in both versions. A good test must show the difference.

</details>

## 8. A hotfix for an old version

**Intermediate** · Tags, cherry-pick

**Goal.** You correct a version that is in use, without delivering unfinished things.

**Setup.**

```bash
mkdir ~/tasks/8 && cd ~/tasks/8 && git init -q
printf 'Total\ntax=7\n\n\n\nfooter\n' > bill.txt && git add . && git commit -q -m "Add the bill"
git tag -a v1.0.0 -m "Version 1.0.0"
printf 'Total\ntax=7\n\n\n\nfooter 2.0\n' > bill.txt && git commit -q -am "Start the new design"
sed -i 's/tax=7/tax=19/' bill.txt && git commit -q -am "Correct the tax"
echo "unfinished" > new.txt && git add . && git commit -q -m "Begin with something new"
```

**Your task.** Customers use `v1.0.0`, and the tax is wrong there. Publish `v1.0.1`, which contains **only** the correction of the tax, with a note where it comes from.

**How to check.** `git diff --stat v1.0.0 v1.0.1` shows one changed line, and `git show v1.0.1:bill.txt` still has the old footer.

<details>
<summary>Show the solution</summary>

```bash
fix=$(git log --format=%h --grep='Correct the tax')
git switch -q -c release/1.0 v1.0.0
git cherry-pick -x $fix > /dev/null
git tag -a v1.0.1 -m "Version 1.0.1: correct tax"
git log -1 --format=%B
git diff --stat v1.0.0 v1.0.1
git show v1.0.1:bill.txt | tail -1
```

```text
Correct the tax

(cherry picked from commit 500e6588b7eefaab9b1d9992fb21bb55a7fa76c3)

 bill.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
footer
```

**What they want to see:** the branch starts at the tag and not at `main`. `-x` writes down the origin. And say that you would test `v1.0.1` before you publish it.

</details>

## 9. Take back a merge, and bring it in again

**Intermediate** · revert

**Goal.** You know the trap that follows a reverted merge.

**Setup.**

```bash
mkdir ~/tasks/9 && cd ~/tasks/9 && git init -q
echo "Coffee" > menu.txt && git add . && git commit -q -m "Add the menu"
git switch -q -c order
echo "order page" > order.txt && git add . && git commit -q -m "Add the order page"
echo "with a bug" >> order.txt && git commit -q -am "Finish the order page"
git switch -q main
git merge -q --no-ff -m "Merge order" order
```

**Your task.** Suppose all of this has been pushed. (a) Take the merge back on `main`. (b) On `order`, correct the bug: the second line should be `without a bug`. (c) Bring the **complete** order page back into `main`. No history may be rewritten.

**How to check.** On `main`, `order.txt` has both lines, `order page` and `without a bug`.

<details>
<summary>Show the solution</summary>

```bash
git revert --no-edit -m 1 HEAD | head -1
git switch -q order
sed -i 's/with a bug/without a bug/' order.txt
git commit -q -am "Correct the order page"
git switch -q main
git merge --no-edit order 2>&1 | head -2
git merge --abort
```

```text
[main 66ea086] Revert "Merge order"
CONFLICT (modify/delete): order.txt deleted in HEAD and modified in order.  Version order of order.txt left in tree.
Automatic merge failed; fix conflicts and then commit the result.
```

A simple second merge does not work: for Git, the first two commits of `order` are already in `main`, and the deletion by the revert is a newer change. So first take back the taking back:

```bash
git revert --no-edit HEAD | head -1
git merge -q --no-edit order
cat order.txt
git log --oneline --graph
```

```text
[main beceb6f] Reapply "Merge order"
order page
without a bug
*   fdd51fe (HEAD -> main) Merge branch 'order'
|\
| * 36beae8 (order) Correct the order page
* | beceb6f Reapply "Merge order"
* | 66ea086 Revert "Merge order"
* | a333e20 Merge order
|\|
| * 5f2e536 Finish the order page
| * 62502fe Add the order page
|/
* 3d95974 Add the menu
```

**What they want to see:** you can explain **why**. `-m 1` says that the first parent, `main`, is the side that should remain.

</details>

## 10. The password in the history

**Advanced** · Rewriting

**Goal.** You know the right order, and that the technical part is the smaller one.

**Setup.** You need `git-filter-repo` (`sudo apt install git-filter-repo`).

```bash
mkdir ~/tasks/10 && cd ~/tasks/10
git init -q --bare server.git
git clone -q server.git shop 2> /dev/null && cd shop
printf 'host=db1\npassword=blue-harbour-77\n' > settings.ini
echo "Coffee" > menu.txt && git add . && git commit -q -m "Add the settings"
echo "Tea" >> menu.txt && git commit -q -am "Sell tea"
git tag v1.0.0
printf 'host=db1\npassword=from-the-vault\n' > settings.ini && git commit -q -am "Remove the password"
git push -q origin main v1.0.0
```

**Your task.** (a) Say aloud what comes first. (b) Prove in which commits the password is. (c) Remove it from the whole history, also from the tag, and bring this to the server. The other content must stay.

**How to check.** In a fresh clone, `git log --all -S'blue-harbour-77' --oneline` prints nothing, and `git show v1.0.0:menu.txt` still prints two lines.

<details>
<summary>Show the solution</summary>

(a) **Change the password.** It counts as known, whatever we do with Git. Then look at the log of the database. Only then:

```bash
git log --all --oneline -S'blue-harbour-77'
cd .. && git clone -q --mirror server.git clean.git && cd clean.git
echo 'blue-harbour-77==>***REMOVED***' > ../replace.txt
git filter-repo --quiet --replace-text ../replace.txt > /dev/null 2>&1
git push -q --force --mirror ~/tasks/10/server.git
cd .. && git clone -q server.git fresh && cd fresh
git log --all --oneline -S'blue-harbour-77'
git show v1.0.0:settings.ini
git show v1.0.0:menu.txt
```

```text
2a4d612 (HEAD -> main, origin/main) Remove the password
550c16b Add the settings
host=db1
password=***REMOVED***
Coffee
Tea
```

**What they want to see:** the order, and what follows afterwards: all others need a new clone, copies can remain at the platform, in builds and in forks. And how it is prevented: a scanner before the commit and on the server.

</details>

## 11. A rule that nobody can skip

**Advanced** · Server hooks

**Goal.** You write a rule for the server and test it with good and bad pushes.

**Setup.**

```bash
mkdir ~/tasks/11 && cd ~/tasks/11
git init -q --bare server.git
git clone -q server.git shop 2> /dev/null && cd shop
echo "Coffee" > menu.txt && git add . && git commit -q -m "BC-1: Add the menu" && git push -q
```

**Your task.** On the server, every **new** commit must begin with a ticket, such as `BC-12: `. The message must name the commits that are wrong. Deleting branches should still be possible.

**How to check.** A push with three commits, of which the middle one has no ticket, is refused and names exactly this one. After correcting it, the push succeeds.

<details>
<summary>Show the solution</summary>

```bash
cat > ../server.git/hooks/pre-receive <<'EOT'
#!/usr/bin/env bash
bad=0
while read -r old new ref; do
  [[ "$new" =~ ^0+$ ]] && continue
  while read -r hash subject; do
    if ! [[ "$subject" =~ ^BC-[0-9]+:\  ]]; then
      echo "No ticket: $hash $subject"
      bad=1
    fi
  done < <(git log --format='%h %s' "$new" --not --all)
done
[ "$bad" = 0 ] || echo "Please begin the message with a ticket, for example: BC-12: Sell tea"
exit "$bad"
EOT
chmod +x ../server.git/hooks/pre-receive
for m in "BC-2: Sell tea" "sell cocoa" "BC-4: Sell water"; do
  echo "$m" >> menu.txt; git commit -q -am "$m"
done
git push 2>&1 | grep remote
```

```text
remote: No ticket: db5933c sell cocoa
remote: Please begin the message with a ticket, for example: BC-12: Sell tea
 ! [remote rejected] main -> main (pre-receive hook declined)
```

The middle commit is one step back. So `git rebase -i origin/main`, write `reword` in front of it, and correct the message:

```bash norun
git rebase -i origin/main
```

Then try both cases, a good push and deleting a branch:

```bash
git log --format=%s
git push 2>&1 | tail -1
git push -q origin HEAD:old-stuff && git push origin --delete old-stuff 2>&1 | tail -1
```

```text
BC-4: Sell water
BC-3: Sell cocoa
BC-2: Sell tea
BC-1: Add the menu
   f818bf7..db265b5  main -> main
 - [deleted]         old-stuff
```

**What they want to see:** `--not --all`, so that only new commits are checked. A clear message. The case of the zeros. And tests for "yes" **and** "no".

</details>

## 12. Main was overwritten

**Advanced** · Recovery in a team

**Goal.** You stay calm, and use the traces that everybody has.

**Setup.**

```bash
mkdir ~/tasks/12 && cd ~/tasks/12
git init -q --bare server.git
git clone -q server.git ben 2> /dev/null && cd ben
for i in 1 2 3 4; do echo "$i" >> menu.txt; git add .; git commit -q -m "Change $i"; done
git push -q
cd .. && git clone -q server.git you
cd ben && git reset -q --hard HEAD~3 && echo "x" > new.txt && git add . && git commit -q -m "Ben's new page"
git push -q --force
cd ../you && git fetch -q
```

**Your task.** You are in `~/tasks/12/you`. Ben has overwritten `main` on the server with a force push. Three commits are gone. Restore them on the server, and keep Ben's new commit as well. Then make sure that it cannot happen again. You may change the server, but not Ben's clone.

**How to check.** On the server, `main` contains `Change 1` to `Change 4` and `Ben's new page`. Another force push is refused.

<details>
<summary>Show the solution</summary>

```bash
git reflog show origin/main
git log --oneline --graph main origin/main
```

```text
047e3ce (origin/main, origin/HEAD) refs/remotes/origin/main@{0}: fetch -q: forced-update
* 047e3ce (origin/main, origin/HEAD) Ben's new page
| * dd421dd (HEAD -> main) Change 4
| * cb5084c Change 3
| * fd1f8cc Change 2
|/
* f1204b1 Change 1
```

Your own `main` still has the old state, and the diary of `origin/main` says `forced-update`: here, somebody overwrote something. Ben's commit goes on top of it. So the new state contains everything, but the server must be set once more by force, on purpose and with a lease:

```bash
git switch -q main
git cherry-pick origin/main | head -1
git push -q --force-with-lease origin main
git -C ../server.git log --oneline main
git -C ../server.git config receive.denyNonFastForwards true
git commit -q --amend -m "Try to rewrite"
git push --force 2>&1 | grep rejected
git reset -q --hard origin/main
```

```text
[main d6636d2] Ben's new page
d6636d2 (HEAD -> main) Ben's new page
dd421dd Change 4
cb5084c Change 3
fd1f8cc Change 2
f1204b1 Change 1
 ! [remote rejected] main -> main (non-fast-forward)
```

**What they want to see:** first "please nobody pull or push", then the search for the last good hash, then the comparison. And no accusation: the fault was that `main` was not protected. (Without the second force push, there is another way: `git merge origin/main`. Then both lines are joined, and the server moves forward normally.)

</details>

## 13. Two repositories become one

**Advanced** · Migration

**Goal.** You bring a repository with its history into a folder of another one.

**Setup.** You need `git-filter-repo` again.

```bash
mkdir ~/tasks/13 && cd ~/tasks/13
for n in shop kiosk; do
  git init -q $n
  (cd $n; for i in 1 2 3; do echo "$n $i" >> README.md; git add .; git commit -q -m "$n: change $i"; done; git tag v1.0.0)
done
```

**Your task.** Bring `kiosk` into `shop`, in the folder `kiosk/`, with the complete history. `git log -- kiosk/README.md` must show the old commits. Both have a tag `v1.0.0`. None of them may get lost. The original `kiosk` must stay unchanged.

**How to check.** `git log --oneline -- kiosk/README.md` in `shop` shows three commits, and the tags `v1.0.0` and `kiosk-v1.0.0` exist.

<details>
<summary>Show the solution</summary>

First move the files into the folder, in **all** commits of a copy, and rename the tags. Then join two histories that have nothing in common:

```bash
git clone -q --no-local kiosk kiosk-moved
git -C kiosk-moved filter-repo --quiet --to-subdirectory-filter kiosk --tag-rename '':'kiosk-' > /dev/null 2>&1
cd shop
git remote add kiosk ../kiosk-moved
git fetch -q --tags kiosk
git merge -q --allow-unrelated-histories -m "Bring in the kiosk repository" kiosk/main
git remote remove kiosk
ls
git log --oneline -- kiosk/README.md
git tag
```

```text
README.md  kiosk
54b8920 (tag: kiosk-v1.0.0) kiosk: change 3
277f3cc kiosk: change 2
eaf7917 kiosk: change 1
kiosk-v1.0.0
v1.0.0
```

**What they want to see:** you work in a copy. If you had first merged and moved the files afterwards, `git log -- kiosk/README.md` would end at the move. And say what is missing: the open pull requests, the pipeline, the rights, and a note in the old repository that it has moved.

</details>

## 14. What must be built?

**Advanced** · Pipelines

**Goal.** You write a small script that finds the affected parts of a monorepo.

**Setup.**

```bash
mkdir ~/tasks/14 && cd ~/tasks/14 && git init -q
mkdir shop kiosk docs library
for d in shop kiosk docs library; do echo "$d" > $d/main.txt; done
echo "library" > shop/uses; echo "library" > kiosk/uses
git add . && git commit -q -m "Put everything together"
git switch -q -c price-library
echo "2" >> library/main.txt && git commit -q -am "Correct rounding in the library"
git switch -q main
echo "2" >> docs/main.txt && git commit -q -am "Extend the docs"
git switch -q price-library
```

**Your task.** Write `~/tasks/14/affected.sh BASE`. It prints which folders must be built for the current branch, one per line. If a folder is mentioned in the file `uses` of another one, this other one is affected as well. What the others did on `main` in the meantime must **not** count.

**How to check.** `bash affected.sh main` prints `kiosk`, `library` and `shop`, and **not** `docs`.

<details>
<summary>Show the solution</summary>

```bash
cat > affected.sh <<'EOT'
#!/usr/bin/env bash
# affected.sh BASE : folders that must be built for this branch.
set -euo pipefail
base="$1"
git merge-base "$base" HEAD > /dev/null || { echo "No common commit. Is this a shallow clone?" >&2; exit 1; }
changed="$(git diff --name-only "$base...HEAD" | grep / | cut -d/ -f1 | sort -u || true)"
{
  for part in $changed; do
    echo "$part"
    grep -lx "$part" ./*/uses 2> /dev/null | cut -d/ -f2 || true
  done
} | sort -u
EOT
bash affected.sh main
echo "with two points it would be wrong:"
git diff --name-only main..HEAD
```

```text
kiosk
library
shop
with two points it would be wrong:
docs/main.txt
library/main.txt
```

**What they want to see:** the three points. With two, `docs` appears, although this branch has never touched it. The clear error for a shallow clone, because this is what happens in a pipeline. And an honest limit: the script follows only one step of `uses`. For chains, repeat until nothing new comes, or take a tool such as Nx or Bazel.

</details>

## Clean up

```bash
rm -rf ~/tasks
```

```next
You have repaired, searched, rescued and built under the eyes of somebody else.
There is no next lesson. There is only a page that you can keep open while you work, for the day when you know exactly **what** you want, but not how it was written.
/programming/git/99-cheat-sheet/ | Cheat sheet
```
