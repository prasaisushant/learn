---
title: Arrays
description: Keep many values under one name, build commands safely from pieces, and count and look up things with keys.
sidebar:
  label: Arrays
  order: 13
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
Lena has a list of the guests for the coffee tasting. "Anna Maria, Omar, Þórdís," all in one variable. How many are there? "Three," says a person. "Four," says Bash, because it counts the spaces.
A text is not a list. It only looks like one, as long as nobody has a second name.
Tom knew this. In line 15 of `friday.sh`, he opens something that he calls `n`. Into it goes, drink by drink, everything that the café has sold.
```

```guess
? `a=(tea "mint tea" cake)`. What does `echo $a` print?
- All three
+ `tea`
- `3`
! Without anything behind it, the name of an array means only its first value. No warning. For all of them, you need `"${a[@]}"`.
```

## The basics first

### Several values, one name

```bash title="arr1.sh"
#!/usr/bin/env bash
guests=("Anna Maria" Omar "Þórdís")
echo "number: ${#guests[@]}"
echo "first:  ${guests[0]}"
echo "last:   ${guests[-1]}"
guests+=("Lena")
for g in "${guests[@]}"; do
  echo "- $g"
done
```

```bash
./arr1.sh
```

```text
number: 3
first:  Anna Maria
last:   Þórdís
- Anna Maria
- Omar
- Þórdís
- Lena
```

```boxes
title A row of boxes, each with a number. Counting begins with 0
row guests
seg Anna Maria | 0 | blue | 2
seg Omar | 1 | green
seg Þórdís | 2 | orange
seg Lena | 3 | purple
```

1. Round brackets make an array. The **spaces** separate the values, no commas. Quotes keep a value with a space together.
2. `${guests[0]}` is one value. The curly brackets are necessary here.
3. `${#guests[@]}` is the number of values.
4. `+=( )` adds something at the end. Do not forget the round brackets.
5. `"${guests[@]}"` with the quotes gives **all values, each as its own word**. This is the form that you need nearly always. It is the brother of `"$@"`.

### Names instead of numbers

A normal array has numbers. An **associative** array has keys that you choose, like a dictionary or a cloakroom with name tags. You must announce it, with `declare -A`:

```bash title="arr2.sh"
#!/usr/bin/env bash
declare -A price=([tea]=320 [espresso]=250)
price["flat white"]=420
echo "tea costs ${price[tea]}"
for drink in "${!price[@]}"; do
  echo "$drink: ${price[$drink]}"
done
```

```bash
./arr2.sh | sort
```

```text
espresso: 250
flat white: 420
tea costs 320
tea: 320
```

`"${!price[@]}"` with the exclamation mark gives the **keys**, without it you get the values. The keys have **no fixed order**. This is why the output goes through `sort`.

### Count with it

This is the most useful trick of all. One counter for each word, without knowing the words before:

```scene
title A counter for each name tag, made when it is needed
w letter 0,0.6 "Words" "tea, cake, tea"
t box 60,0.1 "n[tea]" "a counter"
c box 60,1.1 "n[cake]" "a counter"
step The word tea arrives. There is no counter with this name tag yet. Bash makes one, and it becomes 1. | w>t "tea: 1" blue | hi t
step cake arrives. A second counter appears. | w>c "cake: 1" green | hi c
step tea again. The counter exists already, so it goes up. | w>t "tea: 2" orange | hi t
```

```bash title="arr3.sh"
#!/usr/bin/env bash
declare -A count
for drink in tea cake tea espresso tea cake; do
  count[$drink]=$(( ${count[$drink]:-0} + 1 ))
done
for d in "${!count[@]}"; do
  echo "${count[$d]} $d"
done | sort -rn
```

```bash
./arr3.sh
```

```text
3 tea
2 cake
1 espresso
```

And there it is, the heart of `friday.sh`. Lines 15 to 21 do exactly this: for each drink, he adds the cups of all branches. Line 24 prints number and name, and sorts. But he does not write `sort -rn`, the largest first. He writes `sort -n | head -n 1`. He takes the **smallest**. **Tom looks for the drink that nobody wants.**

:::tip[First visit?]
Make a list, add, go through with `"${a[@]}"`, count with `declare -A`. And the pattern "options in an array", because you will need it tomorrow. Slices and copies can wait.
:::

## Why this matters

A backup script built its command as a text: `opts="-a --exclude 'old files'"` and then `rsync $opts ...`. It never excluded anything. The quotes in the text were normal characters for `rsync`, and `files'` became the name of a source. For two years, the backup contained too much, and one error message each night, which everybody knew and ignored.

Whenever you want to put **several words** into **one variable**, you need an array. There is no kind of quotes that repairs it.

## Objectives

After this page you can:

- create, extend, read and go through arrays
- build a command from pieces, with options that contain spaces
- count, group and look up with associative arrays
- fill an array from a file, from a command and from a text
- hand arrays to functions, and name their limits

## Prerequisites

- [Loops](/programming/bash/07-loops/), [Quoting](/programming/bash/03-quoting/), [Functions](/programming/bash/09-functions/)

## Mental model

```mermaid
flowchart LR
  A["guests"] --> I["Indexed: 0, 1, 2 ...<br/>keeps the order"]
  B["price"] --> K["Associative: tea, espresso ...<br/>no order, but finds at once"]
  I --> U["Lists: files, arguments, options"]
  K --> V["Tables: counters, settings, seen before?"]
```

A list answers "what comes next?". A dictionary answers "what belongs to this name?". If you catch yourself going through a whole list only to **find** something, you want a dictionary.

## In depth

### `@` or `*`, with or without quotes

```bash title="at.sh"
#!/usr/bin/env bash
a=("oat milk" tea)
printf '1 [%s]\n' "${a[@]}"
printf '2 [%s]\n' "${a[*]}"
printf '3 [%s]\n' ${a[@]}
( IFS=,; echo "4 ${a[*]}" )
```

```bash
./at.sh
```

```text
1 [oat milk]
1 [tea]
2 [oat milk tea]
3 [oat]
3 [milk]
3 [tea]
4 oat milk,tea
```

| Form | Gives |
| --- | --- |
| `"${a[@]}"` | Each value as one word. The right one |
| `"${a[*]}"` | One text, joined by the first character of `IFS`. Good for messages and for a list with commas (4) |
| Without quotes | Everything cut at the spaces. Never |

### Build a command

```bash title="cmd.sh"
#!/usr/bin/env bash
set -u
verbose=yes
exclude=("old files" "*.tmp")

cmd=(rsync -a)
if [[ $verbose == yes ]]; then
  cmd+=(--verbose)
fi
for e in "${exclude[@]}"; do
  cmd+=(--exclude "$e")
done
cmd+=(shop/ backup/)

echo "would run: ${cmd[*]@Q}"
echo "${#cmd[@]} words"
```

```bash
./cmd.sh
```

```text
would run: 'rsync' '-a' '--verbose' '--exclude' 'old files' '--exclude' '*.tmp' 'shop/' 'backup/'
9 words
```

To run it, write `"${cmd[@]}"` alone on a line. Each word arrives as you put it in, with spaces and stars. `${cmd[*]@Q}` prints all words in quotes. This is a perfect message for a dry run, because one can copy it.

An array may also be empty. `"${opts[@]}"` then gives **no** word at all, not an empty one. So this works for options that are sometimes there. (Before Bash 4.4, an empty array together with `set -u` was an error.)

### Fill an array

```bash title="fill.sh"
#!/usr/bin/env bash
shopt -s nullglob
printf 'station\nold town\nharbour\n' > branches.txt
touch a.csv "b c.csv"

files=(*.csv)
mapfile -t branches < branches.txt
mapfile -t users < <(cut -d: -f1 /etc/passwd | head -n 2)
IFS=, read -r -a parts <<< "tea,mint tea,,cake"

declare -p files branches users parts
```

```bash
./fill.sh
```

```text
declare -a files=([0]="a.csv" [1]="b c.csv")
declare -a branches=([0]="station" [1]="old town" [2]="harbour")
declare -a users=([0]="root" [1]="daemon")
declare -a parts=([0]="tea" [1]="mint tea" [2]="" [3]="cake")
```

| Source | How |
| --- | --- |
| Files | `files=(*.csv)`, with `nullglob` |
| Lines of a file | `mapfile -t a < file`. `-t` removes the line break of each entry |
| Lines of a command | `mapfile -t a < <(command)` |
| Names from `find` | `mapfile -d '' -t a < <(find ... -print0)` |
| One line with separators | `IFS=, read -r -a a <<< "$line"` |
| Arguments of the script | `args=("$@")` |

What you should **not** write is `a=($(command))`. It cuts at every space, and replaces stars by file names. ShellCheck warns with SC2207.

`declare -p` shows everything exactly. It is the best tool to look into an array.

### Parts, places and holes

```bash title="slice.sh"
#!/usr/bin/env bash
a=(zero one two three four)
echo "from 1, two of them: ${a[@]:1:2}"
echo "without the first:   ${a[@]:1}"
echo "length of [3]:       ${#a[3]}"
echo "in upper case:       ${a[@]^^}"
echo "with .txt:           ${a[@]/%/.txt}"
unset 'a[1]'
echo "keys now: ${!a[*]}, number: ${#a[@]}"
a=("${a[@]}")
echo "closed up: ${!a[*]}"
```

```bash
./slice.sh
```

```text
from 1, two of them: one two
without the first:   one two three four
length of [3]:       5
in upper case:       ZERO ONE TWO THREE FOUR
with .txt:           zero.txt one.txt two.txt three.txt four.txt
keys now: 0 2 3 4, number: 4
closed up: 0 1 2 3
```

- `${a[@]:from:count}` works as for a text.
- The forms of the page about text work on all values at once. In `${a[@]/%/.txt}`, the text to look for is empty: "nothing, at the end" fits everywhere, so `.txt` is added to each value.
- Between the brackets of a normal array, you are in the world of numbers, as in `(( ))`. So `${a[i]}` and `${a[i+1]}` work without a `$`.
- `unset 'a[1]'` leaves a **hole**. The others keep their numbers. So a loop `for (( i = 0; i < ${#a[@]}; i++ ))` would be wrong now. Go over `"${!a[@]}"`, or close the hole as in the last but one line. The quotes in `unset 'a[1]'` protect the bracket, which is also a wildcard.

### Is it in there?

For a dictionary, ask with `-v`:

```bash title="seen.sh"
#!/usr/bin/env bash
declare -A seen
for host in web1 db1 web1 mail db1; do
  if [[ -v seen[$host] ]]; then
    echo "again: $host"
  else
    seen[$host]=1
  fi
done
echo "different ones: ${#seen[@]}"
```

```bash
./seen.sh
```

```text
again: web1
again: db1
different ones: 3
```

`-v` asks whether an entry **exists**, also if its value is empty. This pattern, "have I seen this before?", replaces a loop inside a loop. For 10,000 hosts, it is the difference between a second and several minutes.

With `set -u`, Bash also stops for a key that does not exist: `role[$s]: unbound variable`. (The message shows what stands in the script, not the key itself. To see it, print `$s`.) Where this may happen, give a default value, as with every variable: `${role[$s]:-none}`.

For a list, there is no such question. Go through it, or make a dictionary from it once.

:::caution[A key that may be anything]
With `-v seen[$host]`, a key such as `]` or `$(...)` can cause trouble. If keys come from strangers, use `[[ -n ${seen[$host]+x} ]]` instead. It gives `x` if the entry exists. (You know `:+`. Without the colon, an empty value counts as well.) And the empty text is not allowed as a key: `bad array subscript`.
:::

### What arrays cannot do

- **No array in an array.** For a table, use keys with two parts: `stock["harbour,tea"]=5`. Or take another language.
- **Not into the environment.** `export a` does nothing useful for arrays. A child process gets only texts. Hand over the values as arguments: `./child.sh "${a[@]}"`.
- **Not as one argument of a function.** There are two ways:

```bash title="pass.sh"
#!/usr/bin/env bash
total() {
  local n sum=0
  for n in "$@"; do (( sum += n )); done
  echo "$sum"
}
remove_empty() {
  local -n _list=$1
  local _x _out=()
  for _x in "${_list[@]}"; do
    if [[ -n $_x ]]; then _out+=("$_x"); fi
  done
  _list=("${_out[@]}")
}

cups=(212 95 130)
total "${cups[@]}"
names=(tea "" cake "")
remove_empty names
declare -p names
```

```bash
./pass.sh
```

```text
437
declare -a names=([0]="tea" [1]="cake")
```

1. Values as arguments, if the function only reads.
2. The **name** of the array as a nameref, if the function changes it, or needs the keys.

### Sort

Bash has no sorting of its own. Send the values through `sort`:

```bash title="sortarr.sh"
#!/usr/bin/env bash
a=("old town" harbour station airport)
mapfile -t sorted < <(printf '%s\n' "${a[@]}" | sort)
printf '%s\n' "${sorted[@]}"
```

```bash
./sortarr.sh
```

```text
airport
harbour
old town
station
```

`printf '%s\n' "${a[@]}"` prints each value on its own line. For values with line breaks: `printf '%s\0'`, `sort -z` and `mapfile -d ''`.

### Tom's 37 numbers

Line 27 of `friday.sh` is a list of numbers between 32 and 121. Line 31 goes through them, turns each one into a hexadecimal number, and prints `\x` with it. Try it with only three of them:

```bash
x=(84 101 97)
for c in "${x[@]}"; do printf "\\x$(printf %x "$c")"; done
echo
```

```text
Tea
```

```boxes
title From 84 to T
row
seg 84 | the number in the list | gray
seg 54 | printf %x: the same, hexadecimal | blue
seg \x54 | printf reads this as an instruction | orange
seg T | "the character with the number 54" | green
```

- The inner `$(printf %x "$c")` makes `54` out of 84.
- `"\\x..."`: in double quotes, two backslashes give **one**. So the outer `printf` gets the pattern `\x54`.
- `\x54` in a pattern means: print the character that has this hexadecimal number.

You know the rule "never put a variable into the pattern". Here it is allowed, because we made the value ourselves, and it can only be a number.

Each number is a **character**: 84 is `T`, 101 is `e`, 97 is `a`. The 37 numbers are a secret message. You could read it now. Do you want to, or will you wait for the last page?

## Worked example

**Problem:** from a list of visits, find out for each branch how many different guests came.

```text title="Example run"
harbour;Omar
station;Lena
harbour;Omar
harbour;Þórdís
station;Lena
```

1. **Two questions are hidden in it:** "have I seen this guest in this branch?" and "how many per branch?". Two dictionaries.
2. **The key of the first one** needs both parts: `harbour;Omar`. The whole line is the key already.
3. **Write it:**

   ```bash title="guests.sh"
   #!/usr/bin/env bash
   set -u
   declare -A seen=() guests=()

   while IFS=';' read -r branch name; do
     [[ -n $branch && -n $name ]] || continue
     key="$branch;$name"
     if [[ -z ${seen[$key]+x} ]]; then
       seen[$key]=1
       guests[$branch]=$(( ${guests[$branch]:-0} + 1 ))
     fi
   done

   for b in "${!guests[@]}"; do
     printf '%-10s %d\n' "$b" "${guests[$b]}"
   done | sort
   ```

4. **Test:**

   ```bash
   printf 'harbour;Omar\nstation;Lena\nharbour;Omar\n\nharbour;Þórdís\nstation;Lena\n' | ./guests.sh
   ```

   ```text
   harbour    2
   station    1
   ```

5. **Compare it with a pipeline:** `sort -u | cut -d';' -f1 | uniq -c` gives the same numbers in one line. The array version is better as soon as you need more logic for each line. For a quick answer, take the pipeline.

## Demo lab

Files are in
[`labs/programming/bash/13-arrays`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/13-arrays), on your computer `/labs/13-arrays` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

Write `~/bash/shelf.sh`. It reads orders from the standard input, one per line: a sign, a number and a thing, for example `+ 5 oat milk` or `- 2 oat milk`.

1. `+` adds to the stock, `-` takes away. The name may have spaces.
2. If there is not enough, print `not enough: NAME` to the error channel and leave the stock unchanged.
3. Lines of another form are ignored, with `line N ignored` on the error channel.
4. At the end, print all things in alphabetical order: `oat milk: 3`. Things with 0 are printed, too.
5. With arguments, print only these things, in the order of the arguments, and `NAME: unknown` if one never appeared.
6. Check it: `bash /labs/13-arrays/check.sh ~/bash/shelf.sh`. Expected: `6 of 6 correct`.

<details>
<summary>Solution</summary>

```bash title="shelf.sh"
#!/usr/bin/env bash
set -u
declare -A stock=()
re='^([+-]) ([0-9]+) (.+)$'
nr=0

while IFS= read -r line; do
  (( nr++ ))
  if [[ ! $line =~ $re ]]; then
    echo "line $nr ignored" >&2
    continue
  fi
  sign=${BASH_REMATCH[1]}
  n=$(( 10#${BASH_REMATCH[2]} ))
  name=${BASH_REMATCH[3]}
  have=${stock[$name]:-0}
  if [[ $sign == "+" ]]; then
    stock[$name]=$(( have + n ))
  elif (( n > have )); then
    echo "not enough: $name" >&2
  else
    stock[$name]=$(( have - n ))
  fi
done

if (( $# > 0 )); then
  names=("$@")
else
  mapfile -t names < <(if (( ${#stock[@]} > 0 )); then printf '%s\n' "${!stock[@]}" | sort; fi)
fi
for name in "${names[@]}"; do
  if [[ -n $name && -n ${stock[$name]+x} ]]; then
    echo "$name: ${stock[$name]}"
  else
    echo "$name: unknown"
  fi
done
```

</details>

## Exercises

**Recall**

1. What do `${#a[@]}`, `${!a[@]}` and `${a[-1]}` give?
2. Why do you need `declare -A`?
3. What is the difference between `"${a[@]}"` and `"${a[*]}"`?

**Apply**

4. Print the arguments of a script in reverse order.
5. Read `/etc/passwd`, and print how many users have which shell (column 7).
6. Join the values of an array with ` + ` between them. (`IFS` uses only one character.)

**Troubleshoot**

7. `declare -a port; port[web]=80; port[db]=5432; echo "${port[web]}"` prints 5432. Why?
8. `files=$(ls *.csv)` and then `for f in "${files[@]}"` runs only once. Why?
9. A function gets `print_all $names`, and prints only the first name. What is missing?

**Design**

10. You compare two lists with 20,000 hosts each, and want those that are only in the first. How?
11. When is an array the wrong thing, and a file the right one?
12. A script needs a table with branch, drink and month. What do you do?

<details>
<summary>Solutions</summary>

1. The number of values, the keys (or numbers), the last value.
2. Without it, Bash makes an indexed array and calculates with the keys as if they were numbers.
3. Each value as its own word, against one joined text.
4. ```bash title="reverse.sh"
   #!/usr/bin/env bash
   a=("$@")
   for (( i = $# - 1; i >= 0; i-- )); do echo "${a[i]}"; done
   ```

5. ```bash title="shells.sh"
   #!/usr/bin/env bash
   declare -A n=()
   while IFS=: read -r _ _ _ _ _ _ shell; do
     n[${shell:-none}]=$(( ${n[${shell:-none}]:-0} + 1 ))
   done < /etc/passwd
   for s in "${!n[@]}"; do echo "${n[$s]} $s"; done | sort -rn
   ```

6. ```bash
   a=(tea "mint tea" cake)
   printf -v joined ' + %s' "${a[@]}"
   echo "${joined:3}"
   ```

   ```text
   tea + mint tea + cake
   ```

7. `-a` is a normal array. The keys `web` and `db` are read as variables that do not exist, so both are 0. Both values go into place 0. `declare -A`.
8. `files` is a text, not an array. The brackets are missing: `files=(*.csv)`.
9. `print_all "${names[@]}"`. Without index, `$names` is only the first value.
10. Put the second list into a dictionary, and ask for each entry of the first with `+x`. Or `comm -23 <(sort a) <(sort b)`, one line and much faster: it prints the lines that are only in the first list. The page after next explains it.
11. If the data are large, if they must survive the end of the script, or if several processes need them.
12. Keys with several parts: `cups["$branch;$drink;$month"]`. If you must also ask "all months for tea", take `awk`, a small database such as SQLite, or Python.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` counts the words in its arguments and prints the most frequent one.

```bash title="broken.sh"
#!/usr/bin/env bash
words=$@
count=()
for w in $words; do
  count[$w]=$(( count[$w] + 1 ))
done
best=""
for w in ${count[@]}; do
  if (( ${count[$w]} > ${count[$best]} )); then
    best=$w
  fi
done
echo "most frequent: $best (${count[$best]})"
```

**What Lena reports:** "`broken.sh tea cake tea \"oat milk\"` says `most frequent:  (5)`. And something about an `arithmetic syntax error`."

<details>
<summary>Solution</summary>

1. `words=$@` makes one text. The arguments fall apart at the spaces. Go over `"$@"` directly.
2. `count=()` is an indexed array. All words count at place 0, so there are 5 (`oat milk` counts twice, because of number 1). `declare -A count=()`.
3. The second loop goes over the **values**. It needs the keys: `"${!count[@]}"`. This is also the reason for the `arithmetic syntax error`: with the value 5 as key, `${count[5]}` is empty, and Bash has to calculate `(( > 5 ))`.
4. At the beginning, `best` is empty, and an empty key is not allowed. Remember the largest number in a variable of its own.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -u
declare -A count=()
for w in "$@"; do
  [[ -n $w ]] || continue               # an empty key is not allowed
  count[$w]=$(( ${count[$w]:-0} + 1 ))
done
best="" max=0
for w in "${!count[@]}"; do
  if (( ${count[$w]} > max )); then
    best=$w
    max=${count[$w]}
  fi
done
echo "most frequent: $best ($max)"
```

```bash
./fixed.sh tea cake tea "oat milk"
```

```text
most frequent: tea (2)
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which line makes an array with two values?
- `a="x y"`
+ `a=(x y)`
- `a=(x,y)`
! Spaces separate the values. A comma would belong to the value.

? Type the number of the first place in an array.
= 0
! `${a[0]}`.

? How do you hand all values of `a` to a command?
- `$a`
- `"${a[*]}"`
+ `"${a[@]}"`
! Each value stays one word.

? What does `${!m[@]}` give for a dictionary `m`?
- The values
+ The keys
- The number of entries
! The exclamation mark asks for the keys.

? Type the command that announces a dictionary `m`, without values.
= declare -A m
= declare -A m=()
! Capital A for associative. Inside functions, `local -A` does the same.

? In which order does a loop over the keys of a dictionary go?
- Alphabetical
- In the order in which they were added
+ In no order that you can rely on
! Send the output through `sort`.

? How do you add a value to the end of `a`?
- `a+="x"`
+ `a+=(x)`
- `a=x`
! Without the round brackets, `x` would be glued to the first value.

? Options for a command are collected step by step. In what?
+ In an array
- In a text with quotes in it
- In a file
! `cmd+=(--exclude "$e")` keeps every word whole.

? What does `mapfile -t a < file` do?
- It reads the first line
+ It puts each line into one place of `a`
- It cuts the file at the spaces
! `-t` removes the line breaks.

? Why does `export a` not hand an array to a child process?
+ The environment can hold only texts
- `a` must be written in capitals
- The child has no Bash
! Hand over the values as arguments.
```

## Common mistakes

- **`$a` instead of `"${a[@]}"`.** Only the first value, without an error.
- **A comma between the values.** `(tea, cake)` has the value `tea,`.
- **`declare -A` in a function** makes the array local. For a global one, `declare -gA`.
- **Changing an array while the loop goes over it.** The loop has its list from the beginning.

## In production

- **Long command lines** for `docker run`, `curl` or `terraform` are the best place for arrays. Each option on its own line, with a comment, and conditions between them.
- **macOS** has Bash 3.2 from 2007. It knows no `declare -A` and no `mapfile`. The page about other shells has replacements.
- **`sh` has no arrays at all.** There, only `"$@"` is a list. `set -- a "b c"` fills it.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: lists](/programming/python/06-lists-and-tuples/) and [dictionaries](/programming/python/07-dictionaries-and-sets/) | Lists in lists, sorting built in, dictionaries keep the order |
| [Go: slices](/programming/go/05-slices/) and [maps](/programming/go/06-maps/) | All values have the same type. Maps have no order there either |
| [Rust: collections](/programming/rust/16-collections/) | Reading a missing key does not give an empty text, but an answer that you must look at |

## Oral questions

1. *Why do you build commands with arrays?* Strong answer: words with spaces and stars, optional parts, quotes in a text do not work. ([Build a command](#build-a-command))
2. *What is the difference between `"${a[@]}"` and `"${a[*]}"`?* Strong answer: many words against one, `IFS`, an example. ([`@` or `*`](#-or--with-or-without-quotes))
3. *How do you remove duplicates from a list and keep the order?* Strong answer: a dictionary `seen`; `sort -u` would lose the order. ([Is it in there?](#is-it-in-there))
4. *What is wrong with `a=($(cmd))`?* Strong answer: cutting and wildcards; `mapfile -t`. ([Fill an array](#fill-an-array))
5. *When do you leave Bash because of the data?* Strong answer: nested data, tables with several questions, large amounts. ([What arrays cannot do](#what-arrays-cannot-do))

## Cheat sheet

| Task | How |
| --- | --- |
| Create, add | `a=(x "y z")`, `a+=(w)` |
| One, last, all | `${a[0]}`, `${a[-1]}`, `"${a[@]}"` |
| Number, keys | `${#a[@]}`, `"${!a[@]}"` |
| Part | `"${a[@]:1:2}"` |
| Remove | `unset 'a[1]'` |
| From lines | `mapfile -t a < <(cmd)` |
| From a text | `IFS=, read -r -a a <<< "$x"` |
| Dictionary | `declare -A m=([k]=v)`, `m[$k]=v`, `${m[$k]:-0}` |
| Does it exist? | `[[ -n ${m[$k]+x} ]]` |
| Count | `m[$k]=$(( ${m[$k]:-0} + 1 ))` |
| Join | `( IFS=,; echo "${a[*]}" )` |
| Look into it | `declare -p a` |

## Primary sources

- [Bash manual: Arrays](https://www.gnu.org/software/bash/manual/bash.html#Arrays)
- [ShellCheck: SC2207](https://www.shellcheck.net/wiki/SC2207)
- `help declare`, `help mapfile`

```next
Lists, dictionaries, commands from pieces. And you know what Tom does: he looks for the drink that nobody wants.
But how reliable is his reading? The market sends its file without a line break at the end. Tom's loop reads it, says nothing, and forgets the last line. Every Friday. Is it always the same drink that suffers?
/programming/bash/14-reading-data/ | Reading data
```
