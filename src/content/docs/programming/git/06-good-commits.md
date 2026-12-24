---
title: Good commits
description: One purpose per commit, git add -p to divide a file, and messages that still help in two years.
sidebar:
  label: Good commits
  order: 6
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
In the cellar of the station branch, Lena finds an old laptop. A label is on it: "TOM. DO NOT THROW AWAY." In the home directory, there is a folder `recipes`, and in it a `.git`.
The last commit has a message of only five words: "Remove bun recipe. Sorry, Mira."
Mira turns pale. "My grandmother's cinnamon buns," she says. "For two years, I thought that I had lost it." She looks at you. "**Why** did he delete it?" The message does not say.
```

```guess
? What is the most important thing in a commit message?
- Which files were changed
- The date and the name
+ Why the change was made
! Git already knows the files, the lines, the date and the name. Only the reason is in nobody's file. If it is not in the message, it is lost as soon as the author forgets it.
```

## The basics first

### One commit, one purpose

Imagine a toolbox in which somebody has glued all the tools together. You can carry it, but you cannot take out one screwdriver. A commit with five changes is like this. You cannot take back one of them, check one of them, or explain it in one sentence.

```scene
title One hour of work, as one commit or as three
w person 5,0.7 "One hour" "three things done"
g parcel 50,0 "Stuff" "one commit"
a parcel 40,1.4 "Spelling"
b parcel 68,1.4 "Early stop"
c parcel 97,1.4 "Show the average"
step All in one commit. Is the average wrong? Then the other two must go as well, if you take it back. | w>g "git add ." red | hi g
step Three commits. Each has one purpose and one sentence. | w>a "" green ; w>b "" green ; w>c "" green | hi a,b,c
step Now you can take back only the last one. Nobody misses anything else. | w>c "git revert" orange | hi c
```

A simple test: **describe the commit in one sentence without the word "and".** If you need "and", it is probably two commits. The usual name for such a commit with one complete purpose is *atomic commit*.

### A message in two parts

```bash
mkdir ~/till
cd ~/till
git init -q
echo "timeout=30" > till.conf
git add till.conf
git commit -q -m "Add the settings of the till"
echo "timeout=90" > till.conf
git commit -q -am "Wait 90 seconds for the card reader" -m "The reader at the harbour is connected by mobile radio and
needs up to 70 seconds in bad weather. With 30 seconds, the
till gave up, and guests paid twice."
git log -1
```

```text
commit 9f5dd8d2b420217741f3444b26f0297eccc4f429 (HEAD -> main)
Author: You <you@example.com>
Date:   Mon Mar 2 09:07:00 2026 +0000

    Wait 90 seconds for the card reader

    The reader at the harbour is connected by mobile radio and
    needs up to 70 seconds in bad weather. With 30 seconds, the
    till gave up, and guests paid twice.
```

The first `-m` is the **subject**, a headline. The second one is the **body**, the explanation. Between them is an empty line. `git log --oneline` shows only the subject.

Imagine that you find `timeout=90` in two years. "That is much too long, I will set it to 30." Now you know why this would be a bad idea. The diff shows 30 and 90. It cannot show the harbour, the rain, and the guests who paid twice.

:::tip[First visit?]
Learn the test with "and", and the form "subject, empty line, why". Try `git add -p` once in the lab. With a little practice, it becomes your normal way to add.
:::

## Why this matters

A bank had a rule in its firewall that allowed one old address everything. An auditor asked why. The commit was from four years ago, and its message was "fw changes". It contained 340 lines, among them the rule. The author had left.

Nobody dared to delete it. Two people searched for a week. At the end, they removed it on a Sunday night, with four colleagues on call. Nothing happened. The address had belonged to a test server that had been switched off years ago.

One sentence would have been enough: "Allow the test server until the migration in May." Writing it would have taken 20 seconds.

## Objectives

After this page you can:

- divide one hour of mixed work into commits with one purpose each
- stage only a part of a file with `git add -p`
- write a subject and a body that answer "why?"
- check that each commit works by itself
- divide a commit that is too large

## Prerequisites

- [Working directory, index and commits](/programming/git/02-three-places/): hunks, `git diff --staged`
- [Undoing changes](/programming/git/05-undo/): `git reset HEAD~1`, `--amend`

## Mental model

```mermaid
flowchart LR
  W["One untidy hour<br/>on the disk"] -->|"git add -p"| I["Only one purpose<br/>in the index"]
  I -->|"git diff --staged"| L["Read it"]
  L -->|"git commit"| C["One clean commit"]
  C -->|"the rest"| W
```

Write commits for a reader, not as a diary. The diary says: "Tuesday, went on." The reader is a colleague in an incident at night, or you in two years. This person asks three questions: **What** does this commit do? **Why?** Can I take it back **alone**?

So your work and your commits may have a different order. You are allowed to work in chaos. You only must not **save** the chaos.

## In depth

### How large is a good commit?

| Too small | Good | Too large |
| --- | --- | --- |
| A commit that does not work without the next one | One repaired bug, with its test | "Work of this week" |
| "Save", "again", "forgot a comma" | A new option, with its documentation | A repair, and the whole file formatted new |
| | Renaming one thing in 30 files | A renaming together with changes in the logic |

The number of lines does not decide. A renaming in 30 files is **one** purpose. Two lines in one file can be two.

What belongs together: a change and its test, an option and its line in the documentation. What does not belong together: formatting and logic. If 400 lines are moved by two spaces, nobody sees the one line in which the timeout has changed.

### Divide one file: `git add -p`

Here is a script with three changes that have nothing to do with each other:

```bash
cat > clean.sh <<'EOT'
#!/bin/bash
# Deletes old reprots
dir="$1"

if [ ! -d "$dir" ]; then
  echo "no such directory"
fi

count=$(ls "$dir" | wc -l)
echo "$count files"

find "$dir" -name '*.txt' -mtime +30 -print
echo "done"
EOT
git add clean.sh
git commit -q -m "Add a script that lists old reports"
sed -i -e 's/reprots/reports/' -e 's/^  echo "no such directory"/  echo "no such directory" >\&2\n  exit 1/' -e 's/+30/+90/' clean.sh
git diff
```

```text
diff --git a/clean.sh b/clean.sh
index c0bd0dd..61dab87 100644
--- a/clean.sh
+++ b/clean.sh
@@ -1,13 +1,14 @@
 #!/bin/bash
-# Deletes old reprots
+# Deletes old reports
 dir="$1"

 if [ ! -d "$dir" ]; then
-  echo "no such directory"
+  echo "no such directory" >&2
+  exit 1
 fi

 count=$(ls "$dir" | wc -l)
 echo "$count files"

-find "$dir" -name '*.txt' -mtime +30 -print
+find "$dir" -name '*.txt' -mtime +90 -print
 echo "done"
```

One spelling mistake, one repaired bug (the script went on although the directory did not exist), one new number (90 instead of 30 days). Three purposes, one file. `git add clean.sh` would take all of it. With `-p` ("patch"), Git asks for each hunk:

```text title="Example run"
(1/1) Stage this hunk [y,n,q,a,d,s,e,p,P,?]?
```

| Key | Meaning |
| --- | --- |
| `y`, `n` | Yes, stage this hunk; no |
| `s` | **Split** it into smaller ones. This works if there is an unchanged line between the changes |
| `e` | **Edit** the hunk by hand, if it cannot be split (see below) |
| `q` | Quit. What you have staged so far stays staged |
| `a`, `d` | This hunk and all others in this file; or none of them |
| `j`, `k` | Leave this one undecided, go to the next or the previous one. Only shown if there are several |
| `/` | Search for a hunk with a certain text |
| `p`, `P` | Print this hunk again; `P` in the pager |
| `J`, `K`, `g` | Walk through the hunks without an answer: next, previous, go to a certain one |
| `?` | Explain all keys |

The three changes are so close together that Git shows them as one hunk. So we type `s` to split it, then `y` for the spelling, then `n` twice for the rest. This is how the dialog looks. The letter at the end of each question is what you type:

```text title="Example run"
(1/1) Stage this hunk [y,n,q,a,d,s,e,p,P,?]? s
Split into 3 hunks.
@@ -1,5 +1,5 @@
 #!/bin/bash
-# Deletes old reprots
+# Deletes old reports
 dir="$1"

 if [ ! -d "$dir" ]; then
(1/3) Stage this hunk [y,n,q,a,d,k,K,j,J,g,/,e,p,P,?]? y
@@ -3,9 +3,10 @@
 dir="$1"

 if [ ! -d "$dir" ]; then
-  echo "no such directory"
+  echo "no such directory" >&2
+  exit 1
 fi

 count=$(ls "$dir" | wc -l)
 echo "$count files"

(2/3) Stage this hunk [y,n,q,a,d,k,K,j,J,g,/,e,p,P,?]? n
@@ -7,7 +8,7 @@
 fi

 count=$(ls "$dir" | wc -l)
 echo "$count files"

-find "$dir" -name '*.txt' -mtime +30 -print
+find "$dir" -name '*.txt' -mtime +90 -print
 echo "done"
(3/3) Stage this hunk [y,n,q,a,d,K,J,g,/,e,p,P,?]? n
```

Always look at the lines **above** the question. The question is about them, and `(2/3)` says: the second of three.

In the next block, `printf` types the same four keys for us, so that you can copy it. If you do it by hand, simply type `git add -p clean.sh` and answer.

```bash
printf 's\ny\nn\nn\n' | git add -p clean.sh > /dev/null
git diff --staged -U0
```

```text
diff --git a/clean.sh b/clean.sh
index c0bd0dd..b875e02 100644
--- a/clean.sh
+++ b/clean.sh
@@ -2 +2 @@
-# Deletes old reprots
+# Deletes old reports
```

Only the spelling is in the index. Commit it, and go on with the next purpose:

```bash
git commit -q -m "Correct a spelling mistake"
printf 's\ny\nn\n' | git add -p clean.sh > /dev/null
git diff --staged -U0
```

```text
diff --git a/clean.sh b/clean.sh
index b875e02..468ae45 100644
--- a/clean.sh
+++ b/clean.sh
@@ -6 +6,2 @@ if [ ! -d "$dir" ]; then
-  echo "no such directory"
+  echo "no such directory" >&2
+  exit 1
```

```bash
git commit -q -m "Stop if the directory does not exist" -m "The script printed the message and went on, so every following
command reported an error, too, and the exit code was 0."
git commit -q -am "Keep reports for 90 days" -m "The tax office may ask for the last quarter."
git log --oneline -4
```

```text
850e1ae (HEAD -> main) Keep reports for 90 days
70d7752 Stop if the directory does not exist
85e54df Correct a spelling mistake
ebefe28 Add a script that lists old reports
```

Three commits from one untidy file.

- `e` opens the hunk in your editor. You need it if two changes stand in **neighbouring** lines, because `s` cannot separate those. Git shows all old lines first, then all new ones. Three rules are enough, see the picture: move the `+` line that you keep up to its `-` line, turn the `-` of the other pair into a space, and delete its `+` line. Without the first one, the lines change places in your commit, and nobody warns you. Save and close. Your file on the disk stays as it is. If the result does not fit, Git asks again, and nothing is broken.
- New files are untracked, so `-p` does not show them. `git add -N FILE` ("intent to add") announces a file. After that, `-p` works for it, too. (Only the name is announced. The content still needs a real `git add`.)
- The opposite is `git restore --staged -p`: take a part out of the index again.
- `git commit -p` does both steps at once.
- Editors have the same function. In VS Code, select lines and choose "Stage Selected Ranges".

```boxes
title Editing a hunk: only the new price of coffee, not the one of tea
row You see
seg -Coffee 3.50 | | red
seg -Tea 2.90 | | red
seg +Coffee 3.70 | | green
seg +Tea 3.10 | | green
row You make
seg -Coffee 3.50 | stays | red
seg +Coffee 3.70 | moved up | green
seg Tea 2.90 | - becomes a space | gray
seg (nothing) | delete the + line | gray
```

### Is each commit really in order?

There is a trap. You test what is on the **disk**, and you commit what is in the **index**. If you add only a part, nobody has ever run exactly this version. The way out is to put the rest aside for a moment:

```bash norun
git stash push --keep-index
./test.sh
git stash pop
```

`stash push` puts all changes to tracked files away, and `--keep-index` leaves on the disk what is staged. Untracked files stay, so a new file that you forgot to add would not be noticed. With `-u` (`--include-untracked`), they are put away, too, and you test exactly the next commit. `stash pop` brings the rest back. If it reports a conflict, because both parts touch neighbouring lines, nothing is lost: Git keeps the stash. More about it on the page about [stash](/programming/git/10-stash-and-worktrees/).

Why does it matter that **each** commit works? Because of [`git bisect`](/programming/git/19-investigation/). It finds a bug by jumping to commits in the middle of the history. If every third one does not even start, it cannot say anything.

### The subject

Seven habits that you find in nearly every good project:

1. **Short.** About 50 characters, never more than 72. Many tools cut off the rest.
2. **Begin with a capital letter**, and put no full stop at the end. It is a headline.
3. **Say what the commit does, as an order:** "Add", "Remove", "Stop", not "Added" or "Adds". Test: "If I take this commit, it will **stop if the directory does not exist**." Git writes in the same way: "Merge branch", "Revert".
4. **Be concrete.** "Fix bug" fits ten thousand commits. Which bug?
5. **An empty line** between the subject and the body. Without it, many tools take everything as one long subject.
6. **Break the lines of the body at 72 characters.** `git log` does not do it for you.
7. **The body says why**, not how. The how is in the diff.

| Instead of | Better |
| --- | --- |
| `update` | `Raise the memory limit of the shop to 512 MB` |
| `fix bug` | `Accept orders without a phone number` |
| `changes from review` | `Check the length of the name before saving` |
| `WIP` | Nothing. Join it with the next one before others see it |

### The body

Not every commit needs one. "Correct a spelling mistake" is complete. Write a body if somebody could ask "why?". Four questions help:

- What was the problem, and how did it show?
- Why is this the solution? What did you **not** choose?
- What will surprise people?
- Where is more? A ticket, a link, the name of an incident.

If you type `git commit` without `-m`, your editor opens. There, you have space for more than one line. Lines with `#` are only for you and are not saved. `git commit -v` also shows the diff below, so that you can see what you are writing about. It is not saved either. An empty message stops the commit. And `git commit -F FILE` takes the message from a file.

Which editor? Git takes the first one that it finds: the variable `GIT_EDITOR`, the setting `core.editor`, then `VISUAL`, then `EDITOR`, and at the end `vi`. For example:

```bash
git config --global core.editor nano
```

A graphical editor needs one more word. VS Code opens its window and returns at once, so Git thinks that you are done, finds an empty message, and says `Aborting commit due to empty commit message`. Tell it to wait: `git config --global core.editor "code --wait"`.

(If you are caught in vi: press Esc, type `:wq`, Enter. This saves and leaves. `:cq` leaves with an error, and Git stops the commit.)

At the end of the body, there may be lines of the form `Name: value`, so-called **trailers**. Programs can read them:

```text title="Example run"
Refs: SHOP-412
Reviewed-by: Mira <mira@example.com>
Co-authored-by: Lena <lena@example.com>
```

One complete message, from top to bottom:

```boxes
title Four parts of a commit message
row 1. Subject
seg Wait 90 seconds for the card reader | what, in one line | blue
row 2. Empty line
seg (empty) | Git needs it to find the subject | gray
row 3. Body
seg The bank sometimes needs 80 seconds ... | why | green
row 4. Trailers
seg Refs: SHOP-412 | for programs | orange
```

`Co-authored-by` is understood by GitHub: both people are shown as authors. The address stands in angle brackets, and must be one of the account of this person. `Reviewed-by` names the person who has checked the change.

<details>
<summary>More about trailers: lists of tickets, and "Signed-off-by"</summary>

Trailers only count in the **last** paragraph. One more sentence below them, and they are ordinary text. A list of all tickets in your last commits is then one command:

```bash norun
git log -10 --format='%h %s | %(trailers:key=Refs,valueonly)'
```

`git commit --trailer "Refs: SHOP-12"` puts such a line into the right place for you. (GitLab does not count people from `Co-authored-by` as authors, it only links them.)

One more trailer you will meet in open source: `git commit -s` adds the line `Signed-off-by: Lena <lena@example.com>`. With it, you state that you have the right to give this code away. Many projects refuse a contribution without it (they call it *DCO*, Developer Certificate of Origin). It is only a line of text, not a signature. Git takes your **present** name and address for it. Is the wrong one set? Correct `user.name` and `user.email` first, then open the message with `git commit --amend -s` and delete the wrong line there. A real signature comes in [Signed commits](/programming/git/28-signing/). Forgotten it? `git commit --amend -s --no-edit` for the last commit, `git rebase --signoff HEAD~3` for the last three.

</details>

### Fixed forms: Conventional Commits

Some teams begin each subject with a type:

```text title="Example run"
feat(shop): show the delivery time
fix(till): wait 90 seconds for the card reader
docs: explain the backup
feat(api)!: remove the old order format
```

| Part | Meaning |
| --- | --- |
| `feat`, `fix` | A new function, a repaired bug |
| `docs`, `test`, `refactor`, `ci`, `chore` and others | What users do not notice: documentation, tests, code tidied up with the same behaviour, files of the pipeline, the rest |
| `(shop)` | The part of the project. It may be left out |
| `!` | Something changes that others rely on. They must react. A last paragraph `BREAKING CHANGE: ...` means the same, and has space to say what to do |

The advantage: a program can calculate the next version number and write the release notes ([Tags and releases](/programming/git/17-tags-and-releases/)). The price: nine characters less for the headline, and discussions about whether something is a `chore`. Decide it once per repository, and then keep to it. It does not replace the "why".

### Divide a commit afterwards

Is the last commit too large, and nobody has it yet? Open it, and commit it again in pieces:

```bash
echo "retries=3" >> till.conf
echo "The till asks the reader three times." > README.md
sed -i 's/done/finished/' clean.sh
git add .
git commit -q -m "Stuff"
git reset -q HEAD~1
git status -s
```

```text
 M clean.sh
 M till.conf
?? README.md
```

```bash
git add till.conf README.md
git commit -q -m "Ask the card reader three times"
git commit -q -am "Say 'finished' at the end of the script"
git log --oneline -3
```

```text
9ddc153 (HEAD -> main) Say 'finished' at the end of the script
eb70967 Ask the card reader three times
850e1ae Keep reports for 90 days
```

For older commits, there is the interactive rebase, on the page about [rewriting commits](/programming/git/12-rewriting/).

## Worked example

**Problem:** Lena wants to commit. She shows you her screen:

```bash
mkdir ~/shop
cd ~/shop
git init -q
printf '%s\n' "name: shop" "memory: 256" "replicas: 2" "log: info" "port: 8080" "currency: EUR" "language: en" "delivery: false" > shop.yaml
git add . && git commit -q -m "Add the settings of the shop"
sed -i -e 's/memory: 256/memory: 512/' -e 's/log: info/log: debug/' -e 's/delivery: false/delivery: true/' shop.yaml
git diff -U0
```

```text
diff --git a/shop.yaml b/shop.yaml
index 1a15bc7..fcd4ff9 100644
--- a/shop.yaml
+++ b/shop.yaml
@@ -2 +2 @@ name: shop
-memory: 256
+memory: 512
@@ -4 +4 @@ replicas: 2
-log: info
+log: debug
@@ -8 +8 @@ language: en
-delivery: false
+delivery: true
```

1. **Ask for the purpose of each line.** Memory: "It was killed twice for lack of memory." Log: "Ah, that was only for me, while I was searching." Delivery: "Starts tomorrow, Mira wants it."
2. **Sort.** Two purposes, and one line that must not be saved at all.
3. **Throw away what is only for you.** `git restore -p` asks for each hunk. We say `s` to split, then no for the memory, yes for the log, no for the delivery:

   ```bash
   printf 's\nn\ny\nn\n' | git restore -p shop.yaml > /dev/null
   git diff -U0
   ```

   ```text
   diff --git a/shop.yaml b/shop.yaml
   index 1a15bc7..be1bcf9 100644
   --- a/shop.yaml
   +++ b/shop.yaml
   @@ -2 +2 @@ name: shop
   -memory: 256
   +memory: 512
   @@ -8 +8 @@ language: en
   -delivery: false
   +delivery: true
   ```

4. **First purpose**, with its reason:

   ```bash
   printf 's\ny\nn\n' | git add -p shop.yaml > /dev/null
   git commit -q -m "Give the shop 512 MB of memory" -m "It was killed twice on Saturday at noon, when 60 people ordered
   at the same time. The highest use was 390 MB."
   ```

5. **Second purpose:**

   ```bash
   git commit -q -am "Offer delivery" -m "Starts on Tuesday, first only from the harbour branch."
   git log -2 --stat
   ```

   ```text
   commit 0129bfb8633dbaefca6f46170368901ce5bdeb82 (HEAD -> main)
   Author: You <you@example.com>
   Date:   Mon Mar 2 09:38:00 2026 +0000

       Offer delivery

       Starts on Tuesday, first only from the harbour branch.

    shop.yaml | 2 +-
    1 file changed, 1 insertion(+), 1 deletion(-)

   commit e83e7b131aa814763d0e9d26c79e4dfecf4eb249
   Author: You <you@example.com>
   Date:   Mon Mar 2 09:37:00 2026 +0000

       Give the shop 512 MB of memory

       It was killed twice on Saturday at noon, when 60 people ordered
       at the same time. The highest use was 390 MB.

    shop.yaml | 2 +-
    1 file changed, 1 insertion(+), 1 deletion(-)
   ```

On Wednesday, the harbour has no driver. Delivery must be switched off, quickly. It is one `git revert`, and the shop keeps its memory.

## Demo lab

The files are in [`labs/programming/git/06-good-commits`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/06-good-commits). The script creates `~/one-hour`:

```bash
bash ~/learn/labs/programming/git/06-good-commits/setup.sh
cd ~/one-hour
git diff
```

```text
Created /home/you/one-hour with changes in report.sh and README.md
diff --git a/README.md b/README.md
index ac0f01c..f93a7bf 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,5 @@
 # Reports

 Run report.sh with one file.
+
+The last line is the average of a week.
diff --git a/report.sh b/report.sh
index c0c03a2..7efad41 100644
--- a/report.sh
+++ b/report.sh
@@ -1,9 +1,10 @@
 #!/bin/bash
-# Prints the sales of one brnch
+# Prints the sales of one branch
 file="$1"

 if [ -z "$file" ]; then
-  echo "Usage: report.sh FILE"
+  echo "Usage: report.sh FILE" >&2
+  exit 2
 fi

 total=0
@@ -12,3 +13,4 @@ while IFS=';' read -r day amount; do
 done < "$file"

 echo "Total: $total"
+echo "Average: $((total / 7))"
```

Three changes were made in one hour. Make three commits:

1. The spelling mistake in the comment.
2. Without a file, the script writes to the error output and stops with exit code 2. The body of this commit must explain why. (Before, the script went on and tried to read a file with an empty name.)
3. The average, together with its line in the `README.md`.

Every subject begins with a capital letter, has no full stop at the end, and is not longer than 60 characters. Then run `check.sh` in the lab directory. Expected: `7 of 7 correct`.

If something goes wrong: `git reset HEAD~1` opens the last commit again, and nothing is lost.

<details>
<summary>Solution</summary>

Type `git add -p report.sh`, with the name of the file. (Without it, Git also asks about `README.md`.) At the first question, type `s` to split the hunk. Then `y` for the spelling, and `q`. At the next `git add -p report.sh`, split again, take the hunk with `exit 2` and stop again.

```bash
printf 's\ny\nq\n' | git add -p report.sh > /dev/null
git commit -q -m "Correct a spelling mistake in a comment"
printf 's\ny\nq\n' | git add -p report.sh > /dev/null
git diff --staged -U0
```

```text
diff --git a/report.sh b/report.sh
index 45c8a5a..1d4547c 100644
--- a/report.sh
+++ b/report.sh
@@ -6 +6,2 @@ if [ -z "$file" ]; then
-  echo "Usage: report.sh FILE"
+  echo "Usage: report.sh FILE" >&2
+  exit 2
```

```bash
git commit -q -m "Stop if no file is given" -m "The script printed the usage and went on. It then tried to read
a file with an empty name and reported a total of 0."
git add .
git commit -q -m "Show the average of the week"
bash ~/learn/labs/programming/git/06-good-commits/check.sh
```

```text
ok     three new commits
ok     the three changes of report.sh are in three commits
ok     the README belongs to the average
ok     subjects: capital letter, no full stop, at most 60 characters
ok     the commit with 'exit 2' explains why
ok     report.sh is valid in every commit
ok     nothing is left
7 of 7 correct
```

</details>

## Exercises

**Recall**

1. Give two reasons for small commits with one purpose.
2. What belongs into the subject, and what into the body?
3. What do the keys `s`, `n` and `q` do in `git add -p`?

**Apply**

4. Improve these subjects: "fixed it", "Updated config file.", "bug fix for the problem that customers reported last week with the login page when the password contains special characters".
5. Change two places in a file, far apart. Commit only the second one.
6. Open the last commit again, and make two out of it.

**Troubleshoot**

7. `git add -p new.sh` says "No changes." The file is there. Why?
8. `git log --oneline` shows a line of 300 characters for one commit. What did the author forget?
9. The tests are green on your computer, and red in the pipeline for the same commit. You used `git add -p`. What has probably happened?

**Design**

10. A colleague says: "Small commits cost time. I make one per day." Which three situations do you describe?
11. Should your team use Conventional Commits? Name one reason for it, one against it, and the condition under which you would do it.
12. A commit has the message "Remove muffins". You were there and know: the only supplier has closed his bakery, and a new one can deliver from April on. Write the message that this commit should have had.

<details>
<summary>Solutions</summary>

1. They can be taken back alone, understood quickly, reviewed carefully, and `bisect` finds a small change instead of a large one.
2. Subject: what the commit does, short, as an order. Body: why, and what surprises.
3. `s` splits the hunk, `n` leaves it out, `q` ends, and keeps what is already staged.
4. For example: "Accept an empty phone number"; "Raise the timeout of the till to 90 seconds"; "Allow special characters in passwords", with the details in the body.
5. ```bash
   mkdir ~/two && cd ~/two && git init -q
   seq 1 30 > n.txt && git add . && git commit -q -m "Add numbers"
   sed -i -e 's/^2$/two/' -e 's/^29$/twenty-nine/' n.txt
   printf 'n\ny\n' | git add -p n.txt > /dev/null
   git commit -q -m "Write 29 as a word"
   git show --oneline -U0
   git diff -U0
   ```

   ```text
   a87cb12 (HEAD -> main) Write 29 as a word
   diff --git a/n.txt b/n.txt
   index e8823e1..4929782 100644
   --- a/n.txt
   +++ b/n.txt
   @@ -29 +29 @@
   -29
   +twenty-nine
   diff --git a/n.txt b/n.txt
   index 4929782..a3ccfb1 100644
   --- a/n.txt
   +++ b/n.txt
   @@ -2 +2 @@
   -2
   +two
   ```

6. `git reset HEAD~1`, then `git add` and `git commit` for the first part, and again for the second.
7. The file is untracked. `git add -N new.sh` announces it, then `-p` works.
8. The empty line after the subject. Git took the whole first paragraph as the subject.
9. A part of the change was not staged. On your disk, everything was there. The pipeline got only the commit. Test with `git stash push --keep-index`, and look at `git status -s` before the push.
10. For example: one of five changes must be taken back at night; a reviewer must understand 900 lines; `bisect` finds "the commit of Thursday" with 40 files.
11. For: version numbers and release notes can be made automatically. Against: a prefix is quickly written and says nothing about the reason. Condition: a tool really uses it, and a check enforces it.
12. For example:

    ```text
    Stop selling muffins until April

    The only supplier has closed his bakery. We cannot bake them
    ourselves, because the oven is too small. A new supplier can
    deliver from April on.

    To bring them back, revert this commit.
    ```

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/06-good-commits/break.sh
```

```text
Broken. Your repository is /home/you/broken-hour
```

**What Mira reports:** "I tried the web shop on your computer. Since the last change, it says 'timeout' all the time. Please take it back. But the Nepali language must stay, the guests have asked for it."

In `~/broken-hour`, the last commit is called "Stuff". It is only in this repository, nobody else has it. Repair the settings, and leave a history that would have made this task easy: one commit for the language, with everything that belongs to it, and no commit named "Stuff". The timeout must be 30 again.

<details>
<summary>Hint</summary>

Open the last commit with `git reset HEAD~1`. Then throw away one hunk with `git restore -p shop.conf`. The two changes stand close together, so `s` splits them. At the end, check that `language=en,ne` is still there.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-hour
git show --oneline -U0
```

```text
b4e4012 (HEAD -> main) Stuff
diff --git a/hello-ne.txt b/hello-ne.txt
new file mode 100644
index 0000000..7569e13
--- /dev/null
+++ b/hello-ne.txt
@@ -0,0 +1 @@
+Namaste
diff --git a/shop.conf b/shop.conf
index 600ed01..bdb2b5a 100644
--- a/shop.conf
+++ b/shop.conf
@@ -1 +1 @@
-timeout=30
+timeout=3
@@ -8 +8 @@ colour=blue
-language=en
+language=en,ne
```

`hello-ne.txt` is a new file, so its old side is empty: `/dev/null` and `0000000` both mean "nothing".

3 instead of 30: the zero was lost. This line goes away, and the two others belong together. Both changes in `shop.conf` are shown as one hunk, so type `s` first. Then `y` for the timeout ("yes, throw it away"), and `n` for the language:

```bash
git reset -q HEAD~1
printf 's\ny\nn\n' | git restore -p shop.conf > /dev/null
git add .
git commit -q -m "Offer the shop in Nepali"
git show --oneline -U0
grep timeout shop.conf
```

```text
8ef8bcc (HEAD -> main) Offer the shop in Nepali
diff --git a/hello-ne.txt b/hello-ne.txt
new file mode 100644
index 0000000..7569e13
--- /dev/null
+++ b/hello-ne.txt
@@ -0,0 +1 @@
+Namaste
diff --git a/shop.conf b/shop.conf
index 600ed01..1ca3d3f 100644
--- a/shop.conf
+++ b/shop.conf
@@ -8 +8 @@ colour=blue
-language=en
+language=en,ne
timeout=30
```

If "Stuff" had been on the server already, you would not have opened it. Then the right way would have been a **new** commit that sets the timeout to 30 again. `git revert` would have taken away the language, too.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which sentence shows that a commit has two purposes?
- "Rename the variable in 30 files"
+ "Correct the timeout and add the new language"
- "Add an option with its documentation"
! The word "and" joins two independent things.

? What does the body of a message explain?
- Which files have changed
+ Why the change was made
- Who made it
! Git knows the rest already.

? Type the command that asks for each hunk of `a.sh` whether it shall be staged.
= git add -p a.sh
= git add --patch a.sh
! `git commit -p` does it, too, and commits at the end.

? Which key divides a hunk into smaller ones?
- `d`
- `y`
+ `s`
! It works if there is an unchanged line in between. Otherwise, use `e`.

? Which subject is best?
- `Fixed the bug.`
+ `Stop if the directory does not exist`
- `changes in clean.sh`
! Concrete, as an order, without a full stop.

? What stands between the subject and the body?
- A line with `---`
+ An empty line
- Nothing
! Without it, tools take all of it as the subject.

? Why should every single commit work?
- Git refuses the others
+ So that `git bisect` and a rollback can use each one
- Because of the disk space
! A broken state in the middle hides the real mistake.

? You formatted a file new and changed one number in it. What do you do?
- One commit, it is the same file
+ Two commits, formatting and change
- No commit
! In 400 formatted lines, nobody sees the number.

? You added only a part with `-p`. What have your tests on the disk really tested?
- Exactly the next commit
+ More than the next commit
- Nothing
! The disk still has the rest. `git stash push --keep-index` puts it aside.

? Type the command that opens the last commit again, with its content on the disk and an empty index.
= git reset HEAD~1
= git reset HEAD~
= git reset HEAD^
= git reset --mixed HEAD~1
! Then you commit it again in pieces.
```

## Common mistakes

- **One commit at the end of the day.** Commit whenever something small is finished.
- **Repeating the diff in words:** "Change 30 to 90". This is already there. Why 90?
- **Only a ticket number as the message.** The ticket system will be replaced one day. The history stays.
- **Hiding a surprise.** If a commit named "Format the file" also changes a value, people stop believing the messages.
- **Waiting for the perfect commit.** Before others see it, you can still join, divide and rename commits. Save early, tidy up later.

## In production

- **Reviews:** a change of 200 lines in four clean commits is read. One of 900 lines gets the comment "looks good". See [Pull requests and reviews](/programming/git/15-pull-requests/).
- **Change management:** many companies need a ticket for each change in production. A trailer such as `Refs: CHG-2041`, checked by a [hook](/programming/git/27-hooks/), makes the link without extra work.
- **Templates:** `git config commit.template .gitmessage` puts a form into the editor, for example with the questions "Why?" and "How can it be taken back?"
- **Automatic commits** need good messages, too: "Update shop to 1.8.2 (build 3312)" and not "automatic commit".

## Oral questions

1. *What makes a good commit?* Strong answer: one purpose, works alone, can be taken back alone, says why; with an example. ([One commit, one purpose](#one-commit-one-purpose))
2. *How do you make clean commits out of untidy work?* Strong answer: `add -p`, `diff --staged`, test only the staged part, open and divide a commit. ([Divide one file](#divide-one-file-git-add--p))
3. *Show me a good message, and explain its parts.* Strong answer: short order, empty line, why, what surprises, reference. ([The subject](#the-subject))
4. *Why not mix formatting and logic?* Strong answer: the review misses the real change, `blame` and `bisect` point to the wrong commit, and a revert takes back too much. ([How large is a good commit?](#how-large-is-a-good-commit))
5. *What do you think of Conventional Commits?* Strong answer: useful for automatic versions; no replacement for the reason; must be checked by a tool. ([Fixed forms](#fixed-forms-conventional-commits))

## Cheat sheet

| Task | Command |
| --- | --- |
| Stage a part of a file | `git add -p FILE`: `y`, `n`, `s`, `q` |
| Look at the next commit | `git diff --staged` |
| Subject and body | `git commit -m "WHAT" -m "WHY"` |
| Write in the editor, with the diff | `git commit -v` |
| Announce a new file for `-p` | `git add -N FILE` |
| Throw away a part of the changes | `git restore -p FILE` |
| Test only what is staged | `git stash push --keep-index`, test, `git stash pop` |
| Divide the last commit | `git reset HEAD~1`, then in pieces |
| Choose the editor | `git config --global core.editor nano` |

## Primary sources

- [Pro Git: Commit guidelines](https://git-scm.com/book/en/v2/Distributed-Git-Contributing-to-a-Project#_commit_guidelines) and [Interactive staging](https://git-scm.com/book/en/v2/Git-Tools-Interactive-Staging)
- [SubmittingPatches: how the Git project writes messages](https://git-scm.com/docs/SubmittingPatches)
- [git-add, interactive mode](https://git-scm.com/docs/git-add#_interactive_mode), [git-interpret-trailers](https://git-scm.com/docs/git-interpret-trailers)
- [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/)

```next
Your commits can be read, checked and taken back one by one. That is more than most professionals do.
Mira wants to try new prices, but only on paper. Lena must correct the old menu at the same time, because it is still in use. Two versions of the truth, in one folder. And on the laptop of Tom, `git branch` shows a second name: `do-not-open`.
/programming/git/07-branches/ | Branches
```
