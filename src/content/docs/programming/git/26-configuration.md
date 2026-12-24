---
title: Configuration and attributes
description: Where Git keeps its settings, which one wins, identities per folder, useful defaults, aliases, line endings on Windows and Linux, and .gitattributes.
sidebar:
  label: Configuration and attributes
  order: 26
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Statements about Windows and macOS come from the documentation. Time: about 80 minutes with the lab.*

```story
First day with the new company. Somebody named Priya changes **one** price on a Windows computer and commits. You open the diff, and the whole file is red and green. 340 lines removed, 340 lines added. All of them look the same.
On the server, the delivery script stops working in the same minute: `bad interpreter: No such file or directory`. But the file is there. You can see it.
Two faults, one cause. It is a sign that nobody can see.
```

```guess
? You set `user.email` globally, and another address in one repository. Which one does a commit in this repository get?
- The global one, it is stronger
+ The one of the repository
- Git asks
! The closer setting wins, as with a rule for the whole house and a note on the door of one room.
```

## The basics first

### Three places for settings

Git reads its settings from several files, one after the other. If the same setting occurs twice, **the last one wins**:

```boxes
title From far away to very close
row System
seg /etc/gitconfig | for everybody on this computer | gray
row Global
seg ~/.gitconfig | for you, in all repositories | blue
row Local
seg .git/config | only for this repository | green
row Command
seg git -c name=value | only for this one call | orange
```

All of them are plain text files. `git config` only writes them comfortably:

:::caution[This page changes your name]
The next block writes "Lena" into your own global settings. Look first at what stands there now, and write it down. At the end of the page, [Clean up](#clean-up) puts it back.

```bash norun
git config --global user.name
git config --global user.email
```
:::

```bash
git config --global user.name "Lena"
git config --global user.email "lena@example.com"
git config --global init.defaultBranch main
cat ~/.gitconfig
```

```text
[user]
	name = Lena
	email = lena@example.com
[init]
	defaultBranch = main
```

The word before the point is the section in square brackets, the word after it is the line below. So `user.name` is `name` in `[user]`. (If you have followed the earlier lessons, you will also see settings from there, such as `[alias]` or `[merge]`.)

The most useful command of this page shows every setting **with its origin**:

```bash
mkdir ~/first && cd ~/first
git init -q
git config user.email "lena@bluecup.example"
git config --list --show-origin --show-scope | grep user
git config user.email
```

```text
global	file:/home/you/.gitconfig	user.name=Lena
global	file:/home/you/.gitconfig	user.email=lena@example.com
local	file:.git/config	user.email=lena@bluecup.example
lena@bluecup.example
```

Three columns: the level (*scope*), the file, and the setting. The address occurs twice. The local one comes later, so it wins.

:::tip[Your address is public]
In a public repository, everybody can read the address in each commit, for ever. GitHub and GitLab give you one that hides yours, such as `12345+lena@users.noreply.github.com`. You find it in the settings for e-mail. Set it **before** the first commit.
:::

### The invisible sign

When you press Enter, a sign for "new line" is written into the file. Linux and macOS write **one**: `LF`. Windows writes **two**: `CR` and `LF`. You do not see either of them, but for Git, they are different contents. So a line with another ending is a changed line.

```bash
printf 'Coffee 3.70\n' > linux.txt
printf 'Coffee 3.70\r\n' > windows.txt
xxd linux.txt
xxd windows.txt
```

```text
00000000: 436f 6666 6565 2033 2e37 300a            Coffee 3.70.
00000000: 436f 6666 6565 2033 2e37 300d 0a         Coffee 3.70..
```

In `printf`, `\n` writes an `LF`, and `\r` a `CR`. `xxd` shows the bytes of a file. At the left stands the position, in the middle the bytes as hexadecimal numbers (each byte has a number, written with two signs, 0 to 9 and a to f: 37 is the number of the character "7"), and at the right the same as text. A dot there stands for a sign that cannot be printed. Look at the end of each line:

```boxes
title The last bytes of the two files
row linux.txt
seg 37 | 7 | gray
seg 30 | 0 | gray
seg 0a | LF: new line | green
row windows.txt
seg 37 | 7 | gray
seg 30 | 0 | gray
seg 0d | CR: back to the beginning | orange
seg 0a | LF: new line | green
```

In printed text, the `CR` is often written as `^M`.

The solution is one line in one file, and then it is solved for everybody:

```text title=".gitattributes"
* text=auto
```

:::tip[First visit?]
Take two things with you: `git config --list --show-origin` answers "Why does Git do that?", and `* text=auto` in `.gitattributes` belongs in every repository in which somebody works with Windows.
:::

## Why this matters

A shop writes in its rules: "Every developer sets `core.autocrlf` to `true`!" With 30 people, there are always two who do not. Every few weeks, a file changes completely, `git blame` says "Priya" in 340 lines, and two hours of searching begin.

Rules that everybody has to remember do not work. Rules that are **in the repository** work by themselves. This is the difference between configuration and attributes:

| | `git config` | `.gitattributes`, `.gitignore` |
| --- | --- | --- |
| Belongs to | A person or a computer | The project |
| Is committed | Never | Yes |
| Example | My name, my editor, my aliases | Line endings, what is binary, how to merge |

Why does Git not simply take settings from the repository? Because some of them start **programs**. Whoever clones a strange repository would then run strange commands. So it is a rule of safety: a clone brings data, never settings.

## Objectives

After this page you can:

- say which setting applies, and where it comes from
- have the right name and address automatically for each folder
- choose sensible defaults, and write aliases
- explain line endings, and repair a repository with mixed ones
- control with `.gitattributes` what Git does with which file

## Prerequisites

- [The first repository](/programming/git/01-what-is-git/), [Ignoring files](/programming/git/04-ignoring-files/)
- [References and the index](/programming/git/23-refs-and-index/)

## Mental model

```mermaid
flowchart LR
  D["folder:<br/>CRLF or LF"] -->|"git add: clean"| I["index, archive:<br/>always LF"]
  I -->|"git switch, clone: smudge"| D2["folder: as the<br/>attributes say"]
```

Two odd words, both from the manual: *clean* is the way **into** the archive, *smudge* ("to make dirty again") is the way **out** into the folder. This *clean* has nothing to do with the command `git clean`.

Think of a restaurant with one kitchen language. The guests order as they like, the waiter translates at the door. In the kitchen, there is only **one** language, so nobody argues there. `.gitattributes` is the list for the waiter: what is to be translated (text), and what must **never** be touched (pictures).

## In depth

### All levels, and who wins

| Order | Scope | File | Write with |
| --- | --- | --- | --- |
| 1 | `system` | `/etc/gitconfig` | `git config --system`, needs `sudo` |
| 2 | `global` | `~/.gitconfig` or `~/.config/git/config` | `git config --global` |
| 3 | `local` | `.git/config` | `git config` |
| 4 | `worktree` | `.git/config.worktree` | `git config --worktree`, if turned on once with `git config extensions.worktreeConfig true` |
| 5 | `command` | `git -c`, variables `GIT_CONFIG_...` (for pipelines, you can skip them) | |

In addition, some environment variables are even stronger, for example `GIT_AUTHOR_NAME` and `GIT_AUTHOR_EMAIL`, `GIT_COMMITTER_NAME` and `GIT_COMMITTER_EMAIL`, `GIT_EDITOR`, or `GIT_SSH_COMMAND`. If a setting "does not work", look with `env | grep GIT_`.

```bash
git config --get-all user.email
git config --show-origin user.email
git -c user.email=other@example.com config user.email
git config --unset user.email
git config user.email
```

```text
lena@example.com
lena@bluecup.example
file:.git/config	lena@bluecup.example
other@example.com
lena@example.com
```

`--get-all` shows all values one after the other. `-c` applies to one call. `--unset` deletes the line, and the next level appears again.

| A setting has no effect? | Reason and remedy |
| --- | --- |
| `git config user.emial ...` gives no error | Git does not check whether a setting exists. It is stored and never used. Look for typing mistakes with `git config --list --show-origin` |
| Upper and lower case | Do not matter, except in the middle part: `branch.Main.remote` belongs to another branch than `branch.main.remote` |
| `cannot overwrite multiple values` | The same line stands there twice. `git config --global --replace-all user.email ADDRESS` leaves one |
| Something else wins | A level further down in the table, or a variable: `env \| grep GIT_` |

Newer versions of Git (from 2.46) also know a clearer way of writing: `git config list`, `git config get NAME`, `git config set NAME VALUE`, `git config unset NAME`. The old way continues to work, and you will meet it in most instructions.

### The right identity for each folder

You work for two companies, and privately. With `includeIf`, Git reads an additional file, but only under a condition:

```bash
git config --global includeIf.gitdir:~/work/.path ~/.gitconfig-work
cat > ~/.gitconfig-work <<'EOT'
[user]
	email = lena@bluecup.example
[core]
	sshCommand = ssh -i ~/.ssh/id_work -o IdentitiesOnly=yes
EOT
tail -2 ~/.gitconfig
mkdir -p ~/work/shop
git init -q ~/work/shop
git -C ~/work/shop config --show-origin user.email
git config user.email
```

```text
[includeIf "gitdir:~/work/"]
	path = /home/you/.gitconfig-work
file:/home/you/.gitconfig-work	lena@bluecup.example
lena@example.com
```

```scene
title Which address does Git take?
r1 folder 8,0.1 "~/work/shop" "a repository"
r2 folder 8,1.6 "~/first" "a repository"
g file 45,0.8 "~/.gitconfig" "lena@example.com"
w file 88,0.8 ".gitconfig-work" "lena@bluecup.example"
step In both repositories, Git first reads your global file. | r1>g "" blue ; r2>g "" blue | hi g
step There stands: "Is the repository below ~/work/? Then read this file, too." | g>w "gitdir:~/work/" orange | hi g
step `~/work/shop`: yes. The second file comes later, so its address wins. | r1>w "yes" green | hi r1,w
step `~/first`: no. The second file is not read at all. | r2>g "no" gray | hi r2,g
```

The long name `includeIf.gitdir:~/work/.path` looks like a hidden file, but it has three parts. The first two lines of the output show them: the section `includeIf`, the condition `gitdir:~/work/`, and the setting `path`, which says what to read. So for another folder, you replace only the part between `gitdir:` and `.path`.

Everything below `~/work/` now has the address of the company **and** the right SSH key (see [Authentication](/programming/git/14-authentication/)). The slash at the end is important: `gitdir:~/work/` means "every repository below it". Without the slash, nothing matches at all, because Git compares the pattern with the path of the `.git` folder, for example `~/work/shop/.git`. `git -C PATH` runs a command as if you were there.

Where in the file does the block stand? Git reads the other file **at this place**. So a `[user]` further down in your `~/.gitconfig` wins over the address of the company. Put `includeIf` at the end. (Without any condition, it is `[include]` with `path = FILE`, for example for aliases that you share.) If the other file does not exist, Git says nothing.

There are other conditions, too:

- `gitdir/i:` ignores upper and lower case.
- `onbranch:release/` applies on certain branches.
- `hasconfig:remote.*.url:` applies if the repository has a certain remote address, for example `git@github.com:bluecup/**`. This one does not depend on where you clone. For everything on one server, write `git@git.example.com:*/**`; with only `**` after the colon, it does not fit. And in a new repository without a remote, the condition is not true yet.

### Defaults that are worth it

Git changes its defaults rarely, so that old scripts keep running. These settings make everyday life easier for most people:

| Setting | Effect | Explained in |
| --- | --- | --- |
| `pull.rebase true` or `pull.ff only` | No unnecessary merge commits | [Remote repositories](/programming/git/13-remotes/) |
| `fetch.prune true` | Notes about deleted branches disappear | [Remote repositories](/programming/git/13-remotes/) |
| `push.autoSetupRemote true` | The first push needs no `-u origin NAME` | |
| `merge.conflictStyle zdiff3` | Shows the ancestor in conflicts | [Conflicts](/programming/git/09-conflicts/) |
| `rerere.enabled true` | Remembers solved conflicts | [Merge engine](/programming/git/25-merge-engine/#solve-it-once-rerere) |
| `diff.algorithm histogram` | More readable diffs | [Merge engine](/programming/git/25-merge-engine/#four-ways-to-calculate-a-diff) |
| `rebase.autosquash true`, `rebase.autostash true` | `fixup!` is sorted, changes are put aside | [Editing history](/programming/git/12-rewriting/) |
| `branch.sort -committerdate` | The newest branches first | |
| `commit.verbose true` | The diff is shown in the editor while you write the message | |
| `help.autocorrect prompt` | At `git comit`, it asks whether you meant `commit` | |

Take over only what you understand. A setting that surprises you a year later costs more than it brings.

### Aliases

An alias is your own short name for a command:

```bash
git config --global alias.st "status -s"
git config --global alias.last "log -1 --stat"
git config --global alias.graph "log --oneline --graph --all"
git config --global alias.root '!pwd'
git st
cd ~/first && mkdir -p a/b && cd a/b
git root
cd ~/first
```

```text
?? linux.txt
?? windows.txt
/home/you/first
```

With `!` at the beginning, it is not a Git command, but a line for the shell. It runs in the top folder of the repository, as `git root` shows. (Without an alias, `git rev-parse --show-toplevel` prints this folder. This is useful in scripts, and if you are not sure in which repository you are.) You cannot rename existing commands: `alias.commit` is ignored.

**A value in the middle.** What you type after an alias is added at its end. If you need it at another place, take a small function of the shell:

```bash norun
git config --global alias.undo '!f() { git reset --soft HEAD~$1; }; f'
git undo 2
```

| Part | Meaning |
| --- | --- |
| `f() { ...; }` | Makes a function with the name `f` |
| `$1` | The first word that you type after the alias, here `2` |
| `f` at the end | Calls the function. Git puts your `2` behind it |

So this runs `git reset --soft HEAD~2`: the last two commits are taken back, and their content stays prepared.

### Line endings, properly

`git ls-files --eol` shows for each file what is in the index (`i/`), what is in the folder (`w/`), and which attribute applies:

```bash
git add linux.txt windows.txt 2>&1
git ls-files --eol
```

```text
i/lf    w/lf    attr/                 	linux.txt
i/crlf  w/crlf  attr/                 	windows.txt
```

`crlf` in the index is the fault: the Windows ending is in the archive now, and on Linux, everybody gets it, too. These values are possible in both columns:

| Value | Meaning |
| --- | --- |
| `lf` | Every line ends with LF |
| `crlf` | Every line ends with CRLF |
| `mixed` | Both kinds in one file, often after copying and pasting |
| `none` | There is no line end in it, for example an empty file |
| `-text` | Git takes the content for binary, such as a picture. It translates nothing |

Now with a rule:

```bash
cat > .gitattributes <<'EOT'
* text=auto
*.sh text eol=lf
*.bat text eol=crlf
*.png binary
EOT
git add --renormalize .
git add .gitattributes
git ls-files --eol
```

```text
i/lf    w/lf    attr/text=auto        	.gitattributes
i/lf    w/lf    attr/text=auto        	linux.txt
i/lf    w/crlf  attr/text=auto        	windows.txt
```

Now there is `i/lf` everywhere. `--renormalize` puts all tracked files through the rule once more. The file in the folder stays as it was, and this is right: on Windows, a program may want it that way.

```scene
title The way of windows.txt
f file 8,0.8 "Folder" "CRLF"
r book 45,0.8 ".gitattributes" "text=auto"
i box 84,0.8 "Index" "archive"
step Without a rule: the file goes in as it is. | f>i "CRLF" red | hi f,i
step With the rule, `git add --renormalize` translates on the way in (*clean*). | f>r "CRLF" orange ; r>i "LF" green | hi r
step So the archive has only `LF`, and everybody has the same content: `i/lf`. | r>i "LF" green | hi i
step On the way out (*smudge*), the rule decides again. `eol=crlf` gives Windows its two signs. | i>r "LF" green ; r>f "LF or CRLF" blue | hi f
```

| Rule | Meaning |
| --- | --- |
| `text=auto` | Git recognises by itself whether it is text. In the archive always LF |
| `text` | Is always text |
| `eol=lf` | LF in the folder, too, on every system. For shell scripts, Dockerfiles |
| `eol=crlf` | CRLF in the folder. For `.bat`, `.cmd` |
| `-text` | Do not translate |
| `binary` | Short for `-text -diff -merge`: do not translate, compare, or join |

**The last fitting line wins,** for each attribute separately. So the general rule `* text=auto` stands at the top, and the exceptions below it.

<details>
<summary>More rules: folders, private rules, and the old setting core.autocrlf</summary>

A folder can have its own `.gitattributes`, and the closest one wins. Rules only for yourself stand in `.git/info/attributes`. And `!text` means "as if no rule had fitted", while `-text` is a clear no.

**And `core.autocrlf`?** This is the old way, as a setting of each person:

| Value | In the archive | In the folder | Who |
| --- | --- | --- | --- |
| `true` | LF | CRLF | Chosen by the installer on Windows |
| `input` | LF | Nothing is changed | Linux and macOS |
| `false`, not set | As it is in the folder | As it is in the archive | The default. Nothing is translated |

If there is a `.gitattributes`, it wins. So you never have to discuss this setting again.

You may also read `in the working copy of 'menu.txt', LF will be replaced by CRLF the next time Git touches it`. This is only a warning. With `core.safecrlf true`, Git refuses a translation that could not be taken back exactly.

</details>

:::caution[One large commit]
In an old repository, `--renormalize` changes many files at once. Do it in **its own** commit, at a quiet moment, and write its hash into `.git-blame-ignore-revs`. Then `git blame` skips it: [Searching history](/programming/git/19-investigation/).
:::

### What else `.gitattributes` can do

```bash
cat > .gitattributes <<'EOT'
* text=auto
*.sh text eol=lf
*.svg -diff
CHANGES.md merge=union
package-lock.json -merge linguist-generated=true
docs/ export-ignore
*.py diff=python
EOT
git check-attr -a CHANGES.md package-lock.json tools/run.sh
```

```text
CHANGES.md: merge: union
CHANGES.md: text: auto
package-lock.json: merge: unset
package-lock.json: text: auto
package-lock.json: linguist-generated: true
tools/run.sh: text: set
tools/run.sh: eol: lf
```

`git check-attr -a` answers "which rules apply to this file?", as `git check-ignore -v` does for ignored files. The files do not even have to exist. `set` means: the word stands there alone (`text`). `unset` means: with a minus (`-merge`), so a clear "no", and not "no rule". Otherwise, you see the value after the `=`.

:::caution[Folders work differently here]
In `.gitignore`, `vendor/` means everything in the folder. In `.gitattributes`, `vendor/ -diff` has **no** effect on the files in it. Write `vendor/** -diff`. Only `export-ignore` also works with the name of a folder. And there are no exceptions with `!` at the beginning. Everything else is as in `.gitignore`.
:::

| Attribute | Effect |
| --- | --- |
| `-diff` | Shows only "Binary files differ" |
| `diff=python` | Finds the function names for this language, for the `@@` line and `git log -L` |
| `merge=union`, `-merge` | See [Special files](/programming/git/25-merge-engine/#special-files-merge-drivers) |
| `export-ignore` | Is left out by `git archive`, for example tests in a release package |
| `filter=NAME` | A program of your own on the way in (`clean`) and out (`smudge`). [Git LFS](/programming/git/30-large-repositories/) works like this |
| `working-tree-encoding=UTF-16LE-BOM` | For files that must be UTF-16 on the disk, such as some for Windows. In Git, they are UTF-8, so `diff` and `merge` work |
| `linguist-generated=true` | Only for GitHub: fold this file up in pull requests |

A `diff` can even look into files that are not text. Git then calls a program that turns them into text (*textconv*):

```bash
printf 'Coffee 3.70\n' | gzip -n > prices.gz
echo '*.gz diff=zip' >> .gitattributes
git config diff.zip.textconv "gzip -dc"
git add .gitattributes prices.gz
git commit -q -m "Add packed prices"
printf 'Coffee 3.80\n' | gzip -n > prices.gz
git diff prices.gz | tail -3
```

```text
@@ -1 +1 @@
-Coffee 3.70
+Coffee 3.80
```

`zip` is a name of your own choice. It connects the rule (**which** files) with the setting (**which** program).

(`gzip -n` leaves out name and time, so that the same content always gives the same file. `-d` unpacks, and `-c` writes to the screen.)

The same way works for PDF or Word files, with a program that extracts the text. The attribute is in the repository, but the command must be set by each person. This is again the rule of safety. (Such a diff is only for reading. You cannot apply it as a patch.)

<details>
<summary>For special cases: names for several attributes, and filters of your own</summary>

**A name for several attributes.** You give the same three attributes to many files? Write in the top `.gitattributes`: `[attr]generated -diff -merge`, and then `*.lock generated`. `binary` is nothing else than such a name, only built in.

**A `filter` of your own** should have the setting `filter.NAME.required true`. If the program is missing, Git then stops, and does not store the file unfiltered. And `clean` must take back exactly what `smudge` has done. Otherwise, the file counts as changed right after each checkout.

</details>

### Safety: whose repository is this?

You know `detected dubious ownership` from [Troubleshooting](/programming/git/20-troubleshooting/#dubious-ownership): Git does not work in the repository of **another user**, because its `.git/config` could start a program with your rights. New here is only the place for the exception. `safe.directory` with exactly this one folder belongs into the global file, and in a container image into the one of the system: `git config --system --add safe.directory /srv/website`. In the `.git/config` of the strange repository itself, Git ignores it, of course.

## Worked example

**Problem:** Lena's commits in the project of the new company appear on the website under the name of nobody. "But I have set my address!"

1. **What does Git use?** Not "what did I set", but the result with its origin:

   ```bash
   cd ~/work/shop
   git config --show-origin user.email
   git var GIT_AUTHOR_IDENT
   ```

   ```text title="Example run"
   file:/home/you/.gitconfig-work	lena@bluecup.example
   Lena <lena@bluecup.example> 1772444040 +0000
   ```

   `git var` shows the complete line as it would come into the next commit. At the end, there is the time.

2. **Compare with the commit** that is wrong. Here, we first have to rebuild the old commit of Lena. She made it before she set the address:

   ```bash
   git -c user.email=lena@laptop.local commit -q --allow-empty -m "Test the page"
   git log -1 --format='%an <%ae>'
   ```

   ```text
   Lena <lena@laptop.local>
   ```

3. **Conclude.** The address in the commit is another one than the one that is set now. In Lena's case, the commit is older than the setting. (With `-c` or a variable, it would look the same.) The website compares the address with the accounts and finds nobody.
4. **Repair,** as long as it is not pushed: `git commit --amend --reset-author --no-edit`. (A normal amend keeps the author. `--reset-author` puts in your present name, address and time.) If it is already public, and it is a real address of yours: add it to the account on the website. Then all old commits are assigned as well, without changing a hash. With an invented one such as `lena@laptop.local`, this is not possible: the old commits stay as they are, only the new ones are right.
5. **Prevent it:** `git config --global user.useConfigOnly true`. Then Git never guesses an address, but stops with an error if there is none.

## Demo lab

The files are in [`labs/programming/git/26-configuration`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/26-configuration). The script creates `~/config-lab` with the folders `work` and `private`:

```bash
bash ~/learn/labs/programming/git/26-configuration/setup.sh
cd ~/config-lab/work/website
git ls-files --eol
./deliver.sh
```

```text
Created /home/you/config-lab
i/crlf  w/crlf  attr/                 	deliver.sh
i/crlf  w/crlf  attr/                 	index.html
i/-text w/-text attr/                 	logo.png
i/lf    w/lf    attr/                 	menu.txt
bash: ./deliver.sh: /bin/sh^M: bad interpreter: No such file or directory
```

You are Lena now.

1. In all repositories in `~/config-lab/private`, the address should be `lena@example.com`, in `~/config-lab/work`, `lena@bluecup.example`. Also in repositories that do not exist yet.
2. Write a `.gitattributes` for the website: texts with LF in the archive, scripts with LF everywhere, pictures never touched.
3. Repair the files and commit everything. `deliver.sh` must run in a fresh clone. (In your folder, it will only be right after Git has written it anew: delete it, then `git restore`.)
4. Run `check.sh`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```bash
git config --global user.email "lena@example.com"
git config --global includeIf.gitdir:~/config-lab/work/.path ~/.gitconfig-lab
printf '[user]\n\temail = lena@bluecup.example\n' > ~/.gitconfig-lab
cat > .gitattributes <<'EOT'
* text=auto
*.sh text eol=lf
*.png binary
EOT
git add --renormalize .
git add .gitattributes
git commit -q -m "Store all texts with LF"
rm deliver.sh index.html
git restore .
./deliver.sh
git show --stat --format=%ae HEAD
bash ~/learn/labs/programming/git/26-configuration/check.sh
```

```text
delivered
lena@bluecup.example

 .gitattributes | 3 +++
 deliver.sh     | 4 ++--
 index.html     | 4 ++--
 3 files changed, 7 insertions(+), 4 deletions(-)
ok     in private, the address is lena@example.com
ok     in work, it is lena@bluecup.example
ok     also in a new repository in work
ok     index.html has LF in the commit
ok     deliver.sh always has LF
ok     deliver.sh runs in a fresh clone
ok     logo.png is binary and unchanged
ok     everything is committed
8 of 8 correct
```

</details>

## Exercises

**Recall**

1. In which order does Git read its settings, and who wins?
2. What is the difference between `git config` and `.gitattributes`?
3. What are `CR` and `LF`, and which system writes what?

**Apply**

4. Find out from which file the setting `core.editor` comes.
5. Write an alias `staged` that shows the diff of what is prepared, and an alias `mine` that shows your own last five commits in one line each.
6. Which attributes apply to `docs/plan.pdf`?

**Troubleshoot**

7. A shell script from a colleague ends with `bad interpreter` (in some shells: `required file not found`), but it is there. What do you check?
8. Your diff shows all lines as changed. `git diff --ignore-space-at-eol` shows nothing. What does that mean?
9. In a container, `git status` ends with `dubious ownership`. A colleague suggests `safe.directory '*'` in the image. What do you say?

**Design**

10. Which settings should a company prescribe to all, and how? Which ones not?
11. A tool in the repository needs a Git setting on each computer. How do you solve this without a clone running strange programs?
12. You take over a repository with 8,000 files and mixed line endings, on which 20 people work. Write down your plan.

<details>
<summary>Solutions</summary>

1. System, global, local, (worktree,) command. The last one wins.
2. Setting of a person or a computer, not committed. Rule of the project, committed.
3. *Carriage return* and *line feed*. Windows: CR and LF. Linux and macOS: LF.
4. `git config --show-origin core.editor`
5. `git config --global alias.staged "diff --cached"` and `git config --global alias.mine '!git log --oneline -5 --author="$(git config user.email)"'`. (The `!` runs it as a line of the shell, so that `$( )` works.)
6. `git check-attr -a docs/plan.pdf`
7. The line endings: `git ls-files --eol FILE` or `file FILE`. With CRLF, the system looks for a program with the name `/bin/sh^M`.
8. Only the ends of the lines differ, so line endings or spaces. `.gitattributes` and `--renormalize`.
9. No: this turns off a protection for everything. Only the folder of the build, or better: run with the user who owns the files.
10. Prescribe what concerns the project, and put it into the repository: attributes, hooks, format. For company computers, `/etc/gitconfig` is possible, for example for a proxy. Leave editor, aliases and colours to the people.
11. A setup command that everybody starts **knowingly** once, for example `make setup` or `npm install`, and that is short enough to be read.
12. `.gitattributes` first, on a branch, and try it out. Announce an appointment, let open branches go in. One commit with only the renormalisation. Hash into `.git-blame-ignore-revs`. In open branches: `git merge -X renormalize`. Afterwards a check in the pipeline: `git ls-files --eol | grep -E 'i/(crlf|mixed)'` must find nothing.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/26-configuration/break.sh
```

```text
Broken. The repository is /home/you/broken-lines
```

**What Lena reports after the night shift:** "Since the commit `Sell tea`, there has been no backup. The script is there, and it is executable. And why does it say **Tom** for my last commit? Tom does not work here any more!"

Work in `~/broken-lines`. Repair both, so that neither can come back.

<details>
<summary>Hint</summary>

Two commands from this page show both causes: one for the lines, one for the settings.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-lines
./backup.sh
git ls-files --eol
git show --stat --format=%s | cat
git config --show-origin --get-all user.name
git config --show-origin --get-all user.email
```

```text
bash: ./backup.sh: /bin/sh^M: bad interpreter: No such file or directory
i/crlf  w/crlf  attr/                 	backup.sh
i/crlf  w/crlf  attr/                 	menu.txt
Sell tea

 backup.sh | 4 ++--
 menu.txt  | 3 ++-
 2 files changed, 4 insertions(+), 3 deletions(-)
file:/home/you/.gitconfig	Lena
file:.git/config	Tom
file:/home/you/.gitconfig	lena@example.com
file:.git/config	tom@example.com
```

First: `backup.sh` has `CRLF` in the archive. The system looks for the program `/bin/sh` with a `CR` at the end of its name, and does not find it. Second: in `.git/config`, there are still Tom's name **and** address. Somebody took over his computer or his folder. The local setting wins over Lena's global one.

```bash
git config --remove-section user
printf '* text=auto\n*.sh text eol=lf\n' > .gitattributes
git add --renormalize . && git add .gitattributes
git commit -q -m "Store all texts with LF"
rm backup.sh menu.txt && git restore .
./backup.sh
git ls-files --eol
git log --format='%an %s'
```

```text
Backup finished
i/lf    w/lf    attr/text=auto        	.gitattributes
i/lf    w/lf    attr/text eol=lf      	backup.sh
i/lf    w/lf    attr/text=auto        	menu.txt
Lena Store all texts with LF
Tom Sell tea
Tom Add the backup
```

`--remove-section user` deletes the whole block `[user]` in `.git/config`, so the name and the address together. With `--unset user.name` alone, Tom's address would have stayed.

The two old commits keep Tom as the author. That is all right: a change would give them new hashes. Only if `Sell tea` was not pushed yet, you could have corrected it with `--amend --reset-author`, **before** the new commit.

In a real project, a check in the build should run the script once, or `shellcheck`. Then the fault would have been noticed in a minute, and not after a night without a backup.

</details>

### Clean up

Put your own name and address back, and take away the two conditions for folders:

```bash norun
git config --global user.name "YOUR NAME"
git config --global user.email "YOUR ADDRESS"
git config --global --remove-section 'includeIf.gitdir:~/work/'
git config --global --remove-section 'includeIf.gitdir:~/config-lab/work/'
rm ~/.gitconfig-work ~/.gitconfig-lab
git config --global --list --show-origin
```

The last line shows what is left: the aliases (`st`, `last` and the others) and `init.defaultBranch` stay, because they are useful. You do not want one of them? `git config --global --unset alias.st`. (`fatal: no such section`? Then you have not done this part, and there is nothing to remove.) The practice folders go with `teardown.sh`, and with `rm -rf ~/first ~/work/shop`.

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? The same setting is in `~/.gitconfig` and in `.git/config`. Which one applies?
- The one in `~/.gitconfig`
+ The one in `.git/config`
- The older one
! The closer one is read later, and wins.

? Type the option of `git config --list` that shows from which file each setting comes.
= --show-origin
! With `--show-scope`, there is also the level.

? Are settings from `.git/config` taken along in a clone?
- Yes, always
+ No, for safety
- Only with SSH
! Settings can start programs.

? Which ending does Windows normally write?
- LF
+ CR and LF
- Only CR
! So the same text has other bytes.

? Type the line for `.gitattributes` with which Git recognises texts and stores them with LF.
= * text=auto
! Then nobody has to set `core.autocrlf`.

? A script works on Linux only with LF. Which rule fits?
- `*.sh binary`
+ `*.sh text eol=lf`
- `*.sh -text`
! Then it also has LF in a folder on Windows.

? What does `git add --renormalize .` do?
- It deletes all spaces
+ It puts all tracked files through the rules for line endings again
- It sorts the files
! Necessary once after you add the rules.

? What does an alias with `!` at the beginning do?
- It runs without output
+ It runs a line in the shell, not a Git command
- It overwrites an existing command
! It runs in the top folder of the repository.

? With which section does Git read an additional file only for certain folders?
~ includeIf
! For example `includeIf.gitdir:~/work/.path`.

? What does `detected dubious ownership` protect you from?
- From wrong passwords
+ From running programs that another user has set in this repository
- From a full disk
! Enter only the folders that you trust.
```

## Common mistakes

- **Setting `core.autocrlf` for everybody by e-mail.** The rule belongs into `.gitattributes`.
- **Forgetting the slash** in `gitdir:~/work/`.
- **Calling pictures text:** `* text` without `=auto` also translates bytes in pictures, and destroys them. `text=auto` recognises them.
- **Writing passwords into the settings,** for example as part of a remote address. `git config --list` shows them to everybody who helps you.

## In production

- **Build machines** need an identity of their own, for example `build@bluecup.example`, set in the job with `git config` or with `GIT_AUTHOR_NAME` and so on. Then you see in the history what a machine has done. (`fatal: $HOME not set`? A service often has no home folder. Set `HOME` in the job.)
- **`.editorconfig`** is a relative of `.gitattributes`, but for the editor: it says how lines and indentations are written in the first place. Use both.
- **`git config --system`** in a container image is a good place for `safe.directory` with the folder of the build.
- **Compare settings** if "it only works on my computer": `git config --list --show-origin` from both, then `diff`. Remove secrets first.

## Oral questions

1. *In which places can Git be configured, and what applies in the end?* Strong answer: system, global, local, command; the last wins; `--show-origin`. ([All levels, and who wins](#all-levels-and-who-wins))
2. *How do you handle Windows and Linux in one team?* Strong answer: `.gitattributes` with `text=auto`, `eol=lf` for scripts, renormalise once, no rule per person. ([Line endings, properly](#line-endings-properly))
3. *How do you use a private and a business identity?* Strong answer: `includeIf`, with key and address; `useConfigOnly`. ([The right identity for each folder](#the-right-identity-for-each-folder))
4. *Why does Git not take over settings from a repository?* Strong answer: hooks, filters, editors are programs; foreign code; `safe.directory`. ([Safety](#safety-whose-repository-is-this))
5. *What can `.gitattributes` do besides line endings?* Strong answer: diff, merge, filter, export, with an example each. ([What else](#what-else-gitattributes-can-do))

## Cheat sheet

| Task | Command |
| --- | --- |
| Everything with its origin | `git config --list --show-origin --show-scope` |
| One setting | `git config --show-origin NAME` |
| Set, delete | `git config --global NAME VALUE`, `git config --global --unset NAME` |
| Edit in the editor | `git config --global --edit` |
| Only for one call | `git -c NAME=VALUE COMMAND` |
| Who am I in the next commit? | `git var GIT_AUTHOR_IDENT` |
| Show line endings | `git ls-files --eol` |
| Apply the rules | `git add --renormalize .` |
| Attributes of a file | `git check-attr -a FILE` |

## Primary sources

- [git-config](https://git-scm.com/docs/git-config), [gitattributes](https://git-scm.com/docs/gitattributes)
- [Pro Git: Git configuration](https://git-scm.com/book/en/v2/Customizing-Git-Git-Configuration) and [Git attributes](https://git-scm.com/book/en/v2/Customizing-Git-Git-Attributes)
- [GitHub: Configuring Git to handle line endings](https://docs.github.com/en/get-started/git-basics/configuring-git-to-handle-line-endings)

```next
You find out where a setting comes from, and have solved line endings for the whole team.
Priya's next commit has exactly one changed line. She brings a cake, and nobody at the Blue Cup asks what for. But a rule for line endings cannot recognise a price of 0.00, a script with a mistake, or a message that only says "fix". Somebody has to stand at the door, somebody who never sleeps and is never too polite to say no.
/programming/git/27-hooks/ | Hooks
```
