---
title: Conflicts
description: Why conflicts happen, how to read the markers, how to solve every kind, and how a team has fewer of them.
sidebar:
  label: Conflicts
  order: 9
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 90 minutes with the lab.*

```story
Milk became more expensive, so Lena raised the coffee to 3.80. The rent went up, so you raised it to 3.70. Now both shall go into one menu.
Git stops and writes `<<<<<<<` into the file. Lena closes the laptop. "I have broken it," she says.
"No," you say. "It has asked us a question. And it is a good one: what does a coffee cost?"
```

```guess
? In a conflict, one side says 3.70 and the other says 3.80. Which answer can be right?
- Only 3.70 or 3.80
- Always the newer one
+ Any answer, also 4.00
! Milk **and** rent went up. Perhaps both raises are needed. Git cannot know this, and it does not guess. A conflict is solved by understanding both reasons, not by choosing a side.
```

## The basics first

### A conflict is a question

Remember the three papers on the table. If only one person has changed a place, the answer is clear. If **both** have changed the **same place** in a different way, there is no rule that could decide. Git then stops, marks the place, and waits for a person.

```cards
yes | No conflict | Two changes in different places. Git takes both
yes | No conflict | The same change on both sides. Git takes it once
question | Conflict | The same lines, or lines directly beside each other, changed in different ways
question | Conflict | One side changed a file, and the other side deleted it
```

Nothing is broken. Nothing is lost. Both versions are safe in their commits. You can stop at any time with `git merge --abort`.

### Make one, and solve it

```bash
mkdir ~/coffee
cd ~/coffee
git init -q
printf '%s\n' "# Blue Cup" "Coffee 3.50" "Tea 2.90" > menu.txt
git add menu.txt
git commit -q -m "Add the menu"
git switch -q -c milk
sed -i 's/Coffee 3.50/Coffee 3.80/' menu.txt
git commit -q -a --author="Lena <lena@example.com>" -m "Raise coffee to 3.80, milk is more expensive"
git switch -q main
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
git commit -q -am "Raise coffee to 3.70, the rent went up"
git merge milk
```

```text
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
Automatic merge failed; fix conflicts and then commit the result.
```

(`--author` writes Lena's name into the commit, because this one is hers.) Read the last two lines again. They say where the problem is and what to do. Look into the file:

```bash
cat menu.txt
```

```text
# Blue Cup
<<<<<<< HEAD
Coffee 3.70
=======
Coffee 3.80
>>>>>>> milk
Tea 2.90
```

```boxes
title How to read the markers
row Above and below
seg # Blue Cup, Tea 2.90 | clear, both sides agree | gray
row From <<<<<<< HEAD to =======
seg Coffee 3.70 | ours: the branch on which you stand | blue
row From ======= to >>>>>>> milk
seg Coffee 3.80 | theirs: the branch that comes in | orange
```

Solving it means: **write the file as it should be, and delete the three marker lines.** Mira decides: 4.00. Open the file in an editor and change it. At the end, it looks like this:

```bash
printf '%s\n' "# Blue Cup" "Coffee 4.00" "Tea 2.90" > menu.txt
cat menu.txt
```

```text
# Blue Cup
Coffee 4.00
Tea 2.90
```

Now tell Git that this file is finished, and complete the merge:

```bash
git add menu.txt
git commit -m "Merge branch 'milk'" -m "Coffee costs 4.00 now: milk and rent both went up. Mira has decided it."
git log --oneline --graph
```

```text
[main 7cf84e1] Merge branch 'milk'
*   7cf84e1 (HEAD -> main) Merge branch 'milk'
|\
| * 36abf25 (milk) Raise coffee to 3.80, milk is more expensive
* | 619fa0d Raise coffee to 3.70, the rent went up
|/
* 9eb55ec Add the menu
```

That is all. Four steps: **read, write, `git add`, `git commit`.** Here, `git add` means "I have solved it". (Type `git commit` without a file name. Otherwise: `cannot do a partial commit during a merge`.) `git merge --continue` does the same as `git commit` here.

:::tip[First visit?]
Learn the four steps, and `git merge --abort` as the emergency exit. Then set `merge.conflictStyle` to `zdiff3`, as described below. It makes the next conflict half as hard.
:::

## Why this matters

A team merged two branches of a firewall configuration. There was a conflict in the list of allowed networks. One side had added a network, and the other side had removed one. The engineer was in a hurry, looked at the two blocks, thought "ours is longer, so it is more complete", and took their own side.

The removed network was back. It belonged to a partner whose contract had ended, because their systems had been broken into. For six weeks, a door was open that somebody had closed on purpose, with a good message in the commit.

The conflict had asked: "Shall this network be there?" The engineer had answered another question: "Which block looks better?" **Before you solve a conflict, you must know what each side wanted.** Git can tell you, if you ask.

## Objectives

After this page you can:

- explain when a conflict appears, and when not
- read the markers, also with the common version in the middle
- find out **why** each side made its change
- solve conflicts of content, of deleted files and of whole files
- stop, begin again, and check the result
- name habits with which a team has fewer conflicts

## Prerequisites

- [Merging](/programming/git/08-merging/): merge base, ours, theirs

## Mental model

```mermaid
flowchart TB
  B["Base: Coffee 3.50"] --> O["Ours: 3.70<br/>rent"]
  B --> T["Theirs: 3.80<br/>milk"]
  O --> Q{"Both different<br/>from the base,<br/>and from each other?"}
  T --> Q
  Q -->|yes| C["A person decides"]
  Q -->|no| A["Git decides"]
```

Do not ask "which side wins?" Ask: **"What did ours want? What did theirs want? How does the file look if both wishes come true?"** Often, the right answer stands on neither side.

## In depth

### See the base, too: `zdiff3`

The markers show you two versions. But you have learned that you need **three** to understand what has happened. Git can show it. Turn this on once, for always. Then go back to the state before the merge, and make the same conflict once more:

```bash
git config --global merge.conflictStyle zdiff3
git reset -q --hard HEAD~1
git merge milk > /dev/null
cat menu.txt
```

```text
# Blue Cup
<<<<<<< HEAD
Coffee 3.70
||||||| 9eb55ec
Coffee 3.50
=======
Coffee 3.80
>>>>>>> milk
Tea 2.90
```

Between `|||||||` and `=======` stands the common version. (`9eb55ec` is the hash of the common commit, "Add the menu".) Now you can see what each side **did**: ours went from 3.50 to 3.70, so plus 20 cents. Theirs from 3.50 to 3.80, so plus 30. Both together: 4.00. Without the base, you would have seen only two numbers.

(`diff3` is an older form of the same thing. `zdiff3` also moves lines that are equal on both sides out of the block, so it stays smaller.)

### Where am I?

During a merge with conflicts, `git status` is your map:

```bash
git status
```

```text
On branch main
You have unmerged paths.
  (fix conflicts and run "git commit")
  (use "git merge --abort" to abort the merge)

Unmerged paths:
  (use "git add <file>..." to mark resolution)
	both modified:   menu.txt

no changes added to commit (use "git add" and/or "git commit -a")
```

"Unmerged paths" are the open questions. "both modified" is the kind of the conflict. If ten files are affected, nine may be under "Changes to be committed", because Git could solve them alone. Do not touch those. In a script, `git diff --name-only --diff-filter=U` prints only the names of the open files (`U` for unmerged).

In the index, Git keeps all three versions of an open file. You can look at each of them:

```bash
git show :1:menu.txt | grep Coffee
git show :2:menu.txt | grep Coffee
git show :3:menu.txt | grep Coffee
```

```text
Coffee 3.50
Coffee 3.70
Coffee 3.80
```

| Number | Version |
| --- | --- |
| `:1:` | Base |
| `:2:` | Ours |
| `:3:` | Theirs |

### Why did they do that?

The most important command in a conflict is one that few people know. It shows only the commits, on both sides, that have changed the files in question:

```bash
git log --merge --format='%h %an, %s'
```

```text
619fa0d You, Raise coffee to 3.70, the rent went up
36abf25 Lena, Raise coffee to 3.80, milk is more expensive
```

With `-p`, you also see their changes. Now you have the two reasons, and not only the two numbers. If you still do not know what is right, **ask the author**. A question of one minute is cheaper than an open door for six weeks.

### Four ways to solve it

**1. By hand,** as above. The normal case.

**2. One whole side.** For a file where only one of them can be right, such as an image, a generated file or a lock file:

```bash
git checkout --theirs menu.txt
cat menu.txt
```

```text
Updated 1 path from the index
# Blue Cup
Coffee 3.80
Tea 2.90
```

`--ours` takes the other side. (`git restore --theirs menu.txt` is the same.) It takes the **complete file** of this side, also in the places without a conflict. For lock files, take one side, and let the tool make the file again.

**3. Start this file again.** You have made a mess of it, and want the markers back:

```bash
git checkout --merge menu.txt
grep -c '<<<<<<<' menu.txt
```

```text
Recreated 1 merge conflict
1
```

**4. With a tool.** VS Code shows buttons above each conflict:

| Button | Takes |
| --- | --- |
| "Accept Current Change" | Ours |
| "Accept Incoming Change" | Theirs |
| "Accept Both Changes" | Both blocks, one below the other. Rarely right: here, two coffees would stand on the menu |

Also where both lines are needed, look at the **order**. In the rules of a firewall, the first one that fits often wins.

`git mergetool` opens a program with three or four windows. They have their own names:

```cards
clock | BASE | The common version from before
laptop | LOCAL | Ours
bell | REMOTE | Theirs. This is not the server!
file | MERGED | The result that you write
```

It leaves a copy with the markers behind, `menu.txt.orig`. Do not commit it. `git config --global mergetool.keepBackup false` turns it off.

:::note[`-X ours` and `-s ours`]
`git merge -X ours trial` merges normally, and takes our side only where there is a **conflict**. `git merge -s ours trial` takes **nothing** at all from `trial`, and only writes down that it was merged. One letter, a huge difference. Both answer a question without reading it, so use them only if you know for sure. A good use of `-s ours`: an old branch was replaced by something else and shall count as merged, so that nobody brings it in again.
:::

### Check before you commit

Forgotten markers in a file are a classic. Let us make this mistake on purpose. Somebody has solved the conflict in the editor, but one marker line is still there:

```bash
printf '%s\n' "# Blue Cup" "Coffee 3.80" "Tea 2.90" "=======" > menu.txt
git diff --check
```

```text
menu.txt:4: leftover conflict marker
```

`git diff --check` finds leftover markers, and spaces at the end of a line. It compares the disk with the index, so use it **before** `git add`. After that, it needs `--cached`: `git diff --cached --check`. If something is found, the command ends with an exit code other than 0. So it fits into a script or a [hook](/programming/git/27-hooks/).

Now write the file as it should be, and look at the result compared with **both** sides:

```bash
printf '%s\n' "# Blue Cup" "Coffee 4.00" "Tea 2.90" > menu.txt
git diff
```

```text
diff --cc menu.txt
index de51d63,dd7f0b7..0000000
--- a/menu.txt
+++ b/menu.txt
@@@ -1,3 -1,3 +1,3 @@@
  # Blue Cup
- Coffee 3.70
 -Coffee 3.80
++Coffee 4.00
  Tea 2.90
```

This is a **combined diff**, with two columns of signs at the left. The first compares the result with ours, the second with theirs:

| Signs | Meaning |
| --- | --- |
| `-` in the first column | Ours had this line, the result does not |
| `-` in the second column | Theirs had this line, the result does not |
| `+` in the first column only | Ours did not have it. It came from theirs |
| `+` in the second column only | Theirs did not have it. It came from ours |
| `++` | **Neither** side had it: you have written it now |

So `++` lines are your own decisions, and you should be able to explain each of them.

The lines above it are as in every diff, only for two old versions:

- `diff --cc`: "combined".
- `index de51d63,dd7f0b7..0000000`: the content of ours, of theirs, and of the result. The result is not stored yet, so it has only zeros.
- `@@@ -1,3 -1,3 +1,3 @@@`: the place in ours, in theirs, and in the result.

To search in **all** tracked files, also after the commit, there is `git grep`. `-n` prints the line numbers, and `^` is the beginning of the line:

```bash norun
git grep -n '^<<<<<<< '
```

No output means: no markers left.

```bash
git add menu.txt
git commit -q -m "Merge branch 'milk'" -m "Coffee costs 4.00: milk and rent both went up."
```

Then run the tests, as after every merge.

### One side has deleted the file

```bash
echo "Iced tea 3.40" > summer.txt
git add . && git commit -q -m "Add the summer menu"
git switch -q -c july
echo "Lemonade 3.20" >> summer.txt
git commit -q -am "Add lemonade"
git switch -q main
git rm -q summer.txt
git commit -q -m "Remove the summer menu, it is October"
git merge july
```

```text
CONFLICT (modify/delete): summer.txt deleted in HEAD and modified in july.  Version july of summer.txt left in tree.
Automatic merge failed; fix conflicts and then commit the result.
```

(`left in tree`: the version of `july` lies in your folder, to look at.)

There are no markers, because there is nothing to put them into. The question is: shall the file live or not?

- It lives: `git add summer.txt`.
- It stays deleted: `git rm summer.txt`.

```bash
git rm -q summer.txt
git commit -q -m "Merge branch 'july'" -m "The summer menu stays removed until May."
git status -s
```

If the file was **renamed** on one side, Git normally notices it and puts the change into the file with the new name. If it did not, you see "deleted by us" and must bring the change into the new file by hand.

### All kinds in one table

| `git status` says | What happened | What you do |
| --- | --- | --- |
| both modified (`UU` in `git status -s`) | Both changed the same lines | Write the right version, `git add` |
| both added (`AA`) | Both created a file with this name | The same. Perhaps give one of them another name |
| deleted by us (`DU`) | We deleted it, they changed it | `git add` (keep) or `git rm` (delete) |
| deleted by them (`UD`) | They deleted it, we changed it | The same |
| both modified, for an image or another binary file | Git cannot put markers into it. Your folder has **our** version, complete | `git checkout --ours` or `--theirs`, then `git add` |

<details>
<summary>Rare kinds: renamed folders, two new names, a file against a folder</summary>

**A folder was renamed.** The branch `tidy-up` has renamed `lib` to `src`, and on `main`, somebody has added `lib/new.txt`. Git thinks along:

```text title="Example"
CONFLICT (file location): lib/new.txt added in HEAD inside a directory that was renamed in tidy-up, suggesting it should perhaps be moved to src/new.txt.
```

The file is already in the new folder. Git only wants you to agree: `git add src/new.txt`. Then look whether something still uses the old path. (The new file should not go along? Move it back, `git add` it there, and `git rm --cached` the other name.) 

**One file, two new names.** Both sides have renamed the same file, but differently. You see three lines: the old name is "both deleted", and each new name is "added". Keep one with `git add`, and take the others out with `git rm`.

**A file and a folder with the same name:** `CONFLICT (file/directory)`. On one side, `cfg` is a file, on the other a folder. Both cannot exist. Git keeps the folder and puts the file beside it, as `cfg~HEAD` (or `cfg~BRANCH`, if the file came from the other branch). First mark it as solved, then give it a good name:

```bash norun
git add cfg~HEAD
git mv cfg~HEAD cfg.old
git commit
```

</details>

### Have fewer conflicts

A conflict is not bad luck. It follows from how people work:

```bars
title How the common places of two branches grow (a drawing, not a measurement)
One day old | 6 | hardly any | green
One week old | 25 | some | blue
Four weeks old | 80 | a whole afternoon | red
```

- **Small branches with a short life.** This helps more than everything else together.
- **Bring the news from `main` into your branch often.** Five small questions are easier than one large one.
- **Do not format whole files** in a branch that also does something else.
- **Divide large files.** If ten people work in one file with 3,000 lines, they meet each other all the time.
- **In lists, one entry per line,** in alphabetical order. Then two new entries rarely land in the same place. Many languages allow a comma after the last entry, so the last line does not change either.
- **Talk to each other.** "I am rebuilding the menu today" costs one line in the chat.
- **A conflict that belongs to several teams?** A half-finished merge cannot be pushed, it lies on one computer only. So sit down together, or make the merge on a branch of its own, where each team then corrects its files with normal commits. Test, and only then bring it to `main`.

If you must solve the **same** conflict several times, `git rerere` remembers the answer. See [Diff and merge inside](/programming/git/25-merge-engine/).

### Look into an old merge

Later, somebody asks: "What was decided by hand in this merge?" `git show --remerge-diff` answers it. Git does the merge once more in its memory, with all conflicts, and shows the difference between this and what the person has saved. (`HEAD~3` is the merge of `milk`, three commits before the present one.)

```bash
git show --remerge-diff --format=%s HEAD~3
```

```text
Merge branch 'milk'

diff --git a/menu.txt b/menu.txt
remerge CONFLICT (content): Merge conflict in menu.txt
index 0fa8135..53aa503 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,9 +1,3 @@
 # Blue Cup
-<<<<<<< 619fa0d (Raise coffee to 3.70, the rent went up)
-Coffee 3.70
-||||||| 9eb55ec
-Coffee 3.50
-=======
-Coffee 3.80
->>>>>>> 36abf25 (Raise coffee to 3.80, milk is more expensive)
+Coffee 4.00
 Tea 2.90
```

Everything with `-` is what Git would have left for a person: the markers and both versions. The `+` line is what the person wrote. (Git repeats the merge without your branches. So at the markers stand the two commits, with hash and message, instead of `HEAD` and `milk`.) If a merge has no such output, nobody has decided anything by hand. If you see that somebody has simply thrown away one side, you have found the place where a change was lost.

<details>
<summary>For later: why a lost change is hard to find</summary>

Why such a special option? Because the ordinary commands show less than you expect from a merge:

| Command | What it shows for a merge commit |
| --- | --- |
| `git show MERGE` | Only places that differ from **both** parents. After a merge without conflicts, this is usually nothing (two changes that lie very close together can still appear) |
| `git log -p` | Nothing, for any merge |
| `git diff MERGE^1 MERGE`, or `git show -m MERGE` | Everything that the merge has brought. `-m` shows it once per parent |
| `git show --remerge-diff MERGE` | Only what a person has decided |

There is a second trap in the search. `git log -- menu.txt` tidies up the history: if the merge has taken the file completely from one side, Git follows only this side and does not mention the other one. So exactly the commit whose change was **lost** does not appear! `--full-history` shows it:

```bash norun
git log --oneline --full-history -- menu.txt
git log -p --remerge-diff --merges -- menu.txt
```

The second command shows the decisions in all merges that touched this file.

</details>

## Worked example

**Problem:** the merge of `delivery` from the last page. Two neighbouring lines, both sides have changed one of them.

```bash
mkdir ~/web2
cd ~/web2
git init -q
printf '%s\n' "name: shop" "port: 8080" "delivery: false" > shop.yaml
git add . && git commit -q -m "Add the web shop"
git switch -q -c delivery
sed -i 's/delivery: false/delivery: true/' shop.yaml
git commit -q -am "Switch delivery on"
git switch -q main
sed -i 's/port: 8080/port: 8443/' shop.yaml
git commit -q -am "Use port 8443, the browser wants HTTPS"
git merge delivery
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
||||||| 45cd8e2
port: 8080
delivery: false
=======
port: 8080
delivery: true
>>>>>>> delivery
```

1. **What did ours want?** Compare the first block with the middle: the port went from 8080 to 8443. Delivery was not touched.
2. **What did theirs want?** Compare the last block with the middle: delivery went from false to true. The port was not touched.
3. **Do the two wishes contradict each other?** No. They only stand beside each other, and Git is careful with neighbours. So both come true. Notice that **neither** of the two blocks is the right answer. "Accept Current" would lose the delivery, and "Accept Incoming" would lose the port.
4. **Write it:**

   ```bash
   printf '%s\n' "name: shop" "port: 8443" "delivery: true" > shop.yaml
   git diff --check
   git diff
   ```

   ```text
   diff --cc shop.yaml
   index 8575e7a,89e3694..0000000
   --- a/shop.yaml
   +++ b/shop.yaml
   @@@ -1,3 -1,3 +1,3 @@@
     name: shop
    -port: 8080
    +port: 8443
   - delivery: false
   + delivery: true
   ```

   Look at the columns. The delivery has its signs in the **first** column: compared with **ours**, this line is different. So it came from theirs. The port has its signs in the **second** column: different from theirs, so it came from ours. No `++`, so nothing here is new. That fits: we have only put two decisions together.
5. **Finish and test:**

   ```bash
   git add shop.yaml
   git commit -q --no-edit
   git log --oneline -1
   ```

   ```text
   73f3df4 (HEAD -> main) Merge branch 'delivery'
   ```

   Then start the shop, and look at the port and at the delivery.

## Demo lab

The files are in [`labs/programming/git/09-conflicts`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/09-conflicts). The script creates `~/conflict-lab`:

```bash
bash ~/learn/labs/programming/git/09-conflicts/setup.sh
cd ~/conflict-lab
git log --oneline --graph --all
```

```text
Created /home/you/conflict-lab
* 674fb51 (HEAD -> main) Remove the summer menu, it is October
* 584b9ec Close at 19, people come after work
* 6b5b79e Raise coffee to 3.70, the rent went up
| * 122e520 (autumn) Add lemonade to the summer menu
| * 2ff9f89 Open at 8, nobody comes at 7
| * 6677023 Raise coffee to 3.80, milk is more expensive
|/
* 398dbab Add menu, hours and summer menu
```

Merge `autumn` into `main`. There will be three conflicts in three files:

1. **Coffee:** both raises are justified. The price must be 4.00.
2. **Opening hours:** find out with `git log --merge` what each side wanted. Then write the line in which both wishes come true.
3. **Summer menu:** it is October.
4. Before `git add`: `git diff --check`. (After `git add`, it finds nothing any more. Then use `git diff --cached --check`.) Before you commit: no open file in `git status`.
5. Write a message with a body that explains the decisions.
6. Run `check.sh`. Expected: `7 of 7 correct`.

Before you begin, practise the emergency exit once: start the merge, look at it, run `git merge --abort`, and see that everything is as before.

<details>
<summary>Solution</summary>

```bash
git merge autumn
git log --merge --format='%h %s'
```

```text
Auto-merging hours.txt
CONFLICT (content): Merge conflict in hours.txt
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
CONFLICT (modify/delete): summer.txt deleted in HEAD and modified in autumn.  Version autumn of summer.txt left in tree.
Automatic merge failed; fix conflicts and then commit the result.
674fb51 Remove the summer menu, it is October
584b9ec Close at 19, people come after work
6b5b79e Raise coffee to 3.70, the rent went up
122e520 Add lemonade to the summer menu
2ff9f89 Open at 8, nobody comes at 7
6677023 Raise coffee to 3.80, milk is more expensive
```

One side wanted to open **later**, at 8. The other one wanted to close **later**, at 19. So: 8 to 19.

```bash
printf '%s\n' "# Blue Cup" "Coffee 4.00" "Tea 2.90" "Cocoa 3.90" "Cake 3.80" "Bun 2.40" "Water 2.00" > menu.txt
echo "Monday 8-19" > hours.txt
git add menu.txt hours.txt
git rm -q summer.txt
git diff --cached --check
git commit -q -m "Merge branch 'autumn'" -m "Coffee 4.00: milk and rent. Open from 8 to 19: both changes.
The summer menu stays removed."
bash ~/learn/labs/programming/git/09-conflicts/check.sh
```

```text
ok     autumn is merged into main
ok     no conflict markers are left
ok     coffee costs 4.00, and the rest of the menu is complete
ok     open from 8 to 19
ok     the summer menu is gone
ok     the merge commit explains the decisions
ok     nothing is left
7 of 7 correct
```

</details>

## Exercises

Where a repository is needed, work in the one of the demo lab.

**Recall**

1. What stands between `<<<<<<<` and `=======`, and what between `=======` and `>>>>>>>`?
2. What does `git add` mean during a conflict?
3. Name two cases in which both sides have changed the same file and there is **no** conflict.

**Apply**

4. Produce a conflict of the kind "both added", and solve it so that both contents are in the file.
5. Print the version of the merge base for a file with a conflict, without solving it.
6. In a conflict with five files, you want "theirs" for the lock file and to solve the rest by hand. Which commands?

**Troubleshoot**

7. The web server does not start after a merge: `unknown directive "<<<<<<<"`. What has happened, and which command would have shown it?
8. `git commit` says: `error: Committing is not possible because you have unmerged files.` What is missing?
9. After a merge, the change of a colleague is gone, although there was a merge commit. How can this happen, and how do you prove it?

**Design**

10. Three teams keep all their firewall rules in one file with 4,000 lines, and there are conflicts every day. What do you change?
11. Would you let a program solve all conflicts automatically with "the newer one wins"? Give an example of the damage.
12. Write a rule of two sentences: who solves the conflict, the author of the branch or the owner of `main`?

<details>
<summary>Solutions</summary>

1. Ours: the version of the branch on which you stand. Theirs: the version that comes in. With `zdiff3`, the base stands in between, after `|||||||`.
2. "This file is solved." Git does not check whether this is true.
3. Different places in the file; or exactly the same change on both sides.
4. ```bash
   git switch -q -c a && echo "from a" > new.txt && git add . && git commit -q -m "Add from a"
   git switch -q main && echo "from main" > new.txt && git add . && git commit -q -m "Add from main"
   git merge a > /dev/null
   git status -s
   printf '%s\n' "from main" "from a" > new.txt
   git add new.txt && git commit -q --no-edit
   cat new.txt
   ```

   ```text
   AA new.txt
   from main
   from a
   ```

   `AA` in the short status means "both added".
5. `git show :1:FILE`.
6. `git checkout --theirs package-lock.json`, `git add package-lock.json`. The others: edit, then `git add`. Better still, let the package manager write the lock file again at the end.
7. A file was committed with its markers. `git diff --check` before the commit finds them. A test in the pipeline, too: `git grep -n '^<<<<<<< '`.
8. At least one file is still open. `git status` lists it under "Unmerged paths". Solve it and run `git add`.
9. Somebody took "ours" for the whole file. Compare the merge with its two parents: `git show --remerge-diff MERGE` shows what the person has changed by hand, compared with an automatic merge.
10. Divide the file, for example one per team or service, one rule per line, sorted. Then the teams rarely meet. In addition: small changes that are merged on the same day.
11. No. A removed network, a closed port, a corrected price: an older, deliberate change would be lost if somebody only touched the line later for another reason. Time says nothing about the intention.
12. For example: "The author of the branch brings in `main` and solves the conflicts there, because they know their own change. If they do not understand the other side, they ask its author, and do not guess."

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/09-conflicts/break.sh
```

```text
Broken. Your repository is /home/you/broken-conflict
```

**What the web shop reports:** `shop.conf, line 2: unknown word "<<<<<<<"`. Lena says: "I merged the branch `fast`. Git wanted `git add`, so I did `git add`."

Work in `~/broken-conflict`. Nobody else has the commit yet. Lena wanted to answer faster (10 seconds). You wanted to wait longer, for the harbour (60). Mira says: "The harbour is more important, 60." At the end, `main` has a correct merge commit.

<details>
<summary>Hint</summary>

The merge commit is bad, and nobody has it. Go back to the state before it, and merge again.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-conflict
git status -s
git grep -nE '^<<<<<<<|^>>>>>>>'
git reset -q --hard HEAD~1
git merge fast
```

```text
shop.conf:2:<<<<<<< HEAD
shop.conf:8:>>>>>>> fast
Auto-merging shop.conf
CONFLICT (content): Merge conflict in shop.conf
Automatic merge failed; fix conflicts and then commit the result.
```

`git grep` searches in tracked files. Now solve it properly. Ours has two changes, the 60 and a new line `retries`:

```bash
printf '%s\n' "name=shop" "timeout=60" "port=8080" "retries=3" > shop.conf
git diff --check
git add shop.conf
git commit -q -m "Merge branch 'fast'" -m "The timeout stays at 60, the harbour needs it. Decided by Mira."
git grep -c '<<<<<<<' || echo "no markers left"
git log --oneline --graph
```

```text
no markers left
*   eda6790 (HEAD -> main) Merge branch 'fast'
|\
| * ebde470 (fast) Answer faster
* | e640112 Wait longer for the harbour
|/
* 3526b97 Add the settings
```

If others had the bad commit already, you would leave it there and repair the file with a new commit.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? When does a conflict appear?
- Whenever both sides have changed the same file
+ If both sides have changed the same or neighbouring lines in different ways
- If two people work at the same time
! Different places in one file are no problem.

? What stands directly under `<<<<<<< HEAD`?
+ The version of the branch on which you stand
- The version that comes in
- The common version
! "Ours". The other side stands after `=======`.

? Type the command that stops the merge and brings back the state before.
= git merge --abort
! Nothing is lost: both versions are in their commits.

? You have solved a file. Type the first word after `git` in the command that tells Git so.
= add
! `git add FILE`. For a deleted file, `git rm`.

? What does the block after `|||||||` show with `zdiff3`?
- The newest version
+ The common version before both changes
- The proposal of Git
! With it, you see what each side has done, not only what it has.

? Which command shows the commits of both sides that led to the conflict?
- `git log --all`
+ `git log --merge`
- `git blame --merge`
! With `-p`, also their changes.

? What does `git checkout --theirs a.lock` do in a conflict?
- It takes their side only in the marked places
+ It takes their complete file
- It deletes the file
! Also in places without a conflict.

? Type the command that finds forgotten markers before the commit.
= git diff --check
= git diff --check HEAD
! It also finds spaces at the end of lines.

? What reduces conflicts the most?
- A better merge tool
- More branches
+ Small branches that are merged quickly
! The less time, the fewer common places.

? One side says 10, the other says 60, the base says 30. What is right?
- 60, it is larger
- 35, the middle
+ That depends on why each side has changed it
! Read the messages, or ask the authors.
```

## Common mistakes

- **`git add .` and `git commit` without reading.** Git believes you, and the markers are in the commit.
- **Always taking your own side.** The change of the other person is gone, silently, and the merge commit looks innocent.
- **"Accept Both" as a habit.** Two coffees on the menu, or a function defined twice.
- **Solving and improving at the same time.** Do not put other changes into a merge commit. Nobody looks for them there.
- **Panic.** `git merge --abort`, coffee, and again.

## In production

- **`git show --remerge-diff MERGE`** shows what a person has decided by hand in a merge. It is the best way to review a merge commit.
- **On GitHub**, simple conflicts can be solved in the browser. This makes a merge commit **from `main` into your branch**. Nobody has run the tests on it locally, so wait for the pipeline.
- **Lock files:** configure Git so that it does not merge them line by line, and let the package manager write them again. See [Configuration and attributes](/programming/git/26-configuration/).
- **Changes to databases:** two branches both create the file `0042_...sql`. Git sees two different names and no conflict. In the evening, two changes with the number 42 run. Many teams use timestamps instead of numbers.

## Oral questions

1. *Explain how you solve a conflict.* Strong answer: look at all three versions, find out the intention with `git log --merge`, write the result, check, `add`, test. ([Why did they do that?](#why-did-they-do-that))
2. *Why does `zdiff3` help?* Strong answer: it shows the base, so you see what each side did; an example. ([See the base, too](#see-the-base-too-zdiff3))
3. *What is the difference between `-X ours` and `-s ours`?* Strong answer: only conflicts against everything; when each is allowed. ([Four ways to solve it](#four-ways-to-solve-it))
4. *How do you reduce conflicts in a team?* Strong answer: short branches, frequent integration, divided files, formatting apart, talking. ([Have fewer conflicts](#have-fewer-conflicts))
5. *A change was lost in a merge. How do you find it?* Strong answer: `git show --remerge-diff`, compare with both parents, then bring the change back with a new commit. ([In production](#in-production))

## Cheat sheet

| Task | Command |
| --- | --- |
| What is open? | `git status` |
| Show the base in the markers | `git config --global merge.conflictStyle zdiff3` |
| Why? | `git log --merge -p` |
| Base, ours, theirs | `git show :1:FILE`, `:2:`, `:3:` |
| Take one whole side | `git checkout --ours FILE`, `--theirs` |
| Markers back | `git checkout --merge FILE` |
| Solved | `git add FILE`, or `git rm FILE` |
| Check | `git diff --check`, `git diff` |
| Finish | `git commit`, or `git merge --continue` |
| Stop | `git merge --abort` |
| What was decided by hand? | `git show --remerge-diff MERGE` |

## Primary sources

- [Pro Git: Basic merge conflicts](https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging#_basic_merge_conflicts) and [Advanced merging](https://git-scm.com/book/en/v2/Git-Tools-Advanced-Merging)
- [git-merge: how conflicts are presented](https://git-scm.com/docs/git-merge#_how_conflicts_are_presented)
- [git-diff: combined diff format](https://git-scm.com/docs/git-diff#_combined_diff_format)

```next
A conflict is a question for you now, and you know how to find the right answer.
Lena is in the middle of the autumn menu. Twelve changed lines, nothing finished. The phone rings: the opening hours at the airport are wrong, passengers stand in front of a closed door, **now**. She cannot commit. She does not want to lose anything. What does she do with the half-finished work?
/programming/git/10-stash-and-worktrees/ | Stash and worktrees
```
