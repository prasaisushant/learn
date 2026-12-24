---
title: Branches
description: A branch is a name for a commit. HEAD, git switch, what happens to your files, and the detached HEAD without fear.
sidebar:
  label: Branches
  order: 7
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
You find the bun recipe in one minute: `git show HEAD~1:buns.txt`. Mira reads it aloud, and stops. "Two spoons of the spice mixture, **see spices.txt**." There is no `spices.txt`. Not in the folder, and not in any commit of `git log`.
"The spices were the secret," she says quietly.
Lena types `git branch`. Two lines: `main`, and `do-not-open`. She looks at you. "What **is** that? A second folder? Another copy?" It is smaller than you think. It is 41 bytes.
```

```guess
? A repository has 2 GB of files and history. How much space does a new branch need?
- About 2 GB, it is a copy
- About 1 GB, Git compresses it
+ 41 bytes
! A branch is a small file with the hash of one commit: 40 characters and a line end. This is why Git people create a branch for every little task, and delete it an hour later.
```

## The basics first

### Two versions of the truth

Mira wants to try new prices, and nobody shall see them yet. At the same time, Lena must correct the old menu, because the guests read it today. With copies of the folder, you would be back at `menu-final2`.

A **branch** is a second line of development. Think of a hiking trail that divides. Both ways begin at the same place, and from there on, each goes its own way. You can walk one today and the other tomorrow, and later they can meet again.

```scene
title A trail that divides
a tower 5,0.7 "The menu" "commit 1"
b tower 32,0.7 "Add tea" "commit 2"
c tower 64,0 "Correct a price" "only on main"
d tower 64,1.4 "New prices" "only on trial"
m passport 96,0 "main"
t passport 96,1.4 "trial"
step Until here, there is one way. | a>b "" blue | hi b
step On `main`, Lena corrects a price that the guests read today. | b>c "main" blue | hi c,m
step On `trial`, Mira tries new prices. Nobody on `main` notices it. | b>d "trial" orange | hi d,t
step The names `main` and `trial` are signs. Each one points to the last commit of its way. | m>c "" blue ; t>d "" orange | hi m,t
```

### Do it

```bash
git config --global alias.lg "log --oneline --graph --all"
mkdir ~/prices
cd ~/prices
git init -q
printf '%s\n' "Coffee 3.50" "Tea 2.90" > menu.txt
git add menu.txt
git commit -q -m "Add the menu"
```

Make a branch with the name `trial`, and go to it:

```bash
git switch -c trial
```

```text
Switched to a new branch 'trial'
```

`switch` changes the branch, and `-c` ("create") makes it first. Now work as always:

```bash
echo "Matcha 4.80" >> menu.txt
git commit -q -am "Try matcha"
cat menu.txt
```

```text
Coffee 3.50
Tea 2.90
Matcha 4.80
```

And now go back to `main`, and look into the **same file**:

```bash
git switch main
cat menu.txt
```

```text
Switched to branch 'main'
Coffee 3.50
Tea 2.90
```

The matcha is gone from the disk! Do not worry. Git has put the files of `main` into your folder. The matcha is safe in its commit, and `git switch trial` brings it back. You have one folder, and Git changes its content.

Lena's correction, on `main`:

```bash
sed -i 's/Tea 2.90/Tea 3.00/' menu.txt
git commit -q -am "Correct the tea price"
git lg
```

```text
* 0543233 (HEAD -> main) Correct the tea price
| * aad9f15 (trial) Try matcha
|/
* 6dec5ea Add the menu
```

(`git lg` is the alias that you made on the page about [the history](/programming/git/03-history/#your-own-format). We just set it again.) Read the picture from the bottom: one common beginning, then two ways.

| Sign | Meaning |
| --- | --- |
| `*` | One commit. Its text stands at the right |
| The column of the `*` | The way to which it belongs. Here, `main` has the left column, and `trial` the second one |
| `\|` | The way goes on here, but the commit of this line belongs to another way |
| `\|/` | Read from the bottom: here, a second way begins |

:::tip[First visit?]
Learn `git switch -c NAME`, `git switch NAME`, `git branch`, and the sentence "a branch is a sign that points to a commit". The chapter about the detached `HEAD` is for the day on which Git shows you this message. It will come.
:::

## Why this matters

A team had one rule: everything goes directly to `main`. One Tuesday, a colleague was in the middle of a large change to the login, saved as twelve commits on `main`, "because it is not finished yet". At 15:00, a security hole became public that had to be closed at once. The repair was one line.

But a deployment of `main` would also have brought the half-finished login. They tried to take the twelve commits out by hand, made a mistake, and nobody could log in for 40 minutes.

If the login had been on its own branch, `main` would have been ready to deploy at any time. That is the most important reason for branches: **not to separate people, but to separate finished from unfinished.**

## Objectives

After this page you can:

- explain what a branch and `HEAD` are, without the word "copy"
- create, change, rename and delete branches
- say what happens to your files, and to uncommitted changes, when you switch
- compare two branches
- explain the detached `HEAD`, and save commits that you made there

## Prerequisites

- [Reading the history](/programming/git/03-history/): `HEAD~1`, ranges
- [Undoing changes](/programming/git/05-undo/): `git reflog`

## Mental model

```mermaid
flowchart RL
  C3["C3 Correct the tea price"] --> C1["C1 Add the menu"]
  C2["C2 Try matcha"] --> C1
  main(["main"]) -.-> C3
  trial(["trial"]) -.-> C2
  HEAD{{"HEAD: you are here"}} ==> main
```

Three things, and nothing more:

1. **Commits** are fixed. Each one knows its parent.
2. **A branch** is a movable sign on one commit. If you make a new commit, the sign of the present branch moves to it.
3. **`HEAD`** says where you are. Normally, it does not point to a commit, but to a branch: "I am on `main`".

"The commits of a branch" are not stored anywhere. They are simply everything that you reach if you start at the sign and follow the parents. So C1 belongs to both branches.

## In depth

### Look at the 41 bytes

```bash
cat .git/HEAD
cat .git/refs/heads/main
wc -c .git/refs/heads/main
git rev-parse main
```

```text
ref: refs/heads/main
0543233e3464c30751d06e3e278298edfa3ddee7
41 .git/refs/heads/main
0543233e3464c30751d06e3e278298edfa3ddee7
```

That is all. `HEAD` contains the name of a branch, and the branch contains the name of a commit. There is no list of commits, no copy, and no information about who made the branch or when.

:::note[Not always a file]
Git can also collect many branches in one file, `.git/packed-refs`. So do not write scripts that read these files. `git rev-parse main` always works.
:::

### What happens with a commit

Before the commit, `main` is on C3. Then you run `git commit`:

```scene
title A commit moves the sign on which you stand
a tower 8,0.9 "C1"
b tower 40,0.9 "C3"
c tower 78,0.9 "C4" "new"
m passport 40,0 "main"
h eye 8,0 "HEAD"
step You are on `main`, and `main` is on C3. | h>m "" purple ; m>b "" blue | hi m
step `git commit` makes C4. Its parent is the commit where you were: C3. | c>b "parent" gray | hi c
step Then the sign `main` moves to C4. `HEAD` still says "main", so it moves along without any change. | m>c "" blue ; h>m "" purple | hi m
```

The other branch does not move. Only the sign under your feet does.

### All commands for branches

These seven are enough for most days:

| Task | Command |
| --- | --- |
| List them. The `*` marks where you are | `git branch` |
| Create one and go there. If the name exists, Git refuses | `git switch -c NAME` |
| Go to it | `git switch NAME` |
| Go to the one before | `git switch -` |
| Create one, but stay where you are. Without `COMMIT`, it points to the present commit | `git branch NAME COMMIT` |
| Rename one. Without `OLD`, the present one | `git branch -m OLD NEW` |
| Delete one that is merged | `git branch -d NAME` |

*Merged* means: all its commits are also reachable from the place where you stand. How branches come together is the subject of the next page.

<details>
<summary>More commands, for later</summary>

| Task | Command |
| --- | --- |
| List with hash, last message and server branch | `git branch -vv` |
| Create one from another place | `git switch -c NAME COMMIT` |
| Create one, or move an existing one here. It forgets its commits | `git switch -C NAME` |
| Start again without any history, for example for generated files | `git switch --orphan NAME` |
| Rename, and overwrite an existing branch `NEW` | `git branch -M NEW` |
| Delete one with force | `git branch -D NAME` |
| Which branches contain this commit? (`-r`: branches of the server) | `git branch --contains COMMIT` |
| Print only the present name | `git branch --show-current` |

After `git switch --orphan`, the folder is empty, except for untracked files. Do not be frightened: the files are safe in the old branch, and `git switch NAME` with its name brings them back. (`git switch -` does not work here, because Git does not note this step.)

</details>

```bash
git branch -vv
git branch -d trial
```

```text
* main  0543233 Correct the tea price
  trial aad9f15 Try matcha
error: the branch 'trial' is not fully merged
hint: If you are sure you want to delete it, run 'git branch -D trial'
hint: Disable this message with "git config set advice.forceDeleteBranch false"
```

Git protects you. `trial` has a commit that is in no other branch, and if the sign goes, nobody finds it any more. `-D` would do it all the same, and prints the hash. Write this hash down, and you can bring the branch back with `git branch trial HASH`.

The last line of the output only says how to turn this tip off. (`git config set NAME VALUE` is the newer spelling of `git config NAME VALUE`.) Leave the tips on, they are good.

Another message confuses nearly everybody: `cannot delete branch 'main' used by worktree at '/home/you/prices'`. A *worktree* is a folder in which a branch is open, here simply your folder. So it only means that you are **standing** on this branch. Go to another one first.

**Names:** no spaces, none of `~ ^ : ? * [ \`, no `..`, no `-` at the beginning (`git check-ref-format --branch NAME` tests one). And by custom small letters with `-`. A `/` groups them: `feature/matcha`, `fix/tea-price`. But then there cannot be a branch `feature` at the same time, because for Git, `feature` would be a file and a directory.

:::note[`git checkout`]
Before 2019, `git checkout NAME` was the command to change the branch, and `git checkout -b NAME` made a new one. You will see it in many instructions. It does the same as `git switch`.
:::

### What happens to changes that are not committed?

You are in the middle of something and switch the branch. There are two cases:

**Case 1:** the file is the same on both branches. Then the change simply comes along:

```bash
echo "Monday 7-18" > hours.txt
git add hours.txt
git commit -q -m "Add the opening hours"
git branch other
echo "Sunday closed" >> hours.txt
git switch other
```

```text
M	hours.txt
Switched to branch 'other'
```

`M hours.txt` tells you that you have brought an uncommitted change with you. This is useful if you notice that you began on the wrong branch: `git switch -c new-name`, and the work comes along.

**Case 2:** the file is different on the other branch. Then the change would be overwritten, so Git refuses:

```bash
git restore hours.txt
git switch -q main
echo "Bun 2.40" >> menu.txt
git switch trial
```

```text
error: Your local changes to the following files would be overwritten by checkout:
	menu.txt
Please commit your changes or stash them before you switch branches.
Aborting
```

(Git says "checkout" here, the older name for `switch`. You will see it in the reflog, too.) Nothing has happened, and nothing is lost. You have three ways: commit, put it aside with `git stash` ([its own page](/programming/git/10-stash-and-worktrees/)), or throw it away. `git switch --discard-changes` does the last one, without asking. There is a fourth one for the brave: `git switch -m NAME` takes your changes along and joins them with the files over there. If they do not fit, you get conflict markers, although no merge is running (marks in the file at the places that Git could not decide, see [Conflicts](/programming/git/09-conflicts/)). So `git merge --abort` does not help there: correct the file, `git add` it, and it is still only your uncommitted change.

Untracked files stay where they are. Git does not move what it does not know. But what if the other branch has a file of the **same name**? Normally, Git refuses: `untracked working tree files would be overwritten`.

:::danger[Not with ignored files]
Git takes ignored files for something that can be made again. If somebody has added `settings.env` by force on another branch, `git switch` and `git pull` overwrite **your** `settings.env`, without a word. When you switch back, the file is gone. So never use `git add -f` for local files, and keep a copy of valuable ones outside of the repository.
:::

### Compare two branches

```bash
git restore menu.txt
git log --oneline main..trial
git log --oneline trial..main
git diff main trial
```

```text
aad9f15 (trial) Try matcha
0589ed3 (HEAD -> main, other) Add the opening hours
0543233 Correct the tea price
diff --git a/hours.txt b/hours.txt
deleted file mode 100644
index a9673d1..0000000
--- a/hours.txt
+++ /dev/null
@@ -1 +0,0 @@
-Monday 7-18
diff --git a/menu.txt b/menu.txt
index b6286e0..a67d039 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,2 +1,3 @@
 Coffee 3.50
-Tea 3.00
+Tea 2.90
+Matcha 4.80
```

- `/dev/null` and `0000000` in the diff: on this side, the file does not exist. `trial` has no `hours.txt`.
- `main..trial`: commits that `trial` has and `main` does not.
- `trial..main`: the opposite.
- `git diff main trial`: the difference between the two **final states**. Lena's correction and the opening hours are in it, too, seen from the other side: "removed".

Usually, you want something else: "what has `trial` changed **since it began**?" For this, there are three dots:

```bash
git diff main...trial
```

```text
diff --git a/menu.txt b/menu.txt
index 964090b..a67d039 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,2 +1,3 @@
 Coffee 3.50
 Tea 2.90
+Matcha 4.80
```

Now only the matcha is there. This is what GitHub shows in a pull request.

| | Two dots | Three dots |
| --- | --- | --- |
| `git log A..B`, `git log A...B` | In B, but not in A | In only one of the two, on either side |
| `git diff A..B`, `git diff A...B` | Between A and B, the same as `git diff A B` | Between the common beginning and B |

As a picture. `main` and `trial` have both gone on since their common beginning:

```boxes
title Which part do you see?
row git log main..trial
seg main | not shown | gray
seg common | not shown | gray
seg trial | the commits | green
row git log main...trial
seg main | the commits | green
seg common | not shown | gray
seg trial | the commits | green
row git diff main..trial
seg main | seen backwards, as "removed" | orange
seg common | equal in both | gray
seg trial | the changes | green
row git diff main...trial
seg main | not shown | gray
seg common | the point of comparison | blue
seg trial | the changes | green
```

Yes, the dots mean something different in the two commands. Two of the four are enough for every day: `git log main..trial` and `git diff main...trial`. Both answer "what is new in `trial`?" Look up the rest here.

How far have two branches gone apart? Two numbers answer it:

```bash norun
git rev-list --left-right --count main...trial
git log --left-right --oneline main...trial
```

The first command prints `2	1`: left the commits that only `main` has, right those that only `trial` has. Is the first number larger than 0? Then your branch is behind. The second command lists them, with `<` for the left name and `>` for the right one.

### The detached `HEAD`

You can also visit an old commit, not only a branch:

```bash
git switch --detach HEAD~2
```

```text
HEAD is now at 6dec5ea Add the menu
```

Without `--detach`, Git refuses: `a branch is expected, got commit`. This is on purpose, so that nobody gets here by accident. The older `git checkout COMMIT` does it without asking.

Look around, run the program, compare: all of this is fine. `HEAD` now contains a hash, and not the name of a branch:

```bash
cat .git/HEAD
git status | head -1
```

```text
6dec5ea14eaa8d20aa6edf2c23a93969fc553f9b
HEAD detached at 6dec5ea
```

It sounds like an accident, and it is none. You are a visitor in the museum. Only if you **commit** here must you know something: there is no sign that moves along.

```bash
echo "Vanilla milk 3.60" >> menu.txt
git commit -q -am "Try vanilla milk"
git switch main
```

```text
Warning: you are leaving 1 commit behind, not connected to
any of your branches:

  72f67c2 Try vanilla milk

If you want to keep it by creating a new branch, this may be a good time
to do so with:

 git branch <new-branch-name> 72f67c2

Switched to branch 'main'
```

Read what Git says. "You are leaving 1 commit behind, not connected to any of your branches". And it gives you the solution: `git branch NAME HASH`. Do it:

```bash
git branch vanilla HEAD@{1}
git log --oneline -2 vanilla
```

```text
72f67c2 (vanilla) Try vanilla milk
6dec5ea Add the menu
```

`HEAD@{1}` is the place where you were before the last step, as you know from the [reflog](/programming/git/05-undo/#the-net-under-the-net-the-reflog). So the whole rule is: **before you commit in a detached `HEAD`, run `git switch -c NAME`.** If you forgot it, do it afterwards.

You come into this state also if you go to a tag (`git switch --detach v1.2`), during a [bisect](/programming/git/19-investigation/) or a [rebase](/programming/git/11-rebase/), and in many pipelines. (A *pipeline* is a job on a server that builds and tests every new commit. It has nothing to do with the `|` of the shell.) GitLab CI, for example, checks out a commit, not a branch, and so does GitHub Actions for pull requests and tags.

## Worked example

**Problem:** open the branch of Tom. What is in it, where did it leave `main`, and is it safe to look? (The script puts a copy of his repository on your computer.)

```bash
bash ~/learn/labs/programming/git/tom/setup.sh
cd ~/recipes-tom
git branch -vv
```

```text
Created /home/you/recipes-tom
  do-not-open 15351e9 For whoever finds this
* main        cec7d46 Remove bun recipe. Sorry, Mira.
```

1. **Look from outside first.** You do not have to switch to see something. What does the branch have that `main` does not?

   ```bash
   git log --oneline main..do-not-open
   git diff --stat main...do-not-open
   ```

   ```text
   15351e9 (do-not-open) For whoever finds this
    letter.txt | 9 +++++++++
    1 file changed, 9 insertions(+)
   ```

   One commit, one new file with nine lines. No program, nothing dangerous.
2. **Where did the ways divide?** `git merge-base` prints the last common commit:

   ```bash
   git log -1 --format='%h %ad %s' --date=short $(git merge-base main do-not-open)
   ```

   ```text
   f8e3f02 2023-12-10 Add apple cake
   ```

   Since when the branch exists, Git cannot tell: it stores no date for a branch. You only know that its own commits build on this one.

3. **Read the file, without switching:**

   ```bash
   git show do-not-open:letter.txt
   ```

   ```text
   You have opened it. Of course you have.

   If you are looking for the buns: buns.txt is easy to find.
   The spices are not. I have deleted the branch, because somebody
   became ill, and I was afraid that you would bake again.

   But nothing in Git is gone just because its name is gone.

   Tom
   ```

Mira reads it twice. "He was afraid," she says. "And he wrote it down, where only a curious person would look."

(Do you want to see what Tom left in `buns.txt`, before he deleted it on `main`? `git show HEAD~1:buns.txt`.)

"Nothing in Git is gone just because its name is gone." You know now what he means: a branch is only a name. He has deleted the sign, not the commit. How to find a commit **without** any sign and without a reflog is a job for [stage 4](/programming/git/18-recovery/). Keep the folder `~/recipes-tom`. Do not clean it up.

## Demo lab

The check script is in [`labs/programming/git/07-branches`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/07-branches).

1. Create a repository in `~/menu-plan`, with a `menu.txt` that has the lines `Coffee 3.50` and `Tea 2.90`. Commit it on `main`.
2. Create the branch `summer`, add the line `Iced tea 3.40` there, and commit.
3. Go back to `main`, change the coffee to 3.70, and commit.
4. Create a branch with the name `tset`. You have mistyped it: rename it to `test`. Then delete it.
5. Create a branch `first` that points to the very first commit, **without** switching to it.
6. Draw the picture on paper: three signs, three commits. Compare it with `git log --oneline --graph --all`.
7. You are on `main`. Run `check.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash
mkdir ~/menu-plan
cd ~/menu-plan
git init -q
printf '%s\n' "Coffee 3.50" "Tea 2.90" > menu.txt
git add .
git commit -q -m "Add the menu"
git switch -q -c summer
echo "Iced tea 3.40" >> menu.txt
git commit -q -am "Add iced tea"
git switch -q main
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
git commit -q -am "Raise the coffee price"
git branch tset
git branch -m tset test
git branch -d test
git branch first HEAD~1
git log --oneline --graph --all
bash ~/learn/labs/programming/git/07-branches/check.sh
```

```text
Deleted branch test (was f54c977).
* f54c977 (HEAD -> main) Raise the coffee price
| * 2252d28 (summer) Add iced tea
|/
* e180814 (first) Add the menu
ok     you are on main
ok     summer has iced tea, main does not
ok     main has the new coffee price, summer the old one
ok     both branches have a commit of their own
ok     the branch first points to the first commit
ok     the branch test is gone
6 of 6 correct
```

`git branch -m OLD NEW` renames a branch on which you are not standing. `-d` works without force, because `test` is on the same commit as `main`.

</details>

Keep the directory for the exercises 4 and 5. After that, remove it with `rm -rf ~/menu-plan`.

## Exercises

**Recall**

1. What is stored in a branch?
2. What does `HEAD` normally contain, and what in the "detached" state?
3. Which branch moves when you commit?

**Apply**

4. Show the commits that are in `main`, but not in `summer`.
5. Print the file `menu.txt` of the branch `summer`, while you stay on `main`.
6. You have changed files on `main`, not committed yet, and notice that they belong on a new branch `fix/hours`. What do you type?

**Troubleshoot**

7. `git switch -c feature/tea` says: `cannot lock ref 'refs/heads/feature/tea': 'refs/heads/feature' exists`. Why?
8. "I switched to another branch, and my new file is still there. Branches do not work!" The file was never added. Explain it.
9. After `git branch -D experiment`, a colleague remembers that they need it after all. The terminal is still open. What helps?

**Design**

10. How long should a branch live? Give a number and a reason.
11. Which names do you suggest for branches in a team, so that everybody sees the purpose and the owner?
12. A colleague makes a copy of the folder for each task, "because branches are dangerous". Which three advantages of branches do you name?

<details>
<summary>Solutions</summary>

1. The hash of one commit, nothing else.
2. The name of a branch (`ref: refs/heads/main`). Detached: the hash of a commit.
3. The one on which `HEAD` stands. All others stay.
4. `git log --oneline summer..main`.
5. `git show summer:menu.txt`.
6. `git switch -c fix/hours`. A new branch on the same commit has the same files, so the changes always come along. Then commit.
7. There is already a branch `feature`. Git would need `feature` as a file and as a directory at the same time. Rename the old one: `git branch -m feature feature/old`.
8. An untracked file belongs to no commit, so it belongs to no branch. Git leaves it where it is. After `git add` and `git commit`, it will go and come with the branch.
9. `-D` has printed `Deleted branch experiment (was 1a2b3c4).` `git branch experiment 1a2b3c4` brings it back. Without the terminal, `git reflog` helps.
10. For example at most two or three days. The longer it lives, the more `main` moves away from it, and the harder it gets to bring both together.
11. For example `fix/412-tea-price` or `lena/delivery`. The kind of work or the person, then a short description, perhaps with the ticket number.
12. One command shows the difference; they can be brought together without copying by hand; everybody can see them on the server; they need no space; and the common history stays.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/07-branches/break.sh
```

```text
Broken. Your repository is /home/you/broken-branch
```

**What Lena reports:** "I have worked on the waffles the whole morning, and I **have** committed, twice! Now I am on `main`, and there is nothing. `git branch` shows only `main`. Where is my work?"

Work in `~/broken-branch`. At the end, there is a branch `waffles` with both commits, and `main` is unchanged.

<details>
<summary>Hint</summary>

Where was `HEAD` in the last hour? Look for the last commit with "waffles".

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-branch
git reflog
```

```text
4e2f0a9 (HEAD -> main) HEAD@{0}: checkout: moving from 52e949ad0558545af10feae1045b6b793e240e01 to main
52e949a HEAD@{1}: commit: Add waffles with cherries
d251829 HEAD@{2}: commit: Add waffles
ee42fb5 HEAD@{3}: checkout: moving from main to HEAD~1
4e2f0a9 (HEAD -> main) HEAD@{4}: commit: Add cake
ee42fb5 HEAD@{5}: commit: Add tea
1b7b815 HEAD@{6}: commit (initial): Add the menu
```

Read it from the bottom. Three normal commits, and then `checkout: moving from main to HEAD~1`. This is a commit, and not the name of a branch: from here on, `HEAD` was detached. Two commits followed, and then Lena went back to `main`. Her two commits have no sign.

The last one is at `HEAD@{1}`. It knows its parent, so one sign is enough for both:

```bash
git branch waffles HEAD@{1}
git log --oneline --graph --all
```

```text
* 52e949a (waffles) Add waffles with cherries
* d251829 Add waffles
| * 4e2f0a9 (HEAD -> main) Add cake
|/
* ee42fb5 Add tea
* 1b7b815 Add the menu
```

Lena wanted to look at an older version, and forgot to come back before she went on. Git had warned her when she left, but the warning scrolled away.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is a branch in Git?
- A copy of all files
+ A movable name for one commit
- A list of commits
! The commits follow from the parents.

? Type the command that creates the branch `fix` and goes to it.
= git switch -c fix
= git switch --create fix
= git checkout -b fix
! `git branch fix` creates it only.

? You are on `main` and commit. What happens to the branch `trial`?
- It moves along
+ Nothing
- It gets a merge commit
! Only the branch on which `HEAD` stands moves.

? What does "detached HEAD" mean?
- The repository is damaged
+ `HEAD` points directly to a commit, not to a branch
- The connection to the server is lost
! Looking around is fine. Before you commit, make a branch.

? What does `git log A..B` show?
- Commits that both have
+ Commits that are in B, but not in A
- Commits that are in A, but not in B
! In words: what does B have that A does not?

? Git refuses `git switch trial`, because "your local changes would be overwritten". What is lost?
+ Nothing, Git has not done anything
- The changes in this file
- The branch
! Commit, stash or throw away, then switch.

? `git branch -d test` refuses. Why?
- The name is wrong
+ `test` has commits that are not merged
- You need to be root
! `-D` deletes it all the same. Write down the hash.

? Which command shows what `trial` has changed since it left `main`?
- `git diff main trial`
- `git log trial`
+ `git diff main...trial`
! Three dots compare with the common beginning.

? Type the command that goes back to the branch on which you were before.
= git switch -
= git checkout -
! As with `cd -`.

? What happens to an untracked file when you switch the branch?
- It is deleted
- It is moved to the other branch
+ It stays where it is
! Git does not know it, so it does not touch it.
```

## Common mistakes

- **Thinking that a branch is a copy**, and being surprised that the files change on the disk. There is one folder.
- **Starting the next branch from the wrong place.** `git switch -c new` starts where you are. For a new task, go to `main` first, or write `git switch -c new main`.
- **Leaving hundreds of old branches.** `git branch --merged main` lists those that can go. It also lists `main` itself, and perhaps branches of old releases, so do not pass the list on to a delete command without looking.
- **Working for weeks on one branch.** It gets harder to bring it home every day.

## In production

- **`main` is always ready to deploy.** This rule is the reason for most of the others: branches, reviews, tests before the merge.
- **Preview environments:** many teams start a complete test version for each branch, with an address such as `fix-412.preview.example.com`, and delete it with the branch. Names of branches therefore should not contain strange characters.
- **Pipelines** often work with a detached `HEAD` (GitLab CI, and GitHub Actions for pull requests and tags). `git branch --show-current` then prints nothing, so do not rely on it. The name comes from a variable, such as `GITHUB_REF_NAME` or `CI_COMMIT_BRANCH`.
- **One branch per environment** (`dev`, `staging`, `prod`) looks natural and leads to trouble, because the branches drift apart. Directories are usually better. [Git for infrastructure](/programming/git/32-infrastructure/) explains it.

## Oral questions

1. *What is a branch, technically?* Strong answer: a reference to a commit, 41 bytes; the commits follow from the parents; it moves with each commit. ([Look at the 41 bytes](#look-at-the-41-bytes))
2. *What is `HEAD`?* Strong answer: where you are, normally the name of a branch; the parent of the next commit; detached if it contains a hash. ([Mental model](#mental-model))
3. *You made commits in a detached `HEAD` and switched away. Are they lost?* Strong answer: no, without a name but in the reflog; `git branch NAME HASH`; limited time. ([The detached `HEAD`](#the-detached-head))
4. *Two dots or three dots?* Strong answer: for `diff`, three dots compare with the common ancestor, as a pull request does; for `log`, both sides. ([Compare two branches](#compare-two-branches))
5. *What happens to uncommitted changes when you switch?* Strong answer: they come along if the file is the same on both sides, otherwise Git refuses; untracked files stay. ([What happens to changes](#what-happens-to-changes-that-are-not-committed))

## Cheat sheet

| Task | Command |
| --- | --- |
| Create and go there | `git switch -c NAME [START]` |
| Go there, go back | `git switch NAME`, `git switch -` |
| List | `git branch`, `git branch -vv` |
| Rename, delete | `git branch -m NEW`, `git branch -d NAME` |
| Picture of everything | `git log --oneline --graph --all` |
| New in B | `git log A..B`, `git diff A...B` |
| Common beginning | `git merge-base A B` |
| A file from another branch | `git show NAME:FILE` |
| Visit an old commit | `git switch --detach COMMIT` |
| Save commits without a branch | `git branch NAME HASH` |

## Primary sources

- [Pro Git: Branches in a nutshell](https://git-scm.com/book/en/v2/Git-Branching-Branches-in-a-Nutshell)
- [git-branch](https://git-scm.com/docs/git-branch), [git-switch](https://git-scm.com/docs/git-switch)
- [git-checkout: detached HEAD](https://git-scm.com/docs/git-checkout#_detached_head)

```next
You can work on two versions at the same time, and an old commit without a name does not frighten you.
Mira likes the matcha. The trial shall become the real menu. But meanwhile, `main` has moved on: the tea has a new price. If you simply copy the file from the trial, the tea price is lost. How do two ways become one again, without losing anything?
/programming/git/08-merging/ | Merging
```
