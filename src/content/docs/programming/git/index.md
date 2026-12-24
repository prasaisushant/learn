---
title: Git
description: The complete Git course, from the first saved version to branches, teamwork, rescue, internals and production use.
sidebar:
  label: Overview
  order: 0
---

Git remembers every version of your files, and who changed what, when and why. Nearly
every script, program and server configuration in the world is kept in it.

Many people know six Git commands by heart and hope that nothing unusual happens. When
it does, they delete the folder and download it again. This course goes the other way.
You learn what Git really stores, which is surprisingly little. After that, the commands
explain themselves, and "I have lost my work" becomes a small task with a known solution.

You need the first steps in the [shell](/linux/01-shell/) and a Linux machine. You do not
need to be a programmer: the examples are the menu, the prices and the opening hours of
a café.

```mermaid
flowchart LR
  a[First steps] --> b[Branches] --> c[Working with others] --> d[Rescue] --> e[Inside Git] --> f[Production]
```

```cards
clock | Alone, first | Stage 1 needs no server and no account. You save, look back and undo on your own computer
hub | Then together | Stages 2 and 3 add branches, colleagues, reviews and releases
tool | Then the hard part | Stages 4 to 6 cover rescue, internals, hooks, signatures, large repositories and your own server
```

Every example was run with Git 2.53 on Ubuntu 26.04. Each lesson has a lab with a
script that checks your result, a broken repository to repair, and a quiz.

## Course contents

### Stage 1: First steps

You work alone, on one computer. You save versions, look back, and undo mistakes.

| Lesson | What you learn |
| --- | --- |
| [What is Git?](/programming/git/01-what-is-git/) | Versions, snapshots, repositories, and your first commit |
| [Working directory, index and commits](/programming/git/02-three-places/) | `status`, `add`, `commit` and `diff`, and why there is a step in between |
| [Reading the history](/programming/git/03-history/) | `log`, `show`, `diff` between versions, names for commits, searching |
| [Ignoring, moving and deleting files](/programming/git/04-ignoring-files/) | `.gitignore`, files that are already tracked, `git rm`, `git mv`, `git clean` |
| [Undoing changes](/programming/git/05-undo/) | `restore`, `commit --amend`, `reset`, `revert`, and which one is safe |
| [Good commits](/programming/git/06-good-commits/) | One purpose per commit, `git add -p`, messages that help later |

### Stage 2: Branches

Several versions of the truth at the same time, and how they become one again.

| Lesson | What you learn |
| --- | --- |
| [Branches](/programming/git/07-branches/) | What a branch really is, `HEAD`, `git switch`, detached `HEAD` |
| [Merging](/programming/git/08-merging/) | Fast-forward, merge commits, the common ancestor |
| [Conflicts](/programming/git/09-conflicts/) | Why they happen, how to read and solve them, how to have fewer |
| [Stash and worktrees](/programming/git/10-stash-and-worktrees/) | Change the task in the middle of the work |
| [Rebase](/programming/git/11-rebase/) | Moving commits, a straight history, and the golden rule |
| [Rewriting commits](/programming/git/12-rewriting/) | Interactive rebase, fixup, splitting, `cherry-pick` |

### Stage 3: Working with others

One project, many people and many computers.

| Lesson | What you learn |
| --- | --- |
| [Remote repositories](/programming/git/13-remotes/) | `clone`, `fetch`, `pull`, `push`, remote-tracking branches |
| [SSH keys, tokens and access](/programming/git/14-authentication/) | Proving who you are, several accounts, deploy keys |
| [Pull requests and reviews](/programming/git/15-pull-requests/) | Forks, reviews, protected branches, the three merge buttons |
| [Team workflows](/programming/git/16-workflows/) | Trunk-based development, GitHub flow, Gitflow, release branches |
| [Tags and releases](/programming/git/17-tags-and-releases/) | Annotated tags, version numbers, `git describe`, release notes |

### Stage 4: Rescue and investigation

Something is lost, broken or secret, and somebody must find it.

| Lesson | What you learn |
| --- | --- |
| [Recovering lost work](/programming/git/18-recovery/) | The reflog, dangling commits, damaged repositories |
| [Finding the cause](/programming/git/19-investigation/) | `blame`, `bisect`, searching through all versions |
| [Troubleshooting Git](/programming/git/20-troubleshooting/) | Rejected pushes, half-finished operations, wrong branches, slow commands |
| [Secrets in the history](/programming/git/21-secrets/) | What to do in which order, `git filter-repo`, scanning |

### Stage 5: How Git works inside

Four kinds of objects and a few text files. After this, no command is magic.

| Lesson | What you learn |
| --- | --- |
| [Blobs, trees and commits](/programming/git/22-objects/) | Content addressing, hashes, a commit built by hand |
| [References and the index](/programming/git/23-refs-and-index/) | What branches, tags, `HEAD` and the index are on the disk |
| [Packs, garbage collection and transfer](/programming/git/24-packs-and-transfer/) | Deltas, `git gc`, what a fetch sends, shallow and partial clones |
| [Diff and merge inside](/programming/git/25-merge-engine/) | Diff algorithms, rename detection, three-way merge, `rerere` |

### Stage 6: Git in production

Many repositories, many people, automation and audits.

| Lesson | What you learn |
| --- | --- |
| [Configuration and attributes](/programming/git/26-configuration/) | Levels, conditional files, aliases, line endings, `.gitattributes` |
| [Hooks](/programming/git/27-hooks/) | Checks before commits and pushes, hooks on the server |
| [Signed commits and supply chain](/programming/git/28-signing/) | SSH and GPG signatures, what they prove and what not |
| [Submodules and subtrees](/programming/git/29-submodules/) | A repository in a repository, and its traps |
| [Large files and large repositories](/programming/git/30-large-repositories/) | Git LFS, sparse checkout, maintenance |
| [Running a Git server](/programming/git/31-server/) | Bare repositories over SSH, permissions, backup, moving |
| [Git for infrastructure](/programming/git/32-infrastructure/) | Repository layout, environments, GitOps, Git in pipelines |

### Interview preparation

Questions and tasks from basic to expert, with full answers.

| Lesson | What you learn |
| --- | --- |
| [Interview questions](/programming/git/95-interview-questions/) | Questions from basic to expert, with short and deep answers |
| [Interview tasks](/programming/git/96-interview-tasks/) | Practical tasks with checks and solutions |
| [Cheat sheet](/programming/git/99-cheat-sheet/) | The commands of the whole course on one page |
