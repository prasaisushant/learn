#!/usr/bin/env bash
# Plays the website: pr.sh show | checks | merge squash|merge|rebase
# Run it in your clone, on the branch of your pull request.
set -euo pipefail
branch="$(git branch --show-current)"
url="$(git remote get-url origin)"
[ "$branch" != main ] || { echo "You are on main. Switch to the branch of your pull request."; exit 1; }
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
git clone -q "$url" "$work/r"
cd "$work/r"
git rev-parse -q --verify "origin/$branch" > /dev/null || { echo "The server has no branch $branch. Push it first."; exit 1; }
git config user.name "You"
git config user.email "you@example.com"
checks() {
  git switch -q --detach origin/main
  if ! git merge -q --no-edit "origin/$branch" > /dev/null 2>&1; then
    echo "x  This branch has conflicts that must be resolved"
    return 1
  fi
  if [ -f test.sh ]; then bash test.sh; else echo "ok  no conflicts (this repository has no tests)"; fi
}
case "${1:-}" in
show)
  echo "Pull request: $branch -> main"
  git log --format='  commit  %s (%an)' --reverse "origin/main..origin/$branch"
  git diff --stat "origin/main...origin/$branch"
  ;;
checks)
  checks && echo "All checks have passed."
  ;;
merge)
  checks > /dev/null || { echo "Merging is blocked: the checks have failed. Run: pr.sh checks"; exit 1; }
  git switch -q main
  case "${2:-}" in
  merge)  git merge -q --no-ff -m "Merge pull request: $branch" "origin/$branch" ;;
  squash) git merge -q --squash "origin/$branch" > /dev/null
          git commit -q -m "$(git log --format=%s --reverse "origin/main..origin/$branch" | head -1)" \
            -m "$(git log --format='* %s' --reverse "origin/main..origin/$branch")" ;;
  rebase) git switch -q -c copy "origin/$branch"; git rebase -q --force-rebase main; git switch -q main; git merge -q --ff-only copy ;;
  *) echo "Which button? squash, merge or rebase"; exit 1 ;;
  esac
  PR_BUTTON=yes git push -q origin main
  git push -q origin --delete "$branch"
  echo "Merged with the button: $2. The branch $branch on the server has been deleted."
  ;;
*) echo "Usage: pr.sh show | checks | merge squash|merge|rebase"; exit 1 ;;
esac
