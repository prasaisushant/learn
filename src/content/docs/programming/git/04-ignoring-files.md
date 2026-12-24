---
title: Ignoring, moving and deleting files
description: What belongs into a repository, all patterns of .gitignore, why ignoring does not work for tracked files, and git rm, git mv and git clean.
sidebar:
  label: Ignoring, moving and deleting files
  order: 4
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
Lena reads about `.gitignore`, writes `settings.env` into it, and is relieved. The password is ignored now.
The next day, she changes the password, for safety. `git status` says: "modified: settings.env".
"I told it to look away," she says. "Why is it still looking?"
```

```guess
? A file is in the last commit. You write its name into `.gitignore`. What happens?
- Git removes it from the repository
- Git stops watching it
+ Nothing at all
! `.gitignore` is only about files that Git does **not** track yet. A tracked file stays tracked. You must take it out yourself, with one more command.
```

## The basics first

### What belongs into the album, and what does not

You take photos of your work, not of the rubbish bin. A simple question decides: **was it written by a person, or can it be made again?**

```cards
yes | Yes: written by people | Scripts, source code, configuration, documentation, the menu
no | No: can be made again | Built programs, downloaded packages (`node_modules`, `.venv`), reports that a script writes
no | No: changes all the time | Logs, caches, temporary files, databases
lock | Never: secrets | Passwords, private keys, tokens. The history keeps them, also after you delete them
person | No: only yours | Settings of your editor, `.DS_Store` of a Mac, `*.swp` of vim
```

### Tell Git to look away

```bash
mkdir ~/sales
cd ~/sales
git init -q
echo 'date > today.log' > report.sh
echo "started" > today.log
echo "MAIL_PASSWORD=not-a-real-one" > settings.env
git status -s
```

```text
?? report.sh
?? settings.env
?? today.log
```

Three files, and only `report.sh` belongs into the repository. Write the names of the others into a file with the name `.gitignore`, one per line:

```bash
printf '%s\n' "*.log" "settings.env" > .gitignore
cat .gitignore
git status -s
```

```text
*.log
settings.env
?? .gitignore
?? report.sh
```

`*.log` stands for all names that end in `.log`. Both files are still on the disk, but Git does not mention them any more, and `git add .` does not take them:

```bash
git add .
git commit -m "Add the report script"
```

```text
[main (root-commit) 67374c2] Add the report script
 2 files changed, 3 insertions(+)
 create mode 100644 .gitignore
 create mode 100644 report.sh
```

`.gitignore` itself belongs into the repository. So everybody in the team ignores the same things.

:::tip[First visit?]
Learn the four lines above, and the rule "ignoring works only for files that are not tracked yet". Look at the table of patterns when you need it.
:::

## Why this matters

A developer started a small project and typed `git add .` on the first day. In the folder was a `.env` file with the key of a cloud account. They noticed it an hour later, deleted the file, committed, and pushed. The newest version was clean.

The key was still in the first commit. Programs search public repositories for such keys all day long, in the **history**, too. Nine minutes after the push, somebody else was starting servers in the cloud account. The next morning, the bill was five digits long.

A `.gitignore` with ten lines, written **before** the first `git add`, costs one minute. What to do if it is already too late is on the page about [secrets in the history](/programming/git/21-secrets/). The first step there is not a Git command. It is to make the key useless.

## Objectives

After this page you can:

- decide what belongs into a repository
- write a `.gitignore` with patterns, directories and exceptions
- find out which rule ignores a file
- take a tracked file out of Git and keep it on the disk
- delete, rename and clean up files in a safe way

## Prerequisites

- [Working directory, index and commits](/programming/git/02-three-places/): tracked and untracked, `git status -s`

## Mental model

```mermaid
flowchart TB
  F["A file on the disk"] --> Q1{"Is it tracked<br/>(in the index)?"}
  Q1 -->|yes| T["Git watches it.<br/>.gitignore does not matter"]
  Q1 -->|no| Q2{"Does a rule in<br/>.gitignore fit?"}
  Q2 -->|yes| I["Ignored: not shown,<br/>not added by git add ."]
  Q2 -->|no| U["Untracked: shown as ??"]
```

The first question is asked first. That is the whole secret of Lena's problem. `.gitignore` is not a wall between Git and a file. It is a note for the doorman: "do not let these in". Whoever is already inside stays inside.

## In depth

### The patterns

```bash
mkdir ~/patterns
cd ~/patterns
git init -q
mkdir -p build docs/build logs branches/harbour
touch app.sh app.log build/app docs/build/index.html logs/old.txt branches/harbour/today.log branches/harbour/menu.txt keep.log todo.txt docs/todo.txt
cat > .gitignore <<'EOT'
# generated files
*.log
!keep.log
build/
/todo.txt
logs/*
!logs/README
EOT
git status -s -uall
```

```text
?? .gitignore
?? app.sh
?? branches/harbour/menu.txt
?? docs/todo.txt
?? keep.log
```

(`-uall` lists each untracked file. Without it, Git prints only the name of a new directory.) Go through the rules, one by one:

| Rule | Meaning | What it did here |
| --- | --- | --- |
| `# ...` | A comment. Only at the **beginning** of a line | |
| `*.log` | Each file with this ending, in every directory. On Linux, `B.LOG` is another ending | `app.log` and `branches/harbour/today.log` are gone from the list |
| `!keep.log` | An exception: do **not** ignore this one | `keep.log` is there |
| `build/` | With `/` at the end: only directories of this name, in every depth | Also `docs/build/` is gone |
| `/todo.txt` | With `/` at the beginning: only next to this `.gitignore` | `todo.txt` is gone, `docs/todo.txt` is not |
| `logs/*` | Everything in `logs`, but not the directory itself | `logs/old.txt` is gone |

Other useful characters:

| Pattern | Fits |
| --- | --- |
| `?` | Exactly one character: `log?.txt` fits `log1.txt` |
| `[0-9]` | One of these characters |
| `*` | Any number of characters, but never a `/` |
| `**/` | Any number of directories, also none: `docs/**/draft.txt` |
| `\#name`, `\!name` | A name that really begins with `#` or `!` |

Three rules about the rules:

1. **The last fitting line wins.** So exceptions stand **below** the rule that they make an exception from.
2. **A `/` in the beginning or the middle** ties the pattern to the directory of the `.gitignore`. Without one, it fits in every depth. So `docs/draft.txt` does not fit `old/docs/draft.txt`.
3. **Git does not look into an ignored directory.** After `logs/`, an exception `!logs/README` has no effect, because Git never goes in. Ignore the **content**, `logs/*`, and exceptions work.

The third one is by far the most common reason for "my exception does not work". And it counts for **each** directory on the way. Say that everything in `data` shall be ignored, except `data/archive/index.txt`. Then there are two doors, and you must open both:

```tree
title Two doors on the way to one file
folder data | door 1: ignore the content, `data/*`, and not the directory itself
  file big.csv | ignored
  folder archive | door 2: open it with `!data/archive/`, then ignore its content, `data/archive/*`
    file old.csv | ignored
    file index.txt | the exception: `!data/archive/index.txt`
```

As rules, in this order:

```text title=".gitignore"
data/*
!data/archive/
data/archive/*
!data/archive/index.txt
```

A comment behind a rule is a trap. `*.log # all logs` is **one** long pattern for a file with this strange name, so it fits nothing. Write comments on a line of their own.

If there are several `.gitignore` files, the one closest to the file wins. An exception in `docs/.gitignore` beats a rule at the top, but only for `docs`.

### Which rule is it?

Instead of thinking, ask:

```bash
git check-ignore -v app.log docs/build/index.html keep.log
```

```text
.gitignore:2:*.log	app.log
.gitignore:4:build/	docs/build/index.html
.gitignore:3:!keep.log	keep.log
```

File, line number, rule, and then the file that you asked about. For `keep.log`, the line with `!` wins, so it is **not** ignored. `-v` stands for "verbose". If nothing is printed for a file, there are two possible reasons: no rule fits, or the file is tracked already, so that no rule matters. (With `--no-index`, the command tests the rules for a tracked file, too.) To see all ignored files:

```bash
git status -s --ignored
```

```text
?? .gitignore
?? app.sh
?? branches/
?? docs/
?? keep.log
!! app.log
!! branches/harbour/today.log
!! build/
!! docs/build/
!! logs/
!! todo.txt
```

`!!` is the sign for "ignored". (Of `logs/`, only the directory is named: everything in it is ignored, so Git keeps the list short.) And if you want to add an ignored file in spite of the rule, `git add -f FILE` does it (`f` stands for "force").

### Where can the rules stand?

```tree
title Three places for rules
person ~/.config/git/ignore | only for you, in all repositories: your editor, your operating system
folder project
  file .gitignore | for everybody who works here. It is committed
  folder docs
    file .gitignore | extra rules for this directory and below
  folder .git
    file info/exclude | only for you, only in this repository. It is not committed
```

The rubbish of **your** editor does not belong into the `.gitignore` of the project. Others have other editors. Put it into your own file once, and it is done for all projects (many instructions use `~/.gitignore_global` and the setting `core.excludesFile`; this is the same thing with another name, and then the file below is **not** read):

```bash
mkdir -p ~/.config/git
printf '%s\n' "*.swp" ".DS_Store" ".idea/" > ~/.config/git/ignore
```

For the usual languages, you do not have to write the file from nothing: [github/gitignore](https://github.com/github/gitignore) is a collection of templates.

### Take a tracked file out

Back to Lena. In our lab, `settings.env` was ignored in time. So we make the same mistake with a second file, `api.env`: first the commit, then the rule.

```bash
cd ~/sales
echo "TOKEN=abc" > api.env
git add api.env
git commit -q -m "Add settings"
echo "api.env" >> .gitignore
echo "TOKEN=def" > api.env
git status -s
```

```text
 M .gitignore
 M api.env
```

`M api.env`: still watched, in spite of the rule. Now take it out of the index, but keep it on the disk:

```bash
git rm --cached api.env
git status -s
ls api.env
```

```text
rm 'api.env'
 M .gitignore
D  api.env
api.env
```

`--cached` means "only in the index". For the next commit, the file is deleted (`D`). On the disk, it stays. After the commit, it is an untracked file, and now the rule works:

```bash
git add .gitignore
git commit -m "Stop tracking api.env"
git status -s
```

```text
[main 4798fa4] Stop tracking api.env
 2 files changed, 1 insertion(+), 1 deletion(-)
 delete mode 100644 api.env
```

:::danger[Two traps]
**The old commits still have the file.** `git show HEAD~1:api.env` prints the token. A secret that was committed once must be changed.

**For your colleagues, the file disappears.** This commit says "delete `api.env`", and when they get it, Git deletes the file on their disks. Warn them, or commit an example file `api.env.example` without real values.
:::

Is the list long? `git ls-files -ci --exclude-standard` shows all files that are tracked **and** ignored. To stop tracking all of them in one go: `git rm -r --cached .` (`-r`: also what is in directories), then `git add .`. This looks frightening, but `--cached` only touches the index, and the files stay on the disk. Look at `git status` before you commit.

### A trick that is no solution

On the internet, you will find `git update-index --assume-unchanged config.yaml`, "so that Git ignores my changes". It hides the changes of a tracked file from `git status`. `--skip-worktree` does nearly the same. The problem comes later: you forget it, and weeks after, you are stopped by a change that no command shows you. If something like this happens, look for the marks:

```bash norun
git ls-files -v | grep -E '^[a-z]|^S'
git update-index --no-assume-unchanged config.yaml
```

`ls-files -v` puts a letter before each file: `H` is normal, a **small** letter means *assume-unchanged*, and `S` means *skip-worktree*. The second command takes the mark away (`--no-skip-worktree` for the other one). The clean way for your own settings: commit an example file, and ignore the real one.

### Delete and rename

```bash
echo "old" > old.txt
echo "names" > stafff.txt
git add .
git commit -q -m "Add two files"
git rm old.txt
git mv stafff.txt staff.txt
git status -s
```

```text
rm 'old.txt'
D  old.txt
R  stafff.txt -> staff.txt
```

- `git rm FILE` deletes the file on the disk **and** stages the deletion.
- `git mv OLD NEW` renames it and stages this.

You can do the same with `rm` and `mv`, followed by `git add -A`. The result is identical. Git does not store "renamed". It sees that one file went, another one came, and both have the same content, so it shows `R`.

```boxes
title Three ways to remove a file. What is left?
row rm FILE
seg Disk: gone | | red
seg Index: still there | git add is missing | orange
row git rm FILE
seg Disk: gone | | red
seg Index: gone | ready for the commit | green
row git rm --cached FILE
seg Disk: stays | | gray
seg Index: gone | no longer tracked | green
```

`git mv` makes no new folder and overwrites nothing. If you read `destination exists`, look first at what is there, and only then use `git mv -f`.

One case needs `git mv`. For macOS and Windows, `README` and `readme` are the **same** file, for Linux and Git they are two. If you rename it in the file manager, Git there does not notice anything. `git mv README readme` does it properly.

If a tracked file has changes that are not committed, `git rm` refuses, because they would be lost:

```bash
git commit -q -m "Clean up"
echo "Lena" >> staff.txt
git rm staff.txt
```

```text
error: the following file has local modifications:
    staff.txt
(use --cached to keep the file, or -f to force removal)
```

Commit first, or say `-f` if you are really sure.

### Clean up untracked files

After a build, there may be dozens of files that nobody needs. `git clean` deletes **untracked** files. They were never in a commit, so Git **cannot bring them back**. For this reason, it does nothing without `-n` or `-f`:

```bash
git restore staff.txt
mkdir tmp
touch tmp/a junk.txt
git clean
git clean -nd
```

```text
fatal: clean.requireForce is true and -f not given: refusing to clean
Would remove junk.txt
Would remove tmp/
```

| Option | Meaning |
| --- | --- |
| `-n` | Only say what would be deleted. **Always first** |
| `-f` | Really delete ("force") |
| `-d` | Also whole directories that are not tracked |
| `-x` | Also ignored files: your build, but also `settings.env` |
| `-X` | Only ignored files, also `settings.env` |
| `-e NAME` | Spare this one: `git clean -fd -e local.yml` |
| `-ff` | Also folders that are repositories **themselves**, with all commits that were never pushed. One `f` leaves them alone |
| `-i` | Ask for each one |

:::danger[`-x` and `-X` also take your secrets]
Not only the build is ignored, but also `settings.env`. So name the directory: `git clean -fdX build/`. And use the **same letters** in the preview: `git clean -nX` says nothing about directories, but `git clean -fdX` deletes them. The right preview is `git clean -ndX`.
:::

```bash
git clean -fd
ls -A
```

```text
Removing junk.txt
Removing tmp/
.git  .gitignore  api.env  report.sh  settings.env  staff.txt  today.log
```

(`ls -A` is like `ls -a`, but without the two entries `.` and `..`.) `settings.env`, `api.env` and `today.log` are still there, because they are ignored, and there was no `-x`.

<details>
<summary>All lists of `git ls-files` in one table</summary>

| Command | Lists |
| --- | --- |
| `git ls-files` | All tracked files |
| `git ls-files -d` | Tracked, but missing on the disk |
| `git ls-files -o --exclude-standard` | New, and not ignored (`-o`: others) |
| `git ls-files -ci --exclude-standard` | Tracked **and** ignored (`-c`: tracked, `-i`: ignored) |
| `git ls-files -v` | All, with the marks from "A trick that is no solution" |

`--exclude-standard` means: read all the usual rule files.

</details>

### Empty directories

Git stores files, and a directory only because there is a file in it. An empty directory does not exist for Git. If your program needs an empty `uploads/`, put a file into it. By custom, its name is `.gitkeep`. The name has no special meaning, it is only a habit. Or use a small `.gitignore` in it that keeps the directory and ignores all future content:

```bash
mkdir uploads
printf '%s\n' "*" "!.gitignore" > uploads/.gitignore
touch uploads/photo.jpg
git status -s -uall
```

```text
?? uploads/.gitignore
```

## Worked example

**Problem:** a repository has grown to 240 MB. A new colleague waits a minute for each download. In the root, there is a directory `node_modules` with 30,000 files, and it is tracked.

What is this directory? Most programs use ready-made parts that other people have written. In a JavaScript project, the file `package.json` is the shopping list of these parts. A second file, the **lock file** (`package-lock.json`), has the exact version of each part. The program `npm` fetches them all and puts them into `node_modules`. Other languages have the same three things under other names, for example `go.mod` and `go.sum`.

1. **Is it really tracked?** `git ls-files` lists the tracked files. Count those below the directory: `git ls-files node_modules | wc -l`. 30,000.
2. **Can it be made again?** Yes. `package.json` and the lock file say what belongs in it, and `npm ci` downloads it. So it does not belong into Git.
3. **Write the rule**, and with the `/` at the end: `echo "node_modules/" >> .gitignore`.
4. **Take it out of the index only.** `git rm -r -q --cached node_modules` (`-r` for a directory with content, `-q` because nobody wants to read 30,000 lines).
5. **Look before you commit.** `git status -s | grep -v '^D  node_modules/'` must show only `.gitignore`.
6. **Commit, and tell the team**: "After the next pull, `node_modules` is gone. Run `npm ci` once."

Will the download be faster now? Only for the future. The 240 MB are still in the old commits. To remove them there, you must rewrite the history, and this has a price for everybody. The pages about [secrets](/programming/git/21-secrets/) and [large repositories](/programming/git/30-large-repositories/) show both. This is why the ten lines of `.gitignore` belong into the **first** commit.

## Demo lab

The files are in [`labs/programming/git/04-ignoring-files`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/04-ignoring-files). The script creates `~/reports`, a repository in which somebody has committed too much:

```bash
bash ~/learn/labs/programming/git/04-ignoring-files/setup.sh
cd ~/reports
git ls-files
git status -s -uall
```

```text
Created /home/you/reports
settings.env
sumary.sh
today.log
?? branches/harbour.log
?? build/report.html
?? important.log
```

Bring it in order:

1. `settings.env` must not be tracked any more, but it must stay on the disk, and be ignored.
2. All `.log` files are ignored, in every directory. `today.log` is not tracked any more.
3. One exception: `important.log` belongs into the repository.
4. The directory `build` is ignored.
5. The script has a typing mistake in its name. Rename `sumary.sh` to `summary.sh`.
6. Commit everything. `git status` must be clean. Then run `check.sh` in the lab directory. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash
printf '%s\n' "settings.env" "*.log" "!important.log" "build/" > .gitignore
git rm -q --cached settings.env today.log
git mv sumary.sh summary.sh
git add .
git status -s
git commit -q -m "Ignore generated and secret files, correct the name of the script"
bash ~/learn/labs/programming/git/04-ignoring-files/check.sh
```

```text
A  .gitignore
A  important.log
D  settings.env
R  sumary.sh -> summary.sh
D  today.log
ok     settings.env is ignored, not tracked, and still on the disk
ok     all other .log files are ignored
ok     important.log is tracked
ok     build/ is ignored
ok     sumary.sh is now called summary.sh
ok     .gitignore is committed, and nothing is left
6 of 6 correct
```

</details>

Remove it with `teardown.sh` after the break-fix scenario.

## Exercises

**Recall**

1. For which files does `.gitignore` have no effect?
2. What is the difference between `build`, `build/` and `/build/`?
3. Why does `git clean` do nothing without an option?

**Apply**

4. Write rules: ignore everything in `data`, except `data/README.md`.
5. A file is not shown in `git status`, and you do not know why. Find the rule.
6. Show what `git clean` would delete, including directories, without deleting anything.

**Troubleshoot**

7. `.gitignore` has `config.yml`, and Git still shows it as modified. Explain it and repair it.
8. The rules are `logs/` and below it `!logs/keep.txt`, but `keep.txt` stays ignored. Why?
9. After a pull, the file `local.conf` has disappeared from the computer of a colleague. What has probably happened?

**Design**

10. Your team uses macOS, Linux, vim and VS Code. What belongs into the `.gitignore` of the project, and what does not?
11. A service needs `settings.env` to start. It must not be in Git. How does a new colleague know what must be in it?
12. Is a lock file (`package-lock.json`, `go.sum`) "generated" and should be ignored?

<details>
<summary>Solutions</summary>

1. For files that are tracked already.
2. `build`: files and directories with this name, in every depth. `build/`: only directories, in every depth. `/build/`: only the directory next to this `.gitignore`.
3. It deletes files that were never saved, so nobody can bring them back. You must say `-n` or `-f`.
4. ```text
   data/*
   !data/README.md
   ```

5. `git check-ignore -v FILE`. It prints the rule file, the line and the pattern.
6. `git clean -nd`.
7. The file is tracked already. `git rm --cached config.yml`, then commit. From then on, the rule works.
8. Git does not look into an ignored directory. Use `logs/*` instead of `logs/`.
9. Somebody ran `git rm --cached local.conf` and pushed. For everybody else, this commit is a normal deletion. The content is still in the history: `git show COMMIT~1:local.conf > local.conf`.
10. Into the project: what the **project** creates, such as builds, logs and downloaded packages. Into each person's own `~/.config/git/ignore`: `.DS_Store`, `*.swp` and personal editor settings.
11. Commit `settings.env.example` with all names and harmless example values, and explain in the README where the real ones come from. Ignore `settings.env`.
12. No. A program writes it, but it cannot be made again **with the same content** later, because versions change. It belongs into Git, so that everybody builds with the same versions.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/04-ignoring-files/break.sh
```

```text
Broken. Your repository is /home/you/broken-ignore
```

**What Lena reports:** "I have written a very careful `.gitignore`, but it is all wrong. It hides `data/archive/index.txt`, which I need. It shows `export.csv`, which I do not want. And `cache.db` is shown again and again."

Three problems with three different reasons, in `~/broken-ignore`. At the end, `index.txt` can be added, and `export.csv` and `cache.db` are ignored.

<details>
<summary>Hint</summary>

`git check-ignore -v` for the first one. For the second one, compare your rule with the examples on this page, character by character. `git ls-files` for the third one.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-ignore
git status -s
git check-ignore -v data/archive/index.txt
cat .gitignore
git ls-files
```

```text
 M cache.db
?? export.csv
.gitignore:2:data/	data/archive/index.txt
# keep the archive index, ignore the data
data/
!data/archive/index.txt
"*.csv"
cache.db
.gitignore
cache.db
```

1. `data/` ignores the whole directory, so Git never looks into it, and the exception below has no effect. The way must be opened step by step: ignore the content of `data`, but not `data/archive`; ignore the content of `data/archive`, but not `index.txt`.
2. `"*.csv"`: the quotes. In the shell, they are needed around a pattern, and the shell takes them away. Nobody takes them away in `.gitignore`. There, they are normal characters, so this rule fits only a file whose name begins and ends with a quote.
3. `cache.db` is tracked. No rule can hide it.

```bash
printf '%s\n' "data/*" "!data/archive/" "data/archive/*" "!data/archive/index.txt" "*.csv" "cache.db" > .gitignore
git rm -q --cached cache.db
git add .
git status -s
```

```text
M  .gitignore
D  cache.db
A  data/archive/index.txt
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? A file is tracked, and you add its name to `.gitignore`. What happens?
- It is deleted from the repository
+ Nothing, it stays tracked
- It is ignored from the next commit on
! Take it out with `git rm --cached`.

? Which rule ignores only the directory `out` next to the `.gitignore`?
- `out`
- `out/`
+ `/out/`
! The `/` at the beginning ties it to this place.

? Type the command that stops tracking `a.env`, but leaves it on the disk.
= git rm --cached a.env
! Then commit. Without `--cached`, the file is deleted, too.

? The rules are `!a.log` in line 1 and `*.log` in line 2. Is `a.log` ignored?
+ Yes
- No
! The last fitting line wins. The exception must stand below.

? Type the command that shows which rule ignores `x.txt`.
= git check-ignore -v x.txt
= git check-ignore --verbose x.txt
! File, line and pattern are printed.

? Which command deletes files that nobody can bring back?
- `git rm --cached`
+ `git clean -f`
- `git mv`
! They were never in a commit. Run `git clean -n` first.

? How do you keep an empty directory in Git?
- `git add -f DIRECTORY`
+ Put a file into it, for example `.gitkeep`
- It is kept automatically
! Git stores only files.

? Where do the temporary files of your own editor belong?
- Into the `.gitignore` of each project
+ Into your own `~/.config/git/ignore`
- Nowhere, you must live with them
! The project should not know which editor you use.

? You deleted a password file in the newest commit. Is the password safe?
- Yes
+ No, it is still in the older commits
- Yes, after `git clean`
! Change the password. This is always the first step.

? What does `D ` in the left column of `git status -s` mean?
+ The deletion is staged
- The file is a directory
- The file is damaged
! The next commit will not have this file any more.
```

## Common mistakes

- **Writing `.gitignore` after the first `git add .`** Write it first.
- **`git rm` instead of `git rm --cached`** if you want to keep the file on the disk.
- **`git clean -fdx` out of habit.** It also deletes `settings.env`, the local database and the editor settings.
- **Ignoring too much.** A rule such as `*.json` or `lib` also hides files that somebody needs. The build works for you, because the file is on your disk, and fails for everybody else.

## In production

- **`.dockerignore`** has nearly the same form and another purpose: it keeps files out of a container image. Docker does not read `.gitignore`. Without `.dockerignore`, the `.git` directory and your `.env` go to the build.
- **Terraform:** ignore `.terraform/`, `*.tfstate` and `*.tfstate.*`, because the state contains secrets in plain text. Do **not** ignore `.terraform.lock.hcl`.
- **`git clean -fdx` in a pipeline** is useful: it brings a reused build machine back to an empty start. The same command on a laptop has cost people a day's work.
- **Checks on the server:** GitHub and GitLab can refuse a push that contains a known kind of secret. Turn it on, but do not rely on it.

## Oral questions

1. *What does `.gitignore` really do?* Strong answer: it is a filter for untracked files only; tracked files need `git rm --cached`; the last rule wins. ([Mental model](#mental-model))
2. *What belongs into a repository, and what not?* Strong answer: written by people against can be made again; secrets never; lock files yes. ([What belongs into the album](#what-belongs-into-the-album-and-what-does-not))
3. *Why does an exception in `.gitignore` not work?* Strong answer: the directory above is ignored; the order; it helps to ask `check-ignore -v`. ([The patterns](#the-patterns))
4. *What does `git rm --cached` do to your colleagues?* Strong answer: the file is deleted on their disks with the next pull; the old commits still have it. ([Take a tracked file out](#take-a-tracked-file-out))
5. *Is `git clean` dangerous?* Strong answer: yes, no way back; `-n` first; `-x` includes local settings. ([Clean up untracked files](#clean-up-untracked-files))

## Cheat sheet

| Task | How |
| --- | --- |
| Ignore an ending, everywhere | `*.log` |
| Ignore a directory | `build/`, only here: `/build/` |
| Ignore the content, with an exception | `logs/*`, then `!logs/README` |
| Why is it ignored? | `git check-ignore -v FILE` |
| Show ignored files | `git status -s --ignored` |
| Stop tracking, keep the file | `git rm --cached FILE` |
| Tracked although ignored | `git ls-files -ci --exclude-standard` |
| Delete, rename | `git rm FILE`, `git mv OLD NEW` |
| Delete untracked files | `git clean -nd`, then `git clean -fd` |
| Your own rules for all projects | `~/.config/git/ignore` |

## Primary sources

- [gitignore](https://git-scm.com/docs/gitignore)
- [git-check-ignore](https://git-scm.com/docs/git-check-ignore), [git-rm](https://git-scm.com/docs/git-rm), [git-clean](https://git-scm.com/docs/git-clean)
- [github/gitignore: templates](https://github.com/github/gitignore)

```next
Only what belongs into the repository gets in, and what slipped in goes out again.
Friday, 17:50. Lena types `git restore .`, because she wants to "refresh" the folder. Two hours of work are gone from the screen. She looks at you. Which of Git's many ways back is the right one, and which one makes it worse?
/programming/git/05-undo/ | Undoing changes
```
