---
title: Git for infrastructure
description: How to keep servers and clusters in Git, folders instead of environment branches, a GitOps agent in 30 lines, rolling back, drift, and Git inside pipelines.
sidebar:
  label: Git for infrastructure
  order: 32
---

*Tested with Git 2.53.0 on Ubuntu 26.04. The agent on this page was run as shown. Statements about Argo CD, Flux and Terraform come from their documentation. Time: about 85 minutes with the lab.*

```story
Friday, 17:40. Of course.
The menu service does not start any more in the harbour branch. "I haven't changed anything", says Ben. You believe him. But somebody has. On the server there is a file from Wednesday, and nobody knows what was in it before.
"In the **program**, we can go back to every state of the last three years", says Lena slowly. "Why not on the **server**?"
Nobody answers. It is one of these questions after which you cannot go on as before.
```

```guess
? Somebody changes a setting directly on the server. In Git, there is another value. A GitOps agent is running. What happens?
- The agent takes the new value over into Git
- Nothing
+ The agent sets the server back to the value in Git
! Git is the truth. Whoever wants another value changes it there.
```

## The basics first

### Describe the state, do not type it

There are two ways to run a server:

| By hand | Described |
| --- | --- |
| "Log in, change the number from 3 to 5, restart" | A file says: `replicas=5` |
| Afterwards, only the server knows it | The file is in Git: who, when, why |
| Going back: remember | Going back: `git revert` |
| A second server: do everything again | The same file |

The file does not say **what is to be done**, but **how it should be**. This is called *declarative*. A program compares and does the rest. Everything that you have learned about Git now also applies to servers: history, review, blame, revert.

Five words from the world of servers come up again and again on this page. You need no more than this:

```cards
server | Cluster | Several computers that run programs together, as if they were one.
box | Replicas | How many copies of a program run at the same time. If one dies, the others go on.
terminal | kubectl | The command with which you send files to a Kubernetes cluster.
chart | Autoscaler | A program that changes the number of copies: more at noon, fewer at night.
tower | Terraform | Makes servers and networks at a cloud provider, as described in files. In its *state* file, it notes what it has made.
```

### GitOps: somebody watches

```scene
title The agent
y laptop 8,0.6 "You" "pull request"
g folder 40,0.6 "Git" "how it should be"
a eye 72,0.6 "Agent" "looks every minute"
c server 72,2.0 "Cluster" "how it is"
p person 30,2.0 "Somebody" "by hand, at night"
step You change the **description**, not the server. After the review, it is in `main`. | y>g "replicas=5" blue | hi y,g
step The agent fetches from Git. Nobody pushes anything into the cluster from outside. | a>g "fetch" green | hi a,g
step It compares how it should be with how it is, and corrects it. | a>c "5 instead of 3" green | hi a,c
step Somebody changes something by hand. This is called *drift*. | p>c "9" red | hi p,c
step The next minute, the agent sets it back. | a>c "5" green | hi a,c
```

This idea is **GitOps**. In the world of Kubernetes, Argo CD and Flux do it. Below, you will build such an agent yourself, with 30 lines of shell. Then you will never again see it as magic.

:::tip[First visit?]
Three sentences: *Git says how it should be. An agent makes it so. Going back is a revert.*
:::

## Why this matters

Three questions, which every company gets sooner or later. From the auditors: "Who changed the firewall on 3 March, and who agreed?" From the boss: "How long will it take if the data centre burns down?" From yourself, at night: "What was different yesterday?"

With a described state, these are three commands: `git log`, "run it against new servers", and `git diff`. Without it, the answers are a week of work, a shrug, and a long night.

## Objectives

After this page you can:

- lay out a repository for infrastructure, with several environments
- say why branches per environment lead to trouble, and what to do instead
- build and explain a GitOps agent: fetch, compare, correct
- bring a version from test to production, and take it back
- handle drift, secrets and the state of Terraform
- use Git properly inside a pipeline: what has changed, which version, writing back

## Prerequisites

- [Undoing changes](/programming/git/05-undo/), [Pull requests](/programming/git/15-pull-requests/), [Workflows](/programming/git/16-workflows/)
- [Hooks](/programming/git/27-hooks/), [Signing](/programming/git/28-signing/)
- A little shell. You need no Kubernetes for this page.

## Mental model

```mermaid
flowchart LR
  D["Git:<br/>should be"] --> K{"different?"}
  R["Reality:<br/>is"] --> K
  K -->|"no"| W["wait a minute"]
  K -->|"yes"| A["correct reality"]
  A --> W --> K
```

A thermostat. You do not tell the heating "burn for 20 minutes". You set 21 degrees. The thermostat measures, compares and heats, for ever. If somebody opens a window, it heats more. Nobody has to tell it that there is a window. (Kubernetes works like this inside, too: it is called the *control loop*.)

## In depth

### The layout

```text title="A usual structure"
config/
  apps/
    menu/            what is the same everywhere
    till/
  environments/
    test/            only what is different
      menu.env
    production/
      menu.env
  CODEOWNERS         who must agree for production
```

Two decisions that have proved themselves:

- **Program and configuration in two repositories.** A new number of copies should not start a new build of the program. And other people may agree to it. The build of the program only writes a new version number into the configuration.
- **Folders for environments.** `CODEOWNERS` can then say: for `environments/production/`, somebody from operations must agree. (How **many** must agree is set in the rules of the platform, not in this file.) The price: the same value stands in several folders and can be forgotten in one. And a mistake in a **common** part reaches all of them at once, unless each folder names its version of it.

### Why not a branch per environment?

It looks natural: `test` and `production` as branches, and "delivering" is a merge. In practice, this happens:

1. In `test`, there are always things that must **not** come along: another address, less memory. So each merge has a conflict, or worse, none.
2. An urgent correction is made directly in `production`. From then on, the two drift apart.
3. Someone wants to bring only **one** of three changes along. So they use `cherry-pick`, and nobody can say any more what is different.

With folders, this question is one command, and the answer is always in front of you:

```bash
bash ~/learn/labs/programming/git/32-infrastructure/setup.sh
cd ~/gitops-lab/config
diff environments/test/menu.env environments/production/menu.env
```

```text
Created /home/you/gitops-lab/config.git, your clone /home/you/gitops-lab/config, and the empty /home/you/gitops-lab/cluster
1,2c1,2
< version=1.4.0
< replicas=1
---
> version=1.3.0
> replicas=3
```

### An agent in 30 lines

Now the thermostat. It gets four things: from where, which environment, where to, and a place for its notes.

```bash
cat > ~/gitops-lab/sync.sh <<'EOT'
#!/usr/bin/env bash
# sync.sh REPO ENVIRONMENT TARGET STATE : makes TARGET exactly like environments/ENVIRONMENT in Git.
set -euo pipefail
repo="$1" env="$2" target="$3" state="$4"
clone="$state/clone.git"
[ -d "$repo" ] && repo="$(realpath "$repo")"

# 1. Fetch how it should be. An unreachable server is an error, not "no change".
[ -d "$clone" ] || git clone -q --bare "$repo" "$clone"
git -C "$clone" fetch -q --prune "$repo" '+refs/heads/main:refs/heads/main' ||
  { echo "ERROR: cannot fetch from $repo"; exit 1; }
want="$(git -C "$clone" rev-parse --short main)"

# 2. Take this state out, into a fresh folder.
fresh="$(mktemp -d)"
trap 'rm -rf "$fresh"' EXIT
git -C "$clone" archive main "environments/$env" | tar -x -C "$fresh"
[ -n "$(ls -A "$fresh/environments/$env")" ] || { echo "ERROR: $env is empty in Git"; exit 1; }

# 3. Compare. Nothing to do? Then do nothing.
if diff -r "$fresh/environments/$env" "$target" > "$state/diff"; then
  echo "$env: in sync with $want"
  exit 0
fi

# 4. Correct reality, also what is there too much.
sed 's/^/  /' "$state/diff"
find "${target:?}" -mindepth 1 -delete
cp -r "$fresh/environments/$env/." "$target/"
echo "$env: brought to $want"
EOT
mkdir ~/gitops-lab/state
cd ~/gitops-lab
bash sync.sh config.git production cluster/production state
bash sync.sh config.git production cluster/production state
```

```text
  Only in /tmp/tmp.3bGw9NjZ00/environments/production: menu.env
production: brought to d49444c
production: in sync with d49444c
```

The second run does nothing. This is important: the same call must be allowed as often as you like (*idempotent*). Look at the decisions in it:

- **`fetch` with a `+`, no `pull`.** The agent has no work of its own that could be merged. It wants exactly the state of the server, also after a force push. (In the break-fix scenario, you will see what happens with `pull`.)
- **`git archive`** takes out one folder of one commit, without `.git`. The clone is bare, so nobody can change files in it by mistake.
- **An error is loud.** If Git is not reachable, everything stays as it is, but somebody must be told.
- **A wrong name is an error.** If you write `prodution`, `git archive` finds nothing and fails, and thanks to `pipefail` the whole script ends. This matters: a script that went on here could delete production because of a typing mistake. The check for an empty folder is a second belt, in case nothing arrives for another reason.
- **`${target:?}`** ends the script if the variable is empty. A script that deletes must never guess where. (`-mindepth 1` keeps the folder itself.)
- **`realpath`** turns a relative path into a full one, because `git -C` works in another folder.

Here, the "cluster" is a folder. For a moment, it is empty, which would not be good enough for real servers. With Kubernetes, step 4 is `kubectl apply --prune`, with a server `ansible-playbook`, in a cloud `terraform apply`. The loop around it stays the same.

### Drift

Somebody "quickly" helps at night:

```bash
echo "replicas=9" > cluster/production/menu.env
echo "debug=on" > cluster/production/night.env
bash sync.sh config.git production cluster/production state
cat cluster/production/menu.env
ls cluster/production
```

```text
  diff -r /tmp/tmp.RLE7wXwvFx/environments/production/menu.env cluster/production/menu.env
  1,2c1
  < version=1.3.0
  < replicas=3
  ---
  > replicas=9
  Only in cluster/production: night.env
production: brought to d49444c
version=1.3.0
replicas=3
menu.env
```

`<` is Git, `>` is reality. The agent shows it, and sets it back. This is harsh, but honest: the change was in nobody's knowledge, and would have been lost on the next occasion anyway, only later and less visibly.

But at night, a quick hand can be right. So there should be an agreed way: stop the agent for this environment, help, write the change into Git, and turn the agent on again. Argo CD, for example, can be set to only **report** drift, and not to correct it by itself.

### From test to production

Version 1.4.0 has been running in test for two days. Now production:

```bash
cd ~/gitops-lab/config
git switch -q -c promote-menu-1.4.0
sed -i 's/version=.*/version=1.4.0/' environments/production/menu.env
git diff --unified=0 | tail -2
git commit -q -am "Production: menu 1.4.0

In test since Tuesday, no errors."
git switch -q main
git merge -q --no-ff -m "Merge promote-menu-1.4.0" promote-menu-1.4.0
git push -q
cd ..
bash sync.sh config.git production cluster/production state
```

```text
-version=1.3.0
+version=1.4.0
  diff -r /tmp/tmp.R10kb55rH4/environments/production/menu.env cluster/production/menu.env
  1c1
  < version=1.4.0
  ---
  > version=1.3.0
production: brought to 208ced6
```

(The merge stands for a pull request with a review.) The delivery is **one line**. Everybody can judge it: which version, since when it has been tested, who agrees.

Write an exact version. `version=latest` would say something different every day, and then the revert means nothing. For images, best with the digest: `menu@sha256:...`.

### And back again

Orders fail. Not "what do we do?", but:

```bash
cd ~/gitops-lab/config
git log --oneline -3 -- environments/production
git revert --no-edit -m 1 HEAD | head -1
git push -q
cd ..
bash sync.sh config.git production cluster/production state
```

```text
3f4380d (promote-menu-1.4.0) Production: menu 1.4.0
d49444c Describe test and production
[main 723bd79] Revert "Merge promote-menu-1.4.0"
  diff -r /tmp/tmp.DEsyS1irb4/environments/production/menu.env cluster/production/menu.env
  1c1
  < version=1.3.0
  ---
  > version=1.4.0
production: brought to 723bd79
```

The way back is the same as the way forward: tested a hundred times, with a history. No other program, no other rights, no login on the server. `-m 1`, because the last commit is a merge.

For the next attempt, make a **new** commit with the new version. Do not merge the old branch again: you know the [trap after a reverted merge](/programming/git/08-merging/#take-back-a-merge).

:::caution[What a revert does not bring back]
Data. If version 1.4.0 has changed the database, the old program does not fit it any more. So change databases in small steps that work with the old **and** the new version, and delete the old only much later.
:::

### What does not belong in it

- **Secrets in plain text.** The `Secret` of Kubernetes is plain text, too! `cGFzc3dvcmQ=` looks secret, but it is only *base64*, another way of writing. `echo cGFzc3dvcmQ= | base64 -d` prints `password`. If such a file was pushed, the password counts as leaked: change it. The two right ways are in the table below.
- **The state of Terraform** (`terraform.tfstate`). It contains passwords in plain text, and two people would overwrite each other's. It belongs into a store with a lock. But `.terraform.lock.hcl` **does** belong in: these are the exact versions with checksums.
- **What somebody else changes automatically.** If an autoscaler changes the number of copies, and Git says 3, the two will fight each other every minute. So leave out this line in Git.

Where do the secrets go?

| | Encrypted in Git | Only a reference in Git |
| --- | --- | --- |
| Tools | *SOPS*, *Sealed Secrets* | *External Secrets*, *Vault* |
| Good | Simple: one place, with a history, no further service | Passwords are exchanged at one place, and it is written down who read what |
| Not so good | Whoever gets the key can read all old versions as well | The safe must always be running |

More in [Secrets](/programming/git/21-secrets/).

A `.gitignore` for Terraform:

```text title=".gitignore"
.terraform/
*.tfstate
*.tfstate.*
*.tfplan
crash.log
```

### Push or pull?

| | Pipeline pushes | Agent pulls |
| --- | --- | --- |
| How | After the merge, the pipeline calls `kubectl` or `terraform` | An agent inside looks into Git |
| Access data for production | In the pipeline: an attractive target | Do not leave the cluster |
| Drift | Is noticed at the next run | Is noticed at once |
| Fits | Cloud resources, few targets, simple start | Clusters, many targets, networks that are closed from outside |
| "Is it done?" | The pipeline says it | You must ask the agent |

How does the agent notice a change?

| | It asks regularly, for example every three minutes | Git calls it, with a *webhook* |
| --- | --- | --- |
| Good | Never misses anything. Nobody needs a way in from outside | At once |
| Not so good | A little late | The agent must be reachable, and a call can get lost |

Most people use both: the call for the speed, the regular question for safety.

A webhook is an open door to the internet. So check first whether the message is genuine (the platform signs it with a common secret). And take it only as a hint: the agent then fetches the state itself, from the address that it already knows.

Both are "infrastructure from Git". Only the second one fulfils all four principles of GitOps: declarative, versioned, pulled automatically, continuously reconciled.

### Git inside a pipeline

These four tasks occur in nearly every pipeline. The clone needs the history for them: `fetch-depth: 0`, or `filter: blob:none` ([why](/programming/git/24-packs-and-transfer/)).

**1. What has changed?** Three points, so against the common ancestor:

```bash
cd ~/gitops-lab/config
git switch -q -c only-test
echo "log=debug" >> environments/test/menu.env
git commit -q -am "Test: more log"
git diff --name-only main...HEAD | cut -d/ -f1-2 | sort -u
```

```text
environments/test
```

So only `test` has to be checked.

**2. Which version is this?**

```bash
git switch -q main
git tag -a v1.0.0 -m "Version 1.0.0" HEAD~1
git describe --tags --always --dirty
```

```text
v1.0.0-1-g723bd79
```

`--always` gives at least the hash if there is no tag, `--dirty` warns if something in the folder was changed. Put this value into the program and into the image. Then every running thing can say what it is.

**3. Write back.** The build of the program enters the new version in the configuration. Two builds do this at the same time, and one of them is refused. So try again, with the new state:

```bash
cat > ~/gitops-lab/bump.sh <<'EOT'
#!/usr/bin/env bash
# bump.sh VERSION : writes the version for test into Git, also if others push at the same time.
set -euo pipefail
version="$1" file=environments/test/menu.env
for try in 1 2 3 4 5; do
  git fetch -q origin main
  git reset -q --hard origin/main
  sed -i "s/^version=.*/version=$version/" "$file"
  if git diff --quiet; then echo "is already $version"; exit 0; fi
  git commit -q -am "Test: menu $version [skip ci]"
  if git push -q origin HEAD:main 2> /dev/null; then echo "written at attempt $try"; exit 0; fi
  sleep "$((RANDOM % 3 + try))"
done
echo "ERROR: could not push after 5 attempts"; exit 1
EOT
git push -q origin main
cd ~/gitops-lab
git clone -q config.git robot
cd robot
git config user.name "Build robot"
git config user.email "build@bluecup.example"
bash ../bump.sh 1.5.0
bash ../bump.sh 1.5.0
git log -1 --format='%an: %s'
```

```text
written at attempt 1
is already 1.5.0
Build robot: Test: menu 1.5.0 [skip ci]
```

`[skip ci]` prevents the commit of the robot from starting the same pipeline again, for ever. GitHub and GitLab know this text. (`reset --hard` is allowed here because the clone belongs to the robot alone.) And why the strange line with `sleep`? `RANDOM` is a new number each time, and `% 3` makes 0, 1 or 2 out of it. Two robots that wait equally long would collide again and again. So each waits for a random time, and a little longer after each attempt.

Sometimes you want the opposite, and nothing starts: a push with the automatic `GITHUB_TOKEN` of a job does **not** start a new workflow on GitHub, exactly because of such endless loops. If you need the start, push with the token of a GitHub App or with a deploy key.

**4. Do not overtake each other.** Two deliveries at the same time are dangerous. The pipeline should do them one after the other: `concurrency` in GitHub Actions, `resource_group` in GitLab.

How to build whole pipelines is a topic of its own in [DevOps](/devops/). How the pipeline builds and delivers programs in other languages is in [Deploying: pipelines](/programming/deploying/17-pipelines/).

## Worked example

**Problem:** one week later, harbour, Friday, 17:40, again. The service does not start. But this time, the configuration is in Git. What do you do?

1. **What should be, what is?** One command tells you both:

   ```bash
   cd ~/gitops-lab
   printf 'version=1.3.0\nreplicas=tree\n' > cluster/production/menu.env
   git -C config show main:environments/production/menu.env | diff - cluster/production/menu.env
   ```

   ```text
   2c2
   < replicas=3
   ---
   > replicas=tree
   ```

   Somebody wrote `tree` instead of `three`, and even `three` would have been wrong.

2. **First help:** let the agent run. The service starts again.

   ```bash
   bash sync.sh config.git production cluster/production state | tail -1
   ```

   ```text
   production: brought to 35977a5
   ```

3. **Then ask why.** Not "who was it?", but: why did somebody have to go onto the server at all? Did they not know the way? Was it too slow?
4. **Close the gap:** the agent runs every minute, not only when called. Try it, it is the best moment of this page. Open a **second** terminal and start the thermostat there:

   ```bash norun
   cd ~/gitops-lab
   while true; do bash sync.sh config.git production cluster/production state; sleep 5; done
   ```

   Then change `cluster/production/menu.env` by hand in the first terminal, and watch the second one. Within five seconds, your change is gone. `Ctrl+C` stops the loop. On a real server, a [systemd timer](/linux/07-systemd/) does this. And one more thing: a check in the pull request that `replicas` is a number, as a [hook](/programming/git/27-hooks/) and in the pipeline.

It is 17:52. The weekend can begin.

## Demo lab

The files are in [`labs/programming/git/32-infrastructure`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/32-infrastructure). In `~/gitops-lab`:

1. Your `sync.sh` makes the target folder exactly like Git. It must survive changes by hand, additional files, a force push, and an unreachable server (with an error code). Try to write it yourself, before you take over the one from this page.
2. Production goes to `1.4.0`, back with a revert, and then to `1.4.0` again.
3. Run `check.sh`. Expected: `8 of 8 correct`. It tests your script in copies.

<details>
<summary>Solution</summary>

`sync.sh` is above. The rest was done, except the last step:

```bash
cd ~/gitops-lab/config
git pull -q --ff-only
sed -i 's/version=.*/version=1.4.0/' environments/production/menu.env
git commit -q -am "Production: menu 1.4.0, the orders are repaired"
git push -q
cd ..
bash sync.sh config.git production cluster/production state
bash ~/learn/labs/programming/git/32-infrastructure/check.sh
```

```text
  diff -r /tmp/tmp.0hnH09hBks/environments/production/menu.env cluster/production/menu.env
  1c1
  < version=1.4.0
  ---
  > version=1.3.0
production: brought to f53cfe7
ok     sync.sh brings production into the cluster
ok     it takes over a change
ok     it corrects a change made by hand
ok     it removes what is not in Git
ok     it survives a force push
ok     it reports an error if the server is not reachable
ok     production has version 1.4.0 at the end
ok     the history shows a revert
8 of 8 correct
```

</details>

## Exercises

**Recall**

1. What does "declarative" mean?
2. What is drift?
3. Which four principles does GitOps have?

**Apply**

4. Show what changed in production between 1 and 15 March, with author.
5. Which command shows in a pipeline which folders a pull request has changed?
6. Write the line in `CODEOWNERS` that demands the group `@bluecup/operations` for production.

**Troubleshoot**

7. The number of copies jumps between 3 and 8 every minute. Who is fighting whom?
8. After a revert, the old version runs, but reports errors in the database. Why, and how do you prevent it?
9. The pipeline starts itself again and again. What is missing?

**Design**

10. A colleague wants a branch per environment, "as in the last company". Convince them, and say when they might be right.
11. How do you treat an emergency in which somebody has to change the server by hand?
12. The data centre is gone. You have the Git repository. What else do you need to build everything anew?

<details>
<summary>Solutions</summary>

1. The file describes how it should be, not the steps to it.
2. Reality is different from the description.
3. Declarative, versioned and immutable, pulled automatically, continuously reconciled.
4. `git log -p --since='2026-03-01 00:00' --until='2026-03-15 23:59:59' --format='%h %an %ad %s' -- environments/production`. Write the time, too: a date alone means "this day, at the time that it is now", and then the morning is missing.
5. `git diff --name-only origin/main...HEAD | cut -d/ -f1-2 | sort -u`
6. `/environments/production/ @bluecup/operations`, and the rule must demand the review of the code owners.
7. The GitOps agent (3 from Git) and an autoscaler (8 from the load). Take the number out of Git.
8. The new version has changed the structure of the data. Change it in steps: first add, use both, later remove.
9. `[skip ci]` in the message of the robot, or a path filter, or a rule that ignores commits of the robot.
10. Merges bring things along that should not come along, the branches drift apart, and the difference is hard to see. With folders, it is one `diff`. They are right if the environments really are different **versions** that are maintained side by side, for example for customers.
11. Allowed, but with rules: stop the agent for this environment, tell the others, help, then bring the change into Git as a pull request, start the agent. Afterwards: why was it necessary?
12. The secrets, with the key to them. The data (backups). The images or packages, or the possibility of building them. Access to the cloud, DNS, certificates. And practice: somebody who has done it before.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/32-infrastructure/break.sh
```

```text
Broken. The agent is /home/you/broken-gitops/agent.sh, the cluster is /home/you/broken-gitops/cluster
```

**What Lena reports:** "Production should have 1.4.1 for an hour. The agent says every minute that all is well. But 1.4.0 is running!"

```bash
cd ~/broken-gitops
bash agent.sh
cat cluster/menu.env
git -C config show origin/main:environments/production/menu.env
```

```text
in sync
version=1.4.0
version=1.4.1
```

Find out why the agent is lying, and repair it so that neither the cause nor the lie can come back.

<details>
<summary>Hint</summary>

Run the most important line of `agent.sh` by hand, without `> /dev/null`.

</details>

<details>
<summary>Solution</summary>

```bash
git -C agent-clone pull --ff-only 2>&1 | grep fatal
git -C agent-clone status -sb
```

```text
fatal: Not possible to fast-forward, aborting.
## main...origin/main [ahead 1, behind 1]
```

Ben has used `--amend` and force-pushed. So the clone of the agent has diverged, and `git pull --ff-only` only goes forward. It gives up. The script threw this message away with `> /dev/null 2>&1`, ignored the error code, and printed `in sync` in any case.

```bash
cat > agent.sh <<'EOT'
#!/usr/bin/env bash
# Brings the state from Git into the cluster. Runs every minute.
set -euo pipefail
cd "$(dirname "$0")"
[ -d agent-clone ] || git clone -q config.git agent-clone
git -C agent-clone fetch -q origin main
git -C agent-clone reset -q --hard origin/main
want=agent-clone/environments/production
[ -n "$(ls -A "$want")" ] || { echo "ERROR: nothing in $want"; exit 1; }
if ! diff -r "$want" cluster > /dev/null; then
  find cluster -mindepth 1 -delete
  cp -r "$want/." cluster/
fi
diff -r "$want" cluster
echo "in sync with $(git -C agent-clone rev-parse --short HEAD)"
EOT
bash agent.sh
cat cluster/menu.env
```

```text
in sync with 8aec5c2
version=1.4.1
```

Five repairs: `fetch` and `reset --hard` instead of `pull`. `set -e` instead of silence. "In sync" is now the result of a **comparison**: if the second `diff` finds a difference, it ends with an error, and the last line is never reached. The message names the **hash**, so everybody can check it. And before it deletes anything, the script looks whether there is something to put there: without the line with `ls -A`, a renamed folder in Git would empty the cluster. In addition, `main` of a configuration repository should be protected against force pushes: the history of production must never be rewritten.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What stands in a declarative description?
- The commands in the right order
+ The state that is wanted
- The log of the last changes
! A program finds the steps itself.

? What does a GitOps agent do if somebody changes the server by hand?
- It writes the change into Git
+ It sets the server back to the state in Git, or reports it
- It switches itself off
! Git is the truth.

? How should different environments be described in Git?
+ As folders on one branch
- As branches that are never merged
- As tags
! So the difference is always visible with `diff`.

? How do you take back a delivery with GitOps?
- With a login on the server
- With `git reset --hard` and a force push
+ With `git revert`
! The way back is the same as the way forward.

? Why should an agent not use `git pull`?
- It is too slow
+ After a force push, it diverges and stops
- It needs a password
! `fetch` and then exactly the state of the server.

? What does not belong into Git?
- `.terraform.lock.hcl`
+ `terraform.tfstate`
- `main.tf`
! It contains secrets and needs a lock.

? Type the notation of `git diff` that shows only the changes of the branch since the common ancestor with `main`.
= main...HEAD
~ git diff main...HEAD
! Three points. With two, there are also the changes of the others, reversed.

? What does "idempotent" mean?
- It runs only once
+ It may run as often as you like, with the same result
- It can be taken back
! The second run does nothing.

? Why is `version=latest` bad in the configuration?
- It is too long
+ It means something different every day, and a revert has no effect
- Git cannot store it
! Exact versions, best with a digest.

? The robot's commit starts the pipeline that makes the robot commit. What helps?
~ skip ci
! `[skip ci]` in the message, or a path filter.
```

## Common mistakes

- **Swallowing errors** in an agent or a script. "In sync" must be the result of a comparison.
- **Program and configuration in one pipeline,** so that every small change of a number builds everything anew.
- **Correcting by hand "only this once".** The agent takes it back, or worse, there is no agent.
- **Secrets in the configuration repository,** "because it is private".

## In production

- **Preview:** the pipeline writes into the pull request what **would** change: `terraform plan`, `argocd app diff`, `kubectl diff`. So people review the effect and not only the text. With Terraform: `terraform plan -out=FILE`, and later `terraform apply FILE`. Then exactly the plan is carried out that somebody has read, without another question. But this file contains passwords in plain text, like the state: never commit it, and let only the pipeline read it. If the state has changed since then, Terraform refuses, and you plan anew.
- **A plan is not harmless.** `terraform plan` already runs code that the pull request chooses (providers, modules, external data sources). So a stranger's pull request can steal the credentials of the pipeline, although nothing is changed. For forks, run only checks without secrets. Plan after a person has read the code, with short-lived credentials that may only **read**. And apply only after the merge, with others.
- **Many clusters:** *App of apps* or *ApplicationSet* (Argo CD) and *Kustomization* (Flux) describe which clusters get which folders. Never change all of them at once: let each group point to its own tag of the common part, move the groups one after the other, wait in between, and stop as soon as one of them is ill.
- **Signed commits:** Argo CD and Flux can demand that only commits with a known signature are delivered. This closes the circle to [Signing](/programming/git/28-signing/).
- **Bots for updates:** Renovate and Dependabot make pull requests for new images and modules. With good tests, small ones may be merged automatically.

## Oral questions

1. *What is GitOps, and what is the difference from "we have our scripts in Git"?* Strong answer: four principles, agent, drift; the thermostat. ([GitOps: somebody watches](#gitops-somebody-watches))
2. *Folders or branches for environments?* Strong answer: folders, with the three problems of branches; the exception. ([Why not a branch per environment?](#why-not-a-branch-per-environment))
3. *How does a rollback work with you, and where are its limits?* Strong answer: revert, same way; exact versions; data. ([And back again](#and-back-again))
4. *How do you handle secrets and the Terraform state?* Strong answer: encrypted or reference; state in a store with a lock; lock file in Git. ([What does not belong in it](#what-does-not-belong-in-it))
5. *Two pipelines write into the same repository at the same time. What happens?* Strong answer: one push is refused; fetch, repeat, limited number; concurrency groups; skip ci. ([Git inside a pipeline](#git-inside-a-pipeline))

## Cheat sheet

| Task | Command |
| --- | --- |
| Test against production | `diff -r environments/test environments/production` |
| History of production | `git log -p -- environments/production` |
| Take a folder of a version out | `git archive v1.0.0 FOLDER \| tar -x -C TARGET` |
| Exactly like the server | `git fetch origin main`, `git reset --hard origin/main` |
| Changed in this pull request | `git diff --name-only origin/main...HEAD` |
| Version for the build | `git describe --tags --always --dirty` |
| Take back a delivery | `git revert HASH`, for a merge `git revert -m 1 HASH` |
| Prevent a loop | `[skip ci]` in the message |

## Primary sources

- [OpenGitOps principles](https://opengitops.dev/)
- [Argo CD: Best practices](https://argo-cd.readthedocs.io/en/stable/user-guide/best_practices/), [Flux: Repository structure](https://fluxcd.io/flux/guides/repository-structure/)
- [Terraform: State](https://developer.hashicorp.com/terraform/language/state)
- [GitHub: Skipping workflow runs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs)

```next
You describe servers in Git, bring a version to production, and take it back with a revert.
On Saturday, the Blue Cup is closed for guests. Tom has come. Older, with a hat in both hands. On the table there are buns, and beside them a sign: "Contains nuts." Mira gives him his old laptop back. He opens it, looks at the log, and laughs quietly: his last commit is no longer the last one. After it, there are 214 others, from Lena, Ben, Asha, Priya, and you. "You kept everything", he says. "Git did", says Lena. Now it is your turn. Somebody will soon sit opposite you and ask: "So, how well do you know Git?"
/programming/git/95-interview-questions/ | Interview questions
```
