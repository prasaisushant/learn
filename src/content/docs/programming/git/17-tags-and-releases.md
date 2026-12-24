---
title: Tags and releases
description: Give versions a name with annotated tags, number them so that others understand you, describe any state, and publish a release that cannot be changed.
sidebar:
  label: Tags and releases
  order: 17
---

*Tested with Git 2.53.0 on Ubuntu 26.04. The parts about GitHub follow its documentation and were not run here. Time: about 80 minutes with the lab.*

```story
"Which version is running in the harbour?" "c47f..."
Mira does not want to spell letters over the phone. She wants to say "one point four", as with everything in her life that has a number on it.
Ben has already given names to versions once. In the harbour runs `v1.2.0`. At the station also runs `v1.2.0`. In the harbour there is cocoa on the menu. At the station there is not.
```

```guess
? How can the same version have two different contents?
- Git has made a mistake
- One of the two computers is broken
+ Somebody has moved the name afterwards
! Commits cannot be changed, but names can. A version number is a promise, and people keep it, not Git.
```

## The basics first

### A sign that stays

You know [branches](/programming/git/07-branches/): signs that move on with each commit. A **tag** is a sign that **stays**. It says: "this exact state is version 1.0.0."

```boxes
title Two sorts of signs
row The history
seg c1 | v1.0.0 | green
seg c2 | no sign | purple
seg c3 | v1.1.0 | green
seg c4 | main | blue
row What happens with the next commit?
seg Tags | stay on c1 and c3 | green
seg Branch | moves to c5 | blue
```

### Do it

```bash
mkdir ~/versions
cd ~/versions
git init -q
echo "Coffee 3.70" > menu.txt
git add . && git commit -q -m "Add the menu"
git tag -a v1.0.0 -m "First version for the station"
echo "Tea 3.10" >> menu.txt
git commit -q -am "Sell tea"
git log --oneline
git tag
```

```text
a26049e (HEAD -> main) Sell tea
1abd14b (tag: v1.0.0) Add the menu
v1.0.0
```

`-a` makes an **annotated** tag, with its own message, `-m` is that message. `git tag` alone lists all of them. From now on, you can write `v1.0.0` everywhere instead of a hash:

```bash
git show v1.0.0:menu.txt
git diff --stat v1.0.0 main
```

```text
Coffee 3.70
 menu.txt | 1 +
 1 file changed, 1 insertion(+)
```

A tag is **not** pushed by itself. You send it by name:

```bash norun
git push origin v1.0.0
```

### What the numbers say

Most projects use **semantic versioning**, SemVer for short. Three numbers, three promises to those who use your work:

```boxes
title v2.5.1
row MAJOR.MINOR.PATCH
seg 2 | MAJOR: careful, something you use has changed or gone | red
seg 5 | MINOR: something new, everything old still works | blue
seg 1 | PATCH: only repairs. Take it | green
```

:::tip[First visit?]
`git tag -a`, `git push origin TAG`, and the three numbers. That is enough for your first release.
:::

## Why this matters

In March 2025, somebody got access to `tj-actions/changed-files`. This is a **GitHub Action**: a ready-made building block for pipelines, written by somebody else. The pipeline names it with a tag, and downloads it **again at each run**. More than 20,000 repositories used this one. They did not publish a new version. They **moved the existing tags**, almost all of them, to a commit with malicious code, which wrote the secrets of the pipelines into the logs.

Thousands of projects had written `uses: tj-actions/changed-files@v45` and changed nothing. The next morning, they ran foreign code.

Not affected were those who had written the hash instead of the tag. A hash cannot be moved. After this page you know why, and when a name is enough.

## Objectives

After this page you can:

- make annotated tags, look at them, push them and delete them
- choose the next version number from the changes, and defend it
- say for any state how far it is from the last version
- write release notes from the history, and build a package from a tag
- explain why published tags are never moved, and what to do instead
- protect tags and releases on the server

## Prerequisites

- [Remote repositories](/programming/git/13-remotes/)
- [Team workflows](/programming/git/16-workflows/), for release branches

## Mental model

```mermaid
flowchart LR
  T["annotated tag v1.1.0<br/>who, when, why"] --> C["commit"]
  L["lightweight tag<br/>only a name"] --> C
  B["branch main<br/>moves on"] --> C2["newer commit"] --> C
  C --> S["the files<br/>of this version"]
```

A tag is a name for **one** commit. A release is more: the tag, plus notes for people, plus the built packages. Git knows only the tag. The rest is made by the website or your pipeline.

## In depth

### Two kinds of tags

```bash
git tag test-harbour
git show v1.0.0 --stat
git cat-file -t v1.0.0
git cat-file -t test-harbour
```

```text
tag v1.0.0
Tagger: You <you@example.com>
Date:   Mon Mar 2 09:07:00 2026 +0000

First version for the station

commit 1abd14b0bd5b90a604e66a361f9b8b9136788df6 (tag: v1.0.0)
Author: You <you@example.com>
Date:   Mon Mar 2 09:06:00 2026 +0000

    Add the menu

 menu.txt | 1 +
 1 file changed, 1 insertion(+)
tag
commit
```

The annotated tag shows its own part at the top: who made it, when, and the message. Below that comes the commit. `git cat-file -t` asks for the **t**ype of a thing: the annotated tag is a `tag`, an object of its own. The lightweight one is only another name for the `commit`.

Forgot a tag? It can still be put on an older commit. Write the hash at the end: `git tag -a v1.0.1 -m "TEXT" HASH`.

| | Annotated, `-a` | Lightweight |
| --- | --- | --- |
| Author, date, message | Yes | No |
| Can be signed | Yes, with `-s`: [Signing](/programming/git/28-signing/) | No |
| `git describe` uses it | Yes | Only with `--tags` |
| For | Versions | Notes for yourself |

### The next number

Look at the changes since the last version and take the **highest** step that you find:

| What has changed? | Step | From 1.4.2 to |
| --- | --- | --- |
| A mistake repaired, nothing else different | PATCH | 1.4.3 |
| Something new, and old usage still works | MINOR | 1.5.0 |
| Somebody must change something in order to update | MAJOR | 2.0.0 |

The numbers on the right begin at 0 again. Special cases:

- `0.x` means: "we are still trying things out." Everything may change.
- `2.0.0-rc.1` is a **pre-release**, a candidate. It comes **before** `2.0.0`. Several of them are sorted like this: letters by the alphabet (`beta` before `rc`), numbers as numbers (`rc.2` before `rc.10`). On GitHub, mark such a release as *pre-release*. Then people can load it, but it is not shown as "Latest".
- `1.4.3+build.77` is additional information. It does not count in the order.
- The `v` in front is a custom of Git tags, the version itself is `1.4.3`. The Go tools insist on the `v`: see [Packages and modules](/programming/go/13-packages-and-modules/).

Sort like a person and not like a dictionary, where 1.10 comes before 1.9:

```bash
mkdir ~/sorting
cd ~/sorting
git init -q
git commit -q --allow-empty -m "Start"
for v in v1.9.0 v1.10.0 v2.0.0-rc.1 v2.0.0; do git tag -a "$v" -m "$v"; done
echo "Dictionary:"; git tag
echo "Versions:"; git -c versionsort.suffix=-rc tag --sort=version:refname
```

```text
Dictionary:
v1.10.0
v1.9.0
v2.0.0
v2.0.0-rc.1
Versions:
v1.9.0
v1.10.0
v2.0.0-rc.1
v2.0.0
```

`-c NAME=VALUE` is a setting for just this one call. `versionsort.suffix=-rc` says that `-rc` comes before the finished version. Without it, the candidate would stand behind it.

What is a **breaking change**? Not what you planned, but what others rely on. A renamed option, another text in an error message that a script searches for, a stricter check. In doubt, take the higher step. Numbers are free.

:::note[Not everybody needs SemVer]
A website has no users who "update" it. There, a date (`2026.03.02`) or the number of the build is enough. SemVer is for things on which **other programs** depend. Ubuntu uses dates, too: 26.04 is April 2026.
:::

### How far away am I? `git describe`

You find a machine, and somebody has built the program between two versions:

```bash
cd ~/versions
git describe
git switch -q --detach v1.0.0
git describe
git switch -q main
```

```text
v1.0.0-1-ga26049e
v1.0.0
```

```boxes
title v1.0.0-1-g...
row The parts
seg v1.0.0 | the last annotated tag | green
seg 1 | commits since then | blue
seg g | stands for Git | purple
seg hash | exactly this commit | orange
```

Exactly on a tag, only its name is shown. More questions that Git can answer:

| Question | Command |
| --- | --- |
| Are there changes that are not in any commit? Then `-dirty` stands at the end. (New, untracked files do not count) | `git describe --dirty` |
| Is there a tag exactly here? If not, it is an error. Good at the beginning of a release script | `git describe --exact-match` |
| Which tags are on this commit, if there are several? (`describe` names only the newest annotated one) | `git tag --points-at HEAD` |
| Is a **final** version exactly here, and no `-rc`? | `git describe --exact-match --match 'v*' --exclude '*-rc*'` |
| One repository, several programs, such as `api/v1.2.0` and `till/v3.0.0`: only this one | `git describe --match 'api/v*'` |

Build it into every program, so that `--version` can answer:

```bash
cat > version.sh <<'EOT'
#!/usr/bin/env bash
echo "menu $(git describe --tags --always --dirty)"
EOT
bash version.sh
echo "Cocoa 3.90" >> menu.txt
bash version.sh
git restore menu.txt
rm version.sh
```

```text
menu test-harbour
menu test-harbour-dirty
```

`--tags` also takes lightweight tags (here it found `test-harbour`), and `--always` shows at least a hash if there is no tag at all. In practice, the build does this once and writes the result **into** the package, because there is no Git at the customer's place.

### Notes for people

The raw material is in the history:

```bash
git log --oneline v1.0.0..main
git shortlog v1.0.0..main
```

```text
a26049e (HEAD -> main, tag: test-harbour) Sell tea
You (1):
      Sell tea
```

`git shortlog` groups by author. (`--no-merges` leaves out the merge commits, in both commands.) But a list of commits is not a text for users. Mira does not want to read "refactor parser". Three headings are enough: **New**, **Repaired**, **You must do something**. The last one belongs at the top.

If the commits follow a pattern such as `feat:` and `fix:` ([Good commits](/programming/git/06-good-commits/)), tools can choose the number and write a draft. GitHub can make the draft from the titles of the pull requests. A *label* is a coloured word that people attach to a pull request on the website, such as `feature`. Which label goes under which heading stands in a file:

```yaml title=".github/release.yml"
changelog:
  exclude:
    labels:
      - ignore-for-release
  categories:
    - title: You must do something
      labels:
        - breaking-change
    - title: New
      labels:
        - feature
    - title: Everything else
      labels:
        - "*"
```

`exclude` leaves pull requests with these labels out. Under `categories` stand the headings, and `"*"` takes everything that is left.

### Build a package from a tag

```bash
git archive --prefix=menu-1.0.0/ -o /tmp/menu-1.0.0.tar.gz v1.0.0
tar -tzf /tmp/menu-1.0.0.tar.gz
```

```text
menu-1.0.0/
menu-1.0.0/menu.txt
```

`git archive` packs the files of a state **without** `.git`, and without anything that only lies around in your folder. `--prefix` is the folder in the package, `-o` the output file. In `tar -tzf`, `t` lists the content, `z` stands for gzip, and `f` names the file.

If something should not come along, for example the tests, write the line `tests/ export-ignore` into the file `.gitattributes`. This file stands in the top folder, gives rules for paths, and is committed like `.gitignore`. `git archive` reads it from the state that it packs, so it must be in there **before** you make the tag. For a tag that exists already, there is `--worktree-attributes`: then it takes the file from your folder. ([Configuration](/programming/git/26-configuration/) tells more about it.)

There is no Git in the package, so it does not know which commit it is. `git archive` can write it in. In `.gitattributes`: `VERSION export-subst`. And in the file `VERSION` stands only `$Format:%H$`. In the package, you will find the full hash there.

### Send, get and delete

| Task | Command |
| --- | --- |
| Push one tag | `git push origin v1.1.0` |
| Push the branch with all annotated tags that belong to it | `git push --follow-tags` |
| Push all, also the private notes | `git push --tags`. Better not |
| Get all | `git fetch --tags` |
| List all, with the first line of the message | `git tag -n` |
| Delete here | `git tag -d v1.1.0` |
| Delete on the server | `git push origin --delete v1.1.0` |

With `git config --global push.followTags true`, a normal `git push` takes the annotated tags along.

`git fetch` brings tags that lie on the fetched commits by itself. But it **never** changes a tag that you already have. This is important in a moment.

A deleted tag likes to come back. It is gone here and on the server, but Lena still has it, types `git push --tags`, and there it is again. So everybody deletes it at home first: `git tag -d v1.1.0`, or `git fetch --prune --prune-tags` (this deletes **all** tags that the server does not have, also private ones). Then once more on the server.

Did you delete one by mistake? Git prints a hash: `Deleted tag 'v9' (was 4095fb0)`. For an annotated tag, this is the tag itself, not the commit. `git tag v9 4095fb0` brings it back, with its author and its message.

`git ls-remote --tags origin` shows the tags of the server. An annotated one appears twice: `refs/tags/v1.0.0` is the tag itself, and `refs/tags/v1.0.0^{}` is the commit behind it. To compare with a commit, take the second line.

### Never move a published tag

You have published `v1.2.0`, and one minute later you see that something is missing. Your hand already wants to do `git tag -f`. Don't. Whoever has fetched in this minute has the old `v1.2.0` and keeps it **without any message**. From then on, there are two truths.

The right way costs one line: **`v1.2.1`**. Numbers cost nothing.

Is this true for all tags? There are tags that are *meant* to move, such as `v4` for GitHub Actions, or `latest` for container images. They mean: "the newest of this series." This is comfortable, but then the content changes without you. For things that run with your secrets, write the hash, with the version as a comment for people:

```yaml title="A hash cannot be moved"
- uses: actions/checkout@0123456789abcdef0123456789abcdef01234567 # v4.2.2 (an invented hash)
```

Tools such as Dependabot and Renovate understand this comment, and propose new hashes through a pull request.

On GitHub, you can enforce it, too:

- A **ruleset** for tags such as `v*`: forbid updating and deleting. If a tag starts your delivery, also say **who may create** one. Otherwise, everybody who may push can deliver.
- **Immutable releases:** if this is turned on, neither the tag nor the attached files can be changed after publishing. So first make a draft, attach everything, then publish. GitHub also makes a signed statement, with which others can check what they have downloaded.
- **Checksums:** many projects put a file `SHA256SUMS` beside the downloads. `sha256sum -c SHA256SUMS` finds damaged files. It does not help against somebody who controls the page: they exchange both. For this, you need a [signature](/programming/git/28-signing/).

### A repair for an old version

The combination of [Team workflows](/programming/git/16-workflows/#release-branches) and tags: the branch for the old version begins at its tag.

```mermaid
flowchart LR
  A["v1.0.0"] --> B["new things"] --> F["repair"] --> M["v1.1.0"]
  A --> C["copy of the repair"] --> P["v1.0.1"]
```

```bash norun
git switch -c release/1.0 v1.0.0
git cherry-pick -x HASH
git tag -a v1.0.1 -m "Version 1.0.1"
git push origin release/1.0 v1.0.1
```

The branch can also be made years later. The tag has kept the place. Which version has a certain commit in it? `git tag --contains HASH`. Which branches? `git branch -a --contains HASH`.

## Worked example

**Problem:** this time, it is about the program of the till, not the menu. The new branch at the airport says: "The tea is charged twice!" At the station, everything is fine. The station has the newest release, and the airport has "some 1.0".

First the history of it. The mistake was repaired, and then there was a release:

```bash
cd ~/versions
echo "tea once" > till.txt
git add . && git commit -q -m "Charge the tea only once"
git tag -a v1.1.0 -m "Version 1.1.0"
git log --oneline --decorate-refs='refs/tags/v*'
```

```text
f8ad2e1 (tag: v1.1.0) Charge the tea only once
a26049e Sell tea
1abd14b (tag: v1.0.0) Add the menu
```

(`--decorate-refs` shows only the names that fit the pattern, here the real versions.)

1. **Which version exactly?** Not "some 1.0". The till can tell it with `--version`: `v1.0.0-1-ga26049e`. One commit after 1.0.0, with the hash `a26049e`. So it is not a proper release at all. Somebody has built it on their own computer.
2. **In which release is the repair?** Git can answer directly. `--contains` lists the tags that contain a commit. (The two first lines look up the hashes and keep them in variables: `fix` is the repair, `airport` the commit from the version text.)

   ```bash
   fix=$(git log --format=%h -1 --grep="Charge the tea")
   airport=$(git log --format=%h -1 --grep="Sell tea")
   git tag --contains $fix
   ```

   ```text
   v1.1.0
   ```

3. **Has the airport this repair?** Ask whether the commit of the repair is an ancestor of the commit at the airport. `git merge-base --is-ancestor A B` prints nothing. It answers only with success or failure, so let the shell speak:

   ```bash
   git merge-base --is-ancestor $fix $airport && echo "it has the repair" || echo "it does not have the repair"
   git log --oneline $airport..$fix
   ```

   ```text
   it does not have the repair
   f8ad2e1 (HEAD -> main, tag: v1.1.0) Charge the tea only once
   ```

   (Careful: `||` also speaks if the command **fails**, for example because this hash is not in your repository. Then the answer is an error above the line, and "it does not have the repair" means nothing.)

   The second command shows what the airport is missing: exactly this one commit.
4. **Tell Mira** something that she can use: "Repaired in 1.1.0. The airport has a state before it. We deliver 1.1.0 tonight."
5. **The real mistake** is something else: why can a self-built state get to a till? From now on, only packages that the pipeline has built from a tag are delivered.

## Demo lab

The files are in [`labs/programming/git/17-tags-and-releases`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/17-tags-and-releases). The script creates a server and your clone with the version `v1.0.0`:

```bash
bash ~/learn/labs/programming/git/17-tags-and-releases/setup.sh
cd ~/release-lab/you
git log --oneline
```

```text
Created /home/you/release-lab with server.git and you. The last version is v1.0.0.
0d3a8dc (HEAD -> main, origin/main) docs: explain the options
9946d7b feat: add the option --no-prices
d49603b fix: no empty line at the end
13fb60d (tag: v1.0.0) feat: show the menu
```

1. Look at the commits since `v1.0.0`. Which number does the next version get? Make the annotated tag. Its message must mention the new option.
2. A customer wants to stay on 1.0, but needs the repair of the empty line. Make `v1.0.1`, with only this repair.
3. On `main`, change the prices to cents: `Coffee 350`, `Tea 290`. Other programs read this file. Commit, and choose the number. (If you write a `!` into the message, use single quotes.)
4. Pack `v1.1.0` into `~/release-lab/menu-1.1.0.tar.gz`, with the folder `menu-1.1.0/` in it.
5. Push `main` and all new tags.
6. Run `check.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

A repair and a new option: MINOR wins. And look at the message with the `!`: it stands in **single** quotes. In double quotes, Bash takes `!:` for a command of its history and answers `unrecognized history modifier`. Then no commit is made, and the tag would land on the wrong one.

```bash
git tag -a v1.1.0 -m "Version 1.1.0" -m "New: the option --no-prices. Repaired: the empty line at the end."
git switch -q -c release/1.0 v1.0.0
git cherry-pick -x $(git log --format=%h --grep="^fix:" main)
git tag -a v1.0.1 -m "Version 1.0.1"
git switch -q main
printf 'Coffee 350\nTea 290\n' > menu.txt
git commit -q -am 'feat!: prices are in cents now'
git tag -a v2.0.0 -m "Version 2.0.0. You must do something: prices are in cents."
git archive --prefix=menu-1.1.0/ -o ../menu-1.1.0.tar.gz v1.1.0
git push -q origin main v1.0.1 v1.1.0 v2.0.0
git log --oneline --graph --all
bash ~/learn/labs/programming/git/17-tags-and-releases/check.sh
```

```text
[release/1.0 59f8d71] fix: no empty line at the end
 Date: Mon Mar 2 09:52:00 2026 +0000
 1 file changed, 1 insertion(+)
* 4f7b11a (HEAD -> main, tag: v2.0.0, origin/main) feat!: prices are in cents now
* 0d3a8dc (tag: v1.1.0) docs: explain the options
* 9946d7b feat: add the option --no-prices
* d49603b fix: no empty line at the end
| * 59f8d71 (tag: v1.0.1, release/1.0) fix: no empty line at the end
|/
* 13fb60d (tag: v1.0.0) feat: show the menu
ok     v1.1.0 is an annotated tag on the right commit
ok     its message mentions the new option
ok     v1.0.1 has only the fix, not the new option
ok     v2.0.0 has prices in cents
ok     menu-1.1.0.tar.gz has the right content
ok     the server has exactly the four tags
6 of 6 correct
```

The prices look harmless, but every program that reads the file would show "350.00". So this is MAJOR. The `!` in `feat!:` marks a breaking change.

</details>

## Exercises

**Recall**

1. What is the difference between a tag and a branch?
2. What does an annotated tag have that a lightweight one does not?
3. What does each of the three numbers in SemVer promise?

**Apply**

4. The version is 2.3.4. What is the next one: (a) a new option, (b) a corrected typing mistake in an error text, (c) an option removed?
5. Show all versions that contain the commit `a1b2c3d`, sorted properly.
6. Read this: `v3.1.0-14-g9fceb02-dirty`.

**Troubleshoot**

7. You have made a tag, and nobody sees it on GitHub. Why?
8. In the pipeline, `git describe` says `fatal: No names found, cannot describe anything`. On your computer, it works. What is different?
9. `git fetch --tags` says `! [rejected] v1.2.0 -> v1.2.0 (would clobber existing tag)`. What has happened?

**Design**

10. You publish an internal library. Somebody asks: "Why not just always use `main`?" Answer.
11. Which version scheme do you take for: a website, a command line tool, a monthly data report?
12. You notice five minutes after the release that a file with a secret is in the package. Which steps?

<details>
<summary>Solutions</summary>

1. A branch moves on with each commit, a tag stays on one commit.
2. Author, date, message, and possibly a signature. It is an object of its own.
3. MAJOR: something you use may have changed. MINOR: something new, nothing old broken. PATCH: only repairs.
4. (a) 2.4.0. (b) 2.3.5, if no script searches for the text. (c) 3.0.0.
5. `git tag --contains a1b2c3d --sort=version:refname`
6. 14 commits after v3.1.0, on the commit 9fceb02, and with changes that were not committed.
7. Tags are not pushed by itself: `git push origin TAG`.
8. The pipeline has cloned only the last commit (`--depth 1`), without tags. Get the whole history there. In `actions/checkout`, this is `fetch-depth: 0`.
9. On the server, `v1.2.0` is on another commit than yours: somebody has moved the tag. Your Git does not overwrite yours. First clarify who has which state.
10. With `main`, everybody's build changes without anybody deciding it, and nobody can say later what was in it. A version makes the change visible, and possible to take back.
11. Website: date or build number. Tool: SemVer, scripts depend on it. Report: the date, `2026-03`.
12. Make the secret invalid first. Then take the release off the website, publish a new one with a new number, and tell the users. Do not reuse the old number. Then: how did the file get into the package?

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/17-tags-and-releases/break.sh
```

```text
Broken. Look at /home/you/broken-release/station and /home/you/broken-release/harbour
```

**What Mira reports:** "The station and the harbour both have version 1.2.0. I have looked at it myself, on both screens. But there is cocoa only in the harbour!"

Find out in `~/broken-release/station` and `~/broken-release/harbour` what has happened. Then repair it so that it stays repaired, and so that nobody can confuse the two states again. Ben's clone is in `ben`.

<details>
<summary>Hint</summary>

The names are the same. Compare what is behind them: `git rev-parse v1.2.0^{commit}` shows the commit to which a tag leads.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-release
for place in station harbour; do
  echo "$place: $(git -C $place describe) = $(git -C $place rev-parse --short 'v1.2.0^{commit}')"
done
git -C station fetch --tags
```

```text
station: v1.2.0 = fd23ed9
harbour: v1.2.0 = 4875a65
remote: Enumerating objects: 6, done.
remote: Counting objects: 100% (6/6), done.
remote: Compressing objects: 100% (2/2), done.
remote: Total 4 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
Unpacking objects: 100% (4/4), 371 bytes | 371.00 KiB/s, done.
From /home/you/broken-release/server
   fd23ed9..4875a65  main       -> origin/main
 ! [rejected]        v1.2.0     -> v1.2.0  (would clobber existing tag)
```

The same name, two commits. Ben had moved the tag with `-f`, because he had forgotten the cocoa. The station had fetched before, the harbour afterwards. A normal `fetch` says nothing, only `--tags` reveals it: `would clobber existing tag`, "I would overwrite a tag that you have".

Do not move anything again. Which of the two is the "real" 1.2.0 cannot be decided any more, so it gets a successor that is clear for both:

```bash
cd ben
git tag -a v1.2.1 -m "Version 1.2.1" -m "The same content as the second v1.2.0. Please do not use v1.2.0 any more: this tag was moved."
git push -q origin v1.2.1
cd ..
for place in station harbour; do
  git -C $place fetch -q origin tag v1.2.1
  git -C $place switch -q --detach v1.2.1
  echo "$place: $(git -C $place describe) = $(git -C $place rev-parse --short 'v1.2.1^{commit}')"
done
cat station/menu.txt
```

```text
station: v1.2.1 = 4875a65
harbour: v1.2.1 = 4875a65
Coffee 3.70
Tea 3.10
Cocoa 3.90
```

`git fetch origin tag NAME` gets exactly one tag. And so that it does not happen again: a rule on the server that forbids changing `v*`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? You make a commit. What happens to the tag on the commit before?
- It moves along
+ It stays
- It is deleted
! That is the difference to a branch.

? Type the command that makes the annotated tag `v1.0.0` with the message "First".
= git tag -a v1.0.0 -m "First"
= git tag -a v1.0.0 -m First
= git tag -a -m "First" v1.0.0
= git tag -m "First" v1.0.0
! `-a` is for annotated. With `-m`, Git makes an annotated one anyway.

? The version is 1.9.3, and you add a new option. The old ones all work. What is next?
- 1.9.4
+ 1.10.0
- 2.0.0
! These are numbers, not decimals: after 9 comes 10.

? You remove an option that hardly anybody uses. What is next after 1.4.2?
- 1.4.3
- 1.5.0
+ 2.0.0
! "Hardly anybody" is somebody.

? Which command pushes the tag `v1.1.0`?
- `git push`
+ `git push origin v1.1.0`
- `git commit --tag`
! Tags are not sent by themselves.

? What does `v1.0.0-5-gabc1234` mean?
- Version 1.0.0, fifth repair
+ Five commits after v1.0.0, on commit abc1234
- Five versions before v1.0.0
! The `g` stands for Git.

? You published `v1.2.0` and forgot a file. What do you do?
- Move the tag with `-f`
- Delete the tag and make it again
+ Publish `v1.2.1`
! Whoever has the old one keeps it without a message.

? What was attacked in the case of `tj-actions/changed-files`?
- The hashes of the commits
+ The existing tags were moved to malicious code
- The passwords of the users
! Whoever had written a hash was not affected.

? Type the command that shows all tags that contain the commit `abc1234`.
= git tag --contains abc1234
! So you find out in which version a repair is.

? What does `git archive` leave out?
- Text files
+ The folder `.git` and everything that is not in the commit
- Large files
! It packs the state of a commit, not your folder.
```

## Common mistakes

- **Moving tags.** The most expensive way to save a number.
- **`git push --tags`.** Sends your private notes to everybody, too.
- **The number by feeling.** "It was a lot of work" is not a reason for MAJOR. The only question is what it means for others.
- **Never leaving 0.x.** If people use it in production, it is 1.0.
- **Building the release on your own laptop.** Then nobody knows what was in it. The pipeline builds from the tag, always.

## In production

- **The tag starts the release:** most pipelines run on `push` of a tag `v*`: test, build, sign, publish. Keep to the order: first `main` is green, **then** the tag is put on exactly this commit. If you tag first and the tests fail, the number is used up, because you do not move a tag. More in the DevOps module.
- **Container images:** the same story. `menu:latest` moves. `menu:1.4.1` could move. `menu@sha256:...` cannot. In production, deliver the last one.
- **Support:** say how long an old version will get repairs, and write it down publicly.
- **Reproducible builds:** the aim is that anybody who builds the tag gets exactly the same package, byte for byte. Then you no longer have to trust the builder. Dates in the package are the most common obstacle.

## Oral questions

1. *What is the difference between annotated and lightweight tags?* Strong answer: an own object with author, date, message, signature; `describe`; when which one. ([Two kinds of tags](#two-kinds-of-tags))
2. *How do you decide on the next version number?* Strong answer: the biggest effect on users; breaking is what others rely on; 0.x, pre-release. ([The next number](#the-next-number))
3. *Why must a published tag not be moved?* Strong answer: existing clones keep the old one silently, two truths, supply chain attacks; new number; protection. ([Never move a published tag](#never-move-a-published-tag))
4. *How do you find out what is running on a machine?* Strong answer: `describe` built into the package, `--dirty`, `tag --contains`. ([How far away am I?](#how-far-away-am-i-git-describe))
5. *Tag or hash in a pipeline?* Strong answer: comfort against safety; hash with a comment, a bot for updates. ([Never move a published tag](#never-move-a-published-tag))

## Cheat sheet

| Task | Command |
| --- | --- |
| Make a version | `git tag -a v1.1.0 -m "TEXT"` |
| For an older commit | `git tag -a v1.0.1 -m "TEXT" HASH` |
| Send | `git push origin v1.1.0` |
| Look at it | `git show v1.1.0` |
| List, sorted | `git tag --sort=version:refname`, only some: `git tag -l 'v1.*'` |
| Where am I? | `git describe --tags --always --dirty` |
| In which version is it? | `git tag --contains HASH` |
| What is new? | `git log --oneline v1.0.0..v1.1.0` |
| Pack it | `git archive --prefix=NAME/ -o NAME.tar.gz v1.1.0` |
| Repair an old version | `git switch -c release/1.0 v1.0.0` |

## Primary sources

- [Pro Git: Tagging](https://git-scm.com/book/en/v2/Git-Basics-Tagging), [git-tag](https://git-scm.com/docs/git-tag) with the chapter "On Re-tagging", [git-describe](https://git-scm.com/docs/git-describe)
- [Semantic Versioning 2.0.0](https://semver.org/)
- [GitHub: Immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases) and [Generated release notes](https://docs.github.com/en/repositories/releasing-projects-on-github/automatically-generated-release-notes)
- [CISA: The compromise of tj-actions/changed-files](https://cisa.gov/news-events/alerts/2025/03/18/supply-chain-compromise-third-party-github-action-cve-2025-30066)

```next
You can work with others, deliver versions, and say what runs where. Stage 3 is done, and Mira has a number that she can say over the phone.
That evening, you clean the cellar. There is still Tom's laptop, with the repository that you copied to `~/recipes-tom`. "Remove bun recipe. Sorry, Mira." The spices are missing, and the branch with them was deleted. Everybody says: gone. You know Git better by now, and look at the word "deleted" for a long time.
/programming/git/18-recovery/ | Recovering lost work
```
