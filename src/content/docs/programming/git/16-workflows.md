---
title: Team workflows
description: Trunk-based development, GitHub flow, Gitflow, release branches, feature flags and hotfixes, and how to choose for your team.
sidebar:
  label: Team workflows
  order: 16
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Time: about 75 minutes with the lab.*

```story
Saturday, 11 o'clock, the harbour. Whoever buys three things pays 50 cents too little. Mira wants it repaired **now**.
The correction is one line. But `main` also contains Lena's loyalty points, half finished. If you deliver `main`, the guests see the word `TODO` on their receipt. If you do not, you give away money until Monday.
Both people did their work well. What was missing is something that nobody had decided.
```

```guess
? Which team delivers new versions more safely, on average?
- One that delivers four times a year, after long tests
+ One that delivers several times a day, in small steps
! It sounds wrong, but the DORA studies of thousands of teams have found this again and again. A small step is easy to understand, and quick to take back.
```

## The basics first

### An agreement, not a command

Git allows everything. So a team has to answer three questions together:

1. **Where does new work begin, and how long may it stay alone?**
2. **What is in production, and where can I see it?**
3. **How does an urgent repair get there without the unfinished things?**

The answers are called a **workflow**. There are a few well-known ones, and they are less different than they look. The great question behind all of them is: how long do branches live?

```cards
run | Trunk-based | Everybody works in very small steps on `main`. Branches live for hours
letter | GitHub flow | `main` can always be delivered. Each topic gets a branch and a pull request. Branches live for days
box | Release branches | In addition: one branch for each delivered version, only for repairs
gear | Gitflow | Two permanent branches and three kinds of temporary ones. Branches live for weeks
```

### The one for most teams

**GitHub flow** has five sentences:

1. What is in `main` works.
2. For each topic, you make a branch from `main`.
3. You open a pull request. Checks and a person look at it.
4. After the merge, it is delivered.
5. If something is wrong, you go back or repair it in the same way.

What if `main` turns red? Agree on it **before** it happens. Repairing `main` comes before all other work. Nobody merges anything else in the meantime. The one who has merged takes the change back first (`git revert`), and looks for the reason afterwards. This keeps the red time short, and sentence 1 stays true.

You know every step already. If you deliver a web page or a service and there is only **one** version of it in the world, stop here. You need no more.

:::tip[First visit?]
Read this part, and [Unfinished, but already in main](#unfinished-but-already-in-main). The rest becomes interesting as soon as customers use several versions at the same time.
:::

## Why this matters

A team of eight has a careful plan: everybody develops for six weeks in their own branch, then comes "merge week". In merge week, eight versions of the truth meet. Two people have rebuilt the same module, each in their own way. On Wednesday, nobody knows any more which conflict was solved by whom. On Friday, the release is moved by two weeks.

So they decide: "The next time we test longer before merging." The branches live for nine weeks now. Merge week takes two.

They have fought the pain by doing it less often. What helps is the opposite: **if something hurts, do it more often**, in pieces so small that they do not hurt.

## Objectives

After this page you can:

- explain the four common workflows and draw them
- keep branches short, with unfinished work hidden behind a switch
- repair an old version without delivering anything else, and without losing the repair in the next version
- choose a workflow for a team, and give reasons
- recognise bad signs in the branches of a repository

## Prerequisites

- [Pull requests and reviews](/programming/git/15-pull-requests/)
- [Rewriting commits](/programming/git/12-rewriting/#copy-one-commit-cherry-pick), for `cherry-pick -x`

## Mental model

```mermaid
flowchart TB
  Q1{"How many versions<br/>are out there<br/>at the same time?"}
  Q1 -->|"One: a website,<br/>a service"| Q2{"Good tests, and<br/>do you deliver daily?"}
  Q1 -->|"Several: an app,<br/>a device, a library"| R["main and release branches"]
  Q2 -->|"yes"| T["Trunk-based"]
  Q2 -->|"not yet"| G["GitHub flow"]
```

A branch is a **debt**: with every day, the others move on, and the difference that you must pay back grows. A workflow is the rule for how much debt is allowed. Release branches are the exception: they are not for bringing back. They end one day.

## In depth

### Trunk-based development

The *trunk* is `main`. Everybody brings their work there **at least once a day**, directly or through a tiny branch with a quick review. The research group DORA recommends: three active branches at most, none older than a day, and no days on which `main` is frozen.

What you need for it:

- Tests that run in minutes and that people trust.
- Unfinished work can be in `main` without being seen: feature flags.
- Reviews on the same day, or programming in pairs.
- Automatic delivery, a quick way back, and somebody or something that watches whether all is well afterwards.

The advantage: nobody has a surprise after six weeks. What makes it hard is not Git. You must learn to cut work into pieces that do no harm.

### Unfinished, but already in main

A **feature flag** is a switch in the program. The new part is there, but nobody sees it until you turn it on:

```bash
mkdir ~/flags
cd ~/flags
cat > receipt.sh <<'EOT'
#!/usr/bin/env bash
echo "Total: 7.40"
if [ "${LOYALTY:-off}" = on ]; then
  echo "Loyalty points: 7"
fi
EOT
bash receipt.sh
echo "---"
LOYALTY=on bash receipt.sh
```

```text
Total: 7.40
---
Total: 7.40
Loyalty points: 7
```

`${LOYALTY:-off}` means: the value of `LOYALTY`, and if there is none, `off`. The unfinished part is delivered, but it sleeps. There are two words for this. **Deployed**: the code is on the servers. **Released**: the guests can use it. The switch separates the two. When it is ready, you turn it on, first for the station only, then for all. If there is trouble, you turn it off, **without a new delivery**.

:::caution[Switches go bad like milk]
Each switch doubles the number of possible combinations. Write down when it will be removed. A switch that has been on for a year is a line that nobody dares to delete.
:::

A switch hides, but it does not protect. The code behind it has been delivered. In a web page or an app, everybody can read it. So put no passwords and nothing confidential behind a switch.

### Branch by abstraction: rebuild without a long branch

"But we are replacing the whole payment system, that takes months!" That also works in small steps on `main`:

Think of the café. Today, everybody goes directly to the old till. First, you put a **counter** in front of it, with the sign "Pay here". Programmers call such a counter an *interface*: one place where everybody asks, and nobody needs to know what stands behind it. In a program, it is for example a function `pay`.

```scene
title Replace the old till while the café is open
g person 6,0.7 "Everybody" "wants to pay"
c box 40,0.7 "pay" "the counter"
o server 84,0 "Old till"
n server 84,1.5 "New till"
step 1. Put a counter in front of the old till. Everything uses the counter. | g>c "pay" blue ; c>o "" blue | hi c,o
step 2. Build the new till behind it, beside the old one. It is switched off. | g>c "pay" blue ; c>o "" blue | hi n
step 3. Switch over, first one branch of the café, then all. The guests notice nothing. | g>c "pay" blue ; c>n "" green ; c>o "" gray | hi c,n
step 4. Nobody uses the old till any more. Delete it. | g>c "pay" blue ; c>n "" green | hi n
```

After each step, `main` works. Each step is a small commit or a small pull request. The [Go course](/programming/go/10-interfaces/) shows how such an interface looks in a program.

### Release branches

You deliver an app or a device, and customers use version 1.0 while you build 1.1. Then each version gets its own branch when it is finished:

```scene
title A repair for the old version
a tower 5,0.6 "A" "the base"
b tower 35,0.6 "B" "new, unfinished"
f tower 65,0.6 "F" "the repair"
m passport 95,0.6 "main" "the next version"
r passport 95,1.9 "release/1.0" "at the customers"
c tower 65,1.9 "F'" "the copy"
step Version 1.0 was cut off at A. Since then, `main` has moved on, with unfinished things. | a>b "" blue ; a>r "" gray | hi b,r
step A mistake is found. The repair F goes to `main` **first**, like everything else. | b>f "" blue ; f>m "" blue | hi f
step Then only this one commit is copied: `cherry-pick -x`. The unfinished B stays outside. | f>c "copy" green ; c>r "" green | hi c
```

Try it. This is the situation from Saturday:

```bash
cd ~
bash ~/learn/labs/programming/git/16-workflows/setup.sh
cd ~/flow-lab
git log --oneline --graph --all
bash till.sh 100 100 100
```

```text
Created /home/you/flow-lab. Version 1.0 in production: branch release/1.0
* 827be63 (HEAD -> main) Begin with loyalty points
* 79b98a2 Explain the till
| * b533742 (release/1.0) Prepare version 1.0
|/
* 8de81d9 Add the till
Total: 250 cents
Loyalty points: TODO
```

Three times 100 should be 300, and `TODO` must not be delivered. You will solve it in the lab.

**Why main first?** If you repair only the old version, the mistake comes back with the next one. Guests forgive a mistake. They do not forgive the same one twice. The rule is called *upstream first*. There is one exception: if the old code no longer exists in `main`, you repair only the old version, and write that into the message.

A second exception is a **hole in the security** of a public project. A normal pull request would show the hole to the whole world before anybody can update. So the repair is made in private: GitHub offers a *security advisory* for this, with a private copy of the repository. Then everything is published at the same moment: the repair, the new versions for all supported series, and the warning.

| Question | Usual answer |
| --- | --- |
| When do I make the branch? | As late as possible, when the version is nearly finished |
| What may go in? | Only repairs. No new functions |
| Is it merged back? | No. Everything in it came from `main` |
| When does it end? | When nobody supports the version any more. Then announce it, close the open pull requests, set a tag on its last commit (a tag is a name that stays on one commit, see the next lesson), delete the branch. The tags stay |

### Gitflow

You will meet it in many companies. Vincent Driessen described it in 2010.

```mermaid
flowchart LR
  F["feature/*"] --> D["develop<br/>everything new"]
  D --> R["release/*<br/>getting ready"]
  R --> M["main<br/>only finished versions"]
  R --> D
  M --> H["hotfix/*<br/>urgent"]
  H --> M
  H --> D
```

Now follow one change through the picture, a new kind of voucher:

1. You begin at `develop`, the branch for everything that is new, and make `feature/vouchers`. When it is finished, you merge it back into `develop`.
2. The next version is near. From `develop`, somebody makes `release/1.5`. There, only mistakes are repaired, while new work goes on in `develop`.
3. The version is ready. `release/1.5` is merged into `main`, and the commit gets the tag `v1.5.0`, a name that never moves. So `main` has only finished versions. The repairs must not get lost, so the branch is **also** merged into `develop`.
4. At night, the till fails in production. `develop` is full of unfinished things, so you begin at `main`: `hotfix/1.5.1`. Again, the repair goes to **both**, `main` and `develop`.

| Good | Difficult |
| --- | --- |
| Clear names for everything | Two permanent branches that drift apart |
| Fits to planned versions with numbers | Each repair must be merged at **two** places, and one is easily forgotten |
| `main` shows only what was delivered | Long branches, large merges |

In 2020, the author himself put a note above his article: whoever delivers a web application continuously should take something simpler, such as GitHub flow. For software with several supported versions, it can still fit. If you find it somewhere, do not laugh. Ask first which problem it solves there.

### Branches for environments

An **environment** is a place where the program runs. Most teams have at least three: `dev` to try things out, `staging`, a copy of the real one for the last test, and `production`, where the guests are. (`staging` has nothing to do with the staging area of Git.)

Some teams have a branch for each of them and deliver by merging from one to the next. (If it only goes in one direction, from `main` to `staging` to `production`, and repairs also begin in `main`, this is called *GitLab flow*.) It looks logical, but it has a catch: each environment gets its **own build** of its own commit. So what you have tested is not exactly what you deliver.

Better: build **once**, and carry the same package from environment to environment. Which version runs where stands in a configuration, not in a branch:

```text title="Better: folders instead of branches"
environments/
  staging/version      1.4.2
  production/version   1.4.1
```

This is how [GitOps](/devops/) works: a tool compares the folder with reality all the time. More in the page about [Git for infrastructure](/programming/git/32-infrastructure/).

### One repository or many?

| | One for everything (monorepo) | One for each part |
| --- | --- | --- |
| A change across several parts | One commit, one review | Several pull requests, in the right order |
| Who may see what? | Hard to separate | Simple |
| Tests | Need a tool that only tests what is affected | Small and fast by nature |
| Shared code | Used directly | Needs versions and updates |

Both work, from the smallest to the largest companies. Take one repository for things that change **together**.

### Look at the health of a repository

Which branches are old? `git for-each-ref` lists all names below a path, here `refs/heads`, so all local branches. `--sort=committerdate` puts the one with the oldest last commit first, and `--format` says what to print:

```bash
git for-each-ref --sort=committerdate --format='%(committerdate:short) %(refname:short) %(ahead-behind:main)' refs/heads
```

```text
2026-03-02 release/1.0 1 2
2026-03-02 main 0 0
```

The two numbers behind each name are: commits that only the branch has, and commits that it is missing from `main`. In a real repository, run it for `refs/remotes/origin`. Forty branches of last year are not a collection of ideas. They are work that somebody paid for, and that nobody has.

## Worked example

**Problem:** Blue Cup now has five developers. Mira asks: how should we work? The products: the website, the tills in four branches (they are updated at night, but the airport only once a month), and a small library used by both.

1. **How many versions are out there?** Website: one. Tills: two, because of the airport. Library: several.
2. **Website:** GitHub flow. Small branches, each merge is delivered. Unfinished things behind a switch.
3. **Tills:** also `main` with pull requests. In addition a release branch for each version that still runs somewhere. Repairs go to `main` first, then `cherry-pick -x`.
4. **Library:** `main`, and a tag with a version number for each version ([next lesson](/programming/git/17-tags-and-releases/)).
5. **What we do not take:** `develop`. Nobody could say what it would be for.
6. **Write it down**, on one page, `CONTRIBUTING.md`: how branches are named, which button, who may do an urgent repair, how long a branch may live (we say: three days, then talk to each other).
7. **Check it after three months.** The best sign: nobody talks about it any more.

## Demo lab

The files are in [`labs/programming/git/16-workflows`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/16-workflows). `~/flow-lab` exists already from above. Otherwise, run `setup.sh`.

1. Make a branch `fix-discount` from `main`. Find the mistake in `till.sh` and repair it: there should be no discount any more. Commit it, and take the branch into `main`. Then delete it.
2. Copy only this repair to `release/1.0`, with a note where it comes from.
3. On `main`, hide the loyalty points behind the switch `LOYALTY=on`. Without it, only the total may appear.
4. Run `check.sh`. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

```bash
cd ~/flow-lab
git switch -q -c fix-discount
sed -i '/-ge 3/d' till.sh
bash till.sh 100 100 100
git commit -q -am "Do not subtract 50 cents from three articles on"
git switch -q main
git merge -q fix-discount
git branch -d fix-discount
git switch -q release/1.0
git cherry-pick -x main
bash till.sh 100 100 100
```

```text
Total: 300 cents
Loyalty points: TODO
Deleted branch fix-discount (was 642d099).
Auto-merging till.sh
[release/1.0 582bbeb] Do not subtract 50 cents from three articles on
 Date: Mon Mar 2 09:19:00 2026 +0000
 1 file changed, 1 deletion(-)
Total: 300 cents
```

`sed -i '/-ge 3/d'` deletes the line that contains `-ge 3`. You can also do it in the editor. The harbour is repaired, and there is no `TODO` on the receipt. Now the switch:

Go back to `main` first: `git switch -q main`. Then open `till.sh` in the editor, and put an `if` around the last line:

```bash norun
if [ "${LOYALTY:-off}" = on ]; then
  echo "Loyalty points: TODO"
fi
```

The `sed` line below does the same, written in one line, so that you can copy it:

```bash
git switch -q main
sed -i 's/^echo "Loyalty points: TODO"$/if [ "${LOYALTY:-off}" = on ]; then echo "Loyalty points: TODO"; fi/' till.sh
tail -2 till.sh
git commit -q -am "Hide the loyalty points behind a switch"
bash ~/learn/labs/programming/git/16-workflows/check.sh
```

```text
echo "Total: $sum cents"
if [ "${LOYALTY:-off}" = on ]; then echo "Loyalty points: TODO"; fi
ok     main calculates the sum correctly
ok     release/1.0 calculates the sum correctly
ok     the fix in release/1.0 says where it comes from
ok     release/1.0 has got nothing else from main
ok     main: without the switch, no loyalty points
ok     main: with LOYALTY=on, the loyalty points appear
ok     the branch fix-discount has been deleted
7 of 7 correct
```

</details>

## Exercises

**Recall**

1. Say GitHub flow in your own words, in four sentences at most.
2. What is a feature flag, and what must you not forget?
3. What does *upstream first* mean?

**Apply**

4. Show all branches of the server with their last date, the oldest first.
5. A repair is on `main` as commit `a1b2c3d`. Bring it to `release/2.3` and `release/2.4`.
6. Write a flag `NEW_MENU` into a Bash script: if it is `on`, run `new_menu`, otherwise `old_menu`.

**Troubleshoot**

7. In your team, a pull request lives for eleven days on average. Name three possible causes and a remedy for each.
8. A fault that was repaired in 1.0.1 is back in 1.1. What happened?
9. In staging, everything worked. In production, the same version is broken. The team delivers with the branches `staging` and `production`. What do you suspect?

**Design**

10. A hospital buys your software, installs it itself, and updates once a year. Which workflow?
11. Your team wants to go from Gitflow to trunk-based development. Which three things must be there first?
12. A new part needs four months. Somebody asks for a branch "so that we disturb nobody". What do you suggest?

<details>
<summary>Solutions</summary>

1. `main` always works. Each topic gets a short branch from it and a pull request. After checks and a review it is merged and delivered. Mistakes are repaired in the same way.
2. A switch in the program that hides a part that is already delivered. To remove it when the part is finished.
3. Repairs go into `main` first, and then as copies into the old versions, so that no future version has the mistake again.
4. `git for-each-ref --sort=committerdate --format='%(committerdate:short) %(refname:short)' refs/remotes/origin`
5. `git switch release/2.3`, `git cherry-pick -x a1b2c3d`, the same on `release/2.4`.
6. `if [ "${NEW_MENU:-off}" = on ]; then new_menu; else old_menu; fi`
7. Too big (cut them smaller), nobody feels responsible for the review (a fixed time each day, or CODEOWNERS), the checks are slow or unreliable (repair them, that is worth more than any rule).
8. The repair was made only on the release branch and never came to `main`.
9. Two branches mean two builds, maybe with different merges, or with other versions of the libraries. Compare the commits: `git diff staging production`. Remedy: build once, and deliver the same package everywhere.
10. `main` with pull requests, and a long-lived release branch for each delivered version, repairs with `cherry-pick -x`. Gitflow would also be possible.
11. Fast tests that people trust, feature flags, and reviews within hours. And the courage to cut work small.
12. Build it in small pieces on `main`, hidden behind a flag, or behind an interface. The branch would disturb nobody for four months, and then everybody at once.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/16-workflows/break.sh
```

```text
Broken. Your repository is /home/you/broken-flow
```

**What Mira reports:** "In May, payments failed again and again, and you repaired it, in 1.0.1. I have it in writing. Now you want to deliver 1.1, and in the test at the airport, payments fail again. Is this a joke?"

Work in `~/broken-flow`. Bring the repair to the right places, and check whether anything else has been forgotten in the same way.

<details>
<summary>Solution</summary>

What does the old version have that `main` does not?

```bash
cd ~/broken-flow
git log --oneline --graph --all
git cherry -v main release/1.0
```

```text
* 26db7e0 (release/1.1) Prepare version 1.1
* da3c09e (HEAD -> main) Wait longer
* a49bde5 Explain the shop
| * bcb926b (release/1.0) Prepare version 1.0.1
| * 456e562 Note for the night shift
| * f97fe00 Try again if the bank does not answer
| * 726a0d3 Prepare version 1.0
|/
* 0716b97 Add the settings
+ 726a0d37064e170c1d91abcbd0e76ac3d28befc2 Prepare version 1.0
+ f97fe00715cbf7bff53bf8a2bd133eba8d003b80 Try again if the bank does not answer
+ 456e5627b3d30c0a0e6bdac02670704cf1f049ab Note for the night shift
+ bcb926bd593c8b807cf161679beb693456e0adb3 Prepare version 1.0.1
```

Four commits with `+`: this content is not in `main`. Two only prepare the version, so they belong there. "Try again if the bank does not answer" is the lost repair. And the "Note for the night shift"? Look at it:

```bash
git show --format=%s release/1.0^:NOTES
```

```text
Call Ben before a restart
```

This is a question for Ben: does it still hold?

First `main`, then the new version:

```bash
fix=$(git log --format=%h --grep="Try again" release/1.0)
git cherry-pick -x $fix
git switch -q release/1.1
git cherry-pick -x main
cat shop.conf
git cherry -v main release/1.0
```

```text
Auto-merging shop.conf
[main 372528a] Try again if the bank does not answer
 Date: Mon Mar 2 09:45:00 2026 +0000
 1 file changed, 1 insertion(+), 1 deletion(-)
[release/1.1 a9aef47] Try again if the bank does not answer
 Date: Mon Mar 2 09:45:00 2026 +0000
 1 file changed, 1 insertion(+), 1 deletion(-)
timeout=10
currency=EUR
language=en
printer=yes
retries=3
+ 726a0d37064e170c1d91abcbd0e76ac3d28befc2 Prepare version 1.0
- f97fe00715cbf7bff53bf8a2bd133eba8d003b80 Try again if the bank does not answer
+ 456e5627b3d30c0a0e6bdac02670704cf1f049ab Note for the night shift
+ bcb926bd593c8b807cf161679beb693456e0adb3 Prepare version 1.0.1
```

The repair now has a `-`: it is there. `$(...)` puts the output of a command into the variable `fix`, here the hash. For the future: before each new version, run `git cherry -v main release/OLD`. Better still, let the pipeline do it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What do trunk-based development and GitHub flow have in common?
+ There is one main line, and it always works
- There is a branch `develop`
- Nobody uses branches
! They differ mostly in how long branches live.

? Where do you repair a mistake that is in version 1.0 and in `main`?
- Only in 1.0
+ In `main` first, then copy it to 1.0
- In 1.0 first, and remember `main` later
! Upstream first. Otherwise it comes back.

? What does a feature flag make possible?
- Longer branches
+ Unfinished work in `main` that nobody sees
- Fewer tests
! And turning it off without a new delivery.

? What is the biggest problem of a branch that lives for six weeks?
- It needs a lot of disk space
- Git slows down
+ The difference to the others grows every day
! A branch is a debt.

? What may go into a release branch?
+ Only repairs
- Everything that is finished
- Only documentation
! New things wait for the next version.

? A website, one version, good tests. What is the simplest suitable workflow?
- Gitflow
+ GitHub flow
- One branch for each environment
! Everything else is weight without use.

? Type the option of `git cherry-pick` that notes the origin.
= -x
! It writes "cherry picked from commit ..." into the message.

? Why is "one branch for each environment" risky?
- Git allows only three branches
+ What is delivered is not exactly what was tested
- Branches cannot be protected
! Build once, and carry the same package on.

? Which command shows what `release/1.0` has that `main` is missing, also recognising copies?
- `git diff main release/1.0`
+ `git cherry -v main release/1.0`
- `git log main`
! `+` is missing, `-` is there as a copy.

? A thing hurts every time you do it: merging. What helps?
- Doing it less often
+ Doing it more often, in smaller pieces
- Letting one person do it for all
! Pain grows with the distance.
```

## Common mistakes

- **Copying the workflow of a famous company.** They have 500 people for their tools. Begin with the simplest one, and add something only if there is a real problem.
- **`develop` out of habit.** If nobody can say what it is for, delete it.
- **Freezing `main` before a release.** All the work piles up behind it. Make a release branch instead.
- **Flags without an end date.**
- **A repair for production that skips the review.** The most dangerous changes are made on Saturdays by tired people. Make the way shorter, but keep a second pair of eyes.

## In production

- **The DORA numbers** measure whether it works: how often you deliver, how long a change takes until production, how often it fails, how fast you are back. (These are the classic four. Today, DORA adds a fifth: how many deliveries are unplanned repairs.) The SRE section uses them, too: [SRE and reliability](/sre/).
- **Release trains:** Chrome, Go and Rust deliver on fixed dates. Whoever is not ready takes the next train. Nobody has to hold it. Rust comes every six weeks.
- **Maintenance windows** at customers do not change the workflow. The version waits, not the branch.
- **Naming:** `fix/`, `feat/` or the number of the ticket at the beginning. It does not matter which, but the same for all, because tools sort by it.

## Oral questions

1. *Which workflow would you choose for ...?* Strong answer: ask first how many versions there are, how often it is delivered, how good the tests are; the simplest one that fits. ([Mental model](#mental-model))
2. *What is trunk-based development, and what does it need?* Strong answer: small steps, daily on `main`; fast tests, flags, quick reviews. ([Trunk-based development](#trunk-based-development))
3. *How do you make an urgent repair for an old version?* Strong answer: `main` first, `cherry-pick -x` to the release branch, checks, a new number; the exception. ([Release branches](#release-branches))
4. *What do you think of Gitflow?* Strong answer: fair: good for several planned versions, heavy for continuous delivery; the note of its author. ([Gitflow](#gitflow))
5. *Why not one branch for each environment?* Strong answer: different builds, drifting apart; build once, configuration instead of branches. ([Branches for environments](#branches-for-environments))

## Cheat sheet

| Situation | Choice |
| --- | --- |
| Website, service, one version | GitHub flow |
| The same, very good tests, daily | Trunk-based |
| App, device, library with old versions | `main` and release branches |
| Unfinished, but should go to `main` | Feature flag |
| A large rebuild | An interface in front, both behind it |
| Urgent repair | `main`, then `git cherry-pick -x` |
| Has something been forgotten? | `git cherry -v main release/OLD` |
| Find old branches | `git for-each-ref --sort=committerdate refs/remotes/origin` |

## Primary sources

- [DORA: Trunk-based development](https://dora.dev/capabilities/trunk-based-development/)
- [trunkbaseddevelopment.com](https://trunkbaseddevelopment.com/)
- [GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow)
- [Vincent Driessen: A successful Git branching model](https://nvie.com/posts/a-successful-git-branching-model), with the note from 2020

```next
The harbour is repaired, without a `TODO` on the receipt. Mira is happy. Then she asks: "And which version is running in the harbour now?"
"The one from Saturday." "Which one from Saturday?" You read a hash to her over the phone: "c, as in Caesar, 4, 7, f ..." There must be something better.
/programming/git/17-tags-and-releases/ | Tags and releases
```
