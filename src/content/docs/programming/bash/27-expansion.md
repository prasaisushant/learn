---
title: How Bash reads a line
description: The steps from the text of a line to the words of a command, in their order, and why nearly every riddle of the shell is an effect of this order.
sidebar:
  label: How Bash reads a line
  order: 27
---

*Tested on Ubuntu 26.04 LTS with Bash 5.3. Time: about 90 minutes with the lab.*

```story
Omar puts a line on the table, written on the back of a bill:
`f=*.csv; echo $f "$f" '$f'`
"What does it print?" Lena knows the first one. The second one ... also a list? No. A star. And the third? She writes three answers down, runs it, and has two right.
"You have learned twenty rules," says Omar. "There are not twenty. There is one list with seven steps, and Bash goes through it from the top to the bottom, always. Whoever knows the list never has to guess again."
```

```guess
? `x='$HOME'; echo $x`. What does Bash print?
- `/home/mira`
+ `$HOME`
- Nothing
! Bash replaces `$x` by its content, and goes on. It does not look again whether the content contains something that could be replaced. Each step happens once.
```

## The basics first

### From a line to a command

You type one text. A command gets a list of **words**. In between, Bash works on the text in a fixed order:

```cards
box | 1. Cut into pieces | At spaces, but not inside of quotes. Find `\|`, `;`, `&`, `>`. Replace aliases
list | 2. Braces | `{a,b}` and `{1..3}` become several words
bolt | 3. Replace | `~`, `$x`, `$( )`, `$(( ))`, `<( )`, from left to right
tool | 4. Split | The results of step 3 are cut at spaces, if they stood **without quotes**
folder | 5. File names | `*`, `?`, `[ ]` without quotes become names of files
yes | 6. Remove the quotes | The quotes have done their work, and disappear
run | 7. Redirect and start | Open files for `>` and `<`, then run the command with the words
```

Follow one line through all steps:

```bash title="steps.sh"
#!/usr/bin/env bash
mkdir -p s; cd s; touch tea.csv "old town.csv"
end='*.csv'
printf '[%s]\n' {A,B}-$((1+1)) $end "$end"
```

```bash
./steps.sh
```

```text
[A-2]
[B-2]
[old town.csv]
[tea.csv]
[*.csv]
```

```boxes
title What the line looks like after each step
row after 2, braces
seg A-$((1+1)) | | blue
seg B-$((1+1)) | | blue
seg $end | | orange
seg "$end" | in quotes | green
row after 3, replaced
seg A-2 | | blue
seg B-2 | | blue
seg *.csv | bare | orange
seg "*.csv" | in quotes | green
row after 4, split
seg A-2 | | blue
seg B-2 | | blue
seg *.csv | no space, stays one | orange
seg "*.csv" | in quotes | green
row after 5, file names
seg A-2 | | blue
seg B-2 | | blue
seg old town.csv | one word | orange
seg tea.csv | one word | orange
seg "*.csv" | stays | green
```

Look at `old town.csv`: it has a space, and still it is **one** word. The splitting (4) was over when the file names (5) came. This is why `for f in *.csv` is safe, and `for f in $(ls)` is not: `$( )` is step 3, and the splitting comes after it.

### What the quotes do

| | Step 3: `$x`, `$( )` | Step 4: split | Step 5: files |
| --- | --- | --- | --- |
| Without quotes | yes | yes | yes |
| `"double"` | yes | no | no |
| `'single'` | no | no | no |

This small table contains the whole [page about quoting](/programming/bash/03-quoting/).

:::tip[First visit?]
Learn the seven steps by heart. It is like the alphabet: boring for ten minutes, useful for thirty years. Read `eval` at least so far that you are afraid of it.
:::

## Why this matters

`rm -rf $dir/*` with an empty `dir`. `for i in {1..$n}`. `ssh host $cmd`. `find -name *.log` that works today and fails tomorrow. You know some of these riddles. With the list, they are no riddles any more, but simple consequences. And in an interview, "in which order does the shell expand?" separates people who have used Bash from people who know it.

## Objectives

After this page you can:

- name the steps in their order, and apply them to any line
- explain why braces do not work with variables
- say how many words a command gets, before you run it
- explain what `eval` does, and what to use instead
- know which places are not split

## Prerequisites

- [Quoting](/programming/bash/03-quoting/), [Files and wildcards](/programming/bash/11-files-and-wildcards/), [Arrays](/programming/bash/13-arrays/)

## Mental model

```mermaid
flowchart TD
  T["Text of the line"] --> A["1 Cut into pieces, aliases"]
  A --> B["2 Braces"]
  B --> C["3 Tilde, variables,<br/>commands, arithmetic"]
  C --> D["4 Split (only results of 3,<br/>only without quotes)"]
  D --> E["5 File names"]
  E --> F["6 Remove quotes"]
  F --> G["7 Redirect, start"]
```

An assembly line with seven workers. Each one sees the piece only once, and hands it on. Nothing ever goes back.

## In depth

### Step 1: pieces first

Bash decides what is a command, a pipe, a quote, **before** it replaces anything. So signs that come out of a variable are only text:

```bash title="signs.sh"
#!/usr/bin/env bash
x='a | wc -c'
echo $x
x='"two words"'
printf '[%s]\n' $x
x='> file'
echo hi $x
```

```bash
./signs.sh
```

```text
a | wc -c
["two]
[words"]
hi > file
```

The `|` from the variable is no pipe. The quotes from the variable do not hold anything together: they are normal characters, and the text is split between them. This is the reason why "options in a text" cannot work, and why you need an array.

**Aliases** (short names such as `ll`) belong to this step, too. In scripts they are switched off. Functions are better anyway.

### Step 2: braces do not know any values

```bash title="braces.sh"
#!/usr/bin/env bash
n=3
echo {1..$n}
echo {a,b}{1,2} file{,.bak} {01..03}
x='{a,b}'; echo $x
```

```bash
./braces.sh
```

```text
{1..3}
a1 a2 b1 b2 file file.bak 01 02 03
{a,b}
```

At step 2, `$n` is still the text `$n`. `{1..$n}` is no range, so it stays as it is, and in step 3, only the `$n` is replaced. And braces that come out of a variable are too late: step 2 is over.

`file{,.bak}` is a nice trick: an empty first part. `cp file{,.bak}` becomes `cp file file.bak`.

### Step 3: from left to right, once

```bash title="left.sh"
#!/usr/bin/env bash
i=5
echo $i $((i++)) $i
x=1
x=2 y=$x
echo "x=$x y=$y"
name='$(date)'
echo "$name"
```

```bash
./left.sh
```

```text
5 5 6
x=2 y=2
$(date)
```

- All replacements of this step happen in one walk from left to right. So the third word already sees the new `i`.
- The content of `name` is not looked at again. **A value cannot do anything by itself.** This is the most important safety of the shell. `eval` takes it away.
- `~` works only at the beginning of a word, or in an assignment directly after the `=` or after a `:` (`dir=~/bash`, `PATH=~/bin:$PATH`), and only without quotes: `"~/x"` stays as it is. Use `"$HOME/x"`.

### Step 4: splitting

Only results of step 3 are split, and only without quotes. The characters come from `IFS`:

```bash title="split.sh"
#!/usr/bin/env bash
show() { printf '%d:' "$#"; printf ' [%s]' "$@"; echo; }
p='a:b::c'
IFS=:
show $p
unset IFS
p='  a   b  '
show $p
show "$p"
e=''
show $e
show "$e"
show x$e
```

```bash
./split.sh
```

```text
4: [a] [b] [] [c]
2: [a] [b]
1: [  a   b  ]
0: []
1: []
1: [x]
```

- With a visible separator, two in a row give an empty word. Spaces in a row count as one.
- In the fourth line, `0: []`, there is no word. The brackets come from `printf`, which prints its pattern at least once, also without a value. So look at the number in front.
- An empty variable without quotes disappears completely: **0** words. In quotes, it is one empty word. This is the reason for `[ $x = a ]: unary operator expected`: the word is missing.

`show` is a tool that you should keep: it prints how many words a command gets, and which ones.

### Where Bash does not split

At some places, there can be only one word. There, steps 4 and 5 are left out, and the quotes are not necessary:

| Place | Example |
| --- | --- |
| Assignment | `y=$x`, `y=$(cmd)` |
| `[[ ]]` | `[[ -f $x ]]`. But on the right side of `==`, a bare `$x` is a pattern |
| `case` | `case $x in` |
| `(( ))` | `(( n > 3 ))` |
| `<<<` | `cmd <<< $x` |

Everywhere else: quotes. Whoever always writes them never has to remember this table. For redirections (`> $file`), Bash needs exactly **one** word. Everything else gives `ambiguous redirect`: a value with a space (two words), an empty or missing variable (no word), or a pattern that fits several files.

### Step 5: names of files

```bash title="glob.sh"
#!/usr/bin/env bash
mkdir -p g; cd g; touch a.log b.log
echo find . -name *.log
echo find . -name '*.log'
echo *.none
x='*.log'
echo $x
```

```bash
./glob.sh
```

```text
find . -name a.log b.log
find . -name *.log
*.none
a.log b.log
```

The first line is the fault that "worked yesterday". If there is no log in your directory, the star stays, and `find` gets the pattern. With one log, `find` gets its name, and finds only this one. With two, it stops with an error. The quotes give the star to `find`.

Step 5 is the last one that makes words. Its results are never split again. So names with spaces are safe here.

### Step 6 and 7

The quotes that **you have typed** are removed. Quotes that came out of a variable stay, because they are data.

Then the redirections are opened, **from left to right**, and only then the program starts. So `sort f > f` empties the file first, and `sudo cmd > /root/x` opens the file without `sudo`. And `cmd 2>&1 > file` is something else than `cmd > file 2>&1`.

At last, Bash looks for the command: function, built-in, `PATH`.

### `eval`: once more, from the beginning

`eval` takes its words, glues them together into one text, and sends this text through **all seven steps again**:

```bash title="eval.sh"
#!/usr/bin/env bash
cmd='echo "two   words"'
$cmd
echo "--"
eval "$cmd"
```

```bash
./eval.sh
```

```text
"two words"
--
two   words
```

It works, and people are happy. Until somebody else fills the variable:

```bash title="evil.sh"
#!/usr/bin/env bash
greet() { eval "echo Hello $1"; }
greet 'Omar'
greet 'Omar; echo "now I run anything I like as $(id -un)"'
```

```bash
./evil.sh
```

```text
Hello Omar
Hello Omar
now I run anything I like as mira
```

The name was data. `eval` made a program out of it. Nearly always, there is a better way:

| Somebody wants | With `eval` | Better |
| --- | --- | --- |
| A command in a variable | `eval "$cmd"` | An array: `"${cmd[@]}"` |
| A variable whose name is in a variable | `eval "x=\$$name"` | `${!name}` or `declare -n` |
| Set a variable by name | `eval "$name=$value"` | `printf -v "$name" '%s' "$value"` |
| `{1..$n}` | `eval "echo {1..$n}"` | `for (( ))`, `seq` |

It is right only for text that was **made for the shell** by a program that you trust: `eval "$(ssh-agent)"` or `eval "$(direnv hook bash)"`.

And `eval` has hidden relatives. These, too, run a text through all steps again: `${x@P}` (it reads the value like a prompt, and runs each `$( )` in it), `bash -c "$x"`, `ssh host "$x"`, `source file`, `trap "$x"`, and `(( ))` with an array index in the value. The page about security has more.

### `${x@Q}`: the way back

`${x@Q}` makes a text that gives exactly the same value again after all seven steps. So if you **must** build a line for a shell, for example for `ssh`, then with this. (`printf '%q '` does the same, also in old versions.)

```bash title="quoted.sh"
#!/usr/bin/env bash
file="it's \$5 *.txt"
echo "${file@Q}"
bash -c "printf '[%s]\n' ${file@Q}"
```

```bash
./quoted.sh
```

```text
'it'\''s $5 *.txt'
[it's $5 *.txt]
```

## Worked example

**Problem:** `mv $src/{a,b}*.txt "$dst"`. How many words does `mv` get? In the directory `my files` are `a1.txt`, `a2.txt` and `b.txt`. Without running it.

```bash
mkdir -p "my files" out; touch "my files/a1.txt" "my files/a2.txt" "my files/b.txt"
```

1. **Pieces:** `mv`, `$src/{a,b}*.txt`, `"$dst"`.
2. **Braces:** `$src/a*.txt`, `$src/b*.txt`. So now two words.
3. **Replace:** `my files/a*.txt`, `my files/b*.txt`, `out`.
4. **Split:** `$src` was bare. `my`, `files/a*.txt`, `my`, `files/b*.txt`.
5. **File names:** there is no directory `files`. The patterns stay as they are.
6. So `mv` gets 5 words: `my`, `files/a*.txt`, `my`, `files/b*.txt`, `out`.

Now check it, with `printf` instead of `mv`:

```bash title="count.sh"
#!/usr/bin/env bash
src="my files" dst=out
show() { printf '%d words:' "$#"; printf ' [%s]' "$@"; echo; }
show $src/{a,b}*.txt "$dst"
show "$src"/{a,b}*.txt "$dst"
```

```bash
./count.sh
```

```text
5 words: [my] [files/a*.txt] [my] [files/b*.txt] [out]
4 words: [my files/a1.txt] [my files/a2.txt] [my files/b.txt] [out]
```

The repair: quotes around the variable, braces and star outside of them. The second line gives four right words.

## Demo lab

Files are in
[`labs/programming/bash/27-expansion`](https://github.com/prasaisushant/learn/tree/main/labs/programming/bash/27-expansion), on your computer `/labs/27-expansion` ([the short name](/programming/bash/01-first-script/#demo-lab) from the first lesson).

This lab is a prediction. The file `lines.txt` has 12 lines with commands. They all run in a directory with the files `a.txt`, `b c.txt` and `n1`, and with the variables from the head of the file.

1. Write `~/bash/answers.sh`: for each line, one line `echo NUMBER_OF_WORDS`, only with your head. The command itself (`show`) does not count.
2. Check it: `bash /labs/27-expansion/check.sh ~/bash/answers.sh`. Expected: `12 of 12 correct`. For wrong answers, it shows the words.

```text title="lines.txt"
# s='a b'   e=''   p='*.txt'   q='"x y"'   n=2   list=(1 "2 3")
show $s
show "$s"
show $s$s
show $e x
show "$e" x
show $p
show "$p"
show $q
show {1..$n}
show {a,b}"$s"
show "${list[@]}" ${list[@]}
show n? n[0-9] '*' z*
```

<details>
<summary>Solution</summary>

```bash title="answers.sh"
#!/usr/bin/env bash
echo 2     # a, b
echo 1     # quotes: no splitting
echo 3     # a, ba, b
echo 1     # the empty one disappears
echo 2     # an empty word, and x
echo 2     # a.txt and "b c.txt": names of files are not split
echo 1     # no step 5 in quotes
echo 2     # "x and y": quotes from a variable are only characters
echo 1     # {1..2} is too late for step 2
echo 2     # aa b, ba b
echo 5     # 1, "2 3", and then 1, 2, 3
echo 4     # n1, n1, *, z*: no file, so the pattern stays
```

</details>

## Exercises

**Recall**

1. Name the seven steps in their order.
2. Which steps do double quotes switch off, which ones single quotes?
3. Why does `x='$HOME'; echo "$x"` not print your home directory?

**Apply**

4. Without running it: what does `x=5; y='$x'; echo $y "$y" $((y))` do?
5. Print the variable whose name is in `$v`, without `eval`.
6. Build a line for `bash -c` that creates a file with the name in `$f`, for any name.

**Troubleshoot**

7. `opts="--name 'Blue Cup'"; cmd $opts`. How many words does `cmd` get, and which?
8. `find . -name *.txt` says `paths must precede expression`, but only in one directory. Why?
9. `rm "$dir/*.tmp"` says that there is no such file, although there are ten. Why?

**Design**

10. A colleague wants a configuration in which users may write commands with pipes. How do you answer?
11. Why is it good that Bash looks at each value only once?
12. In which cases is `$x` without quotes right?

<details>
<summary>Solutions</summary>

1. Pieces and aliases, braces, replacing (tilde, variables, commands, arithmetic), splitting, file names, removing quotes, redirecting and starting.
2. Double quotes: braces, tilde, splitting, file names. Single quotes: everything.
3. Step 3 replaces `$x`, and does not look at the result again.
4. `$y` prints `$x` twice, as a text. `$((y))` is special: arithmetic reads names of variables by itself, but the value `$x` is no number and no name, so there is an error, and the whole line prints nothing. With `y=x`, it would be 5.
5. `echo "${!v}"`
6. ```bash
   f="it's new; ls"
   bash -c "touch -- ${f@Q}" && ls it*
   rm -- "$f"
   bash -c 'touch -- "$1"' _ "$f" && ls it*; rm -- "$f"
   ```

   ```text
   it's new; ls
   it's new; ls
   ```

   The second form is better: the value never becomes a part of the program.
7. Three: `--name`, `'Blue` and `Cup'`. The quotes came out of a variable, so they are only characters.
8. In this directory are several `.txt` files. Step 5 puts their names into the line. Quotes: `-name '*.txt'`.
9. In quotes, there is no step 5. `rm` gets a name with a star. `rm "$dir"/*.tmp`.
10. Then it is not a configuration but a program, with all rights of the script. If they are the same people, a script of their own is more honest. If they are others: a fixed list of actions with names.
11. Data from outside (names, texts) cannot become commands, as long as nobody starts a second round.
12. If you **want** splitting or patterns: a pattern in `[[ $f == $pattern ]]`, or a list of single words that you control. Then with a comment. And at the places of the table above.

</details>

## Break-fix scenario

Time limit: 15 minutes. `broken.sh` should print N stars, then all files with an ending, then run a command from a variable.

```bash title="broken.sh"
#!/usr/bin/env bash
n=$1
ending=$2
for i in {1..$n}; do
  line="$line*"
done
echo $line
pattern="*.$ending"
for f in "$pattern"; do
  echo "file: $f"
done
cmd="ls -l | wc -l"
$cmd
```

**What Lena reports:** "`broken.sh 5 txt`: only one star, or, no, a list of all my files! Then `file: *.txt`. Then: `ls: cannot access '|'`. Three commands, three faults."

<details>
<summary>Solution</summary>

1. `{1..$n}`: braces come before variables. One round.
2. `echo $line`: a bare star becomes a list of files (step 5).
3. `"$pattern"`: no step 5 in quotes. Here, one must leave the quotes away, but only around the pattern, or better, write the star outside: `*."$ending"`.
4. The pipe in the variable is only text, because step 1 is over. A function is the right box for a command with a pipe.

```bash title="fixed.sh"
#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
n=$1
ending=$2
line=""
for (( i = 0; i < n; i++ )); do line+="*"; done
echo "$line"
for f in *."$ending"; do
  echo "file: $f"
done
count() { find . -maxdepth 1 -name "*.$ending" | wc -l; }
count
```

```bash
touch "x y.txt" z.txt
./fixed.sh 5 txt
```

```text
*****
file: x y.txt
file: z.txt
2
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What comes first?
- Variables
+ Braces such as `{1..3}`
- File names
! So a variable inside of the braces is too late.

? Which results are split at spaces?
- All words of the line
+ Results of `$x` and `$( )` without quotes
- Names of files from `*`
! File names come after the splitting, so they stay whole.

? `x=''; show $x`. How many words does `show` get?
= 0
! Bare and empty: the word disappears.

? `x='a | b'; echo $x`. What is the `|`?
- A pipe
+ A normal character
- An error
! Bash looks for pipes before it replaces variables.

? Which step do single quotes allow?
- Variables
- File names
+ None
! Everything stays as it is written.

? What does `eval` do?
+ It sends a text through all steps again
- It checks a text for faults
- It calculates
! So data can become commands.

? What do you use for a command in a variable?
- `eval "$cmd"`
+ An array and `"${cmd[@]}"`
- `$cmd`
! Words stay words, nothing is run by surprise.

? When does Bash open the file for `>`?
- After the command
- At the first output
+ Before the command starts
! This is why `sort f > f` gives an empty file.

? Where is `$x` safe without quotes?
- `rm $x`
+ `y=$x`
- `for f in $x`
! In an assignment, there is no splitting and no pattern.

? `find . -name *.log` works sometimes. What decides?
+ Which files are in your current directory
- The version of `find`
- The size of the logs
! Bash replaces the star before `find` starts.
```

## Common mistakes

- **Adding quotes until it works.** Think: which step do I want, which one not?
- **`$(cat file)` in a loop**, because "it is only step 3". But then come 4 and 5.
- **`echo` for checking.** It hides the borders of the words. Use `printf '[%s]\n'`.
- **`eval` because of quotes in a variable.** The variable should be an array.

## In production

- **YAML files** of pipelines have a layer of their own **before** Bash: `${{ github.event.issue.title }}` is put into the script as a text. Then it goes through all seven steps. This is an `eval` that nobody has written, and a well-known hole. Give such values as environment variables.
- **`ssh`, `docker exec sh -c`, `kubectl exec -- sh -c`:** two shells, so all steps twice. The page about many servers handles this.
- **Makefiles** replace `$` first. For the shell, one must write `$$`.

## The same idea in other languages

| Language | What is different |
| --- | --- |
| [Python: other programs](/programming/python/23-other-programs/) | `subprocess.run([...])` takes a list of words. No step at all happens. With `shell=True`, all of them come back |
| [Go: strings](/programming/go/07-strings/) | A string is only a string. There is nothing that looks into it |

## Oral questions

1. *In which order does Bash work on a line?* Strong answer: the list, with one effect for at least three steps. ([The basics](#from-a-line-to-a-command))
2. *Why is `for f in *.csv` safe, but `for f in $(ls *.csv)` not?* Strong answer: file names after the splitting. ([Step 5](#step-5-names-of-files))
3. *Why does `{1..$n}` not work?* Strong answer: braces first; three ways instead. ([Step 2](#step-2-braces-do-not-know-any-values))
4. *When is `eval` right?* Strong answer: nearly never; text made for the shell by a trusted program; the alternatives. ([eval](#eval-once-more-from-the-beginning))
5. *A variable contains `$(rm x)`. Is `echo "$v"` dangerous?* Strong answer: no, each step happens once; dangerous are `eval`, `bash -c`, `ssh`, arithmetic. ([Step 3](#step-3-from-left-to-right-once))

## Cheat sheet

| Task | How |
| --- | --- |
| Show the words | `printf '[%s]\n' ...` |
| Pattern to a program | `find . -name '*.log'` |
| Variable with a pattern behind it | `"$dir"/*.log` |
| Numbers up to a variable | `for (( i = 1; i <= n; i++ ))` |
| Command with options | `cmd=(rsync -a); cmd+=("$x"); "${cmd[@]}"` |
| Variable by name | `${!name}`, `printf -v "$name" '%s' "$v"` |
| Text for another shell | `${x@Q}` |
| Values for `bash -c` | `bash -c '... "$1"' _ "$x"` |

## Primary sources

- [Bash manual: Shell operation](https://www.gnu.org/software/bash/manual/bash.html#Shell-Operation) and [Shell expansions](https://www.gnu.org/software/bash/manual/bash.html#Shell-Expansions)
- [BashFAQ 048: eval](https://mywiki.wooledge.org/BashFAQ/048)

```next
Seven steps, one line, no more riddles. "And then the command starts," you have read. Such a small word: *starts*.
But who starts it? And where does a variable go if you set it in a pipe? The answer has to do with cloning. For each of your commands, Bash makes a copy of itself, and lets it die.
/programming/bash/28-processes/ | Processes and subshells
```
