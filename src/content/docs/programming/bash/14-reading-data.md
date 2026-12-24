---
title: Reading data
description: Read files line by line without losing anything, split columns, understand the limits of CSV, and handle names with any character.
sidebar:
  label: Reading data
  order: 14
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
Mira counts the cups of the market stand by hand: 40 mint teas last Friday. Tom's script knows nothing about them.
Lena opens the file. There it is, black on white, the last line: `mint tea;40`. She runs the loop again, prints every line, and the last one does not appear. No error, no warning.
"The computer ate it," says Omar. It did not. It read the line, and then it reported: "I am done." Tom believed the second part and forgot to look at the first.
```

```guess
? A file has two lines, and no line break after the second one. How often does `while read -r line; do ... done < file` run its body?
- Twice
+ Once
- Not at all
! `read` puts the second line into the variable, but it returns 1, because it met the end of the file before a line break. The loop only looks at the 1, and stops.
```

## The basics first

### The loop that you know, piece by piece

```bash title="read1.sh"
#!/usr/bin/env bash
printf '  two spaces\nback\\slash\nno line break at the end' > notes.txt

while IFS= read -r line || [[ -n $line ]]; do
  echo "[$line]"
done < notes.txt
```

```bash
./read1.sh
```

```text
[  two spaces]
[back\slash]
[no line break at the end]
```

```boxes
title Each piece has one job. Leave it out, and one kind of line breaks
row
seg while | as long as it works | blue
seg IFS= | keep spaces at the edges | green
seg read -r | keep backslashes | orange
seg line | the name of the variable
seg or -n | do not lose the last line | red
```

This is what happens if a piece is missing:

```bash title="read2.sh"
#!/usr/bin/env bash
echo "1. Only read:"
while read line; do echo "[$line]"; done < notes.txt
echo "2. With -r:"
while read -r line; do echo "[$line]"; done < notes.txt
echo "3. With IFS= and -r:"
while IFS= read -r line; do echo "[$line]"; done < notes.txt
```

```bash
./read2.sh
```

```text
1. Only read:
[two spaces]
[backslash]
2. With -r:
[two spaces]
[back\slash]
3. With IFS= and -r:
[  two spaces]
[back\slash]
```

1. Without `-r`, `read` takes `\s` as a protected `s`, and the backslash is gone.
2. Without `IFS=`, `read` cuts off spaces at the beginning and at the end.
3. Without `|| [[ -n $line ]]`, the last line is missing in all three.

### Why the last line is lost

In a text file, every line **ends** with a line break. It is the full stop of a line. Many programs, export functions and people leave out the last one.

```scene
title The line is there, but nobody looks at it
a file 0,0.6 "File" "tea, 40, then the end"
b gear 34,0.6 "read" "fills the variable"
c question 68,0.6 "Exit code" "1 = the end"
d person 100,0.6 "while" "asks the code"
step `read` takes the last line. The variable is filled correctly. | a>b "tea, 40" green | hi b
step But there was no line break, only the end of the file. So `read` returns 1. | b>c "1" orange | hi c
step `while` sees the 1 and ends. Nobody looks into the variable. | c>d "stop" red | hi d
step The missing question is: "But is there still something in it?" This is what `[[ -n $line ]]` asks. | b>d "tea, 40" green | hi b,d
```

### Split columns

If you give `read` several names, it cuts the line at the characters in `IFS`:

```bash
while IFS=';' read -r day drink cups; do
  echo "$drink: $cups on $day"
done <<'END'
2026-12-18;flat white;171
2026-12-18;mint tea;22
END
```

```text
flat white: 171 on 2026-12-18
mint tea: 22 on 2026-12-18
```

The last name gets the **whole rest** of the line. If you do not need the rest, let a variable with the name `_` collect it, as Tom does: `read -r day drink cups _`.

:::tip[First visit?]
Learn one line by heart: `while IFS= read -r line || [[ -n $line ]]; do ... done < file`. For columns, replace `IFS=` by `IFS=';'`. The part about CSV will save you a bad day later. Zero bytes can wait.
:::

## Why this matters

Look at line 17 of `friday.sh`: `while IFS=';' read -r day drink cups _; do`. There is an `IFS`, there is a `-r`, but nothing after it. Now see what this does to the special of the week. Two small files, and the one of the market has no line break at the end:

```bash title="market.sh"
#!/usr/bin/env bash
mkdir -p week
printf '2026-12-25;chai latte;12\n2026-12-25;mint tea;11\n' > week/harbour.csv
printf '2026-12-25;chai latte;25\n2026-12-25;mint tea;40' > week/market.csv

add() { if [[ $2 =~ ^[0-9]+$ ]]; then n[$1]=$(( ${n[$1]:-0} + 10#$2 )); fi; }
show() { for drink in "${!n[@]}"; do echo "${n[$drink]} $drink"; done | sort -n; }

echo "As Tom reads:"
declare -A n=()
for f in week/*.csv; do
  while IFS=';' read -r day drink cups _; do
    add "$drink" "$cups"
  done < "$f"
done
show

echo "Complete:"
n=()
for f in week/*.csv; do
  while IFS=';' read -r day drink cups _ || [[ -n $day ]]; do
    add "$drink" "$cups"
  done < "$f"
done
show
```

```bash
./market.sh
```

```text
As Tom reads:
11 mint tea
37 chai latte
Complete:
37 chai latte
51 mint tea
```

Remember what Tom does with this list: he takes the first line. With the lost line, the mint tea goes on the board at half price, although it is not the drink that nobody wants. The chai latte is. **One missing line break, and the wrong drink wins.**

No error in the log, no strange number. Faults of this kind are found by people who count cups, or never.

## Objectives

After this page you can:

- read any text file line by line and lose nothing
- split columns, skip headers, comments and empty lines
- say where splitting a CSV file in Bash ends, and what to take instead
- keep the input of a loop safe from the commands in it
- work with file names that contain any character

## Prerequisites

- [Arrays](/programming/bash/13-arrays/), [Streams and pipes](/programming/bash/08-streams/)

## Mental model

```mermaid
flowchart LR
  F["File"] -->|"one line"| R["read"]
  R -->|"cut at IFS"| V["Variables"]
  R -->|"exit code"| W{"0?"}
  W -->|"yes"| B["Body of the loop"]
  W -->|"no, but there is text"| B
  W -->|"no, and empty"| E["End"]
  B --> R
```

`read` gives **two** answers: the content in the variables, and the exit code that says how it ended. A careful loop looks at both.

## In depth

### Header, comments, empty lines

```bash title="config.sh"
#!/usr/bin/env bash
cat > shops.conf <<'END'
# name    port  owner

harbour   8081  Omar
  # closed until spring
market    8083  Lena   # moved
END

nr=0
while read -r name port owner || [[ -n $name ]]; do
  (( nr++ ))
  if [[ -z $name || $name == \#* ]]; then
    continue
  fi
  owner=${owner%%#*}
  echo "line $nr: $name on $port, owner ${owner%% *}"
done < shops.conf
```

```bash
./config.sh
```

```text
line 3: harbour on 8081, owner Omar
line 5: market on 8083, owner Lena
```

- A line that begins with `#` is a comment. In a pattern, a bare `#` could begin a comment of Bash itself, so it is written `\#`.
- `${owner%%#*}` cuts away a comment behind the name, and `${owner%% *}` the spaces that stood before it.
- Here `IFS` stays as it is. Spaces and tabs separate, and **several in a row count as one**. This is right for tables that people have aligned.
- With a visible separator such as `;`, two in a row mean an **empty column**. This is right for exported data.
- A header line: put `read -r _` before the loop, inside the same braces, or skip it with `tail -n +2 file`, "from line 2 on".

```bash
printf 'day;cups\nMon;3\nTue;5\n' > cups.csv
{
  read -r header
  while IFS=';' read -r day cups; do echo "$day has $cups"; done
} < cups.csv
```

```text
Mon has 3
Tue has 5
```

The curly brackets give both commands the same input. The first `read` takes the header, the loop takes the rest.

:::caution[A tab is a space for `read`]
Tab, space and line break are special for `IFS`: also if you write `IFS=$'\t'`, several tabs in a row count as **one**. An empty column in a file with tabs disappears, and all columns after it move to the left. Use `awk -F'\t'`, or change the tabs first: `tr '\t' ';' < file`, if there is no `;` in the data.
:::

### CSV: simple until somebody writes a comma

```bash title="csv.sh"
#!/usr/bin/env bash
cat > orders.csv <<'END'
nr,customer,total
1,Omar,12
2,"Hotel Sun, Harbour",340
3,"The ""Old"" Mill",55
END
echo "Bash:"
tail -n +2 orders.csv | while IFS=, read -r nr customer total; do
  echo "$nr | $customer | $total"
done
echo "Python:"
python3 -c '
import csv, sys
rows = csv.reader(sys.stdin)
next(rows)
for nr, customer, total in rows:
    print(nr, customer, total, sep=" | ")
' < orders.csv
```

```bash
./csv.sh
```

```text
Bash:
1 | Omar | 12
2 | "Hotel Sun |  Harbour",340
3 | "The ""Old"" Mill" | 55
Python:
1 | Omar | 12
2 | Hotel Sun, Harbour | 340
3 | The "Old" Mill | 55
```

(You do not need to understand the lines of Python. They read the table with a finished tool for CSV, skip the header, and print the columns.)

Real CSV has quotes: a comma inside of quotes is text, and `""` means one quote. A value may even contain a line break. `read` knows nothing of all this.

| Your file | Take |
| --- | --- |
| Made by you, no separators or quotes in the values | `IFS=... read` or `awk` |
| From a spreadsheet, a bank, a customer | A program that knows CSV: Python with `csv`, or `mlr` (Miller), which you must install |
| You can choose the format | JSON with `jq`, which is the topic of the [page about web services](/programming/bash/16-json-and-apis/) |

**When you write a CSV yourself** from texts that strangers typed: a spreadsheet program runs a value that begins with `=`, `+`, `-` or `@` as a formula. Quotes do not prevent it. Put a `'` in front of such values. (Leave real negative numbers alone.)

And a second trap: spreadsheets on Windows write `\r\n` at the end of the line, and sometimes three invisible bytes at the beginning (the "BOM"). Remove both before you read:

```bash
printf '\xef\xbb\xbfname;cups\r\ntea;4\r\n' > win.csv
sed $'1s/^\xef\xbb\xbf//; s/\r$//' win.csv | cat -A
```

```text
name;cups$
tea;4$
```

The `sed` line has two commands, with a `;` between them. `1s/^\xef\xbb\xbf//` works only in line 1 (the `1` in front), and deletes the three bytes at the beginning. `\xef` is a way to write one byte. `s/\r$//` deletes the `\r` at the end of each line.

`cat -A` makes the invisible visible: `$` is the end of a line, `^M` would be the `\r`. It is gone.

### Somebody eats my input

Three hosts, but the loop handles only the first one:

```bash title="eaten.sh"
#!/usr/bin/env bash
printf 'web1\nweb2\nweb3\n' > hosts.txt
ask() { cat > /dev/null; echo "asked $1"; }     # like ssh: reads its input

echo "wrong:"
while read -r h; do ask "$h"; done < hosts.txt

echo "right, way 1:"
while read -r h; do ask "$h" < /dev/null; done < hosts.txt

echo "right, way 2:"
while read -r h <&3; do ask "$h"; done 3< hosts.txt < /dev/null
```

```bash
./eaten.sh
```

```text
wrong:
asked web1
right, way 1:
asked web1
asked web2
asked web3
right, way 2:
asked web1
asked web2
asked web3
```

All commands in the loop share the standard input with `read`. A command that reads, such as `ssh`, `ffmpeg` or `docker run -i`, swallows the rest of the list.

1. Give the hungry command something else: `< /dev/null`. For `ssh`, the option `-n` does the same.
2. Or read the list over a channel of its own: `3< file` opens it with the number 3, and `read ... <&3` takes from there. (`read -u 3` is the same.) Now the standard input is free for something else. Here it is `/dev/null`, so that `ask` finds nothing to swallow. Leave the `< /dev/null` out, and you can even ask a question on the keyboard in the loop.

:::caution[Never write into the file that you are reading]
`while read ...; do ... >> list.txt; done < list.txt` also reads its own new lines, and may never end. Write into a second file, or read the whole list first with `mapfile`.
:::

### `mapfile`: everything at once

```bash
printf 'b\na\n\nc' > list.txt
mapfile -t lines < list.txt
echo "${#lines[@]} lines, the last: ${lines[-1]}"
```

```text
4 lines, the last: c
```

`mapfile` does **not** lose the last line. For files that fit easily into memory, it is the shortest right solution. Use `while read` if the file is large, or if the data arrive slowly, as with `tail -f`.

### Names with everything in them

You know the problem from the page about files: a name may contain a line break, so a list with one name per line can lie. There, `mapfile` was the way out. Here is the same as a loop. (Without the `sort`, it would not even have to wait for the whole list.)

```bash title="zero.sh"
#!/usr/bin/env bash
mkdir -p strange && touch strange/tea.txt $'strange/two\nlines.txt'
echo "with lines:"
find strange -type f | while IFS= read -r f; do echo "[$f]"; done | sort
echo "with zero bytes:"
while IFS= read -r -d '' f; do
  echo "[${f@Q}]"
done < <(find strange -type f -print0 | sort -z)
```

```bash
./zero.sh
```

```text
with lines:
[lines.txt]
[strange/tea.txt]
[strange/two]
with zero bytes:
['strange/tea.txt']
[$'strange/two\nlines.txt']
```

- `-print0` puts a zero byte after each name instead of a line break.
- `read -d ''` reads up to a zero byte. (`-d` is the character at which `read` stops.)
- Its friends: `sort -z`, `grep -z`, `xargs -0`, `mapfile -d ''`.

(If the output of a `$( )` contains one, Bash leaves it out, and warns: `ignored null byte in input`.)

A variable can never hold a zero byte. For this reason it is the perfect separator, and for the same reason Bash cannot read pictures or programs into variables.

### Fixed widths and single characters

| Task | How |
| --- | --- |
| Only N characters | `read -r -n 1 key`, stops earlier at a line break |
| Exactly N characters | `read -r -N 4 code`, also over line breaks |
| At most S seconds | `read -r -t 5 answer`, exit code above 128 if the time is over |
| Without showing it | `read -r -s password` |
| Into an array | `IFS=, read -r -a parts` |
| A column at a fixed place | `${line:10:8}`, after reading the whole line |

### Two files side by side

```bash
printf 'tea\ncake\n' > names.txt; printf '320\n450\n' > prices.txt
while read -r name <&3 && read -r price <&4; do
  echo "$name costs $price"
done 3< names.txt 4< prices.txt
```

```text
tea costs 320
cake costs 450
```

`paste -d';' names.txt prices.txt` glues them together line by line, and is often easier.

## Worked example

**Problem:** the supplier sends a file with prices. Some lines are broken. Mira wants to import the good ones, and get a list of the bad ones with line numbers. Nothing may disappear silently.

1. **Look at the data first.** Never write a loop before you have seen the file with `head` and `cat -A`.
2. **Decide what a good line is:** exactly three columns, an article number, a name that is not empty, a price in cents as a whole number.
3. **Count everything.** Good + bad + empty must be the number of lines. The last line prints all four numbers, so everybody can check that nothing disappeared.

   ```bash title="import.sh"
   #!/usr/bin/env bash
   set -u
   file=${1:?usage: import.sh FILE}
   [[ -f $file && -r $file ]] || { echo "cannot read $file" >&2; exit 2; }
   nr=0 good=0 bad=0 empty=0

   while IFS= read -r line || [[ -n $line ]]; do
     (( nr++ ))
     line=${line%$'\r'}
     if [[ -z $line ]]; then
       (( empty++ ))
       continue
     fi
     IFS=';' read -r id name price _ <<< "$line"
     if [[ $id =~ ^[0-9]+$ && -n $name && $price =~ ^[0-9]+$ && $line != *\;*\;*\;* ]]; then
       (( good++ ))
       printf '%s\t%s\t%d\n' "$id" "$name" "$(( 10#$price ))"
     else
       (( bad++ ))
       echo "$file:$nr: ${line@Q}" >&2
     fi
   done < "$file"

   echo "$nr lines: $good good, $bad bad, $empty empty" >&2
   (( bad == 0 ))
   ```

4. **Test with all kinds of dirt at once:**

   ```bash
   printf '10;oat milk;890\r\n\n11;;500\n12;tea;12,50\n13;cake;0450;x\n14;beans;0990' > prices.csv
   ./import.sh prices.csv
   echo "exit code $?"
   ```

   ```text
   10	oat milk	890
   prices.csv:3: '11;;500'
   prices.csv:4: '12;tea;12,50'
   prices.csv:5: '13;cake;0450;x'
   14	beans	990
   6 lines: 2 good, 3 bad, 1 empty
   exit code 1
   ```

5. **Notice four things.** Three separators mean a fourth column, even an empty one, and `*\;*\;*\;*` asks for exactly this. The whole line is read first, and split afterwards. So the message can show the original. The messages have the form `file:line:`, which every editor understands. And the last line of the script is the exit code: a file with broken lines is not a success.

## Demo lab

Files are in
[`labs/programming/bash/14-reading-data`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/14-reading-data), on your computer `/labs/14-reading-data` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/till.sh FILE...`. It reads one or more files of a till with the columns `time;drink;price`.

1. Skip empty lines and lines that begin with `#`. A `\r` at the end does not matter.
2. A good line has a time such as `09:12`, a drink, and a price of digits only. No fourth column.
3. Bad lines go to the error channel as `FILE:LINE: bad line`. The number of the line begins again with 1 in each file.
4. At the end, print two lines: `N sales, total T`, and `last: DRINK`, the drink of the last good line. Without a good line, print only `0 sales, total 0`.
5. No line may be lost at the end of a file.
6. Exit code: 0 if all is good, 1 if there was a bad line, 2 without arguments or if a file cannot be read. For an unreadable file, print `cannot read FILE` and stop.
7. Check it: `bash /labs/14-reading-data/check.sh ~/bash/till.sh`. Expected: `9 of 9 correct`.

<details>
<summary>Solution</summary>

```bash title="till.sh"
#!/usr/bin/env bash
set -u
if (( $# == 0 )); then
  echo "usage: till.sh FILE..." >&2
  exit 2
fi
sales=0 total=0 last="" bad=0

for file in "$@"; do
  if [[ ! -f $file || ! -r $file ]]; then
    echo "cannot read $file" >&2
    exit 2
  fi
  nr=0
  while IFS= read -r line || [[ -n $line ]]; do
    (( nr++ ))
    line=${line%$'\r'}
    if [[ -z $line || $line == \#* ]]; then
      continue
    fi
    IFS=';' read -r time drink price _ <<< "$line"
    if [[ $time =~ ^[0-9]{2}:[0-9]{2}$ && -n $drink && $price =~ ^[0-9]+$ && $line != *\;*\;*\;* ]]; then
      (( sales++ ))
      (( total += 10#$price ))
      last=$drink
    else
      echo "$file:$nr: bad line" >&2
      (( bad++ ))
    fi
  done < "$file"
done

echo "$sales sales, total $total"
if (( sales > 0 )); then
  echo "last: $last"
fi
(( bad == 0 ))
```

</details>

## Exercises

**Recall**

1. What do `IFS=` and `-r` protect in `IFS= read -r line`?
2. Why does `read` return 1 for a last line without a line break?
3. What does `read -d ''` do?

**Apply**

4. Print a file with line numbers, using only Bash.
5. Print all users from `/etc/passwd` whose number (column 3) is at least 1000.
6. Read a file with `key=value` lines into an associative array. A value may contain `=`.

**Troubleshoot**

7. A loop over 40 servers with `ssh "$h" uptime` stops after the first one, without an error. Why?
8. `cat file | while read -r x; do last=$x; done; echo "$last"` prints nothing. Why? (Think of the page about streams.)
9. A file with tabs has an empty second column. In your loop, the third column stands in the second variable. Why?

**Design**

10. You receive a CSV file from a customer each night. What do you check before the import?
11. `mapfile` or `while read` for a log file of 20 GB?
12. Write the rule "nothing may disappear silently" as three concrete demands to a script.

<details>
<summary>Solutions</summary>

1. `IFS=` keeps spaces and tabs at the edges, `-r` keeps the backslashes.
2. It found the end of the file before the end of the line. The code means "end of file", not "nothing read".
3. It reads up to the next zero byte.
4. ```bash title="numbers.sh"
   #!/usr/bin/env bash
   nr=0
   while IFS= read -r line || [[ -n $line ]]; do
     printf '%4d  %s\n' "$(( ++nr ))" "$line"
   done < "$1"
   ```

   `++nr` adds first, and then gives the value. `nr++` gives the old value first, so the first line would get the number 0.

5. ```bash
   while IFS=: read -r user _ uid _; do
     if (( uid >= 1000 )); then echo "$user $uid"; fi
   done < /etc/passwd
   ```

   ```text
   nobody 65534
   ubuntu 1000
   mira 1001
   ```

6. ```bash
   declare -A conf=()
   while IFS='=' read -r key value || [[ -n $key ]]; do
     if [[ -n $key ]]; then conf[$key]=$value; fi
   done < <(printf 'name=blue cup\nquery=a=b&c=d')
   echo "${conf[name]} / ${conf[query]}"
   ```

   ```text
   blue cup / a=b&c=d
   ```

   The last variable gets the rest of the line, with all further `=`.
7. `ssh` reads the rest of the list from the shared input. `ssh -n`, or a channel of its own for the list.
8. The loop at the end of a pipe runs in a child process. Its variables are gone afterwards. `done < file` instead.
9. Several tabs in a row count as one for `IFS`. Use `awk -F'\t'`.
10. That it exists, is not empty and is new. That it arrived completely (number of lines, a sum at the end, or an empty extra file such as `prices.done`, which the sender creates last). The header with the names of the columns. The number of bad lines, with a limit at which you stop.
11. `while read`, because `mapfile` would keep 20 GB in memory. But better neither: `awk` or `grep` are many times faster.
12. Every line that is skipped is counted or reported with its number. The sum of all counters is compared with the number of lines. The exit code is not 0 if something was refused.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` reads a list with `name;phone;note`, and prints a list of phone numbers.

```bash title="broken.sh"
#!/usr/bin/env bash
count=0
cat "$1" | while read line; do
  name=$(echo $line | cut -d';' -f1)
  phone=$(echo $line | cut -d';' -f2)
  [ -z "$name" ] && break
  echo "$name: $phone"
  count=$((count + 1))
done
echo "$count people"
```

**What Lena reports:** "It always says `0 people`. After the first empty line, everybody is missing. The last person is missing, too. And somebody with the note `*` ... no, that one looked fine. But I do not trust it."

<details>
<summary>Solution</summary>

1. `count` lives in a child process, because of the pipe. `done < "$1"`.
2. `break` leaves the loop at an empty line. `continue` goes on with the next line.
3. No line break at the end of the file: `|| [[ -n $name ]]`.
4. `echo $line` without quotes: a `*` with spaces around it would become a list of files, and two spaces become one. Lena's feeling is right. With `read`, you need neither `echo` nor `cut`, and also no two processes per line.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
count=0
while IFS=';' read -r name phone _ || [[ -n $name ]]; do
  if [[ -z $name ]]; then
    continue
  fi
  echo "$name: $phone"
  (( count++ ))
done < "$1"
echo "$count people"
```

```bash
printf 'Omar;555 01;* a  b\n\nAnna Maria;555 02;\nLena;555 03' > people.csv
./fixed.sh people.csv
```

```text
Omar: 555 01
Anna Maria: 555 02
Lena: 555 03
3 people
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `read` do with a last line that has no line break?
- It ignores the line
+ It fills the variable and returns 1
- It waits for more input
! The content is there. Only the exit code says "end of file".

? What do you add so that the loop also handles this line?
+ `|| [[ -n $line ]]`
- `&& [[ -n $line ]]`
- `|| true`
! With `|| true`, the loop would never end.

? What does `-r` protect?
- Spaces at the edges
+ Backslashes
- The last line
! Spaces at the edges are the job of `IFS=`.

? `IFS=: read -r a b <<< "x:y:z"`. Type the value of `b`.
= y:z
! The last variable gets the whole rest.

? In a loop over hosts, `ssh` runs only for the first one. What helps?
- `ssh -t`
+ `ssh -n`
- `sleep 1`
! `ssh` reads the rest of the list. `-n` gives it an empty input.

? Which characters can a file name on Linux not contain?
- A space and a line break
- A star and a question mark
+ A slash and the zero byte
! This is why lists with zero bytes are always safe.

? Type the option of `find` that ends each name with a zero byte.
= -print0
! `read -d ''` and `xargs -0` understand it.

? A CSV line is `7,"Sun, Harbour",20`. How many columns does `IFS=,` see?
- 3
+ 4
- 1
! `read` does not know the quotes of CSV.

? What happens to an empty column if `IFS` is a tab?
+ It disappears, and the next ones move to the left
- It becomes an empty variable
- `read` returns an error
! Tabs in a row count as one, as with spaces.

? You need all lines of a small file in an array. What is the shortest right way?
- `a=($(cat file))`
+ `mapfile -t a < file`
- `read -a a < file`
! The first one cuts at spaces, the last one reads one line only.
```

## Common mistakes

- **`for line in $(cat file)`.** It gives words, not lines, and replaces stars.
- **`cat file | while`** and then using the variables after the loop.
- **Trusting `read` without a count.** Compare the number of lines with `wc -l` once. (`wc -l` counts line breaks. It also misses the last line without one!)
- **`IFS=';'` on a line of its own.** Then it stays changed for the rest of the script. Directly before `read`, it is valid only for this command.

## In production

- **Lists for loops** (hosts, customers, files) are read over channel 3 in many teams, always. Nobody has to think about what `ssh` does.
- **Files that arrive from outside** are first written as `name.part` and renamed when they are complete. Your loop only looks at finished names.
- **Large data:** a loop in Bash handles perhaps some hundred thousand lines per second at best, `awk` many times more. The next page is about this.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: files](/programming/python/09-files-and-paths/) | A loop over a file gives the last line, too. The module `csv` knows all rules of quotes |
| [Go: files](/programming/go/28-files-and-json/) | A scanner reads line by line, and you ask for errors after the loop |
| [Rust: errors](/programming/rust/15-errors/) | Each line is a result that may be an error, and you must look at it |

## Oral questions

1. *Explain `while IFS= read -r line || [[ -n $line ]]` word by word.* Strong answer: each piece with the kind of line that it saves. ([The loop](#the-loop-that-you-know-piece-by-piece))
2. *Why is `for x in $(cat file)` wrong?* Strong answer: words instead of lines, wildcards, everything in memory. ([Common mistakes](#common-mistakes))
3. *When do you not read CSV with Bash?* Strong answer: quotes, separators and line breaks in values; an example; the alternative. ([CSV](#csv-simple-until-somebody-writes-a-comma))
4. *A loop with `ssh` ends after one host.* Strong answer: shared standard input, `-n`, channel 3. ([Somebody eats my input](#somebody-eats-my-input))
5. *How do you make sure that an import loses nothing?* Strong answer: count, report with line numbers, exit code, compare. ([Worked example](#worked-example))

## Cheat sheet

| Task | How |
| --- | --- |
| Every line | `while IFS= read -r l \|\| [[ -n $l ]]; do ...; done < f` |
| Columns | `while IFS=';' read -r a b _ \|\| [[ -n $a ]]; do` |
| Skip the header | `{ read -r _; while ...; done; } < f` |
| Skip comments | `[[ -z $l \|\| $l == \#* ]] && continue` |
| Windows line end | `l=${l%$'\r'}` |
| List on channel 3 | `while read -r h <&3; do ...; done 3< hosts` |
| All names safely | `while IFS= read -r -d '' f; do ...; done < <(find . -print0)` |
| All lines in an array | `mapfile -t a < f` |
| Make invisible things visible | `cat -A f` |

## Primary sources

- [Bash manual: `read` and `mapfile`](https://www.gnu.org/software/bash/manual/bash.html#Bash-Builtins)
- [BashFAQ 001: reading a file line by line](https://mywiki.wooledge.org/BashFAQ/001)
- [RFC 4180: the CSV format](https://www.rfc-editor.org/rfc/rfc4180)

```next
You can read every line now, also the last one. Mira gets her 40 mint teas.
Then Lena takes the log of the web shop, 2 million lines, and starts a loop that calls `cut` twice for each line. She makes coffee. She drinks the coffee. The loop is still running. Omar types one short line, and it is done before Lena has put down the cup.
/programming/bash/15-text-tools/ | Text tools in scripts
```
