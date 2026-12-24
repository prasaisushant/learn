---
title: Cheat sheet
description: The Git commands of the whole course on one page, sorted by what you want to do, with a decision table for undoing.
sidebar:
  label: Cheat sheet
  order: 99
---

*For Git 2.53. Words in capital letters are placeholders. Each heading links to the lesson.*

```cards
eye | Look first | `git status` and `git log --oneline --graph --all`. Nearly every rescue begins with these two
shield | Safe | `add`, `commit`, `fetch`, `branch`, `switch`, `stash`, `revert` do not destroy work
bolt | Careful | `reset --hard`, `restore FILE`, `clean -f`, `stash drop`, and every `--force`
```

## How do I undo this?

| Situation | Command |
| --- | --- |
| Changed a file, not added | `git restore FILE` (the change is gone) |
| Added too early | `git restore --staged FILE` |
| Typing mistake in the last message | `git commit --amend` |
| File forgotten in the last commit | `git add FILE`, `git commit --amend --no-edit` |
| Take back the last commit, keep the work | `git reset --soft HEAD~1` |
| Take back a commit that others have | `git revert HASH` |
| Take back a merge that others have | `git revert -m 1 HASH` |
| Merge, rebase, cherry-pick in chaos | `git merge --abort`, `git rebase --abort`, `git cherry-pick --abort` |
| `reset --hard` was a mistake | `git reflog`, `git reset --hard HEAD@{1}` |
| Deleted a branch | `git reflog`, `git branch NAME HASH` |
| Added, never committed, lost | `git fsck --lost-found` |
| Get an old version of a file | `git restore --source=HASH FILE` |

All of this in detail: [Undoing changes](/programming/git/05-undo/), [Recovering lost work](/programming/git/18-recovery/).

## [Every day](/programming/git/02-three-places/)

| Task | Command |
| --- | --- |
| What is going on? | `git status`, short `git status -sb` |
| What have I changed? | `git diff`, prepared: `git diff --staged` |
| Prepare | `git add FILE`, piece by piece `git add -p` |
| Save | `git commit -m "MESSAGE"` |
| Stop tracking a file, keep it on the disk | `git rm --cached FILE` |
| Why is this file ignored? | `git check-ignore -v FILE` |
| Remove unknown files | first `git clean -nd`, then `git clean -fd` |

## [History](/programming/git/03-history/) and [searching](/programming/git/19-investigation/)

| Task | Command |
| --- | --- |
| Overview | `git log --oneline --graph --all` |
| One file, over renames | `git log -p --follow -- FILE` |
| Since when is this text here? | `git log -S'TEXT' --oneline` |
| Search in the messages | `git log --grep='TEXT'` |
| One function | `git log -L :NAME:FILE` |
| Who changed this line last? | `git blame -w -C FILE` |
| Search in all files | `git grep -n 'TEXT'` |
| Which commit broke it? | `git bisect start BAD GOOD`, `git bisect run SCRIPT`, `git bisect reset` |
| Which releases contain it? | `git tag --contains HASH` |

## [Branches](/programming/git/07-branches/) and [merging](/programming/git/08-merging/)

| Task | Command |
| --- | --- |
| New branch and go there | `git switch -c NAME` |
| Back to the one before | `git switch -` |
| Delete | `git branch -d NAME`, not merged: `-D` |
| What is only in the branch? | `git log main..NAME`, `git diff main...NAME` |
| Merge | `git merge NAME`, always with a commit: `--no-ff` |
| Try it out first | `git merge-tree --write-tree main NAME` |
| Conflicts with the ancestor | `git config --global merge.conflictStyle zdiff3` |
| Take one side for a file | `git checkout --ours FILE`, `--theirs` |
| Put aside | `git stash -u`, `git stash pop` |
| A second folder | `git worktree add ../NAME BRANCH` |

## [Rebase](/programming/git/11-rebase/) and [tidying up](/programming/git/12-rewriting/)

Only for commits that nobody else uses.

| Task | Command |
| --- | --- |
| Onto the newest `main` | `git fetch`, `git rebase origin/main` |
| Change, join, sort | `git rebase -i main` |
| Correction for an earlier commit | `git commit --fixup HASH`, `git rebase -i --autosquash main` |
| Copy one commit | `git cherry-pick -x HASH` |
| Compare before and after | `git range-diff main OLD NEW` |
| Push after a rebase | `git push --force-with-lease --force-if-includes` |

## [Remotes](/programming/git/13-remotes/) and [releases](/programming/git/17-tags-and-releases/)

| Task | Command |
| --- | --- |
| Clone | `git clone ADDRESS` |
| Fetch and look | `git fetch`, `git log ..origin/main` |
| Get with a straight line | `git pull --rebase` |
| First push | `git push -u origin NAME` |
| Delete a branch on the server | `git push origin --delete NAME` |
| Forget deleted ones | `git fetch --prune` |
| Change the address | `git remote set-url origin ADDRESS` |
| Get a pull request | `git fetch origin pull/NUMBER/head:NAME` |
| Release | `git tag -a v1.2.0 -m "TEXT"`, `git push origin v1.2.0` |
| Which version is this? | `git describe --tags --always --dirty` |
| Test the SSH access | `ssh -T git@github.com` |

## [Under the hood](/programming/git/22-objects/)

| Task | Command |
| --- | --- |
| Look into an object | `git cat-file -t HASH`, `git cat-file -p HASH` |
| Name into hash | `git rev-parse NAME` |
| A file from a version, from the index | `git show HASH:FILE`, `git show :FILE` |
| List of all signs | `git for-each-ref` |
| Size, packs | `git count-objects -vH` |
| Check everything | `git fsck` |
| What does Git do there? | `GIT_TRACE=1 git COMMAND` |

`HEAD~2`: two steps back. `HEAD^2`: the second parent of a merge. `main@{1}`: where `main` was before. `A..B`: in B, but not in A. `A...B`: in `diff`, since the common ancestor.

## [Configuration](/programming/git/26-configuration/)

| Task | Command |
| --- | --- |
| What applies, and from where? | `git config --list --show-origin --show-scope` |
| Who am I? | `git var GIT_AUTHOR_IDENT` |
| Another identity per folder | `git config --global includeIf.gitdir:~/work/.path ~/.gitconfig-work` |
| Line endings for all | `.gitattributes`: `* text=auto`, then `git add --renormalize .` |
| Shared hooks | `git config core.hooksPath .githooks` |
| Sign with SSH | `gpg.format ssh`, `user.signingKey KEY.pub`, `commit.gpgSign true` |
| Remember solved conflicts | `rerere.enabled true` |

## [Large](/programming/git/30-large-repositories/), [nested](/programming/git/29-submodules/), [on the server](/programming/git/31-server/)

| Task | Command |
| --- | --- |
| All commits, few contents | `git clone --filter=blob:none ADDRESS` |
| Only the last commit | `git clone --depth 1 ADDRESS`, later `git fetch --unshallow` |
| Only some folders | `git sparse-checkout set A B` |
| Large files | once per person `git lfs install`, then `git lfs track "*.mp4"`, `git lfs pull` |
| With submodules | `git clone --recurse-submodules ADDRESS`, `git submodule update --init` |
| Backup in one file | `git bundle create FILE --all`, `git bundle verify FILE` |
| Copy completely | `git clone --mirror OLD`, `git push --mirror NEW` |

## Five rules for difficult days

1. **Look before you act.** `git status` says what is going on, and usually also how to get out.
2. **Commit early.** What was committed can be brought back for weeks.
3. **Do not rewrite what others have.** Use `revert`.
4. **A leaked password is changed first.** Cleaning comes afterwards.
5. **Before a risky step, set a name:** `git branch rescue`. It costs 41 bytes.
