---
title: Working with text
description: Cut, replace, measure and change texts inside Bash, without starting another program, with the forms of parameter expansion.
sidebar:
  label: Working with text
  order: 10
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 75 minutes with the lab.*

```story
"What does this line do?" Lena points at line 25 of `friday.sh`: `${least#*$'\t'}`.
It looks as if a cat had walked over the keyboard. But it consists of only four parts, and each one is simple.
After this page you read it aloud: "the value of `least`, but without everything up to the first tab". And you will cut texts yourself, in one hundredth of the time that you needed before.
```

```guess
? `f=menu.txt`. What does `${f%.txt}` give?
+ `menu`
- `.txt`
- `menu.txt`, unchanged
! `%` cuts away at the end. Read it as: "`f`, without `.txt` at the end". The variable itself stays as it is.
```

## The basics first

### Scissors for the front and the back

Think of a paper strip with a text on it. `#` cuts at the **front**, `%` cuts at the **back**. (On an American keyboard, `#` is left of `$`, and `%` is right of it. This is how people remember it.)

```bash title="cut1.sh"
#!/usr/bin/env bash
file="report-harbour.csv"
echo "${file#report-}"
echo "${file%.csv}"
name=${file#report-}
name=${name%.csv}
echo "$name"
```

```bash
./cut1.sh
```

```text
harbour.csv
report-harbour
harbour
```

```boxes
title Two pairs of scissors
row ${file#report-}
seg report- | cut away at the front | red
seg harbour.csv | this is left | green | 2
row ${file%.csv}
seg report-harbour | this is left | green | 2
seg .csv | cut away at the back | red
```

If the piece is not there, nothing is cut, and there is no error.

### With a star: "everything up to"

The piece may be a pattern. `*` stands for any text. Then one sign cuts **as little as possible**, and two signs cut **as much as possible**:

```bash title="cut2.sh"
#!/usr/bin/env bash
path="/srv/cup/sales/old town.csv"
echo "${path##*/}"
echo "${path%/*}"
file="backup.tar.gz"
echo "${file%.*}"
echo "${file%%.*}"
echo "${file##*.}"
```

```bash
./cut2.sh
```

```text
old town.csv
/srv/cup/sales
backup.tar
backup
gz
```

| You write | Read it aloud |
| --- | --- |
| `${path##*/}` | Cut at the front everything up to the **last** `/`. The file name is left |
| `${path%/*}` | Cut at the back from the **last** `/` on. The directory is left |
| `${file%.*}` | Cut at the back from the last dot on |
| `${file%%.*}` | Cut at the back from the **first** dot on |
| `${file##*.}` | Cut at the front up to the last dot. The extension is left |

### Now read Tom's line

`${least#*$'\t'}`: the variable is `least`. `#` cuts at the front. `*$'\t'` is "any text, up to a tab". In line 24, he builds lines such as `52<tab>chai latte`: the number, a tab, the name. So after the cut, only `chai latte` is left. Now you know what goes on the board: a **name of a drink**. But which one, and why?

### Replace

```bash title="replace.sh"
#!/usr/bin/env bash
order="milk milk sugar"
echo "${order/milk/oat milk}"
echo "${order//milk/tea}"
echo "${order// /, }"
echo "${order//milk/}"
```

```bash
./replace.sh
```

```text
oat milk milk sugar
tea tea sugar
milk, milk, sugar
  sugar
```

One slash replaces the first hit, two slashes all of them. If the last part is empty, the hits are deleted.

:::tip[First visit?]
`${x#...}`, `${x%...}`, `${path##*/}`, `${path%/*}`, `${x//a/b}` and `${x,,}`. With these six you do nine tenths of the work. The table at the end has all others.
:::

## Why this matters

A script renamed 40,000 files. For each one, it called `basename`, `sed` and `tr`: 120,000 new processes. It ran for six minutes. With the forms on this page, it needed three seconds.

But speed is not the best reason. `echo $file | sed 's/.csv//'` contains three faults: the missing quotes, a dot that fits every character, and a hit in the middle of the name. `${file%.csv}` says exactly what you mean.

## Objectives

After this page you can:

- cut a path, a name and an extension out of a text
- replace, delete and count characters
- change between upper and lower case
- take a part of a text by its position
- decide when this is enough, and when you need `sed` or `awk`

## Prerequisites

- [Variables](/programming/bash/02-variables/) and [Quoting](/programming/bash/03-quoting/)

## Mental model

```mermaid
flowchart LR
  V["Value: report-harbour.csv"] --> K{"What comes after the name?"}
  K -->|"# or ##"| F["Cut at the front"]
  K -->|"% or %%"| B["Cut at the back"]
  K -->|"/ or //"| R["Replace"]
  K -->|": number"| P["Take a part"]
  K -->|"^ or ,"| C["Upper or lower case"]
```

`${...}` is a small workshop. You put a value in, name a tool, and get a **new** value. The old one stays unchanged. If you want to keep the result, store it: `x=${x%.csv}`.

## In depth

### Patterns are not regular expressions

The pattern here is the same as for file names:

| Sign | Fits |
| --- | --- |
| `*` | Any text, also an empty one |
| `?` | Exactly one character |
| `[abc]`, `[0-9]` | One of these characters |
| `[!0-9]` | One character that is none of these |
| `[[:space:]]`, `[[:digit:]]`, `[[:alpha:]]` | One space or tab, one digit, one letter |

A dot is only a dot. This is different from `grep` and `sed`, and a frequent mistake.

If the pattern comes from a variable, quotes decide: `${x#"$prefix"}` takes it literally, `${x#$prefix}` as a pattern. Usually you want the quotes:

```bash title="literal.sh"
#!/usr/bin/env bash
text="[new] price list"
tag="[new]"
echo "1: ${text#$tag}"
echo "2: ${text#"$tag"}"
```

```bash
./literal.sh
```

```text
1: [new] price list
2:  price list
```

Without quotes, `[new]` means "one of the letters n, e, w", and the text begins with a bracket. So nothing fits.

### Replace, in detail

```bash title="replace2.sh"
#!/usr/bin/env bash
phone="+41 44 / 123-45 67"
echo "digits:  ${phone//[!0-9]/}"
name="old town branch"
echo "file:    ${name// /_}"
echo "front:   ${name/#old/new}"
echo "end:     ${name/%branch/shop}"
echo "marked:  ${name//o/[&]}"
```

```bash
./replace2.sh
```

```text
digits:  41441234567
file:    old_town_branch
front:   new town branch
end:     old town shop
marked:  [o]ld t[o]wn branch
```

- `/#` replaces only at the beginning, `/%` only at the end.
- `[!0-9]` with two slashes and an empty replacement: "delete everything that is not a digit". This is the best way to clean an input.
- `&` in the replacement stands for the text that was found. This is new since Bash 5.2. If you need a real `&`, write `\&`, or put a variable in quotes: `${x//a/"$new"}`. An older Bash prints `[&]`.

### Position and length

```bash title="part.sh"
#!/usr/bin/env bash
day="2026-12-24"
echo "length: ${#day}"
echo "year:   ${day:0:4}"
echo "month:  ${day:5:2}"
echo "rest:   ${day:5}"
echo "last 2: ${day: -2}"
iban="CH9300762011623852957"
echo "hidden: ${iban:0:4}*****${iban: -4}"
```

```bash
./part.sh
```

```text
length: 10
year:   2026
month:  12
rest:   12-24
last 2: 24
hidden: CH93*****2957
```

```boxes
title Each character has two numbers: from the front, and from the back
row From the front
seg 2026 | 0 to 3 | blue | 4
seg - | 4 | gray | 1
seg 12 | 5 and 6 | green | 2
seg - | 7 | gray | 1
seg 24 | 8 and 9 | orange | 2
row From the back
seg 2026 | -10 to -7 | blue | 4
seg - | -6 | gray | 1
seg 12 | -5 and -4 | green | 2
seg - | -3 | gray | 1
seg 24 | -2 and -1 | orange | 2
```

`${x:from:length}`. The first character has the number **0**. A negative number counts from the end, and needs a **space** in front. Otherwise it would be the default value `:-`, which you know from the page about variables.

### Upper and lower case

```bash title="case.sh"
#!/usr/bin/env bash
word="Flat WHITE"
echo "${word,,}"
echo "${word^^}"
low=${word,,}
echo "${low^}"
```

```bash
./case.sh
```

```text
flat white
FLAT WHITE
Flat white
```

Two signs change all letters, one sign only the first. Useful to compare without caring about case: `[[ ${answer,,} == yes ]]`.

### Trim spaces

Bash has no ready form for "remove the spaces at both ends". There are two good ways:

```bash title="trim.sh"
#!/usr/bin/env bash
x="   flat  white  "

read -r y <<< "$x"
echo "1: [$y]"

shopt -s extglob
z=${x##+([[:space:]])}
z=${z%%+([[:space:]])}
echo "2: [$z]"
```

```bash
./trim.sh
```

```text
1: [flat  white]
2: [flat  white]
```

1. `read` removes spaces at the beginning and the end by itself (unless you write `IFS=`). It works for one line.
2. `shopt -s extglob` switches on extended patterns. `+(...)` means "one or more of these". They are a topic of the next page.

### Split a text

At **one** place, with two cuts:

```bash title="keyvalue.sh"
#!/usr/bin/env bash
line="url=https://cup.example/?a=1&b=2"
key=${line%%=*}
value=${line#*=}
echo "key:   $key"
echo "value: $value"
```

```bash
./keyvalue.sh
```

```text
key:   url
value: https://cup.example/?a=1&b=2
```

Two signs at the back, one at the front: both cut at the **first** `=`. So the other `=` in the value do no harm. This pair is worth learning by heart.

At **every** place, with `read` into an array: `IFS=, read -r -a parts <<< "a,b,c"`. The page about arrays explains it.

### Show it safely: `@Q`

`${x@Q}` prints a value in quotes, so that you could type it in again. It is perfect for messages about strange file names:

```bash
f=$'old town\n.csv'
echo "cannot read ${f@Q}"
```

```text
cannot read $'old town\n.csv'
```

There are some relatives: `@U`, `@L`, `@u` for upper case, lower case and first letter, and `@A` for a whole assignment.

### `printf` puts it together

Cutting is one half, building the other:

```bash title="build.sh"
#!/usr/bin/env bash
printf -v line '%-12s|%8s|' "flat white" "4.20"
echo "$line"
printf -v bar '%*s' 20 ''
echo "${bar// /-}"
```

```bash
./build.sh
```

```text
flat white  |    4.20|
--------------------
```

`%*s` takes the width from the arguments. So the second `printf` makes a text of 20 spaces, and the replacement turns them into dashes. A line without a loop.

### When something else is better

| Task | Take |
| --- | --- |
| One value: cut, replace, change case | The forms on this page |
| Patterns such as "three digits, then maybe a letter" | `[[ =~ ]]`, in two pages |
| Thousands of lines | `awk` or `sed`, once for the whole file |
| Umlauts, emojis, case in other languages | It depends on the setting `LANG`. Test it |

The last line matters: `${#x}` counts characters if `LANG` says UTF-8, and bytes with `LC_ALL=C`:

```bash title="utf.sh"
#!/usr/bin/env bash
word="café"
echo "${#word}"
( LC_ALL=C; echo "${#word}" )
```

```bash
./utf.sh
```

```text
4
5
```

The `é` needs two bytes. (The round brackets limit the change to a copy of the shell.)

## Worked example

**Problem:** photos arrive as `IMG 0042 Harbour.JPEG`. They should become `harbour-0042.jpg`.

1. **Write down both forms, and mark the parts:** prefix, number, branch, extension.
2. **Extension first**, because it is at the end: `${f##*.}`, in lower case, and `jpeg` becomes `jpg`.
3. **Then the number and the branch.** The rest is cut at the spaces.

   ```bash title="photo.sh"
   #!/usr/bin/env bash
   set -u

   new_name() {
     local f=${1##*/} ext stem nr branch
     ext=${f##*.}
     ext=${ext,,}
     ext=${ext/%jpeg/jpg}
     stem=${f%.*}
     stem=${stem#IMG }
     nr=${stem%% *}
     branch=${stem#* }
     branch=${branch,,}
     echo "${branch// /_}-$nr.$ext"
   }

   for f in "$@"; do
     echo "${f@Q} -> $(new_name "$f")"
   done
   ```

4. **Only print, do not rename.** Look at the result first, with difficult names:

   ```bash
   ./photo.sh "IMG 0042 Harbour.JPEG" "photos/IMG 7 Old Town.png" "holiday.jpg"
   ```

   ```text
   'IMG 0042 Harbour.JPEG' -> harbour-0042.jpg
   'photos/IMG 7 Old Town.png' -> old_town-7.png
   'holiday.jpg' -> holiday-holiday.jpg
   ```

5. **The last line shows a problem.** `holiday.jpg` does not have the expected form, and the result is nonsense. So check the form first, and only then rename:

   ```bash title="rename.sh"
   #!/usr/bin/env bash
   set -u
   new_name() {                              # as above
     local f=${1##*/} ext stem nr branch
     ext=${f##*.}; ext=${ext,,}; ext=${ext/%jpeg/jpg}
     stem=${f%.*}; stem=${stem#IMG }
     nr=${stem%% *}
     branch=${stem#* }; branch=${branch,,}
     echo "${branch// /_}-$nr.$ext"
   }

   for f in "$@"; do
     name=${f##*/}                           # the check is about the name only
     if [[ $name != IMG\ [0-9]*\ *.* ]]; then
       echo "skipped: ${f@Q}"
       continue
     fi
     dir=.
     if [[ $f == */* ]]; then dir=${f%/*}; fi      # the photo stays in its directory
     mv -n -- "$f" "$dir/$(new_name "$f")"
   done
   ```

   ```bash
   mkdir -p photos
   touch "IMG 0042 Harbour.JPEG" "photos/IMG 7 Old Town.png" "holiday.jpg"
   ./rename.sh "IMG 0042 Harbour.JPEG" "photos/IMG 7 Old Town.png" "holiday.jpg"
   ls harbour* photos
   ```

   ```text
   skipped: 'holiday.jpg'
   harbour-0042.jpg

   photos:
   old_town-7.png
   ```

   The backslashes in the pattern protect the spaces. `new_name` gives back only the name, so the directory must be put in front again. `mv -n` never overwrites an existing file.

## Demo lab

Files are in
[`labs/programming/bash/10-text`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/10-text), on your computer `/labs/10-text` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/urlparts.sh URL`, which takes an address apart. Use only the forms of this page, no other programs.

1. For `https://shop.example:8443/menu/tea.html?size=large`, print:

   ```text title="Example run"
   scheme: https
   host:   shop.example
   port:   8443
   path:   /menu/tea.html
   query:  size=large
   ```

2. Without a port, print `443` for `https` and `80` for `http`.
3. Without a path, print `/`. Without a query, leave out this line.
4. The name of the host is printed in lower case.
5. If the text does not contain `://`, print `not a URL: ...` to the error channel and end with 2.
6. Check it: `bash /labs/10-text/check.sh ~/bash/urlparts.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Hint</summary>

Cut the pieces off one by one, and keep the rest each time: first the scheme, then the query (at the back), then the path, and at the end the port.

In a pattern, `?` fits **any** character. A real question mark is written `\?`.

</details>

<details>
<summary>Solution</summary>

```bash title="urlparts.sh"
#!/usr/bin/env bash
set -u
url=${1:-}
if [[ $url != *://* ]]; then
  echo "not a URL: $url" >&2
  exit 2
fi

scheme=${url%%://*}
rest=${url#*://}

query=""
if [[ $rest == *\?* ]]; then
  query=${rest#*\?}
  rest=${rest%%\?*}
fi

path="/"
if [[ $rest == */* ]]; then
  path="/${rest#*/}"
  rest=${rest%%/*}
fi

if [[ $rest == *:* ]]; then
  port=${rest##*:}
  rest=${rest%:*}
elif [[ $scheme == https ]]; then
  port=443
else
  port=80
fi

echo "scheme: $scheme"
echo "host:   ${rest,,}"
echo "port:   $port"
echo "path:   $path"
if [[ -n $query ]]; then echo "query:  $query"; fi
```

`\?` is a real question mark. Without the backslash, it would fit any character.

</details>

## Exercises

**Recall**

1. What do `#`, `##`, `%` and `%%` do?
2. What is the difference between `${x/a/b}` and `${x//a/b}`?
3. Why does `${x: -3}` need the space?

**Apply**

4. `f=/var/log/nginx/access.log.2.gz`. Print the file name without directory, and then without any extension.
5. Count how many commas are in a text, without another program. (Hint: delete everything else, then measure.)
6. Turn `Lena Muster` into `L. Muster`.

**Troubleshoot**

7. `echo "${mail%@}"` prints `lena@cup.example` unchanged. The author wanted the name before the `@`. What is missing?
8. `for f in *.txt; do mv "$f" "${f/txt/md}"; done` turned `txt-files.txt` into `md-files.txt`. Why?
9. `${price//./}` on `1.234.50` gives `123450`. Somebody fears that the dot fits every character. Are they right?

**Design**

10. When do you take `basename "$f"`, when `${f##*/}`? Think of `/srv/data/`, with a slash at the end.
11. You must cut the fifth column out of 100,000 lines. How?
12. A user types a branch name, and it becomes part of a file name. How do you clean it?

<details>
<summary>Solutions</summary>

1. Cut the shortest or the longest hit at the front, and the same at the back.
2. The first hit, or all hits.
3. Without it, `:-3` means "default value 3".
4. ```bash
   f=/var/log/nginx/access.log.2.gz
   n=${f##*/}
   echo "$n ${n%%.*}"
   ```

   ```text
   access.log.2.gz access
   ```

5. `only=${x//[!,]/}` and then `echo "${#only}"`.
6. `x="Lena Muster"; echo "${x:0:1}. ${x#* }"`
7. The star: `${mail%@*}` cuts from the `@` to the end. Without the star, it only cuts an `@` that is the very last character.
8. `/` replaces the first hit, wherever it is. `${f%.txt}.md` or `${f/%txt/md}`.
9. No. In these patterns, a dot is a dot. In `sed` or `grep`, they would be right.
10. `basename /srv/data/` gives `data`, and `${f##*/}` gives an empty text. If the slash can appear, remove it first: `f=${f%/}`. In a loop over many files, the form in Bash is much faster.
11. `cut -d';' -f5 file` or `awk -F';' '{print $5}' file`. One program for the whole file, not a loop.
12. Allow instead of forbid: `clean=${name//[!a-zA-Z0-9_-]/_}`, and check that something is left. So there is no slash, no dot and no space in it.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` should print, for each line `name=value` of a file, the name in upper case and the value.

```bash title="broken.sh"
#!/usr/bin/env bash
printf 'greeting=Hello = welcome\nlogo=/srv/img/cup.old.png\n' > shop.conf
while read -r line; do
  key=${line%=*}
  value=${line##*=}
  echo "${key^}: $value"
done < shop.conf
logo=${value%%.*}
echo "logo without extension: $logo"
echo "extension: ${value#*.}"
```

**What Lena reports:** "The greeting is only ` welcome`, and its name has half of the text in it. The names have only one large letter. And the logo is `/srv/img/cup`, but it is called `cup.old`."

<details>
<summary>Solution</summary>

1. The name goes up to the **first** `=`: `${line%%=*}`. The value begins after the first `=`: `${line#*=}`. Both were exactly the wrong way round.
2. `^^` for all letters.
3. The extension begins at the **last** dot: `${value%.*}` and `${value##*.}`.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
printf 'greeting=Hello = welcome\nlogo=/srv/img/cup.old.png\n' > shop.conf
while read -r line; do
  key=${line%%=*}
  value=${line#*=}
  echo "${key^^}: $value"
done < shop.conf
echo "logo without extension: ${value%.*}"
echo "extension: ${value##*.}"
```

```bash
./fixed.sh
```

```text
GREETING: Hello = welcome
LOGO: /srv/img/cup.old.png
logo without extension: /srv/img/cup.old
extension: png
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `p=/a/b/c.txt`. Type the result of `${p##*/}`.
= c.txt
! Everything up to the last slash is cut away at the front.

? `p=/a/b/c.txt`. Type the result of `${p%/*}`.
= /a/b
! From the last slash on, it is cut away at the back.

? `f=x.tar.gz`. What does `${f%%.*}` give?
+ `x`
- `x.tar`
- `gz`
! Two signs cut as much as possible.

? Which form replaces **all** spaces by `_`?
- `${x/ /_}`
+ `${x// /_}`
- `${x% /_}`
! One slash replaces only the first hit.

? What does a dot mean in `${x//./}`?
- Any character
+ A dot
- The current directory
! These are patterns as for file names, not regular expressions.

? `x=Lena`. Type the result of `${x:1:2}`.
= en
! Counting begins with 0.

? Which form changes the whole text to lower case?
- `${x^^}`
- `${x,}`
+ `${x,,}`
! One comma changes only the first letter.

? How do you delete everything that is not a digit?
+ `${x//[!0-9]/}`
- `${x//[0-9]/}`
- `${x#[0-9]}`
! `!` in the brackets means "not".

? What happens to `x` after `echo "${x%.csv}"`?
- It is shorter now
+ Nothing
- It is empty
! The form gives a new value. The old one stays.

? You split `key=a=b` at the first `=`. Which pair is right?
- `${l%=*}` and `${l##*=}`
+ `${l%%=*}` and `${l#*=}`
- `${l%%=*}` and `${l##*=}`
! Two signs at the back, one at the front.
```

## Common mistakes

- **Forgetting the star.** `${x#/}` cuts only a slash at the very beginning.
- **`${x%.*}` on a path with a dot in the directory** and none in the name: `/etc/conf.d/hosts` becomes `/etc/conf`. Take the file name first.
- **Nested forms.** `${${x%.csv}#report-}` does not exist in Bash. Use two steps.
- **Expecting an error** if nothing fits. There is none. Check with `[[ $x == *.csv ]]` before.

## In production

- **Image names:** `registry.example/shop:1.4`. `${image##*:}` is the tag, `${image%:*}` the name. Think of a registry with a port, `localhost:5000/shop`, which has a colon and no tag.
- **Git branches in CI:** `${GITHUB_REF#refs/heads/}` is a classic, and `${branch//\//-}` makes a name for a host or an image out of `feature/new-menu`. (`\/` is a real slash. A bare one would end the text to look for.)
- **Secrets in logs:** `${token:0:4}...` shows enough to recognize a token, and not enough to use it.

## The same idea in other languages

<details>
<summary>Compare with Python, Go and Rust (skip this on the first visit)</summary>

| Language | What is different |
| --- | --- |
| [Python: text](/programming/python/04-text/) | Words instead of signs: `removesuffix`, `replace`, `lower`, `partition("=")` |
| [Go: strings, bytes and runes](/programming/go/07-strings/) | `strings.Cut(line, "=")` gives both halves at once |
| [Rust: strings and slices](/programming/rust/10-strings-and-slices/) | `split_once('=')`, and a cut does not copy the text |

</details>

## Oral questions

1. *How do you get the directory, the name and the extension of a path?* Strong answer: the three forms, the shortest and the longest hit, the special case without a dot. ([With a star](#with-a-star-everything-up-to))
2. *Why not simply use `sed` for everything?* Strong answer: a process for each value, quoting, regular expressions; but `sed` for whole files. ([When something else is better](#when-something-else-is-better))
3. *How do you split `key=value` if the value contains `=`?* Strong answer: `%%=*` and `#*=`, with the reason. ([Split a text](#split-a-text))
4. *How do you clean an input that becomes a file name?* Strong answer: allow a list of characters, delete all others, check for an empty rest. ([Replace, in detail](#replace-in-detail))
5. *What is the difference between `*` here and in a regular expression?* Strong answer: "any text" against "the thing before, repeated". ([Patterns are not regular expressions](#patterns-are-not-regular-expressions))

## Cheat sheet

| Task | How |
| --- | --- |
| Cut at the front, short and long | `${x#pat}`, `${x##pat}` |
| Cut at the back, short and long | `${x%pat}`, `${x%%pat}` |
| Name, directory | `${p##*/}`, `${p%/*}` |
| Without extension, extension | `${f%.*}`, `${f##*.}` |
| Replace first, all | `${x/a/b}`, `${x//a/b}` |
| Replace at the beginning, end | `${x/#a/b}`, `${x/%a/b}` |
| Delete all but digits | `${x//[!0-9]/}` |
| Part, last three | `${x:2:4}`, `${x: -3}` |
| Length | `${#x}` |
| Lower, upper, first letter | `${x,,}`, `${x^^}`, `${x^}` |
| Name and value | `k=${l%%=*}`, `v=${l#*=}` |
| Print in quotes | `${x@Q}` |

## Primary sources

- [Bash manual: Shell parameter expansion](https://www.gnu.org/software/bash/manual/bash.html#Shell-Parameter-Expansion)
- [Bash manual: Pattern matching](https://www.gnu.org/software/bash/manual/bash.html#Pattern-Matching)

```next
You cut texts with two signs, and the line with the cat on the keyboard has become a sentence.
On the server, Lena copies "everything" with `cp shop/* backup/`. In the evening, the most important file is missing: `.env`. The star did not see it. What else does it not see?
/programming/bash/11-files-and-wildcards/ | Files and wildcards
```
