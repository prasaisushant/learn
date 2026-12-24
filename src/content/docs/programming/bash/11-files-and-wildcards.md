---
title: Files and wildcards
description: What the star sees and what it does not, extended patterns, whole trees, find in scripts, and how to handle any file name safely.
sidebar:
  label: Files and wildcards
  order: 11
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 75 minutes with the lab.*

```story
Lena moves the web shop to a new server. "I copied everything," she says, "`cp shop/* backup/`." The shop starts, and it cannot find its database.
The settings are in `.env`. A name with a dot in front. The star walked past it without a word.
"What is a star good for," asks Lena, "if it does not see everything?" It sees exactly what it was told to see. You only have to know its rules.
```

```guess
? Who replaces `*.csv` in the command `ls *.csv`?
- `ls`, it looks for files that fit
+ Bash, before `ls` starts
- The kernel
! `ls` gets a finished list of names. It never sees the star. This is why the star works with every command, also with your own scripts.
```

## The basics first

### Signs that stand for something

```bash title="make-files.sh"
#!/usr/bin/env bash
rm -rf shop              # the practice directory of an earlier page
mkdir -p shop/img && cd shop
touch week1.csv week2.csv week10.csv notes.txt "price list.txt" .env img/cup.png
```

```bash
./make-files.sh
cd shop
echo week*
echo week?.csv
echo week[12].csv
echo *.txt
echo *
cd ~/bash
```

```text
week1.csv week10.csv week2.csv
week1.csv week2.csv
week1.csv week2.csv
notes.txt price list.txt
img notes.txt price list.txt week1.csv week10.csv week2.csv
```

| Sign | Stands for |
| --- | --- |
| `*` | Any text, also nothing |
| `?` | Exactly one character |
| `[12]`, `[a-z]` | One of these characters |
| `[!12]` | One character, but none of these |

These patterns are called **globs**. Three things to notice in the output:

1. `week?.csv` does not find `week10.csv`. There are two characters.
2. The order is that of the alphabet, not that of the numbers: `week1`, `week10`, `week2`.
3. The last line does not show `.env`. **A star does not see names that begin with a dot.**

```scene
title Bash replaces the pattern before the command starts
b person 0,0.6 "Bash" "cp shop/* backup/"
d folder 50,0.6 "shop" "the directory"
c gear 100,0.6 "cp" "a program"
step Bash sees the star, and reads the directory. | b>d "which names?" blue | hi d
step It gets the names, without the hidden ones, and sorts them. | d>b "img, notes.txt, ..." green | hi b
step Then it starts `cp` with a list of names. `cp` knows nothing about a star. | b>c "6 names" green | hi c
```

### Test a pattern before you use it

Put `echo` or `ls -d` in front. This costs two seconds, and it has saved many evenings:

```bash
cd shop
ls -d *.csv
cd ~/bash
```

```text
week1.csv
week10.csv
week2.csv
```

`-d` means: show the names themselves, and not the content of directories.

### Braces are not wildcards

```bash
echo shop/{a,b,c}.txt
echo week{1..3}.csv
echo menu.txt{,.bak}
```

```text
shop/a.txt shop/b.txt shop/c.txt
week1.csv week2.csv week3.csv
menu.txt menu.txt.bak
```

Curly brackets **write out** a list. They do not look at files. Bash did not ask whether one of these files exists. The last form is a well-known trick: `cp menu.txt{,.bak}` becomes `cp menu.txt menu.txt.bak`.

:::tip[First visit?]
`*`, `?`, `[ ]`, the hidden files, `nullglob`, and `find ... -print0` with `mapfile`. Extended patterns are comfortable, and you will find them again when you need them.
:::

## Why this matters

A cleaning job contained `cd /var/spool/cup; rm -f *`. One day, somebody created a file with the name `-r` in this directory, by accident. The star turned it into an argument, and `rm` read it as an **option**. From this moment on, the job deleted the subdirectories as well.

File names come from people, from other programs, and from the internet. For your script, they are foreign data. Treat them like it.

## Objectives

After this page you can:

- write patterns, and predict what they find
- handle hidden files, no hits and strange names
- use extended patterns and `**`
- decide between a glob and `find`
- hand over any file name safely, also with line breaks

## Prerequisites

- [Loops](/programming/bash/07-loops/) and [Quoting](/programming/bash/03-quoting/)

## Mental model

```mermaid
flowchart TB
  P["Pattern without quotes"] --> R["Bash reads the directory"]
  R --> H{"Any hits?"}
  H -->|Yes| L["A sorted list, each name one word"]
  H -->|"No, normal"| S["The pattern itself stays"]
  H -->|"No, nullglob"| N["Nothing"]
  H -->|"No, failglob"| E["An error, the command does not run"]
```

A glob is a **question to the directory**, asked by Bash at the moment when the line runs. The names in the answer are not cut again, whatever they contain. This makes it the safest way to get names.

## In depth

### No hit

You know this from the loops: without a hit, the pattern stays as a text. There are two switches, and `shopt -s NAME` turns them on:

```bash title="nohit.sh"
#!/usr/bin/env bash
cd shop || exit 1
echo "normal:   " *.pdf
shopt -s nullglob
echo "nullglob: " *.pdf
shopt -u nullglob
shopt -s failglob
echo "failglob: " *.pdf
echo "next line"
```

```bash
./nohit.sh
```

```text
normal:    *.pdf
nullglob: 
./nohit.sh: line 8: no match: *.pdf
next line
```

- `nullglob` is right for loops and arrays. (`shopt -u` turns a switch off.)
- `failglob` stops the command. This is right for `cp *.pdf target/`.

Be careful with `nullglob` in front of ordinary commands: `ls *.pdf` becomes `ls`, and lists **everything**. `cat *.pdf` becomes `cat`, and waits for the keyboard.

### Hidden files

```bash title="dot.sh"
#!/usr/bin/env bash
cd shop || exit 1
echo "1:" .[!.]*
shopt -s dotglob
echo "2:" *
```

```bash
./dot.sh
```

```text
1: .env
2: .env img notes.txt price list.txt week1.csv week10.csv week2.csv
```

Read the first pattern aloud: a dot, then **one character that is not a dot** (`[!.]`), then anything. So it finds `.env`, but not `.` and `..`.

`dotglob` lets the star see hidden names too, but never `.` and `..`, which mean "this directory" and "the one above". To copy a directory completely, you do not need a star at all: `cp -a shop/. backup/`. The dot means "the content of", with everything. This is the answer to Lena's problem.

### The order

Since Bash 5.3, the variable `GLOBSORT` chooses the order:

```bash
cd shop
echo week*
GLOBSORT=-name
echo week*
unset GLOBSORT
cd ~/bash
```

```text
week1.csv week10.csv week2.csv
week2.csv week10.csv week1.csv
```

`-name` is the name, backwards. Other values are `size` and `mtime` (the time of the last change), with a `-` in front for the largest or newest first.

There is also `numeric`, but it is only for names that consist of digits. It does not help with `week10`. There, use `sort -V` ("version sort"), which understands numbers inside a text:

```bash
cd shop
printf '%s\n' week*.csv | sort -V
cd ~/bash
```

```text
week1.csv
week2.csv
week10.csv
```

Other values of `GLOBSORT` are `size`, `mtime` (time of the last change), and with a minus in front the opposite order. `GLOBSORT=-mtime` puts the newest file first. In an older Bash, the variable does nothing.

### Extended patterns

`shopt -s extglob` adds five forms. A list inside is separated by `|`:

| Form | Fits |
| --- | --- |
| `?(a\|b)` | Nothing, or one of them |
| `*(a\|b)` | Any number, also zero |
| `+(a\|b)` | One or more |
| `@(a\|b)` | Exactly one of them |
| `!(a\|b)` | Everything **except** these |

```bash title="ext.sh"
#!/usr/bin/env bash
shopt -s extglob
cd shop || exit 1
echo "1:" !(*.csv)
echo "2:" @(notes|week1).*
echo "3:" week+([0-9]).csv
```

```bash
./ext.sh
```

```text
1: img notes.txt price list.txt
2: notes.txt week1.csv
3: week1.csv week10.csv week2.csv
```

The line with `shopt` must stand **above** the first use, on a line of its own, because Bash must know these signs when it reads the line. Inside `[[ ... == ... ]]`, they work without the switch.

### Whole trees: `**`

```bash title="tree.sh"
#!/usr/bin/env bash
shopt -s globstar nullglob
for f in shop/**/*.png shop/**/*.txt; do
  echo "$f"
done
```

```bash
./tree.sh
```

```text
shop/img/cup.png
shop/notes.txt
shop/price list.txt
```

With `globstar`, `**` goes through all subdirectories. (Without the switch, `**` is only a `*`.) It is good for small trees. For large ones, and for questions about size or age, there is `find`.

### `find` in scripts

A glob asks for **names**. `find` can ask for everything else:

```bash title="find1.sh"
#!/usr/bin/env bash
find shop -type f -name '*.csv' | sort
echo "--"
find shop -maxdepth 1 -type f ! -name '.*' -size -1024c | sort
echo "--"
find shop -type f -mtime +30 | wc -l
```

```bash
./find1.sh
```

```text
shop/week1.csv
shop/week10.csv
shop/week2.csv
--
shop/notes.txt
shop/price list.txt
shop/week1.csv
shop/week10.csv
shop/week2.csv
--
0
```

| Part | Meaning |
| --- | --- |
| `shop` | Where to begin. It goes into all subdirectories |
| `-type f`, `-type d` | Only files, only directories |
| `-name '*.csv'` | The name fits. **In quotes**, otherwise Bash replaces the star first |
| `-maxdepth 1` | Not into subdirectories |
| `!` | Not |
| `-size +100M`, `-empty` | Larger than 100 MB, empty |
| `-size -1024c` | Smaller than 1024 bytes (`c` stands for characters) |
| `-mtime +30`, `-newer FILE` | Changed more than 30 days ago (it counts full days, so at least 31), changed later than this file |

Before a number, `+` means "more than", `-` means "less than", and nothing means "exactly".

Be careful with small sizes. `find` rounds up to whole units first. A file with 300 bytes counts as 1 `k`, so `-size -1k` ("less than one") finds only **empty** files. For small sizes, count in bytes with `c`.

More about it is on the page [find, grep and text tools](/linux/19-text-tools/#find-which-files).

`find` can also do something with each file:

```bash
find shop -name 'week*' -exec ls {} +
```

```text
shop/week1.csv
shop/week10.csv
shop/week2.csv
```

`{}` stands for the names, and `+` puts as many as possible into one call. With `\;` instead, the command is started once per file. Names with spaces are no problem here, because no shell cuts them.

If you delete whole **directories** this way, `find` complains: `find . -name cache -exec rm -rf {} \;` removes `cache`, then wants to look into it, and says `No such file or directory`. Put `-prune` before `-exec`. It means "do not go into this one": `find . -name cache -prune -exec rm -rf {} \;`.

### Any name at all

How do you get the names from `find` into your script? A file name may contain a **line break**. So "one name per line" is not safe. The only character that is never in a name is the zero byte. `-print0` puts it after each name, and Bash can read it:

```boxes
title Two files. How many names does the reader see?
row Line breaks
seg notes.txt | name 1 | blue | 2
seg two | name 2? | red
seg lines.txt | name 3? | red | 2
row Zero bytes
seg notes.txt | name 1 | blue | 2
seg two (line break) lines.txt | name 2, whole | green | 3
```

```bash title="null.sh"
#!/usr/bin/env bash
touch $'shop/two\nlines.txt'
mapfile -d '' -t files < <(find shop -name '*.txt' -print0 | sort -z)
echo "${#files[@]} files"
for f in "${files[@]}"; do
  echo "${f@Q}"
done
```

```bash
./null.sh
```

```text
3 files
'shop/notes.txt'
'shop/price list.txt'
$'shop/two\nlines.txt'
```

- `mapfile` reads into an **array**, `-d ''` says that a zero byte ends each entry, and `-t` removes this end. The next but one page explains arrays.
- `sort -z`, `xargs -0`, `grep -z` and `read -d ''` understand the zero byte, too.
- `$'...\n...'` creates the nasty name for the test.

Is such a name realistic? By accident, hardly. By intent, yes: it is a known attack.

### Names that begin with a minus

There are two protections, and both are good:

```bash title="minus.sh"
#!/usr/bin/env bash
mkdir -p odd && cd odd
touch -- -l b
echo "wrong:"; ls *
echo "right:"; ls -- *
echo "right:"; ls ./*
```

```bash
./minus.sh
```

```text title="Example run"
wrong:
-rw-rw-rw- 1 mira mira 0 Dec 24 10:16 b
right:
-l
b
right:
./-l
./b
```

In the first call, the file `-l` became an option: `ls` printed the long form for `b`, and never mentioned the file `-l`. With `--` or `./` it is only a name.

### Never read the output of `ls`

`ls` is made for eyes. It cuts, aligns and replaces characters. For scripts:

| Instead of | Take |
| --- | --- |
| `for f in $(ls)` | `for f in *` |
| `ls \| wc -l` | `files=(*); echo "${#files[@]}"` |
| `ls -t \| head -n 1` (newest file) | `find . -maxdepth 1 -type f -printf '%T@ %p\0' \| sort -zrn \| head -zn 1`, or a loop with `-nt` |
| Size from `ls -l` | `stat -c %s FILE`. The time of the last change, in seconds since 1970: `stat -c %Y FILE` |

The long line for the newest file, piece by piece: `-printf` prints what you choose for each file, `%T@` is its time as a number, `%p` its path, and `\0` a zero byte. Then `sort` with `-z` (zero bytes), `-r` (largest first) and `-n` (as numbers), and `head -z -n 1` lets one entry through. The loop is longer, and easier to read:

```bash title="newest.sh"
#!/usr/bin/env bash
newest=""
for f in shop/*; do
  if [[ -f $f && ( -z $newest || $f -nt $newest ) ]]; then newest=$f; fi
done
echo "$newest"
```

```bash
touch shop/week2.csv
./newest.sh
```

```text
shop/week2.csv
```

## Worked example

**Problem:** delete reports that are older than 30 days. The directory comes as an argument. It must never delete anything else.

1. **Which question?** Age. So `find`, not a glob.
2. **What must be true before?** The argument is there, and it is a directory. The pattern is narrow: `*.csv`, only files, not in subdirectories.
3. **First only show.** Deleting comes with an explicit option.

   ```bash title="tidy.sh"
   #!/usr/bin/env bash
   set -u
   dir=${1:?Usage: tidy.sh DIRECTORY [--delete]}
   mode=${2:-}
   [[ -d $dir ]] || { echo "not a directory: $dir" >&2; exit 1; }

   [[ $dir == /* ]] || dir=./$dir          # a name such as -old is no option then
   mapfile -d '' -t old < <(find "$dir" -maxdepth 1 -type f -name '*.csv' -mtime +30 -print0)

   for f in "${old[@]}"; do
     if [[ $mode == --delete ]]; then
       rm -- "$f" && echo "deleted ${f@Q}"
     else
       echo "would delete ${f@Q}"
     fi
   done
   echo "${#old[@]} old files" >&2
   ```

4. **Test with an old file.** `touch -d` sets the time of a file:

   ```bash
   mkdir -p r
   touch -d '40 days ago' "r/old one.csv" r/old.txt
   touch r/new.csv
   ./tidy.sh r
   ./tidy.sh r --delete
   ls r
   ```

   ```text
   would delete './r/old one.csv'
   1 old files
   deleted './r/old one.csv'
   1 old files
   new.csv
   old.txt
   ```

5. **Why not `find ... -delete`?** It is right, and shorter. But here we want to see the same list first, and to print each name. A person who sees "would delete" believes the script more.

## Demo lab

Files are in
[`labs/programming/bash/11-files`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/11-files), on your computer `/labs/11-files` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/sortfiles.sh DIRECTORY`. It sorts the files of a directory into subdirectories by their extension.

1. `photo.JPG` goes into `jpg/`, `menu.txt` into `txt/`. The directory has lower case letters.
2. Files without an extension go into `other/`. Hidden files stay where they are.
3. Subdirectories, and what is in them, are not touched.
4. Names may contain spaces, line breaks, and a minus at the beginning.
5. An existing file is never overwritten. In this case, print `exists: NAME` to the error channel, leave the file where it is, and end with 1.
6. An empty directory is fine: code 0, no message.
7. Check it: `bash /labs/11-files/check.sh ~/bash/sortfiles.sh`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```bash title="sortfiles.sh"
#!/usr/bin/env bash
set -u
shopt -s nullglob
dir=${1:?Usage: sortfiles.sh DIRECTORY}
[[ -d $dir ]] || { echo "not a directory: $dir" >&2; exit 2; }

failed=0
for f in "$dir"/*; do
  [[ -f $f ]] || continue
  name=${f##*/}
  if [[ $name == *.* ]]; then
    ext=${name##*.}
    ext=${ext,,}
    [[ -n $ext ]] || ext="other"          # a name that ends with a dot
  else
    ext="other"
  fi
  if [[ -e $dir/$ext/$name ]]; then
    echo "exists: $name" >&2
    failed=1
    continue
  fi
  mkdir -p -- "$dir/$ext" && mv -- "$f" "$dir/$ext/$name" || failed=1
done
exit "$failed"
```

Why the complete name as the target, and not only the directory? If `archive` does not exist, `mv a.txt archive` does not complain. It **renames** the file to `archive`, and the next `mv` overwrites it. With the complete name, or with a slash at the end (`mv a.txt archive/`), you get an error instead.

The list of the loop is made once, at the beginning. So the new subdirectories do not disturb it.

</details>

## Exercises

**Recall**

1. Which files does `*` not find?
2. What is the difference between `{a,b}` and `[ab]`?
3. Which character can never be in a file name, except `/`?

**Apply**

4. Write a pattern for `log-2026-01.txt` to `log-2026-12.txt`, which does not find `log-2026-old.txt`.
5. Count all files (not directories) below `/etc` that you may see.
6. Copy a directory completely, with hidden files, into another one.

**Troubleshoot**

7. `find . -name *.txt` works on Monday, and says `paths must precede expression` on Tuesday. What has changed?
8. `rm *` says `Argument list too long`. Who says this, and what do you do?
9. After `shopt -s nullglob`, `cat *.log` hangs. Why?

**Design**

10. You must process 200,000 files in one directory. Glob or `find`? What do you think about?
11. A colleague writes `ls | grep csv | while read f`. Name three problems.
12. How do you protect a cleaning script against a wrong directory?

<details>
<summary>Solutions</summary>

1. Those whose name begins with a dot.
2. `{a,b}` writes two words, whether files exist or not. `[ab]` is one character in the name of an existing file.
3. The zero byte.
4. `log-2026-[01][0-9].txt`
5. `find /etc -type f 2>/dev/null | wc -l`. (Exact also for names with line breaks: `find /etc -type f -printf x 2>/dev/null | wc -c`, one `x` for each file.)
6. `cp -a shop/. backup/`
7. On Tuesday, there is more than one `.txt` in the current directory. Bash replaced the star before `find` began. Put it in quotes: `'*.txt'`.
8. The kernel, when Bash tries to start the program with too many names. `find . -maxdepth 1 -type f ! -name '.*' -delete` (without `! -name '.*'`, it would also delete the hidden files, which `rm *` leaves alone), or `printf '%s\0' * | xargs -0 rm --`. `printf` is a builtin, so the limit does not exist for it.
9. There is no log file. The pattern becomes nothing, and `cat` without arguments waits for the keyboard.
10. A glob in a loop works: the list is made in memory, and no program gets it as arguments. `find -exec ... +` or `-print0` with `xargs` avoids starting one program for each file, and this is what costs the time.
11. `csv` also fits `csv-notes.txt`. Spaces at the ends and backslashes are lost (`read` without `-r` and `IFS=`). Names with line breaks fall apart. Take `for f in *.csv`.
12. A check with `${dir:?}`, a fixed beginning (`[[ $dir == /srv/cup/* ]]`), a narrow pattern, `-maxdepth`, `-type f`, and "only show" as the normal case.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` counts the photos of a directory tree and lists large ones.

```bash title="broken.sh"
#!/usr/bin/env bash
dir=$1
count=0
for f in $(find $dir -name *.png); do
  count=$(( count + 1 ))
done
echo "$count photos"
echo "In all directories:" $dir/**/*.png
for f in $dir/*.jpg; do
  echo "Size of $f: $(ls -l $f | cut -d' ' -f5)"
done
```

**What Lena reports:** "For `My photos` it finds nothing. For `photos`, it counts `cup of tea.png` as three. And without any jpg, there is an error from `ls`."

<details>
<summary>Solution</summary>

1. `$dir` needs quotes, everywhere.
2. `*.png` after `-name` needs quotes, or Bash replaces it.
3. `$(find ...)` is cut at the spaces. Use `mapfile -d ''` with `-print0`.
4. `**` works only with `globstar`.
5. The loop over `*.jpg` runs once, without a file. `nullglob`.
6. The size comes from `stat -c %s`, not from the picture that `ls` paints. `cut` with one space as the border counts wrong as soon as `ls` puts several spaces between the columns.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
shopt -s nullglob globstar
dir=${1:?Usage: fixed.sh DIRECTORY}
mapfile -d '' -t photos < <(find "$dir" -type f -name '*.png' -print0)
echo "${#photos[@]} photos"
echo "In all directories:"
printf '  %s\n' "$dir"/**/*.png
for f in "$dir"/*.jpg; do
  echo "Size of $f: $(stat -c %s -- "$f")"
done
```

```bash
mkdir -p "My photos/2026"
touch "My photos/cup of tea.png" "My photos/2026/door.png"
printf 'abc' > "My photos/bar.jpg"
./fixed.sh "My photos"
```

```text
2 photos
In all directories:
  My photos/2026/door.png
  My photos/cup of tea.png
Size of My photos/bar.jpg: 3
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which file does `*` not find?
- `a b.txt`
+ `.env`
- `-r`
! Names with a dot at the beginning are hidden from it.

? Who replaces the star in `cp *.txt x/`?
+ Bash
- `cp`
- The file system
! `cp` gets a finished list.

? Which pattern finds `week1.csv` but not `week10.csv`?
- `week*.csv`
+ `week?.csv`
- `week[!0-9].csv`
! `?` is exactly one character.

? What does `echo {1..3}.txt` print if there are no files?
+ `1.txt 2.txt 3.txt`
- `{1..3}.txt`
- Nothing
! Braces write a list. They do not look at files.

? Type the switch, after `shopt -s`, that turns a pattern without hits into nothing.
= nullglob
! `failglob` would make it an error.

? Why do you write `-name '*.csv'` with quotes?
- `find` requires it
+ Otherwise Bash replaces the star before `find` starts
- For names with spaces
! It works without quotes only as long as no file fits here.

? Which separator is safe for every file name?
- The line break
- The tab
+ The zero byte
! It is the only character, besides `/`, that cannot be in a name.

? What does `cp -a shop/. backup/` do?
+ It copies the whole content, also hidden files
- It copies only hidden files
- It copies the directory `shop` into `backup`
! The dot stands for "the content of this directory".

? A file is called `-l`. Which call is safe?
- `ls *`
+ `ls -- *`
- `ls "*"`
! `./*` is good, too.

? Type the option of `find` that puts a zero byte after each name.
= -print0
! It fits together with `mapfile -d ''` and `xargs -0`.
```

## Common mistakes

- **`rm $dir/*` with an empty `dir`.** You know the cure: `${dir:?}`.
- **A space in the wrong place:** `rm *.txt` against `rm * .txt`. The second one deletes everything. Look first with `ls`.
- **`shopt -s nullglob` for the whole script**, and then `ls *.log`. Think of both cases.
- **Counting on the order** of `find`. It is that of the file system, so any. Use `sort -z`.

## In production

- **Log directories** can hold hundreds of thousands of files. `ls` is slow there, because it sorts. `find -maxdepth 1` begins to print at once.
- **`.dockerignore` and `.gitignore`** use similar patterns, but with rules of their own. `**` works there without a switch.
- **`find / ...` in containers and on servers with network disks** goes into everything. `-xdev` keeps it on one file system.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: files and paths](/programming/python/09-files-and-paths/) | `Path("shop").glob("*.csv")`. No list of arguments, no cutting, and hidden files are found |
| [Go: project disk report](/programming/go/15-project-disk-report/) | `filepath.WalkDir` goes through a tree, and you decide for each entry |

## Oral questions

1. *What happens with `*.log` before the command starts?* Strong answer: Bash replaces it, sorted, without hidden names; and the three behaviours without a hit. ([No hit](#no-hit))
2. *How do you go safely over all files that `find` finds?* Strong answer: `-exec {} +`, or `-print0` with `mapfile -d ''` or `xargs -0`, and why not lines. ([Any name at all](#any-name-at-all))
3. *Glob or `find`?* Strong answer: names in one directory against age, size, depth, large trees. ([`find` in scripts](#find-in-scripts))
4. *How can a file name become an option?* Strong answer: `-r`, the star, `--` and `./`. ([Names that begin with a minus](#names-that-begin-with-a-minus))
5. *Why should a script not read the output of `ls`?* Strong answer: spaces, line breaks, form for people; the replacements. ([Never read the output of `ls`](#never-read-the-output-of-ls))

## Cheat sheet

| Task | How |
| --- | --- |
| Any text, one character, one of | `*`, `?`, `[abc]`, `[!abc]` |
| No hit gives nothing, an error | `shopt -s nullglob`, `shopt -s failglob` |
| Hidden files too | `shopt -s dotglob` |
| Whole tree | `shopt -s globstar`, `**/*.txt` |
| Everything except | `shopt -s extglob`, `!(*.txt)` |
| Write a list | `{a,b}`, `{1..5}`, `file{,.bak}` |
| Copy completely | `cp -a dir/. target/` |
| By age, size | `find DIR -type f -mtime +30 -size +10M` |
| With each hit | `find ... -exec cmd {} +` |
| Safely into an array | `mapfile -d '' -t a < <(find ... -print0)` |
| Size, time | `stat -c %s f`, `stat -c %Y f` |

## Primary sources

- [Bash manual: Filename expansion](https://www.gnu.org/software/bash/manual/bash.html#Filename-Expansion)
- [Bash manual: Pattern matching](https://www.gnu.org/software/bash/manual/bash.html#Pattern-Matching)
- [Bash manual: Brace expansion](https://www.gnu.org/software/bash/manual/bash.html#Brace-Expansion)
- `man find`, `man 7 glob`

```next
The star obeys you, and no file name can surprise you any more, not even one with a line break.
The supplier sends order numbers such as `BC-2026-0417`. Sometimes, somebody types `BC-2026-O417`, with the letter O. The order goes to nobody. How do you describe to a machine what a right number looks like?
/programming/bash/12-patterns/ | Regular expressions
```
