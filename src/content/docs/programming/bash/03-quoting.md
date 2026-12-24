---
title: Quoting
description: Why a space can break a script, what double quotes, single quotes and the backslash do, and the one rule that prevents most faults in Bash.
sidebar:
  label: Quoting
  order: 3
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 75 minutes with the lab.*

```story
A fifth branch opens for the summer: "old town". Lena types `branch="old town"`, and her new little script makes two directories, `old` and `town`.
And the report lies in `town`, without any error message.
"But I **did** use quotes," she says. She did, when she stored the value. Not when she used it.
More scripts die from this than from any other fault. You can lose it today, for the rest of your life, with one rule.
```

```guess
? `file="price list.txt"`. How many files does `rm $file` try to delete?
- One: `price list.txt`
+ Two: `price` and `list.txt`
- None, Bash reports an error
! Without quotes around `$file`, Bash cuts the value at the space after it has put it in. `rm` gets two names. If a file `price` exists, it is gone.
```

## The basics first

### Spaces cut a line into words

You order at the bar: "One flat white, one tea." The waiter must know where one thing ends and the next begins. For Bash, this border is the **space**:

```bash
mkdir demo
cd demo
touch old town
ls -1
```

```text
old
town
```

`touch` creates empty files. It got two words, so it made two files. (`ls -1`, with the digit one, prints one name per line.) Quotes say: "this is **one** word, also with the space in it":

```bash
cd ~/bash
mkdir demo2
cd demo2
touch "old town"
ls -1
```

```text
old town
```

Go back with `cd ~/bash` before you continue. All following scripts live there.

Now you can see what happened to Lena. This is her script. Look for the place where quotes are missing:

```bash title="new-branch.sh"
#!/usr/bin/env bash
branch="old town"
mkdir -p $branch
touch $branch/report.txt
```

```bash
./new-branch.sh
ls old town
```

```text
old:

town:
report.txt
```

`mkdir` got two words. `touch` got two words as well: `old` and `town/report.txt`. Remove the two directories again with `rm -r old town`:

```bash
rm -r old town
```

### A tool that shows what a command gets

You will need this small script again and again. It prints each argument in its own brackets:

```bash title="args.sh"
#!/usr/bin/env bash
echo "$# arguments"
printf '[%s]\n' "$@"
```

`$#` is the number of arguments, and `"$@"` stands for all of them. (More on the next page.) `printf '[%s]\n'` prints each one in brackets, on its own line.

```bash
./args.sh one two three
./args.sh "one two" three
```

```text
3 arguments
[one]
[two]
[three]
2 arguments
[one two]
[three]
```

### Now with a variable

Here is Lena's fault, in two lines:

```bash title="lena.sh"
#!/usr/bin/env bash
branch="old town"
./args.sh $branch
./args.sh "$branch"
```

```bash
./lena.sh
```

```text
2 arguments
[old]
[town]
1 arguments
[old town]
```

The quotes in line 2 are not stored. They only told Bash where the value begins and ends. The value itself is `old town`, nothing more. When you **use** it without quotes, Bash puts it in, and then cuts at the spaces **again**:

```scene
title Without quotes, Bash cuts the value after putting it in
a file 0,0.6 "Your line" "rm $file"
b gear 50,0.6 "Bash" "put in, then cut"
c bad 100,0.6 "rm" "two names"
step Bash puts the value in. The line is now: `rm price list.txt` | a>b "price list.txt" blue | hi b
step There are no quotes, so it cuts at each space. | | hi b
step The program gets two arguments. It cannot know that they belonged together. | b>c "price, list.txt" red | hi c
```

### The one rule

> **Put double quotes around everything that begins with `$`.** `"$name"`, `"$(command)"`, `"$@"`.

There are places where they are not necessary. There is hardly a place where they do harm. If you know only this rule, your scripts are better than half of those on the internet.

:::tip[First visit?]
Take the rule with you, and the tool `args.sh`. Read about single quotes and the backslash too. The parts about `IFS` and about quotes in quotes are for the second visit.
:::

## Why this matters

A backup script ran through all directories of the users: `for d in $(ls /home)`, and packed each one. One user had the name `anna maria`. For this user, there was never a backup, only two error messages in a log that nobody read. It came out when the disk died.

On Linux, a file name may contain **every** character except `/` and the zero byte: spaces, stars, quotes, even line breaks. Your script does not decide which names it meets. The users do.

## Objectives

After this page you can:

- explain word splitting and wildcards after a variable was put in
- choose between double quotes, single quotes, `$'...'` and the backslash
- say where quotes are not needed, and where they are even wrong
- write a command with a text that contains quotes itself
- find an unquoted variable, by eye and with ShellCheck

## Prerequisites

- [Variables](/programming/bash/02-variables/)

## Mental model

```mermaid
flowchart TB
  L["rm $file"] --> E["1. Put the values in"]
  E --> Q{"Was it in double quotes?"}
  Q -->|Yes| O["Stays one word, unchanged"]
  Q -->|No| S["2. Cut at spaces, tabs, line breaks"]
  S --> G["3. Look for wildcards and replace them by file names"]
  G --> M["Zero, one or many words"]
```

Double quotes are a **box with a window**. You can see through it, so `$name` is still replaced. But nothing falls apart inside. Single quotes are a **box of steel**. Nothing gets in, nothing is replaced.

## In depth

### Three kinds of quotes

```bash title="three.sh"
#!/usr/bin/env bash
drink="chai latte"
echo "double:  $drink at $(date +%Y) \$5"
echo 'single:  $drink at $(date +%Y) \$5'
echo $'dollar:  one\ttwo'
echo without: $drink   at    home
```

```bash
./three.sh
```

```text title="Example run"
double:  chai latte at 2026 $5
single:  $drink at $(date +%Y) \$5
dollar:  one	two
without: chai latte at home
```

| Form | What is replaced inside | Use it for |
| --- | --- | --- |
| `"..."` | `$name`, `$( )` and backticks. A backslash protects `$`, `"`, the backtick and itself | Nearly everything |
| `'...'` | Nothing at all. A single quote cannot be inside | Patterns, programs for `awk` and `sed`, passwords |
| `$'...'` | `\n`, `\t`, `\r`, `\'` and others, but no variables | Special characters |
| none | Everything, and then it is cut | Only for simple fixed words |

In the last line of the output, the many spaces are gone. Bash cut the line into words, and `echo` printed them with one space between.

### The second danger: wildcards

Cutting is only half of the story. After it, Bash looks for wildcards such as `*`, which stands for "all file names". This also happens with the **content** of a variable:

```bash title="star.sh"
#!/usr/bin/env bash
mkdir -p shop && cd shop
touch beans.txt milk.txt sugar.txt
note="* SALE *"
echo $note
echo "$note"
```

```bash
./star.sh
```

```text
beans.txt milk.txt sugar.txt SALE beans.txt milk.txt sugar.txt
* SALE *
```

(`&&` means: do the second thing only if the first one worked.) Without quotes, each star became the names of all files in the directory. Imagine this value after an `rm`.

### An empty value disappears

```bash title="empty.sh"
#!/usr/bin/env bash
name=""
./args.sh hello $name
./args.sh hello "$name"
```

```bash
./empty.sh
```

```text
1 arguments
[hello]
2 arguments
[hello]
[]
```

Without quotes, an empty value is not an empty argument. It is **no argument at all**. All following arguments move one place to the left. A command such as `cp $from $to` then suddenly has only one name.

Once in a while, this is exactly what you want: an option that is only there if there is a value. On the last page, you saw `${x:+abc}`, which gives `abc` only if `x` has a value. In it, the quotes stand **inside** of the brackets, only around the value:

```bash title="option.sh"
#!/usr/bin/env bash
user=$1
./args.sh backup ${user:+--user "$user"}
```

```bash
./option.sh "Lena B"
./option.sh ""
```

```text
3 arguments
[backup]
[--user]
[Lena B]
1 arguments
[backup]
```

With a name, there are two more words, and the name stays in one piece. With an empty name, both disappear.

### Quotes around what?

Quotes may begin and end in the middle of a word. All these are the same single argument:

```bash
dir="old town"
./args.sh "$dir/menu.txt" "$dir"/menu.txt "$dir"/"menu.txt"
```

```text
3 arguments
[old town/menu.txt]
[old town/menu.txt]
[old town/menu.txt]
```

This matters for wildcards. The variable must be **in** quotes, the star must be **outside**:

```boxes
title Who is in the box?
row Right
seg "$dir" | protected: stays one word | green | 2
seg /*.txt | free: the star may work | blue | 2
row Wrong
seg "$dir/*.txt" | everything is protected, also the star: it stays a star | red | 4
```

```bash title="glob.sh"
#!/usr/bin/env bash
dir="old town"
mkdir -p "$dir"
touch "$dir/a.txt" "$dir/b.txt"
./args.sh "$dir"/*.txt
./args.sh "$dir/*.txt"
```

```bash
./glob.sh
```

```text
2 arguments
[old town/a.txt]
[old town/b.txt]
1 arguments
[old town/*.txt]
```

In the last line, the star was in the quotes, so it stayed a star.

:::caution[The same with the tilde]
`"~/bash"` in quotes is a directory with the name `~`. Write `~/bash` without quotes, or `"$HOME/bash"`.
:::

### Quotes in quotes

A text for people often needs quotes itself:

```bash title="inner.sh"
#!/usr/bin/env bash
name="Lena"
echo "It's $name's shift"
echo "$name says \"good morning\""
echo 'She says "good morning"'
echo 'It'\''s closed'
echo "The price is \$5, not $name"
```

```bash
./inner.sh
```

```text
It's Lena's shift
Lena says "good morning"
She says "good morning"
It's closed
The price is $5, not Lena
```

- Single quotes in double quotes are normal characters, and the other way round.
- `\"` is a double quote in double quotes.
- `'It'\''s closed'` consists of three parts without a space between them. In single quotes, there is no way to write a single quote. So close them, write the quote outside, and open them again:

```boxes
title 'It'\''s closed' is one word made of three parts
row
seg 'It' | in quotes | blue
seg \' | outside: one real quote | orange
seg 's closed' | in quotes | blue
```

`$( )` begins a new world. Inside it, you can use double quotes again without a backslash: `"$(basename "$file")"`. It looks wrong, and it is right.

### Where you do not need quotes

The first row is for today. The other three appear on the next pages, so come back to them later.

| Place | Why |
| --- | --- |
| `x=$y`, `x=$(command)` | On the right side of a plain assignment, nothing is cut |
| `[[ $x == a ]]` | `[[` is part of the language and knows its variables |
| `case $x in` | The same |
| `$(( x + 1 ))` | Only numbers |

In all these places, quotes do no harm, with one exception: on the **right** side of `==` in `[[ ]]`, they switch off patterns. You will see this on the page about decisions.

And where are quotes **wrong**? If you really want several words. For this, there is a better tool than a text, the array. Here is the typical mistake:

```bash title="opts.sh"
#!/usr/bin/env bash
opts="-l -a"
./args.sh "$opts" /tmp
./args.sh $opts /tmp
list=(-l -a)
./args.sh "${list[@]}" /tmp
```

```bash
./opts.sh
```

```text
2 arguments
[-l -a]
[/tmp]
3 arguments
[-l]
[-a]
[/tmp]
3 arguments
[-l]
[-a]
[/tmp]
```

1. In quotes, `-l -a` is one argument. A real command complains about an unknown option.
2. Without quotes it works, but only until a value contains a space.
3. The **array** in round brackets keeps each word apart. This is the right way. There is a page about it.

### What is a space for Bash? `IFS`

The characters at which Bash cuts stand in the variable `IFS` ("internal field separator"): the space, the tab and the line break.

```bash title="ifs.sh"
#!/usr/bin/env bash
declare -p IFS
line="station;910;ok"
IFS=';'
./args.sh $line
```

```bash
./ifs.sh
```

```text
declare -- IFS=$' \t\n'
3 arguments
[station]
[910]
[ok]
```

With `IFS=';'`, the value is cut at semicolons. In `friday.sh`, Tom uses this in line 17, but only for one single command: `IFS=';' read ...`. That is the clean way. If you change `IFS` for the whole script, as here, strange things happen fifty lines later.

### Let a tool look for you

Nobody finds every missing quote by eye. **ShellCheck** reads a script and explains the typical faults:

```bash norun
sudo apt install -y shellcheck
```

```bash title="risky.sh"
#!/usr/bin/env bash
dir=$1
cp -r $dir /srv/backup
```

```bash
shellcheck risky.sh
```

```text

In risky.sh line 3:
cp -r $dir /srv/backup
      ^--^ SC2086 (info): Double quote to prevent globbing and word splitting.

Did you mean:
cp -r "$dir" /srv/backup

For more information:
  https://www.shellcheck.net/wiki/SC2086 -- Double quote to prevent globbing ...
```

In the message, **globbing** is the replacing of wildcards, and **word splitting** is the cutting at spaces. `^--^` points at the place. `info` is the weight: `error`, `warning`, `info` or `style`.

`SC2086` is the number of the rule. Each one has a page with an explanation. From today on, run `shellcheck` on every script that you write. It is like a patient colleague who has seen everything.

## Worked example

**Problem:** make a copy of a file with the date in its name. The name of the file may be anything.

1. **First try**, as many would write it:

   ```bash title="copy1.sh"
   #!/usr/bin/env bash
   file=$1
   cp $file $file.$(date +%F)
   ```

2. **Test it with an unfriendly name.** This is a habit: always one test with a space, one with a star.

   ```bash
   echo "tea 3.20" > "price list.txt"
   ./copy1.sh "price list.txt"
   ```

   ```text title="Example run"
   cp: target 'list.txt.2026-12-24': No such file or directory
   ```

   `cp` got four names: `price`, `list.txt`, `price` and `list.txt.` with the date. With more than two names, the last one must be a directory.

3. **Put quotes around each `$`.** The whole new name becomes one word:

   ```bash title="copy2.sh"
   #!/usr/bin/env bash
   file=$1
   cp -- "$file" "$file.$(date +%F)"
   ```

4. **What is `--`?** A file can have the name `-r`. Then `cp` would take it as an option. `--` says: from here on, there are only names. Nearly all programs understand it.

5. **Test again:**

   ```bash
   ./copy2.sh "price list.txt"
   echo x > "-r"
   ./copy2.sh "-r"
   ls -1 | grep -c "$(date +%F)"
   ```

   ```text
   2
   ```

   `grep -c` counts the lines that contain the date: both copies are there.

6. **Tidy up.** A file with the name `-r` is a small mine: at the next `rm *`, it would be read as an option. How do you remove it? `rm -r` alone would only say `missing operand`, because it sees an option and no name. You know the way out from step 4:

   ```bash
   rm -- "-r" "-r.$(date +%F)"
   ```

## Demo lab

Files are in
[`labs/programming/bash/03-quoting`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/03-quoting), on your computer `/labs/03-quoting` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/label.sh`. It gets three arguments: the name of a drink, a price and a directory. It writes a label into this directory.

1. `drink=$1`, `price=$2` and `dir=$3` are the beginning.
2. Create the directory if it does not exist.
3. The file has the name of the drink and `.txt` at the end. All three values may contain spaces, stars and quotes.
4. The content is exactly this, with the dollar sign in front of the price:

   ```text title="Example run"
   "chai latte" costs $4.20
   ```

5. At the end, print `Saved: ` and the path of the file.
6. Run `shellcheck label.sh`. It should be silent.
7. Check it: `bash /labs/03-quoting/check.sh ~/bash/label.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash title="label.sh"
#!/usr/bin/env bash
set -u
drink=$1
price=$2
dir=$3
file="$dir/$drink.txt"
mkdir -p -- "$dir"
echo "\"$drink\" costs \$$price" > "$file"
echo "Saved: $file"
```

`\$$price` is a real dollar sign, followed by the value of `price`.

</details>

## Exercises

**Recall**

1. In which order do these happen: cutting into words, putting the value in, replacing wildcards?
2. What is the difference between `"$x"` and `'$x'`?
3. Which characters may a Linux file name **not** contain?

**Apply**

4. Print this line exactly: `It's 5 o'clock & "tea" costs $3`
5. How do you show the file with the name `*` with `ls -l`, and no other one?
6. `path="/srv/old town"`. Count the entries in this directory that end in `.csv`, with `args.sh`.

**Troubleshoot**

7. `if [ $answer = yes ]` says `[: =: unary operator expected`. When does this happen? (`[ a = b ]` is a command that compares two texts. Between the brackets, it wants three words. How many does it get here?)
8. `cd "~/reports"` says `No such file or directory`, but the directory exists. Why?
9. `msg="Done. 5 * 3 = 15"; echo $msg` prints file names in the middle of the text. Explain.

**Design**

10. Your team wants to forbid spaces in file names, "then we do not need quotes". What do you answer?
11. `rsync` copies directories, and its option `--exclude NAME` leaves something out. A variable holds such options, among them `--exclude "old files"`. Why can no kind of quoting save this, and what do you use instead?
12. How do you make sure that nobody in your team ever publishes a script with a missing quote?

<details>
<summary>Solutions</summary>

1. First the value is put in, then it is cut, then wildcards are replaced.
2. In double quotes, the value is put in. In single quotes, the text `$x` stays.
3. The slash `/` and the zero byte. Everything else is allowed, also a line break.
4. ```bash
   echo "It's 5 o'clock & \"tea\" costs \$3"
   ```

   ```text
   It's 5 o'clock & "tea" costs $3
   ```

5. `ls -l "*"`. The quotes take the special meaning from the star. With every command that deletes, first look with `ls` in exactly this way.
6. `./args.sh "$path"/*.csv`. The variable in quotes, the star outside. (If there is no such file, you see the pattern itself. The page about wildcards explains it.)
7. When `answer` is empty. Then Bash sees `[ = yes ]`. Write `[ "$answer" = yes ]` or, better, `[[ $answer == yes ]]`.
8. In quotes, `~` is a normal character. `cd ~/reports`.
9. `*` without quotes became the names of all files. `echo "$msg"`.
10. The rule will be broken by the first user who uploads a photo, and an empty value also needs quotes. Quotes cost two characters.
11. If the quotes are in the value, they are normal characters, and `rsync` gets them literally. Without them, `old` and `files` fall apart. Use an array: `opts=(--exclude "old files")` and `rsync "${opts[@]}"`.
12. ShellCheck in the editor and in the CI pipeline, so that it does not depend on somebody remembering it.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` moves all reports of a branch into an archive. For `station`, it gives no error. For `old town`, it does. But where are the files of `station` afterwards?

```bash title="broken.sh"
#!/usr/bin/env bash
branch=$1
from=~/bash/reports/$branch
to="~/bash/archive/$branch"
mkdir -p $to
for f in "$from/*.csv"; do
  mv $f $to
  echo Moved: $(basename $f) '-> $branch'
done
```

(`for f in ...; do ... done` runs the lines between `do` and `done` once for each file. Loops have their own page soon.)

Try it. The script writes to your home directory, so make some reports first, two for each branch:

```bash
cd ~/bash
mkdir -p reports/station "reports/old town"
touch reports/station/{1,2}.csv "reports/old town/week 51.csv" "reports/old town/week 52.csv"
```

(`{1,2}.csv` is a short form for `1.csv` and `2.csv`.) Then start `broken.sh station` and `broken.sh "old town"`, and look around with `ls`. The script creates a directory with the name `~` in `~/bash`. **Do not delete it yet.** The solution shows how.

**What Lena reports:** "There is a directory with the name `~` now, and I am afraid to delete it. And the reports are still in the old place."

She should be afraid. Without quotes, `~` means her whole home directory.

<details>
<summary>Solution</summary>

1. `"~/..."` creates a directory with the name `~`. Use `"$HOME/..."`.
2. `$to` and `$f` need quotes, everywhere.
3. `"$from/*.csv"` has the star in the quotes. So the loop runs once, with the pattern as its value. The star must be outside: `"$from"/*.csv`.
4. `'-> $branch'` in single quotes prints the name of the variable.

**And why is there no error for `station`?** Two faults cancel each other out. The loop hands over the text with the star. But in `mv $f $to`, there are no quotes, so Bash finds the star there and replaces it with the names of the files. They do move. But where to? To `"~/bash/archive/station"`, and this is a path **below the directory with the name `~`**. So they lie in `~/bash/~/bash/archive/station`. For `old town`, the space cuts the text in `$f`, and `mv` looks for `~/bash/reports/old` (written with your real home directory) and for `town/*.csv`. This is the error that Lena sees.

A script that gives no error is not a script without faults.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
branch=$1
from="$HOME/bash/reports/$branch"
to="$HOME/bash/archive/$branch"
mkdir -p -- "$to"
for f in "$from"/*.csv; do
  mv -- "$f" "$to"
  echo "Moved: $(basename "$f") -> $branch"
done
```

```bash
./fixed.sh "old town"
```

```text
Moved: week 51.csv -> old town
Moved: week 52.csv -> old town
```

How does Lena get rid of the wrong directory? She does not delete it. She gives it a harmless name first: `mv "./~" wrong`. The quotes and the `./` make sure that it is this one. Then she looks into `wrong`, and deletes it without any danger.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? `x="a b c"`. How many arguments does `cmd $x` get?
- 1
+ 3
- 0
! Without quotes, the value is cut at the spaces.

? `x=""`. How many arguments does `cmd "$x"` get?
- 0
+ 1
- 2
! One empty argument. Without the quotes, it would be none.

? In which quotes is `$name` replaced?
+ In double quotes
- In single quotes
- In both
! Single quotes are the box of steel.

? Which one lists all txt files in a directory whose name is in `$d`?
- `"$d/*.txt"`
+ `"$d"/*.txt`
- `'$d'/*.txt`
! The variable in double quotes, the star outside.

? What does `"~/data"` mean?
- The directory `data` in your home directory
+ A directory `data` in a directory with the name `~`
- An error
! In quotes, the tilde is a normal character.

? Type what you write in double quotes to get a real dollar sign.
= \$
! The backslash takes the special meaning away.

? What does `--` do in `cp -- "$f" backup`?
- It asks before each file
+ It ends the options, so a name such as `-r` is a file
- It copies also directories
! Nearly all programs know it.

? Where are quotes around `$x` not necessary?
- `cp $x backup`
- `echo $x`
+ `y=$x`
! In an assignment, nothing is cut.

? Type the name of the tool that finds missing quotes in a script.
~ shellcheck
! It explains each finding with a number such as SC2086.

? Options for a program are in a variable, some with spaces. What do you use?
- A text with quotes in it
- A text without quotes
+ An array
! `"${opts[@]}"` keeps each word apart.
```

## Common mistakes

- **Quotes only where a space "can be".** You do not know this. Write them always.
- **A test with nice names.** Test with `"a b"`, with `"*"` and with an empty value.
- **Curly brackets instead of quotes.** `${x}` does not protect against cutting. `"$x"` does.
- **Fancy quotes from a web page or a chat.** `“text”` are no quotes for Bash, but normal characters.

## In production

- **Remote commands** are read twice, by your shell and by the one on the other machine. In `ssh host "cat $file"`, the value is put in here, and it is cut there. The page about many servers shows the way out.
- **YAML files** of CI systems have quotes of their own. Put longer scripts into a file, and call this file.
- **Security:** if a value comes from outside and you forget a quote, an attacker can add arguments. This even has a name, **argument injection**.

## The same idea in other languages

<details>
<summary>Compare with Python, Go and Rust (skip this on the first visit)</summary>

| Language | What is different |
| --- | --- |
| [Python: starting other programs](/programming/python/23-other-programs/) | `subprocess.run(["cat", name])` takes a list. Nothing is cut, because no shell is involved |
| [Go: strings, bytes and runes](/programming/go/07-strings/) | A string is always one value. Splitting happens only if you call a function for it |

No other common language cuts variables by itself. This is why programmers from other languages fall into this hole first.

</details>

## Oral questions

1. *What happens to `$x` without quotes?* Strong answer: put in, cut at `IFS`, wildcards replaced; none, one or many words. ([Now with a variable](#now-with-a-variable))
2. *Single or double quotes?* Strong answer: replace against leave alone, with one example each such as an `awk` program. ([Three kinds of quotes](#three-kinds-of-quotes))
3. *How do you hand over a list of options that is built step by step?* Strong answer: an array, and why a text cannot do it. ([Where you do not need quotes](#where-you-do-not-need-quotes))
4. *How do you copy a file with the name `-r`?* Strong answer: `cp -- -r target` or `cp ./-r target`, and why. ([Worked example](#worked-example))
5. *How do you test a script for quoting faults?* Strong answer: ShellCheck, names with spaces, stars, empty values. ([Let a tool look for you](#let-a-tool-look-for-you))

## Cheat sheet

| Task | How |
| --- | --- |
| Always | `"$x"`, `"$(cmd)"`, `"$@"` |
| Variable and wildcard | `"$dir"/*.txt` |
| No replacement | `'$x stays'` |
| Special characters | `$'a\tb\n'` |
| Quote in quotes | `"say \"hi\""`, `'it'\''s'` |
| Home directory | `"$HOME/x"` |
| End of the options | `cp -- "$f" target` |
| Look at the arguments | `printf '[%s]\n' "$@"` |
| Let it be checked | `shellcheck x.sh` |

## Primary sources

- [Bash manual: Quoting](https://www.gnu.org/software/bash/manual/bash.html#Quoting)
- [Bash manual: Word splitting](https://www.gnu.org/software/bash/manual/bash.html#Word-Splitting)
- [ShellCheck: SC2086](https://www.shellcheck.net/wiki/SC2086)

```next
You know why a space is powerful, and one pair of quotes takes its power away. Your scripts survive `old town`, `*` and an empty name.
Until now, Lena writes `branch=airport ./sign.sh`. "Real commands do not look like this," she says. "I want to write `sign airport`." And if she writes nothing, the script should ask her.
/programming/bash/04-input-and-arguments/ | Arguments and input
```
