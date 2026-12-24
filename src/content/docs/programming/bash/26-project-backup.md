---
title: "Project: backup tool"
description: Build a backup tool that keeps many versions with little space, proves that its copies are readable, deletes old ones carefully, and restores.
sidebar:
  label: "Project: backup tool"
  order: 26
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3 and rsync 3.5. Time: about 4 hours.*

```story
The box has 1,914 photos. The opening day. Tom behind the counter, blurred, holding a cup like a trophy. Mira's grandmother, who gave the café its name.
"These exist only once," says Mira. Lena takes the USB disk with two fingers, as if it were made of glass.
"How many backups do we need?" she asks. Omar thinks. "That is the wrong question," he says. "Nobody needs a backup. Everybody needs a **restore**."
```

```guess
? You copy a directory each night over the copy of the night before. On Monday, a photo gets damaged. On Thursday, you notice it. What is in your backup?
- The good photo
+ The damaged photo
- Both
! The copy follows the original, also into the abyss. One copy protects against a broken disk. Only several **versions** protect against mistakes, damage, and blackmail software.
```

## The basics first

### Many versions, little space

30 full copies of 1,914 photos need 30 times the space. But nearly nothing changes from day to day. The trick is an old one of the file system: **hard links**.

A file name in Linux is only a label. The label leads to the content. One content may have several labels:

```scene
title Three days, and only what changed is stored twice
a folder 0,0 "Monday" "all photos"
b folder 0,1 "Tuesday" "all photos"
c folder 0,2 "Wednesday" "all photos"
d box 100,0.3 "grandmother.jpg" "content, stored once"
e box 100,1.7 "list.txt, new" "content, only Wednesday"
step Monday: a real copy. The label in the Monday directory leads to the content. | a>d "label" blue | hi a,d
step Tuesday: nothing has changed. So the copy gets only a new label for the same content. It looks like a full copy, and costs nearly nothing. | b>d "label" blue | hi b,d
step Wednesday: one file is new. Only this one is stored. All others are labels again. | c>e "new" green | hi c,e
step Now Monday is deleted. Only labels disappear. The content stays, as long as one label leads to it. | b>d "still there" orange | hi b,d
```

`rsync` can do this. You give it the last copy with `--link-dest`:

```bash title="idea.sh"
#!/usr/bin/env bash
set -euo pipefail
mkdir -p photos copies
head -c 200000 /dev/zero > photos/big.jpg
echo "opening day" > photos/list.txt

rsync -a photos/ copies/1/
rsync -a --link-dest="$PWD/copies/1" photos/ copies/2/
echo "with Tom" >> photos/list.txt
rsync -a --link-dest="$PWD/copies/2" photos/ copies/3/

du -sk copies/* | tr '\t' ' '
cat copies/1/list.txt; echo "--"; cat copies/3/list.txt
```

```bash
./idea.sh
```

```text
204 copies/1
4 copies/2
8 copies/3
opening day
--
opening day
with Tom
```

(`du` counts each content only once, so it shows what each copy costs **in addition**.) Three complete directories. The second one costs only the directory itself.

- `-a` (archive) copies everything below, with rights, times, and symbolic links.
- `photos/` with the slash means "the content of". Without it, you would get a directory `photos` inside.
- `--link-dest` needs a full path.

### What we build

| Command | Does |
| --- | --- |
| `backup.sh create SOURCE STORE` | Makes a new version |
| `backup.sh list STORE` | Shows all versions |
| `backup.sh verify STORE [VERSION]` | Reads all files again, and compares the checksums |
| `backup.sh restore STORE VERSION TARGET` | Copies one version back into a new directory |
| `backup.sh prune STORE KEEP` | Deletes old versions, except for the newest KEEP |

The name of a version is its time, for example `2026-12-24T020000`. For the newest one, you may also write `latest`.

And the list of what will go wrong, **before** the first line of code:

```cards
folder | The source is empty | The USB disk was not mounted. An empty backup must never look like a good one
bad | It stops in the middle | Half a version must not be in the list
lock | Two at the same time | Only one may write into the store
bell | The disk is full | The old versions stay untouched
eye | The copy is damaged | Somebody must read it, before you need it
star | Deleting goes wrong | Never the last one, never something that is not ours
```

## Why this matters

Every administrator can tell a story about a backup that existed and was useless. The tape was empty. The key was on the server that burned. The job had not run since May.

The difference is not the tool. It is three habits: **versions, another place, and a restore that somebody has practised**. This project builds the first and the third. For the second, there is one line at the end.

## Objectives

After this page you can:

- build a tool from many safe parts: lock, temporary directory, one step, checks
- explain hard links, and use them for backups
- prove that a backup can be read, and restore it
- delete old versions with several protections
- test the bad cases on purpose

## Prerequisites

- All pages of this part, from [Errors](/programming/bash/18-errors/) to [Scripts that run alone](/programming/bash/25-unattended/)

## Mental model

```mermaid
flowchart LR
  S["Source"] --> C{"Plausible?<br/>not empty, not<br/>half as large"}
  C -->|"no"| X["Stop, alarm"]
  C -->|"yes"| N[".new-...<br/>copy"]
  N --> H["Checksums"]
  H --> M["mv to its name:<br/>one step"]
  M --> L["Version in the list"]
```

A version has a name only when it is complete. Everything unfinished begins with `.new-`, and nobody takes it for a backup.

## Step 1: one version, in one step

```bash title="step1.sh"
#!/usr/bin/env bash
set -euo pipefail
source=${1%/} store=${2%/}
version=$(date +%Y-%m-%dT%H%M%S)

new=$(mktemp -d "$store/.new-XXXXXX")
trap 'rm -rf -- "$new"' EXIT
rsync -a -- "$source/" "$new/data/"
(cd "$new/data" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum) > "$new/SHA256SUMS"
mv -- "$new" "$store/$version"
trap - EXIT
echo "$version"
```

The last command of the next block shows the list of checksums. A line in it has 64 signs, two spaces and the name. We show only the first 12 signs and the name: `cut -c1-12,65-` keeps the signs 1 to 12, and everything from 65 on.

```bash
mkdir -p pics store1; echo "photo 1" > "pics/day one.jpg"; echo "photo 2" > pics/tom.jpg
./step1.sh pics store1 > /dev/null
ls store1/*; cut -c1-12,65- store1/*/SHA256SUMS
```

```text title="Example run"
SHA256SUMS
data
b5d503eff934  ./day one.jpg
270604b2f7ed  ./tom.jpg
```

- The name of the version is the time. In this form, the order of the alphabet is the order of time, so `ls` and `*` sort it for us.
- `SHA256SUMS`: for each file a **checksum**, a kind of fingerprint of the content. If one single bit changes, the fingerprint is completely different.
- The round brackets around `cd`: only the child process changes its directory.
- Before `mv`, we remove nothing. After it, the trap must not run any more, so `trap - EXIT`. (`$new` does not exist then, so it would do no harm. But the next reader should not have to think about it.)

## Step 2: is this plausible?

The most dangerous night is the one in which everything "works", and the source is an empty directory. So we ask before we copy:

```bash title="step2.sh"
#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
die() { echo "backup.sh: $*" >&2; exit 1; }

# plausible SOURCE STORE: stops if the source looks wrong
plausible() {
  local now last=0 versions
  now=$(find "$1" -type f -printf . | wc -c)
  (( now > 0 )) || die "$1 has no files. Is the disk mounted?"
  versions=("$2"/[0-9]*/)
  if (( ${#versions[@]} > 0 )); then
    last=$(wc -l < "${versions[-1]}SHA256SUMS")
  fi
  if (( now * 2 < last )) && [[ ${FORCE:-no} != yes ]]; then
    die "only $now files, last time $last. If this is right: FORCE=yes"
  fi
  echo "$now files, last time $last"
}
plausible "$1" "$2"
```

<!-- setup: sleep 1.1 -->

```bash
./step2.sh pics store1
mkdir -p nothing; ./step2.sh nothing store1
for i in 1 2 3 4 5; do echo "$i" > "pics/$i.jpg"; done; ./step1.sh pics store1 > /dev/null
rm pics/[1-5].jpg; ./step2.sh pics store1; FORCE=yes ./step2.sh pics store1
```

```text
2 files, last time 2
backup.sh: nothing has no files. Is the disk mounted?
backup.sh: only 2 files, last time 7. If this is right: FORCE=yes
2 files, last time 7
```

(`find -printf .` prints one dot per file, and `wc -c` counts the dots. This also works for names with a line break.)

## Step 3: can it be read?

A copy that nobody has ever read is only a hope. Reading means: compute all checksums again, and compare them with the list.

```bash title="step3.sh"
#!/usr/bin/env bash
# step3.sh VERSION: reads all files of a version again
set -euo pipefail
cd -- "$1/data"
listed=$(wc -l < ../SHA256SUMS)
there=$(find . -type f -printf . | wc -c)
if (( there != listed )); then
  echo "$there files, but $listed in the list"
  exit 1
fi
sha256sum -c --strict --quiet ../SHA256SUMS
echo "ok, $there files"
```

`sha256sum -c` (check) reads the list, and compares each file. `--quiet` leaves out the lines for good files. `--strict` makes a damaged line in the **list** an error, too. Without it, there is only a warning, and the file of this line is not checked at all. Let us be nasty, and change the copy in two ways:

```bash
all=(store1/*); v=${all[0]}
./step3.sh "$v"
echo "guest" > "$v/data/extra.jpg"
./step3.sh "$v"; echo "code $?"
rm "$v/data/extra.jpg"; echo "x" >> "$v/data/tom.jpg"
./step3.sh "$v"; echo "code $?"
```

```text
ok, 2 files
3 files, but 2 in the list
code 1
./tom.jpg: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
code 1
```

Why do we count first? `sha256sum -c` walks along its **list**. A file that is not in the list, it never sees. Only the number of files shows it.

## Step 4: get it back

Restoring is copying in the other direction, with two protections: never into something that exists, and never from a damaged version.

```bash title="step4.sh"
#!/usr/bin/env bash
# step4.sh VERSION TARGET: copies a version into a new directory
set -euo pipefail
version=$1 target=$2
[[ ! -e $target ]] || { echo "$target exists"; exit 1; }
./step3.sh "$version" || { echo "damaged, nothing restored"; exit 1; }
new=$(mktemp -d "$target.XXXXXX")
rsync -a -- "$version/data/" "$new/"
mv -- "$new" "$target"
echo "restored to $target"
```

You know the last lines from step 1: work under another name, and give it the right name in one step.

```bash
all=(store1/*)
./step4.sh "${all[0]}" back; echo "code $?"
./step4.sh "${all[1]}" back; echo "code $?"
./step4.sh "${all[1]}" back; echo "code $?"
```

```text
./tom.jpg: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
damaged, nothing restored
code 1
ok, 7 files
restored to back
code 0
back exists
code 1
```

The first version is the one that we have damaged. The second one is good. And the third try would write over it.

## Step 5: delete, but carefully

Now the most dangerous part. We take the sorted names, and delete from the front, until only KEEP are left:

```boxes
title Five versions, KEEP is 3: 5 minus 3 is 2, so the numbers 0 and 1 go
row versions[ ]
seg 12-01 | 0, deleted | red
seg 12-02 | 1, deleted | red
seg 12-03 | 2, stays | green
seg 12-04 | 3, stays | green
seg 12-05 | 4, stays | green
```

```bash title="step5.sh"
#!/usr/bin/env bash
# step5.sh STORE KEEP: deletes all but the newest KEEP versions
set -euo pipefail
shopt -s nullglob
store=$1 keep=$2
[[ $keep =~ ^[1-9][0-9]{0,4}$ ]] || { echo "KEEP must be 1 or more, not '$keep'"; exit 2; }
versions=("$store"/[0-9]*)
for (( i = 0; i < ${#versions[@]} - keep; i++ )); do
  name=${versions[i]##*/}
  echo "deleting $name"
  mv -- "$store/$name" "$store/.new-delete-$name"
  rm -rf -- "$store/.new-delete-$name"
done
```

```bash
mkdir -p store5/2026-12-0{1,2,3,4,5} store5/my-notes
./step5.sh store5 3
./step5.sh store5 3
./step5.sh store5 0; echo "code $?"
ls store5
```

```text
deleting 2026-12-01
deleting 2026-12-02
KEEP must be 1 or more, not '0'
code 2
2026-12-03
2026-12-04
2026-12-05
my-notes
```

- The second call has nothing to do: 3 minus 3 is 0, so the loop does not begin.
- `0` would delete everything. So it is refused.
- `my-notes` does not begin with a digit. It is not ours, so it is never touched.
- The `mv` before the `rm`: deleting 1,914 photos takes a while. If the power fails in the middle, half a version is left. With the name `.new-...`, nobody takes it for a good one.

`prune` counts only **complete** versions, but it does not read them. If the newest three are damaged, it deletes the last good one without a word. So verify first, and prune only after a "good". The script at the [end of this page](#break-fix-scenario) does it in this order.

## Step 6: the whole tool

You have built all the parts. Now they move into one house, each one into a function. This is the map. Look at it first, and keep it next to the long listing:

```tree
title Who calls whom in backup.sh
run main | looks at the first word, and calls one of the five
  box cmd_create | steps 1 and 2: plausible, copy, checksums, one mv
    lock lock | only one may write
  list cmd_list | one line for each version
  eye cmd_verify | step 3
  run cmd_restore | step 4. It calls cmd_verify first
  bad cmd_prune | step 5
    lock lock | the same one
gear load_versions | fills the array versions. Used by all five
question choose | turns "latest" into a real name, and checks the others
shield cleanup | the trap: deletes an unfinished .new-...
```

```bash title="backup.sh"
#!/usr/bin/env bash
# backup.sh: versions of a directory, with hard links and checksums
set -euo pipefail
shopt -s inherit_errexit nullglob
export LC_ALL=C.UTF-8
umask 077

usage() {
  cat <<'END'
Usage: backup.sh create  SOURCE STORE          make a new version
       backup.sh list    STORE                 show all versions
       backup.sh verify  STORE [VERSION]       read and check one version, or all
       backup.sh restore STORE VERSION TARGET  copy a version into a new directory
       backup.sh prune   STORE KEEP            delete all but the newest KEEP versions

FORCE=yes allows "create" although many files have disappeared.
VERSION may be "latest".
END
}
log() { printf 'backup.sh: %s\n' "$*" >&2; }
die() { log "$*"; exit 1; }
bad_usage() { log "$*"; usage >&2; exit 2; }

readonly NAME='[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9][0-9][0-9][0-9][0-9]'

# load_versions STORE: fills the array versions, the oldest first
load_versions() {
  local d
  [[ -d $1 ]] || die "no such store: $1"
  versions=()
  # shellcheck disable=SC2231  # NAME is a pattern on purpose
  for d in "$1"/$NAME; do versions+=("${d##*/}"); done
}

lock() {
  exec 9> "$1/.lock"
  flock -n 9 || { log "another backup.sh is working in $1"; exit 75; }
}

new=""
cleanup() { if [[ -n $new ]]; then rm -rf -- "$new"; fi; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

cmd_create() {
  (( $# == 2 )) || bad_usage "create needs SOURCE and STORE"
  local source=${1%/} store=${2%/} version now last=0 link=() old
  [[ -d $source ]] || die "no such directory: $source"
  source=$(realpath -- "$source")
  mkdir -p -- "$store"
  store=$(realpath -- "$store")
  lock "$store"
  for old in "$store"/.new-*; do rm -rf -- "$old"; done     # from a crash

  load_versions "$store"
  now=$(find "$source" -type f -printf . | wc -c)
  (( now > 0 )) || die "$source has no files. Is the disk mounted?"
  if (( ${#versions[@]} > 0 )); then
    last=$(wc -l < "$store/${versions[-1]}/SHA256SUMS")
    if (cd -- "$store/${versions[-1]}/data" && sha256sum -c --strict --quiet ../SHA256SUMS) >&2; then
      link=(--link-dest="$store/${versions[-1]}/data")
    else
      log "${versions[-1]} is DAMAGED. No links to it, this will be a full copy"
    fi
  fi
  if (( now * 2 < last )) && [[ ${FORCE:-no} != yes ]]; then
    die "only $now files, last time $last. If this is right: FORCE=yes"
  fi

  version=$(date +%Y-%m-%dT%H%M%S)
  [[ ! -e $store/$version ]] || die "$version exists already"
  new=$(mktemp -d "$store/.new-XXXXXX")
  rsync -a "${link[@]}" -- "$source/" "$new/data/" || die "copy failed, no new version"
  (cd -- "$new/data" && find . -type f -print0 | sort -z | xargs -0 -r sha256sum) \
    > "$new/SHA256SUMS" || die "checksums failed, no new version"
  sync -f "$new"
  mv -- "$new" "$store/$version"
  new=""
  log "$version: $now files"
  echo "$version"
}

cmd_list() {
  (( $# == 1 )) || bad_usage "list needs STORE"
  local v
  load_versions "${1%/}"
  for v in "${versions[@]}"; do
    printf '%s %6d files\n' "$v" "$(wc -l < "$1/$v/SHA256SUMS")"
  done
}

# choose STORE VERSION: sets chosen
choose() {
  load_versions "$1"
  (( ${#versions[@]} > 0 )) || die "no versions in $1"
  if [[ $2 == latest ]]; then
    chosen=${versions[-1]}
    return
  fi
  # shellcheck disable=SC2053  # comparison with a pattern on purpose
  [[ $2 == $NAME && -d $1/$2 ]] || die "no such version: $2"
  chosen=$2
}

cmd_verify() {
  (( $# == 1 || $# == 2 )) || bad_usage "verify needs STORE and maybe VERSION"
  local store=${1%/} v bad=0 there
  if (( $# == 2 )); then
    choose "$store" "$2"
    versions=("$chosen")
  else
    load_versions "$store"
    (( ${#versions[@]} > 0 )) || die "no versions in $store"
  fi
  for v in "${versions[@]}"; do
    there=$(find "$store/$v/data" -type f -printf . | wc -c)
    if (( there != $(wc -l < "$store/$v/SHA256SUMS") )); then
      log "$v: files are missing or were added"
      bad=1
    elif (cd -- "$store/$v/data" && sha256sum -c --strict --quiet ../SHA256SUMS) >&2; then
      log "$v: ok, $there files"
    else
      log "$v: DAMAGED"
      bad=1
    fi
  done
  return "$bad"
}

cmd_restore() {
  (( $# == 3 )) || bad_usage "restore needs STORE, VERSION and TARGET"
  local store=${1%/} target=${3%/}
  choose "$store" "$2"
  [[ ! -e $target ]] || die "$target exists. Restore only into a new directory"
  store=$(realpath -- "$store") target=$(realpath -m -- "$target")   # full paths, as in create
  cmd_verify "$store" "$chosen" || die "$chosen is damaged, nothing restored"
  new=$(mktemp -d "$target.XXXXXX")
  rsync -a -- "$store/$chosen/data/" "$new/" || die "restore failed"
  mv -- "$new" "$target"
  new=""
  log "$chosen is now in $target"
}

cmd_prune() {
  (( $# == 2 )) || bad_usage "prune needs STORE and KEEP"
  [[ $2 =~ ^[1-9][0-9]{0,4}$ ]] || bad_usage "KEEP must be 1 or more, not '$2'"
  local store=${1%/} i
  lock "$store"
  load_versions "$store"
  for (( i = 0; i < ${#versions[@]} - $2; i++ )); do
    log "deleting ${versions[i]}"
    # the marker first: a half deleted version must not look like a good one
    mv -- "$store/${versions[i]}" "$store/.new-delete-${versions[i]}"
    rm -rf -- "$store/.new-delete-${versions[i]}"
  done
}

main() {
  local name=${1:-}
  case $name in
    -h | --help) usage; exit 0 ;;
    create | list | verify | restore | prune) shift; "cmd_$name" "$@" ;;
    "") bad_usage "no command" ;;
    *) bad_usage "unknown command: $name" ;;
  esac
}
{
  main "$@"
  exit
}
```

It is the longest script of the course so far. Do not read it from the top to the bottom. Start at the end, in `main`, take one command, `list` for example, and follow it. Then take the next one.

Only these things were not in the five steps:

- **`source=$(realpath ...)`:** a full path always begins with `/`. `rsync` takes a name with a colon, such as `trip:rome`, for another computer. `/home/mira/trip:rome` it takes for a directory. `restore` does the same for the store and the target. (`-m` allows a path that does not exist yet.)
- **`NAME` without quotes:** `NAME` holds a pattern that describes a name of a version exactly: date, `T`, time. In the steps, we wrote the short `[0-9]*`. In `"$1"/$NAME`, the variable stands without quotes **on purpose**, because Bash should use its value as a pattern. This is the exception that you know from the page about quoting.
- **`"cmd_$name" "$@"`** in `main` builds the name of the function from the first word: `create` becomes `cmd_create`. This is safe, because the `case` before it lets only the five known words through.
- **`--link-dest`** is only used if there is a last version, **and if this version is still good**. So the option lives in the array `link`, which may be empty. Why the check? `rsync` compares only size and time. If a disk has damaged a file silently, both are still the same, and `rsync` would link the damaged file into the new version. We would then make a fresh checksum of the damaged content, and the fault would look "ok" for ever. The price: the last version is read once each night.
- **`sync -f "$new"`** waits until the data has really reached the disk. Only then does the version get its name.
- **`choose`** gives its result in the variable `chosen`, and `load_versions` in the array `versions`. (`$( )` would be a copy of the shell, and an array cannot come back from there.)

And some decisions that you should be able to explain:

- **`umask 077`:** a backup contains everything, also what others may not read. `rsync -a` keeps the rights of the files, but the directory of the version is closed.
- **`.new-*` is deleted at the start.** This is allowed only because we hold the lock. Nobody else can be working on it. (If only `backup.sh` is killed with `kill -9`, its `rsync` may still be writing. It has inherited the lock, and holds it until it is done. Here, this is exactly what we want.)
- **`verify` counts first.** `sha256sum -c` finds changed and missing files, but not files that were added.
- **`restore` never writes over something.** In a panic, people choose the wrong target. A new directory can be looked at in peace, and then moved.
- **`prune` renames before it deletes.** If it is stopped in the middle, there is no half version in the list, and the next `create` tidies up.

## Step 7: a week in the life of the backup

```bash title="week.sh"
#!/usr/bin/env bash
set -euo pipefail
# a fake date makes one second into one day
mkdir -p fake
cat > fake/date <<'END'
#!/usr/bin/env bash
echo "2026-12-$(cat "$DAY")T020000"
END
chmod +x fake/date
export DAY=$PWD/day PATH=$PWD/fake:$PATH

mkdir -p album
echo "grandmother" > "album/1961 opening.jpg"
echo "tom with a cup" > album/tom.jpg
for d in 21 22 23 24; do
  echo "$d" > day
  echo "photo of day $d" > "album/day $d.jpg"
  ./backup.sh create album store > /dev/null
done
```

```bash
./week.sh
./backup.sh list store
./backup.sh prune store 3
./backup.sh verify store
```

```text
backup.sh: 2026-12-21T020000: 3 files
backup.sh: 2026-12-22T020000: 4 files
backup.sh: 2026-12-23T020000: 5 files
backup.sh: 2026-12-24T020000: 6 files
2026-12-21T020000      3 files
2026-12-22T020000      4 files
2026-12-23T020000      5 files
2026-12-24T020000      6 files
backup.sh: deleting 2026-12-21T020000
backup.sh: 2026-12-22T020000: ok, 4 files
backup.sh: 2026-12-23T020000: ok, 5 files
backup.sh: 2026-12-24T020000: ok, 6 files
```

## Step 8: the day of the restore

This is the test that counts. Something has been destroyed. Get it back:

```bash
echo "oops" > "album/1961 opening.jpg"; rm album/tom.jpg
./backup.sh restore store latest album-back
diff -r album album-back
```

```text
backup.sh: 2026-12-24T020000: ok, 6 files
backup.sh: 2026-12-24T020000 is now in /home/mira/bash/album-back
diff -r "album/1961 opening.jpg" "album-back/1961 opening.jpg"
1c1
< oops
---
> grandmother
Only in album-back: tom.jpg
```

(`1c1`: line 1 was changed into line 1. `<` shows the left side, `album`, and `>` the right side, `album-back`.)

Only the two damaged files are different. Now play evil, and damage the backup itself. We do it as a dying disk does it, silently: the content changes, but the size and the time stay the same. (`stat -c %y` prints the time of the last change, and `touch -d` sets it back.)

```bash
f=store/2026-12-23T020000/data/tom.jpg
t=$(stat -c %y "$f"); echo "tom with a cat" > "$f"; touch -d "$t" "$f"
./backup.sh verify store; echo "code $?"
```

```text
./tom.jpg: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
backup.sh: 2026-12-22T020000: DAMAGED
./tom.jpg: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
backup.sh: 2026-12-23T020000: DAMAGED
./tom.jpg: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
backup.sh: 2026-12-24T020000: DAMAGED
code 1
```

Look closely: **all three** versions are damaged, although we changed only one file. This is the price of hard links: three labels, one content. Versions protect against mistakes in the source. They do not protect against damage to the store itself.

And the next night? First we put the restored album back in its place, then we play 25 December:

```bash
rm -r album; mv album-back album
echo 25 > day
DAY=$PWD/day PATH=$PWD/fake:$PATH ./backup.sh create album store
./backup.sh verify store latest
```

```text
./tom.jpg: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
backup.sh: 2026-12-24T020000 is DAMAGED. No links to it, this will be a full copy
backup.sh: 2026-12-25T020000: 6 files
2026-12-25T020000
backup.sh: 2026-12-25T020000: ok, 6 files
```

`create` has noticed that the last version is damaged, and has copied everything fresh from the source. So the newest version is good again. The three old ones stay damaged. This needs a person, and we come to it in step 9.

Therefore the old rule **3-2-1**: three copies, on two kinds of media, one of them in another place. The store itself must be copied, for example each night with `rsync -a --delete -H store/ other-server:/backup/`. (`-H` keeps hard links.) And one copy should be out of reach for the server itself, so that somebody who breaks in cannot delete it.

## Step 9: at night

With the wrapper from the last page. Four scripts belong to it: `job.sh` and `alarm.sh` from there, and from here `backup.sh` and the small `tidy.sh`, which you see below. The first two are already in `/usr/local/bin`: `job.sh`, and as `alarm.sh` the one that really reaches a person. (Do not copy the `alarm.sh` from `~/bash` over it. This is the test version, and it only writes into a file.) So copy the two new ones, and make the directories:

```bash norun
sudo install -m 755 backup.sh tidy.sh /usr/local/bin/
sudo install -d -o "$USER" /var/lib/jobs /backup /backup/photos
```

(`install` copies files and sets their rights in one go. With `-d`, it makes directories, and `-o` gives them to you. The jobs run in **your** `crontab`, so you must be allowed to write there.) In the table of `cron`, write the full paths, because `cron` may not search there:

```text title="Example run"
JOB_ALARM=/usr/local/bin/alarm.sh
17 2 * * *  /usr/local/bin/job.sh photos  /usr/local/bin/backup.sh create /srv/photos /backup/photos
17 5 * * 0  /usr/local/bin/job.sh tidy    /usr/local/bin/tidy.sh /backup/photos 30
```

Why is there no line for `prune`? Because it must never run alone. It would delete old versions, even if the new ones are damaged. So a small script does both, in the right order:

```bash title="tidy.sh"
#!/usr/bin/env bash
# tidy.sh STORE KEEP: checks all versions, and only if all are good, deletes the oldest ones
set -euo pipefail
export PATH=/usr/local/bin:/usr/bin:/bin
backup.sh verify "$1"
backup.sh prune "$1" "$2"
```

If `verify` finds a damaged version, `set -e` ends the script, nothing is deleted, and `job.sh` sends an alarm. The store grows until somebody looks at it. This is the better problem.

Each night a new version. On Sundays, everything is read, and only then all but the newest 30 are deleted. If something fails, there is an alarm. If nothing happens at all, because the computer is off, nobody here can call. For this, `too-old.sh` from the last page watches from **another** computer.

### The alarm came: a version is damaged

`tidy.sh` will now fail each Sunday, and the disk slowly fills. A person must do something. In this order:

1. **Look which files are bad.** `backup.sh verify /backup/photos` names each version, and each file that has changed. If it says `files are missing or were added`, go into the directory `data` of this version, and call `sha256sum -c --quiet ../SHA256SUMS`. It names the missing ones.
2. **Make sure that there is one good version.** `backup.sh create ...` by hand, then `backup.sh verify /backup/photos latest`. If the source is still fine, the worst is over.
3. **Ask why.** One damaged file is often the first sign of a dying disk. `sudo dmesg | grep -i error` shows complaints of the kernel, `sudo smartctl -H /dev/sda` asks the disk itself (package `smartmontools`). If it is the disk, first of all copy the store to another one.
4. **Stop the nightly copy to the second place.** This is important: its `--delete` removes there everything that disappears here. If you tidy up here first, the last good content is deleted there in the next night.
5. **Fetch the good content from the second place:** `rsync -a -H other-server:/backup/2026-12-22T020000 /backup/from-second/`, and check it with `sha256sum -c`, as in point 1. 3-2-1 was made for this day.
6. **Move the damaged versions out of the way**, do not delete them yet: `sudo mkdir -p /backup/damaged`, then `sudo mv /backup/photos/2026-12-22T020000 /backup/damaged/`. One bad photo does not make the other thousand worthless.
7. **Start `tidy.sh` by hand.** It must end with 0 now. Only when the good content is safe, switch the nightly copy on again.

And twice a year, somebody practises the restore with a stopwatch in the hand. How long does it take? This number is the answer to the question that your boss will ask on the bad day.

:::caution[An archive of nothing is a valid archive]
Many backups are not a directory, but a stream: `dump-the-database | gzip > db.gz`. If the first program fails and prints nothing, `gzip` packs the nothing. The result is a perfect archive of 20 bytes, and `gzip -t` (test) says that it is fine:

```bash
bash -c 'false | gzip > db.gz; echo "code $?"; wc -c < db.gz; gzip -t db.gz && echo "archive is fine"'
bash -c 'set -o pipefail; false | gzip > db.gz; echo "with pipefail: code $?"'
```

```text
code 0
20
archive is fine
with pipefail: code 1
```

So `gzip -t` answers "is the box closed?", not "is something in it?". Use `pipefail`, look at the size of the result, and compare it with yesterday, as in step 2.
:::

## The photos

Lena starts `restore` into an empty directory and compares. 1,914 photos, 0 differences. She writes the date on a piece of paper and puts it on the box.

"And what do we do with the disk?" asks Mira. "We keep it," says Lena. "It is copy number three."

## Exercises

**Recall**

1. What is a hard link, in one sentence?
2. Why does a version get its name only at the end?
3. What does the rule 3-2-1 say?

**Apply**

4. Add `backup.sh exec STORE VERSION FILE`: print one single file of a version, for example to look at it.
5. Add an option to leave out files: `--exclude '*.tmp'`, several times.
6. Write a Bats test: "a second `create` at the same time gives code 75 and no new version".

**Troubleshoot**

7. Every version needs the full space, although nothing changes. Name two possible reasons.
8. `create` says "only 12 files, last time 1914". What do you do first?
9. A restore gives all files back, but the web server cannot read them. Why?

**Design**

10. "Keep 7 daily, 4 weekly, 12 monthly versions." How would you build this?
11. A database is running while you copy its files. What is wrong with this backup?
12. When would you use a finished tool such as `restic` or `borg`, and not your own?

<details>
<summary>Solutions</summary>

1. A second name for the same content on the same file system.
2. A stop in the middle must not leave something that looks like a complete backup.
3. Three copies, two kinds of media, one in another place.
4. `choose "$store" "$2"; f=$store/$chosen/data/$3`, then check that the file exists and that `realpath` of it still begins with the directory of the version (otherwise `../../` leads outside), then `cat -- "$f"`.
5. An array `exclude=()`, in the loop of options `exclude+=(--exclude "$2")`, and `"${exclude[@]}"` for `rsync`. The counting must leave out the same files, but `find` has no `--exclude`. So fill a second array in the same loop, `not+=(! -name "$2")`, and count with `find "$source" -type f "${not[@]}" -printf .`. (This fits for simple patterns such as `*.tmp`. For whole directories, `find` needs `-prune`.)
6. Hold the lock in the test: `exec 9> "$store/.lock"; flock 9`, then `run -75 ./backup.sh create ...`, and compare the number of versions before and after. (The called script inherits your number 9. This does no harm: it opens its own 9 in its place, and this one is a new question to the lock.)
7. The store is on a file system without hard links (FAT on USB disks). Or the times or rights of the files change each day, so `rsync` thinks that they are new. Or `--link-dest` has a relative path.
8. Look at the source, not at the backup. Is the disk mounted? Did somebody move the photos? Never type `FORCE=yes` first.
9. The rights or the owner. Without root, `rsync` cannot restore other owners. Backups of a system must run as root, or the owners must be set after the restore.
10. Go through the names from the newest to the oldest. The first one of each day stays, until you have 7 days. The same with weeks and months. All others go. Write this decision as a function of its own that only gets names and prints names. Then you can test it without any files:

    ```bash title="keepers.sh"
    #!/usr/bin/env bash
    # keepers: reads names of versions, the oldest first, prints those that stay
    keepers() {
      local names i n day week month keep
      local -A days=() weeks=() months=()
      mapfile -t names
      for (( i = ${#names[@]} - 1; i >= 0; i-- )); do
        n=${names[i]} keep=no
        day=${n:0:10} month=${n:0:7} week=$(date -d "${n:0:10}" +%G-%V)
        if [[ ! -v days[$day] ]]     && (( ${#days[@]} < 7 ));    then days[$day]=1 keep=yes; fi
        if [[ ! -v weeks[$week] ]]   && (( ${#weeks[@]} < 4 ));   then weeks[$week]=1 keep=yes; fi
        if [[ ! -v months[$month] ]] && (( ${#months[@]} < 12 )); then months[$month]=1 keep=yes; fi
        if [[ $keep == yes ]]; then echo "$n"; fi
      done
    }
    # a test: one version for each day of 100 days
    for (( d = 99; d >= 0; d-- )); do date -d "2026-12-24 - $d days" +%FT020000; done | keepers
    ```

    ```bash
    ./keepers.sh
    ```

    ```text
    2026-12-24T020000
    2026-12-23T020000
    2026-12-22T020000
    2026-12-21T020000
    2026-12-20T020000
    2026-12-19T020000
    2026-12-18T020000
    2026-12-13T020000
    2026-12-06T020000
    2026-11-30T020000
    2026-10-31T020000
    2026-09-30T020000
    ```

    `%G-%V` is the year and the number of the week. The first seven lines are the days, then come the last days of older weeks, then the last days of older months.
11. The files change while they are copied. The beginning and the end do not fit together. Take the tool of the database (`pg_dump`, `pg_basebackup`), or a snapshot of the file system.
12. Nearly always, if you need encryption, a store in the cloud, or many computers. These tools are tested by thousands. But now you know what they do, and which questions to ask: versions, check, restore, deletion.

</details>

## Demo lab

Files are in
[`labs/programming/bash/26-backup`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/26-backup), on your computer `/labs/26-backup` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Build your own `~/bash/backup.sh`. Close this page above, except for the table of the five commands. These are the demands:

1. **`create SOURCE STORE`** makes the store if it does not exist, and a new version in it. The names of the versions may look as you like, but they must sort by time. Take the time only from the command `date`, and copy with `rsync`, without a full path: the check puts fakes in front of both, as in step 7.
2. Files that have not changed need no new space (hard links).
3. An empty source: a message, a code that is not 0, no new version.
4. If another one is working in the store: code 75, no new version.
5. A version is in the list only if it is complete. After a stop in the middle, the next `create` works.
6. **`list STORE`** prints one line for each version to the standard output, and nothing else.
7. **`verify STORE [VERSION]`**: code 0 if everything is good, otherwise another one.
8. **`restore STORE VERSION TARGET`**: `VERSION` may be `latest`. If TARGET exists, nothing is changed, and the code is not 0.
9. **`prune STORE KEEP`** keeps the newest KEEP. It refuses 0, and never touches directories that are not its versions.
10. If a file in the last version was damaged, the next `create` must not take it over, also if its size and its time are unchanged. The new version is good.
11. Check it: `bash /labs/26-backup/check.sh ~/bash/backup.sh`. Expected: `13 of 13 correct`.

The check also tries what nobody wants: an empty source, a stop in the middle, a second start at the same time, a damaged file, and `prune 0`.

## Break-fix scenario

Time limit: 20 minutes. This script ran for a year on another server.

```bash title="broken.sh"
#!/bin/bash
SRC=/mnt/usb/photos
DST=/backup
DAY=$(date +%u)
rm -rf $DST/$DAY
cp -r $SRC $DST/$DAY 2>/dev/null
find $DST -mtime +30 -exec rm -rf {} \;
echo "Backup OK" | mail -s "Backup OK" boss@cup.example
```

**What Lena reports:** "One week after the USB disk was removed, there were no photos left in the backup. And each day, a mail said `Backup OK`."

<details>
<summary>Solution</summary>

1. The number of the weekday means: seven versions, then the oldest one is overwritten. After a week without a source, all seven are empty.
2. It deletes the old one **before** the new one exists.
3. `2>/dev/null` hides that the source is missing, and nobody looks at the exit code of `cp`.
4. `find ... -mtime +30 -exec rm -rf` deletes by the date of the **files**. Old photos are old. It would delete exactly the most valuable ones, also in a version from yesterday. (`cp -r` sets new dates, so it was luck that this did not happen.)
5. The mail says "OK" in every case.

The repair is not a small change here, but the tool from this page:

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
source=${1:?usage: fixed.sh SOURCE STORE} store=${2:?usage: fixed.sh SOURCE STORE}
version=$(./backup.sh create "$source" "$store")
./backup.sh verify "$store" "$version"
./backup.sh prune "$store" 30
echo "Backup OK: $version"
```

```bash
mkdir -p usb; ./fixed.sh usb store2; echo "code $?"
```

```text
backup.sh: /home/mira/bash/usb has no files. Is the disk mounted?
code 1
```

A message "OK" that is only printed if everything really was.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does one single, daily overwritten copy not protect against?
- A broken disk
+ A mistake that you notice days later
- A stolen laptop
! The mistake was copied, too. You need versions.

? What do two hard links share?
+ The content
- The name
- The directory
! The content disappears only when the last name is gone.

? Type the option of `rsync` for links to the last copy.
= --link-dest
! With a full path.

? The source is empty. What must the tool do?
- Make an empty version
+ Stop with a message
- Delete the last version
! Mostly, a disk is not mounted.

? Why does the unfinished version have another name?
- It saves space
+ Nobody can take it for a complete one
- `rsync` demands it
! Only the last step, `mv`, makes it a version.

? What proves that a backup is good?
- The exit code of the copy
- The size
+ A restore that was compared
! The checksums are the second best proof.

? One file in the store gets damaged. Which versions are affected?
- Only the newest
+ All that share this content
- None, because of the links
! So the store itself needs a copy.

? What does a checksum tell you?
- How large the file is
+ Whether the content is still the same
- Who changed it
! One changed bit changes the whole sum.

? Why does `restore` refuse an existing target?
+ So that nothing is overwritten in a hurry
- `rsync` cannot do it
- To save time
! Look at it first, then move it.

? What must happen before `prune` deletes?
- The disk must be full
- Nothing
+ It must be sure that enough complete versions remain
! And it touches only names that it has made itself. It does not know whether they are readable. That is the job of `verify`.
```

## Common mistakes

- **The backup on the same disk.** It dies together with the original.
- **`rsync --delete` with a wrong or empty source.** It makes the target as empty as the source. `-n` first.
- **`rsync --delete data/* target`.** `--delete` works only inside of directories that you name. With the star, `rsync` gets single files, and what was deleted at the top of `data` stays in the target. Name the directory: `data/`.
- **`rsync a b` or `a/ b`?** The slash at the end of the source changes the result. Try it with `-n -v`.
- **Checking the backup on the day you need it.** Then it is not a check any more, but a verdict.

## In production

- **RPO and RTO** are the two numbers in every contract. RPO, the Recovery Point Objective: how much data may be lost (the time between two backups). RTO, the Recovery Time Objective: how long may the restore take.
- **Object stores** in the cloud have versions and "object lock": nobody, not even the administrator, can delete a version before its time is over.
- **Alarms** on the age and on the size: a backup that is suddenly 90 percent smaller is an incident.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Go: disk report](/programming/go/15-project-disk-report/) | It also meets hard links: a file with two names must be counted only once |
| [Python: other programs](/programming/python/23-other-programs/) | A larger tool of this kind would call `rsync` from Python |

## Oral questions

1. *How would you make a backup of a directory with a script?* Strong answer: versions, new name first, checks before, checksums, one step, lock, alarm. ([What we build](#what-we-build))
2. *What are hard links good for here, and where is their limit?* Strong answer: space, deleting is only removing names; damage hits all. ([Many versions](#many-versions-little-space), [Step 8](#step-8-the-day-of-the-restore))
3. *How do you know that a backup works?* Strong answer: restore and compare, regularly, with a stopwatch; verify in between. ([Step 8](#step-8-the-day-of-the-restore))
4. *Which protections does your deletion have?* Strong answer: own names only, at least one stays, lock, rename first. ([Step 5](#step-5-delete-but-carefully))
5. *What is 3-2-1?* Strong answer: and why "another place" and "out of reach". ([Step 8](#step-8-the-day-of-the-restore))

## Cheat sheet

| Task | How |
| --- | --- |
| Copy with everything | `rsync -a source/ target/` |
| Only show | `rsync -a -n -v ...` |
| Version with links | `rsync -a --link-dest="$last" source/ "$new/"` |
| Checksums | `find . -type f -print0 \| sort -z \| xargs -0 -r sha256sum > SUMS` |
| Check them | `sha256sum -c --quiet SUMS` |
| Compare directories | `diff -r a b` |
| Number of names of a file | `stat -c %h file` |
| Cost of each version | `du -sh store/*` |
| Copy the store itself | `rsync -a -H --delete store/ host:/store/` |

## Primary sources

- `man rsync` (`--link-dest`), `man 7 inode`, `man sha256sum`
- [restic](https://restic.readthedocs.io/) and [BorgBackup](https://borgbackup.readthedocs.io/), two finished tools with the same ideas

```next
A tool that others can trust with their photos. This is the end of the second third.
From here, we go down, into the engine room. You use `$( )`, quotes and wildcards every day. But in which order does Bash work on them? There is a list with seven steps, and nearly every riddle of this course is an effect of it.
/programming/bash/27-expansion/ | How Bash reads a line
```
