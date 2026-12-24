---
title: Releases and the way back
description: Bring a new version onto a server in one step, check it, go back in one second, and keep configuration and data out of it.
sidebar:
  label: Releases and the way back
  order: 37
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
Friday, 16:40. Lena copies the new files over the old ones. File by file, the program changes. For eleven seconds, half of it is new and half of it is old, and in these eleven seconds, a guest orders a "null" for "undefined" euros.
"Go back!" calls Mira.
Lena looks at the server. The old files are gone. She has just written over them.
```

```guess
? How long does it take a well-prepared team to go back to the old version?
- About ten minutes, until the old one is built again
+ About one second
- It is not possible, one repairs forwards
! The old version still lies next to the new one. Going back means turning one signpost. This page builds this signpost.
```

## The basics first

### Do not renovate, move

Imagine that a shop is renovated while guests are sitting in it. Dust everywhere, half a wall is missing. The other way: a second shop is built next door, checked in peace, and at night one only moves the sign "Entrance". If something is wrong, the sign goes back.

On a server, the shop is a directory, and the sign is a **symbolic link**, a file that points to another place:

```tree
title One directory for each version, and one signpost
folder cup | the root of the application
  folder releases | never changed again after the deploy
    folder 1.4.0 | the old version, complete
    folder 1.5.0 | the new version, complete
  eye current | link to releases/1.5.0
  folder shared | what survives each version: data, settings, uploads
```

```bash
mkdir -p cup/releases/{1.4.0,1.5.0}
echo "Menu of version 1.4.0" > cup/releases/1.4.0/menu
echo "Menu of version 1.5.0" > cup/releases/1.5.0/menu
ln -s releases/1.4.0 cup/current
cat cup/current/menu
ln -s releases/1.5.0 cup/new && mv -T cup/new cup/current
cat cup/current/menu
readlink cup/current
```

```text
Menu of version 1.4.0
Menu of version 1.5.0
releases/1.5.0
```

- The web server and all programs only know the path `cup/current`.
- `ln -s TARGET NAME` creates a link. The target is relative to the place of the link.
- `readlink` shows where it points.
- Going back: the same two commands with `1.4.0`.

### Why not `ln -sfn`?

On the page about [safe changes](/programming/bash/21-safe-changes/), you have learned `ln -sfn`: `-f` replaces an existing link, `-n` does not walk through a link into the directory behind it. It may run a hundred times without harm, and most instructions on the internet use it: `ln -sfn releases/1.5.0 current`. For a live program, it has a small gap. With many versions of `ln`, also the one of Ubuntu 26.04, it consists of **two** steps: delete the old link, create the new one. (Newer GNU versions do it in one. Do not rely on it.) Between the two, there is no `current`. A visitor in this moment gets an error.

`mv -T new current` is **one** step (`rename` in the kernel). At each moment, there is either the old one or the new one. `-T` says: treat the target as a name, and do not move **into** the directory that it points to.

:::tip[First visit?]
Directory for each version, link, `mv -T`, and the old one stays. With these four things, you are already far ahead of "copy over it". The health check with the automatic way back is the next step.
:::

## Why this matters

Every change can go wrong. You cannot prevent this, not even with a thousand tests. But you can decide how much it costs: one second, or a Friday evening.

And there is an effect that one does not expect. Whoever can go back easily, publishes more often, and in smaller pieces. In small pieces, faults are easier to find. So the way back makes the way forward faster.

## Objectives

After this page you can:

- pack a version so that it is complete and can be checked
- switch between versions without a gap
- check a new version and go back automatically
- separate code, settings and data
- clean up old versions without deleting the one that is needed
- say which changes cannot be taken back so easily

## Prerequisites

- [Change things safely](/programming/bash/21-safe-changes/), [Clean up and locks](/programming/bash/19-clean-up-and-signals/), [Many servers](/programming/bash/35-many-servers/)

## Mental model

```mermaid
flowchart LR
  A["Check the package"] --> B["Unpack next to the old one"]
  B --> C["Turn the link"]
  C --> D["Restart"]
  D --> E{"Healthy?"}
  E -->|yes| F["Clean up old ones"]
  E -->|no| G["Link back, restart"]
```

Up to "turn the link", nothing can happen to the guests. So everything that can fail belongs before this point: broken package, full disk, missing rights.

## In depth

### Pack a version

A **release** is one file with everything in it and a version in its name. It is built **once**, and exactly this file goes to test and later to production. Whoever builds again for production publishes something that nobody has tested.

```bash title="pack.sh"
#!/usr/bin/env bash
# pack.sh VERSION DIR: creates cup-VERSION.tar.gz and its checksum
set -euo pipefail
(( $# == 2 )) && [[ -d $2 ]] || { echo "usage: pack.sh VERSION DIR" >&2; exit 2; }
[[ $1 =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "pack: version like 1.4.0" >&2; exit 2; }
file=cup-$1.tar.gz
echo "$1" > "$2/version"
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='2025-01-01 00:00Z' -c -C "$2" . | gzip -n > "$file"
sha256sum "$file" > "$file.sha256"
echo "$file"
```

The line with `tar` is long, but each word has a reason:

| Word | Means |
| --- | --- |
| `--sort=name` | Always the same order of files |
| `--owner=0 --group=0 --numeric-owner` | Not your name in the package, but the number 0. And only the number, no name |
| `--mtime='2025-01-01 00:00Z'` | The same time for all files |
| `-c` without `-f` | Create the archive, and write it to the standard output, so into the pipe |
| `-C "$2" .` | Go into this directory first, and take its content (`.`). So the package does not contain the name of the directory |
| `gzip -n` | Do not write the time into the compressed file |

The next line, `sha256sum "$file"`, writes the name of the file into the list, exactly as you give it. With `/home/mira/cup-1.5.0.tar.gz`, the check on another computer would search for `/home/mira`. So go into the directory, and give only the name. For another directory: `(cd /backup && sha256sum db.tgz > db.tgz.sha256)`.

```bash
mkdir -p src && echo "Tea 2.80" > src/menu
./pack.sh 1.5.0 src
first=$(< cup-1.5.0.tar.gz.sha256)
sleep 1; touch src/menu; ./pack.sh 1.5.0 src
[[ $first == "$(< cup-1.5.0.tar.gz.sha256)" ]] && echo "exactly the same file"
sha256sum --check cup-1.5.0.tar.gz.sha256
```

```text
cup-1.5.0.tar.gz
cup-1.5.0.tar.gz
exactly the same file
cup-1.5.0.tar.gz: OK
```

The many options of `tar` have one purpose: the same content always gives the same file, bit for bit. Order (`--sort`), owner and time are fixed, and `gzip -n` writes no time either. This is a **reproducible build**. Then the checksum proves that two packages are the same.

### Check before unpacking

```bash
cp cup-1.5.0.tar.gz copy.tar.gz
sed 's/cup-1.5.0/copy/' cup-1.5.0.tar.gz.sha256 > copy.tar.gz.sha256
echo "a transmission error" >> copy.tar.gz
sha256sum --check --quiet copy.tar.gz.sha256 || echo "code $?: not touching anything"
```

```text
copy.tar.gz: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
code 1: not touching anything
```

Then unpack into a **temporary name in the same directory**, and rename it at the end. So under `releases/1.5.0` there is either a complete version or nothing. If the disk is full in the middle, no half version stays that looks like a real one.

### Is it healthy?

"The process is running" is not an answer. A good health check asks what a guest asks:

```bash title="healthy.sh"
#!/usr/bin/env bash
# healthy.sh SECONDS COMMAND...: true as soon as COMMAND works, false if the time is over
set -uo pipefail
deadline=$(( SECONDS + $1 )); shift
until "$@" > /dev/null 2>&1; do
  (( SECONDS < deadline )) || exit 1
  sleep 0.2
done
```

```bash
(sleep 0.7; touch started) &
./healthy.sh 5 test -e started && echo "healthy"
./healthy.sh 1 curl -fsS --max-time 2 http://127.0.0.1:1/health || echo "not healthy"
```

```text
healthy
not healthy
```

Three rules:

1. **Give it time, but limited.** A program needs a moment to start.
2. **Ask for the version, too.** `curl .../version` must answer the **new** number. Otherwise, you check the old program, which never stopped.
3. **Look again a minute later.** Many faults only show when the first guests come.

```scene
title A bad version, and nobody has to call
a person 0,0.8 "deploy.sh" "on the server"
b folder 100,0 "1.4.0" "good"
c folder 100,1.6 "1.5.0" "bad"
d eye 50,0.8 "current" "the link"
step Before: the link points to 1.4.0. The new version lies complete next to it. | d>b "live" green | hi b
step The link is turned, in one step. | a>d "turn" blue ; d>c "live" blue | hi d
step The health check asks. No answer after 10 seconds. | c>a "no" red | hi c
step The script turns the link back, restarts, and ends with code 1. The pipeline turns red, the guests are served. | a>d "turn back" green ; d>b "live" green | hi b
```

### What does not belong into a version

| | Where | Why |
| --- | --- | --- |
| Code | `releases/1.5.0` | Never changes after the deploy |
| Settings | `shared/` or the environment | Different for test and production |
| Data, uploads | `shared/` or a database | Must survive each change |
| Secrets | Their own place, own rights | Not in the package, not in Git |
| Logs | journal or `/var/log` | Otherwise they disappear with the old version |

If the program expects its uploads in its own directory, each version gets a link: `ln -s ../../shared/uploads releases/1.5.0/uploads`.

### The database does not go back

The link goes back in a second. Data do not. If version 1.5.0 has renamed a column, 1.4.0 no longer finds it. So change a database in steps, each of which fits **both** versions:

1. **Add:** the new column in addition. Old and new code both work.
2. **Move over:** the new code writes both, and copies the old values.
3. **Remove:** the old column, some releases later, when nobody wants to go back that far.

This is called **expand and contract**. The same rule applies to everything that two versions share: file formats, messages, interfaces.

### Keep some, delete the rest

Three to five old versions are enough. The dangerous thing about cleaning up: the version that is live is not always the newest one. After going back, it is an old one.

```bash title="prune.sh"
#!/usr/bin/env bash
# prune.sh ROOT KEEP: deletes the oldest versions, but never the one that is live
set -euo pipefail
shopt -s nullglob
cd -- "$1/releases"
live=$(basename "$(readlink ../current)")
mapfile -t all < <(printf '%s\n' */ | tr -d / | sort -V)
extra=$(( ${#all[@]} - $2 ))
for v in "${all[@]}"; do
  (( extra > 0 )) || break
  [[ $v == "$live" ]] && continue
  rm -rf -- "./$v"
  echo "deleted $v"
  extra=$(( extra - 1 ))
done
```

The live version counts as one of the KEEP. So after going back to a very old one, one of the newer ones is deleted as well, as you will see here with KEEP 2. If you want "the newest KEEP, **and** the live one in addition", go only through the first `${#all[@]} - KEEP` names of the sorted list, and skip the live one without counting it.

```bash
mkdir -p app/releases/{1.9.0,1.10.0,1.2.0,2.0.0} && ln -s releases/1.2.0 app/current
./prune.sh app 2
ls app/releases
```

```text
deleted 1.9.0
deleted 1.10.0
1.2.0
2.0.0
```

`sort -V` sorts by version: 1.9.0 before 1.10.0. An ordinary `sort` would put 1.10.0 before 1.2.0.

### Restarting without a gap

Static pages change with the link. A running program does not notice it: it has the old files open. It must be restarted, and that is a gap of its own. Ways to make it small:

- **The program can reload:** `systemctl reload` lets the open requests finish.
- **Several servers** behind a load balancer: take out one, change it, put it back, then the next one. This is the way with waves from the last pages. After taking a server out, wait until its open requests are done, and only then restart it.
- **Two copies** on two ports (**blue-green**): start the new one next to the old one, check it, and only then turn the load balancer to it. It is the same signpost, one floor higher.

**Decide before you start: what if wave 2 fails?** Then wave 1 already has the new version, and the rest the old one. If the version itself is bad, all go back, also wave 1. If only one server is broken, it is taken out, and the others go on. In any case, both versions run side by side for a while, so both must be able to work with the same data.

### Who, what, when

If something is wrong at 20:00, the first question is always: what was changed? So write one line for each deploy, to a place where all look, and also for each way back:

```bash title="note.sh"
#!/usr/bin/env bash
note() { printf '%(%FT%T%z)T %s %s %s\n' -1 "${SUDO_USER:-${USER:-?}}" "$1" "$2" >> deploys.log; }
note deploy 1.5.0
note rollback 1.4.0
cut -d' ' -f2- deploys.log
```

```bash
./note.sh
```

```text
mira deploy 1.5.0
mira rollback 1.4.0
```

### When

Not on Friday at 16:40? With a good way back, the hour is less important. But one rule stays: publish when the people are there who can help, and stay for as long as faults of this kind usually need to show themselves.

## Worked example

**Problem:** a deploy for the café's page in the smallest version that keeps all promises of the picture above. The large version is your lab.

1. **Write down the order,** and mark the point from which on guests are affected.

   ```bash title="mini-deploy.sh"
   #!/usr/bin/env bash
   # mini-deploy.sh PACKAGE
   set -euo pipefail
   root=${CUP_ROOT:-$PWD/site}
   file=$1
   version=$(basename "$file" .tar.gz); version=${version#cup-}
   [[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "deploy: no version in the name" >&2; exit 2; }
   mkdir -p "$root/releases"
   new=$root/releases/$version
   [[ ! -e $new ]] || { echo "deploy: $version is already there" >&2; exit 2; }

   # --- harmless part: may fail at any point
   (cd "$(dirname "$file")" && sha256sum --check --quiet "$(basename "$file").sha256")
   tmp=$(mktemp -d "$root/releases/.tmp.XXXXXX")
   trap 'rm -rf "$tmp"' EXIT
   tar -xzf "$file" -C "$tmp"
   chmod 755 "$tmp"
   mv -T "$tmp" "$new"

   # --- from here on, guests see it
   turn() { ln -sfn "$1" "$root/next" && mv -T "$root/next" "$root/current"; }
   old=$(readlink "$root/current" || true)
   turn "releases/$version"
   if grep -q Tea "$root/current/menu"; then
     echo "$version is live"
   else
     echo "deploy: $version is not healthy, going back" >&2
     if [[ -n $old ]]; then turn "$old"; else rm "$root/current"; fi
     exit 1
   fi
   ```

2. **Try it,** with a good and with a bad version:

   ```bash
   ./mini-deploy.sh cup-1.5.0.tar.gz
   mkdir -p bad; echo "undefined" > bad/menu; ./pack.sh 1.6.0 bad
   ./mini-deploy.sh cup-1.6.0.tar.gz || echo "code $?"
   cat site/current/menu; readlink site/current
   ```

   ```text
   1.5.0 is live
   cup-1.6.0.tar.gz
   deploy: 1.6.0 is not healthy, going back
   code 1
   Tea 2.80
   releases/1.5.0
   ```

3. **Why is `ln -sfn` allowed here?** It works on `next`, which nobody uses. `-f` removes a left-over from a run that was interrupted.
4. **`chmod 755`:** `mktemp -d` creates directories only for the owner (700). The web server is another user and could not read it. This is the same trap as with Tom's board.
5. **What is missing?** A lock, going back by hand, a list, cleaning up. Your turn.

## Demo lab

Files are in
[`labs/programming/bash/37-releases`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/37-releases), on your computer `/labs/37-releases` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/deploy.sh` with these commands:

- `deploy FILE`: FILE is called `cup-VERSION.tar.gz`, and next to it is `FILE.sha256`.
- `rollback`: back to the version that was live before.
- `list`: one line for each version, sorted, `* ` before the live one and two spaces before the others.

Settings from the environment: `CUP_ROOT` (default `~/cup`), `CUP_RESTART` (a command for `bash -c`, default `true`), `CUP_HEALTH` (a command for `bash -c`, run in the directory of the live version, default `test -s version`), `KEEP` (default 3).

1. Check the sum, unpack next to the old ones, turn the link in one step, restart, check the health. Wrong checksum: code 1, and nothing changes. The same if the link cannot be turned.
2. If it is healthy: `1.5.0 is live` and code 0.
3. If not: go back by itself, restart, and end with code 1. The bad version is deleted. If there was none before, no `current` stays.
4. A version that is already there is refused with code 2, and nothing changes.
5. After a good deploy, at most KEEP versions stay. The live one and the one for `rollback` are never deleted.
6. A lock: if another deploy is running, code 75.
7. Wrong usage or a missing file: code 2.
8. Check it: `bash /labs/37-releases/check.sh ~/bash/deploy.sh`. Expected: `10 of 10 correct`.

<details>
<summary>Solution</summary>

```bash title="deploy.sh"
#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
root=${CUP_ROOT:-$HOME/cup}
keep=${KEEP:-3}
say() { echo "deploy: $*" >&2; }
usage() { echo "usage: deploy.sh deploy FILE | rollback | list" >&2; exit 2; }

live()  { basename "$(readlink "$root/$1" 2> /dev/null)" 2> /dev/null || true; }   # live current|previous
point() { ln -sfn "releases/$2" "$root/.next" && mv -T "$root/.next" "$root/$1"; } # point NAME VERSION
restart() { bash -c "${CUP_RESTART:-true}"; }
healthy() {
  local deadline=$(( SECONDS + 3 ))
  until (cd "$root/current" && timeout 5 bash -c "${CUP_HEALTH:-test -s version}") > /dev/null 2>&1; do
    (( SECONDS < deadline )) || return 1
    sleep 0.2
  done
}
versions() { local d; for d in "$root"/releases/*/; do basename "$d"; done | sort -V; }

switch() {                    # switch VERSION: turn, restart, check, or go back
  local new=$1 old
  old=$(live current)
  point current "$new" || { say "cannot turn the link, $new is not live"; return 1; }
  if restart && healthy; then
    [[ -z $old || $old == "$new" ]] || point previous "$old"
    echo "$new is live"
    return 0
  fi
  say "$new is not healthy, going back to ${old:-nothing}"
  if [[ -n $old ]]; then
    point current "$old"
    restart || say "the restart of $old has failed, too"
  else
    rm -f -- "$root/current"
  fi
  return 1
}

prune() {
  local v all extra
  mapfile -t all < <(versions)
  extra=$(( ${#all[@]} - keep ))
  for v in "${all[@]}"; do
    (( extra > 0 )) || break
    [[ $v == "$(live current)" || $v == "$(live previous)" ]] && continue
    rm -rf -- "$root/releases/$v"
    extra=$(( extra - 1 ))
  done
}

lock() {
  mkdir -p "$root/releases"
  exec 9> "$root/.lock"
  flock -n 9 || { say "another deploy is running"; exit 75; }
}

case ${1:-} in
  deploy)
    (( $# == 2 )) && [[ -r $2 && -r $2.sha256 ]] || usage
    version=$(basename "$2" .tar.gz); version=${version#cup-}
    [[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || usage
    lock
    [[ ! -e $root/releases/$version ]] || { say "$version is already there"; exit 2; }
    (cd "$(dirname "$2")" && sha256sum --check --status "$(basename "$2").sha256") ||
      { say "wrong checksum: $2"; exit 1; }
    tmp=$(mktemp -d "$root/releases/.tmp.XXXXXX")
    trap 'rm -rf "$tmp"' EXIT
    tar -xzf "$2" -C "$tmp"
    chmod 755 "$tmp"
    mv -T "$tmp" "$root/releases/$version"
    if ! switch "$version"; then
      rm -rf -- "$root/releases/$version"
      exit 1
    fi
    prune ;;
  rollback)
    (( $# == 1 )) || usage
    lock
    version=$(live previous)
    [[ -n $version && -d $root/releases/$version ]] || { say "there is no version to go back to"; exit 1; }
    switch "$version" ;;
  list)
    current=$(live current)
    while read -r v; do
      if [[ $v == "$current" ]]; then echo "* $v"; else echo "  $v"; fi
    done < <(versions) ;;
  *) usage ;;
esac
```

- `sha256sum --status` prints nothing at all. Only its exit code counts, because the script prints its own message.
- `switch` is used by both directions. So going back is not a special case that nobody has ever tried, but the same code that runs every day.
- `previous` is a second signpost. After a `rollback`, it points to the version from which you came, so a second `rollback` goes forward again.
- The restart command gets the lock number 9, too. If it starts a program that stays, close it there: `CUP_RESTART='systemctl restart cup'` has no such problem, because systemd starts the program and not your script.

</details>

## Exercises

**Recall**

1. Why does each version get its own directory?
2. What is the difference between `ln -sfn` and `mv -T` for the visitors?
3. Which data do not go back with the link?

**Apply**

4. Show the version that is live now, in one line.
5. Write a check that a page contains the text `Blue Cup`, at most 10 seconds long.
6. Show which files differ between two versions.

**Troubleshoot**

7. After the change of the link, the server still delivers the old program. Why?
8. After three weeks, going back fails: the old version cannot read the data. What was forgotten?
9. The disk of the server is full, although only 3 versions are kept. Where do you look?

**Design**

10. The pipeline should deploy to production. Which decisions do you leave to a person?
11. Your application is a container. What is the "link" there?
12. How do you test the way back?

<details>
<summary>Solutions</summary>

1. The old one stays complete, the new one can be prepared in peace, and changing is one step.
2. With `ln -sfn`, there is a short time without a link. `mv -T` replaces it in one step.
3. The database, uploads, messages that were sent, files in a new format.
4. `basename "$(readlink cup/current)"`, or `cat cup/current/version`.
5. `./healthy.sh 10 bash -c 'curl -fsS --max-time 2 http://127.0.0.1/ | grep -q "Blue Cup"'`
6. `diff -rq cup/releases/1.4.0 cup/releases/1.5.0`
7. It has the old files open or loaded in memory. It must be restarted or reloaded. Or it resolved the link at its start and keeps the real path.
8. The new version has changed the format of the data. Expand and contract, and the test "can the old one read what the new one has written?"
9. In `shared/` (uploads, logs), in left-over `.tmp.*` directories after a crash, in the package files themselves, and with `lsof +L1`.
10. Often only one: "now". Everything else is in the script. Many teams also leave this to the pipeline, if the tests and the health check are good enough.
11. The tag or the digest of the image in the description of the service. Going back means: start with the old digest again. The registry is the directory `releases`.
12. By using it: once a month in production, or automatically on the test system after each deploy, forward, back, forward. A way that nobody has walked does not exist.

</details>

## Break-fix scenario

Time limit: 15 minutes. For months, everybody believed that `broken.sh` works. Then came last week.

```bash title="broken.sh"
#!/usr/bin/env bash
cd $HOME/shop
rm -rf old
mv app old
tar xzf ../shop.tar.gz -C app
if curl -s http://127.0.0.1:1/ > /dev/null; then
  echo ok
else
  rm -rf app
  mv old app
fi
```

**What Lena reports:** "Suddenly, in a completely different project, the directory `old` was gone. And at the first line, it had said: No such file or directory."

<details>
<summary>Solution</summary>

1. `cd` fails (another user, another `$HOME`), and the script goes on **in the current directory**. There, it deletes `old` and moves `app`. This is why `cd ... || exit` or `set -e` is not a matter of taste. Follow the two directories of the other project, line by line:

   | After this line | `app` | `old` |
   | --- | --- | --- |
   | At the beginning | the project | an older copy that somebody needs |
   | `cd` (fails) | the project | the older copy |
   | `rm -rf old` | the project | **gone** |
   | `mv app old` | not there | the project |
   | `tar ... -C app` (fails) | not there | the project |
   | `rm -rf app; mv old app` | the project again | gone for ever |

   At the end, `app` looks as before. So nobody notices that something is missing until it is needed. If the script is stopped after `mv app old`, `app` is gone, too, and the next start deletes `old`.
2. `mkdir app` is missing: `tar -C app` fails, because `app` was just moved. So the "new" version never exists, and it always "goes back". For months, it has not published a single version, and because it says nothing, nobody has noticed.
3. During the unpacking, there is no `app`: a gap for all guests.
4. If the script is started a second time after a crash, `rm -rf old` deletes the last good version.
5. `curl -s` without `-f` also accepts an error page as "ok". And in the bad case, the code is 0.

The repair is not another line, but the other structure: versions next to each other, a link, one step.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
root=$HOME/shop
version=${1:?usage: fixed.sh VERSION}
[[ $version =~ ^[0-9.]+$ && ! -e $root/releases/$version ]] || { echo "bad or used version" >&2; exit 2; }
mkdir -p "$root/releases/.new-$version"
tar -xzf "$HOME/shop.tar.gz" -C "$root/releases/.new-$version"
mv -T "$root/releases/.new-$version" "$root/releases/$version"
old=$(readlink "$root/current" || true)
turn() { ln -sfn "$1" "$root/next"; mv -T "$root/next" "$root/current"; }
turn "releases/$version"
if [[ -s $root/current/index.html ]]; then
  echo "ok: $version"
else
  if [[ -n $old ]]; then turn "$old"; else rm -f "$root/current"; fi    # the first version of all
  echo "not healthy, back to ${old:-nothing}" >&2
  exit 1
fi
```

```bash
echo hello > index.html && tar -czf ~/shop.tar.gz index.html
./fixed.sh 1; ls -A ~/shop ~/shop/releases
```

```text
ok: 1
/home/mira/shop:
current
releases

/home/mira/shop/releases:
1
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does the link `current` do?
- It copies the newest version
+ It points to the version that is live
- It protects against deleting
! All programs only know this path.

? Which command replaces a link in one step?
- `ln -sfn new current`
+ `mv -T next current`
- `cp next current`
! `rename` has no moment in between.

? Type the command that shows where a link points.
= readlink
= readlink current
= realpath
! `readlink cup/current`.

? When is the checksum checked?
+ Before unpacking
- After the restart
- Only if there are problems
! Everything that can fail belongs before the switch.

? What does a good health check ask?
- Whether the process exists
+ Whether it answers like for a guest, and with the new version
- Whether the disk is free
! A process can run and still answer only with errors.

? Where do uploads of the guests belong?
- Into `releases/1.5.0`
- Into the package
+ Into `shared/` or a storage of their own
! They must survive each version.

? The new version renames a column in the database. What is the problem?
- The link becomes too long
+ The old version no longer works, so there is no way back
- None
! Add, move over, and remove much later.

? Type the option of `sort` that puts 1.9.0 before 1.10.0.
= -V
= sort -V
= --version-sort
! Otherwise, letters are compared.

? What must cleaning up never delete?
- The oldest version
+ The live one and the one for going back
- The newest one
! After going back, the live one is not the newest.

? What do you do if the health check fails?
- Repair it quickly on the server
- Wait until somebody calls
+ Go back automatically, then look for the reason
! First the guests, then the riddle.
```

## Common mistakes

- **Building on the server.** It needs tools there, takes long, and gives another result each time.
- **Repairing on the server** ("only one line"). At the next deploy, the change is gone. Or worse: it is missing on one of three.
- **A way back only on paper.**
- **`latest` as a version.** Nobody knows what it was yesterday.
- **Deleting the bad version without keeping its log.** Save it before you go back.

## In production

- **systemd:** `ExecStart=/opt/cup/current/bin/cup`. A restart after turning the link starts the new version.
- **Kubernetes** does the same steps by itself: new copies next to the old ones, a readiness probe as the health check, `kubectl rollout undo` as the way back.
- **Feature switches:** the new code is there, but switched off. So publishing and showing become two decisions, and switching off is even faster than going back.
- More about releases of whole applications: [From code to a service](/programming/deploying/01-from-code-to-service/).

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: packages](/programming/go/13-packages-and-modules/) | The release is a single file. Changing it is still the same: next to it, link, restart |
| [Python: environments](/programming/python/17-environments/) | Each version needs its own environment with its libraries, so the directory for each version is even more important |

## Oral questions

1. *Describe a deploy without a gap.* Strong answer: check, unpack next to it, link in one step, restart, health, way back. ([Mental model](#mental-model))
2. *Why is `ln -sfn` not enough?* ([Why not `ln -sfn`?](#why-not-ln--sfn))
3. *What do you do with changes of the database?* Strong answer: both versions must work, expand and contract. ([The database](#the-database-does-not-go-back))
4. *What makes a good health check?* Strong answer: real question, version, limit in time, later again. ([Is it healthy?](#is-it-healthy))
5. *Should one publish on Friday?* Strong answer: size of the change, way back, people there; it is a question of ability, not of the day. ([When](#when))

## Cheat sheet

| Task | How |
| --- | --- |
| Turn the link in one step | `ln -sfn releases/V next && mv -T next current` |
| What is live? | `readlink current` |
| Same package from the same content | `tar --sort=name --owner=0 --group=0 --mtime=... \| gzip -n` |
| Create and check a sum | `sha256sum f > f.sha256`, `sha256sum --check f.sha256` |
| Unpack safely | into `mktemp -d` in the same directory, then `mv -T` |
| Health | until it works, with a limit in time |
| Sort versions | `sort -V` |
| Only one at a time | `flock -n 9 \|\| exit 75` |

## Primary sources

- `man 2 rename`, `man ln`, `man tar`
- [Reproducible Builds: archives](https://reproducible-builds.org/docs/archives/)
- [Capistrano: structure of the directories](https://capistranorb.com/documentation/getting-started/structure/) (an old tool that made this scheme popular)

```next
Everything is in place now, except for one thing. In the evening, the lights go out in the whole street, for four seconds. The server starts again by itself.
"And the thirty orders that were just being printed?" asks Mira. Nobody answers. Which of them were done? Which were not? And which will be printed twice?
/programming/bash/38-project-job-queue/ | Project: a job queue that loses nothing
```
