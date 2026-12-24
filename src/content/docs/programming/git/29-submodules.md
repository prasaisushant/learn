---
title: Submodules and subtrees
description: How to use one repository inside another, what a submodule really stores, why it surprises so many people, and when a subtree or a package is better.
sidebar:
  label: Submodules and subtrees
  order: 29
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 65 minutes with the lab.*

```story
Fourteen repositories, one logo. Somebody copied the folder `styles` fourteen times. That was in spring.
Now there are fourteen `styles` folders with nine different blues. Asha puts them side by side on the big screen. It looks like the paint department of a hardware shop.
"Then one repository for the colours", says Ben, "and the others only **point** to it. I read about that, it is called submodule. It's quite easy."
Asha stops chewing. "Ben. Nobody who has used it has ever said this sentence."
```

```guess
? What does the main repository store about a submodule?
- A copy of all of its files
- The name of its branch
+ An address and one single commit hash
! It is a bookmark on exactly one page. It does not follow the book when new pages are written.
```

## The basics first

### Three ways to use something of others

You have code that several projects need. Then there are three ways:

```cards
box | Package | The other project makes finished versions, and a package manager fetches them. The best way for most programs
eye | Submodule | Your repository contains a pointer to one commit of the other one
file | Subtree | The files of the other project are copied into your repository, with the possibility of updating them
```

A **submodule** is a complete repository in a folder of another one. The outer one is called the *superproject*. It remembers only two things: **where** the other one is, and **which commit** is wanted.

```scene
title Who knows what?
w folder 10,0.8 "website" "the superproject"
g file 48,0.1 ".gitmodules" "path and address"
p passport 48,1.4 "Entry styles" "commit 3f2a..."
s server 88,0.8 "styles.git" "a repository of its own"
step The superproject knows from `.gitmodules` where the other one is. | w>g "" blue ; g>s "address" blue | hi g
step And in its tree, there is one hash: exactly this state belongs to it. | w>p "" green ; p>s "one commit" green | hi p
step If a new commit appears in `styles.git`, **nothing** happens in the website. The bookmark stays where it is, until somebody moves it. | p>s "still the old one" gray | hi p,s
```

This is its strength, and the reason for nearly all surprises.

:::tip[First visit?]
Two things are enough: after `git clone`, a submodule is **empty** until you say `git submodule update --init`. And if you can use a package instead, do that.
:::

## Why this matters

You will meet submodules, whether you like them or not: in themes for websites, in firmware, in projects with C and C++, in Ansible roles, in large open source projects. Usually it goes like this: you clone, you build, and the build says `styles/cup.css: No such file or directory`. The folder is there, and it is empty.

Who knows the two things that a submodule stores needs one command. Who does not know them copies the files in by hand, commits, and now there is a tenth blue.

## Objectives

After this page you can:

- add, clone, update, and remove a submodule
- read what `git status` and `git diff` say about it
- explain and avoid the five typical traps
- use a subtree as an alternative
- choose between package, submodule, subtree and one common repository

## Prerequisites

- [Remote repositories](/programming/git/13-remotes/), [Tags](/programming/git/17-tags-and-releases/)
- [Blobs, trees and commits](/programming/git/22-objects/), with the mode `160000`

## Mental model

Think of a recipe that says: "Dough: see grandmother's book, **page 42, third edition**." The recipe does not contain the dough. Whoever wants to bake needs the book (`update --init`). If a fourth edition appears, the recipe still says "third edition", and this is good: your cake turns out the same. If you want the new dough, you change the note, and try it out first.

And whoever writes something new into the book must give the book back to the library **before** the others get the recipe with the new page number.

## In depth

### Add one

The script of the lab makes two servers, `styles.git` and `website.git`:

```bash
bash ~/learn/labs/programming/git/29-submodules/setup.sh
git config --global protocol.file.allow always
cd ~/submodule-lab
git clone -q website.git website
cd website
git submodule add ~/submodule-lab/styles.git styles
git status -s
```

```text
Created /home/you/submodule-lab/styles.git and /home/you/submodule-lab/website.git
Cloning into '/home/you/submodule-lab/website/styles'...
done.
A  .gitmodules
A  styles
```

:::note[Why protocol.file.allow?]
For safety, Git does not fetch submodules from folders on the same computer, since a strange repository could otherwise pull in private files from your disk. We allow it here because our "servers" are only folders. With a real address (`https://` or `git@`), you do not need it. At the end of the page, we turn it off again.
:::

Two entries are new. Look at both:

```bash
cat .gitmodules
git ls-files -s styles
git diff --staged --submodule=log styles
```

```text
[submodule "styles"]
	path = styles
	url = /home/you/submodule-lab/styles.git
160000 7488228d71ec5d5cbbe97fd5bd52656bf0cfa584 0	styles
Submodule styles 0000000...7488228 (new submodule)
```

- `.gitmodules` is a normal, committed file with the path and the address.
- The entry `styles` has the mode **160000**, called *gitlink*. It is no blob and no tree, but the hash of a commit in **another** repository.

The newest commit of `styles` is unfinished. For a fixed version, go into the folder. It is a normal repository, with everything that you know:

```bash
git -C styles log --oneline --decorate
git -C styles switch -q --detach v1.0.0
git add styles
git commit -q -m "Use the common styles, version 1.0.0"
git push -q
git submodule status
```

```text
7488228 (HEAD -> main, origin/main, origin/HEAD) Start the new design
03e36f4 (tag: v1.1.0) Colour the headings
1bde04c (tag: v1.0.0) Add the colours
 1bde04ca5c299bb079e7aa261da1db51f88770a1 styles (v1.0.0)
```

`git add styles` writes the new hash into the index. `git submodule status` shows hash, path, and the nearest tag. A `-` in front of it means "not fetched", a `+` means "another commit is checked out than the one that is noted".

What if you forget `submodule`, and simply clone a repository **into** yours, followed by `git add .`? Git warns:

```text title="Example"
warning: adding embedded git repository: inner
```

Take this seriously. Git has stored only the gitlink, but no address. All others get an empty folder that nobody can fill. Take it out with `git rm --cached -f inner`. (The folder on the disk stays. Without `-f`, Git refuses as long as the entry is not committed.) Then decide: a real submodule (`git submodule add ADDRESS inner`), or normal files (delete `inner/.git`, then `git add inner`).

### Clone one

```bash
cd ~/submodule-lab
git clone -q website.git ben
ls -A ben/styles | wc -l
cd ben
git submodule status
git submodule update --init
ls styles
git -C styles status | head -1
```

```text
0
-1bde04ca5c299bb079e7aa261da1db51f88770a1 styles
Submodule 'styles' (/home/you/submodule-lab/styles.git) registered for path 'styles'
Cloning into '/home/you/submodule-lab/ben/styles'...
done.
Submodule path 'styles': checked out '1bde04ca5c299bb079e7aa261da1db51f88770a1'
cup.css
HEAD detached at 1bde04c
```

After the clone, the folder is empty: trap number one. `update --init` does two things: `--init` takes the address from `.gitmodules` into your settings, `update` fetches and checks out **exactly the noted commit**. (Does the address in `.gitmodules` change later? Then your settings still have the old one. `git submodule sync` copies it again.) In one step:

```bash norun
git clone --recurse-submodules ADDRESS
```

If a submodule has submodules itself, add `--recursive`. With a **strange** repository, better clone without this option, read `.gitmodules`, and fetch then: these addresses were written by somebody else.

`HEAD detached`: the superproject notes a commit, not a branch. So the submodule stands on a commit. This is trap number two, see below.

### Get a new version

Somebody has to move the bookmark, on purpose:

```bash
cd ~/submodule-lab/website
git -C styles fetch -q
git -C styles switch -q --detach v1.1.0
git diff --submodule=log
git add styles
git commit -q -m "Styles 1.1.0: headings are coloured"
git push -q
```

```text
Submodule styles 1bde04c..03e36f4:
  > Colour the headings
```

This `--submodule=log` shows which commits come along. Without it, you see only two hashes. As a setting: `git config --global diff.submodule log`, and `git config --global status.submoduleSummary true`. With the second one, `git status` lists the new commits of each submodule, too.

If `.gitmodules` contains a branch (`git submodule add -b main ...`), then `git submodule update --remote` takes its newest commit. It is only a shortcut for "fetch and check out". You must still commit the new hash. So never call `--remote` in a build: two builds of the same commit would then give different results.

With many submodules, `git submodule foreach` runs one command in all of them: `git submodule foreach 'git fetch --tags'`.

### The others pull

```bash
cd ~/submodule-lab/ben
git pull -q
git status -s
git submodule status
git submodule update
git status -s
```

```text
 M styles
+1bde04ca5c299bb079e7aa261da1db51f88770a1 styles (v1.0.0)
Submodule path 'styles': checked out '03e36f4f87887a57cb9899d10af43dc8d506c7bc'
```

Trap number three. `git pull` has fetched the new bookmark, but **not** opened the new page. The `+` shows it, and `git status` says ` M styles`. Whoever now types `git commit -a` moves the bookmark **back** to the old version for everybody, without noticing it.

`git status -s` knows three different signs here:

| Sign | Inside the submodule |
| --- | --- |
| ` M` (capital) | Another commit is checked out |
| ` m` (small) | Files are changed, but not committed |
| ` ?` | There are new files that Git does not know |

Only the first one can be noted outside, with `git add styles`. For the other two, you must go inside.

One setting removes this trap:

```bash
git config --global submodule.recurse true
```

Then `pull`, `switch`, `reset` and others take the submodules along. (Not `clone`, this still needs `--recurse-submodules`.)

### The five traps

| Trap | You see | Protection |
| --- | --- | --- |
| 1. Empty after the clone | A folder without files | `--recurse-submodules`, a line in the README |
| 2. Commits without a branch | `HEAD detached` in the submodule. New commits get lost at the next `update` | First `git switch main` in the submodule, then work |
| 3. Old state after `pull` | ` M styles`, `+` | `submodule.recurse true` |
| 4. Not pushed | `not our ref` for all others | `push.recurseSubmodules check` |
| 5. No access | The build may read the superproject, but not the submodule | A token for both, relative addresses |

A relative address in `.gitmodules` such as `../styles.git` counts from the **address of the superproject**, not from your disk. With `https://git.example.com/team/website.git`, it becomes `https://git.example.com/team/styles.git`. Whoever clones with SSH gets the submodule with SSH as well.

Number four is the worst, because it hits only the **others**. You will see it in the break-fix scenario. This setting makes Git check before each push whether the submodule commits are on their server:

```bash
git config --global push.recurseSubmodules check
```

`on-demand` instead of `check` pushes them along.

### Both have moved the bookmark

Lena notes version 1.1.0, you note another one, and then you merge. Git says `CONFLICT (submodule): Merge conflict in styles`. There are no markers, because there are no lines: only two hashes. The question is always the same: **which commit contains both?**

```scene
title Two bookmarks, one book
b tower 6,0.8 "1.0.0" "the common beginning"
l tower 44,0 "1.1.0" "Lena's bookmark"
y tower 44,1.6 "a fix" "your bookmark"
m tower 88,0.8 "Merge" "contains both"
step In `styles`, two commits came from the same beginning. Lena points to one, you point to the other. | b>l "" blue ; b>y "" orange | hi l,y
step Neither contains the other. If you take one, the work of the other is missing. | b>l "" blue ; b>y "" orange | hi l,y
step So go into `styles`, and join them there. | l>m "" green ; y>m "" green | hi m
step Outside, the bookmark now points to this third commit. | l>m "" green ; y>m "" green | hi m
```

Go inside, and choose or make it:

```bash norun
cd styles
git fetch
git merge OTHER_HASH
git push origin HEAD:main
cd ..
git add styles
git commit
```

`git ls-files -s styles` shows the hashes: 1 is the common beginning, 2 is ours, 3 is theirs. If one of them already contains the other, `git switch --detach` to it is enough.

### Take it away again

```bash
cd ~/submodule-lab/website
git submodule deinit styles
git rm -q styles
git status -s
ls .git/modules
git restore --staged --worktree .gitmodules styles
git submodule update --init
```

```text
Cleared directory 'styles'
Submodule 'styles' (/home/you/submodule-lab/styles.git) unregistered for path 'styles'
M  .gitmodules
D  styles
styles
Submodule 'styles' (/home/you/submodule-lab/styles.git) registered for path 'styles'
Submodule path 'styles': checked out '03e36f4f87887a57cb9899d10af43dc8d506c7bc'
```

- `deinit` empties the folder.
- `git rm` deletes the entry and the lines in `.gitmodules`. Then you would commit. (Here, we took it all back.)
- In `.git/modules/styles` lies the real repository of the submodule. It stays, so that older versions of the website still work.

:::caution[`-f` throws work away]
If there are changes in the submodule that are not committed, Git refuses. In many instructions, you see `-f` here: this throws such changes away **without asking**.
:::

<details>
<summary>Special cases: another folder, and worktrees</summary>

- **Another folder:** `git mv styles css` moves a submodule and also corrects `.gitmodules`.
- **A [worktree](/programming/git/10-stash-and-worktrees/) with a filled submodule** cannot be removed normally: `working trees containing submodules cannot be moved or removed`. Look into the submodule for work that is not pushed, then `git worktree remove --force FOLDER`.

</details>

### Subtree: really bring the files in

`git subtree` copies the files of the other project into a folder, as normal files, and remembers in the message where they come from:

```bash
cd ~/submodule-lab
git init -q kiosk && cd kiosk
echo "<h1>Kiosk</h1>" > index.html
git add . && git commit -q -m "Add the page"
git subtree add --prefix=styles ~/submodule-lab/styles.git v1.0.0 --squash 2>&1 | tail -1
git ls-files
git subtree pull --prefix=styles ~/submodule-lab/styles.git v1.1.0 --squash -m "Styles 1.1.0" 2>&1 | tail -2
git log --oneline --graph
```

```text
Added dir 'styles'
index.html
styles/cup.css
 styles/cup.css | 1 +
 1 file changed, 1 insertion(+)
*   fb994ce (HEAD -> main) Styles 1.1.0
|\
| * 14e0f4f Squashed 'styles/' changes from 1bde04c..03e36f4
* | 618d786 Merge commit '833496415047723970f981caa8bd9129894ab1d2' as 'styles'
|\|
| * 8334964 Squashed 'styles/' content from commit 1bde04c
* a85be79 Add the page
```

Whoever clones this notices nothing: the files are simply there. `--squash` puts the history of the other project together into one commit. With `git subtree push`, changes can even go back.

| | Submodule | Subtree | Package |
| --- | --- | --- | --- |
| After the clone | Empty, an extra command | Everything there | An extra command that everybody knows |
| The version is | An exact commit | An exact copy | A version number in a lock file |
| Whose files are they? | Clearly the other project's | Mixed, changes happen easily | Clearly the other project's |
| Repository grows | Hardly | By all the files | Not at all |
| Changing both together | Two commits, two pushes | One commit, bringing it back is awkward | Two releases |
| Good for | Large or foreign source code, firmware, exact states | Small things that rarely change | Nearly everything else |

And a fourth way: **one** repository for everything, a *monorepo*. If the 14 websites and the styles always change together, they perhaps belong together. What this needs is in [Large repositories](/programming/git/30-large-repositories/).

## Worked example

**Problem:** the build says `styles/cup.css: No such file or directory`. On your computer, everything works.

1. **Is the folder empty or missing?** Empty: it smells like a submodule.
2. **Prove it:**

   ```bash
   cd ~/submodule-lab
   git clone -q website.git build
   cd build
   git submodule status
   git ls-tree HEAD styles
   ```

   ```text
   -03e36f4f87887a57cb9899d10af43dc8d506c7bc styles
   160000 commit 03e36f4f87887a57cb9899d10af43dc8d506c7bc	styles
   ```

   `-` in front of the hash: not fetched. `160000`: a submodule.

3. **Repair the build,** not the repository. In a script: `git submodule update --init --recursive`. In GitHub Actions: `submodules: recursive` in `actions/checkout`.
4. **Then it says** `could not read Username` or `Repository not found`? Then the build may not read the second repository. The automatic token of a GitHub Actions job is valid only for **one** repository. You need a deploy key or a token of a GitHub App with reading rights for `styles`.
5. **Think about it:** do we need a submodule for 40 lines of CSS? In this case, a small package would be a better fit.

## Demo lab

The files are in [`labs/programming/git/29-submodules`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/29-submodules). If you have followed the page, the submodule is already on the server with two versions. Otherwise: `setup.sh`, then the sections "Add one", "Clone one" and "Get a new version".

1. `website.git` contains the submodule `styles`, first with `v1.0.0`, then in a second commit with `v1.1.0`. All is pushed.
2. Now you make a new version of the styles **yourself**, from your folder `website`. Go into the submodule, onto the branch `main`, add a line to `cup.css`, commit, set the tag `v1.2.0`, and push the branch and the tag. Then note the new version in the website, and push this, too. Think about the order.
3. Ben's clone `ben` gets the new version.
4. Clone the website as `~/submodule-lab/second`, in **one** command, with filled styles.
5. Run `check.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash
cd ~/submodule-lab/website/styles
git switch -q main
git pull -q
echo "img { border-radius: 8px }" >> cup.css
git commit -q -am "Round the corners of the pictures"
git tag -a v1.2.0 -m "Version 1.2.0"
git push -q origin main v1.2.0
cd ..
git commit -q -am "Use styles v1.2.0"
git push -q
cd ..
git -C ben pull -q
git -C ben submodule update
git clone -q --recurse-submodules website.git second
git -C second submodule status
bash ~/learn/labs/programming/git/29-submodules/check.sh
```

```text
 6ac355a5bc42001663ffba0b63416dc390c2b3df styles (v1.2.0)
ok     the server knows the submodule styles
ok     an earlier commit was fixed on v1.1.0
ok     v1.2.0 and the branch main are on the server of styles
ok     the website is now fixed on v1.2.0
ok     Ben has v1.2.0, too
ok     the second clone is filled, with v1.2.0
6 of 6 correct
```

First inside, then outside: the bookmark must never point to a page that nobody else has. `git switch main` is the step that people forget. Without it, the commit would lie on a detached `HEAD`.

</details>

## Exercises

**Recall**

1. Which two pieces of information does the superproject store, and where?
2. Why is the folder empty after a normal clone?
3. What does a `+` in `git submodule status` mean?

**Apply**

4. Bring all submodules, also nested ones, to the noted state.
5. Run `git status` in all submodules with one command.
6. Show which commits of the submodule came along in the last commit of the superproject.

**Troubleshoot**

7. You have made two commits in the submodule. After `git submodule update`, they are gone. Where are they, and why?
8. A colleague's pull request about the menu also contains the line `Subproject commit ...`. What probably happened?
9. The address of the submodule has changed. You have adjusted `.gitmodules` and pulled, but Git still asks the old server. What is missing?

**Design**

10. A Go service and a Python service need the same definitions of an interface. Compare three ways.
11. Is `git submodule update --remote` in a build a good idea?
12. Write the three lines that belong in the README of a project with submodules.

<details>
<summary>Solutions</summary>

1. The address and path in `.gitmodules`, the commit as a gitlink in the tree.
2. A clone fetches only the superproject. The submodule is a repository of its own.
3. In the folder, another commit is checked out than the one that is noted.
4. `git submodule update --init --recursive`
5. `git submodule foreach 'git status -s'`
6. `git show --submodule=log`
7. They were made on a detached `HEAD`. `update` has checked out the noted commit. `git -C styles reflog` shows them, `git -C styles branch rescue HASH` keeps them.
8. After a `pull`, they did not update the submodule, and then committed everything with `-a`. So the bookmark went back. Take this line out.
9. `git submodule sync`: it takes the new address from `.gitmodules` over into the settings of your clone. If the old server does not exist any more, even the pull stops with `Errors during submodule fetch`. Then: `git pull --no-recurse-submodules`, `git submodule sync`, `git submodule update --init`.
10. Package: clean versions, but two package systems. Submodule: an exact state for both, with the traps. One common repository: simplest, if the same team changes everything. For an interface, often: its own repository, from which the pipeline builds one package per language.
11. No. The result then depends on the time, not on the commit. Let a robot make a pull request with the new hash instead, for example Dependabot or Renovate.
12. `git clone --recurse-submodules ADDRESS`, for existing clones `git submodule update --init --recursive`, and `git config submodule.recurse true`.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/29-submodules/break.sh
```

```text
Broken. Ben's clone is /home/you/broken-submodule/ben, the server is /home/you/broken-submodule/website.git
```

**What Asha reports:** "I want to clone the website, and it breaks off. Ben says: with me, it works."

```bash
cd ~/broken-submodule
git clone -q --recurse-submodules website.git asha 2>&1 | tail -4
```

```text
fatal: git upload-pack: not our ref 077fa69def3ff4c6aa8545a11d5f02c9df64b111
fatal: remote error: upload-pack: not our ref 077fa69def3ff4c6aa8545a11d5f02c9df64b111
fatal: Fetched in submodule path 'styles', but it did not contain 077fa69def3ff4c6aa8545a11d5f02c9df64b111. Direct fetching of that commit failed.
```

Repair it so that Asha gets Ben's new colours.

<details>
<summary>Solution</summary>

The website demands a commit that is not on the server of `styles`. So it can only be on the computer of the person who made it:

```bash
git -C asha ls-tree HEAD styles
git -C ben/styles status -sb
git -C ben/styles log --oneline -2
```

```text
160000 commit 077fa69def3ff4c6aa8545a11d5f02c9df64b111	styles
## main...origin/main [ahead 1]
077fa69 (HEAD -> main) Colour the headings
a2a344c (origin/main, origin/HEAD) Add the colours
```

`ahead 1`: Ben has committed in the submodule, and pushed only the website. The bookmark points to a page that only exists in his own copy of the book. Only he can repair it:

```bash
git -C ben/styles push -q
git -C asha submodule update --init
cat asha/styles/cup.css
git -C ben config push.recurseSubmodules check
```

```text
remote: Enumerating objects: 5, done.
remote: Counting objects: 100% (5/5), done.
remote: Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
Unpacking objects: 100% (3/3), 249 bytes | 249.00 KiB/s, done.
From /home/you/broken-submodule/styles
   a2a344c..077fa69  main       -> origin/main
Submodule path 'styles': checked out '077fa69def3ff4c6aa8545a11d5f02c9df64b111'
body { color: blue }
h1 { color: navy }
```

Ben is lucky that he was on `main` there. If Ben were on holiday and his computer switched off, somebody would have to set the bookmark back to the last commit that is on the server.

</details>

**Clean up.** At the end, take back the exception from the beginning. Do this even if you have not solved the scenario:

```bash
git config --global --unset protocol.file.allow
git config --global --unset submodule.recurse
git config --global --unset push.recurseSubmodules
```

(The last two are good settings. Keep them if you work with submodules.)

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does a superproject store about a submodule?
- Its files
+ Path, address, and one commit hash
- Its newest branch
! So the state is exactly fixed.

? After `git clone`, the folder of the submodule is empty. Which command fills it?
- `git pull`
+ `git submodule update --init`
- `git restore .`
! Or right at the beginning `--recurse-submodules`.

? In `styles.git`, there is a new commit. What happens in the website?
+ Nothing, until somebody moves the bookmark
- It is updated at the next pull
- The build fails
! The website stays on the noted commit.

? Type the option of `git clone` that fetches submodules at once.
= --recurse-submodules
~ --recursive
! Good for every README.

? After `git pull`, `git status` shows ` M styles`. You have changed nothing. What do you do?
- `git commit -a`
+ `git submodule update`
- `git rm styles`
! With `commit -a`, you would set the version back for everybody.

? Why does a submodule stand on a detached `HEAD` after `update`?
+ The superproject notes a commit, not a branch
- Because of an error
- Because the branch was deleted
! Before you work there: `git switch main`.

? The others get `not our ref`. What did you forget?
- To delete a branch
+ To push the submodule
- To set a tag
! `push.recurseSubmodules check` warns before.

? What does a subtree do differently?
- It stores only an address
+ It puts the files directly into the repository
- It needs its own server
! Nobody notices it when cloning.

? Which mode does a submodule have in the tree?
= 160000
! The entry is called gitlink.

? A small library is needed in five projects. What is usually the best way?
- A submodule
- Copying it
+ A package with version numbers
! Submodules are good for exact states of source code.
```

## Common mistakes

- **`git commit -a` after a pull,** without `submodule update`.
- **Working in the submodule without a branch.**
- **Pushing the superproject first.** The order is always: inside, then outside.
- **Deleting only the folder** if you want to remove a submodule. Use `git rm`, so that `.gitmodules` fits, too.

## In production

- **Updates as pull requests:** Dependabot and Renovate can move submodules. Then a new version is tested like any other change.
- **Ansible, Terraform, Helm** have their own ways for foreign parts (`requirements.yml`, module sources with `?ref=v1.2.0`, chart dependencies). They need no submodules, and are the usual way there. The rule stays the same: write down an exact version.
- **Many submodules** are a sign: look whether a package would be the better way.
- **Safety:** update foreign submodules only after looking at the changes. In a pull request, a new hash is only one line, but behind it there may be a thousand.

## Oral questions

1. *What is a submodule, and what is stored in Git?* Strong answer: repository in a repository, `.gitmodules` and gitlink, exact commit. ([Add one](#add-one))
2. *Which problems have you had with submodules?* Strong answer: empty, detached, old after pull, not pushed; with the protection against each. ([The five traps](#the-five-traps))
3. *Submodule, subtree or package?* Strong answer: criteria from the table; package as the normal case. ([Subtree](#subtree-really-bring-the-files-in))
4. *How do you update a submodule properly?* Strong answer: fetch, check out a version, look at the log, commit outside, test, pull request. ([Get a new version](#get-a-new-version))
5. *Why does the build fail with a private submodule?* Strong answer: token only for one repository; deploy key or app; relative addresses. ([Worked example](#worked-example))

## Cheat sheet

| Task | Command |
| --- | --- |
| Clone with everything | `git clone --recurse-submodules ADDRESS` |
| Fetch afterwards | `git submodule update --init --recursive` |
| Add | `git submodule add ADDRESS FOLDER` |
| State | `git submodule status` |
| New version | `git -C FOLDER switch --detach v1.1.0`, `git add FOLDER`, commit |
| What came along? | `git diff --submodule=log` |
| The address has changed | `git submodule sync`, then `git submodule update --init` |
| One command in all submodules | `git submodule foreach 'COMMAND'` |
| Take them along always | `git config submodule.recurse true` |
| Warn before the push | `git config push.recurseSubmodules check` |
| Remove | `git submodule deinit FOLDER`, `git rm FOLDER` (`-f` throws uncommitted changes away) |
| Subtree | `git subtree add --prefix=FOLDER ADDRESS TAG --squash` |

## Primary sources

- [Pro Git: Submodules](https://git-scm.com/book/en/v2/Git-Tools-Submodules)
- [git-submodule](https://git-scm.com/docs/git-submodule), [gitmodules](https://git-scm.com/docs/gitmodules)
- [git-subtree](https://github.com/git/git/blob/master/contrib/subtree/git-subtree.adoc)

```next
You use a repository inside another without falling into the five traps.
One blue. Everywhere. Asha takes a photo of the screen. Then she shows you her next order: product films, print files, a font with 14 languages. 60 gigabytes. "This also belongs to the website. So it goes into Git, right?" Ben, who still stands in the history with a coffee filter on his head, says nothing.
/programming/git/30-large-repositories/ | Large files and large repositories
```
