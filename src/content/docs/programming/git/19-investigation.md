---
title: Finding the cause
description: Find out who changed a line and why, when something disappeared, and which of many commits broke the program, with blame, log and bisect.
sidebar:
  label: Finding the cause
  order: 19
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 80 minutes with the lab.*

```story
"Sum 10.70, tax 0.74", writes the tax office. "Correct would be 0.70." Four cents. In four branches, on every receipt, for months.
Lena, Ben and Asha sit at the table and look at their shoes. "It was right in version 1.0", says Ben. "I tested it myself."
Between 1.0 and today there are 68 commits. You could read them all. Or you ask six questions that can only be answered with yes or no.
```

```guess
? I think of a number between 1 and 1,000. You may only ask "bigger or smaller?". How many questions do you need at most?
- About 500
- About 50
+ 10
! Each answer throws away half of the numbers. 1,000, 500, 250 ... After ten halvings, one is left.
```

## The basics first

### Three questions for three tools

```cards
person | Who and why? | This line looks strange. `git blame` shows for each line the commit that wrote it last
clock | When did it change? | A word, a setting, a function has disappeared. `git log -S` searches through all versions
question | Which commit broke it? | It worked before and does not work now. `git bisect` halves until it is found
```

### `git blame`: a name beside each line

```bash
bash ~/learn/labs/programming/git/19-investigation/setup.sh
cd ~/detective-lab
git blame till.sh
```

```text
Created /home/you/detective-lab. In v1.0.0, the tax was right.
^6169dc8 (Lena 2025-06-02 09:00:00 +0000 1) #!/usr/bin/env bash
^6169dc8 (Lena 2025-06-02 09:00:00 +0000 2) # till.sh CENTS ...   prints the sum and the tax that is in it (7 of 107)
^6169dc8 (Lena 2025-06-02 09:00:00 +0000 3) sum=0
^6169dc8 (Lena 2025-06-02 09:00:00 +0000 4) for price in "$@"; do
83757317 (Lena 2025-11-29 09:00:00 +0000 5)     sum=$((sum + price))
^6169dc8 (Lena 2025-06-02 09:00:00 +0000 6) done
31ab2e37 (Lena 2025-09-09 09:00:00 +0000 7) tax=$((sum * 7 / 100))
^6169dc8 (Lena 2025-06-02 09:00:00 +0000 8) echo "Total: $sum"
^6169dc8 (Lena 2025-06-02 09:00:00 +0000 9) echo "Tax: $tax"
```

From left to right: the commit, who wrote the line, when, the number of the line, and the line itself. A `^` in front of the hash marks the very first commit. So `^` lines are as old as the project. If you ask only for a part of the history (`git blame v2.0..HEAD -- FILE`), `^` means "from here or older". (`blame` prints one character of the hash more than `git log`, because the `^` needs a place.)

The line with the tax was written in another commit than its neighbours. Ask this commit:

```bash
git show 31ab2e3
```

```text
commit 31ab2e37477130a46dcca86d76f0a83eb8b39993
Author: Lena <lena@example.com>
Date:   Tue Sep 9 09:00:00 2025 +0000

    Simplify the calculation

diff --git a/till.sh b/till.sh
index 308a94a..41f041d 100644
--- a/till.sh
+++ b/till.sh
@@ -4,6 +4,6 @@ sum=0
 for price in "$@"; do
   sum=$((sum + price))
 done
-tax=$((sum * 7 / 107))
+tax=$((sum * 7 / 100))
 echo "Total: $sum"
 echo "Tax: $tax"
```

"Simplify the calculation." The `107` has become `100`. Whether that is the cause, you will prove in a minute.

But why should 107 be right? The prices **already contain** the tax. A price of 10.70 is made of 10.00 and 7 percent tax:

```boxes
title 10.70 on the receipt has 107 parts
row The price
seg 100 parts: 10.00 for the café | | blue
seg 7 parts: 0.70 tax | | orange
```

So the tax is 7 of **107** parts of the sum, and not 7 of 100.

:::note[Blame is a bad word]
The command shows who touched a line **last**, not who is guilty. Maybe they only moved it. And usually, the question is not "who?", but "**why?**". The answer is in the commit message, if somebody has written a good one.
:::

### `git bisect`: halve it

```scene
title Six questions instead of 68
g yes 5,0.6 "v1.0.0" "good"
a question 50,0.6 "The middle" "try it"
b bad 95,0.6 "today" "wrong"
step You tell Git one commit that was good and one that is bad. | g>a "" green ; a>b "" red | hi g,b
step Git takes you exactly to the middle. You try it: is the tax right here? | g>a "" gray ; a>b "" gray | hi a
step "Good": then the mistake came later, and the first half is out. "Bad": then it is in the first half. | g>a "out" green ; a>b "in here" red | hi a,b
step Then the middle of the rest. After a few steps, one single commit is left. | a>b "" red | hi b
```

You will do this in the part [Bisect, by hand](#bisect-by-hand).

:::tip[First visit?]
`git blame FILE`, then `git show HASH`. And remember that there is `bisect`. You will be glad about it on a bad day.
:::

## Why this matters

A web shop gets slower and slower. Two experienced people search for a week. They measure the database, the network, the memory. They have three theories and a lot of diagrams.

On the eighth day, somebody asks: "When was it still fast?" In March. There are 1,400 commits between March and now. They write a small script that measures one page, start `git bisect run`, and go to lunch. After eleven steps, the answer is there: a commit with the title "Update the logging library".

Nobody had suspected it. A theory would never have found it. **If you know that it worked before, you do not have to understand the program. You only have to be able to test it.**

## Objectives

After this page you can:

- find the reason for a line, also through moves and formatting
- search for the moment when a word appeared or disappeared
- follow the history of a function or of a renamed file
- find a faulty commit with `bisect`, by hand and automatically
- deal with commits that cannot be tested

## Prerequisites

- [The history](/programming/git/03-history/), [Good commits](/programming/git/06-good-commits/)
- [Tags](/programming/git/17-tags-and-releases/)
- Useful: exit codes in Bash, see [Decisions](/programming/bash/05-decisions/)

## Mental model

```mermaid
flowchart TB
  S{"What do you know?"}
  S -->|"I see a strange line"| B["git blame, git log -L"]
  S -->|"I know a word that is gone"| P["git log -S"]
  S -->|"I know when it worked"| X["git bisect"]
  B --> W["git show: why?"]
  P --> W
  X --> W
```

The history is a witness that forgets nothing. But it only answers what it is asked. All three ways end at the same place: one commit, and the question about its reason.

## In depth

### `blame` and its false tracks

Somebody has indented a line again. Now this person is named beside it, although they changed only spaces. In our lab, it is line 5, with the commit "Format the code". Imagine this for a whole file! Four options look behind it:

| Option | Ignores or follows |
| --- | --- |
| `-w` | Changes in spaces |
| `-M` | Lines that were moved inside the file |
| `-C` | Lines that came from another file which was changed in the same commit. `-C -C` also looks into the commit that created the file, `-C -C -C` into all commits. The more, the slower. If a line came from another file, `blame` also prints the name of this file |
| `-L 5,10` | Only these lines |

```bash
git blame -s -L 4,6 till.sh
git blame -s -w -L 4,6 till.sh
```

```text
^6169dc8 4) for price in "$@"; do
83757317 5)     sum=$((sum + price))
^6169dc8 6) done
^6169dc8 4) for price in "$@"; do
^6169dc8 5)     sum=$((sum + price))
^6169dc8 6) done
```

(`-s` leaves out name and date.) Without `-w`, the indented line belongs to "Format the code". With it, you see the true origin.

For large format commits, write their hash into a file. Then `blame` can skip them:

```bash
git log --format='%H # %s' --grep="Format the code" > .git-blame-ignore-revs
cat .git-blame-ignore-revs
git config blame.ignoreRevsFile .git-blame-ignore-revs
git blame -s -L 4,6 till.sh
```

```text
8375731786501191eab0024d7da40428af4ed5b0 # Format the code
^6169dc8 4) for price in "$@"; do
^6169dc8 5)     sum=$((sum + price))
^6169dc8 6) done
```

`%H` is the full hash. GitHub reads the file with exactly this name, too. Two things are still missing for your team: **commit the file**, and tell everybody to type the line `git config blame.ignoreRevsFile ...` once. A clone does not copy settings. (If you see `00000000 (Not Committed Yet` in a `blame`: this line is changed in your folder, and in no commit yet.)

To look **before** a commit, blame its parent: `git blame 31ab2e3~1 -- till.sh`. So you go back step by step, "and before that?". On GitHub, this is the small button beside each block.

### The life of a function: `git log -L`

`blame` only shows the last one. `-L` shows **all** changes of some lines, with diffs:

```bash
git log -L '/^tax=/,+1:till.sh' --oneline
```

```text
31ab2e3 Simplify the calculation

diff --git a/till.sh b/till.sh
--- a/till.sh
+++ b/till.sh
@@ -7,1 +7,1 @@
-tax=$((sum * 7 / 107))
+tax=$((sum * 7 / 100))
6169dc8 Add the till

diff --git a/till.sh b/till.sh
--- /dev/null
+++ b/till.sh
@@ -0,0 +7,1 @@
+tax=$((sum * 7 / 107))
```

`/^tax=/` is the first line that begins with `tax=`, `+1` means one line from there, then comes the file. For functions in many languages, there is a short form: `git log -L :NAME:FILE`.

### When did it disappear? `-S` and `-G`

There was once a setting `sound=on`. Today it is not there, so `blame` cannot help: there is no line beside which something could stand.

```bash
git log -S 'sound=on' --oneline -- till.conf
git show HEAD:till.conf
```

```text
1133dc3 Clean up the settings
917385a Beep after each article
receipt=long
```

You know `-S` ("pickaxe") from [the history](/programming/git/03-history/): commits in which the **number** of occurrences has changed. Two hits: it came, and it went. The upper one is the newer. The last line is the file as it is today, without the sound.

| Option | Finds commits in which ... |
| --- | --- |
| `-S 'TEXT'` | the text appears more or less often than before |
| `-S 'PATTERN' --pickaxe-regex` | the same, with a pattern |
| `-G 'PATTERN'` | a changed line fits the pattern, also if it was only moved |

If you do not know on which branch: `--all`. And to search in **one** state instead of the history: `git grep 'TEXT' v1.0.0`.

### Files that were renamed or deleted

- `git log --follow -- FILE` follows a file beyond a renaming.
- `git log --diff-filter=D --name-only --oneline` lists what was deleted, and when.
- `git log --oneline -- 'docs/*.md'` shows everything about a group of files.

### Bisect, by hand

What you need is a **test**, a clear answer to "right or wrong". For 10.70, the tax must be 0.70:

```bash
bash till.sh 1070
git bisect start
git bisect bad
git bisect good v1.0.0
```

```text
Total: 1070
Tax: 74
status: waiting for both good and bad commits
status: waiting for good commit(s), bad commit known
Bisecting: 33 revisions left to test after this (roughly 5 steps)
[b703a6b48f6aef2c8abbe2da3206dcc48848e328] Add note 44
```

`bad` without a name means: here, where I am. The two `status` lines only say what is still missing. Then Git says how many are left and has already gone to the middle. You are on an old commit now, with a detached `HEAD`. Test it, and tell Git the answer:

```bash
bash till.sh 1070
git bisect bad
bash till.sh 1070
git bisect good
```

```text
Total: 1070
Tax: 74
Bisecting: 16 revisions left to test after this (roughly 4 steps)
[0e81b9b28515492622cb830725f536a3c8659291] Add note 27
Total: 1070
Tax: 70
Bisecting: 8 revisions left to test after this (roughly 3 steps)
[fc359338dd1c3fef8afff6040be559fb1192fc48] Add note 35
```

And so on. If you get lost, `git bisect log` shows your answers. At the end, or at any time, `git bisect reset` brings you back to where you started:

```bash
git bisect reset
```

```text
Previous HEAD position was fc35933 Add note 35
Switched to branch 'main'
```

### Bisect, automatically

If a program can give the answer, you do not have to do anything. It must only end with the right **exit code**:

| Exit code | Meaning for `bisect run` |
| --- | --- |
| 0 | good |
| 1 to 124, 126, 127 | bad |
| 125 | I cannot test this one, skip it |
| 128 and more | Something is seriously wrong, stop |

```bash
cat > /tmp/test-tax.sh <<'EOT'
#!/usr/bin/env bash
[ "$(bash till.sh 1070 | tail -1)" = "Tax: 70" ]
EOT
git bisect start HEAD v1.0.0
git bisect run bash /tmp/test-tax.sh
git bisect reset
```

```text
Bisecting: 33 revisions left to test after this (roughly 5 steps)
[b703a6b48f6aef2c8abbe2da3206dcc48848e328] Add note 44
running 'bash' '/tmp/test-tax.sh'
Bisecting: 16 revisions left to test after this (roughly 4 steps)
[0e81b9b28515492622cb830725f536a3c8659291] Add note 27
running 'bash' '/tmp/test-tax.sh'
Bisecting: 8 revisions left to test after this (roughly 3 steps)
[fc359338dd1c3fef8afff6040be559fb1192fc48] Add note 35
running 'bash' '/tmp/test-tax.sh'
Bisecting: 3 revisions left to test after this (roughly 2 steps)
[607334bcdf46fe4c7eeafea55ddfbaf1ac58de35] Add note 31
running 'bash' '/tmp/test-tax.sh'
Bisecting: 1 revision left to test after this (roughly 1 step)
[31ab2e37477130a46dcca86d76f0a83eb8b39993] Simplify the calculation
running 'bash' '/tmp/test-tax.sh'
Bisecting: 0 revisions left to test after this (roughly 0 steps)
[5fea31c62ee5f46eae11c44a7a651bb4e56df6af] Add note 32
running 'bash' '/tmp/test-tax.sh'
31ab2e37477130a46dcca86d76f0a83eb8b39993 is the first bad commit
commit 31ab2e37477130a46dcca86d76f0a83eb8b39993
Author: Lena <lena@example.com>
Date:   Tue Sep 9 09:00:00 2025 +0000

    Simplify the calculation

 till.sh | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
bisect found first bad commit
Previous HEAD position was 5fea31c Add note 32
Switched to branch 'main'
```

The end looks strange: "0 revisions left", and still one more test? "After this" means: after the present test. This is what happens in the last three steps:

```scene
title Why the last test is one before the fault
a tower 10,0.7 "Note 31" "607334b"
b tower 48,0.7 "Note 32" "5fea31c"
c tower 86,0.7 "Simplify ..." "31ab2e3"
step Note 31 is **good**. So the fault came later. | a>b "" green | hi a
step `31ab2e3` is **bad**. But perhaps its parent is bad already? | b>c "" red | hi c
step So Git tests the parent, note 32. It is **good**. | a>b "" green ; b>c "" red | hi b
step Good before, bad here: `31ab2e3` is the first bad commit. | b>c "here!" red | hi c
```

`git bisect start BAD GOOD` is the short form, first the bad one. The last command in the script decides about the exit code: `[ ... ]` gives 0 if the two are the same.

Proven: `31ab2e3`. The script lies in `/tmp`, **outside** the repository, for a good reason: during the search, the folder is always at another state. A test file that is already committed would disappear in old commits, and an untracked one can be in the way.

:::caution[Your test must be able to say "good"]
Always run it at both ends before you start: at the good commit it must give 0, at the bad one not 0. A test with a typing mistake is always "bad", and then `bisect` convincingly blames the first commit after the good one.
:::

Bisect believes three things. If one of them is wrong, it names an innocent commit, and sounds just as sure:

- **There is one change from good to bad.** If the mistake came, went and came again, you land at one of these places. Then choose a smaller range.
- **Only the commit is different.** Old build results, a cache, a database from the step before, a package that is a different one today: all of this is not in the commit. So clean up in the script, for example with `git clean -fdx` in a clone that you can throw away.
- **Your answers were right.** One wrong one can be repaired: `git bisect log > /tmp/log`, delete the wrong line and everything after it, then `git bisect replay /tmp/log`.

So always test the named commit **and** its parent once more, from a clean state.

Two messages can come at the start:

| Message | Reason | What you do |
| --- | --- | --- |
| `Some good revs are not ancestors of the bad rev` | You have mixed up good and bad | Start again: first the bad one, then the good one |
| `a merge base must be tested` | The good commit lies on another branch, so Git first asks for the common beginning | Test it. Is it good, the search goes on as usual. Is it bad, see the picture |

```mermaid
flowchart LR
  B["common beginning<br/>BAD"] --> G1["repair"] --> G["release/1.0<br/>good"]
  B --> M1["..."] --> M["main<br/>bad"]
```

In this picture, the fault is older than the branch. It was repaired only on `release/1.0`. So there is no commit on `main` that broke something. Look for the **repair**, and bring it to `main` with `cherry-pick`.

You know in which folder the fault must be? `git bisect start BAD GOOD -- network/` tests only commits that touch it. This is quicker, and wrong if the cause is somewhere else.

### Commits that cannot be tested

In the middle, there is a commit in which the program does not even start, for another reason. If you say "bad", you lead Git to the wrong place. Say `git bisect skip`, or let your script end with `exit 125`:

```bash norun title="A pattern for compiled programs"
make || exit 125
./program --test
```

Git then takes a neighbour. If the culprit lies among the skipped ones, Git gives you a short list instead of one name: "one of these three".

### Not only for mistakes

Sometimes you search for the opposite: "since when does it work?" Then *good* and *bad* are confusing. Give the two states other names:

```bash norun
git bisect start --term-old=slow --term-new=fast
git bisect slow v1.0.0
git bisect fast main
```

In projects with merges, `git bisect start --first-parent` tests only the merges on `main`, one step for each pull request.

## Worked example

**Problem:** Mira asks: "The tills used to beep after each article. Since when don't they, and may I have it back?"

1. **What do I know?** The word is gone, so `-S`. In which file? I do not know, so search everywhere:

   ```bash
   git log -S 'sound' --format='%h %ad %an: %s' --date=short
   ```

   ```text
   1133dc3 2025-10-21 Asha: Clean up the settings
   917385a 2025-08-01 Asha: Beep after each article
   ```

   So they beeped from 1 August to 21 October. That answers "since when".

2. **Why was it removed?** Look at the whole commit. (`%n` in the format is a line break.)

   ```bash
   git show --format='%h %an%n%n%B' $(git log -S 'sound' --format=%h -1)
   ```

   ```text
   1133dc3 Asha

   Clean up the settings

   diff --git a/till.conf b/till.conf
   index b355381..1cc2072 100644
   --- a/till.conf
   +++ b/till.conf
   @@ -1,2 +1 @@
    receipt=long
   -sound=on
   ```

   "Clean up the settings." It does not say why. In the end, only asking helps: Asha thought that nobody needed it. A better message would have saved this conversation.

3. **Bring it back**, with a reason this time: `git revert HASH`, and in the message: "The cashiers need the beep, they do not look at the screen."

Two minutes, although nobody could remember anything.

## Demo lab

You already have the lab, `~/detective-lab`. The files are in [`labs/programming/git/19-investigation`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/19-investigation). Imagine that you had not read the page:

1. Find with `git bisect run` the commit that broke the tax.
2. Find the commit that removed `sound=on`.
3. Write `answers.txt`, with these three lines (short hashes are enough):

   ```text title="answers.txt"
   tax: HASH
   author: FIRST NAME
   sound: HASH
   ```

4. Repair the tax in `till.sh`, and commit it, with a message that mentions the faulty commit.
5. Run `check.sh`. Expected: `5 of 5 correct`.

<details>
<summary>Solution</summary>

For step 1, the two lines from the page:

```bash norun
git bisect start HEAD v1.0.0
git bisect run bash /tmp/test-tax.sh
git bisect reset
```

And now everything together. Here, `-S` finds the same commit in a second way:

```bash
tax=$(git log -S 'sum * 7 / 100)' --format=%h | tail -1)
sound=$(git log -S 'sound=on' --format=%h | head -1)
printf '%s\n' "tax: $tax" "author: $(git log -1 --format=%an $tax)" "sound: $sound" > answers.txt
cat answers.txt
sed -i 's/sum \* 7 \/ 100/sum * 7 \/ 107/' till.sh
bash till.sh 1070
git commit -q -am "Calculate the tax that is contained in the sum" -m "The prices already include 7 %, so it is 7 of 107, not 7 of 100. Broken since $tax."
bash ~/learn/labs/programming/git/19-investigation/check.sh
```

```text
tax: 31ab2e3
author: Lena
sound: 1133dc3
Total: 1070
Tax: 70
ok     tax: the commit that broke the tax
ok     author: who wrote it
ok     sound: the commit that removed the setting sound=on
ok     the bisect is finished
ok     till.sh calculates the tax correctly again
5 of 5 correct
```

`-S` works here, because we knew what the mistake looked like. If you do not know that, only `bisect` helps.

A plain `git revert` would have been enough, too. But the new message explains the reason, and next to the line, `git blame` will show it to everybody.

</details>

## Exercises

**Recall**

1. What does `git blame` show for each line, and what does it not show?
2. What is the difference between `-S` and `-G`?
3. What does exit code 125 mean for `git bisect run`?

**Apply**

4. Who last changed lines 40 to 60 of `app.py`, without counting changes in spaces?
5. Between a good and a bad commit, there are 2,000 commits. How many tests are necessary, roughly?
6. A function `check_card` no longer exists in any file. Find the commit that removed it.

**Troubleshoot**

7. `git blame` shows the same person and the same commit for all 900 lines. What do you do?
8. `git bisect` ends at the very first commit after the good one, and this one only changes the README. What do you suspect?
9. After your search, `git status` says `You are currently bisecting`. What is missing?

**Design**

10. The mistake appears only in one of ten runs. How do you build the test for `bisect`?
11. What must commits be like, so that `bisect` works well? Name three properties.
12. A manager asks for a list "who caused which error", made with `git blame`. What do you answer?

<details>
<summary>Solutions</summary>

1. The last commit that changed it, with author and date. Not: who had the idea, who asked for it, and what the line looked like before.
2. `-S`: the number of occurrences has changed. `-G`: some changed line fits the pattern.
3. This commit cannot be tested. Skip it.
4. `git blame -w -L 40,60 app.py`
5. About 11, because 2 to the power of 11 is 2,048.
6. `git log -S 'check_card' --oneline --all`, the newest hit.
7. Probably a format commit. `git blame -w`, or skip it with `--ignore-rev HASH`, and for everybody with `.git-blame-ignore-revs`.
8. The test always says "bad", also for the good state: a mistake in the test, or something is missing in old commits. Run it by hand at the good commit.
9. `git bisect reset`.
10. Run it often enough in a loop, for example 50 times, and give "bad" at the first failure. With one in ten, the risk of missing it is then about 0.5 percent (0.9 to the power of 50).
11. Small, each one can run and be tested, only one topic in each. In addition, a message that says why.
12. That the tool cannot do this: it knows only who touched a line last. And that people will then make fewer commits and write less in the messages, so that the next real mistake takes days. Useful is the question which *kinds* of mistakes come through, and which test was missing.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/19-investigation/break.sh
```

```text
Broken. The repository is /home/you/broken-search, Lena's test is .git/test.sh
```

**What Lena reports:** "The greeting on the screen says `Helo Mira`. I have written a test, and `git bisect run` says it was the commit 'Check the name'. But there is no spelling mistake in it at all! Does `bisect` lie?"

Work in `~/broken-search`. The good state has the tag `good`. Improve Lena's test, `.git/test.sh`, until `bisect` finds the true commit.

<details>
<summary>Hint</summary>

Go to the commit that was found, and run `bash greet.sh Mira`. Which **two** different sorts of "bad" are there?

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-search
cat .git/test.sh
git switch -q --detach $(git log --format=%h --grep="^Check the name")
bash greet.sh Mira
git switch -q main
```

```text
#!/usr/bin/env bash
bash greet.sh Mira | grep -q "Hello Mira"
greet.sh: line 2: [: missing `]'
```

(`git log --grep` finds the commit again that Lena has named. You can also copy the hash that `bisect` printed.) The test only asks: "is there `Hello Mira`?" For some commits in the middle, the program does not run at all, because a `]` is missing. This is another mistake, and it was already repaired. These commits say nothing about the spelling, so the test must skip them:

```bash
cat > .git/test.sh <<'EOT'
#!/usr/bin/env bash
bash greet.sh Mira 2>&1 | grep -q "missing" && exit 125
bash greet.sh Mira | grep -q "Hello Mira"
EOT
git bisect start main good
git bisect run bash .git/test.sh | tail -9
git bisect reset 2>/dev/null
```

```text
Bisecting: 4 revisions left to test after this (roughly 2 steps)
[6f0d4f4c164420fe744cf7d0356060461441f8fb] Add c
commit 1a5fbc28e8bd3ac8908df95e9a01ceccef152002
Author: Lena <lena@example.com>
Date:   Mon Mar 2 12:37:00 2026 +0000

    Tidy up the texts

 greet.sh | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
bisect found first bad commit
```

(This test lies in `.git/`, and not in `/tmp`. This works, too: Git never changes files in there when it goes to another commit.)

"Tidy up the texts." `bisect` had not lied. It had only believed a test that mixed up two questions.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does `git blame` show?
- Who is guilty of a mistake
+ For each line, the commit that changed it last
- All versions of a line
! For all versions, there is `git log -L`.

? A line has disappeared. Which command finds the commit?
- `git blame`
+ `git log -S 'TEXT'`
- `git status`
! `blame` only shows lines that still exist.

? Type the option of `git blame` that ignores changes in spaces.
= -w
! Useful after somebody has formatted the code.

? There are 1,000 commits between good and bad. How many tests does `bisect` need, roughly?
- 500
- 100
+ 10
! Each test halves the rest.

? Type the command that ends a search and brings you back.
= git bisect reset
! Otherwise you stay on an old commit.

? Which exit code must a test have for "good"?
= 0
! As everywhere in Unix, 0 means success.

? In one commit, the program cannot be built. What does the test script have to return?
- 0
- 1
+ 125
! Then Git skips it and takes a neighbour.

? Why should the test script lie outside of the repository?
- Because Git deletes it
+ Because the folder is at another state in each step
- Because it is faster
! A file that is committed does not exist in older commits, and an untracked one can be in the way.

? You see a strange line. What is the most important question?
- Who was it?
+ Why was it written like this?
- When was it?
! The answer is hopefully in the commit message.

? A commit has reformatted 5,000 lines. How does `git blame` skip it for the whole team?
- Delete the commit
+ Write its hash into `.git-blame-ignore-revs`
- Nobody may use `blame` any more
! And set `blame.ignoreRevsFile` to it.
```

## Common mistakes

- **Reading before halving.** Many people read code for hours, although they could test it in a minute.
- **A good state that was never good.** "It worked in March" is a memory. Test it.
- **Mixing up two mistakes** in one test.
- **Changing the line without asking why.** The strange line was perhaps the repair of a fault that you do not know. Look at `git blame` first, then delete.

## In production

- **Keep commits small,** so that the result is an answer. If `bisect` ends at a commit with 3,000 lines, the search only begins there. A squash of large pull requests has this price.
- **`bisect` works for more than programs:** settings, Terraform, Kubernetes files, even dependencies: "which update of the lock file made it slow?"
- **In the pipeline:** some teams start it automatically if a nightly test turns red, and send the result to the author.
- The Python course shows [bisect with pytest](/programming/python/19-debugging/), the Go course [with the Go tools](/programming/go/19-debugging/). The method is the same everywhere.

## Oral questions

1. *A line looks wrong. How do you find out why it is there?* Strong answer: `blame -w`, the commit, its message, the pull request; `log -L`; ask before deleting. ([blame and its false tracks](#blame-and-its-false-tracks))
2. *How does `git bisect` work, and when is it better than reading?* Strong answer: a good and a bad end, halving, a clear test; the logarithm; you do not have to understand the code. ([Bisect, by hand](#bisect-by-hand))
3. *What must a script for `bisect run` do?* Strong answer: exit codes 0, 1, 125; outside of the repository; tested at both ends. ([Bisect, automatically](#bisect-automatically))
4. *How do you find out when a setting was removed?* Strong answer: `log -S`, difference to `-G`, `--all`. ([When did it disappear?](#when-did-it-disappear--s-and--g))
5. *What makes a history good for investigations?* Strong answer: small commits that run, one topic, a reason in the message, format changes separately. ([In production](#in-production))

## Cheat sheet

| Question | Command |
| --- | --- |
| Who changed this line last? | `git blame -w FILE`, only some: `-L 10,20` |
| All changes of a part | `git log -L 10,20:FILE`, a function: `-L :NAME:FILE` |
| When did a text come or go? | `git log -S 'TEXT' --oneline --all` |
| Which changes touched a pattern? | `git log -G 'PATTERN'` |
| Search in an old version | `git grep 'TEXT' v1.0.0` |
| Which commit broke it? | `git bisect start BAD GOOD`, then `good` / `bad` / `skip` |
| The same automatically | `git bisect run SCRIPT` |
| End | `git bisect reset` |
| Skip format commits | `git config blame.ignoreRevsFile .git-blame-ignore-revs` |

## Primary sources

- [Pro Git: Debugging with Git](https://git-scm.com/book/en/v2/Git-Tools-Debugging-with-Git)
- [git-bisect](https://git-scm.com/docs/git-bisect), [git-blame](https://git-scm.com/docs/git-blame), [git-log](https://git-scm.com/docs/git-log) with `-L`, `-S` and `-G`

```next
Six questions, one commit, and Lena has a red face. Mira puts a cinnamon bun in front of her. "Four cents. I have made more expensive mistakes before breakfast."
Then Ben's computer says: `fatal: Unable to create '.git/index.lock': File exists.` Asha's says something different, and yours says nothing at all, for forty seconds. What do you do if Git itself is the patient?
/programming/git/20-troubleshooting/ | Troubleshooting Git
```
