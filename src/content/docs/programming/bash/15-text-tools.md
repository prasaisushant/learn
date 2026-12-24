---
title: Text tools in scripts
description: Use sort, uniq, cut, join, sed and awk inside scripts, know when one line of them beats thirty lines of Bash, and hand values over safely.
sidebar:
  label: Text tools in scripts
  order: 15
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3 and GNU awk 5.3. Time: about 2 hours with the lab.*

```story
Lena's loop is still running. "What does it do?" asks Omar. "It counts how often each page was opened. Two million lines." Omar nods, opens a second window, and types. After two seconds he has a list.
"Your loop is not wrong. But for each line, it starts two programs," he says. "It carries each coffee bean to the kitchen by itself. I took the sack."
Then he shows her the sack. It is called `awk`, it was written in 1977, and the letters stand for three people: Aho, Weinberger and Kernighan.
```

```guess
? `printf 'tea\ncake\ntea\n' | uniq` should remove duplicates. What comes out?
- `tea` and `cake`
+ `tea`, `cake`, `tea`
- Nothing
! `uniq` compares only neighbours. The two teas do not stand next to each other. Nearly always, you need `sort` before it.
```

## The basics first

### Stations on a belt

You know pipes from the page about streams. Here is the most famous belt of all, "the most frequent ones". Take it apart, station by station:

```bash title="shop.sh"
#!/usr/bin/env bash
cat > shop.log <<'END'
10.0.5.9 /menu 200 120
10.0.5.17 /order 201 340
10.0.5.9 /menu 200 95
10.0.7.3 /menu 500 2100
10.0.5.9 /img/cup.png 200 20
10.0.7.3 /order 500 1800
10.0.5.17 /menu 200 110
END
```

```bash
./shop.sh
cut -d' ' -f2 shop.log | sort | uniq -c | sort -rn | head -n 2
```

```text
      4 /menu
      2 /order
```

```scene
title Five stations, and each one does a small thing
a file 0,0.6 "cut" "column 2"
b folder 25,0.6 "sort" "equal together"
c gear 50,0.6 "uniq -c" "counts"
d chart 75,0.6 "sort -rn" "largest first"
e laptop 100,0.6 "head" "the first two"
step `cut` throws away everything except the second column, the page. (`-d` is the separator, `-f` the field.) | a>b "/menu" blue | hi a
step `sort` puts equal lines next to each other. `uniq` needs this. | b>c "/menu /menu" blue | hi b
step `uniq -c` makes one line out of equal neighbours, and writes the number in front. | c>d "4 /menu" green | hi c
step `sort -rn` sorts by this number (`-n`), the largest first (`-r`, reverse). | d>e "4, 2, 1" green | hi d
step `head -n 2` lets two lines through. Done. | | hi e
```

The log has four columns: address, page, status code, and time in milliseconds. We use it on the whole page.

### `awk`: for each line, if this, then that

`awk` reads a line, cuts it into columns, and runs your little program. Then the next line. You do not write a loop, because `awk` **is** the loop.

```bash
awk '$3 == 500 { print $1, $2 }' shop.log
```

```text
10.0.7.3 /menu
10.0.7.3 /order
```

```boxes
title The shape of every awk program: a question and an action
row
seg $3 == 500 | the question, for each line | blue
seg { print $1, $2 } | the action, if yes | green
```

| Sign | Meaning |
| --- | --- |
| `$1`, `$2` ... | Column 1, column 2. **Not** the arguments of the script |
| `$0` | The whole line |
| `NF`, `$NF` | Number of columns (number of fields), the last column |
| `NR` | Number of the line (number of the record) |
| `BEGIN { }`, `END { }` | Before the first line, after the last line |
| `print $1, $2` | A comma puts a space between the two |
| `print $1 " and " $2` | Texts that stand next to each other are glued together |
| `/tea/`, `$2 ~ /tea/` | As a question: the line, or only column 2, fits this regular expression |
| No question | The action runs for every line |
| No action | The line is printed |

The program stands in **single quotes**, because `$1` belongs to `awk` and not to Bash.

### Add and count

```bash
awk '{ sum += $4 } END { print NR " requests, average " sum / NR " ms" }' shop.log
awk '{ n[$2]++; t[$2] += $4 } END { for (p in n) print n[p], t[p] / n[p], p }' shop.log | sort -rn
```

```text
7 requests, average 655 ms
4 606.25 /menu
2 1070 /order
1 20 /img/cup.png
```

Variables begin at 0, without any preparation. `n[$2]++` is an array with keys, as you know from `declare -A`. `for (p in n)` goes over its **keys**, in no fixed order, so `sort` comes afterwards. (In Bash, `for x in ...` gives values. This is a difference.) And `awk` can calculate with decimals. Two short lines replace a script of 20 lines.

:::tip[First visit?]
The belt `sort | uniq -c | sort -rn`, and three forms of `awk`: print columns, a condition, a sum with `END`. The rest is a workshop that you visit when you need a tool.
:::

## Why this matters

This is not only about speed, but look at the speed. The same question, "how often does each status code appear?", for 200,000 lines (the first long line only invents a log with random numbers, you can skip it):

```bash title="race.sh" norun
#!/usr/bin/env bash
awk 'BEGIN { srand(1); for (i = 0; i < 200000; i++) print "10.0.5." int(rand() * 200), "/menu", (rand() < 0.1 ? 500 : 200), int(rand() * 900) }' > big.log

slow() {
  declare -A n
  while read -r line; do
    code=$(echo "$line" | cut -d' ' -f3)
    n[$code]=$(( ${n[$code]:-0} + 1 ))
  done < <(head -n 2000 big.log)
}
loop() {
  declare -A n
  while read -r _ _ code _; do
    n[$code]=$(( ${n[$code]:-0} + 1 ))
  done < big.log
}
tool() { awk '{ n[$3]++ } END { for (c in n) print c, n[c] }' big.log > /dev/null; }

TIMEFORMAT='%R s'
exec 2>&1        # time writes to the error channel
echo -n "cut in the loop, ONLY 2000 lines: "; time slow
echo -n "loop in Bash, 200000 lines:       "; time loop
echo -n "awk, 200000 lines:                "; time tool
```

```bash norun
./race.sh
```

```text title="Example run"
cut in the loop, ONLY 2000 lines: 8.944 s
loop in Bash, 200000 lines:       1.163 s
awk, 200000 lines:                0.058 s
```

(`echo -n` prints no line break at the end, so the time lands on the same line.) (`rand() < 0.1 ? 500 : 200` is a short question: if the condition before the `?` is true, take the first value, otherwise the one behind the `:`. So one line in ten gets a 500. You will meet this form again in the next project.)

The first form starts two processes for each line. For all 200,000 lines, multiply its time by 100: a quarter of an hour. (On your computer, the numbers are different, and the order is the same.) (`time` measures how long a command takes, and `TIMEFORMAT` says how to print it: `%R` is the real time in seconds.)

## Objectives

After this page you can:

- sort by any column, count, compare and join files
- write `awk` programs for columns, conditions, sums and groups
- hand values from Bash to `awk` and `sed` without danger
- change files with `sed` in a controlled way
- decide between Bash, a text tool, and a real programming language

## Prerequisites

- [Reading data](/programming/bash/14-reading-data/), [Regular expressions](/programming/bash/12-patterns/)

## Mental model

```mermaid
flowchart TD
  Q["What do I do with the lines?"] --> A["Choose, count, add,<br/>change text"]
  Q --> B["Start a command<br/>for each line"]
  Q --> C["Nested data, several<br/>tables, a lot of logic"]
  A --> T["sort, awk, sed, grep:<br/>one process for all lines"]
  B --> S["while read, or xargs"]
  C --> P["Python, a database, jq"]
```

Bash is the **conductor**. It decides who plays and when. It should not play the violin itself, two million notes long.

## In depth

### `sort`: keys

```bash
sort -k4,4n shop.log | head -n 3
echo "--"
sort -k1,1 -k4,4nr shop.log
```

```text
10.0.5.9 /img/cup.png 200 20
10.0.5.9 /menu 200 95
10.0.5.17 /menu 200 110
--
10.0.5.17 /order 201 340
10.0.5.17 /menu 200 110
10.0.5.9 /menu 200 120
10.0.5.9 /menu 200 95
10.0.5.9 /img/cup.png 200 20
10.0.7.3 /menu 500 2100
10.0.7.3 /order 500 1800
```

- `-k4,4` means "key from column 4 to column 4". Without the second 4, the key goes to the end of the line. This is a common fault.
- Letters behind it are valid only for this key: `n` as a number, `r` in reverse, `h` for sizes such as `2K` and `1G`, `V` for versions.
- Two keys: first the address, and among equal ones the slowest first.
- `-t';'` sets the separator. `-u` keeps only one of equal lines. `-s` keeps the old order among equal ones.

:::caution[The order depends on the language]
With `LANG=en_US.UTF-8`, `sort` puts `a B c`. With `LC_ALL=C`, it sorts by the number of the characters: `B a c`. If two programs or two machines must agree on the order, for example for `join` and `comm`, write `export LC_ALL=C` at the beginning of the script.
:::

### Compare and join files

```bash title="compare.sh"
#!/usr/bin/env bash
export LC_ALL=C
printf 'db1\nmail\nweb1\nweb2\n' > should.txt
printf 'db1\nold9\nweb1\n' > is.txt
echo "missing:"; comm -23 should.txt is.txt
echo "too many:"; comm -13 should.txt is.txt

printf 'tea 320\ncake 450\nsoup 900\n' | sort > price.txt
printf 'tea 12\ncake 3\ncola 5\n' | sort > sold.txt
echo "joined:"; join price.txt sold.txt
echo "all sold:"; join -a 2 -e 0 -o 0,1.2,2.2 price.txt sold.txt
```

```bash
./compare.sh
```

```text
missing:
mail
web2
too many:
old9
joined:
cake 450 3
tea 320 12
all sold:
cake 450 3
cola 0 5
tea 320 12
```

| Tool | Does |
| --- | --- |
| `comm A B` | Three columns: only in A, only in B, in both. `-23` hides columns 2 and 3 |
| `join A B` | Joins lines with the same first column, like a table in a database |
| `join -a 2 A B` | Also lines of file 2 without a partner |
| `join -o 0,1.2,2.2` | Which columns to print, see the picture |
| `join -e 0` | What to print where a value is missing: here a 0 |
| `paste A B` | Glues them side by side, without any comparison |

```boxes
title join -a 2 -e 0 -o 0,1.2,2.2
row Column
seg 0 | the common key | gray | 2
seg 1.2 | file 1, column 2: the price | blue | 3
seg 2.2 | file 2, column 2: how many sold | green | 3
row cake, in both files
seg cake | | gray | 2
seg 450 | | blue | 3
seg 3 | | green | 3
row cola, only in file 2
seg cola | here thanks to -a 2 | gray | 2
seg 0 | no price: -e 0 fills the gap | orange | 3
seg 5 | | green | 3
```

(The `0` after `-o` is the name of a column: the key. The `0` after `-e` is only the filler. It could also be a `?`.)

`comm` and `join` need **sorted** files. "What should be there, what is there?" is one of the most frequent questions in operations. `comm -23` is the answer.

### `awk`: the parts that you need in scripts

**Separators.** `-F` for the input, `OFS` for the output:

```bash
printf 'Omar;Reykjavik;2019\nLena;Selfoss;2026\n' | awk -F';' -v OFS=' | ' '{ print $3, $1 }'
```

```text
2019 | Omar
2026 | Lena
```

**The last five minutes of a log.** Many logs begin each line with the time, in the form `2031-03-14T08:05:00`. In this form, the alphabet and the clock have the same order. So you only have to compare **texts**. Calculate the border once with `date`, in exactly the same form:

```bash title="last-minutes.sh"
#!/usr/bin/env bash
# last-minutes.sh MINUTES < LOG
from=$(date -d "$1 minutes ago" +%FT%T)
awk -v from="$from" '$1 >= from'
```

```bash
{ echo "$(date -d '20 minutes ago' +%FT%T) old"; echo "$(date -d '2 minutes ago' +%FT%T) new"; } > times.log
./last-minutes.sh 5 < times.log | cut -d' ' -f2
```

```text
new
```

(The time zone must be the same, too. If the log writes in UTC, use `date -u`.)

**Times with a zone at the end.** Many logs write `2026-12-24T08:00:00Z`. The `Z` means UTC. `+02:00` in its place means "two hours ahead of UTC". Sorting compares only the text, so it is wrong as soon as two zones are mixed. Turn both into seconds first:

```bash
date -d '2026-12-24T08:00:00Z' +%s
date -d '2026-12-24T10:00:00+02:00' +%s
```

```text
1798099200
1798099200
```

The same moment. If you write such a time yourself, take `date -u +%FT%TZ`. The `-u` belongs to the `Z`. Without it, you write local time, and call it UTC.

**A value from Bash.** With `-v`, never by gluing it into the program:

```bash
limit=1000
awk -v max="$limit" '$4 > max { print "slow: " $2 " " $4; found = 1 } END { exit !found }' shop.log
echo "exit code $?"
```

```text
slow: /menu 2100
slow: /order 1800
exit code 0
```

`exit !found` turns the result into an exit code: 0 if something was found. So `if awk ...; then` works.

:::danger[Do not glue]
`awk "\$4 > $limit"` puts the content of a variable into a **program**. `awk` can start commands with `system()`. If `limit` comes from outside, somebody else writes your program. One more trap: `-v` reads `\n` and `\t` in the value. For a value that must stay exactly as it is, use the environment: `x="$x" awk '{ print ENVIRON["x"] }'`.
:::

**A nice table.** `printf` works as in Bash, with commas and round brackets if you like:

```bash
awk '
  { n[$1]++; if ($4 > worst[$1]) worst[$1] = $4 }
  END {
    printf "%-12s %5s %8s\n", "address", "n", "worst"
    for (a in n) printf "%-12s %5d %6d ms\n", a, n[a], worst[a] | "sort"
  }
' shop.log
```

```text
address          n    worst
10.0.5.17        2    340 ms
10.0.5.9         3    120 ms
10.0.7.3         2   2100 ms
```

The program may have several lines. `| "sort"` sends only the output of this `printf` through `sort`, so the header stays at the top.

**Two files.** The trick with `NR == FNR`:

```bash
awk 'NR == FNR { price[$1] = $2; next } { total += price[$1] * $2 } END { print total }' price.txt sold.txt
```

```text
5190
```

`awk` reads the two files one after the other, and it counts the lines twice: `NR` over everything, `FNR` in this file only. Follow the two counters:

| File | Line | `NR` | `FNR` | Equal? | What happens |
| --- | --- | --- | --- | --- | --- |
| `price.txt` | `cake 450` | 1 | 1 | Yes | Remember the price, `next` |
| `price.txt` | `soup 900` | 2 | 2 | Yes | Remember the price, `next` |
| `price.txt` | `tea 320` | 3 | 3 | Yes | Remember the price, `next` |
| `sold.txt` | `cake 3` | 4 | **1** | No | 450 * 3 = 1350, add it |
| `sold.txt` | `cola 5` | 5 | **2** | No | No price, adds 0 |
| `sold.txt` | `tea 12` | 6 | **3** | No | 320 * 12 = 3840, add it |

So `NR == FNR` means "I am still in the first file". `next` says: done with this line, take the next one. This is why the second action only ever sees the second file. (`cola` has no price, so it counts as 0. In a real script, you would report this.)

### `sed`: change lines

| Command | Does |
| --- | --- |
| `sed 's/a/b/'`, `'s/a/b/g'` | Replaces the first, all in each line |
| `sed -n '5,8p'` | Prints only the lines 5 to 8. `-n` switches off the normal output |
| `sed -n '/START/,/END/p'` | From a line with START to a line with END |
| `sed '/^#/d'` | Deletes lines that begin with `#` |
| `sed -E` | Extended regular expressions |
| `sed -i.bak` | Changes the file itself, keeps the old one as `file.bak` |

**`sed` does not tell you that it found nothing.** If the pattern fits nowhere, the file stays as it is, and the exit code is 0 all the same. A script that changes a setting in this way believes that it worked. So look at the result:

```bash
echo 'port=8080' > app.conf
sed -i 's/^Port=.*/Port=9090/' app.conf; echo "sed: code $?"
grep -q '^port=9090$' app.conf || echo "nothing was changed!"
```

```text
sed: code 0
nothing was changed!
```

And `tr`, its small brother, works with **single characters**, never with words. `tr abc xyz` makes each `a` an `x`, each `b` a `y`, each `c` a `z`, wherever they stand. `echo cab | tr abc xyz` prints `zxy`. To replace a word, take `sed` or `${x//old/new}`.

A setting in a file, set or add:

```bash title="setconf.sh"
#!/usr/bin/env bash
set -u
set_conf() {   # set_conf FILE KEY VALUE
  local file=$1 key=$2 value=$3
  if grep -q "^$key=" "$file"; then
    value=${value//\\/\\\\}
    value=${value//|/\\|}
    value=${value//&/\\&}
    sed -i.bak "s|^$key=.*|$key=$value|" "$file"
  else
    if [[ -s $file && -n $(tail -c 1 "$file") ]]; then echo >> "$file"; fi   # last line without an end
    echo "$key=$value" >> "$file"
  fi
}
printf 'port=80\nname=old\n' > app.conf
set_conf app.conf name 'Tea & Cake'
set_conf app.conf path '/srv/a|b'
set_conf app.conf port 8081
cat app.conf
```

And one line is a small riddle: `-n $(tail -c 1 "$file")`. `tail -c 1` gives the last **character** of the file. `$( )` removes a line break at the end. So if the file ends as it should, nothing is left. If something is left, the last line has no end, and the new setting would be glued to it: `port=80name=x`. Then `echo >> "$file"` adds the missing line break.

```bash
./setconf.sh
```

```text
port=8081
name=Tea & Cake
path=/srv/a|b
```

```boxes
title Read ${value//|/\\|} piece by piece
row
seg value | in this text | gray
seg // | replace every | blue
seg bar | the sign itself | orange
seg / | by | gray
seg \\ bar | a backslash and the bar | green | 2
```

(`\\` is one real backslash, because a single one would protect the next character.)

In the new text of `s`, three characters have a meaning: the backslash, the `&` ("the whole hit"), and your separator, here `|`. All three need a backslash. This is the part that most scripts on the internet forget. (The key has the same problem, but keys are your own.)

For JSON, YAML and XML, do not use `sed`. They have no fixed lines. Take `jq`, `yq` or `xmlstarlet`.

### `xargs`: lines become arguments

```bash
printf 'a.txt\nb c.txt\n' | xargs -d '\n' -n 1 echo "file:"
```

```text
file: a.txt
file: b c.txt
```

- `-d '\n'` separates only at line breaks. Without it, `xargs` cuts at spaces, too, and understands quotes. With `find -print0`, use `-0`.
- `-n 1` starts the command once for each argument. Without `-n`, it puts as many as possible into one call, which is much faster for `rm` or `chown`.
- `-r` (GNU) does nothing if there is no input. Without it, the command would run once with no arguments.
- `-I{}` puts the argument at a place: `xargs -I{} cp {} /backup/`. It then takes one line per call.
- `-P 4` starts four at the same time. More about this on the page about parallel work.

### Do not read and write the same file

```bash
printf 'b\na\n' > two.txt
sort two.txt > two.txt
wc -c < two.txt
```

```text
0
```

You know this trap from the page about streams: Bash empties the file before `sort` begins to read. Ways out: `sort -o two.txt two.txt` (the output `-o` may be the same file), `sed -i`, or a temporary file and `mv`. The page about safe changes shows this in detail.

### Which one?

| Task | First choice |
| --- | --- |
| Find lines | `grep` |
| A column, simple separator | `cut`, or in Bash `read` |
| A column with several spaces, conditions, sums | `awk` |
| Replace text | `sed`; for one variable `${x//a/b}` |
| One value, one line, already in a variable | Bash alone. Do not start a process |
| Unique, frequent, compare | `sort`, `uniq`, `comm` |
| More than about 20 lines of `awk` | Python |

`cut` has one weak point: two spaces in a row are an empty column for it. For tables from `ps` or `df`, take `awk`.

## Worked example

**Problem:** each morning, Mira wants to know: how many requests, how many errors in percent, the three slowest pages on average. From a log of any size.

1. **First decide who does what.** `awk` reads the large file once and makes a small list. Bash takes care of arguments and errors.
2. **One line per page:** number, errors, average time.

   ```bash
   awk '{ n[$2]++; t[$2] += $4; if ($3 >= 500) e[$2]++ }
     END { for (p in n) printf "%s\t%d\t%d\t%.1f\n", p, n[p], e[p], t[p] / n[p] }' shop.log | sort
   ```

   ```text
   /img/cup.png	1	0	20.0
   /menu	4	1	606.2
   /order	2	1	1070.0
   ```

   A tab as separator is good here, because pages do not contain one.
3. **Now the script around it:**

   ```bash title="morning.sh"
   #!/usr/bin/env bash
   set -u -o pipefail
   log=${1:?usage: morning.sh LOGFILE [NUMBER]}
   top=${2:-3}
   [[ -s $log ]] || { echo "$log: missing or empty" >&2; exit 1; }

   awk '
     NF != 4 { bad++; next }
     { n++; if ($3 >= 500) err++ }
     END {
       if (!n) exit 1
       printf "%d requests, %.1f%% errors\n", n, 100 * err / n
       if (bad) printf "%d lines not understood\n", bad > "/dev/stderr"
     }
   ' "$log" || { echo "no usable line in $log" >&2; exit 1; }

   echo "slowest pages:"
   awk 'NF == 4 { n[$2]++; t[$2] += $4 }
     END { for (p in n) printf "%.1f\t%s\n", t[p] / n[p], p }' "$log" |
     sort -rn | awk -v top="$top" 'NR <= top { printf "  %7.1f ms  %s\n", $1, $2 }'
   ```

   `awk` can redirect by itself: `> "/dev/stderr"` behind a `printf` sends this one line to the error channel. The name of the file is a text here, so it stands in quotes.

4. **Test, also with a broken line:**

   ```bash
   echo "broken line" >> shop.log
   ./morning.sh shop.log 2
   echo "exit code $?"
   ```

   ```text
   1 lines not understood
   7 requests, 28.6% errors
   slowest pages:
      1070.0 ms  /order
       606.2 ms  /menu
   exit code 0
   ```

   (On your screen, the line `1 lines not understood` may come second. It uses the error channel, and the two channels have no common order.)

5. **Why `awk 'NR <= top'` and not `head`?** With `pipefail` and very long lists, `head` leaves early, and `sort` gets a broken pipe. You remember code 141. Here, everybody reads to the end.

## Demo lab

Files are in
[`labs/programming/bash/15-text-tools`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/15-text-tools), on your computer `/labs/15-text-tools` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/logstat.sh COMMAND FILE`, for logs in the form of this page. **No `while read` allowed.** The check script looks for it.

1. `logstat.sh pages FILE`: number and page, the most frequent first, equal numbers in alphabetical order of the page: `4 /menu`.
2. `logstat.sh slow FILE MS`: all lines with a time of more than MS, the slowest first. Exit code 1 if there is none.
3. `logstat.sh errors FILE`: for each address with a code of 500 or more: address and number, sorted by address.
4. `logstat.sh new FILE KNOWN`: all addresses that are in the log but not in the file KNOWN (one address per line, not sorted). Each one once, sorted.
5. Everything else: exit code 2.
6. Check it: `bash /labs/15-text-tools/check.sh ~/bash/logstat.sh`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```bash title="logstat.sh"
#!/usr/bin/env bash
set -u -o pipefail
export LC_ALL=C

usage() {
  echo "usage: logstat.sh pages|errors FILE | slow FILE MS | new FILE KNOWN" >&2
  exit 2
}
(( $# >= 2 )) || usage
command=$1 file=$2
[[ -r $file ]] || { echo "cannot read $file" >&2; exit 2; }

case $command in
  pages)
    awk '{ n[$2]++ } END { for (p in n) print n[p], p }' "$file" | sort -k1,1nr -k2,2
    ;;
  slow)
    [[ ${3:-} =~ ^[0-9]+$ ]] || usage
    sort -k4,4nr "$file" |
      awk -v max="$3" '$4 > max { print; found = 1 } END { exit !found }'
    ;;
  errors)
    awk '$3 >= 500 { n[$1]++ } END { for (a in n) print a, n[a] }' "$file" | sort
    ;;
  new)
    [[ -r ${3:-} ]] || usage
    comm -23 <(cut -d' ' -f1 "$file" | sort -u) <(sort -u "$3")
    ;;
  *) usage ;;
esac
```

</details>

## Exercises

**Recall**

1. Why does `uniq` nearly always need `sort` before it?
2. What do `NR`, `NF` and `$NF` mean in `awk`?
3. What is the difference between `-k2` and `-k2,2` in `sort`?

**Apply**

4. Print the last column of each line of `shop.log`, only for the page `/order`.
5. Print the lines 3 to 5 of a file, once with `sed` and once with `awk`.
6. Show how many processes each user has. (`ps -eo user=` prints one user per process, without a header.)

**Troubleshoot**

7. `awk "{ print $1 }" shop.log` prints whole lines. Why?
8. `ps aux | cut -d' ' -f2` prints mostly empty lines. Why?
9. `sed -i "s/^url=.*/url=$url/" app.conf` fails with `unknown option to 's'`. The variable contains `http://cup.example/a`. Why?

**Design**

10. A colleague wrote 80 lines of `awk`. When is this good, when not?
11. You have a loop that calls `sed` for each of 5,000 lines. Name two ways to change it.
12. Two teams compare lists of packages with `comm` and get different results on two machines. What do you check first?

<details>
<summary>Solutions</summary>

1. It compares only neighbours.
2. Number of the line, number of columns, content of the last column.
3. `-k2` goes from column 2 to the end of the line. `-k2,2` is only column 2.
4. ```bash
   awk '$2 == "/order" { print $NF }' shop.log
   ```

   ```text
   340
   1800
   ```

5. `sed -n '3,5p' file` and `awk 'NR >= 3 && NR <= 5' file`.
6. `ps -eo user= | sort | uniq -c | sort -rn`
7. In double quotes, Bash replaces `$1` with its own first argument, which is empty. `awk` sees `{ print  }`, "print the whole line". Single quotes.
8. The columns are separated by several spaces. For `cut`, there is an empty column between two spaces. `awk '{ print $2 }'`.
9. The slashes in the address end the `s` command. Another separator, `s|...|...|`, and backslashes before `&`, `\` and `|` in the value.
10. Good, if it goes line by line, has comments, a file of its own and tests. Not good, if there are many states, nested data, or if nobody else in the team reads `awk`. Then Python.
11. Send all lines through one `sed`: `sed '...' < file`. Or use the forms of Bash such as `${x//a/b}`, if the loop is necessary for other reasons.
12. The order. Different languages sort differently, and `comm` needs both files in its own order. `LC_ALL=C` for `sort` and `comm`.

</details>

## Break-fix scenario

Time limit: 20 minutes. `broken.sh LOG LIMIT` should print each address with more than LIMIT requests.

```bash title="broken.sh"
#!/usr/bin/env bash
log=$1
limit=$2
for ip in $(cut -d' ' -f1 $log | uniq); do
  n=$(grep -c "$ip" $log)
  if [ $n > $limit ]; then
    echo "$ip $n"
  fi
done | sort -k2
```

**What Lena reports:** "Some addresses appear several times. `10.0.5.1` has requests that belong to `10.0.5.17`. The limit does nothing, but now there is a file with the name `2`. And with a large log it takes an hour."

<details>
<summary>Solution</summary>

1. `uniq` without `sort`: equal addresses that are not neighbours stay.
2. `grep "10.0.5.1"` also finds `10.0.5.17`, and each dot fits any character.
3. `[ $n > $limit ]` writes into a file. You know this one from the page about decisions.
4. `grep` reads the whole log once for **each** address. With 5,000 addresses, 5,000 times.
5. `sort -k2` sorts as text: 10 comes before 9.

All five faults disappear with one `awk`:

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
log=${1:?usage: fixed.sh LOG LIMIT}
limit=${2:?usage: fixed.sh LOG LIMIT}
awk -v limit="$limit" '
  { n[$1]++ }
  END { for (ip in n) if (n[ip] > limit) print ip, n[ip] }
' "$log" | sort -k2,2nr -k1,1
```

```bash
printf '10.0.5.17 /a\n10.0.5.1 /b\n10.0.5.17 /c\n10.0.5.1 /d\n10.0.5.17 /e\n10.0.7.3 /f\n' > small.log
./fixed.sh small.log 1
```

```text
10.0.5.17 3
10.0.5.1 2
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which belt gives the most frequent lines first?
- `uniq -c | sort`
+ `sort | uniq -c | sort -rn`
- `sort -rn | uniq -c`
! First put equal ones together, then count, then sort by the number.

? Type the sign for the last column in `awk`.
= $NF
! `NF` is the number of columns, and `$` takes the column with this number.

? Why does an `awk` program stand in single quotes?
- It is faster
+ So that Bash does not replace `$1`
- `awk` demands it
! In double quotes, `$1` would be the first argument of the script.

? How do you hand a Bash variable to `awk`?
+ `awk -v max="$max" '...'`
- `awk '... $max ...'`
- `awk "... $max ..."`
! Data stay data, and never become a part of the program.

? When does the block `END { }` run?
- After each line
- If there was an error
+ Once, after the last line
! Good for sums and reports.

? Type the option of `sort` that sorts as numbers.
= -n
! Without it, 10 comes before 9.

? `comm -23 a b`. What do you see?
+ Lines that are only in `a`
- Lines that are only in `b`
- Lines that are in both
! The columns 2 and 3 are hidden. Both files must be sorted.

? What is in `f` after `sort f > f`?
- The sorted lines
+ Nothing
- The old lines
! `>` empties the file before `sort` reads it. `sort -o f f` works.

? In `sed 's/x/a&b/'`, what does the `&` do?
- It is a normal character
- It starts a job in the background
+ It inserts the hit
! For a real `&`, write a backslash in front of it.

? A loop starts `cut` for each of 200,000 lines. What is the main cost?
+ Starting a new process each time
- Reading the file
- The pipe itself
! One `awk` for all lines needs a single start.
```

## Common mistakes

- **`grep x | awk '{print $2}'`.** One `awk '/x/ { print $2 }'` does both.
- **`cat file | awk`.** It works, but `awk '...' file` knows the name of the file, and needs one process less.
- **`$` for variables in `awk`.** In `awk`, a variable has no dollar. `$n` means "column number n".
- **`ls | xargs rm`.** Names with spaces. Take `find ... -print0 | xargs -0`, or a wildcard.

## In production

- **Containers** often have only small versions: BusyBox `awk` and `sed`, `mawk` on Debian. The basic forms on this page work there. `gensub` and `strftime` do not always. On macOS, `sed -i` without a suffix is an error. `sed -i.bak` works in both worlds.
- **Large logs** are compressed: `zcat`, `zgrep` and `zstdcat` feed the belt without unpacking to the disk.
- **An emergency:** `awk '{ print $1 }' access.log | sort | uniq -c | sort -rn | head` is the first line that many administrators type when a web server is slow. The [Linux page about text tools](/linux/19-text-tools/) has more of them for the terminal.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: dictionaries](/programming/python/07-dictionaries-and-sets/) | `Counter(...).most_common(3)` is the whole belt |
| [Go: maps](/programming/go/06-maps/) | You write the loop yourself, and it is as fast as `awk` or faster |
| [Rust: iterators](/programming/rust/20-iterators/) | Chains such as `filter().map().sum()` are belts, too, but inside one program |

## Oral questions

1. *Print the ten addresses with the most requests. Explain each part.* Strong answer: the belt, why `sort` stands there twice. ([Stations on a belt](#stations-on-a-belt))
2. *When do you take `awk` instead of a loop in Bash?* Strong answer: one process for all lines, sums, columns; Bash for starting commands. ([Mental model](#mental-model))
3. *How do you hand over a value to `awk` or `sed` safely?* Strong answer: `-v` or `ENVIRON`; three characters in `sed`; code against data. ([`awk`](#awk-the-parts-that-you-need-in-scripts))
4. *Which hosts are in list A, but not in list B?* Strong answer: `comm -23` with sorted input, `LC_ALL=C`, or `awk` with `NR == FNR`. ([Compare and join files](#compare-and-join-files))
5. *How do you change one setting in a file from a script?* Strong answer: there or not there, protect special characters, keep a copy; for YAML and JSON other tools. ([`sed`](#sed-change-lines))

## Cheat sheet

| Task | How |
| --- | --- |
| Most frequent | `sort \| uniq -c \| sort -rn \| head` |
| Sort by column 3 as a number | `sort -k3,3n` |
| Columns | `awk '{ print $2, $NF }'`, `cut -d';' -f2` |
| Condition | `awk '$3 >= 500'` |
| Sum | `awk '{ s += $4 } END { print s }'` |
| Per group | `awk '{ n[$1]++ } END { for (k in n) print n[k], k }'` |
| Value from Bash | `awk -v x="$x" '...'` |
| Only in A | `comm -23 <(sort A) <(sort B)` |
| Join | `join <(sort A) <(sort B)` |
| Lines 5 to 8 | `sed -n '5,8p'` |
| Replace in the file | `sed -i.bak 's/a/b/g' file` |
| Arguments from lines | `xargs -d '\n' -r command` |

## Primary sources

- [GNU awk manual](https://www.gnu.org/software/gawk/manual/gawk.html)
- [GNU sed manual](https://www.gnu.org/software/sed/manual/sed.html)
- `man sort`, `man comm`, `man join`, `man xargs`

```next
Columns, sums, comparisons: all good, as long as the data come in lines.
On Monday, Mira signs a contract with a delivery service. "They have an API," she says and hands Lena a piece of paper with an address. Lena asks the address with `curl`. The answer is one single line, 40,000 characters long, full of brackets.
/programming/bash/16-json-and-apis/ | JSON and web services
```
