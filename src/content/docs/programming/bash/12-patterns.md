---
title: Regular expressions
description: Describe what a text must look like, check input with =~, take parts out of it, and use the same patterns in grep and sed.
sidebar:
  label: Regular expressions
  order: 12
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
"Order BC-2026-O417 does not exist," writes the supplier. Lena compares it with her list for ten minutes. The number is right. Then Mira sees it: the O is a letter, not a zero.
"Can the computer not see this?" It can, if you tell it exactly what a right number looks like. In words, you would say: "The letters BC, a minus, four digits, a minus, four digits, and nothing else."
There is a language that says exactly this sentence in 22 characters.
```

```guess
? What does the pattern `[0-9]+` find in the text `table 12, 3 cups`?
- Every number, at once
+ `12`
- `12, 3`
! It means "one or more digits in a row", and Bash gives you the first place from the left where this is true. The comma ends it.
```

## The basics first

### A description, sign by sign

A **regular expression** (short: regex) describes what a text looks like. In Bash, you compare with `=~` inside of `[[ ]]`:

```bash title="order1.sh"
#!/usr/bin/env bash
pattern='^BC-[0-9]{4}-[0-9]{4}$'
for nr in BC-2026-0417 BC-2026-O417 "xBC-2026-0417" BC-26-417; do
  if [[ $nr =~ $pattern ]]; then
    echo "right: $nr"
  else
    echo "wrong: $nr"
  fi
done
```

```bash
./order1.sh
```

```text
right: BC-2026-0417
wrong: BC-2026-O417
wrong: xBC-2026-0417
wrong: BC-26-417
```

```boxes
title Read the pattern from left to right
row
seg ^ | the beginning of the text | purple
seg BC- | exactly these characters | blue
seg [0-9] | one digit | green
seg {4} | four times | orange
seg - | a minus | blue
seg [0-9]{4} | four digits | green
seg $ | the end of the text | purple
```

### The nine signs that you need

| Sign | Meaning | Example | Fits |
| --- | --- | --- | --- |
| `.` | Any one character | `t.a` | `tea`, `t-a` |
| `[abc]`, `[0-9]` | One of these | `[tT]ea` | `tea`, `Tea` |
| `[^0-9]` | One, but none of these | `[^0-9]` | `x`, a space |
| `*` | The thing before, any number of times, also zero | `ab*` | `a`, `ab`, `abbb` |
| `+` | The thing before, at least once | `[0-9]+` | `7`, `2026` |
| `?` | The thing before, once or not at all | `cups?` | `cup`, `cups` |
| `{2}`, `{2,4}`, `{2,}` | Exactly 2 times, 2 to 4 times, at least 2 times | `[0-9]{2}` | `42` |
| `^`, `$` | Beginning, end | `^tea$` | Only `tea` |
| `(a\|b)` | a or b, as a group | `(tea\|cake)` | `tea`, `cake` |

### Do not mix them up

Bash has **two** languages for patterns, and they use the same signs in different ways:

| | For file names, `==`, `case`, `${x#...}` | Regular expression, `=~`, `grep`, `sed` |
| --- | --- | --- |
| Any text | `*` | `.*` |
| One character | `?` | `.` |
| A real dot | `.` | `\.` |
| None of these | `[!abc]` | `[^abc]` |
| Compares | The whole text | Any part of it, unless you write `^` and `$` |

`^` has two meanings: at the beginning of the pattern it is "the beginning of the text", and directly behind `[` it is "not". Inside `[ ]`, the signs `.`, `+`, `*` and `?` are ordinary characters, and a minus belongs at the end: `[a-z.+-]`.

The last line of the table is the important one. `[[ abc123 =~ [0-9]+ ]]` is true, because there are digits **somewhere**. To check an input, always write `^` and `$`.

:::tip[First visit?]
The table with the nine signs, `^...$` for checks, the pattern in a variable, and `BASH_REMATCH` for the parts. The three dialects of `grep` and `sed` are a thing to look up.
:::

## Why this matters

A form accepted names of branches, checked with `[[ $name =~ [a-z]+ ]]`. It looked good in all tests. Then somebody typed `x; rm -rf ~`. The check said: fine, there are letters in it. The name went into a command on another server.

Two signs were missing, `^` and `$`. A check that looks only for something good in the text is no check. It must describe the **whole** text.

## Objectives

After this page you can:

- read and write regular expressions for numbers, dates, names and versions
- check input completely, from the beginning to the end
- take parts out of a text with groups and `BASH_REMATCH`
- use the same patterns in `grep` and `sed`, and know their dialects
- say when a regular expression is the wrong tool

## Prerequisites

- [Working with text](/programming/bash/10-text/), [Decisions](/programming/bash/05-decisions/)

## Mental model

```mermaid
flowchart LR
  T["Text"] --> M["Try the pattern at the first character"]
  M -->|"fits"| L["Take as much as possible"]
  L --> Y["Yes, exit code 0. Parts are in BASH_REMATCH"]
  M -->|"does not fit"| N["Go one character to the right"]
  N --> M
  N -->|"end of the text"| X["No, exit code 1"]
```

Imagine a stencil that you move over the text from left to right. At the first place where it fits, you stop. The signs `*` and `+` are **greedy**: they stretch the stencil as far as it goes.

## In depth

### The pattern in a variable, without quotes

```bash title="quotes.sh"
#!/usr/bin/env bash
x="cup 42"
[[ $x =~ [0-9]+ ]]   && echo "1: yes"
[[ $x =~ "[0-9]+" ]] && echo "2: yes"
re='cup [0-9]+'
[[ $x =~ $re ]]      && echo "3: yes"
```

```bash
./quotes.sh
```

```text
1: yes
3: yes
```

In quotes, the pattern becomes a normal text. Number 2 looks for the characters `[0-9]+`, and does not find them. A space in the pattern would be a problem without quotes. The way out for both: put the pattern into a variable with **single quotes**, and use the variable **without** quotes. This is one of the few places where the quotes must be missing. (You know the other one: a file pattern after `==`.)

If the pattern itself is broken, `[[ =~ ]]` answers with code 2, and in an `if` this looks like "no". So test a pattern that comes from somebody else once at the start: `[[ "" =~ $re ]]`, and stop on code 2.

### Take parts out: groups

Round brackets make a **group**. After a hit, the array `BASH_REMATCH` holds the whole hit at place 0, and the groups from place 1 on:

```bash title="parts.sh"
#!/usr/bin/env bash
re='^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9:]+)'
line="2026-12-24T09:12:07 harbour started"
if [[ $line =~ $re ]]; then
  echo "all:   ${BASH_REMATCH[0]}"
  echo "year:  ${BASH_REMATCH[1]}"
  echo "month: ${BASH_REMATCH[2]}"
  echo "time:  ${BASH_REMATCH[4]}"
fi
```

```bash
./parts.sh
```

```text
all:   2026-12-24T09:12:07
year:  2026
month: 12
time:  09:12:07
```

One comparison checks the form **and** cuts the parts. (`${name[1]}` takes one place of an array. The next page is about them.) Copy the values at once, because the next `=~` overwrites them.

The groups are counted by their opening bracket, also if they are inside each other:

```bash title="version.sh"
#!/usr/bin/env bash
re='^v?([0-9]+)\.([0-9]+)(\.([0-9]+))?$'
for v in v1.4.2 2.0 1.x; do
  if [[ $v =~ $re ]]; then
    echo "$v: major ${BASH_REMATCH[1]}, minor ${BASH_REMATCH[2]}, patch ${BASH_REMATCH[4]:-0}"
  else
    echo "$v: not a version"
  fi
done
```

```bash
./version.sh
```

```text
v1.4.2: major 1, minor 4, patch 2
2.0: major 2, minor 0, patch 0
1.x: not a version
```

`(\.([0-9]+))?` means: "a dot and digits, but maybe not". The group 3 has the dot in it, group 4 only the digits. If this part is missing, both are empty.

### Greedy

```bash title="greedy.sh"
#!/usr/bin/env bash
line='<b>tea</b> and <b>cake</b>'
greedy='<b>(.*)</b>'
modest='<b>([^<]*)</b>'
[[ $line =~ $greedy ]] && echo "1: ${BASH_REMATCH[1]}"
[[ $line =~ $modest ]] && echo "2: ${BASH_REMATCH[1]}"
```

```bash
./greedy.sh
```

```text
1: tea</b> and <b>cake
2: tea
```

```boxes
title How far does the group reach?
row .*
seg <b> | begin | gray
seg tea</b> and <b>cake | the group runs to the last end | red | 6
seg </b> | end | gray
row [^<]*
seg <b> | begin | gray
seg tea | stops before the first < | green
seg </b> | end | gray
seg and <b>cake</b> | not touched | gray | 4
```

`.*` took as much as it could, up to the **last** `</b>`. The cure is to say what may **not** be inside: `[^<]*`, "anything but a `<`". This trick works in every tool. Take it whenever you want to write `.*`.

### Classes and words

| You write | Fits |
| --- | --- |
| `[[:digit:]]` | A digit |
| `[[:alpha:]]`, `[[:alnum:]]` | A letter, a letter or digit, also `é` if the language is set |
| `[[:space:]]` | Space, tab and others |
| `[[:upper:]]`, `[[:lower:]]` | Upper case, lower case |
| `[a-zA-Z_][a-zA-Z0-9_]*` | A name as for a variable |

To compare without caring about upper and lower case, `shopt -s nocasematch`. It is valid for all following comparisons, also for `case`. Switch it off again with `shopt -u`.

:::note[`\d`, `\w` and `\b`]
You see them in many examples on the internet. They come from Perl. In Bash, `\d` does not work. Whether `\w` and `\b` work depends on the system. Use the classes from the table.
:::

### The same patterns in `grep`

```bash title="grep1.sh"
#!/usr/bin/env bash
cat > app.log <<'END'
09:12:07 INFO  order BC-2026-0417 from 10.0.5.17
09:12:09 ERROR order BC-2026-O418 is not valid
09:13:40 INFO  order BC-2026-0419 from 10.0.5.9
END
grep -E 'BC-[0-9]{4}-[0-9]{4}' app.log
echo "--"
grep -oE '([0-9]{1,3}\.){3}[0-9]{1,3}' app.log
echo "--"
grep -cE '^[0-9:]+ ERROR' app.log
```

```bash
./grep1.sh
```

```text
09:12:07 INFO  order BC-2026-0417 from 10.0.5.17
09:13:40 INFO  order BC-2026-0419 from 10.0.5.9
--
10.0.5.17
10.0.5.9
--
1
```

- `-E` switches on this language, called **extended** regular expressions. Without it, `+`, `?`, `{}`, `()` and `|` are normal characters.
- `-o` prints only the hit, not the whole line. `-c` counts the lines.
- `grep` asks for each line. Without `^` and `$`, a hit anywhere in the line is enough.

| Dialect | Where | What is special |
| --- | --- | --- |
| Basic | `grep`, `sed` | `\+`, `\?`, `\{ \}`, `\( \)` need a backslash |
| Extended | `[[ =~ ]]`, `grep -E`, `sed -E`, `awk` | As on this page |
| Perl | `grep -P`, Python, and nearly the same in Go and JavaScript | `\d`, `\w`, `\b`, `.*?` (as little as possible) |

Always write `-E`. Then you have to remember only one.

### And in `sed`: replace with groups

```bash title="sed1.sh"
#!/usr/bin/env bash
sed -E 's/BC-([0-9]{4})-([0-9]{4})/number \2 of \1/' app.log
echo "--"
date_de="24.12.2026"
sed -E 's/^([0-9]{2})\.([0-9]{2})\.([0-9]{4})$/\3-\2-\1/' <<< "$date_de"
```

```bash
./sed1.sh
```

```text
09:12:07 INFO  order number 0417 of 2026 from 10.0.5.17
09:12:09 ERROR order BC-2026-O418 is not valid
09:13:40 INFO  order number 0419 of 2026 from 10.0.5.9
--
2026-12-24
```

`s/pattern/new/` replaces the first hit in each line, and with `g` at the end all of them. `\1` and `\2` are the groups. The first command printed the line with the ERROR unchanged, because there is a letter O.

If the pattern contains slashes, take another separator: `sed -E 's#/srv/old#/srv/new#'`.

### A text of the user inside a pattern

If a part of the pattern comes from a variable, its signs have a meaning, too. A dot in `10.0.5.1` fits every character, and `10.0.5.17` also contains it:

```bash title="fixed-text.sh"
#!/usr/bin/env bash
ip="10.0.5.1"
printf '10.0.5.17 up\n10.0.5.1 up\n10x0.5.1 up\n' > ips.txt
echo "1:"; grep "$ip" ips.txt
echo "2:"; grep -wF "$ip" ips.txt
echo "3:"; awk -v ip="$ip" '$1 == ip' ips.txt
```

```bash
./fixed-text.sh
```

```text
1:
10.0.5.17 up
10.0.5.1 up
10x0.5.1 up
2:
10.0.5.1 up
3:
10.0.5.1 up
```

- `-F` (fixed) takes the text literally, and `-w` (word) only finds whole words.
- `awk` compares the first column **exactly**. This is the cleanest way. In `awk`, `$1` is the first column of the line, not the argument of your script. `-v ip="$ip"` hands over the value. And a question without an action, `$1 == ip`, prints each line for which the answer is yes. (The [page about text tools](/programming/bash/15-text-tools/) explains `awk`.)
- In Bash: `[[ $line == *"$ip"* ]]` asks for a literal part, because the variable stands in quotes.

### What a pattern cannot do

A regular expression checks the **form**, not the **meaning**. `^[0-9]{4}-[0-9]{2}-[0-9]{2}$` accepts `2026-99-99`. After the form, ask somebody who knows:

```bash title="isdate.sh"
#!/usr/bin/env bash
is_date() {
  [[ $1 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] && date -d "$1" >/dev/null 2>&1
}
for d in 2026-12-24 2026-02-30 24.12.2026 tomorrow; do
  if is_date "$d"; then echo "$d: date"; else echo "$d: no date"; fi
done
```

```bash
./isdate.sh
```

```text
2026-12-24: date
2026-02-30: no date
24.12.2026: no date
tomorrow: no date
```

`date -d TEXT` means "take this date instead of now". If there is no such day, `date` ends with an error, and we only look at its exit code.

Both halves are necessary. `date -d` alone would accept `tomorrow`. It even accepts an **empty** text: `date -d ''` gives today at midnight, with exit code 0. So a forgotten value looks like a real date. And it reads `03/04/2026` the American way, as 4 March. For a date in the order day, month, year, take it apart yourself, and hand over `2026-04-03`.

And some things have no simple pattern at all: HTML, JSON, nested brackets, real e-mail addresses. For these, there are programs that understand the format, such as `jq`.

## Worked example

**Problem:** take the slow requests out of a log. A line looks like this: `GET /menu 200 0.412s`. Slow means more than one second.

1. **Describe the line in words:** a word in capital letters, a space, a path without spaces, a space, three digits, a space, a decimal number, the letter s, the end.
2. **Translate piece by piece**, and test after each piece with `grep -E`:
   `^([A-Z]+) ([^ ]+) ([0-9]{3}) ([0-9]+)\.([0-9]+)s$`
3. **Put the brackets around the parts that you need.** The seconds before the dot are group 4. More than one second means: group 4 is at least 1. So no decimals are needed.

   ```bash title="slow.sh"
   #!/usr/bin/env bash
   set -u
   re='^([A-Z]+) ([^ ]+) ([0-9]{3}) ([0-9]+)\.([0-9]+)s$'
   nr=0 bad=0
   while IFS= read -r line; do
     (( nr++ ))
     if [[ ! $line =~ $re ]]; then
       echo "line $nr not understood: ${line@Q}" >&2
       (( bad++ ))
       continue
     fi
     path=${BASH_REMATCH[2]}
     seconds=${BASH_REMATCH[4]}
     if (( 10#$seconds >= 1 )); then
       echo "$path: ${BASH_REMATCH[4]}.${BASH_REMATCH[5]} s"
     fi
   done
   echo "$nr lines, $bad not understood" >&2
   ```

4. **Test, also with a broken line:**

   ```bash
   printf 'GET /menu 200 0.412s\nPOST /order 201 3.070s\nhello\nGET /img/a%%20b.png 200 12.9s\n' | ./slow.sh
   ```

   ```text
   /order: 3.070 s
   line 3 not understood: 'hello'
   /img/a%20b.png: 12.9 s
   4 lines, 1 not understood
   ```

5. **Why the message for lines that do not fit?** If the format changes with an update, a script without it says "no slow requests" for months.

## Demo lab

Files are in
[`labs/programming/bash/12-patterns`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/12-patterns), on your computer `/labs/12-patterns` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/checks.sh`, a file with four functions. Each one returns 0 or 1 and prints nothing.

1. `is_order X`: like `BC-2026-0417`, with any year from 2000 to 2099.
2. `is_email X`: simple rule. At least one of letters, digits, `.`, `_`, `-`, `+`, then `@`, then a domain of letters, digits, `-` and dots, with a dot and at least two letters at the end.
3. `is_ipv4 X`: four numbers with dots between them, each from 0 to 255. (First the form, then the values. Think of `10#`.)
4. `is_time X`: `00:00` to `23:59`, with two digits each. Try to do it in a pattern alone, with `( | )`.
5. Check it: `bash /labs/12-patterns/check.sh ~/bash/checks.sh`. Expected: `8 of 8 correct`.

<details>
<summary>Solution</summary>

```bash title="checks.sh"
#!/usr/bin/env bash
# Checks for input. Use: source checks.sh

is_order() {
  [[ $1 =~ ^BC-20[0-9]{2}-[0-9]{4}$ ]]
}

is_email() {
  local re='^[A-Za-z0-9._+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$'
  [[ $1 =~ $re ]]
}

is_ipv4() {
  local re='^([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})$' i
  [[ $1 =~ $re ]] || return 1
  for i in 1 2 3 4; do
    (( 10#${BASH_REMATCH[i]} <= 255 )) || return 1
  done
}

is_time() {
  [[ $1 =~ ^([01][0-9]|2[0-3]):[0-5][0-9]$ ]]
}
```

In a class such as `[._+-]`, the minus stands at the end. In the middle, it would mean "from ... to". After the loop, the last `(( ))` has the code 0, so `is_ipv4` returns 0.

</details>

## Exercises

**Recall**

1. What do `^`, `$`, `.` and `+` mean in a regular expression?
2. Why must the variable after `=~` stand without quotes?
3. What is in `BASH_REMATCH[0]`, and what in `BASH_REMATCH[2]`?

**Apply**

4. Write a pattern for prices such as `4`, `4.2` and `4.20`, but not `4.` or `.5`.
5. Print all different IP addresses from `app.log`, each one once.
6. Change `lastname, firstname` into `firstname lastname` with `sed`.

**Troubleshoot**

7. `[[ $x =~ \d+ ]]` does not find the digits in `cup 42`. Why?
8. `grep 'a|b' file` finds nothing, although there are lines with `a`. Why?
9. `[[ $port =~ [0-9]{1,5} ]]` accepts `80; reboot`. What is missing?

**Design**

10. Somebody wants to take the title out of an HTML page with a regular expression. What do you answer?
11. A pattern has 90 characters, and nobody understands it. Name three ways to make it readable.
12. Your check refuses `O'Brien` and `Zoë` as names of customers. What was the mistake in thinking?

<details>
<summary>Solutions</summary>

1. The beginning, the end, any one character, "the thing before, at least once".
2. In quotes, it is taken as a literal text.
3. The whole hit, and the text of the second group.
4. `^[0-9]+(\.[0-9]{1,2})?$`
5. ```bash
   grep -oE '([0-9]{1,3}\.){3}[0-9]{1,3}' app.log | sort -u
   ```

   ```text
   10.0.5.17
   10.0.5.9
   ```

6. `sed -E 's/^([^,]+), *(.+)$/\2 \1/'`
7. `\d` comes from Perl. In Bash, write `[0-9]` or `[[:digit:]]`.
8. Without `-E`, `|` is a normal character. `grep -E 'a|b'`.
9. `^` and `$`. Without them, a hit somewhere is enough.
10. For one page of your own that never changes, it may do. In general, no: line breaks, attributes, comments. Take a program that understands HTML, for example a few lines of Python.
11. Put the parts into variables with names and join them (`year='20[0-9]{2}'`). Two simple checks instead of one large one. A comment with examples that fit and that do not. And a test with exactly these examples.
12. The pattern described what the author had seen, not what exists. Do not check names of people for "right" characters. Check only what can do harm for your use, and quote everything.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` reads lines such as `table 12: 3 guests` and prints the sum of the guests.

```bash title="broken.sh"
#!/usr/bin/env bash
sum=0
while read -r line; do
  if [[ $line =~ "table ([0-9]*): ([0-9]*) guests" ]]; then
    sum=$(( sum + BASH_REMATCH[1] ))
  elif [[ $line =~ closed ]]; then
    echo "closed: ${BASH_REMATCH[1]}"
  fi
done
echo "guests: $sum"
```

**What Lena reports:** "It always says 0. I removed the quotes, then there was a syntax error. And now with my repair, tables 12 and 13, with 3 and 4 guests, give 25."

<details>
<summary>Solution</summary>

1. In quotes, it is a literal text. Without quotes, the spaces and brackets are a syntax error. The pattern belongs into a variable.
2. Group 1 is the number of the table, group 2 the guests. 12 + 13 = 25.
3. `closed` has no group, so `BASH_REMATCH[1]` is empty there. A group is missing: `table ([0-9]+): closed`.
4. `[0-9]*` also fits "no digit at all". `+` is right.
5. `^` and `$` are missing, so half a line would count, too.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
re_guests='^table ([0-9]+): ([0-9]+) guests?$'
re_closed='^table ([0-9]+): closed$'
sum=0
while read -r line; do
  if [[ $line =~ $re_guests ]]; then
    sum=$(( sum + 10#${BASH_REMATCH[2]} ))
  elif [[ $line =~ $re_closed ]]; then
    echo "closed: ${BASH_REMATCH[1]}"
  else
    echo "not understood: ${line@Q}" >&2
  fi
done
echo "guests: $sum"
```

```bash
printf 'table 12: 3 guests\ntable 13: 4 guests\ntable 9: closed\ntable 1: 1 guest\ntable x\n' | ./fixed.sh
```

```text
closed: 9
not understood: 'table x'
guests: 8
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `^[0-9]+$` describe?
- A text that contains a digit
+ A text that consists only of digits, at least one
- A text with exactly one digit
! `^` and `$` tie the pattern to the whole text.

? Type the sign for "any one character" in a regular expression.
= .
! For file names, it would be `?`.

? Which operator compares with a regular expression in Bash?
- `==`
+ `=~`
- `-eq`
! Only inside `[[ ]]`.

? `re='a b+'`. How do you use it?
+ `[[ $x =~ $re ]]`
- `[[ $x =~ "$re" ]]`
- `[[ $x == $re ]]`
! In quotes, it would be a literal text.

? Which one fits `cup` and `cups`, and nothing else?
- `^cups*$`
+ `^cups?$`
- `^cup.$`
! `*` would also accept `cupsss`.

? Where is the text of the first group after a hit?
- `$1`
- `${BASH_REMATCH[0]}`
+ `${BASH_REMATCH[1]}`
! Place 0 holds the whole hit.

? Type the option of `grep` for extended regular expressions.
= -E
! Without it, `+`, `?` and `|` are normal characters.

? `<b>(.*)</b>` takes too much. What do you write instead of `.*`?
- `.+`
+ `[^<]*`
- `.`
! Say what must not be inside.

? How do you find the literal text `10.0.0.1` with `grep`?
- `grep 10.0.0.1`
+ `grep -F 10.0.0.1`
- `grep -E 10.0.0.1`
! `-F` gives no sign a special meaning.

? What does a pattern for a date **not** check?
+ Whether the day exists
- Whether there are four digits for the year
- Whether the separators are right
! Form is not meaning. Ask `date -d` afterwards.
```

## Common mistakes

- **No `^` and `$` in a check.** The most expensive one.
- **An unprotected dot:** `example.com` also fits `exampleXcom`.
- **`*` where `+` was meant.** `[0-9]*` also fits an empty text.
- **One giant pattern.** Two checks one after the other are easier to read and to repair.

## In production

- **Log tools** such as Loki, Fluent Bit and Logstash take fields out of lines with regular expressions. The same rules hold: say what does not belong inside, and watch the lines that do not fit.
- **Firewalls and web servers** use them for addresses. A forgotten `^` lets `evil.example/admin` through.
- **Slow patterns:** in languages with the Perl dialect, some patterns such as `(a+)+$` need seconds for 30 characters. Attackers use this. `grep -E` and Go do not have the problem.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: text](/programming/python/04-text/) | The module `re` with the Perl dialect. Groups can have names |
| [Rust: project grep](/programming/rust/22-project-grep/) | You build a small `grep` yourself |

## Oral questions

1. *What is the difference between a glob and a regular expression?* Strong answer: file names and whole text against any part; `*` and `.*`; where each is used. ([Do not mix them up](#do-not-mix-them-up))
2. *How do you check an input from outside?* Strong answer: the whole text with `^` and `$`, allow instead of forbid, then the meaning. ([Why this matters](#why-this-matters))
3. *What does "greedy" mean?* Strong answer: as much as possible, an example, `[^x]*`. ([Greedy](#greedy))
4. *How do you take three values out of one line of a log?* Strong answer: groups, `BASH_REMATCH`, a branch for lines that do not fit; or `awk` for large files. ([Worked example](#worked-example))
5. *`grep` with an IP address from a variable. What do you think of?* Strong answer: `-F`, `-w`, or an exact comparison of the column, quotes, `--`. ([A text of the user inside a pattern](#a-text-of-the-user-inside-a-pattern))

## Cheat sheet

| Task | How |
| --- | --- |
| Check the whole text | `[[ $x =~ ^...$ ]]` |
| Pattern with spaces | `re='a b'; [[ $x =~ $re ]]` |
| Take parts | `(...)`, then `${BASH_REMATCH[1]}` |
| Whole number, decimal | `^-?[0-9]+$`, `^[0-9]+(\.[0-9]+)?$` |
| Date | `^[0-9]{4}-[0-9]{2}-[0-9]{2}$` |
| Name of a variable | `^[a-zA-Z_][a-zA-Z0-9_]*$` |
| Only the hits of a file | `grep -oE 'pattern' file` |
| Literal, whole word | `grep -wF "$x" file` |
| Replace with groups | `sed -E 's/(a)(b)/\2\1/g'` |

## Primary sources

- [Bash manual: Conditional constructs](https://www.gnu.org/software/bash/manual/bash.html#Conditional-Constructs) (section `=~`)
- [POSIX: Regular expressions](https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap09.html)
- `man 7 regex`, `man grep`, `man sed`

```next
You describe to a machine what a right number looks like, and line 18 of `friday.sh` is no secret any more.
Now look at line 15: `declare -A n`. And at line 27: 37 numbers in round brackets, without a word of explanation. Until now, one name tag held one value. Tom ties a single tag to 37 of them.
/programming/bash/13-arrays/ | Arrays
```
