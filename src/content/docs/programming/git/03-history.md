---
title: Reading the history
description: git log with its most useful options, names for commits such as HEAD~2, comparing any two versions, and searching through all changes.
sidebar:
  label: Reading the history
  order: 3
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
"What did a cocoa cost before Christmas?" asks Mira. "A guest says 3.60, and I do not believe him."
Lena scrolls. The history is six months long, three people wrote it, and one message says only "Update menu". She scrolls back up. Was it before or after the harbour menu?
After five minutes, the guest is still standing there. He orders a second cocoa, to be safe.
```

```guess
? The Linux kernel has more than a million commits. How long does Git need to list the last ten that changed one certain file?
- Several minutes, it must read them all
+ Usually a few seconds or less
- It is not possible without a server
! The history is on your disk, so no network is involved. Git goes back from the newest commit and compares the names of the contents, not the contents themselves. It stops as soon as it has ten.
```

## The basics first

### A practice repository

Three commits are not enough to practise searching. The lab script creates a history of six months. It is in [`labs/programming/git/03-history`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/03-history); how to get all labs is explained [on the first page](/programming/git/01-what-is-git/#demo-lab).

```bash
bash ~/learn/labs/programming/git/03-history/setup.sh
cd ~/menu-history
git log --oneline
```

```text
Created /home/you/menu-history with 14 commits
1fbe540 (HEAD -> main) Give the check script a shorter name
76bf28e Update menu
1278c0f Close at 18 again after the winter
3761279 Raise the fish soup
992e0f4 Raise tea, the supplier has new prices
2097cbf Raise cocoa to 3.90
c99a8db Open longer in December
7da1c00 Add a script that checks the menu
4778c9b Sell muffins from the new bakery
e5e0ec2 Raise coffee, beans became more expensive
842b2e9 Add the menu of the harbour branch
1b1abd1 Add cocoa for the winter
4360920 Add the opening hours
4455873 Add the menu
```

One line per commit, the newest at the top. Dates and authors are fixed in the script, so in this lab, your hashes should be the same as here.

### You do not have to read everything

The question of Mira is about one drink in one file. `git log` accepts filters, and you can put several into one command:

```cards
file | By file | `git log -- menu.txt`: only commits that changed this file
person | By person | `git log --author=Lena`: only hers
clock | By time | `git log --since=2025-12-01`: only from this day on
letter | By message | `git log --grep=cocoa`: only if the word is in the message
eye | By content | `git log -S"Cocoa 3.60"`: only if this text came or went
list | By number | `git log -3`: only the last three
```

What stands behind a lonely `--` is a file name. The reason comes in a moment.

`git log --reverse` turns the list around, the oldest first. Git first takes the number, and turns afterwards. So `git log --reverse -2` shows the **newest** two, the older one on top, and not the first two of the project.

For example, everything about cocoa:

```bash
git log --oneline --grep=cocoa
```

```text
2097cbf Raise cocoa to 3.90
1b1abd1 Add cocoa for the winter
```

Two commits. The older one added cocoa, and the newer one raised it to 3.90. When was this?

```bash
git log --grep="Raise cocoa"
```

```text
commit 2097cbf2c01354b2501b33870dc31b36223c22c0
Author: Lena <lena@example.com>
Date:   Mon Dec 22 08:05:00 2025 +0000

    Raise cocoa to 3.90
```

On 22 December. And before it? `git show` knows the old line:

```bash
git show --oneline 2097cbf
```

```text
2097cbf Raise cocoa to 3.90
diff --git a/menu.txt b/menu.txt
index a4c39d2..6847935 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,4 +1,4 @@
 Coffee 3.50
 Tea 2.70
-Cocoa 3.60
+Cocoa 3.90
 Muffin 2.90
```

The guest is right: 3.60 until the morning of 22 December. Three commands, and nobody had to scroll.

:::tip[First visit?]
Learn `git log --oneline`, `git log -- FILE`, `git show COMMIT` and the name `HEAD~1`. When you search something for the first time in real life, come back and read about `-S`.
:::

## Why this matters

At 14:10, the error rate of a shop rises. The dashboard says "since 13:52". A repository with the settings of all services had 31 commits on that day, of nine people. One engineer started to ask around in the chat: "Has anybody changed something?" Four people wrote "no".

Another engineer typed `git log --since=13:30 --until=14:00 --oneline -- services/shop/`. One line came back: a memory limit had been lowered from 512 to 256 megabytes, in a commit named "Clean up values". The person who had made it was one of the four. They had honestly forgotten it.

In an incident, the history is a witness that does not forget. But you must be able to ask it.

## Objectives

After this page you can:

- filter the history by file, person, time, message and content
- name a commit relative to another one: `HEAD~3`, `main@{yesterday}` and similar
- compare any two versions, for all files or for one
- see a file as it was at any time, without changing anything
- follow a file through a renaming
- build your own output format for a report

## Prerequisites

- [Working directory, index and commits](/programming/git/02-three-places/): how to read a diff

## Mental model

```mermaid
flowchart RL
  H["HEAD<br/>you are here"] -.-> C5
  C5["Commit 5"] --> C4["Commit 4<br/>HEAD~1"]
  C4 --> C3["Commit 3<br/>HEAD~2"]
  C3 --> C2["..."]
```

`git log` is a walker. It starts at one commit, normally at `HEAD`, prints it, goes to its parent, prints it, and so on, until there is no parent any more. Three things can be decided:

1. **Where does the walk start?** `git log` starts at `HEAD`, `git log main~3` starts three before `main`.
2. **Which commits are printed?** The filters decide it. The walker passes the others without a word.
3. **How are they printed?** `--oneline`, `-p`, `--stat` or a format of your own.

If you sort each option of `git log` into one of these three drawers, you do not have to learn a long list by heart.

## In depth

### How much is printed

```bash
git log -2 --stat
```

```text
commit 1fbe54017aa83462ef895789341806fdb6cbba16 (HEAD -> main)
Author: You <you@example.com>
Date:   Mon Feb 16 15:30:00 2026 +0000

    Give the check script a shorter name

 check-menu.sh => check.sh | 0
 1 file changed, 0 insertions(+), 0 deletions(-)

commit 76bf28e2915c9e418a5c5c5f8307fda04e56a43e
Author: Lena <lena@example.com>
Date:   Mon Feb 9 07:55:00 2026 +0000

    Update menu

 menu.txt | 1 -
 1 file changed, 1 deletion(-)
```

(`check-menu.sh => check.sh | 0` means: renamed, and no line of the content was changed.)

`--stat` lists the files. Three more forms:

| Option | What you see for each commit |
| --- | --- |
| `--oneline` | Short hash and first line of the message |
| `--stat` | Files, with the number of changed lines |
| `--name-only`, `--name-status` | Only the file names; `--name-status` adds a letter: `A` added, `M` modified, `D` deleted, `R` renamed, `T` another type (a file became a symbolic link) |
| `-p` | The complete diff (`p` stands for "patch") |

`git log -p -- menu.txt` is a film of one file. It is the best first command if you must understand how something came to be.

### The names of commits

You can write the hash, but often a relative name is easier. `HEAD` is the commit on which you are standing.

```boxes
title Counting back from HEAD
row Name
seg HEAD | now | blue
seg HEAD~1 | one before | green
seg HEAD~2 | two before | orange
seg HEAD~3 | three before | purple
```

| Name | Meaning |
| --- | --- |
| `HEAD~3` | Three steps back, always to the first parent |
| `HEAD~`, `HEAD^` | One step back, the same as `HEAD~1` |
| `HEAD^2` | The **second parent**. Only merge commits have one ([Merging](/programming/git/08-merging/)) |
| `2097cbf` | The commit whose hash begins like this. At least 4 characters |
| `main`, `v1.2` | Where a branch or a tag points |
| `@` | Short for `HEAD` |
| `main@{1}` | Where `main` pointed before its last change, on this computer ([Recovering lost work](/programming/git/18-recovery/)) |
| `main@{yesterday}` | Where `main` pointed yesterday, on this computer |
| `:/cocoa` | The newest commit whose message contains `cocoa` |

`~` and `^` look alike and are not the same: `~3` means "go back three times", and `^3` means "take the third parent". `git rev-parse` translates every name into a full hash, so you can test your guess:

```bash
git rev-parse --short HEAD~2
git log --oneline -1 HEAD~2
```

```text
1278c0f
1278c0f Close at 18 again after the winter
```

### Compare two versions

`git diff` takes two names: from where, to where.

```bash
git diff --stat HEAD~5 HEAD
```

```text
 branches/harbour.txt      | 2 +-
 check-menu.sh => check.sh | 0
 hours.txt                 | 2 +-
 menu.txt                  | 3 +--
 4 files changed, 3 insertions(+), 4 deletions(-)
```

The order matters. From old to new, a `+` is something that came. The other way round, everything is reversed. With a file name behind `--`, only this file is compared:

```bash
git diff HEAD~5 HEAD -- menu.txt
```

```text
diff --git a/menu.txt b/menu.txt
index 6847935..3a299b5 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,4 +1,3 @@
 Coffee 3.50
-Tea 2.70
+Tea 2.90
 Cocoa 3.90
-Muffin 2.90
```

Read the result again: only the **two ends** are compared. If a price went up and down again in between, you see nothing. `git log -p` shows the steps, `git diff` shows the result.

:::note[What does `--` mean?]
It separates commits from files. `git log main` is a branch, and `git log -- main` is a file with the name `main`. If there is no doubt, you can leave it out. For a file that does not exist any more, you **need** it: `git log -- old.txt`.
:::

### A file as it was

```bash
git show HEAD~10:menu.txt
```

```text
Coffee 3.20
Tea 2.70
Cocoa 3.60
```

Commit, colon, path from the top of the repository. (This also holds if you stand in a folder below. `git show HEAD:./menu.txt`, with `./`, counts from where you are.) Nothing on your disk is changed. If you want to keep the old version beside the new one, use `>`:

```bash
git show HEAD~10:menu.txt > /tmp/old-menu.txt
diff /tmp/old-menu.txt menu.txt
```

```text
1,3c1,3
< Coffee 3.20
< Tea 2.70
< Cocoa 3.60
---
> Coffee 3.50
> Tea 2.90
> Cocoa 3.90
```

(This is the output of the normal `diff`, not of Git. `1,3c1,3` means: lines 1 to 3 of the first file were changed, `c`, into lines 1 to 3 of the second one. `<` is the first file, `>` is the second, and `---` separates the two.) And which files were there at that time? `git ls-tree` lists them, and `-r` also goes into directories:

```bash
git ls-tree -r --name-only HEAD~10
```

```text
branches/harbour.txt
hours.txt
menu.txt
```

### By time

```bash
git log --oneline --since=2025-12-01 --until=2025-12-31
```

```text
2097cbf Raise cocoa to 3.90
```

Only one commit? In the list above, there is also "Open longer in December", from 1 December, 8:00. Why is it missing? The answer is a trap that has cost many people an hour:

:::caution[A date without a time]
`--since=2025-12-01` does not mean "from midnight". Git fills in the **present time of day**. At 9:33, it means "since 1 December, 9:33", and a commit from 8:00 is too old. In the evening, you would get another answer than in the morning. For exact borders, write the time, too: `--since="2025-12-01 00:00"`.
:::

Git also understands `--since="2 weeks ago"`, `--since=yesterday` and `--since=09:00`. `--after` and `--before` are other names for the same options.

Each commit has two times. The **author date** says when the change was written, and the **commit date** says when this commit was made. Normally, they are equal. If a commit is copied or changed later, only the second one becomes new. `--since` looks at the commit date. `--format=fuller` shows both:

```bash
git log -1 --format=fuller
```

```text
commit 1fbe54017aa83462ef895789341806fdb6cbba16 (HEAD -> main)
Author:     You <you@example.com>
AuthorDate: Mon Feb 16 15:30:00 2026 +0000
Commit:     You <you@example.com>
CommitDate: Mon Feb 16 15:30:00 2026 +0000

    Give the check script a shorter name
```

### By person and message

```bash
git log --oneline --author=Lena
git shortlog -sn HEAD
```

```text
76bf28e Update menu
3761279 Raise the fish soup
2097cbf Raise cocoa to 3.90
4778c9b Sell muffins from the new bakery
1b1abd1 Add cocoa for the winter
     6	Mira
     5	Lena
     3	You
```

`git shortlog` groups by person. `-s` prints only the numbers, and `-n` sorts by them. `HEAD` says where to begin. In a terminal, you may leave it out. In a script, you must write it, or the command waits for input.

`--grep` searches the messages. Useful additions: `-i` ignores upper and lower case, `--invert-grep` shows those that do **not** match, and `-E` allows extended patterns. In such a pattern, `|` means "or": coffee **or** tea. The quotes are necessary, because without them, the shell would make a pipe out of it (more about such patterns below):

```bash
git log --oneline -i -E --grep="coffee|tea"
```

```text
992e0f4 Raise tea, the supplier has new prices
e5e0ec2 Raise coffee, beans became more expensive
```

If you use `--author` and `--grep` together, both must fit. But with two `--grep`, one of them is enough. `--all-match` demands both.

<details>
<summary>One person, two addresses: `.mailmap`</summary>

Does somebody appear twice in the list, once with an old address? A file `.mailmap` in the top folder joins them, without touching any commit:

```text title=".mailmap"
Lena <lena@example.com> <lena@home.example>
```

First the right name and address, then the old one. `git shortlog` reads the file by itself.

</details>

### By content: the pickaxe

"Since when do we not sell muffins any more?" The word is not in the message, because the message is "Update menu". So search in the **changes**:

```bash
git log --oneline -S"Muffin" -- menu.txt
```

```text
76bf28e Update menu
4778c9b Sell muffins from the new bakery
```

`-S` finds commits in which the **number** of occurrences of the text has changed: it came, or it went. Here are both. The second search option is `-G`:

| Option | Finds a commit if | Good for |
| --- | --- | --- |
| `-S"text"` | the text occurs more or less often than before | "When was this function, this setting, this port added or removed?" |
| `-G"pattern"` | a changed line fits the pattern | "Every change that touched a line like this", also if a line was only moved or edited |

On the time line of the muffin, you see the difference:

```mermaid
flowchart LR
  A["4778c9b<br/>muffin comes"] --> B["price of the muffin<br/>is changed"] --> C["76bf28e<br/>muffin goes"]
  S["-S: only when it comes or goes"] -.-> A
  S -.-> C
  G["-G: every change of the line"] -.-> A
  G -.-> B
  G -.-> C
```

(The step in the middle is invented. It would only be found by `-G`.)

The pattern of `-G` is a *regular expression*, a small language for text. It is **not** the same as `*` in the shell:

| Sign | Means |
| --- | --- |
| `^`, `$` | Beginning of the line, end of the line |
| `.` | Any one character |
| a or b: the sign `\|` | One of the two (in `--grep` only with `-E`) |

The `^` here has nothing to do with the one in `HEAD^`. So this searches lines that begin with "Coffee":

```bash
git log --oneline -G"^Coffee" -- menu.txt
```

```text
e5e0ec2 Raise coffee, beans became more expensive
4455873 Add the menu
```

Add `-p` to either of them, and you see the lines themselves. Add `--all`, and Git searches in all branches.

### The history of a few lines

`-L` follows a part of a file through all versions. Either by line numbers, `-L 1,3:menu.txt`, or from a pattern on. `/Cocoa/,+1` means: from the line with "Cocoa" on, one line (`%h` prints the short hash, `%ad` the date, `%s` the message. All of them are in the [table below](#your-own-format).):

```bash
git log --date=short --format='%h %ad %s' -L '/Cocoa/,+1:menu.txt'
```

```text
2097cbf 2025-12-22 Raise cocoa to 3.90

diff --git a/menu.txt b/menu.txt
--- a/menu.txt
+++ b/menu.txt
@@ -3,1 +3,1 @@
-Cocoa 3.60
+Cocoa 3.90
1b1abd1 2025-10-06 Add cocoa for the winter

diff --git a/menu.txt b/menu.txt
--- a/menu.txt
+++ b/menu.txt
@@ -3,0 +3,1 @@
+Cocoa 3.60
```

This answers the question of the guest in **one** command: cocoa came for 3.60, and the day on which it became 3.90 stands beside it. (`-L` writes `,1` in the line with `@@`, although it could be left out, and shows only the lines that you asked for, without context. In the last block, `-3,0` only says that the line did not exist before. With a length of 0, you may ignore the number in front.)

### Follow a renamed file

`check.sh` had another name before. A normal log ends there:

```bash
git log --oneline -- check.sh
echo ---
git log --oneline --follow --name-status -- check.sh
```

```text
1fbe540 (HEAD -> main) Give the check script a shorter name
---
1fbe540 (HEAD -> main) Give the check script a shorter name
R100	check-menu.sh	check.sh
7da1c00 Add a script that checks the menu
A	check-menu.sh
```

`R100` means: renamed, and 100 percent of the content is the same. Git does not store renamings. It recognises them by comparing the contents. So `--follow` can fail if somebody renames a file and rewrites half of it in the same commit. Rename in one commit, and edit in the next.

### Ranges: what is in one, but not in the other?

```bash
git log --oneline HEAD~3..HEAD
```

```text
1fbe540 (HEAD -> main) Give the check script a shorter name
76bf28e Update menu
1278c0f Close at 18 again after the winter
```

`A..B` means: everything that you reach from `B`, but not from `A`. In words: "what has B that A does not have?" Without branches, these are simply the commits after `A`. The range becomes really useful with [branches](/programming/git/08-merging/): `main..my-work` is "what is new in my work?"

```cards
no | Only in main | `my-work..main`: what I do not have yet
book | In both | What came before the two went apart. No range shows it
yes | Only in my-work | `main..my-work`: what is new in my work
```

<details>
<summary>Leave something out: a branch or a folder</summary>

| You type | You get |
| --- | --- |
| `git log main ^release` | Everything in `main`, without what is in `release`. A `^` **before** a name means "leave this out" |
| `git log -- . ':!vendor'` | Only commits that changed something outside of the folder `vendor` |

In the second line, `.` means "everything from here on", and `:!` means "but not this". The quotes are needed because of the `!`. (`vendor` is a usual name for a folder with programs of other people. The same notation works for `git diff`.)

</details>

### Your own format

For a report or a script, you want certain fields and nothing else:

```bash
git log -4 --date=short --format='%h %ad %<(5)%an %s'
```

```text
1fbe540 2026-02-16 You   Give the check script a shorter name
76bf28e 2026-02-09 Lena  Update menu
1278c0f 2026-02-02 Mira  Close at 18 again after the winter
3761279 2026-01-12 Lena  Raise the fish soup
```

| Placeholder | Value |
| --- | --- |
| `%h`, `%H` | Short and full hash |
| `%an`, `%ae` | Name and address of the author |
| `%cn` | Name of the committer |
| `%ad`, `%ar` | Author date, in the form of `--date`; relative, such as "3 days ago" |
| `%cd`, `%cr` | The same two for the commit date |
| `%s`, `%b` | First line of the message; the rest of it |
| `%d` | Names that point to this commit |
| `%<(5)` | Fill the next field with spaces to 5 characters |

`--date=short` prints year, month and day. `iso` adds the time, `relative` says "3 days ago". With `--date=format:'%d.%m.%Y %H:%M'`, you build your own. The letters in it are those of the command `date` (day, month, year, hour, minute), and not those of the table above.

Each date is shown in the time zone of its author. If you compare with the log of a server, bring all into one zone: `TZ=UTC git log --date=iso-local`. (`TZ=UTC` sets the time zone for this one command, and `-local` converts each date into it.) And in a script, always write your own `--format`, because the normal output depends on personal settings.

With branches, a plain list is not enough: the commits of all branches are mixed and sorted by date, so the line below is not always the parent. `--graph` draws the real connections. Each `*` is one commit. (Here they all stand in one line. The lines between them come with the first branch.) You can give it a short name, an **alias**, and then type `git lg`:

```bash
git config --global alias.lg "log --oneline --graph --all --decorate"
git lg -3
```

```text
* 1fbe540 (HEAD -> main) Give the check script a shorter name
* 76bf28e Update menu
* 1278c0f Close at 18 again after the winter
```

`--graph` draws lines at the left, `--all` starts at all branches, and `--decorate` prints the names. Here, everything is still in one straight line. This will change.

## Worked example

**Problem:** the script `check.sh` says nothing about the tea. Mira thinks that the script once also checked it. Is that true? First, look at the script:

```bash
cat check.sh
```

```text
#!/bin/bash
grep -q ^Coffee menu.txt || echo "no coffee on the menu"
```

`grep -q` searches a line that begins with "Coffee", without printing it. Only if there is none, the part after `||` ("or else") prints the message. There is no word about tea. Was there ever one?

1. **All versions of the script**, with the old name included:

   ```bash
   git log --oneline --follow -- check.sh
   ```

   ```text
   1fbe540 (HEAD -> main) Give the check script a shorter name
   7da1c00 Add a script that checks the menu
   ```

2. **Was the word "tea" ever in it?** `--follow` allows only one file, so search with both names instead:

   ```bash
   git log --oneline -i -G"tea" -- check.sh check-menu.sh
   ```

   The output is empty. No commit ever added or removed a line with "tea" in this script.
3. **Test the search itself.** An empty answer can also mean that you asked wrongly. Search for something that must be there:

   ```bash
   git log --oneline -G"coffee" -- check.sh check-menu.sh
   ```

   ```text
   7da1c00 Add a script that checks the menu
   ```

   It finds the commit that added the file. (The renaming did not change any line, so it is not in the list.) So the search works, and the answer is: no, it never checked the tea.
4. **Say how sure you are.** "In the 14 commits of this repository, the script never had a line about tea." Perhaps Mira remembers another script. But this one is innocent.

Step 3 is a habit worth having. Before you trust an empty result, prove that your question can find anything at all.

## Demo lab

Work in `~/menu-history` from the beginning of this page. If you have changed something there, create it again: `teardown.sh`, then `setup.sh`.

Answer six questions with Git commands, not by scrolling. Write the answers into `~/answers.txt`, one per line, in the form `1: ANSWER`.

1. How many commits did Lena make?
2. What did a cocoa cost on 1 December 2025?
3. Who removed the muffins from the menu? (First name)
4. On which day did the first muffin appear? (`YYYY-MM-DD`)
5. What was the name of `check.sh` before?
6. How many commits changed `hours.txt`?

Then run the check:

```bash norun
bash ~/learn/labs/programming/git/03-history/check.sh ~/answers.txt
```

<details>
<summary>Solution</summary>

```bash
git shortlog -sn --author=Lena HEAD
git log -1 --until="2025-12-01 23:59" --format=%h
git show c99a8db:menu.txt | grep Cocoa
git log -S"Muffin" --date=short --format='%an %ad %s' -- menu.txt
git log --follow --name-status --format= -- check.sh
git rev-list --count HEAD -- hours.txt
```

```text
     5	Lena
c99a8db
Cocoa 3.60
Lena 2026-02-09 Update menu
Lena 2025-11-17 Sell muffins from the new bakery
R100	check-menu.sh	check.sh
A	check-menu.sh
3
```

The second command finds the last commit on or before that day, and the third one looks into it. `--format=` with nothing behind it leaves out all information about the commit, so only the file names stay. `git rev-list --count` counts commits.

```bash
printf '%s\n' "1: 5" "2: 3.60" "3: Lena" "4: 2025-11-17" "5: check-menu.sh" "6: 3" > ~/answers.txt
bash ~/learn/labs/programming/git/03-history/check.sh ~/answers.txt
```

```text
ok     1: number of commits of Lena
ok     2: price of cocoa on 1 December 2025
ok     3: who removed the muffins
ok     4: date of the first muffin
ok     5: old name of check.sh
ok     6: number of commits that changed hours.txt
6 of 6 correct
```

</details>

## Exercises

**Recall**

1. What is `HEAD~2`?
2. What is the difference between `git log -p` and `git diff A B`?
3. When do you need `--` in front of a file name?

**Apply**

4. Show all commits of Mira in 2026, one line each.
5. Print `hours.txt` as it was at Christmas.
6. Print a list "date, author, message" of all commits that changed something in the directory `branches`.

**Troubleshoot**

7. `git log -- chek.sh` prints nothing. Name two possible reasons.
8. `git log --since=2026-01-05` does not show the commit of 5 January, 9:20. It is 15:00 now. Why?
9. A colleague looks for the day when port 8443 came into a file. `git log --grep=8443` finds nothing. What do you advise?

**Design**

10. You must send your manager a list of all changes to the firewall rules in the last quarter, with date, person and reason. Write the command.
11. Which habits of a team make the history useless for an investigation? Name three.
12. "We do not need good messages, we have `git log -p`." Answer in two sentences.

<details>
<summary>Solutions</summary>

1. The commit two steps before the present one, always along the first parent.
2. `log -p` shows each step with its author and message. `diff` compares only the two ends.
3. If the name could also be a branch or commit, and if the file does not exist any more.
4. ```bash
   git log --oneline --author=Mira --since="2026-01-01 00:00"
   ```

   ```text
   1278c0f Close at 18 again after the winter
   992e0f4 Raise tea, the supplier has new prices
   ```

5. ```bash
   git show $(git log -1 --until="2025-12-24 23:59" --format=%h):hours.txt
   ```

   ```text
   Monday 7-19
   Sunday closed
   ```

   `$( )` puts the output of the inner command into the outer one.
6. ```bash
   git log --date=short --format='%ad, %an, %s' -- branches
   ```

   ```text
   2026-01-12, Lena, Raise the fish soup
   2025-10-20, You, Add the menu of the harbour branch
   ```

7. The name is spelled wrongly (here it is), or you are in a subdirectory, and the path is relative to it. A third one: the file is on another branch, so add `--all`.
8. Without a time, Git fills in the present time of day, so it means 5 January, 15:00. Write `--since="2026-01-05 00:00"`.
9. `--grep` searches the messages. For the content: `git log -S8443 -- FILE`, or with `--all` and without a file.
10. For example: `git log --since="3 months ago" --date=short --format='%ad;%an;%s' -- firewall/ > changes.csv`. The reason is only as good as the messages.
11. For example: one huge commit per week, messages such as "update" or "fix", mixing formatting and real changes, shared accounts so that the author is always "admin", renaming and rewriting a file at the same time.
12. The diff shows **what** changed. Only the message can say **why**, and after half a year, nobody remembers it.

</details>

## Break-fix scenario

Time limit: 15 minutes. The script adds two commits to `~/menu-history`:

```bash
bash ~/learn/labs/programming/git/03-history/break.sh
```

```text
Two more commits are in ~/menu-history
```

**What Mira reports:** "Since some day in February, we earn less, but we sell the same number of drinks. Nobody has changed a price, I have asked everybody."

Find the commit, the person and the line. Then repair it with a new commit whose message names the wrong commit.

<details>
<summary>Hint</summary>

Do not trust the messages. Which commits have changed lines with prices since the beginning of February?

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/menu-history
git log --oneline --since="2026-02-01 00:00" --stat -- menu.txt
```

```text
378a498 (HEAD -> main) Add lemonade
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
b949f5a Open on Sunday
 menu.txt | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
76bf28e Update menu
 menu.txt | 1 -
 1 file changed, 1 deletion(-)
```

"Open on Sunday" is about the opening hours. Why does it touch the menu?

```bash
git show b949f5a
```

```text
commit b949f5a1e7fe68ec5f7662833659b6795b088fa9
Author: Lena <lena@example.com>
Date:   Fri Feb 20 17:58:00 2026 +0000

    Open on Sunday

diff --git a/hours.txt b/hours.txt
index f60f76a..4f39198 100644
--- a/hours.txt
+++ b/hours.txt
@@ -1,2 +1,2 @@
 Monday 7-18
-Sunday closed
+Sunday 9-14
diff --git a/menu.txt b/menu.txt
index 3a299b5..2af5ba6 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,3 +1,3 @@
-Coffee 3.50
+Coffee 3.05
 Tea 2.90
 Cocoa 3.90
```

Coffee fell from 3.50 to 3.05: two digits in the wrong order, hidden in a commit about something else. Nobody lied to Mira. Lena did not know it.

```bash
sed -i 's/Coffee 3.05/Coffee 3.50/' menu.txt
git commit -q -am "Correct coffee to 3.50, typing mistake in b949f5a"
git show --oneline -U0
```

```text
8274edf (HEAD -> main) Correct coffee to 3.50, typing mistake in b949f5a
diff --git a/menu.txt b/menu.txt
index 0bb4bc0..9caf2a5 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1 +1 @@
-Coffee 3.05
+Coffee 3.50
```

The time from question to answer was two minutes. With one topic per commit, and a look at `git diff --staged`, it would not have happened at all.

Remove the lab with `teardown.sh`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which commit is `HEAD~2`?
- The second commit of the repository
+ Two steps before the present one
- The second parent
! The second parent would be `HEAD^2`.

? Type the command that shows the history with one line per commit.
= git log --oneline
! Add `-5` for only five.

? You look for the commit that removed the text `timeout 30` from a file. Which option fits?
- `--grep="timeout 30"`
+ `-S"timeout 30"`
- `--author="timeout 30"`
! `-S` finds commits in which the number of occurrences has changed.

? What does `git show HEAD~4:hours.txt` do?
+ It prints the file as it was four commits ago
- It sets the file back to that version
- It shows four versions of the file
! Nothing on the disk changes.

? Type the option of `git log` that follows one file through a renaming.
= --follow
! It works for one file at a time.

? A price went from 3 to 4 and back to 3. What does `git diff` between the beginning and the end show?
- Two changes
+ Nothing
- An error
! Only the two ends are compared. `git log -p` shows the steps.

? What does `A..B` mean in `git log A..B`?
- All commits from A and B
+ What B has and A does not have
- The two commits A and B
! In words: what is new in B.

? `git log --grep` searches in
+ the messages
- the files
- the names of the authors
! For the content, use `-S` or `-G`.

? What does `-p` add to `git log`?
- The parents
- The path
+ The complete diff of each commit
! `p` stands for "patch".

? Your search prints nothing. What do you do before you say "it was never there"?
- Restart the terminal
+ Test the same search with something that must be found
- Search again with the same command
! An empty answer can also mean that the question was wrong.
```

## Common mistakes

- **Scrolling through the whole log.** Filter first: file, time, content.
- **Searching with `--grep` for something that is in the code.** That is the work of `-S` and `-G`.
- **Forgetting other branches.** `git log` starts at `HEAD`. Add `--all` if a commit "is missing".
- **Reading `git diff NEW OLD`** and being surprised that everything is reversed. First the old one, then the new one.
- **Trusting a message more than the diff.** The break-fix scenario shows why.

## In production

- **Release notes** are often made from `git log LAST_RELEASE..HEAD --format='- %s'`. See [Tags and releases](/programming/git/17-tags-and-releases/).
- **In an incident**, start with `git log --since=... --stat` on the repository of the affected service, **and** on those of its neighbours: network, DNS, shared modules.
- **Pipelines often have only the last commit** (a "shallow clone"). `git log` then shows one line, and `HEAD~1` fails with `unknown revision`. The page about [transfer](/programming/git/24-packs-and-transfer/) explains it.
- **On GitHub**, the button "History" of a file, and the address `.../compare/A...B` show the same information for people without a clone.

## Oral questions

1. *An error started at 13:52. How do you use Git?* Strong answer: `--since` and `--until` on the paths of the service, `--stat`, then the diff of the suspicious ones; a commit time is not the time of the deployment. ([By time](#by-time))
2. *How do you find when a line was removed?* Strong answer: `git log -S` with `-p`, `--all` if needed; why [`git blame`](/programming/git/19-investigation/) cannot do it: that command says for each **present** line who wrote it last, and this line is not there any more. ([By content](#by-content-the-pickaxe))
3. *`~` and `^`?* Strong answer: steps back along the first parent, against the choice of a parent. ([The names of commits](#the-names-of-commits))
4. *How does Git know that a file was renamed?* Strong answer: it does not store it, it compares contents; so rename and edit separately. ([Follow a renamed file](#follow-a-renamed-file))
5. *What is the difference between author date and commit date?* Strong answer: written against committed; different after copying or rewriting a commit; `--since` uses the commit date. ([By time](#by-time))

## Cheat sheet

| Question | Command |
| --- | --- |
| What happened lately? | `git log --oneline -10` |
| Who changed this file, and how? | `git log -p -- FILE` |
| Which files did each commit change? | `git log --stat` |
| What happened in this time? | `git log --since="2026-01-05 00:00" --until="..."` |
| When did this text come or go? | `git log -S"TEXT" -p` |
| Which changes touched such lines? | `git log -G"PATTERN"` |
| The story of some lines | `git log -L 10,20:FILE` |
| Before the renaming, too | `git log --follow -- FILE` |
| Compare two versions | `git diff OLD NEW -- FILE` |
| An old version of a file | `git show COMMIT:FILE` |
| Who works here? | `git shortlog -sn HEAD` |
| A list for a report | `git log --date=short --format='%ad %an %s'` |

## Primary sources

- [Pro Git: Viewing the commit history](https://git-scm.com/book/en/v2/Git-Basics-Viewing-the-Commit-History)
- [git-log](https://git-scm.com/docs/git-log)
- [gitrevisions: all ways to name a commit](https://git-scm.com/docs/gitrevisions)

```next
You find any change in seconds, also one that somebody has hidden in a commit about something else.
You show Lena the history of the reports. In the very first commit, there is a file `settings.env`, and in it the password of the mail account. "I only typed `git add .`," she says.
/programming/git/04-ignoring-files/ | Ignoring, moving and deleting files
```
