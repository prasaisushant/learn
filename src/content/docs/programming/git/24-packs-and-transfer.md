---
title: Packs, garbage collection and transfer
description: How Git makes thousands of states small, when it cleans up, what a fetch really sends, and how shallow and partial clones save time.
sidebar:
  label: Packs, cleaning, transfer
  order: 24
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
Three percent. 212 MiB. The advertising agency has kept the posters of the café in Git: 40 small text files, together 90 kilobytes. You fetch a coffee. Seven percent.
"What is in there?", asks Lena.
"Everything that has ever been in there", you say, and in the same moment you have an idea. There was once a company party. Somebody made a video of it. And you know who deleted it afterwards, "because it is too large".
```

```guess
? You delete a file of 500 MB and commit. How much smaller does the repository get?
- 500 MB
- About half of it
+ Not at all, it even grows a little
! The old commit still needs the file. The deletion is one more commit.
```

## The basics first

### Loose and packed

Each new object is first a file of its own, a **loose** object. This is quick to write, but not economical: if you change a file 100 times, it is there 100 times, each time complete (only compressed).

So Git packs from time to time. It looks for objects that are similar to each other, stores one of them completely, and for the others only the difference, a **delta**. All together go into **one** file, a *pack*.

```boxes
title 300 versions of one text
row Loose: each version complete
seg version 1 | complete | red
seg version 2 | complete | red
seg ... | complete | red
seg version 300 | complete | red
row Packed
seg version 300 | complete | green
seg all others | only the differences | green
```

See it for yourself. A text with 2,000 lines, and 300 commits that each change one line. (`seq -f` prints a line for each number and puts the number in the place of `%g`. The `sed` command adds the word "changed" at the end of line `$i`.)

```bash
mkdir ~/packing
cd ~/packing
git init -q
git config gc.auto 0
seq -f "Line %g of the price list, with some text behind it" 2000 > list.txt
for i in $(seq 300); do
  sed -i "${i}s/\$/ changed/" list.txt
  git add list.txt
  git commit -q -m "Change line $i"
done
ls -lh list.txt | cut -d' ' -f5
git count-objects -vH | head -4
```

```text title="Example run"
107K
count: 900
size: 4.69 MiB
in-pack: 0
packs: 0
```

900 loose objects: 300 blobs, 300 trees, 300 commits. Now pack them:

```bash
git gc --quiet
git count-objects -vH
```

```text title="Example run"
count: 0
size: 0 bytes
in-pack: 900
packs: 1
size-pack: 115.36 KiB
prune-packable: 0
garbage: 0
size-garbage: 0 bytes
```

`count` is now 0, and all 900 are in **one** pack. Compare `size` before and `size-pack` after it. 300 complete versions need hardly more space than a few.

You never have to do this yourself. Git does it alone, when there are many loose objects. And it packs for each push and fetch.

:::tip[First visit?]
Two sentences are enough: *Git packs by itself.* And: *what was once committed stays, also if you delete it later.* So large files should never go in.
:::

## Why this matters

A build runs 60 times a day, and clones the repository each time. It has 3 GB, because in the first year somebody saved the finished installation packages in it. Each clone takes four minutes. That is four hours a day, for files that nobody has needed for six years. The company buys faster machines. It does not help.

Then somebody writes seven more characters into the pipeline: `--depth`. The clone takes three seconds. And the next day, the version number in all packages is `unknown`, because the tags are missing.

Both, the solution and its side effect, follow from what is on this page.

## Objectives

After this page you can:

- explain loose objects, packs and deltas, and measure them
- say when Git cleans up, and what it deletes
- find the largest things in a history
- describe what client and server say to each other in a fetch
- choose between a full, a shallow and a partial clone, and know the side effects

## Prerequisites

- [Blobs, trees and commits](/programming/git/22-objects/)
- [Remote repositories](/programming/git/13-remotes/), [Recovering lost work](/programming/git/18-recovery/)

## Mental model

Think of a removal. Loose objects are single things that are lying around: easy to reach, but the car is full after three chairs. A pack is a well-packed box with a list on the lid. Nobody carries single spoons to the new flat. First somebody asks: "What do you already have there?", and then one box is packed, exactly with the rest.

```mermaid
flowchart LR
  A["git add, commit"] --> L["loose objects"]
  L -->|"git gc"| P["pack + index"]
  F["git fetch"] --> P
  L -->|"no sign leads there,<br/>older than 2 weeks"| X["deleted"]
```

## In depth

### Inside a pack

```bash
ls .git/objects/pack | sed 's/-[0-9a-f]*\./-HASH./'
git verify-pack -v .git/objects/pack/*.idx | grep blob | sort -k3 -n -r > /tmp/blobs.txt
head -2 /tmp/blobs.txt
tail -2 /tmp/blobs.txt
grep -cE 'blob +[0-9]+ [0-9]+ [0-9]+$' /tmp/blobs.txt
```

(`sort -k3 -n -r` sorts by the third column, as numbers, the largest first. The last line counts the lines without the two additional values of a delta, so the complete versions.)

```text
pack-HASH.idx
pack-HASH.pack
pack-HASH.rev
d8be2bf40dc86caa8202feea97d9a905392cc6d2 blob   109293 5443 44826
8bd251d3fbc00f6838784d024995cc5cbdb693eb blob   108557 5409 58184
bb656d91d647fd8b19b61db809ebf7e875d09ac7 blob   19 31 91643 32 7a8e021695d539a2368432b266abae2ead0e1245
8bca92cabd79b130cd2acbd083863a2f05f7f6d6 blob   19 31 91721 33 bb656d91d647fd8b19b61db809ebf7e875d09ac7
4
```

| File | What for |
| --- | --- |
| `.pack` | The objects themselves |
| `.idx` | A table of contents: where in the pack is which hash? (It is also called "index", but it has nothing to do with the index of `git add`) |
| `.rev` | The same the other way round, for faster sending |

`verify-pack -v` lists: hash, type, size, **size in the pack**, position. The first two lines are complete versions: more than 100,000 bytes, compressed to about 5,400. The last two are deltas: 19 bytes describe the whole change. (In the pack, they need 31 bytes, because each entry also has a small head and the reference to its basis.) For a delta, two more values follow: how long the chain is, and the hash of the object on which it is based.

The last number says how many of the 300 versions are complete. Why not only one? To read a delta, Git must first put together everything on which it is based. So that this does not take for ever, a chain has at most 50 links.

Four complete versions with 50 links each would only be about 200, not 300. The reason: several deltas may stand on the **same** object. It is not one long chain, but a small tree:

```mermaid
flowchart RL
  D1["delta 1"] --> F["complete version"]
  D2["delta 2"] --> D1
  D3["delta 3"] --> D2
  E1["another delta"] --> D1
  E2["and one more"] --> E1
```

Two surprising details:

- The **newest** version is usually the complete one, and the old ones are the deltas. This is good, because you mostly need the newest.
- Similar means *similar content*, not "same file". Git does not know versions of a file. It sorts by name and size and tries out neighbours.

With pictures, videos and ZIP files, it finds nothing: they are already compressed, and a small change makes all bytes different. Each version then counts fully. This is why Git and large binary files do not get along.

### Cleaning up: `git gc` and `git maintenance`

`git gc` does four things: it packs loose objects, packs the references, deletes old entries in the diaries, and deletes objects to which nothing leads and that are older than two weeks. Many commands start it by themselves, when there are about 6,700 loose objects or 50 packs.

```scene
title The life of an object
s passport 8,0.7 "A sign" "leads to it"
d book 36,0.7 "The diary" "still knows it"
n bell 64,0.7 "Nothing" "leads to it"
x no 92,0.7 "Deleted"
step A branch, a tag, the stash or the index leads to it. It is safe, for ever. | s>d "" gray | hi s
step You delete the branch. Now only a diary knows the commit, normally for 30 days. | s>d "branch -D" orange | hi d
step The entry ends. Nothing leads to the object any more. `git fsck` still finds it. | d>n "entry ends" orange | hi n
step `git gc` runs. Is the object older than two weeks? Then it is deleted. | n>x "gc" red | hi x
```

What counts as a sign here? Branches, tags, the notes `origin/...`, the newest stash, all diaries, the index, and the `HEAD` of each worktree. **Not** `ORIG_HEAD`. So a commit after `reset --hard` survives, but only because it is in the diary.

**Why the two weeks?** When Git makes a commit, it first writes the contents, then the trees, then the commit, and only at the very end it moves the sign. For a moment, everything new hangs in the air. If another process cleans up in exactly this moment, it deletes the half-finished commit under its hands.

`git gc --prune=now` drops the two weeks. You should know it, and hardly ever use it. It deletes at once what has no sign and no diary entry: a deleted stash, or a version of a file that was added, but then replaced by another `git add` and never committed. Never use it while somebody works in this repository.

:::danger[Two commands that you will find together]
`git reflog expire --expire=now --all` and then `git gc --prune=now`: this is the way to **really** delete something. But the list of stashes is a diary, too. So the first command also empties `git stash list`, and the second one deletes all stashes but the newest. Type `git stash list` before, and make branches out of what you still need: for each one `git stash branch NAME`, then `git add -A` and `git commit`, before you take the next one.
:::

For large repositories, it is better to clean up regularly in the background:

```bash norun
git maintenance start
```

Then your system runs small jobs every hour, day and week: fetching in advance, packing in small steps, and a list of all commits (*commit-graph*), which makes `git log --graph` much faster. `git maintenance stop` ends it. You can also write this list by hand:

```bash
git commit-graph write --reachable
ls .git/objects/info
```

```text
commit-graph  packs
```

`--reachable` means: all commits to which a sign leads. (`packs` is a list of the packs, for old web servers.)

<details>
<summary>Two messages from the cleaning</summary>

- `There are too many unreachable loose objects; run 'git prune'`: you have made many commits anew in the last two weeks, and they are still waiting. Wait, too. Or, if nothing is to be rescued and no other Git is running: `git prune`, and delete `.git/gc.log`. (`git prune` deletes what nobody needs, `git repack` makes the packs. `git gc` calls both, with safe waiting times.)
- `gc is already running on machine ... pid ...`: look on that machine whether this process still lives. Only if not: `git gc --force`.

</details>

### Find what is large

```bash
bash ~/learn/labs/programming/git/24-packs-and-transfer/setup.sh
cd ~/packs-lab
git clone -q server.git full
cd full
du -sh --exclude=.git .
du -sh .git
```

```text title="Example run"
Created /home/you/packs-lab/server.git
2.0M	.
11M	.git
```

(`du` adds up the space on the disk. `-s` prints only the sum, `-h` in readable units, and `--exclude` leaves something out.) 2 MB of files, but 11 MB of archive. This one command lists the largest contents of the whole history, with their names:

```bash
git rev-list --objects --all |
  git cat-file --batch-check='%(objecttype) %(objectsize) %(rest)' |
  grep '^blob' | sort -k2 -n -r | head -3
```

```text
blob 9000000 media/party-video.mp4
blob 2000000 poster.png
blob 311 notes.txt
```

Read the pipe step by step: `rev-list --objects --all` lists every object that can be reached, with its path. `cat-file --batch-check` writes the type and size for each, `%(rest)` is the path. Then only the blobs, sorted by the second column, the largest first.

There is the party. Who brought it, and who took it away?

```bash
git log --date=short --format='%h %an %ad %s' --stat -- media | cat
```

```text title="Example run"
4c4f560 Ben 2026-03-02 Remove the video, it is too large

 media/party-video.mp4 | Bin 9000000 -> 0 bytes
 1 file changed, 0 insertions(+), 0 deletions(-)
1ee4eef Ben 2026-03-02 Save the video of the party

 media/party-video.mp4 | Bin 0 -> 9000000 bytes
 1 file changed, 0 insertions(+), 0 deletions(-)
```

Ben, both times. He drives the van, and he had filmed the party. (On your screen, the hashes are different.) (`Bin` stands for a binary file. There, Git counts bytes, before and after, and no lines. So 0 insertions is normal.)

You can only really get rid of it by rewriting the history, with `git filter-repo --strip-blobs-bigger-than 5M`, and with the whole price from [Secrets in the history](/programming/git/21-secrets/). What belongs into Git instead is in [Large files](/programming/git/30-large-repositories/).

### What happens in a fetch?

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: "Which signs do you have?"
  S->>C: main = 5c1..., v1.2.0 = 99a...
  Note over C: 5c1... is missing here
  C->>S: want 5c1..., have 3f8..., 27b...
  S->>C: "I know 3f8." (common point found)
  S->>C: one pack: exactly what is missing
  Note over C: check, store, move origin/main
```

The two do not compare files. They compare **signs**, and look for the last commit that both know (*want* and *have*). Then the server packs exactly the objects in between. So a fetch after a day of work is a matter of a second, also with 20 years of history.

You can listen to it:

```bash
cd ~/packs-lab
git init -q listen
cd listen
GIT_TRACE_PACKET=1 git fetch -q --depth 1 "file://$HOME/packs-lab/server.git" main 2>&1 | grep -oE 'fetch[<>] .*' | grep -E 'version|command|heads/main|want|deepen|done$'
```

```text title="Example run"
fetch< version 2
fetch> command=ls-refs
fetch> ref-prefix refs/heads/main
fetch< d31d595342f8a38c96e492520a55cbd30855c80c refs/heads/main
fetch> command=fetch
fetch> deepen 1
fetch> want d31d595342f8a38c96e492520a55cbd30855c80c
fetch> done
```

`>` is what your Git says, `<` is the answer. You see the version of the protocol, the question for the signs (`ls-refs`), the answer with the hash of `main`, and then `want` with exactly this hash. `ref-prefix` means "tell me only about this sign". `deepen 1` is the `--depth 1`. `done` means "I have nothing more to say, please send". (There is no `have`, because this repository is still empty. The filter with `grep` leaves out technical lines.) `GIT_TRACE_PACKET=1` shows this conversation for every remote.

The older protocol, version 0, began differently: the server always sent the list of **all** its signs first, also if you wanted only one. With 200,000 branches, these were many megabytes for each small fetch. This is why the question with `ref-prefix` was invented.

One more trick: the server may send a delta whose basis is not in the pack, because it knows that you already have it (a *thin pack*). Your Git adds the missing piece when it stores the pack, because on the disk, a pack must be complete.

The lines that you see at each clone now have a meaning, too: *Enumerating* (which objects are needed?), *Counting*, *Compressing* (looking for deltas), *Receiving*, *Resolving deltas* (your computer calculates the names of all objects anew, so it checks everything). A small fetch with fewer than 100 objects is unpacked into loose ones, so that not every fetch leaves a tiny pack behind.

### Three ways to clone less

```bash
cd ~/packs-lab
git clone -q --depth 1 "file://$PWD/server.git" shallow
git clone -q --filter=blob:none "file://$PWD/server.git" partial
for d in full shallow partial; do
  echo "$d: $(git -C $d rev-list --count HEAD) commits, $(du -sh $d/.git | cut -f1)"
done
```

```text title="Example run"
remote: Enumerating objects: 3, done.
remote: Counting objects: 100% (3/3), done.
remote: Compressing objects: 100% (2/2), done.
remote: Total 3 (delta 0), reused 3 (delta 0), pack-reused 0 (from 0)
Receiving objects: 100% (3/3), 1.91 MiB | 72.37 MiB/s, done.
full: 44 commits, 11M
shallow: 1 commits, 2.1M
partial: 44 commits, 2.2M
```

The first five lines come from the **partial** clone, although it has a `-q`. First it got all commits and trees, without contents. Then it wanted to fill the folder and noticed: three contents are missing. So Git sent a second request for exactly these 3 objects, and this is its report. You are watching the trick at work.

(For a folder on the same disk, `file://` is necessary. Otherwise Git ignores these options and makes hard links: a second name for the same data on the disk. This is quick, needs no space, and is safe, because these files never change. But it is no backup. `--no-hardlinks` makes real copies.)

| | Full | Shallow, `--depth 1` | Partial, `--filter=blob:none` |
| --- | --- | --- | --- |
| Commits | All | Only the newest | All |
| Old file contents | All | None | Only when they are needed |
| `git log`, `git describe`, `merge-base` | ✓ | ✗ wrong or empty | ✓ |
| `git blame`, `git log -p` | ✓ | ✗ | ✓, but loads something each time |
| Without network | ✓ | ✓ | ✗ sometimes |
| Good for | Daily work, small projects | Builds that throw everything away afterwards | Daily work with large projects |

Two relatives: `--filter=tree:0` leaves out the trees, too. This is even smaller, and only good for builds that need the list of commits. And if you need exactly **one** old commit: `git fetch --depth 1 origin FULL-HASH`, then `git switch --detach FETCH_HEAD`. 

<details>
<summary>Your own server refuses the single commit</summary>

Fetching one hash works with protocol version 2, the default today. Over SSH, a server speaks it only if the line `AcceptEnv GIT_PROTOCOL` is in `/etc/ssh/sshd_config`, the settings of its SSH service. Otherwise, set `git config uploadpack.allowAnySHA1InWant true` in the repository on the server.

</details>

Look at how a partial clone fetches something later:

```bash
cd ~/packs-lab/partial
git rev-list --objects --all --missing=print | grep -c '^?'
git show HEAD~30:notes.txt | tail -1
git rev-list --objects --all --missing=print | grep -c '^?'
```

```text
40
remote: Enumerating objects: 1, done.
remote: Counting objects: 100% (1/1), done.
remote: Total 1 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
Receiving objects: 100% (1/1), 81 bytes | 81.00 KiB/s, done.
Line 12
39
```

`--missing=print` lists with a `?` what is not here. After looking at an old file, it is one less. Git has quietly got it.

The third way is to have less in the **folder**: *sparse checkout*, in [Large repositories](/programming/git/30-large-repositories/). For the server, a filter must be allowed (`uploadpack.allowFilter`). GitHub and GitLab do so.

:::caution[Shallow and then more]
A shallow clone that is updated again and again can become **more** expensive than a full one, because the server has to calculate a special border each time. Use `--depth` for clones that you throw away. For a clone that stays, use `--filter`. `git fetch --unshallow` turns a shallow one into a full one, `--deepen=50` fetches 50 more commits, and `--shallow-since=2026-01-01` goes back to a date. You can commit and push from a shallow clone as usual.
:::

## Worked example

**Problem:** the build takes 6 minutes, 4 of them for "Clone repository". Make it faster without breaking anything.

1. **Measure:** what is large? The pipe from above says: 2.8 GB of old installation packages.
2. **What does the build need?** The files of one commit. And `git describe` for the version number. This needs commits and tags, but **no old contents**.
3. **So which clone?** `--depth 1` is the fastest, but `describe` breaks. `--filter=blob:none` brings all commits and tags, and no old packages. This fits exactly.
4. **Measure again:** 9 seconds. The version number is right.
5. **The cause,** later: packages belong into a package store. Clean the history once, with an appointment.
6. **Write it down** in the pipeline as a comment: "blob:none because of `git describe`", so that nobody "optimises" it to `--depth 1` next year.

## Demo lab

You have already seen `~/packs-lab`. The files are in [`labs/programming/git/24-packs-and-transfer`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/24-packs-and-transfer). In `~/packs-lab`, there must be at the end:

1. `full`, a complete clone, `shallow` with only one commit, and `partial` with all commits, but without old contents.
2. A file `answers.txt` with four lines: which is the largest file in the history (path), and which commit brought it? Which is the second largest? And, with a little thinking: in **how many** commits is the largest file part of the state? It was not deleted at once.

   ```text title="answers.txt"
   file: PATH
   added: HASH
   second: PATH
   commits: NUMBER
   ```

3. Something new: a second shallow clone, `grown`. Then turn it into a complete one, without cloning again.
4. Run `check.sh`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

The three clones exist already from above. The rest. For the last question, look at the two commits from `git log -- media`. The file is in all commits from the one that brought it (included) to the one that removed it (not included). `A~1..B~1` counts exactly these:

```bash
cd ~/packs-lab
file=$(git -C full rev-list --objects --all | git -C full cat-file --batch-check='%(objecttype) %(objectsize) %(rest)' | grep '^blob' | sort -k2 -n -r | head -1 | cut -d' ' -f3)
added=$(git -C full log --diff-filter=A --format=%h -- "$file")
removed=$(git -C full log --diff-filter=D --format=%h -- "$file")
number=$(git -C full rev-list --count "$added~1..$removed~1")
printf '%s\n' "file: $file" "added: $added" "second: poster.png" "commits: $number" > answers.txt
cat answers.txt
git clone -q --depth 1 "file://$PWD/server.git" grown
git -C grown fetch -q --unshallow
bash ~/learn/labs/programming/git/24-packs-and-transfer/check.sh
```

```text
file: media/party-video.mp4
added: 1ee4eef
second: poster.png
commits: 10
ok     full is a complete clone
ok     file: the largest file in the history
ok     added: the commit that brought it
ok     second: the second largest file
ok     commits: in how many commits the video is part of the state
ok     shallow has only the last commit
ok     partial has all commits, but was cloned without old contents
ok     partial is small
ok     grown was shallow and is complete now
9 of 9 correct
```

`--diff-filter=A` shows only commits in which the file was added, and `D` those in which it was deleted. (That `poster.png` is the second, you saw in the list above.)

</details>

## Exercises

**Recall**

1. What is a delta, and which version is usually stored completely?
2. When does Git delete an object?
3. What do `want` and `have` mean in a fetch?

**Apply**

4. Show how many loose and how many packed objects your repository has.
5. Clone a large project so that `git log` works completely, but as little as possible is loaded.
6. List the five largest files of the history.

**Troubleshoot**

7. A repository with 200 versions of a 5 MB Photoshop file has nearly 1 GB. Another one with 200 versions of a 5 MB text file has 12 MB. Why?
8. You have deleted a file with `filter-repo`, but `.git` is just as large as before. What is missing?
9. In a shallow clone, `git merge-base main feature` prints nothing. Why?

**Design**

10. Your pipeline needs the changed files of a pull request, `git diff main...HEAD`. How do you clone?
11. 300 developers clone a 12 GB repository each morning on fresh cloud machines. Name three measures.
12. Is it worth running `git gc --aggressive` every night on the server?

<details>
<summary>Solutions</summary>

1. The difference to another object. Usually, the newest is complete.
2. If nothing leads to it (no sign, no diary) and it is older than two weeks, at the next `gc`.
3. `want`: I need this commit. `have`: I already have this one.
4. `git count-objects -v`: `count` and `in-pack`.
5. `git clone --filter=blob:none ADDRESS`
6. `git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(objectsize) %(rest)' | grep '^blob' | sort -k2 -n -r | head -5`
7. The Photoshop file is compressed, so versions have hardly anything in common, and deltas do not help. Texts are similar line by line.
8. The old objects are still in the diaries, or younger than two weeks: first `git stash list`, because the next command empties this list, too. Then `git reflog expire --expire=now --all`, `git gc --prune=now`. (A normal run of `filter-repo` does this by itself. The server needs it separately.)
9. The common commit is not in the clone. `git fetch --unshallow`, or fetch deeper with `git fetch --deepen=200`.
10. With all commits: full or `--filter=blob:none`. With `--depth 1`, the common ancestor is missing.
11. For example partial clones, sparse checkout, machine images that already contain a clone from the night (then only `fetch`), a mirror near the machines, moving large files out.
12. No. It takes much computing time for a few percent. `git maintenance` in small steps is better.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/24-packs-and-transfer/break.sh
```

```text
Broken. Ben's clone is /home/you/broken-build/ben, the build server has /home/you/broken-build/runner
```

**What Ben reports:** "On my computer, the package is called `menu-v1.4.0-3-g...`, and it lists 3 changes. On the build server, the same script makes `menu-unknown` with 0 changes. The same commit!"

Compare `~/broken-build/ben` and `~/broken-build/runner`. Make the build server right. Then say which one line you would change in the pipeline.

<details>
<summary>Solution</summary>

```bash
cd ~/broken-build
(cd ben && bash build.sh)
cd runner
bash build.sh
git describe
git rev-parse --is-shallow-repository
git log --oneline
```

```text
Package menu-v1.4.0-3-gac45976, changes since the last version: 3
Package menu-unknown, changes since the last version: 0
fatal: No names found, cannot describe anything.
true
ac45976 (grafted, HEAD -> main, origin/main, origin/HEAD) Change 3
```

`grafted` in the log and `true` from `--is-shallow-repository` say: the history was cut off at this place. There is only one commit, and no tag. `git describe` finds nothing on the way back, because there is no way.

```bash
git fetch -q --unshallow --tags
bash build.sh
```

```text
Package menu-v1.4.0-3-gac45976, changes since the last version: 3
```

In the pipeline: instead of `--depth 1`, use `--filter=blob:none`. In GitHub Actions, it is `fetch-depth: 0` in `actions/checkout`, optionally with `filter: blob:none`. And the script itself should **stop** if there is no version, and not quietly write `unknown`.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is a loose object?
- An object without a sign
+ An object that is still a file of its own
- A damaged object
! Git packs them later.

? What does Git store as a delta?
- The difference between two commits
+ The difference between two similar objects in a pack
- The difference between folder and index
! A detail of storage. Commits are still complete states.

? A file of 500 MB was committed and deleted in the next commit. How large is a full clone?
+ It contains the 500 MB
- Without the 500 MB
- Half of it
! The old commit still needs it.

? Which files grow a repository the most?
- Long texts that are changed often
+ Large binary files that are changed often
- Many small texts
! Deltas hardly help there.

? Type the option of `git clone` that brings all commits, but no old file contents.
= --filter=blob:none
! A partial clone. The rest comes when it is needed.

? Type the option of `git clone` that brings only the last commit.
= --depth 1
= --depth=1
! A shallow clone, good for throwing away.

? In the build, `git describe` finds no tag. What is the most probable cause?
- The tag was deleted
+ The clone is shallow
- Git is too old
! History and tags are missing.

? What do client and server compare first in a fetch?
- All files
- The size
+ The signs, and then which commits both know
! Then one pack with exactly the difference follows.

? What does `git gc --prune=now` do that is dangerous?
- It deletes branches
+ It deletes objects without a sign at once, also ones that you still wanted to rescue
- It deletes your files
! The lost property office is emptied.

? When should you run `git gc` yourself?
- Every evening
- Before each push
+ Hardly ever, Git does it by itself
! For large repositories: `git maintenance start`.
```

## Common mistakes

- **`--depth 1` everywhere,** and then being surprised about missing versions, wrong diffs and strange `blame` results.
- **Deleting a large file** and believing that this solved it.
- **Deleting `.git/objects/pack` or lock files there** because the disk is full. This is your history.
- **Committing results:** installation packages, `node_modules`, videos. Everything that can be made anew does not belong in it.

## In production

- **Limits:** GitHub refuses single files larger than 100 MB, and warns from 50 MB. A hook that stops everything above 5 MB saves you from the next party video: [Hooks](/programming/git/27-hooks/).
- **Caches in the pipeline:** some systems keep a clone and only fetch. This is fast, but then the folder must be cleaned properly: `git clean -ffdx` (two `f`: also folders that contain a repository of their own).
- **Bitmaps:** servers prepare lists of which objects belong to which commit, so that a clone does not have to be calculated anew each time. `git repack -adb` makes them, for your own server: `-a` everything into one pack, `-d` delete the old ones, `-b` with a bitmap.
- **`git clone --bundle-uri`** gets the large, old part from a normal web server or a *CDN* (servers near the user that deliver large files), and only the rest from Git.

<details>
<summary>For large repositories: many packs, strange files, and the controls of repack</summary>

| You see or want | What it is |
| --- | --- |
| Many packs, and everything is slow | Git must look into the list of each one. `git multi-pack-index write` makes **one** list for all. `git repack -d --geometric=2` joins the small packs and leaves the big one alone |
| `pack-HASH.keep` | "Do not touch this pack." Good for a huge old one |
| `pack-HASH.mtimes` | Belongs to a pack of things that nobody needs any more, but that are too young to be deleted. It remembers how old each one is |
| `tmp_pack_...` | Left over from an interrupted job. `count-objects` calls it `garbage`. If no Git is running, you may delete **these** files |
| `refs/prefetch/` | The background job fetches in advance to this place, and not into `origin/main`. So your view of the server only changes when **you** fetch |
| `git gc --aggressive` | Calculates for a long time and usually brings little |
| `git repack --window=N` | With how many neighbours is each object compared? Normally 10. More costs time when packing |
| `git repack --depth=N` | How long may a chain be? Normally 50. More costs time when reading |
| `signal 9` when packing | The memory was not enough. `pack.windowMemory 100m` and `pack.threads 1` make it modest |

A repack writes the new pack completely before it deletes the old ones. So it needs space for both.

</details>

## Oral questions

1. *How does Git keep repositories small although it stores complete states?* Strong answer: same content once, compression, packs with deltas; limits with binary files. ([Loose and packed](#loose-and-packed))
2. *What does `git gc` do?* Strong answer: pack, clean up diaries, delete unreachable old objects; automatic; the danger of `--prune=now`. ([Cleaning up](#cleaning-up-git-gc-and-git-maintenance))
3. *What is the difference between a shallow and a partial clone?* Strong answer: cut history against missing contents; side effects; when which. ([Three ways to clone less](#three-ways-to-clone-less))
4. *What happens during a `git fetch`?* Strong answer: list of signs, want and have, common commit, one pack, check, move the notes. ([What happens in a fetch?](#what-happens-in-a-fetch))
5. *A repository is much too large. How do you proceed?* Strong answer: measure, name the largest objects, partial clone as first aid, rewriting with an appointment, prevention. ([Find what is large](#find-what-is-large))

## Cheat sheet

| Task | Command |
| --- | --- |
| How large, how many? | `git count-objects -vH` |
| Pack and clean up | `git gc` |
| Regularly in the background | `git maintenance start` |
| Largest contents | `git rev-list --objects --all \| git cat-file --batch-check='%(objecttype) %(objectsize) %(rest)'` |
| Only the last commit | `git clone --depth 1 ADDRESS` |
| All commits, few contents | `git clone --filter=blob:none ADDRESS` |
| Shallow into full | `git fetch --unshallow` |
| Is it shallow? | `git rev-parse --is-shallow-repository` |
| Listen to the conversation | `GIT_TRACE_PACKET=1 git fetch` |

## Primary sources

- [Pro Git: Packfiles](https://git-scm.com/book/en/v2/Git-Internals-Packfiles) and [Transfer protocols](https://git-scm.com/book/en/v2/Git-Internals-Transfer-Protocols)
- [git-gc](https://git-scm.com/docs/git-gc), [git-maintenance](https://git-scm.com/docs/git-maintenance), [Partial clone](https://git-scm.com/docs/partial-clone)
- [GitHub: About large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)

```next
You measure what makes a repository large, and choose the right kind of clone.
The video is found: the whole evening, four hours of it, filmed from the shelf. In the last hour, Ben dances on a table for eleven seconds, with a coffee filter on his head. Mira says that it may stay. One last question about the inside is open: Git joins two people's work in the same file without understanding one word of it, and sometimes it gets it wrong **without** a conflict. How does it decide?
/programming/git/25-merge-engine/ | Diff and merge inside
```
