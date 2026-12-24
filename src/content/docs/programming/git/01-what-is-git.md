---
title: What is Git?
description: Why copies of files are not enough, what a snapshot, a repository and a commit are, and your first three saved versions.
sidebar:
  label: What is Git?
  order: 1
---

*You need no knowledge of Git for this page. Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 60 minutes with the lab.*

```story
You look after the computers of the Blue Cup, a café with four shops. It belongs to Mira. Lena works at the counter, and lately more and more with you.
Saturday, half past nine. In all four shops, the screen shows the new menu. And in all four, a cappuccino costs **0.42**.
You open the shared folder. There is `menu.txt`, `menu-new.txt`, `menu-final.txt`, `menu-final2.txt` and `menu-final-REALLY.txt`. Mira says she did not touch it. Lena says she only changed the tea.
Which file was right yesterday? Who changed the price? And why does nobody know?
```

```guess
? Git is used by nearly every software company. Who wrote the first version, and for how long did they work on it before it could store itself?
- A company, in two years
- A university, in one year
+ One person, in a few days
! Linus Torvalds, who also started Linux, began in April 2005, because the tool that the Linux developers had used was no longer free for them. After a few days, Git kept its own source code in Git.
```

## The basics first

### The problem with copies

Everybody invents the same system: before a change, make a copy with a new name.

```tree
title A folder that everybody knows
folder shared | the common folder of the Blue Cup
  file menu.txt | old? or the one that the screens read?
  file menu-new.txt | new since when?
  file menu-final.txt | not final
  file menu-final2.txt | by whom?
  file menu-final-REALLY.txt | the one with the wrong price
```

It answers none of the questions that matter:

```cards
clock | When? | Which file is newer? The time of a file changes with every copy
person | Who? | Two people can write the file. Nobody signs a change
question | What? | Five files with 40 lines each. Where is the difference?
letter | Why? | Was 0.42 a mistake, or a special offer?
```

A program that answers these four questions is called a **version control system**. Git is one, and today it is by far the most common.

### A photo album of your folder

Think of a photo album. When your folder is in a state that you want to remember, you take a photo of **the whole folder**, and write on the back: who, when and why. Then you go on working. The photo does not change any more.

```scene
title Each commit is a photo of the whole folder
w folder 8,0.5 "Your folder" "you work here"
a camera 40,0.5 "Commit 1" "Monday"
b camera 68,0.5 "Commit 2" "Tuesday"
c camera 96,0.5 "Commit 3" "Friday"
step The folder has a menu. You take the first photo and write "Add the menu" on the back. | w>a "Add the menu" blue | hi a
step You add tea to the menu. The second photo shows the folder with tea. The first one still shows it without. | w>b "Add tea" green | hi b
step A new price. Third photo. Every photo knows the one before it, so together they are a history. | w>c "Raise the price" orange | hi c
step On Saturday, something is wrong. You open the album and compare the photos. | c>b "what is different?" red | hi b,c
```

In the language of Git:

| Word | In the picture | What it is |
| --- | --- | --- |
| **Repository**, or repo | The album | The place where Git keeps all versions. It is a hidden directory with the name `.git` in your folder |
| **Commit** | One photo with its text | One saved state of all files, with author, time, message, and a link to the commit before it |
| **Working directory** | Your folder | The normal files that you see and edit |
| **History** | All photos in order | The chain of commits |

### Three commands, and you have a history

First, install Git and look at the version:

```bash norun
sudo apt install git
```

On Windows, install *Git for Windows* (from git-scm.com, or with `winget install Git.Git`). It brings its own terminal, *Git Bash*, in which the commands of this course work.

```bash
git --version
```

```text
git version 2.53.0
```

Git signs every commit with your name. So tell it once who you are. Use your own name and address:

```bash
git config --global user.name "You"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
```

- `git config` writes a setting.
- `--global` means: for all repositories of this user on this computer. The settings are in the file `~/.gitconfig`.
- `init.defaultBranch main` sets a name that you will understand on the page about [branches](/programming/git/07-branches/). Without it, `git init` prints a long hint. It counts only for repositories that you make from now on.

Commands that work are silent. No output is good news. Now make a folder with one file:

```bash
mkdir ~/bluecup
cd ~/bluecup
echo "Coffee 3.50" > menu.txt
```

**Command 1: turn the folder into a repository.** You do this once per project.

```bash
git init
```

```text
Initialized empty Git repository in /home/you/bluecup/.git/
```

A second `git init` in the same folder does no harm. It only says `Reinitialized existing Git repository`, and all your commits stay.

**Command 2: choose what goes on the photo.**

```bash
git add menu.txt
```

**Command 3: take the photo.**

```bash
git commit -m "Add the menu"
```

```text
[main (root-commit) 8431215] Add the menu
 1 file changed, 1 insertion(+)
 create mode 100644 menu.txt
```

`-m` stands for "message", the text on the back of the photo. Read the answer from left to right:

```boxes
title What git commit tells you
row Line 1
seg main | a line of commits, later more | blue
seg (root-commit) | the very first photo of this album | gray
seg 8431215 | the short name of this commit | purple
seg Add the menu | your message | green | 2
row Line 2
seg 1 file changed | compared with the photo before | blue
seg 1 insertion(+) | one line is new | green
row Line 3
seg create mode 100644 | a new, normal file. The number is its kind and its permissions | gray
seg menu.txt | its name | blue
```

The short name is different on your computer. You will soon see why.

Careful with the word *branch*: a branch of the café is a shop, such as the one at the harbour. A branch **in Git** is the name of a line of commits, and here it is `main`. The two have nothing to do with each other. Git's branches get [their own page](/programming/git/07-branches/).

:::tip[First visit?]
Learn `git init`, `git add`, `git commit -m` and `git log`, and the picture of the photo album. That is enough for a first day. The rest of this page explains what stands behind it.
:::

## Why this matters

A team kept the configuration of its load balancer in a shared folder. On a Friday, a colleague changed a timeout and saved the file. On Monday, every tenth order failed. Three people compared the server with their memory for five hours. The old file had been overwritten, and the backup was from the middle of the month.

With Git, the question "what has changed since Friday?" is one command and takes a second. The way back is a second command. And the message on the back of the photo would have said **why** the timeout was changed, so nobody would have to guess whether it may be changed back.

This is the reason why whole data centres are described in Git today: scripts, server settings, network rules and Kubernetes files. The method is named **infrastructure as code**, and Git is its memory.

## Objectives

After this page you can:

- explain what a version control system does that copies of files cannot do
- say what a repository, a commit and a working directory are
- create a repository and save three versions
- read a simple `git log`
- say where Git stores your data, and what happens if `.git` is deleted
- tell Git and GitHub apart

## Prerequisites

You need the first steps in the [shell](/linux/01-shell/): a terminal, `cd`, `ls`, `echo` with `>`, and creating a file.

## Mental model

```mermaid
flowchart RL
  C["Commit 3<br/>Raise the price"] --> B["Commit 2<br/>Add tea"]
  B --> A["Commit 1<br/>Add the menu"]
```

The arrows point **back**. This is not a mistake in the picture. When you took the first photo, there was no second one, so the first cannot know it. The second one knows its predecessor, called the **parent**. Git goes from the newest commit back to the oldest, never the other way.

Keep three sentences in mind. They stay true for the whole course:

1. A commit is a **snapshot** of all files, not a list of changes.
2. A commit never changes after it was made.
3. Each commit knows its parent.

## In depth

### More photos

Add a line to the menu, and take the next photo. `>>` adds to the end of a file. (A single `>` would replace the file.)

```bash
echo "Tea 2.90" >> menu.txt
git add menu.txt
git commit -m "Add tea"
```

```text
[main c6330f5] Add tea
 1 file changed, 1 insertion(+)
```

This time, there is no `(root-commit)`, because this photo has a parent. And a third one. Here, `sed -i` replaces a text in a file. You can also open the file in `nano` and change it by hand:

```bash
sed -i 's/Coffee 3.50/Coffee 3.70/' menu.txt
git add menu.txt
git commit -m "Raise the coffee price"
```

```text
[main 8e8f01e] Raise the coffee price
 1 file changed, 1 insertion(+), 1 deletion(-)
```

One line has a new text, and Git says "1 insertion, 1 deletion". For Git, a changed line is an old line that goes away and a new one that comes.

### Look into the album

```bash
git log
```

```text
commit 8e8f01e85cc1817d5c901e3dd89f728c6d8a94ef (HEAD -> main)
Author: You <you@example.com>
Date:   Mon Mar 2 09:11:00 2026 +0000

    Raise the coffee price

commit c6330f54f0bffca832e836c1563473e7d69d84c9
Author: You <you@example.com>
Date:   Mon Mar 2 09:09:00 2026 +0000

    Add tea

commit 843121549d5e67948a850154a93dd86ca3ab229f
Author: You <you@example.com>
Date:   Mon Mar 2 09:07:00 2026 +0000

    Add the menu
```

The newest commit is at the top. Each one has:

- `commit` and 40 characters: its full name, called the **hash**.
- `(HEAD -> main)`: "you are here". More about it with [branches](/programming/git/07-branches/).
- `Author`: name and address from your `git config`.
- `Date`: the time. `+0000` is the distance to world time, here none. In Kathmandu, it would be `+0545`.
- The message, moved to the right by four spaces.

If the list is longer than the screen, Git opens it in a **pager**, the program `less`. Space goes on, and `q` leaves it. Many beginners think that Git hangs here. It only waits for your `q`. For one command without the pager, put the option **before** the command: `git --no-pager log`. For always: `git config --global core.pager cat`. In a script or behind a `|`, Git uses no pager by itself.

One line per commit is often better:

```bash
git log --oneline
```

```text
8e8f01e (HEAD -> main) Raise the coffee price
c6330f5 Add tea
8431215 Add the menu
```

### What exactly has changed?

```bash
git show
```

```text
commit 8e8f01e85cc1817d5c901e3dd89f728c6d8a94ef (HEAD -> main)
Author: You <you@example.com>
Date:   Mon Mar 2 09:11:00 2026 +0000

    Raise the coffee price

diff --git a/menu.txt b/menu.txt
index 964090b..17022be 100644
--- a/menu.txt
+++ b/menu.txt
@@ -1,2 +1,2 @@
-Coffee 3.50
+Coffee 3.70
 Tea 2.90
```

Without a name, `git show` shows the newest commit: first who, when and why, then the difference to its parent. For now, look only at the last lines. The line with `-` was there before, and the line with `+` is there now. The next page explains the rest.

Now you can answer the four questions of the beginning. When, who and why are at the top, and what is at the bottom.

### Why the name of a commit is so strange

Why `8431215` and not "version 1"? Because nobody gives out the numbers. Lena can make commits on her laptop in the train, and you at home, without asking each other. If both counted, both would have a "version 4".

So Git calculates the name **from the content**. It puts the files, the author, the time, the message and the name of the parent into a calculation, a **hash function** (named SHA-1). Out come 40 characters. The same input always gives the same output. One changed letter gives a completely different one.

```scene
title The name of a commit is calculated from everything in it
f file 10,0 "Files" "menu.txt"
w person 10,1 "Author and time"
m letter 10,2 "Message"
h gear 55,1 "SHA-1" "a calculation"
o passport 95,1 "8431215..." "the name"
step All parts of the commit go into the calculation, also the name of the parent. | f>h "" blue ; w>h "" green ; m>h "" orange | hi h
step Out comes a name with 40 characters. | h>o "" purple | hi o
step Change one letter in the message or one byte in a file, and the name is a completely different one. | m>h "one letter" red ; h>o "new name" red | hi o
```

This has two useful results:

- Two commits with the same name have the same content. So comparing two huge projects is quick: compare two names.
- Nobody can secretly change an old commit. Its name would change, and then the names of all commits after it, too.

You never type all 40 characters. The first 7 are normally enough, as long as no other object in the repository begins with them.

:::note[Why are the names on your computer different?]
Your name and your clock are part of the calculation. On these pages, all outputs are real, but the hashes belong to our commits. Use your own from `git log --oneline`.
:::

### Where are all these versions?

In your folder, there is still only one `menu.txt`. No `menu-final2.txt`. So where are the old ones?

```bash
ls -a
```

```text
.  ..  .git  menu.txt
```

`-a` also shows hidden names, those that begin with a dot. `.git` **is** the repository. All versions, messages and settings of this project are in it:

```tree
title What belongs to whom
folder bluecup | the project
  file menu.txt | the working directory: you edit this
  folder .git | the repository: Git edits this, and you do not
    folder objects | all versions of all files, compressed
    folder refs | names, such as branches
    file HEAD | where you are now
    file config | settings for this one project
```

- Delete `menu.txt`, and Git can bring it back.
- Delete `.git`, and the history is gone. The normal files stay.
- Copy the whole folder, and the copy has the complete history, too.

Try the first one. `git restore` gets the last saved version of a file:

```bash
rm menu.txt
ls
git restore menu.txt
cat menu.txt
```

```text
Coffee 3.70
Tea 2.90
```

The first `ls` prints nothing, because the only visible file was gone. Then it is back.

:::caution[Not a backup by itself]
`.git` is on the same disk as your files. If the disk dies, both die. Only a copy on another computer helps. This is what [remote repositories](/programming/git/13-remotes/) are for.
:::

### A snapshot, not a list of changes

Git shows you differences all the time, so people think that it stores differences. It is the other way round: **it stores complete states, and calculates the difference when you ask.**

Is this not a waste? If 1 of 500 files has changed, does the next commit store 500 files again? No. For the 499 others, it only notes "the same as before", because equal content has the same hash and is stored once. The page about [objects](/programming/git/22-objects/) shows it on the disk.

Why do you need to know this? Because it explains a lot later: Git can show any old state immediately, without calculating through all changes from the beginning. And it can compare any two commits, also those that are not neighbours.

### Git, GitHub and GitLab

```cards
tool | Git | The program on your computer. It needs no internet, no account and no company. This stage uses only Git
cloud | GitHub, GitLab, Bitbucket | Websites that keep a copy of your repositories, and add pull requests, reviews, issues and automation
server | Your own server | Any Linux machine with SSH can do the same job, without the website
```

Git is **distributed**: everybody has the whole history, not only the last version. If GitHub is down for an hour, you can still commit, look back and compare. Older systems such as Subversion (SVN) keep the history only on a central server, so they need it for nearly everything.

### "Please tell me who you are"

This happens on a new server, or as another user such as `root`:

```text title="Example"
Author identity unknown

*** Please tell me who you are.
```

Git does not know your name on this computer. The commit was **not** made, but nothing is lost: everything that you have added is still waiting. Set `user.name` and `user.email` as above, and repeat the same `git commit -m "..."`.

:::tip[Caught in an editor?]
If you forget `-m "..."`, Git opens an editor and waits for your message. In *nano* (it lists its keys at the bottom of the screen), `Ctrl+O`, `Enter`, `Ctrl+X` saves and leaves. If you see many `~` at the left, it is *vi*: press `Esc`, type `:wq`, `Enter`. Leaving with an empty message stops the commit, and nothing is lost.
:::

### Get help

```bash norun
git help commit
git commit -h
```

`git help commit` opens the full manual page, the same as `man git-commit`. `-h` prints a short list of the options in the terminal. `git help -a` lists all commands. `git help -g` lists guides about ideas instead of commands, for example `git help glossary`, a dictionary of all the words of Git. In these texts, `<file>` in angle brackets means: put your own value here, without the brackets.

## Worked example

**Problem:** it is Saturday again. The menu shows a wrong price. When did it happen, who did it, and what was the price before?

Let us first make the mistake, in the name of Lena. `--author` writes another author into the commit:

```bash
sed -i 's/Coffee 3.70/Coffee 0.37/' menu.txt
git add menu.txt
git commit -q --author "Lena <lena@example.com>" -m "Update menu"
```

(`-q` stands for "quiet": no output.)

1. **Look at the present.** `cat menu.txt` shows the wrong price:

   ```bash
   cat menu.txt
   ```

   ```text
   Coffee 0.37
   Tea 2.90
   ```

2. **When and who?** Ask only for the last two commits. `-2` limits the number:

   ```bash
   git log -2
   ```

   ```text
   commit 652c28c930ccb4e59f2b1bab516d38fb55b95464 (HEAD -> main)
   Author: Lena <lena@example.com>
   Date:   Mon Mar 2 09:17:00 2026 +0000

       Update menu

   commit 8e8f01e85cc1817d5c901e3dd89f728c6d8a94ef
   Author: You <you@example.com>
   Date:   Mon Mar 2 09:11:00 2026 +0000

       Raise the coffee price
   ```

3. **What exactly?** `git show` for the newest commit, and only the changed lines at the end:

   ```bash
   git show --oneline
   ```

   ```text
   652c28c (HEAD -> main) Update menu
   diff --git a/menu.txt b/menu.txt
   index 17022be..2b51ac2 100644
   --- a/menu.txt
   +++ b/menu.txt
   @@ -1,2 +1,2 @@
   -Coffee 3.70
   +Coffee 0.37
    Tea 2.90
   ```

   3.70 became 0.37. The digits were typed in the wrong order.
4. **Repair it.** Write the right price and commit it, with a message that explains it:

   ```bash
   sed -i 's/Coffee 0.37/Coffee 3.70/' menu.txt
   git add menu.txt
   git commit -m "Correct the coffee price, 0.37 was a typing mistake"
   ```

   ```text
   [main 1d2b586] Correct the coffee price, 0.37 was a typing mistake
    1 file changed, 1 insertion(+), 1 deletion(-)
   ```

Two minutes instead of a lost Saturday. Notice what we did **not** do: we did not delete the wrong commit. It happened, and the history says so. And notice what was missing: "Update menu" says nothing. If the message had been "Correct the spelling, no new prices", everybody would have seen at once that the 0.37 was an accident. [Good commits](/programming/git/06-good-commits/) is about this.

## Demo lab

The files are in [`labs/programming/git/01-what-is-git`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/01-what-is-git). If you do not have them yet, this downloads them, together with all other labs, into `~/learn`:

```bash norun
git clone https://github.com/prasaisushant/learn.git ~/learn
```

You just used Git to copy a complete repository from another computer. More about it in stage 3. If you have `~/learn` already, run `git -C ~/learn pull` to get the newest labs. (`-C` says in which directory Git shall work.)

1. Create the directory `~/recipes` and turn it into a repository.
2. Create `tea.txt` with one line: `Tea: 3 minutes`. Commit it with a good message.
3. Create `cake.txt` with one line of your choice. Commit it.
4. The tea is too weak. Change the time to 4 minutes, and commit this, too.
5. Look at your history with `git log --oneline`. Expected: three lines, the newest at the top.
6. Run the check:

   ```bash norun
   bash ~/learn/labs/programming/git/01-what-is-git/check.sh
   ```

<details>
<summary>Solution</summary>

```bash
mkdir ~/recipes
cd ~/recipes
git init -q
echo "Tea: 3 minutes" > tea.txt
git add tea.txt
git commit -q -m "Add the tea recipe"
echo "Cake: 40 minutes at 180 degrees" > cake.txt
git add cake.txt
git commit -q -m "Add the cake recipe"
echo "Tea: 4 minutes" > tea.txt
git add tea.txt
git commit -q -m "Let the tea stand longer, 3 minutes were too weak"
bash ~/learn/labs/programming/git/01-what-is-git/check.sh
```

```text
ok     the directory is a repository of its own
ok     there are at least three commits
ok     tea.txt and cake.txt are in the last commit
ok     tea.txt was changed after its first commit
ok     nothing is left uncommitted
5 of 5 correct
```

</details>

To remove the lab, delete the directory: `rm -rf ~/recipes`. The repository goes with it, because it is inside.

## Exercises

**Recall**

1. Which four questions does Git answer about a change?
2. What is stored in `.git`, and what happens if you delete it?
3. Why do the arrows between commits point back?

**Apply**

4. In `~/bluecup`, add a file `hours.txt` with the line `Monday 7-18`, and commit it.
5. Show the history of `~/bluecup` with one line per commit. How many commits are there?
6. Delete `hours.txt` with `rm`, and bring it back.

**Troubleshoot**

7. A colleague types `git log` and says: "Now my terminal hangs, there is only a colon at the bottom." What has happened?
8. Somebody runs `git commit` in their home directory and gets `fatal: not a git repository (or any of the parent directories): .git`. What does it mean?
9. Lena asks: "I have the same three commits as you, but my hashes are different. Is my repository broken?"

**Design**

10. Which of these belong into Git: a shell script, a database backup of 20 GB, the configuration of a web server, a password?
11. A colleague wants to keep `config-old`, `config-old2` and `config-new` in the repository, "to be safe". What do you say?
12. Your company has "Git in the cloud". The internet fails for a day. What can the team still do, and what not?

<details>
<summary>Solutions</summary>

1. When, who, what and why.
2. All versions, messages, names and settings. Without it, the normal files stay, but the history is gone, and the folder is no repository any more.
3. A commit stores the name of its parent. The parent was made earlier and never changes, so it cannot know its children.
4. ```bash
   cd ~/bluecup
   echo "Monday 7-18" > hours.txt
   git add hours.txt
   git commit -m "Add the opening hours"
   ```

   ```text
   [main 80147a2] Add the opening hours
    1 file changed, 1 insertion(+)
    create mode 100644 hours.txt
   ```

5. ```bash
   git log --oneline
   ```

   ```text
   80147a2 (HEAD -> main) Add the opening hours
   1d2b586 Correct the coffee price, 0.37 was a typing mistake
   652c28c Update menu
   8e8f01e Raise the coffee price
   c6330f5 Add tea
   8431215 Add the menu
   ```

   Six commits.
6. ```bash
   rm hours.txt
   git restore hours.txt
   cat hours.txt
   ```

   ```text
   Monday 7-18
   ```

7. Nothing hangs. The long output is shown in the pager `less`, which waits for a key. `q` leaves it.
8. Git looked for a directory `.git` here and in all directories above, and found none. They must first `cd` into the project, or create a repository with `git init`.
9. No. Author and time are part of the calculation. Different time, different hash.
10. The script and the configuration: yes. The backup: no, it is huge, and nobody compares its lines. The password: never, because the history keeps it even after you delete it.
11. The old versions are already in the history, with date and reason. Extra copies bring back the old question which one is right. One file, one name.
12. They can commit, compare, look back and work on branches, because everybody has the whole history. They cannot exchange new commits through the website, open pull requests, or run automation there.

</details>

## Break-fix scenario

Time limit: 15 minutes. The script creates the repository `~/broken-menu`:

```bash
bash ~/learn/labs/programming/git/01-what-is-git/break.sh
```

```text
Broken. Your repository is /home/you/broken-menu
```

**What Lena reports:** "I have added the menu of the harbour branch, in `branches/harbour/harbour.txt`. I ran `git init` first, as you showed me. But when I look into the big repository, my file is not there."

Find out what is wrong, and bring `harbour.txt` into the history of `~/broken-menu`. Expected at the end, in `~/broken-menu`:

```bash norun
git log --oneline --stat
```

The option `--stat` lists the files of each commit. `branches/harbour/harbour.txt` must be there.

<details>
<summary>Hint</summary>

`git init` is needed once per project, not once per directory. Where are directories with the name `.git`? The command `find ~/broken-menu -name .git` shows them.

</details>

<details>
<summary>Solution</summary>

```bash
find ~/broken-menu -name .git
```

```text
/home/you/broken-menu/.git
/home/you/broken-menu/branches/harbour/.git
```

There are two albums, one inside the other. In `branches/harbour`, Git finds the inner one first and uses it. The outer one does not look into a directory that belongs to another repository.

The inner one has no commits yet, so nothing is lost if it goes. Check this first, then delete it:

```bash
cd ~/broken-menu/branches/harbour
git log
```

```text
fatal: your current branch 'main' does not have any commits yet
```

```bash
rm -rf .git
cd ~/broken-menu
git add branches/harbour/harbour.txt
git commit -q -m "Add the menu of the harbour branch"
git log --oneline --stat
```

```text
a95b556 (HEAD -> main) Add the menu of the harbour branch
 branches/harbour/harbour.txt | 1 +
 1 file changed, 1 insertion(+)
a008b0e Add menu
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
```

`--stat` adds the files of each commit. The number is how many lines were changed, and `+` means that a line was added (`-` means removed).

If the inner repository had commits, you would not simply delete it. The page about [submodules](/programming/git/29-submodules/) shows what to do then.

Clean up with `bash ~/learn/labs/programming/git/01-what-is-git/teardown.sh`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is a commit?
- A list of the lines that you typed today
+ A saved state of all files, with author, time and message
- A copy of the folder on a server
! A photo of the whole folder. Git calculates differences when you ask for them.

? Type the command that turns the current directory into a repository.
= git init
! It creates the hidden directory `.git`. You need it once per project.

? What does a commit know?
+ Its parent
- Its children
- The commits of your colleagues
! The parent existed first. Children come later, and a commit never changes.

? Where is the history of a new repository stored?
- On GitHub
- In your home directory, for all projects together
+ In `.git` in the project directory
! Git itself needs no server and no account.

? `git log` fills the screen and waits. Type the key that leaves it.
= q
! The pager `less` is running. Space goes to the next page.

? Why are commits not numbered 1, 2, 3?
- Hashes are shorter
+ People make commits without asking each other, so nobody could give out the numbers
- To make them secret
! The name is calculated from the content, so no central place is needed.

? Two commits have the same files and the same message, but were made one minute apart. Are their hashes equal?
- Yes
+ No
! The time is part of the calculation.

? You deleted `menu.txt` by mistake. It is in the last commit. Type the command that brings it back.
= git restore menu.txt
= git checkout menu.txt
= git checkout -- menu.txt
! `git restore` takes the last saved version. `git checkout -- menu.txt` is the older way to write it.

? What is the difference between Git and GitHub?
+ Git is the program, GitHub is a website that stores repositories
- They are two names for the same thing
- Git is the free version of GitHub
! GitLab and Bitbucket are other such websites.

? Somebody deletes the directory `.git`. What is left?
- Nothing
+ The current files, without their history
- The history, without the files
! The working directory consists of normal files.
```

## Common mistakes

- **`git init` in the home directory.** Then everything you own belongs to one repository. Remove it with `rm -rf ~/.git`, after a look at `git -C ~ log` to be sure that nothing useful is in it.
- **`git init` again in a subdirectory.** One project, one repository.
- **Editing files in `.git`.** Leave it to Git until stage 5.
- **Waiting too long.** One commit after a week of work is one photo of a finished house. You cannot see how it was built, and you cannot go back one step.
- **Thinking that Git saves by itself.** Only what you commit is saved.

## In production

- **Servers and Kubernetes:** Kubernetes is a system that runs programs on many servers at once. Together, these servers are called a *cluster*. A tool such as Argo CD reads a Git repository all the time and makes the cluster look like the newest commit. There, a commit is not a note about a change. It **is** the change.
- **Audits:** "Who opened this port, when, and who agreed?" In a repository with reviews, the answer is a link.
- **`etckeeper`** is a small tool that keeps `/etc` of a server in Git and commits after each package installation. It is a quick first step for a server that was always changed by hand.
- **Images:** a *container image* is a packed program together with all files that it needs. Never copy `.git` into one. It makes the image larger, and it hands your whole history to everybody who has the image.

## Oral questions

1. *What does Git give you that a daily backup does not?* Strong answer: who and why, small steps instead of days, comparing any two versions, parallel work; and that Git does not replace a backup. ([The problem with copies](#the-problem-with-copies))
2. *Does Git store snapshots or differences?* Strong answer: snapshots; equal content is stored once; differences are calculated for display. ([A snapshot, not a list of changes](#a-snapshot-not-a-list-of-changes))
3. *How is the name of a commit made, and what follows from it?* Strong answer: a hash over content, author, time, message and parent; no central numbers; old commits cannot be changed unnoticed. ([Why the name of a commit is so strange](#why-the-name-of-a-commit-is-so-strange))
4. *What does "distributed" mean?* Strong answer: every clone has the full history and works offline; a server is only a common meeting point. ([Git, GitHub and GitLab](#git-github-and-gitlab))
5. *What is in `.git`?* Strong answer: objects, references, `HEAD`, configuration; deleting it removes the history and not the files. ([Where are all these versions?](#where-are-all-these-versions))

## Cheat sheet

| Task | Command |
| --- | --- |
| Say who you are, once | `git config --global user.name "NAME"`, `user.email` |
| Start a repository | `git init` |
| Choose a file for the next commit | `git add FILE` |
| Save | `git commit -m "WHY"` |
| Read the history | `git log`, `git log --oneline` |
| Show the last commit | `git show` |
| Bring back a deleted file | `git restore FILE` |
| Leave the pager | `q` |
| Get help | `git help COMMAND`, `git COMMAND -h` |

## Primary sources

- [Pro Git: What is Git?](https://git-scm.com/book/en/v2/Getting-Started-What-is-Git%3F)
- [Pro Git: A short history of Git](https://git-scm.com/book/en/v2/Getting-Started-A-Short-History-of-Git)
- [gittutorial](https://git-scm.com/docs/gittutorial) and [gitglossary](https://git-scm.com/docs/gitglossary)
- [git-init](https://git-scm.com/docs/git-init), [git-commit](https://git-scm.com/docs/git-commit)

```next
You can answer when, who, what and why for every change, and you never need `menu-final2.txt` again.
Lena tries it at once. She changes the menu, runs `git commit -m "New prices"`, and Git answers: "no changes added to commit". She has changed the file. She can see it on the screen. Why does Git say that there is nothing?
/programming/git/02-three-places/ | Working directory, index and commits
```
