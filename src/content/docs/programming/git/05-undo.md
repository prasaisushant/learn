---
title: Undoing changes
description: git restore, commit --amend, reset and revert. Which one fits, which one loses work, and which one is safe after others have your commits.
sidebar:
  label: Undoing changes
  order: 5
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 90 minutes with the lab.*

```story
Friday, 17:50. Lena wants to "refresh" the folder and types `git restore .`. Two hours of work disappear from the screen.
On the internet, she finds eleven answers. One says `git reset --hard`. One says `git checkout`. One says "just clone it again". Each has several hundred thumbs up.
"Which one?" she asks, with her finger over the Enter key. You say: "First, take the finger away."
```

```guess
? Which of these can destroy work that nobody can bring back?
- `git revert`
- `git commit --amend`
+ `git restore FILE`
! It overwrites changes that were never saved in a commit or in the index. The other two work with commits, and Git keeps old commits for weeks. The harmless looking command is the dangerous one.
```

## The basics first

### Do not run. Ask one question

There is no single "undo" in Git, because there are different things to undo. So the first question is always: **where is the mistake?** You know the three places already.

```scene
title Where is the mistake? Each place has its own way back
w folder 5,0.7 "Working directory" "not added yet"
i box 50,0.7 "Index" "added, not committed"
r lock 95,0.7 "Repository" "committed"
step Only on the disk? `git restore FILE` puts the version from the index over it. Your change is **gone for good**. | i>w "git restore" red | hi w
step In the index? `git restore --staged FILE` takes it out. The file on the disk stays as it is. Nothing is lost. | r>i "restore --staged" green | hi i
step In the last commit, and nobody else has it? `git commit --amend` makes a better commit instead. | i>r "--amend" blue | hi r
step In a commit that others already have? `git revert` makes a **new** commit that does the opposite. | i>r "git revert" green | hi r
```

### Four small accidents

```bash
mkdir ~/undo
cd ~/undo
git init -q
printf '%s\n' "Coffee 3.50" "Tea 2.90" > menu.txt
git add menu.txt
git commit -q -m "Add the menu"
```

**Accident 1: a change on the disk that you do not want.** The cat has walked over the keyboard:

```bash
echo "asdfghjkl" >> menu.txt
git diff
```

```text
diff --git a/menu.txt b/menu.txt
index 964090b..dc615a9 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,2 +1,3 @@
 Coffee 3.50
 Tea 2.90
+asdfghjkl
```

Look at the diff first. Is there really nothing in it that you need? Then:

```bash
git restore menu.txt
cat menu.txt
```

```text
Coffee 3.50
Tea 2.90
```

**Accident 2: added, but it should not be in this commit.**

```bash
echo "buy milk" > notes.txt
git add notes.txt
git restore --staged notes.txt
git status -s
```

```text
?? notes.txt
```

The file is untracked again, and still on the disk.

**Accident 3: a mistake in the commit that you have just made.** The message has a typing mistake:

```bash
echo "Cake 3.80" >> menu.txt
git commit -q -am "Add kake"
git commit --amend -m "Add cake"
git log --oneline
```

```text
[main ff6b060] Add cake
 Date: Mon Mar 2 09:12:00 2026 +0000
 1 file changed, 1 insertion(+)
ff6b060 (HEAD -> main) Add cake
bce417c Add the menu
```

(With `--amend` and `revert`, Git also prints the date.)

"To amend" means "to improve". Only one commit is there, with the right message.

**Accident 4: a commit that others already have.** Then you do not remove it. You make a new one that does the opposite:

```bash
git revert --no-edit HEAD
git log --oneline
cat menu.txt
```

```text
[main ecf9402] Revert "Add cake"
 Date: Mon Mar 2 09:15:00 2026 +0000
 1 file changed, 1 deletion(-)
ecf9402 (HEAD -> main) Revert "Add cake"
ff6b060 Add cake
bce417c Add the menu
Coffee 3.50
Tea 2.90
```

The cake is gone from the menu, and the history tells the whole truth: it came, and it went. `--no-edit` takes the message that Git suggests. Without it, an editor opens. (In nano, leave it with `Ctrl+O`, `Enter`, `Ctrl+X`, in vi with `Esc`, `:wq`, `Enter`.)

:::tip[First visit?]
Learn these four. For everything else, remember one sentence: **what was committed once can nearly always be brought back; what was never committed cannot.** So if you are in doubt, commit first. An ugly commit is better than a lost afternoon.
:::

## Why this matters

A deployment went wrong. An engineer looked for "git undo last commit" and found `git reset --hard HEAD~1`. It worked: the bad commit was gone from their branch. The server refused the next push, so they added `--force`, which means: "put my version there, also if commits on the server are lost". That worked, too.

What they did not see: in the ten minutes before, two colleagues had pushed. Their commits disappeared from the server together with the bad one. The pipeline then installed the older state, without a security fix that had been waiting for three days. It took until the evening to find out who still had the lost commits on a laptop.

`git revert` would have needed the same ten seconds, and nobody would have lost anything. The difference between the two is not a matter of taste. **It depends on who else already has the commit.**

## Objectives

After this page you can:

- choose the right command from two questions: where is the mistake, and who has it?
- say what `reset --soft`, `--mixed` and `--hard` do to each of the three places
- take back a commit that is already shared
- improve the last commit, its files and its message
- bring a file back from any older commit
- say which commands can destroy work

## Prerequisites

- [Working directory, index and commits](/programming/git/02-three-places/)
- [Reading the history](/programming/git/03-history/): `HEAD~1`, `git show COMMIT:FILE`

## Mental model

```mermaid
flowchart TB
  Q1{"Where is it?"} -->|"on the disk"| A["git restore FILE<br/>the change is lost"]
  Q1 -->|"in the index"| B["git restore --staged FILE"]
  Q1 -->|"in a commit"| Q2{"Does anybody else<br/>have this commit?"}
  Q2 -->|"no, only me"| C["commit --amend or reset"]
  Q2 -->|"yes, or not sure"| D["git revert"]
```

There are two kinds of undo, and they feel completely different:

- **Rewrite:** act as if it had never happened. `amend` and `reset` do this. Fine for a diary that nobody else has read.
- **Correct:** write a new line under the old one. `revert` does this. It is what an accountant does. In a book that others work with, nothing is ever erased.

## In depth

### `git restore` in detail

`restore` copies a version of a file over another one. Two questions: **from where** and **to where**?

| Command | From | To |
| --- | --- | --- |
| `git restore FILE` | Index | Disk |
| `git restore --staged FILE` | Last commit | Index |
| `git restore --staged --worktree FILE` | Last commit | Index and disk. Everything since the last commit is gone |
| `git restore --source=HEAD~2 FILE` | An older commit | Disk (only the index: with `--staged`) |
| `git restore --source=HEAD~2 --staged --worktree FOLDER` | An older commit | Index and disk, for a whole folder |

The last line makes the folder **exactly** as it was then: tracked files that did not exist yet are deleted, too. With a dot `.` instead of the folder, the whole project gets this state. Commit it, and the history keeps everything that was in between. This is a good way back for a folder with settings.

The first line has a consequence that few people know. If you have run `git add`, `git restore FILE` goes back to **this** version, not to the last commit:

```bash
git commit -q --allow-empty -m "Start of the restore example"
echo "Bun 2.40" >> menu.txt
git add menu.txt
echo "nonsense" >> menu.txt
git restore menu.txt
cat menu.txt
```

```text
Coffee 3.50
Tea 2.90
Bun 2.40
```

The bun has survived, because it was in the index. So `git add` is a small safety net: it saves a version, even without a commit.

(`--allow-empty` makes a commit without any change. You rarely need it.)

An old version of one file:

```bash
git restore --staged --worktree menu.txt
git restore --source=HEAD~2 menu.txt
git status -s
cat menu.txt
```

```text
 M menu.txt
?? notes.txt
Coffee 3.50
Tea 2.90
Cake 3.80
```

The menu with the cake is on the disk as a normal change. You can look at it, stage it, or restore it away again. The history did not move.

`git restore -p FILE` asks for each hunk separately whether it shall go away: `y` for yes, `n` for no, `q` for stop. So you can throw away one of three changes in a file.

:::note[And `git checkout`?]
Older instructions use `git checkout -- FILE` instead of `git restore FILE`, and `git reset HEAD FILE` instead of `git restore --staged FILE`. They still work. `checkout` does two very different things, changing files and changing branches, and people mixed them up. So since Git 2.23 (2019), there are two new commands: `restore` for files and `switch` for branches.

With an old commit, there are two small differences. `git checkout COMMIT -- FILE` writes the old version onto the disk **and** into the index, so it is staged at once. And for a folder, it only writes the files that existed then. Newer ones stay, so the folder becomes a mixture of old and new.
:::

### `git commit --amend`

`--amend` replaces the last commit with a new one. What is in the index comes along. So it repairs messages, and also forgotten files:

```bash
git restore menu.txt
echo "Bun 2.40" >> menu.txt
echo "We bake the buns at 6 in the morning." > bakery.txt
git commit -q -am "Sell buns"
git show --stat --oneline
```

```text
dd5bd50 (HEAD -> main) Sell buns
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
```

`bakery.txt` is missing, because `-a` does not take new files. Add it, and amend. `--no-edit` keeps the message:

```bash
git add bakery.txt
git commit -q --amend --no-edit
git show --stat --oneline
```

```text
f4384b1 (HEAD -> main) Sell buns
 bakery.txt | 1 +
 menu.txt   | 1 +
 2 files changed, 2 insertions(+)
```

Look at the hash. **It is another one.** You know that a commit never changes. So `--amend` did not change it. It made a new commit with the same parent and moved the name `main` to it:

```mermaid
flowchart RL
  O["old: Sell buns<br/>without bakery.txt"] --> P["parent"]
  N["new: Sell buns<br/>with bakery.txt"] --> P
  M(["main"]) -.-> N
```

The date stays, too: a normal amend keeps author and date of the first attempt. `git commit --amend --no-edit --date=now` renews the date. `--reset-author` puts in both, your present name and the time.

The old one is still there, but nothing points to it any more. That is why you must not amend a commit that you have already shared. The others still have the old one, and Git then sees two different commits where people see "the same one, only better".

### `git reset`: move the branch back

Until now, you have seen the word `main` at the newest commit. It is only a name tag, a **branch**, and each commit moves it one step forward. (The page about [branches](/programming/git/07-branches/) shows it properly.) `git reset COMMIT` takes this tag and hangs it on another commit. The question is what happens to the index and to your files. This decides the option:

```bash
git log --oneline -3
```

```text
f4384b1 (HEAD -> main) Sell buns
40c1298 Start of the restore example
ecf9402 Revert "Add cake"
```

```bash
git reset --soft HEAD~1
git status -s
```

```text
A  bakery.txt
M  menu.txt
?? notes.txt
```

The commit is open again. Its content is still in the index, as if you had not typed `git commit` yet. Commit it again, and try the next one:

```bash
git commit -q -m "Sell buns"
git reset HEAD~1
git status -s
```

```text
Unstaged changes after reset:
M	menu.txt
 M menu.txt
?? bakery.txt
?? notes.txt
```

Without an option, `--mixed` is meant: the content is on the disk, but not in the index. And the third one:

```bash
git add .
git commit -q -m "Sell buns"
git reset --hard HEAD~1
git status -s
ls
```

```text
HEAD is now at 40c1298 Start of the restore example
menu.txt
```

The buns are gone, from all three places. Did you notice? Your `notes.txt` is gone, too. `git add .` had put it into the commit, so it was no longer an untracked file, and `--hard` removed it together with the buns. In a minute, both come back.

```boxes
title What reset sets back to the old commit
row --soft
seg Branch | goes back | orange
seg Index | stays | gray
seg Disk | stays | gray
row --mixed
seg Branch | goes back | orange
seg Index | goes back | orange
seg Disk | stays | gray
row --hard
seg Branch | goes back | orange
seg Index | goes back | orange
seg Disk | goes back | red
```

| You want to | Use |
| --- | --- |
| join the last three commits into one | `git reset --soft HEAD~3`, then `git commit` |
| divide the last commit into several | `git reset HEAD~1`, then `git add` piece by piece |
| throw everything away and be like an older commit | `git reset --hard COMMIT` |

:::danger[`--hard` asks nothing]
Changes that were not committed are overwritten without a question. Files that Git does not track normally stay. But if the older commit has a file with the same name, yours is overwritten, too. Type `git status` before each `--hard`. If it lists something, think. `git stash` puts it aside ([Stash](/programming/git/10-stash-and-worktrees/)). And there is a careful sister: `git reset --keep COMMIT` goes back, too, but keeps your changes that are not committed. If they are in the way, it stops with an error and does nothing.
:::

### The net under the net: the reflog

Was `reset --hard` a mistake? For **commits**, there is a way back. Git keeps a diary of all places where `HEAD` was, the **reflog**:

```bash
git reflog -4
```

```text
40c1298 (HEAD -> main) HEAD@{0}: reset: moving to HEAD~1
bf58f69 HEAD@{1}: commit: Sell buns
40c1298 (HEAD -> main) HEAD@{2}: reset: moving to HEAD~1
5f1691a HEAD@{3}: commit: Sell buns
```

Read it from the bottom up. `HEAD@{1}` is the place where `HEAD` was before the last step, so before the reset. Go back there:

```bash
git reset --hard HEAD@{1}
ls
```

```text
HEAD is now at bf58f69 Sell buns
bakery.txt  menu.txt  notes.txt
```

The buns are back. Normally, Git keeps such entries for 30 days if the commit has no name any more. The page about [recovering lost work](/programming/git/18-recovery/) goes much further. For now, one thing is enough: **after an accident with commits, do nothing more, and look into `git reflog`.** Do not delete the folder, because the diary is inside.

### `git revert`: correct it in public

`revert` calculates the opposite of a commit and saves it as a new commit. It can also be an older one:

```bash
echo "Muffin 2.90" >> menu.txt
git commit -q -am "Sell muffins"
echo "Closed on Sunday" > hours.txt
git add hours.txt
git commit -q -m "Add the opening hours"
git revert --no-edit HEAD~1
```

```text
[main d3db58d] Revert "Sell muffins"
 Date: Mon Mar 2 09:44:00 2026 +0000
 1 file changed, 1 deletion(-)
```

```bash
cat menu.txt hours.txt
git log --oneline -3
```

```text
Coffee 3.50
Tea 2.90
Bun 2.40
Closed on Sunday
d3db58d (HEAD -> main) Revert "Sell muffins"
5a37413 Add the opening hours
e8de3da Sell muffins
```

Only the muffin is gone. The opening hours, which came **later**, are still there. This is the great difference to `reset`: `reset` goes back to a time, and `revert` takes back **one change**.

- If later commits have changed the same lines, Git cannot simply calculate the opposite, and there is a **conflict**. You solve it like every other one ([Conflicts](/programming/git/09-conflicts/)), or stop with `git revert --abort`.
- Several commits at once: see below.
- Taking back a **merge commit** needs `-m 1`. It has a trap, which is explained on the page about [merging](/programming/git/08-merging/).
- You can revert a revert. Then the change is there again.

Write into the message **why** you take it back. "This reverts commit 5a2f..." says only what everybody can see.

<details>
<summary>Take back several commits at once</summary>

Three commits, A, B and C, and none of them was good:

```mermaid
flowchart LR
  A --> B --> C --> C2["revert C"] --> B2["revert B"] --> A2["revert A"]
```

```bash norun
git revert --no-edit A^..C
```

- `A^..C` means "from the parent of A to C". `A..C` would leave out `A` itself.
- Git makes one new commit for each, and begins with the **newest**, as you take plates from a stack from the top. If you name single commits by hand, do the same. Otherwise you get conflicts for nothing.
- With `-n` (`--no-commit`), all of them only go into the index, and you make **one** commit.

</details>

### All in one table

| Situation | Command | Can work be lost? |
| --- | --- | --- |
| Throw away a change in a file | `git restore FILE` | **Yes**, for good |
| Take out of the index | `git restore --staged FILE` | No |
| Wrong message, forgotten file | `git commit --amend` | No, the old commit is in the reflog |
| Open the last commit again | `git reset --soft HEAD~1` | No |
| Throw away commits and changes | `git reset --hard COMMIT` | Commits: 30 days in the reflog. **Uncommitted changes: yes** |
| Take back a shared commit | `git revert COMMIT` | No |
| Delete untracked files | `git clean -fd` | **Yes**, for good |

### And Lena?

She has typed `git restore .`, and two hours of work have disappeared. Which way back is right for her?

1. The change was only on the disk. So from Git's side, it is the red row in the table: gone.
2. **Did she use `git add` in these two hours?** What was once in the index is still in the repository, although no commit has it. The page about [recovering lost work](/programming/git/18-recovery/) shows how to find it.
3. **Is the editor still open?** Ctrl+Z works there, because the editor has its own memory. VS Code also keeps a "Timeline" of each file, with older saved versions.

Lena was lucky: the editor was open, and Ctrl+Z brought back the two hours. Since that day, she commits every half hour, and types `git status` before every command with a dot at the end.

## Worked example

**Problem:** it is Monday. Since the last deployment, the menu screens are empty. The commit "Use the new format" from Friday is the reason. After it, there are two good commits of Lena. Everything is already on the server.

```bash
mkdir ~/screens
cd ~/screens
git init -q
printf '%s\n' "font=20" "format=1" > screen.conf
git add .
git commit -q -m "Add the settings of the screens"
sed -i 's/format=1/format=2/' screen.conf
git commit -q -am "Use the new format"
echo "Harbour: fish soup" > harbour.txt
git add . && git commit -q -m "Add the harbour screen"
echo "Market: open air" > market.txt
git add . && git commit -q -m "Add the market screen"
```

1. **Where is the mistake?** In a commit. **Who has it?** Everybody, because it is on the server. So: `revert`. Amend and reset are out of the question.
2. **Which commit?**

   ```bash
   git log --oneline -- screen.conf
   ```

   ```text
   bbd91a2 Use the new format
   e347572 Add the settings of the screens
   ```

3. **What exactly will be taken back?** Look at it before you do it:

   ```bash
   git show --oneline -U0 :/"new format"
   ```

   ```text
   bbd91a2 Use the new format
   diff --git a/screen.conf b/screen.conf
   index 2aff6b2..81a45c0 100644
   --- a/screen.conf
   +++ b/screen.conf
   @@ -2 +2 @@ font=20
   -format=1
   +format=2
   ```

   One line. No surprise. (`:/TEXT` is the newest commit with this text in its message.)
4. **Take it back, and say why.** In `git revert`, `-m` is no message (it is for merge commits). So change the message with `--amend` afterwards. There, a second `-m` adds a paragraph below the first line. This is allowed, because the new commit is still only on your computer:

   ```bash
   git revert --no-edit :/"new format"
   git commit -q --amend -m "Go back to format 1, the screens stay empty with 2" -m "The screens have software 4.1. Format 2 needs 5.0."
   git log --oneline
   ```

   ```text
   [main 4fb2e03] Revert "Use the new format"
    Date: Mon Mar 2 09:56:00 2026 +0000
    1 file changed, 1 insertion(+), 1 deletion(-)
   2c3eef5 (HEAD -> main) Go back to format 1, the screens stay empty with 2
   b0412a8 Add the market screen
   f3d8cf3 Add the harbour screen
   bbd91a2 Use the new format
   e347572 Add the settings of the screens
   ```

5. **Check:**

   ```bash
   cat screen.conf
   ls
   ```

   ```text
   font=20
   format=1
   harbour.txt  market.txt	 screen.conf
   ```

The screens work again, and the harbour and the market are still there. With `git reset --hard` to the commit before Friday, both would have been lost. And the message says what must happen before somebody tries format 2 again.

## Demo lab

The files are in [`labs/programming/git/05-undo`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/05-undo). The script creates `~/undo-lab`:

```bash
bash ~/learn/labs/programming/git/05-undo/setup.sh
cd ~/undo-lab
git log --oneline
git status -s
```

```text
Created /home/you/undo-lab
30ebe7c (HEAD -> main) Opne until 19
97f930d Raise the coffee price
dc4c955 Add the order list
9a9f018 Add menu and opening hours
 M menu.txt
A  notes.txt
 D order.txt
```

Five accidents have happened. Repair them in this order. Look with `git status` before each step:

1. `order.txt` was deleted on the disk. Bring it back.
2. In `menu.txt`, somebody wrote `Tea ???`. Throw this change away.
3. `notes.txt` is staged. It must not go into a commit, but it must stay on the disk.
4. The newest commit has a typing mistake in its message: "Opne until 19". It should be "Open until 19". Nobody has it yet.
5. The commit "Raise the coffee price" was a mistake: 5.30, and nobody had agreed. The price must be 3.50 again. This commit is already on the server. Take it back in the right way.

Then run `check.sh` in the lab directory. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash
git restore order.txt
git restore menu.txt
git restore --staged notes.txt
git commit -q --amend -m "Open until 19"
git revert --no-edit HEAD~1
bash ~/learn/labs/programming/git/05-undo/check.sh
```

```text
[main 5a4c778] Revert "Raise the coffee price"
 Date: Mon Mar 2 10:15:00 2026 +0000
 1 file changed, 1 insertion(+), 1 deletion(-)
ok     order.txt is back
ok     the tea has its price again
ok     notes.txt is on the disk, but not staged
ok     the typing mistake in the message is gone
ok     the price of the coffee was taken back with a new commit
ok     the opening hours are still 7-19
6 of 6 correct
```

The order matters in one place. If you revert first, "Opne until 19" is no longer the last commit, and `--amend` would change the wrong one.

</details>

## Exercises

**Recall**

1. Which two questions do you ask before you undo something?
2. What do `--soft`, `--mixed` and `--hard` do with the index and the disk?
3. Why does the hash change with `--amend`?

**Apply**

4. Make three small commits, and turn them into one with `git reset --soft`.
5. Bring back only the file `menu.txt` from two commits ago, without touching other files.
6. Run `git reset --hard HEAD~1`, and then get the lost commit back.

**Troubleshoot**

7. After `git restore menu.txt`, the file is not like in the last commit. Why?
8. `git revert HEAD~3` stops and speaks of a conflict. What is the reason, and how do you get out without doing anything?
9. A colleague amended a commit that was already on the server. Now their push is refused. What has happened, and what is the friendly way out?

**Design**

10. In an incident, the last deployment is probably guilty. `revert` or "repair it quickly with a new commit"? Decide with reasons.
11. Write one rule for your team that says when rewriting is allowed.
12. Which command would you put behind the button "Roll back" of your deployment tool, and why?

<details>
<summary>Solutions</summary>

1. Where is the mistake (disk, index, commit)? If it is in a commit: who else has it?
2. `--soft`: both stay. `--mixed`: the index goes back, the disk stays. `--hard`: both go back.
3. Commits never change. `--amend` makes a new one with another content, another message or at least another time, so its hash is different.
4. ```bash
   mkdir ~/three && cd ~/three && git init -q
   for n in 0 1 2 3; do echo "line $n" >> list.txt; git add .; git commit -q -m "Add line $n"; done
   git reset --soft HEAD~3
   git commit -q -m "Add lines 1 to 3"
   git log --oneline
   cat list.txt
   ```

   ```text
   bdf7539 (HEAD -> main) Add lines 1 to 3
   d6ae7a5 Add line 0
   line 0
   line 1
   line 2
   line 3
   ```

5. `git restore --source=HEAD~2 menu.txt`.
6. ```bash
   git reset -q --hard HEAD~1
   git log --oneline
   git reset -q --hard HEAD@{1}
   git log --oneline
   ```

   ```text
   d6ae7a5 (HEAD -> main) Add line 0
   bdf7539 (HEAD -> main) Add lines 1 to 3
   d6ae7a5 Add line 0
   ```

7. It was staged before. `git restore` takes the version from the index. For the last commit, write `git restore --staged --worktree menu.txt`.
8. Later commits have changed the same lines, so Git does not know what the opposite should look like. `git revert --abort` brings everything back to the state before.
9. The server has the old commit, and the colleague has a new one with the same parent. For Git, these are two different lines of history. Friendly: go back to the old commit, and put the improvement into a **new** one. The old one is not in `git log` any more, so look for it in `git reflog`. If the amend was the last step, it is `HEAD@{1}`: `git reset --soft HEAD@{1}`, then `git commit`. A push with force is only possible if surely nobody else has taken the old one.
10. Usually `revert`: it is small, known and quick, and the state after it has already worked once. Search for the real repair without pressure. Against it: if data has already been changed to a new form, the old program may not be able to read it. Then only going forward helps.
11. For example: "Everything that is only on your computer, or on a branch that only you use, may be rewritten. `main` and everything that others build on is only corrected with new commits."
12. Install the last known good **version** again, without any change in Git, because this is the quickest. Then `git revert` on `main`, so that the next deployment does not bring the mistake back.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/05-undo/break.sh
```

```text
Broken. Your repository is /home/you/broken-undo
```

**What Lena reports:** "I wanted to take back one step and typed `git reset --hard HEAD~2`. Now the winter menu is gone, both commits. And I have already made a new commit after it, with the iced tea. Can you bring the winter back? But I need the iced tea, too."

In `~/broken-undo`, `winter.txt` must be back with two lines, and `menu.txt` must have the iced tea. Nothing may be typed again by hand.

<details>
<summary>Hint</summary>

The commits still exist. `git reflog` knows where `HEAD` was before the reset. You do not have to move the branch: it is enough to get **one file** out of the old commit.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-undo
git log --oneline
git reflog
```

```text
d698499 (HEAD -> main) Add iced tea
ffc2804 Add tea
2be8af8 Add the menu
d698499 (HEAD -> main) HEAD@{0}: commit: Add iced tea
ffc2804 HEAD@{1}: reset: moving to HEAD~2
9000da1 HEAD@{2}: commit: Add apple juice to the winter menu
8245a4a HEAD@{3}: commit: Add the winter menu
ffc2804 HEAD@{4}: commit: Add tea
2be8af8 HEAD@{5}: commit (initial): Add the menu
```

The line "commit: Add apple juice to the winter menu" is the last state with the complete winter menu. Take the file out of it:

```bash
git restore --source=HEAD@{2} winter.txt
cat winter.txt menu.txt
git add winter.txt
git commit -q -m "Bring back the winter menu, it was removed by mistake"
git log --oneline
```

```text
Christmas punch 4.50
Hot apple juice 3.90
Coffee 3.50
Tea 2.90
Iced tea 3.40
48ff77b (HEAD -> main) Bring back the winter menu, it was removed by mistake
d698499 Add iced tea
ffc2804 Add tea
2be8af8 Add the menu
```

Moving the branch back with `git reset --hard HEAD@{2}` would have brought back the winter, but thrown away the iced tea. This way, the two old commits become one new one. If you want to have both of them back with their messages, you need `git cherry-pick`, on the page about [rewriting commits](/programming/git/12-rewriting/).

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A bad commit is on the server, and colleagues have it. What do you use?
- `git reset --hard`
- `git commit --amend`
+ `git revert`
! It adds a new commit. Nobody's history changes.

? Which command can destroy work for good?
+ `git restore menu.txt`
- `git restore --staged menu.txt`
- `git revert HEAD`
! The change was never saved, so nothing can bring it back.

? Type the command that changes the message of the last commit to `Add tea`.
= git commit --amend -m "Add tea"
= git commit --amend -m 'Add tea'
! It makes a new commit with a new hash.

? What does `git reset --soft HEAD~1` leave in the index?
- Nothing
+ Everything that the last commit contained
- Only new files
! As if you had not typed `git commit` yet.

? Type the option of `git reset` that also overwrites the files on the disk.
= --hard
! Look at `git status` first.

? You ran `git reset --hard HEAD~1` and regret it. Where do you look?
- In the recycle bin
+ In `git reflog`
- In `git status`
! The commit still exists. `HEAD@{1}` is the place before.

? What is the difference between `reset` and `revert`?
+ `reset` moves the branch to an older commit, `revert` adds a commit with the opposite
- `reset` works for files, `revert` for commits
- There is none
! One goes back to a time, the other one takes back a change.

? `a.txt` is staged, and then changed again. What does `git restore a.txt` do?
- It goes back to the last commit
+ It goes back to the staged version
- It reports an error
! It copies from the index to the disk.

? You forgot a file in the last commit, which nobody has yet. After `git add FILE`, what do you type?
- `git revert --no-edit`
+ `git commit --amend --no-edit`
- `git reset --hard`
! The index comes into the new commit, and the message stays.

? Type the command that takes back the newest commit with a new commit, without opening an editor.
= git revert --no-edit HEAD
= git revert HEAD --no-edit
! Afterwards, you can still improve the message, as long as nobody has it.
```

## Common mistakes

- **`git reset --hard` as the first idea.** It solves the problem and creates a larger one, if there were changes that were not committed.
- **Rewriting shared commits.** Amend and reset are for your own, unshared ones.
- **Deleting the folder and cloning again.** This also deletes the reflog and all commits that are only on your computer.
- **Thinking that `revert` means "go back to this commit".** It takes away what this **one** commit has changed.
- **`git restore .` to "refresh".** The dot means: all files.

## In production

- **Rolling back** in a setup where a tool installs whatever is in the repository (this is called *GitOps*) is a `git revert` on the repository that describes the cluster. The tool sees the new commit and installs the old state. A change by hand in the cluster would be overwritten after some minutes.
- **Databases do not follow.** `revert` brings back the old program, but not the old tables. Teams therefore write changes to tables so that the old program can still work with them.
- **On GitHub**, a merged pull request has a button "Revert". It opens a new pull request with the opposite.
- **Protected branches** refuse a push with force. Turn this on for `main` in every repository, and the story from the top of this page cannot happen.

## Oral questions

1. *`reset` or `revert`?* Strong answer: moves the branch against adds a commit; the question is who has the commit; shared history is only corrected. ([`git revert`: correct it in public](#git-revert-correct-it-in-public))
2. *Explain the three modes of `reset`.* Strong answer: branch, index and disk for each; an example when you use it. ([`git reset`: move the branch back](#git-reset-move-the-branch-back))
3. *What does `--amend` do inside?* Strong answer: a new commit with the same parent, a new hash, the name moves; the old one stays in the reflog. ([`git commit --amend`](#git-commit---amend))
4. *A colleague has lost work with Git. What do you ask first?* Strong answer: was it ever committed or added? Then: do nothing more, do not delete the folder, look into the reflog. ([The net under the net](#the-net-under-the-net-the-reflog))
5. *You must take back a commit from last week, with 20 commits after it. What can go wrong?* Strong answer: conflicts, later commits that need it, data that has already changed; test before you push.

## Cheat sheet

| Task | Command |
| --- | --- |
| Throw away a change (for good) | `git restore FILE` |
| Take out of the index | `git restore --staged FILE` |
| File from an older commit | `git restore --source=COMMIT FILE` |
| New message for the last commit | `git commit --amend -m "TEXT"` |
| Forgotten file | `git add FILE`, `git commit --amend --no-edit` |
| Open the last commit again | `git reset --soft HEAD~1` |
| Open it, with an empty index | `git reset HEAD~1` |
| Set everything back | `git reset --hard COMMIT` |
| Take back a shared commit | `git revert COMMIT` |
| Stop a revert in the middle | `git revert --abort` |
| Where was I? | `git reflog`, then `git reset --hard HEAD@{N}` |

## Primary sources

- [Pro Git: Undoing things](https://git-scm.com/book/en/v2/Git-Basics-Undoing-Things) and [Reset demystified](https://git-scm.com/book/en/v2/Git-Tools-Reset-Demystified)
- [git-restore](https://git-scm.com/docs/git-restore), [git-reset](https://git-scm.com/docs/git-reset), [git-revert](https://git-scm.com/docs/git-revert)
- ["Reset, restore and revert" in the Git manual](https://git-scm.com/docs/git#_reset_restore_and_revert)

```next
Two questions, and you know which way back is right. And your finger waits before `--hard`.
You take back a commit with the message "Stuff". The wrong price goes away, and with it the Nepali greeting, the longer timeout and two other things that everybody liked. They were all in the same commit. How do you save work so that it can be taken back in pieces?
/programming/git/06-good-commits/ | Good commits
```
