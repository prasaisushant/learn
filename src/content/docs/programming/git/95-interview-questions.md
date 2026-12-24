---
title: Interview questions
description: Git interview questions from basic to expert, each with a short answer, the details, and the question that often comes next.
sidebar:
  label: Interview questions
  order: 95
---

*For Git 2.53. Everything here is taught in the lessons, and each answer has a link to its lesson.*

These are 73 questions that people ask in interviews for developers, administrators and DevOps engineers. The answers are closed, so that you can try first.

```cards
person | 1. Say it aloud | Read the question, and answer as if somebody sat in front of you. Knowing it and saying it are two different things
eye | 2. Compare | Open the block. "Short answer" is what you can say in 30 seconds
book | 3. Go deeper | Read the details, and open the lesson if something is new
question | 4. Go on | Answer "They may ask next", too. This is where many people stop
```

**What does a good answer look like?** First one clear sentence. Then the command with which you would check or do it. Then one trap or one experience. And then stop talking, and let the other person ask.

```story
"Your colleague has overwritten main with a force push. What do you do?" asks the man at the table.
One person lists six commands. They are all correct.
The next one says: "First I tell everybody not to pull. Then I look for the last good hash, probably in somebody's reflog." Then they ask back: "Is main protected with you?"
Both know Git. Only one of them has worked with other people.
```

| Topic | Questions | Basic | Intermediate | Advanced |
| --- | --- | --- | --- | --- |
| [Basics and everyday work](#basics-and-everyday-work) | 7 | 6 | 1 | 0 |
| [Branches and merging](#branches-and-merging) | 10 | 3 | 6 | 1 |
| [Undoing and rescue](#undoing-and-rescue) | 6 | 2 | 3 | 1 |
| [Working with others](#working-with-others) | 7 | 3 | 4 | 0 |
| [Workflows and releases](#workflows-and-releases) | 6 | 3 | 3 | 0 |
| [How Git works inside](#how-git-works-inside) | 8 | 0 | 3 | 5 |
| [Safety and secrets](#safety-and-secrets) | 5 | 1 | 3 | 1 |
| [Automation and large repositories](#automation-and-large-repositories) | 7 | 0 | 6 | 1 |
| [Git in operations](#git-in-operations) | 7 | 0 | 5 | 2 |
| [Scenarios: what do you do?](#scenarios-what-do-you-do) | 7 | 0 | 5 | 2 |
| [How you work](#how-you-work) | 3 | 1 | 2 | 0 |

After the questions, go on with the [interview tasks](/programming/git/96-interview-tasks/). There, you repair and build things yourself.

## Basics and everyday work

<details>
<summary><strong>Basic</strong> · What is Git, and why do teams use version control at all?</summary>

**Short answer.** Git is a distributed version control system. It stores every state of a project with author, time and reason, so a team can work at the same time, compare, and go back to every state.

**Go deeper.** Distributed means that every clone contains the whole history. You can commit, compare and search without a network. A server such as GitHub is an agreed meeting point with pull requests and rights, but Git itself does not need it. Lesson: [What Git is](/programming/git/01-what-is-git/).

**They may ask next.** "What is the difference between Git and GitHub?" Git is the program, GitHub is a platform that keeps repositories and adds reviews, rights and builds.

</details>

<details>
<summary><strong>Basic</strong> · What are the working directory, the index and the repository?</summary>

**Short answer.** The working directory holds the files that I edit. The index holds what the next commit will contain. The repository holds the finished commits.

**Go deeper.** `git add` copies from the folder into the index, `git commit` makes a commit from the index. `git diff` compares folder and index, `git diff --staged` compares index and last commit. The index is a complete list of all files, not a list of changes. Lessons: [Three places](/programming/git/02-three-places/), [The index](/programming/git/23-refs-and-index/).

**They may ask next.** "Why is there an index at all?" It lets you choose exactly what belongs into a commit, for example only two of three changes with `git add -p`.

</details>

<details>
<summary><strong>Basic</strong> · What do you do from an empty folder to the first push?</summary>

**Short answer.** `git init`, write files, `git add`, `git commit -m`, `git remote add origin ADDRESS`, `git push -u origin main`.

**Go deeper.** `-u` notes which remote branch belongs to the local one, so later `git push` is enough. If the repository exists on the server already, `git clone` does the first and the fifth step. Lessons: [The first repository](/programming/git/01-what-is-git/), [Remotes](/programming/git/13-remotes/).

**They may ask next.** "What if the server already has a README?" The push is refused, because the histories have nothing in common. Clone first and put your files in, or join both with `--allow-unrelated-histories`.

</details>

<details>
<summary><strong>Basic</strong> · What does <code>git status</code> tell you?</summary>

**Short answer.** On which branch I am, how it stands to the remote branch, what is prepared, what is changed, what is unknown, and whether an operation such as a merge is still open.

**Go deeper.** In the short form `git status -sb`, the left letter is the index and the right letter is the folder: `M ` is prepared, ` M` is only changed, `??` is unknown, `UU` is a conflict. Lesson: [Three places](/programming/git/02-three-places/).

**They may ask next.** "Does `up to date with origin/main` mean that the server has nothing new?" No. It compares with the last `git fetch`.

</details>

<details>
<summary><strong>Basic</strong> · What makes a good commit?</summary>

**Short answer.** One purpose, complete, and with a message that says why. After each commit, the project should work.

**Go deeper.** The first line says what is better, in at most about 72 characters. After an empty line follows the reason, and references such as a ticket. Small commits make review, `bisect` and `revert` easy. Lesson: [Good commits](/programming/git/06-good-commits/).

**They may ask next.** "You have changed two things in one file. How do you make two commits?" `git add -p`, and choose the pieces.

</details>

<details>
<summary><strong>Basic</strong> · How does <code>.gitignore</code> work, and what does it not do?</summary>

**Short answer.** It lists patterns of files that Git should not offer. It has no effect on files that are already tracked.

**Go deeper.** For a tracked file: `git rm --cached FILE`, then commit. `git check-ignore -v FILE` says which rule applies. For files that only you have: `.git/info/exclude`, or a global file. Lesson: [Ignoring files](/programming/git/04-ignoring-files/).

**They may ask next.** "A password file was committed and you add it to `.gitignore`. Is all well?" No. It stays in the history. Change the password first.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you see what changed in one file, line by line and over time?</summary>

**Short answer.** `git log -p -- FILE` for the history with changes, `git blame FILE` for who changed each line last, `git log -S'text'` for when a text came or went.

**Go deeper.** `--follow` goes on over renames. `git blame -w -C` ignores spaces and moved lines. `git log -L :function:FILE` follows one function. Lesson: [Searching history](/programming/git/19-investigation/).

**They may ask next.** "What is the danger with `blame`?" It shows the last change, not the cause. This may be only a formatter. Look at the commit and its reason.

</details>

## Branches and merging

<details>
<summary><strong>Basic</strong> · What is a branch in Git?</summary>

**Short answer.** A movable name for one commit. On the disk, it is a file with a hash, 41 bytes. So creating one costs nothing.

**Go deeper.** A new commit moves the branch on which you stand. `HEAD` says which one that is. Lessons: [Branches](/programming/git/07-branches/), [References](/programming/git/23-refs-and-index/).

**They may ask next.** "What is a detached `HEAD`?" `HEAD` contains a hash and not a branch. New commits then belong to no branch. `git switch -c NAME` keeps them.

</details>

<details>
<summary><strong>Basic</strong> · What is a fast-forward merge?</summary>

**Short answer.** If the target branch has no commits of its own since the branching, Git only moves its name forward. There is no merge commit.

**Go deeper.** `--no-ff` forces a merge commit, so that the branch stays visible. `--ff-only` refuses everything else, which is a safe setting for `git pull`. Lesson: [Merging](/programming/git/08-merging/).

**They may ask next.** "What does Git do if both sides have new commits?" A three-way merge, with a commit that has two parents.

</details>

<details>
<summary><strong>Intermediate</strong> · How does a three-way merge work?</summary>

**Short answer.** Git takes the common ancestor and compares both sides with it. What only one side changed is taken over. What both changed in the same place, in different ways, is a conflict.

**Go deeper.** `git merge-base A B` shows the ancestor. Without it, one could not say who changed something. Git first compares whole files by hash, then lines. Lesson: [Merge engine](/programming/git/25-merge-engine/#what-a-merge-is).

**They may ask next.** "Can a merge without a conflict be wrong?" Yes. One side renames a function, the other one uses the old name in a new file. Only tests on the joined state find that.

</details>

<details>
<summary><strong>Basic</strong> · How do you solve a merge conflict?</summary>

**Short answer.** `git status` shows the files. I look at both intentions, write the right version, remove the markers, test, `git add`, and `git commit`.

**Go deeper.** `git config merge.conflictStyle zdiff3` also shows the ancestor. `git log --merge -p` shows the commits that are to blame. `git merge --abort` goes back to before the merge. Lesson: [Conflicts](/programming/git/09-conflicts/).

**They may ask next.** "What do `ours` and `theirs` mean during a rebase?" They are swapped: `ours` is the branch onto which you rebase, `theirs` are your own commits.

</details>

<details>
<summary><strong>Intermediate</strong> · Merge or rebase?</summary>

**Short answer.** Merge keeps what really happened and changes no commits. Rebase copies my commits onto a new base, for a straight history. I rebase only what nobody else uses yet.

**Go deeper.** Rebase makes new hashes. If others work on the old ones, there will be duplicates and conflicts. A common rule: tidy up the own branch with rebase, then bring it into `main` with a merge or squash. Lesson: [Rebase](/programming/git/11-rebase/).

**They may ask next.** "You have rebased a branch that was already pushed. And now?" `git push --force-with-lease --force-if-includes`, after telling those who use it.

</details>

<details>
<summary><strong>Intermediate</strong> · What does an interactive rebase do?</summary>

**Short answer.** `git rebase -i BASE` lets me change the order of my commits, join them, split them, reword or drop them, before others see them.

**Go deeper.** With `git commit --fixup HASH` and `git rebase -i --autosquash`, corrections move to the right place by themselves. `git rebase --abort` ends it. Lesson: [Editing history](/programming/git/12-rewriting/).

**They may ask next.** "Something went wrong, and you noticed it only after the end." `git reflog`, and `git reset --hard` to the state before the rebase.

</details>

<details>
<summary><strong>Intermediate</strong> · What is the difference between merge commit, squash and rebase in a pull request?</summary>

**Short answer.** Merge commit: all commits stay, plus one with two parents. Squash: one new commit for all. Rebase: all commits, copied, without a merge commit.

**Go deeper.** Squash gives a clean `main` and an easy revert, but loses the single steps, and Git no longer knows that the branch was merged. Rebase loses signatures on GitHub. Lesson: [Pull requests](/programming/git/15-pull-requests/).

**They may ask next.** "Why do you get conflicts if you go on working on a squashed branch?" The common ancestor is still the old one, so Git joins the same changes twice. Start a new branch.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>git cherry-pick</code> do, and when do you use it?</summary>

**Short answer.** It copies the change of one commit onto my branch, as a new commit. Typical: an urgent correction from `main` for an old release.

**Go deeper.** `-x` notes the origin in the message. The new commit has another hash. `git cherry` or `git log --cherry-pick` recognise the same change by its patch ID. Lesson: [Rebase and cherry-pick](/programming/git/11-rebase/).

**They may ask next.** "Why not all the time?" The branches then contain the same changes under different names, and nobody knows what is missing where.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>git stash</code> do? What are its risks?</summary>

**Short answer.** It puts my unfinished changes aside and cleans the folder. `git stash pop` brings them back.

**Go deeper.** New files need `-u`. Stashes are commits, but they are only local, easily forgotten, and `pop` can end in a conflict. For more than an hour, a commit on a branch or a second folder with `git worktree` is better. Lesson: [Stash and worktrees](/programming/git/10-stash-and-worktrees/).

**They may ask next.** "You have deleted a stash by mistake." `git fsck --no-reflogs --unreachable` finds its commit, then `git stash apply HASH`.

</details>

<details>
<summary><strong>Advanced</strong> · What does <code>rerere</code> do?</summary>

**Short answer.** It remembers how I solved a conflict, and applies the same solution when the same conflict comes again.

**Go deeper.** This is useful for long branches that are rebased often. The memory is only in my clone. It still stops, so that I can look. `git rerere forget FILE` deletes a wrong one. Lesson: [Merge engine](/programming/git/25-merge-engine/#solve-it-once-rerere).

**They may ask next.** "What is the better cure for repeated conflicts?" Shorter branches.

</details>

## Undoing and rescue

<details>
<summary><strong>Basic</strong> · What is the difference between <code>git reset</code>, <code>git revert</code> and <code>git restore</code>?</summary>

**Short answer.** `restore` brings files back. `reset` moves my branch to another commit. `revert` makes a new commit that takes back an old one.

**Go deeper.** For a commit that others already have, only `revert` is right, because it changes no history. `reset --soft` keeps everything prepared, the default sets the index back to the target commit and leaves the files alone, `--hard` also overwrites the files. Lesson: [Undo](/programming/git/05-undo/).

**They may ask next.** "Which of the three can destroy work for ever?" `restore FILE` and `reset --hard`, for changes that were never committed.

</details>

<details>
<summary><strong>Basic</strong> · You have made a typing mistake in the last message. How do you correct it?</summary>

**Short answer.** `git commit --amend`, if it has not been pushed yet.

**Go deeper.** It makes a new commit with a new hash. The old one stays in the reflog. After a push, it would need a force push, so for a small mistake, leave it on a shared branch. Lesson: [Undo](/programming/git/05-undo/).

**They may ask next.** "And in a commit three steps back?" `git rebase -i HEAD~3`, and `reword`.

</details>

<details>
<summary><strong>Intermediate</strong> · You ran <code>git reset --hard</code> and lost three commits. What now?</summary>

**Short answer.** Nothing is lost yet. `git reflog` shows where the branch was, and `git reset --hard HEAD@{1}` or `git branch rescue HASH` brings it back.

**Go deeper.** Commits without a name stay for at least 30 days in the diary, and are only then deleted by `gc`. What was only added can be found with `git fsck --lost-found`. What was never added is gone for Git. Lesson: [Recovery](/programming/git/18-recovery/).

**They may ask next.** "The reflog is only on your computer. The branch was lost on the server." Somebody's clone still has it. Push it from there. GitHub also has *Restore branch* and an activity page.

</details>

<details>
<summary><strong>Intermediate</strong> · A wrong commit is on <code>main</code>, and others have already pulled. What do you do?</summary>

**Short answer.** `git revert HASH`, push, and then look for the cause in peace.

**Go deeper.** For a merge commit: `git revert -m 1 HASH`. If the branch is to be merged again later, first revert the revert, because Git thinks that its commits are already there. Lesson: [Undo](/programming/git/05-undo/).

**They may ask next.** "Why not `reset` and a force push?" All others would have diverged clones, and the next push of one of them would bring the fault back.

</details>

<details>
<summary><strong>Intermediate</strong> · You have committed to <code>main</code> instead of a branch. It is not pushed yet.</summary>

**Short answer.** `git branch my-work`, then `git reset --hard origin/main`, then `git switch my-work`.

**Go deeper.** The new branch keeps the commits, `main` goes back to the server's state. It is only about names, nothing is copied. Uncommitted changes must be put away first, because of `--hard`. Lesson: [Troubleshooting](/programming/git/20-troubleshooting/).

**They may ask next.** "And if it is already pushed?" If `main` is protected, this cannot happen. Otherwise a revert, and then protect it.

</details>

<details>
<summary><strong>Advanced</strong> · How do you repair a repository with <code>object file is empty</code> or <code>loose object is corrupt</code>?</summary>

**Short answer.** First a copy of the whole folder. Then `git fsck --full`, and get the damaged objects from another clone.

**Go deeper.** If the server has everything: a new clone, and bring over only your unpushed commits and files. The cause is often a full disk or a power cut. Look at the disk, too. Lesson: [Troubleshooting](/programming/git/20-troubleshooting/).

**They may ask next.** "Why can Git notice a damaged object at all?" The name is the hash of the content, so it can calculate it anew.

</details>

## Working with others

<details>
<summary><strong>Basic</strong> · What is the difference between <code>git fetch</code> and <code>git pull</code>?</summary>

**Short answer.** `fetch` brings the new commits and updates `origin/main`, without touching my work. `pull` is `fetch`, and then a merge or rebase.

**Go deeper.** After a `fetch`, I can look with `git log ..origin/main`. If the histories have diverged, `git pull` needs a decision: `--rebase`, `--no-rebase` or `--ff-only`. Lesson: [Remotes](/programming/git/13-remotes/).

**They may ask next.** "What is `origin/main`?" My note of where `main` was on the server at the last contact.

</details>

<details>
<summary><strong>Basic</strong> · Your push is refused with <code>non-fast-forward</code>. What happened, and what do you do?</summary>

**Short answer.** The branch on the server has commits that are not in my branch. (`fetch first` means that I have not even fetched them.) I fetch, join them with mine by rebase or merge, test, and push again.

**Go deeper.** Never with `--force`: this would throw away the work of the others. Lesson: [Remotes](/programming/git/13-remotes/).

**They may ask next.** "When is a force push right?" On my own branch after a rebase, with `--force-with-lease`.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>--force-with-lease</code> protect from, and when does it fail?</summary>

**Short answer.** It only pushes if the server is still at the state that I know from my last fetch. If somebody has pushed since, it refuses.

**Go deeper.** It fails if a program fetches in the background: then my note is new, although I never looked at it. `--force-if-includes` additionally checks that I had this state in my branch. Lesson: [Rebase](/programming/git/11-rebase/).

**They may ask next.** "How do you prevent force pushes to `main` completely?" With a ruleset on the platform, or a hook on the own server.

</details>

<details>
<summary><strong>Basic</strong> · What is a fork, and how do you keep it up to date?</summary>

**Short answer.** A copy of the repository under my account on the platform, for projects in which I may not write. I fetch from `upstream` and push to `origin`.

**Go deeper.** `git remote add upstream ADDRESS`, `git fetch upstream`, `git rebase upstream/main`, and a pull request from my fork. Lesson: [Remotes](/programming/git/13-remotes/).

**They may ask next.** "Who may see a deleted fork's commits?" On GitHub, commits of a network of forks can stay reachable by their hash. So a secret pushed to a fork counts as public.

</details>

<details>
<summary><strong>Intermediate</strong> · What do you look at in a code review?</summary>

**Short answer.** First the goal and whether the solution fits it. Then errors, missing tests, safety, and readability. Format is the work of a tool.

**Go deeper.** Small pull requests get better reviews. I say which remarks must be done and which are only ideas, and I ask instead of ordering. Lesson: [Pull requests](/programming/git/15-pull-requests/).

**They may ask next.** "The author disagrees. What then?" We talk for five minutes, write down the result, and if it is a question of taste, the author decides.

</details>

<details>
<summary><strong>Intermediate</strong> · SSH or HTTPS for access to a repository?</summary>

**Short answer.** SSH with a key per person and device, or HTTPS with a token through a credential manager. For machines a deploy key or, better, a short-lived token.

**Go deeper.** Passwords do not work for Git on GitHub. A deploy key is valid for one repository, a personal token for a person. In builds, use the token of the job with few rights. Lesson: [Authentication](/programming/git/14-authentication/).

**They may ask next.** "`Permission denied (publickey)`: how do you search?" `ssh -T git@github.com` and `ssh -vT`: which key is offered, is it in the agent, is it stored in the right account?

</details>

<details>
<summary><strong>Intermediate</strong> · How do you manage two identities, private and for work?</summary>

**Short answer.** With `includeIf` in `~/.gitconfig`: for everything under `~/work/`, another file with name, address and key is read.

**Go deeper.** `git config --show-origin user.email` shows what applies. `user.useConfigOnly true` prevents Git from guessing an address. Lesson: [Configuration](/programming/git/26-configuration/#the-right-identity-for-each-folder).

**They may ask next.** "The slash at the end of `~/work/`: what is it for?" With it, the condition holds for every repository below this folder. Without it, nothing matches, because Git compares the pattern with the path of the `.git` folder. The other identity is then silently not used.

</details>

## Workflows and releases

<details>
<summary><strong>Basic</strong> · Which branching models do you know?</summary>

**Short answer.** Trunk-based with very short branches, GitHub Flow with pull requests into `main`, and Git Flow with `develop`, release and hotfix branches.

**Go deeper.** The more often you deliver, the simpler the model should be. Git Flow fits products with several versions maintained at the same time. For web services, even its inventor recommends a simpler one. Lesson: [Workflows](/programming/git/16-workflows/).

**They may ask next.** "Which one would you introduce here?" Ask back: how often do you deliver, how many versions are in use, how good are the tests?

</details>

<details>
<summary><strong>Intermediate</strong> · How can people work on <code>main</code> with half-finished features?</summary>

**Short answer.** With small steps that do not disturb anything, and with switches (*feature flags*), which turn a feature on only later.

**Go deeper.** Delivering and turning on are then two things. Old switches must be removed again, otherwise nobody knows any more which combinations exist. Lesson: [Workflows](/programming/git/16-workflows/).

**They may ask next.** "What is a branch by abstraction?" One puts a layer in between, builds the new part behind it, and switches over at the end.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between a lightweight and an annotated tag?</summary>

**Short answer.** A lightweight tag is only a name for a commit. An annotated one is an own object with author, date and message, and can be signed.

**Go deeper.** Use `git tag -a` for releases. `git describe` prefers them. Tags are not pushed by themselves: `git push origin v1.2.0`. Lesson: [Tags](/programming/git/17-tags-and-releases/).

**They may ask next.** "May one move a tag?" Not after it was published. Others keep the old one, and nobody knows any more what 1.2.0 is. Make 1.2.1.

</details>

<details>
<summary><strong>Basic</strong> · What do the three numbers of a version mean?</summary>

**Short answer.** Major for changes that break something for users, minor for new features, patch for corrections.

**Go deeper.** This is called *semantic versioning*. It is a promise to the users about what they can expect. From messages in a fixed form (`feat:`, `fix:`), tools can calculate the number. Lesson: [Tags and releases](/programming/git/17-tags-and-releases/).

**They may ask next.** "How does the program learn its own version?" From `git describe --tags --always` during the build.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you correct a bug in an old release that is still in use?</summary>

**Short answer.** Correct it on `main` first, then `git cherry-pick -x` onto the branch of the old release, test there, and set a new tag.

**Go deeper.** `main` first, so that the correction cannot be forgotten in the next version. If the fault exists only in the old one, correct it there. Lesson: [Workflows](/programming/git/16-workflows/).

**They may ask next.** "Under pressure, somebody corrects only the release branch." Then make the pull request for `main` in the same hour. A checklist for hotfixes helps.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a merge queue good for?</summary>

**Short answer.** It tests each pull request together with those before it, and merges only what is good in this combination.

**Go deeper.** So two pull requests that are each fine, but not together, cannot break `main`. And nobody has to update their branch by hand all the time. Lesson: [Pull requests](/programming/git/15-pull-requests/).

**They may ask next.** "From when on is it worth it?" When `main` breaks now and then although all checks were green, or when people wait for each other.

</details>

## How Git works inside

<details>
<summary><strong>Intermediate</strong> · Which kinds of objects does Git have?</summary>

**Short answer.** Blob for the content of a file, tree for a folder, commit for a state with parents, and the annotated tag.

**Go deeper.** The name of each is the hash of its content. The tree holds the file names and modes, the blob does not know its own name. `git cat-file -p` shows them. Lesson: [Objects](/programming/git/22-objects/).

**They may ask next.** "How often is a file stored that is the same in 100 commits?" Once.

</details>

<details>
<summary><strong>Intermediate</strong> · What happens inside at <code>git add</code> and <code>git commit</code>?</summary>

**Short answer.** `add` writes a blob and enters its hash into the index. `commit` makes trees from the index, writes a commit with the parent, and moves the branch.

**Go deeper.** The same by hand: `hash-object -w`, `update-index`, `write-tree`, `commit-tree`, `update-ref`. Lesson: [A commit by hand](/programming/git/22-objects/#a-commit-by-hand).

**They may ask next.** "Why is `commit` so fast, even with many files?" The contents were already stored at `add`, and unchanged folders keep their tree.

</details>

<details>
<summary><strong>Intermediate</strong> · Does Git store differences or snapshots?</summary>

**Short answer.** Snapshots. Each commit points to a complete tree. Differences are calculated when you look.

**Go deeper.** To save space, packs store similar objects as deltas. This is only a detail of storage and has nothing to do with the order of the commits. Lesson: [Packs](/programming/git/24-packs-and-transfer/).

**They may ask next.** "Then why is a repository not huge?" The same content is stored once, the rest is compressed and packed.

</details>

<details>
<summary><strong>Advanced</strong> · Why do all later commits change if you change an old one?</summary>

**Short answer.** Each commit contains the hash of its parent. If this changes, the text of the child changes, so also its hash, and so on to the end.

**Go deeper.** This makes the history tamper-evident: one hash vouches for everything before it. It is also the reason why rewriting is so expensive for a team. Lesson: [Objects](/programming/git/22-objects/#why-one-change-moves-everything).

**They may ask next.** "Is that a proof of who made it?" No, only of the content. For the person, you need a signature.

</details>

<details>
<summary><strong>Advanced</strong> · What does <code>git gc</code> do, and when does Git delete something for good?</summary>

**Short answer.** It packs loose objects and deletes those to which no name and no diary leads, if they are older than two weeks.

**Go deeper.** Diary entries stay 90 days, for unreachable commits 30 days. Git starts it by itself. `git gc --prune=now` drops the two weeks: it deletes at once what no diary leads to, such as a dropped stash or a file that was added once and is no longer in the index. Commits that are still in the reflog stay. Lesson: [Packs](/programming/git/24-packs-and-transfer/#cleaning-up-git-gc-and-git-maintenance).

**They may ask next.** "A 500 MB file was deleted in the next commit. Will `gc` remove it?" No. The old commit still needs it.

</details>

<details>
<summary><strong>Advanced</strong> · How does Git know that a file was renamed?</summary>

**Short answer.** It does not know it, it guesses. If a file disappears and a similar one appears, from 50 percent on, Git calls it a rename.

**Go deeper.** So rename in a separate commit, without changing the content. `-M30%` lowers the limit, for a merge it is `-X find-renames=30%`. Lesson: [Renames](/programming/git/25-merge-engine/#renames-a-guess-with-a-number).

**They may ask next.** "What happens in a merge if the guess fails?" A `modify/delete` conflict, although nobody deleted anything.

</details>

<details>
<summary><strong>Advanced</strong> · What happens on the wire during a <code>git fetch</code>?</summary>

**Short answer.** The server lists its branches and tags. The client says what it wants and what it has. The server sends one pack with exactly the difference.

**Go deeper.** Files are not compared. The common commits are enough. The client calculates all hashes anew, so it checks everything. `GIT_TRACE_PACKET=1` shows the conversation. Lesson: [Transfer](/programming/git/24-packs-and-transfer/#what-happens-in-a-fetch).

**They may ask next.** "Why can a shallow clone be expensive for the server?" It must calculate a special border each time, instead of sending prepared packs.

</details>

<details>
<summary><strong>Advanced</strong> · Is SHA-1 a problem for Git?</summary>

**Short answer.** Two different files with the same SHA-1 can be made with a very large effort. Git recognises the known attack and refuses it. SHA-256 repositories exist, too.

**Go deeper.** New repositories are planned to use SHA-256 from Git 3.0 on. The two kinds cannot be mixed, and server and tools must support it. Lesson: [Objects](/programming/git/22-objects/#sha-1-sha-256-and-safety).

**They may ask next.** "Would you change today?" Only for a new repository in which all tools can do it.

</details>

## Safety and secrets

<details>
<summary><strong>Basic</strong> · A colleague has pushed a password to a public repository. What are the steps?</summary>

**Short answer.** First change the password. Then look whether it was used. Only then think about cleaning the history.

**Go deeper.** Robots find such keys within minutes, so deleting is no protection. Cleaning with `git filter-repo` needs a force push and new clones for all. The platform may keep copies in pull requests. Lesson: [Secrets](/programming/git/21-secrets/).

**They may ask next.** "How do you prevent it?" A scanner before the commit, push protection on the server, and no secrets in files at all: short-lived tokens or a vault.

</details>

<details>
<summary><strong>Intermediate</strong> · Can you trust the author of a commit?</summary>

**Short answer.** No. Name and address are only a text that anybody can set. The server knows only who has pushed.

**Go deeper.** A signature proves with which key it was made. A list or the platform says whose key that is. And you must compare the signer with the author. Lesson: [Signing](/programming/git/28-signing/).

**They may ask next.** "Does Verified mean that the code is good?" No. It says who, not what.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you sign commits, and with which method?</summary>

**Short answer.** With the SSH key: `gpg.format ssh`, `user.signingKey`, `commit.gpgSign true`. For checking, a file with allowed signers, or the platform.

**Go deeper.** GPG has expiry and withdrawal built in and is usual in distributions. Sigstore uses short certificates for the login and fits builds. Lesson: [Signing](/programming/git/28-signing/#set-up-with-ssh).

**They may ask next.** "What happens to signatures in a rebase?" The old ones get lost, because new commits are made. If `commit.gpgSign` is on, the new ones are signed again, by the person who does the rebase.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you protect <code>main</code>?</summary>

**Short answer.** No direct pushes, a pull request with at least one review, required checks, no force push, no deleting, also for admins.

**Go deeper.** On GitHub with a ruleset, on an own server with hooks. For sensitive folders, `CODEOWNERS`. Think of the emergency: who may do what, and how is it written down? Lesson: [Pull requests](/programming/git/15-pull-requests/).

**They may ask next.** "Are local hooks not enough?" No. Everybody can skip them with `--no-verify`.

</details>

<details>
<summary><strong>Advanced</strong> · Why should you write a GitHub action with its full hash?</summary>

**Short answer.** A tag can be moved by its owner or an attacker. Then the next build runs other code with my secrets. A hash always means the same content.

**Go deeper.** This happened in 2025 with `tj-actions/changed-files`: the tags were moved to a commit that printed secrets into the log. Write the version as a comment beside it, and let a bot propose updates. Lesson: [Signing, supply chain](/programming/git/28-signing/#the-rest-of-the-supply-chain).

**They may ask next.** "What else limits the damage?" Few rights for the token of the job, no secrets in builds of strange pull requests, short-lived access.

</details>

## Automation and large repositories

<details>
<summary><strong>Intermediate</strong> · What are hooks, and which ones have you used?</summary>

**Short answer.** Programs that Git starts at certain moments. For example `pre-commit` for format and secrets, `commit-msg` for the ticket number, `pre-receive` on the server for rules that nobody can skip.

**Go deeper.** A hook says no with an exit code other than 0. It should check the index and not the folder. Lesson: [Hooks](/programming/git/27-hooks/).

**They may ask next.** "How does the whole team get them?" A committed folder and `core.hooksPath`, set by the setup command, or a tool such as `pre-commit`. They are never cloned by themselves, for safety.

</details>

<details>
<summary><strong>Intermediate</strong> · The team has Windows and Linux computers, and whole files appear as changed. What do you do?</summary>

**Short answer.** These are line endings. A `.gitattributes` with `* text=auto`, scripts with `eol=lf`, and once `git add --renormalize .` in its own commit.

**Go deeper.** `git ls-files --eol` shows the state. The rule in the repository applies to all, `core.autocrlf` would have to be set by each person. Lesson: [Line endings](/programming/git/26-configuration/#line-endings-properly).

**They may ask next.** "A script says `bad interpreter`. What does it have to do with this?" With CRLF, the system looks for `/bin/sh` with an invisible sign at the end of the name.

</details>

<details>
<summary><strong>Intermediate</strong> · A clone takes 20 minutes. What do you check, and what helps?</summary>

**Short answer.** First measure: a long history, large files, or very many files. Then a partial clone, LFS for the future, or sparse checkout.

**Go deeper.** `git count-objects -vH` shows the size of the archive, and `rev-list --objects` with `cat-file --batch-check` the largest contents. Lessons: [Packs](/programming/git/24-packs-and-transfer/#find-what-is-large), [Large repositories](/programming/git/30-large-repositories/).

**They may ask next.** "Why not simply `--depth 1` everywhere?" `git describe`, `merge-base`, `blame` and comparisons with `main` then give wrong or no answers.

</details>

<details>
<summary><strong>Intermediate</strong> · How does Git LFS work?</summary>

**Short answer.** A filter replaces large files with a small pointer with hash and size. The file itself lies in a separate store and is fetched when it is needed.

**Go deeper.** The rule stands in `.gitattributes`. Everybody needs the program, and the server must support it. Old versions in the history are not affected. Lesson: [Large repositories](/programming/git/30-large-repositories/#git-lfs-in-one-picture).

**They may ask next.** "The website shows a broken picture with 130 bytes." It is the pointer. Install LFS in the build and run `git lfs pull`.

</details>

<details>
<summary><strong>Intermediate</strong> · What is the difference between a shallow clone, a partial clone and a sparse checkout?</summary>

**Short answer.** Shallow has fewer commits, partial has fewer old file contents, sparse has fewer files in the folder.

**Go deeper.** `--depth 1` for builds that throw everything away, `--filter=blob:none` for daily work with large projects, `sparse-checkout set` for parts of a monorepo. The last two go well together. Lesson: [Large repositories](/programming/git/30-large-repositories/).

**They may ask next.** "Which one needs a network later?" The partial clone, when it needs an old content.

</details>

<details>
<summary><strong>Intermediate</strong> · What are submodules, and what problems do they cause?</summary>

**Short answer.** A pointer to exactly one commit of another repository. After a clone they are empty, after a pull they are old, and if somebody forgets to push them, all others get an error.

**Go deeper.** `git clone --recurse-submodules`, `submodule.recurse true` and `push.recurseSubmodules check` prevent the most common ones. Lesson: [Submodules](/programming/git/29-submodules/#the-five-traps).

**They may ask next.** "What would you use instead?" Usually a package with version numbers, for small things a subtree, for things that always change together one repository.

</details>

<details>
<summary><strong>Advanced</strong> · One repository for everything, or one per service?</summary>

**Short answer.** What changes together belongs together. A monorepo makes common changes easy, but needs a build that recognises what is affected. Many repositories separate rights and life cycles, but make common changes slow.

**Go deeper.** With a monorepo: `CODEOWNERS`, path filters, sparse checkout, merge queue. With many: versions, packages, templates and bots for updates. Lesson: [Large repositories](/programming/git/30-large-repositories/#one-repository-or-many).

**They may ask next.** "How does a build find out what has changed?" `git diff --name-only origin/main...HEAD`, plus the knowledge of who uses which library.

</details>

## Git in operations

<details>
<summary><strong>Intermediate</strong> · What is GitOps?</summary>

**Short answer.** The wanted state of the systems is in Git, and an agent compares it with reality all the time and corrects differences.

**Go deeper.** Four principles: declarative, versioned, pulled automatically, continuously reconciled. Going back is a `git revert`. Examples are Argo CD and Flux. Lesson: [Git for infrastructure](/programming/git/32-infrastructure/).

**They may ask next.** "What does a revert not bring back?" Data. Changes to a database must fit the old and the new version.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you describe several environments in Git?</summary>

**Short answer.** As folders on one branch, not as branches. Then the difference is a simple `diff`, and nothing comes along by mistake in a merge.

**Go deeper.** The common part is in one place, the environments contain only what is different. `CODEOWNERS` protects production. Lesson: [Why not a branch per environment?](/programming/git/32-infrastructure/#why-not-a-branch-per-environment)

**They may ask next.** "How does a version get from test to production?" With a pull request that changes one line: the exact version.

</details>

<details>
<summary><strong>Intermediate</strong> · Somebody has changed production by hand. What do you do?</summary>

**Short answer.** Compare Git with reality, decide whether the change was right, bring it into Git or take it back, and find out why it was necessary.

**Go deeper.** This is called drift. An agent finds it at once, Terraform at the next plan. In an emergency, a change by hand is allowed, if the agent is stopped, and Git is updated afterwards. Lesson: [Drift](/programming/git/32-infrastructure/#drift).

**They may ask next.** "How do you make it rarer?" The way through Git must be fast, and direct access an exception that is logged.

</details>

<details>
<summary><strong>Intermediate</strong> · Which files of a Terraform project belong into Git, which not?</summary>

**Short answer.** The `.tf` files and `.terraform.lock.hcl` belong in it. `terraform.tfstate`, `.terraform/`, and plans do not.

**Go deeper.** The state contains secrets in plain text and needs a lock against two runs at the same time. So it lies in a remote store. Lesson: [What does not belong in it](/programming/git/32-infrastructure/#what-does-not-belong-in-it).

**They may ask next.** "The state was committed. And now?" Change all the secrets in it, put the state into a remote store, and take it out of Git.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you back up repositories? Is a clone not enough?</summary>

**Short answer.** A clone lacks pull requests, rights, settings and perhaps branches. I make regular bundles or mirrors, keep several states in another place, and test restoring.

**Go deeper.** `git bundle create FILE --all`, then `verify`, then really clone from it. A mirror with `--prune` also takes over deletions. LFS files need `git lfs fetch --all`. Lesson: [Backups](/programming/git/31-server/#backups-that-can-be-restored).

**They may ask next.** "How would you notice that the backup has not run for weeks?" With an alarm on the age of the newest good file, not on error messages.

</details>

<details>
<summary><strong>Advanced</strong> · How do you move 60 repositories to another platform?</summary>

**Short answer.** List of repositories, people and machines, a rehearsal, lock the old one, mirror, compare the hashes, change the addresses, keep the old one readable, and plan the way back.

**Go deeper.** `git clone --mirror` and `git push --mirror` into an empty target. Machines are what people forget: builds, deploy keys, webhooks, submodules, LFS. `insteadOf` helps for the transition. Lesson: [Move to a new server](/programming/git/31-server/#move-to-a-new-server).

**They may ask next.** "How do you prove that nothing was lost?" The same branches and tags with the same hashes mean the same content.

</details>

<details>
<summary><strong>Advanced</strong> · A pipeline writes a new version into a repository, and two of them run at the same time. What happens?</summary>

**Short answer.** The second push is refused. The script must fetch, apply its change to the new state, and try again, a limited number of times.

**Go deeper.** In addition: concurrency groups for deliveries, `[skip ci]` against a loop, and an own identity for the robot. Lesson: [Git inside a pipeline](/programming/git/32-infrastructure/#git-inside-a-pipeline).

**They may ask next.** "Why not a force push?" It would delete the change of the other pipeline.

</details>

## Scenarios: what do you do?

<details>
<summary><strong>Intermediate</strong> · "The build works for me, but not on the server." Both have the same commit. How do you go on?</summary>

**Short answer.** I compare what is different: uncommitted or ignored files, line endings, submodules, LFS pointers, a shallow clone, versions of tools.

**Go deeper.** The quickest test is a fresh clone in an empty folder on my computer. If it breaks there, too, something is missing in Git. `git status --ignored` often shows it. Lesson: [Troubleshooting](/programming/git/20-troubleshooting/).

**They may ask next.** "How do you prevent this class of faults?" Build in a container that starts from a fresh clone.

</details>

<details>
<summary><strong>Intermediate</strong> · Since some day last week, the program is slower. How do you find the commit?</summary>

**Short answer.** `git bisect` with a good and a bad state. It halves the number each time. With a script that measures and ends with 0 or 1, it runs by itself.

**Go deeper.** For 1,000 commits, this takes about ten steps. 125 means "cannot be tested, skip". Small commits that all build are the condition. Lesson: [Searching history](/programming/git/19-investigation/).

**They may ask next.** "What if the measurement varies?" Measure several times and set a clear limit, otherwise bisect ends at a wrong commit.

</details>

<details>
<summary><strong>Intermediate</strong> · After a merge, a correction from last week is missing. How do you find out what happened?</summary>

**Short answer.** I look for the commit with `git log --all -S'text'`, check whether it is part of `main`, and look at the merges since then.

**Go deeper.** Usually somebody solved a conflict with the wrong side. `git show --remerge-diff MERGE` shows what the person did differently from Git. Lessons: [Searching history](/programming/git/19-investigation/), [Merge engine](/programming/git/25-merge-engine/).

**They may ask next.** "And if the merge changed nothing at all?" Then probably `-s ours` was used: noted as merged, content ignored.

</details>

<details>
<summary><strong>Advanced</strong> · A force push has overwritten <code>main</code> with an old state. 20 people are working. What are your first steps?</summary>

**Short answer.** Tell everybody not to pull and not to push. Find the last good hash, set `main` back to it, check, give the all-clear, then protect `main`.

**Go deeper.** The hash is in the reflog of anybody who fetched, in the output of the push (`abc123...def456`), in the build log, and in the activity page of GitHub. Pull requests merged in the meantime must be put back on top. Lesson: [Recovery](/programming/git/18-recovery/).

**They may ask next.** "What do you do with the person who did it?" Thank them for telling it at once. The fault was that it was possible.

</details>

<details>
<summary><strong>Intermediate</strong> · A <code>git push</code> with SSH hangs or is refused, but only in the office. What do you check?</summary>

**Short answer.** Whether the network blocks port 22. A test with `ssh -T -p 443 git@ssh.github.com` shows it.

**Go deeper.** Then an entry in `~/.ssh/config` with `HostName ssh.github.com` and `Port 443`, or HTTPS through the proxy. Lessons: [Authentication](/programming/git/14-authentication/), [Troubleshooting](/programming/git/20-troubleshooting/).

**They may ask next.** "How do you see what Git really does?" `GIT_SSH_COMMAND='ssh -v'`, and for HTTPS `GIT_CURL_VERBOSE=1` or `GIT_TRACE=1`. Do not paste the output anywhere without looking for tokens.

</details>

<details>
<summary><strong>Intermediate</strong> · A pull request has 80 files and 3,000 lines. You are to review it today.</summary>

**Short answer.** I say honestly that I cannot check this well, and propose to split it. If this is impossible, I go through it with the author, commit by commit.

**Go deeper.** Ways to split: first the renames, then the changes without a change of behaviour, then the feature. `git diff --color-moved` and `-w` make moved code easier to read. Lesson: [Pull requests](/programming/git/15-pull-requests/).

**They may ask next.** "The deadline is today." Then the risk must be said and carried by somebody, with a plan for going back, for example a switch.

</details>

<details>
<summary><strong>Advanced</strong> · You take over a repository with 9 GB, 400 old branches and passwords in the history. What is your order?</summary>

**Short answer.** First the passwords: change them. Then a backup. Then protect `main`. Then the size, with an appointment. Branches at last, automatically.

**Go deeper.** Partial clones help at once and cost nothing. The rewriting for size and secrets is done **once**, together. `git for-each-ref --merged` finds branches that can go. Lessons: [Secrets](/programming/git/21-secrets/), [Large repositories](/programming/git/30-large-repositories/).

**They may ask next.** "How do you convince the team of the appointment?" With numbers: minutes per clone, clones per day.

</details>

## How you work

<details>
<summary><strong>Basic</strong> · How do you name branches and commits?</summary>

**Short answer.** Branches short with a ticket or topic, such as `BC-17-tea-price`. Commits in the imperative, with the reason in the body.

**Go deeper.** More important than the exact form is that all do it the same way, and that a tool checks it. Lessons: [Branches](/programming/git/07-branches/), [Good commits](/programming/git/06-good-commits/).

**They may ask next.** "What do you think of Conventional Commits?" Useful if something uses them, for example release notes and version numbers. Otherwise only effort.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you explain Git to a new colleague who is afraid of it?</summary>

**Short answer.** I show first that hardly anything can get lost: commit, "destroy", bring back with the reflog. After that, the fear is gone, and the rest is practice.

**Go deeper.** Then the picture of three places, then a branch and a pull request with a real, small task. `git status` as a habit after each step. Lessons: [Three places](/programming/git/02-three-places/), [Recovery](/programming/git/18-recovery/).

**They may ask next.** "Which commands do you leave out at first?" Rebase, stash, and everything with `--force` and `--hard`.

</details>

<details>
<summary><strong>Intermediate</strong> · Tell me about a mistake that you made with Git.</summary>

**Short answer.** A good answer has four parts: what happened, how I noticed it, how I repaired it, and what has made it impossible since then.

**Go deeper.** Prepare a real example, without names of customers. It can be small: a wrong file committed, a branch deleted, a force push. The last part counts the most. Lesson: [Recovery](/programming/git/18-recovery/).

**They may ask next.** "Would it happen to you again?" An honest answer: perhaps, but now the server refuses it.

</details>

```next
You can answer the questions of an interview about Git, first shortly, then in depth.
Saying it is one half. In the other half, somebody pushes a laptop over the table: "Here is a broken repository. You have 20 minutes."
/programming/git/96-interview-tasks/ | Interview tasks
```
