---
title: Diff and merge inside
description: How Git finds differences, guesses renames, joins three versions, and remembers solved conflicts, and when a clean merge is still wrong.
sidebar:
  label: Diff and merge inside
  order: 25
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
Ben has given the menu a new name and a new look. Lena has raised the price of the soup, in the old file. Both have done everything right.
`git merge`: `CONFLICT (modify/delete): prices.txt deleted`.
"I haven't deleted anything!", says Ben. And he is right. Git does not know that he renamed it. Git never knows that. It **guesses**. Usually so well that nobody notices.
```

```guess
? How does Git store that a file was renamed?
- As a note in the commit
- As a link from the old name to the new one
+ Not at all
! It compares the two states later and concludes: this new file looks very much like that deleted one.
```

## The basics first

### What a diff is

Git has two states and wants to show how one becomes the other. It looks for the **longest common part**: as many lines as possible that occur in both, in the same order. Everything else is `-` or `+`.

```boxes
title From old to new
row Old
seg Coffee | stays | gray
seg Tea | goes | red
seg Cocoa | stays | gray
row New
seg Coffee | stays | gray
seg Water | comes | green
seg Cocoa | stays | gray
```

This is a **calculation**, not a memory. Git did not watch you typing. If there are several equally short ways, it chooses one, and sometimes this is not the way a human being would describe it.

### What a merge is

For a merge, two versions are not enough. If Mira's list says 3.70 and yours says 3.50: who has changed it? Only with the **common ancestor** is it clear. So Git always looks at three:

| Ancestor | Ours | Theirs | Result |
| --- | --- | --- | --- |
| 3.50 | 3.50 | 3.70 | **3.70**: only they changed it |
| 3.50 | 3.60 | 3.50 | **3.60**: only we changed it |
| 3.50 | 3.60 | 3.60 | **3.60**: both did the same |
| 3.50 | 3.60 | 3.70 | **Conflict**: a human being must decide |

This table is the whole secret. Git applies it to each area of lines, and before that, to whole files. You know this from [Merging](/programming/git/08-merging/). On this page, you look at the places where it gets difficult.

:::tip[First visit?]
The table above is enough for the everyday work. Read [A clean merge can be wrong](#a-clean-merge-can-be-wrong) as well. It protects you from the worst surprise.
:::

## Why this matters

Two people work on the web shop. One writes into `rules.txt`: "Minimum order: 20 euros". On the same day, the other one writes into `coupons.txt`: "New guests get a free delivery, from 12 euros on".

Different files. No conflict. Git says `Merge made by the 'ort' strategy`, and is satisfied. In the evening, a new guest orders for 15 euros, and the shop says both "yes" and "no". The first question is: "Is there a bug in Git?"

No. Git joins **lines**. It has no idea of what they mean. "No conflict" means only: nobody has changed the same place. Whether the result makes sense, a test must say. Who understands this no longer trusts the wrong thing.

## Objectives

After this page you can:

- explain how a diff is calculated, and choose a better algorithm if it is hard to read
- say how rename detection works, and help it when it fails
- join three versions by hand with the table
- let Git try out a merge without touching anything
- let Git remember solved conflicts, with `rerere`
- choose the right driver for special files

## Prerequisites

- [Merging](/programming/git/08-merging/), [Conflicts](/programming/git/09-conflicts/)
- [Blobs, trees and commits](/programming/git/22-objects/)

## Mental model

```mermaid
flowchart TB
  B["1. Find the common ancestor<br/>merge-base"] --> R["2. Compare the trees,<br/>find renames"]
  R --> F{"3. For each file:<br/>who has changed it?"}
  F -->|"only one side"| T["take this side"]
  F -->|"both"| L{"4. For each area<br/>of lines: who?"}
  L -->|"only one side,<br/>or both the same"| T2["take it"]
  L -->|"both, differently"| C["conflict"]
```

The most work is done in step 3, and it is cheap: if the hash of a file or a whole folder is the same on two sides, Git does not even look inside. So a merge of 50,000 files is fast.

## In depth

### Four ways to calculate a diff

```bash
mkdir ~/engine
cd ~/engine
git init -q
cat > till.sh <<'EOT'
add() {
  total=$((total + $1))
}

print() {
  echo "$total"
}
EOT
git add . && git commit -q -m "Add the till"
cat > till.sh <<'EOT'
add() {
  total=$((total + $1))
}

remove() {
  total=$((total - $1))
}

print() {
  echo "$total"
}
EOT
git diff --diff-algorithm=myers | tail -n +6
```

(`tail -n +6`, with a plus, prints **from** line 6 on. So it leaves out the five header lines.)

```text
   total=$((total + $1))
 }

+remove() {
+  total=$((total - $1))
+}
+
 print() {
   echo "$total"
 }
```

| Algorithm | Idea | When |
| --- | --- | --- |
| `myers` | The shortest way. The default | Nearly always good and fast |
| `minimal` | Tries even harder for the shortest one | Rarely needed |
| `patience` | First looks for lines that occur only **once** in both, and holds on to them | Moved blocks, many lines that are only `}` |
| `histogram` | Like `patience`, but better with rare lines. The merge uses it | Often the most readable for code |

Here is the difference on a real example. Somebody has only **moved** the function `refund` below `tip`:

```bash
mkdir /tmp/two
printf '%s\n' 'refund() {' '  if [ -n "$1" ]; then' '    remove "$1"' '  fi' '}' '' 'tip() {' '  if [ -n "$1" ]; then' '    add "$1"' '  fi' '  check' '}' > /tmp/two/old.sh
printf '%s\n' 'tip() {' '  if [ -n "$1" ]; then' '    add "$1"' '  fi' '  check' '}' '' 'refund() {' '  if [ -n "$1" ]; then' '    remove "$1"' '  fi' '}' > /tmp/two/new.sh
git diff --no-index --diff-algorithm=myers /tmp/two/old.sh /tmp/two/new.sh | tail -n +6
```

```text
-refund() {
+tip() {
   if [ -n "$1" ]; then
-    remove "$1"
+    add "$1"
   fi
+  check
 }

-tip() {
+refund() {
   if [ -n "$1" ]; then
-    add "$1"
+    remove "$1"
   fi
-  check
 }
```

Correct, and hard to read: it looks as if both functions had been rewritten, because `myers` holds on to the lines that are equal everywhere, such as `fi` and `}`. The same with `histogram`:

```bash
git diff --no-index --histogram /tmp/two/old.sh /tmp/two/new.sh | tail -n +6
```

```text
-refund() {
-  if [ -n "$1" ]; then
-    remove "$1"
-  fi
-}
-
 tip() {
   if [ -n "$1" ]; then
     add "$1"
   fi
   check
 }
+
+refund() {
+  if [ -n "$1" ]; then
+    remove "$1"
+  fi
+}
```

Now you see what happened: a block went away at the top, and came again at the bottom. (`--no-index` compares two files that are not in a repository.)

If a diff looks confused, try another one before you doubt yourself: `git diff --histogram`. For always: `git config --global diff.algorithm histogram`.

Two more helpers for people:

```bash
sed -i 's/echo "$total"/echo "Total: $total"/' till.sh
git diff --word-diff --unified=0 | tail -2
git diff --stat
```

```text
@@ -6 +10 @@ print() {
  echo [-"$total"-]{+"Total: $total"+}
 till.sh | 6 +++++-
 1 file changed, 5 insertions(+), 1 deletion(-)
```

`--word-diff` compares words instead of lines: `{+...+}` is new, `[-...-]` is gone. And `git diff --color-moved` paints lines that were only moved in another colour. This is a great help in a review: moved lines have to be read only once.

### Renames: a guess with a number

At the comparison, some names have disappeared, and others are new. If two of them have the **same hash**, it was a pure renaming, sure and free of charge. Otherwise, Git compares the contents and calculates a similarity. From 50 percent on, it says: renamed.

```bash
git add . && git commit -q -m "Extend the till"
git mv till.sh cashier.sh
echo '# end' >> cashier.sh
git add .
git diff --staged --stat
git diff --staged --name-status
```

```text
 till.sh => cashier.sh | 1 +
 1 file changed, 1 insertion(+)
R094	till.sh	cashier.sh
```

`R` stands for *renamed*, the number is the similarity in percent. `-M80%` changes the limit, `--no-renames` turns the detection off. `-C` also looks for copies. It only looks among the files that were changed in the same commit. `-C -C` looks at all files, which takes long in a large project.

What follows from this for you:

- **Rename in its own commit,** without changing the content. Then the similarity is 100 percent, and `git log --follow` and `blame` work for ever, because they go from commit to commit. A **merge** is different. It compares only the common ancestor with the two ends. If the file was strongly rewritten in a later commit, it still does not recognise it.
- With very many renamed files, Git gives up at some point and says so: `rename detection was skipped`. Then raise `merge.renameLimit`. This one is for merges. For a `diff` or `show`, it is called `diff.renameLimit`, or the option `-l9000`.

### The common ancestor

```bash
git commit -q -m "New name"
git switch -q -c lena HEAD~1
echo "Lena's note" > note.txt
git add . && git commit -q -m "Add a note"
git merge-base main lena
git log --oneline --graph --all
```

```text
6c30185354c49dd6abf6ffb34f635daca13c070f
* 416c2ec (HEAD -> lena) Add a note
| * e3e123e (main) New name
|/
* 6c30185 Extend the till
* 994de88 Add the till
```

`git merge-base` prints the last commit that both have in common. All that follows depends on it. After a squash, for example, there is **no** connection. So the ancestor is too old, and you get conflicts with yourself.

Sometimes, there are **two** last common ancestors. This happens if two branches were merged into each other crosswise: `main` took in the work of `lena`, and at nearly the same time, `lena` took in the work of `main`:

```mermaid
flowchart RL
  A["A"] --> S["start"]
  B["B"] --> S
  M1["main takes in B"] --> A
  M1 --> B
  M2["lena takes in A"] --> B
  M2 --> A
  main(["main"]) -.-> M1
  lena(["lena"]) -.-> M2
```

`main` and `lena` both contain A **and** B, and neither of the two is older than the other. So which one is the common beginning? Git makes one out of both. The strategy `ort` first merges these ancestors with each other, and takes the result as the basis. For this reason, there is an "r" in its name: *recursive*. (`ort` stands for "Ostensibly Recursive's Twin". The old one was called `recursive`.)

If the two ancestors do not fit together themselves, and you have turned on `zdiff3` ([Conflicts](/programming/git/09-conflicts/)), you see markers **inside** the middle part, with the names `Temporary merge branch 1` and `2`. This looks terrible, but nothing is broken. Decide only from ours and theirs, and delete all markers, also the inner ones.

### Strategies and options: `-s` and `-X`

`-s` chooses the **strategy**, the whole way of merging. `-X` gives an **option** to the normal strategy.

| Strategy or option | Meaning |
| --- | --- |
| `ort` | The default for two branches |
| `octopus` | For more than two at the same time, only without conflicts |
| `-s ours` | Take **only** our state, but note the merge. The other work is thrown away completely |
| `-X ours`, `-X theirs` | Join normally, and only in **conflicts** take one side |
| `-X ignore-space-change` | Changes in spaces are no conflict |
| `-X find-renames=30%` | Another limit for renames |

Two of them look nearly the same, and are something completely different:

```boxes
title The other branch brings three things. What is left?
row -X ours
seg new file | comes in | green
seg changed line | comes in | green
seg disputed line | ours wins | orange
row -s ours
seg new file | thrown away | red
seg changed line | thrown away | red
seg disputed line | thrown away | red
```

In both cases, Git notes the merge as done.

### Trying it out without touching anything

```bash
git merge-tree --write-tree main lena
git merge-tree --write-tree main lena > /dev/null && echo "would work"
git status -s
```

```text
5f87bb6aa735f2b51a17da8d2b988980ffba78ef
would work
```

`git merge-tree` does the whole merge only in the archive and prints the hash of the resulting tree. (`--write-tree` means: do the merge, and write the result into the archive.) Your folder and index are not touched. This is how websites know whether the green button may be shown.

With a conflict, it looks like this. The lab has two branches that do not fit together:

```bash
bash ~/learn/labs/programming/git/25-merge-engine/setup.sh
cd ~/engine-lab
git merge-tree --write-tree main summer
echo "exit code: $?"
```

```text
Created /home/you/engine-lab
ed950bd8623b22812cecc77d3560208c0fe4c9a6
100644 391a1411007af3d452359fa33a683edcf96f856b 1	CHANGES.md
100644 af906060593236f33682fb85f6256bede0eea532 2	CHANGES.md
100644 0b1b54fa81b319e1e062afd96603ec6efd282961 3	CHANGES.md
100644 f816a00710f091736e60ae1ca401e4ba8a34eb8e 1	menu.txt
100644 6f610e2b3a5ba7fda4899c82dd3017d947f98ef2 2	menu.txt
100644 6c60337c84fa439796d9839acb43fe039bc12fab 3	menu.txt

Auto-merging CHANGES.md
CONFLICT (content): Merge conflict in CHANGES.md
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
exit code: 1
```

First the hash of a tree in which the files have markers. Then each file with a conflict, once for each stage that you know from [Conflicts](/programming/git/09-conflicts/): 1 is the common ancestor, 2 is `main`, 3 is `summer`. Then the messages, and the exit code 1. In a script, the exit code is enough.

### A clean merge can be wrong

Two more people, and a program this time. One renames a function, the other one uses it by its old name:

```bash
mkdir ~/meaning
cd ~/meaning
git init -q
printf 'price() { echo 370; }\n' > prices.sh
printf 'source ./prices.sh\necho "Coffee: $(price)"\n' > menu.sh
git add . && git commit -q -m "Add prices"
git switch -q -c rename
sed -i 's/price()/net_price()/' prices.sh
sed -i 's/(price)/(net_price)/' menu.sh
git commit -q -am "Rename price to net_price"
git switch -q main
printf 'source ./prices.sh\necho "Today only: $(price)"\n' > offer.sh
git add . && git commit -q -m "Add an offer"
git merge -q --no-edit rename
git status -s
bash menu.sh
bash offer.sh
```

```text
Coffee: 370
offer.sh: line 2: price: command not found
Today only:
```

No conflict, no message, and `offer.sh` is broken. This is called a **semantic conflict**. No tool that compares lines can see it. Three things help:

1. Tests on the **merged** state, not only on the branch. A merge queue does this: [Pull requests](/programming/git/15-pull-requests/#keep-the-branch-up-to-date).
2. Short branches, so that there is less time for it.
3. Announcing large renamings, or doing them in two steps: first both names, later remove the old one.

### Solve it once: `rerere`

You rebase a long branch every week, and solve the same conflict each time. `rerere` stands for *reuse recorded resolution*: Git remembers how you solved it.

```bash
cd ~/engine-lab
git config rerere.enabled true
echo 'CHANGES.md merge=union' > .gitattributes
git add . && git commit -q -m "Join the list of changes automatically"
git merge summer
```

```text
Auto-merging CHANGES.md
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
Recorded preimage for 'menu.txt'
Automatic merge failed; fix conflicts and then commit the result.
```

`Recorded preimage` means: "I have remembered this conflict." Now solve it, and then throw the merge away, as if you were only practising:

```bash
printf 'Coffee 3.65\nTea 3.10\n' > menu.txt
git add menu.txt
git commit -q -m "Merge the summer prices"
git reset -q --hard HEAD~1
git merge summer
cat menu.txt
```

```text
Recorded resolution for 'menu.txt'.
Auto-merging CHANGES.md
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
Resolved 'menu.txt' using previous resolution.
Automatic merge failed; fix conflicts and then commit the result.
Coffee 3.65
Tea 3.10
```

`Resolved 'menu.txt' using previous resolution.` The same conflict came again, and Git has put in 3.65 by itself. It still stops, so that you can look at it. After `git add` and `git commit`, it is done.

What you should know about this memory:

| Question | Answer |
| --- | --- |
| Where is it? | In `.git/rr-cache`, only on your computer |
| How does it recognise a conflict? | By its text, not by the name of the file. So a solution also appears in **another** file with the same lines |
| Where does it help? | In merge and rebase, and from one to the other |
| Where not? | With binary files and deleted files |
| It has learned a wrong solution? | `git rerere forget menu.txt` |
| Turn it on for all repositories? | `git config --global rerere.enabled true` |

:::caution[Read each solution before `git add`]
There is also `rerere.autoupdate true`, which does the `git add` for you. Leave it off. Otherwise the conflict looks solved, and a wrong solution goes into the commit without a look.
:::

### Special files: merge drivers

Did you notice that `CHANGES.md` had no conflict, although both wrote a line at the same place? This is the work of the line in `.gitattributes`:

| Attribute | Effect |
| --- | --- |
| `merge=union` | Take both sides, without a question. For lists in which the order hardly matters |
| `merge=binary`, or `-merge` | Never join line by line, always a conflict. For generated files |
| `merge=NAME` | A program of your own, set with `git config merge.NAME.driver`. It gets three files: `%O` (base), `%A` (ours), `%B` (theirs). It writes the result into `%A`, and ends with another code than 0 if there is a conflict |
| `conflict-marker-size=32` | Longer markers, for texts that contain `=======` themselves |
| `-diff` | Do not show a diff, only "binary files differ" |

**"For this file, always keep our version."** Many people write `config.yaml merge=ours` into `.gitattributes`, and it has no effect. There is no built-in driver `ours`. Each clone must define it once:

```bash norun
git config merge.ours.driver true
```

`true` is a program that does nothing and is always successful. So our version stays as it is. Without this line, Git merges as always, and you get the conflict. And notice: the driver is only asked if **both** sides have changed the file. If only they have changed it, their version comes in.

For encrypted files, take `-merge`. (SOPS and Ansible Vault are tools that keep passwords encrypted in files.) Joining them line by line makes rubbish. Decrypt both versions outside the repository, join the readable text, encrypt it again, `git add`.

`union` is dangerous for everything with a structure: with JSON or YAML, you easily get a broken file without any conflict. For `package-lock.json` and similar lock files, the right way is: take one side, and let the package manager make it anew.

## Worked example

**Problem:** Lena and Ben. The script builds exactly their situation. Before looking at the solution: which step of the mental model fails here?

```bash
bash ~/learn/labs/programming/git/25-merge-engine/break.sh
cd ~/broken-rename
git merge lena
git status -s
```

```text
Broken. The repository is /home/you/broken-rename, Lena's branch is lena
CONFLICT (modify/delete): prices.txt deleted in HEAD and modified in lena.  Version lena of prices.txt left in tree.
Automatic merge failed; fix conflicts and then commit the result.
DU prices.txt
```

1. **Read the message.** `modify/delete`: "deleted by us, changed by them". Git has not recognised the renaming, so step 2 has failed. `DU` means the same in short: the first letter is our side (D, deleted), the second is their side (U, changed and not solved). `UD` is the other way round, `UU` means that both have changed the file, and `AA` that both have created it.
2. **Go back,** and ask Git how similar the files are. The limit is 50 percent:

   ```bash
   git merge --abort
   git diff --name-status $(git merge-base main lena) main
   git diff --name-status -M30% $(git merge-base main lena) main
   ```

   ```text
   A	menu.txt
   D	prices.txt
   R034	prices.txt	menu.txt
   ```

   With 30 percent, there is an `R`. Ben had renamed the file **and** rewritten most of the lines, in one commit.

3. **Tell the merge** to use this limit:

   ```bash
   git merge -q --no-edit -X find-renames=30% lena
   grep Soup menu.txt
   ls
   ```

   ```text
   Auto-merging menu.txt
   Soup 6.50
   menu.txt
   ```

   The soup costs 6.50, in the file with the new name. Lena's change has moved along, although she never knew of `menu.txt`.

4. **For the future:** two commits, first `git mv`, then the new look, keep `git log --follow` and `git blame` working. But this conflict would come all the same, because a merge compares only the common ancestor with the two ends. What helps here: Lena merges the pure renaming into her branch **before** the new look comes.

## Demo lab

The files are in [`labs/programming/git/25-merge-engine`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/25-merge-engine). If you have followed the page, `~/engine-lab` stands in the middle of the repeated merge. Then steps 4 to 6 are missing.

1. Run `setup.sh`. Turn on `rerere` in this repository.
2. `CHANGES.md` should always take both sides. Commit this rule on `main`.
3. Merge `summer`. The coffee should cost `3.65`. Commit, go back with `reset --hard HEAD~1`, merge again, and check that Git knows the solution.
4. Finish the merge.
5. Something new: does the memory also help in a **rebase**? Make a branch `replay` from `summer`, and rebase it on `main` as it was before the merge (`main^1`). Is the solution there already?
6. Run `check.sh`. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

Steps 1 to 3, if you begin with a new lab:

```bash norun
cd ~
bash ~/learn/labs/programming/git/25-merge-engine/teardown.sh
bash ~/learn/labs/programming/git/25-merge-engine/setup.sh
cd ~/engine-lab
git config rerere.enabled true
echo 'CHANGES.md merge=union' > .gitattributes
git add . && git commit -q -m "Join the list of changes automatically"
git merge summer
printf 'Coffee 3.65\nTea 3.10\n' > menu.txt
git add menu.txt && git commit -q -m "Merge the summer prices"
git reset -q --hard HEAD~1
git merge summer
```

From here on, also if you have followed the page:

```bash
cd ~/engine-lab
git add menu.txt
git commit -q -m "Merge the summer prices"
cat CHANGES.md
find .git/rr-cache -type f | sed 's/[0-9a-f]\{40\}/HASH/'
git switch -q -c replay summer
git rebase main^1 2>&1 | grep -v hint
cat menu.txt
git add menu.txt
GIT_EDITOR=true git rebase --continue
bash ~/learn/labs/programming/git/25-merge-engine/check.sh
```

```text
# Changes

- The menu exists
- New price for coffee
- Summer price for coffee
.git/rr-cache/HASH/thisimage
.git/rr-cache/HASH/preimage
.git/rr-cache/HASH/postimage
Auto-merging CHANGES.md
Auto-merging menu.txt
CONFLICT (content): Merge conflict in menu.txt
error: could not apply ffaa742... Summer price
Resolved 'menu.txt' using previous resolution.
Could not apply ffaa742... # Summer price
Coffee 3.65
Tea 3.10
[detached HEAD b027e0a] Summer price
 2 files changed, 2 insertions(+), 1 deletion(-)
Successfully rebased and updated refs/heads/replay.
ok     rerere is turned on
ok     rerere knows a solution
ok     CHANGES.md has the merge driver union
ok     both changes are in CHANGES.md
ok     the coffee costs 3.65
ok     summer is merged into main
ok     replay stands on the new main, with the remembered solution
7 of 7 correct
```

`preimage` is the conflict as you saw it the first time, `postimage` is your solution, and `thisimage` is the conflict as it came the last time.

And in the rebase: `Resolved 'menu.txt' using previous resolution`. The two sides are swapped there, but `rerere` recognises the conflict all the same.

</details>

## Exercises

**Recall**

1. Why does a merge need three versions?
2. From which similarity on does Git speak of a renaming?
3. What does `rerere` do?

**Apply**

4. Find out whether `feature` could be merged into `main` without a conflict, without changing anything.
5. Show the differences between two versions of a text, word by word.
6. Merge a branch, and take the version of the other side in all conflicts.

**Troubleshoot**

7. After a merge, everything of your colleague's work is missing, but the graph shows the merge. Which option was used?
8. A merge without conflicts, and the program does not start. How do you explain it to somebody who believes that Git is to blame?
9. `git log --follow menu.txt` ends at the commit "New name and new look". Why?

**Design**

10. For which of these files would you set `merge=union`: `CHANGES.md`, `package.json`, a list of words, a Terraform file?
11. A formatter is to be introduced, which changes nearly all lines. How do you spare the people with open branches?
12. Why does Git not simply store renamings in the commit? Name an advantage and a disadvantage of guessing.

<details>
<summary>Solutions</summary>

1. With only two, one sees that they differ, but not who has changed something. The ancestor shows it.
2. From 50 percent.
3. It remembers how you solved a conflict, and applies the solution when the same conflict comes again.
4. `git merge-tree --write-tree main feature`, then look at the exit code.
5. `git diff --word-diff A B`
6. `git merge -X theirs BRANCH`
7. `-s ours`. The merge is noted, the content of the other side was ignored. Undo: `git reset --hard ORIG_HEAD`, if it was your last step and nobody has it. If it is already public, a revert does not help, because this merge has changed nothing. Bring the commits over again: `git cherry-pick MERGE^1..MERGE^2`, where `MERGE` is the hash of the merge.
8. Git joins areas of lines that do not touch each other. It does not know that one half uses a name that the other half has changed. This needs a test on the joined state.
9. The commit has renamed and strongly changed it, so the similarity was less than 50 percent. For Git, it is a new file.
10. `CHANGES.md` and the list of words. With `package.json` and Terraform, the result could be invalid.
11. Announce it, and let small branches go in first. The change in its own commit, made by a program, without anything else. In open branches: run the formatter there, too, before the merge. Write the hash into `.git-blame-ignore-revs`.
12. Advantage: it also works if people rename without telling Git, and it can be improved afterwards for the whole history. Disadvantage: it can be wrong, and with many files it takes time.

</details>

## Break-fix scenario

Time limit: 15 minutes. You have already used the script `break.sh` in the worked example. Here is a second one:

```bash
bash ~/learn/labs/programming/git/25-merge-engine/break-quiet.sh
```

```text
Broken. The repository is /home/you/quiet
```

**What Mira reports:** "The summer hours are merged, I can see it in the graph. But we still close at six, and the note about the terrace is missing. If I merge again, it says `Already up to date`!"

Nothing was pushed yet. Work in `~/quiet`: find out what has happened, and repair it. We want to open at 7 **and** close at 20.

<details>
<summary>Solution</summary>

```bash
cd ~/quiet
cat hours.conf
ls
git log --oneline --graph
git diff --stat HEAD~1 HEAD
```

```text
open=7
close=18
hours.conf
*   a3bffb4 (HEAD -> main) Merge branch 'summer'
|\
| * 2139821 (summer) Open longer in summer
* | 26a3052 Open earlier
|/
* 3e2273b Add the hours
```

The merge has changed **nothing** compared with `main` before (no output). This is the trace of `-s ours`: the connection was noted, the work was thrown away. For Git, `summer` is done, so `Already up to date`.

Back to before the merge, and again, this time properly:

```bash
git reset -q --hard HEAD~1
git merge summer
```

```text
Auto-merging hours.conf
CONFLICT (content): Merge conflict in hours.conf
Automatic merge failed; fix conflicts and then commit the result.
```

A real conflict, because the two lines are neighbours. You decide:

```bash
printf 'open=7\nclose=20\n' > hours.conf
git add hours.conf
git commit -q -m "Merge the summer hours"
cat hours.conf
ls
```

```text
open=7
close=20
hours.conf  terrace.txt
```

Somebody had wanted to "avoid the conflict". `-s ours` does avoid it, by ignoring the question.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? The ancestor says 3.50, ours says 3.50, theirs says 3.70. What is the result?
- 3.50
+ 3.70
- A conflict
! Only one side has changed it.

? How does Git recognise a renaming?
- From the command `git mv`
+ By comparing contents of disappeared and new files
- From a note in the commit
! `git mv` is only a short form for renaming and adding.

? What does "no conflict" guarantee?
- That the program works
+ Only that nobody has changed the same place
- That the tests pass
! Semantic conflicts remain invisible.

? Type the command that prints the last common commit of `main` and `lena`.
= git merge-base main lena
= git merge-base lena main
! Everything in the merge depends on it.

? What is the difference between `-s ours` and `-X ours`?
- None
+ `-s ours` ignores the other side completely, `-X ours` only in conflicts
- `-X ours` is only for binary files
! Mixing them up throws work away.

? Type the setting that makes Git remember solved conflicts.
~ rerere.enabled
! `git config --global rerere.enabled true`

? For which file is `merge=union` suitable?
+ A list of changes
- A JSON file
- A program
! Both sides are taken, the structure is not checked.

? How should you rename a file and rewrite it?
- In one commit
+ In two: first rename, then rewrite
- Delete it and make a new one
! Then the similarity is 100 percent.

? Which command tries out a merge without touching the folder?
- `git merge --no-commit`
+ `git merge-tree --write-tree`
- `git diff`
! It works only in the archive.

? A diff looks confused, with many `}` in the wrong place. What can help?
- `git gc`
+ `git diff --histogram`
- `git reset`
! Another way of calculating, the same result.
```

## Common mistakes

- **Trusting a clean merge** without tests.
- **Resolving with `-X theirs`** because it is late. You will not see which lines you have thrown away.
- **Moving and changing in one commit.** This costs you the history of the file.
- **Being annoyed about "wrong" diffs.** Every diff that leads from A to B is right. Some are only easier to read.

## In production

- **Structured files:** for notebooks there is `nbdime`. For programs, there are tools that know the grammar of the language: `difftastic` shows differences, and `mergiraf` joins not lines, but parts of the program.
- **Generated files** (lock files, compiled code) belong either not in Git, or they are made anew after each merge. Never join them by hand.
- **Merge commits can hide something:** "evil merge" is the name for a merge that contains changes that are in neither side. `git show --remerge-diff HASH` repeats the merge and shows only what a person has done differently. It is easily overlooked, because `git log -p` shows **no** changes at all for merge commits. And `git show HASH` alone shows only places that differ from **both** parents. If it prints nothing, every place came from one of the two, but one side may have been thrown away. `git log -p --remerge-diff --merges` goes through all of them.

## Oral questions

1. *How does a three-way merge work?* Strong answer: common ancestor, table, first files then lines; conflict only if both differently. ([What a merge is](#what-a-merge-is))
2. *How does Git handle renamed files?* Strong answer: nothing stored, similarity from 50 percent, consequences for commits, `find-renames`. ([Renames](#renames-a-guess-with-a-number))
3. *Can a merge without conflicts be wrong?* Strong answer: yes, with an example; tests on the joined state, merge queue. ([A clean merge can be wrong](#a-clean-merge-can-be-wrong))
4. *What is `rerere`, and when is it useful?* Strong answer: remembers solutions; long branches, repeated rebases; only local. ([Solve it once](#solve-it-once-rerere))
5. *`-s ours` or `-X ours`?* Strong answer: ignore everything against decide disputes; danger. ([The common ancestor](#the-common-ancestor))

## Cheat sheet

| Task | Command |
| --- | --- |
| More readable diff | `git diff --histogram`, `--word-diff`, `--color-moved` |
| Renames with another limit | `git diff -M30%`, `git merge -X find-renames=30%` |
| Common ancestor | `git merge-base A B` |
| Try a merge | `git merge-tree --write-tree A B` |
| Remember solutions | `git config --global rerere.enabled true` |
| Forget a wrong one | `git rerere forget FILE` |
| Take both sides, for one file | `.gitattributes`: `CHANGES.md merge=union` |
| What did the person do in the merge? | `git show --remerge-diff HASH` |

## Primary sources

- [git-merge](https://git-scm.com/docs/git-merge), chapter "Merge strategies", and [git-diff](https://git-scm.com/docs/git-diff)
- [Pro Git: Advanced merging](https://git-scm.com/book/en/v2/Git-Tools-Advanced-Merging) and [Rerere](https://git-scm.com/book/en/v2/Git-Tools-Rerere)
- [git-merge-tree](https://git-scm.com/docs/git-merge-tree), [gitattributes](https://git-scm.com/docs/gitattributes)

```next
You can explain how a merge decides, and why a merge without a conflict can still be wrong.
You have seen everything: boxes, signs, packs, and the table with four lines that joins the work of millions of people. There is no magic left in Git. Lena thinks that this is a pity, but only for a moment. Then a letter comes. The Blue Cup is taking over a second company: 30 people, 60 repositories, Windows and Mac, their own rules, and nobody knows them. Mira asks: "How do we make sure that everybody does it right, without you standing beside them?"
/programming/git/26-configuration/ | Configuration and attributes
```
