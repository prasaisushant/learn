---
title: Running a Git server
description: What a Git server really is, access over SSH, rights and safety, backups that can be restored, and moving to a new server without a break.
sidebar:
  label: Running a server
  order: 31
---

*Tested with Git 2.53.0 on Ubuntu 26.04. Commands with `sudo` were not run here and are marked. Time: about 75 minutes with the lab.*

```story
The light flickers once more, and stays on. The box hums.
"What is on it?", asks Mira on the phone.
"Everything that this company has written in nine years. Tom has set it up, before he came to you."
"And the backup?"
You look at the label. Below "Do not switch off", in small letters: *Backup: see USB stick.* The stick is in the box. In the same box.
"I will call you back in an hour", you say, and take off your jacket.
```

```guess
? What do you need at least for a Git server?
- A program such as GitLab
- A database and a web server
+ A computer with Git and SSH, and a folder
! All of the rest (web page, pull requests, rights per branch) is comfort on top. The core is a folder.
```

## The basics first

### A server is a folder

You have had a "server" since lesson 13: a bare repository, a folder without working files. That it was on the same computer makes no difference to Git. If you put it on another one and log in with SSH, it is a real server:

```scene
title What happens at git push over SSH
l laptop 8,0.6 "You" "git push"
s shield 38,0.6 "sshd" "checks the key"
r gear 68,0.6 "git-receive-pack" "one program per push"
f folder 95,0.6 "menu.git" "a bare repository"
step Your Git calls SSH. SSH checks: is this key allowed? | l>s "key" blue | hi l,s
step Then SSH starts **one** program on the server: `git-receive-pack menu.git`. For a fetch, it would be `git-upload-pack`. | s>r "" green | hi r
step The two programs talk through the SSH line. The one on the server writes into the folder, runs the hooks, and ends. | r>f "objects, signs" orange | hi r,f
step Afterwards, no program is running. There is no "Git service" that could crash. | l>s "" gray | hi f
```

### In three commands

On the server, once per repository (`git` is a user for this purpose):

```bash norun
ssh git@server.example.com
git init --bare /srv/git/menu.git
```

On your computer:

```bash norun
git remote add origin git@server.example.com:/srv/git/menu.git
git push -u origin main
```

Look at the `/` after the colon. Without it, the path begins in the home folder of the user `git`. The login works, and then you read `does not appear to be a git repository`.

That is all. For three people and ten repositories, this is sufficient, and it runs for years.

:::tip[First visit?]
Take one sentence with you, even if you will never run a server: *a backup that nobody has restored is only a hope.* The section [Backups](#backups-that-can-be-restored) also applies to repositories on GitHub.
:::

## Why this matters

Why should you know this, when there is GitHub? Because you will meet it: in companies whose code must not leave the house, in networks without internet, on machines, in old departments. And because you will be asked: "What if GitHub is down, or our account is blocked?"

Git makes the answer comfortable: every full clone contains the whole history. But a clone is **not** a backup. It lacks pull requests, issues, settings, sometimes branches. And if somebody deletes a branch and the mirror runs every night, it is also gone in the mirror the next morning.

## Objectives

After this page you can:

- set up a server with SSH, and explain what runs on it
- give rights: read, write, nothing, and no login shell
- choose between bare SSH, a small tool, and a large platform
- make backups with bundles and mirrors, and restore them
- move repositories to a new server, with a plan for the way back
- repair the two most common faults on a server

## Prerequisites

- [Remote repositories](/programming/git/13-remotes/), [Authentication](/programming/git/14-authentication/)
- [Packs](/programming/git/24-packs-and-transfer/), [Hooks](/programming/git/27-hooks/)
- For the server: [SSH in Linux](/linux/12-ssh/), [Permissions](/linux/03-permissions/)

## Mental model

Between a folder and a large platform, there are two steps:

- **Gitolite** is a small addition to SSH. In a text file stands who may do what in which repository.
- **Forgejo** and **Gitea** are small websites like GitHub, which run on your own computer.

| Layer | Question | Bare SSH | Gitolite | Forgejo, Gitea | GitLab, GitHub Enterprise |
| --- | --- | --- | --- | --- | --- |
| Store | Where are the objects? | Folder | Folder | Folder | Folder, spread over machines |
| Access | Who are you? | SSH keys | SSH keys | Accounts | Accounts, company login |
| Rights | What may you do? | All or nothing | Per repository and branch | Per repository, branch rules | Very fine |
| Work | Pull requests, tickets, builds | None | None | Yes, small | Yes, large |
| Care | What does it need from you? | Nearly nothing | A text file | One program, a small database | A team, or money |

Each layer rests on the one before. If something breaks, begin at the bottom: is the folder all right?

## In depth

### A user only for Git

Nobody should log in as themselves, and nobody should get a normal shell:

```bash norun
sudo adduser --system --group --shell /usr/bin/git-shell --home /srv/git git
sudo mkdir -m 700 /srv/git/.ssh
sudo nano /srv/git/.ssh/authorized_keys
sudo chown -R git:git /srv/git
```

*(Not run here, because it changes the system.)*

| Part | Meaning |
| --- | --- |
| `adduser --system` | A user for a service, not for a person. It has no password |
| `--group` | It gets a group of its own, also called `git` |
| `--shell /usr/bin/git-shell` | After the login, only the Git programs can be started. Whoever tries a normal login is sent away |
| `--home /srv/git` | Its home folder, and the place of the repositories |
| `mkdir -m 700` | A folder that only its owner can open. SSH refuses the keys if others may **write** there |
| `chown -R git:git` | `sudo` has made `root` the owner of the new things. This gives them to user and group `git` |

So the three commands from the beginning no longer work like that. From now on, an administrator makes a new repository: `sudo -u git git init --bare /srv/git/NAME.git`. In `authorized_keys`, there is one line per person, with a restriction in front:

```text title="/srv/git/.ssh/authorized_keys"
restrict ssh-ed25519 AAAA... lena
restrict ssh-ed25519 AAAA... ben
```

`restrict` turns off everything that is not needed: forwarding of ports and agents, a terminal. With `command="..."`, a line can even be bound to one program. You did this in [Authentication](/programming/git/14-authentication/), where `serve.sh` decided who may read and who may write. (The user `git` then needs a normal shell, because `git-shell` refuses everything that is not Git. `restrict` and `command` together keep the door just as closed.) Gitolite works in exactly this way, only much better tested.

### Several people, one folder

If people log in with **their own** users, the files soon belong to different people, and then: `insufficient permission for adding an object`. Git has a setting for this:

```bash
git init -q --bare --shared=group ~/shared.git
git -C ~/shared.git config --get-regexp 'shared|deny'
ls -ld ~/shared.git/objects | cut -c1-10
```

```text
core.sharedrepository 1
receive.denynonfastforwards true
drwxrwsr-x
```

`--shared=group` makes everything writable for the group. (In the settings, this is written as `1`.) The `s` in the rights lets new files belong to the group of the folder ([Permissions](/linux/03-permissions/) explains it). It also forbids force pushes, `denyNonFastforwards`. But one user `git` for everybody is simpler, and safer.

And a repository that already exists? The setting alone does not change old files:

```bash norun
sudo chgrp -R dev menu.git
sudo chmod -R g+rwX menu.git
sudo find menu.git -type d -exec chmod g+s {} +
git -C menu.git config core.sharedRepository group
```

First the group, then its rights (`X`: only folders and programs become executable), then the `s` for all folders, and last the setting for all files to come.

### Settings for a server

```bash
git -C ~/shared.git config receive.fsckObjects true
git -C ~/shared.git config receive.denyDeletes true
git -C ~/shared.git config core.logAllRefUpdates true
git -C ~/shared.git config uploadpack.allowFilter true
git -C ~/shared.git config --list --local
```

```text
core.repositoryformatversion=0
core.filemode=true
core.bare=true
core.sharedrepository=1
core.logallrefupdates=true
receive.denynonfastforwards=true
receive.fsckobjects=true
receive.denydeletes=true
uploadpack.allowfilter=true
```

| Setting | Why |
| --- | --- |
| `receive.fsckObjects` | Checks each object on arrival. So damaged ones do not get in, and no malicious ones, for example a file with the name `.git/config`. A push takes a little longer, and very old repositories may be refused because of small faults |
| `receive.maxInputSize` | The largest size of **one push**, not of one file. Too large? Send it in parts: `git push origin OLDER-HASH:refs/heads/main`, then the rest |
| `receive.denyNonFastForwards`, `receive.denyDeletes` | Nobody can throw something away |
| `core.logAllRefUpdates` | A diary (reflog) on the server, too. By default, a bare repository has **none** |
| `uploadpack.allowFilter` | Allows partial clones |
| `gc.reflogExpire` | How long the diary is kept |

For all repositories on this server: with `git config --global` as the user `git`, or in `/etc/gitconfig`.

If all people log in as `git`, who has pushed? The name in the commit does not say it, anybody can type it. But the server knows the key. So bind a name to each key, and write it down in a `post-receive` hook:

```text title="/srv/git/.ssh/authorized_keys"
restrict,environment="GIT_PERSON=lena" ssh-ed25519 AAAA... lena
```

SSH only accepts this if `/etc/ssh/sshd_config` contains `PermitUserEnvironment GIT_PERSON`. The hook then finds `$GIT_PERSON` and can add a line with date, person, sign, old and new hash to a log. Gitolite does the same.

A server also needs care: `git maintenance` or a weekly `git gc`, and `git fsck` once a month. Watch the free space on the disk. A full disk in the middle of a push does not destroy anything, but nobody can work.

### Other ways than SSH

| Way | Good for | Remark |
| --- | --- | --- |
| `git@host:path` (SSH) | Writing and reading, few people | The simplest safe one |
| `https://` | Many people, company networks with a proxy | Needs a web server with `git http-backend`, or a platform. The login is the job of the web server: without a user that it has checked, `http-backend` refuses each push. Never "repair" this with `http.receivepack true`, because then everybody may write |
| `git://` (`git daemon`) | Only reading, in a trusted network | No encryption, no login. Rather not. It only offers repositories that contain an empty file `git-daemon-export-ok` |
| A folder in the network (NFS, SMB) | Nothing | Several computers write into the same files: slow and dangerous |

### Backups that can be restored

There are two good tools. A **bundle** is a whole repository in one file:

```bash
bash ~/learn/labs/programming/git/31-server/setup.sh
cd ~/server-lab
mkdir -p backup
git -C old/menu.git bundle create ~/server-lab/backup/menu.bundle --all
git -C old/menu.git bundle verify ~/server-lab/backup/menu.bundle
```

```text
Created /home/you/server-lab/old with three repositories, and your clone /home/you/server-lab/menu
Enumerating objects: 11, done.
Counting objects: 100% (11/11), done.
Delta compression using up to 4 threads
Compressing objects: 100% (5/5), done.
Writing objects: 100% (11/11), 933 bytes | 933.00 KiB/s, done.
Total 11 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
The bundle contains these 4 refs:
ed961f602dfdbfc30cfea7820dc4de1067d75758 refs/heads/main
1f26fffc102ef51fad15b9499f3ae6b660966b55 refs/heads/next
4712febb2caae0b09bc78ec5af1966aa94aa4677 refs/tags/v1.0.0
ed961f602dfdbfc30cfea7820dc4de1067d75758 HEAD
The bundle records a complete history.
The bundle uses this hash algorithm: sha1
/home/you/server-lab/backup/menu.bundle is okay
```

`--all` takes every sign along. `verify` checks whether the file is complete. And because a bundle behaves like a remote, you can clone from it:

```bash
git clone -q --mirror backup/menu.bundle restored.git
git -C restored.git for-each-ref --format='%(refname)'
git -C restored.git fsck && echo "restored and good"
rm -rf restored.git
```

```text
refs/heads/main
refs/heads/next
refs/tags/v1.0.0
Checking ref database: 100% (1/1), done.
Checking object directories: 100% (256/256), done.
Checking objects: 100% (11/11), done.
restored and good
```

The second tool is a **mirror**: `git clone --mirror`, and then regularly `git remote update`. (Not `git clone --bare`: this copies once, and a later fetch does not move its branches. `--mirror` writes the rule `+refs/*:refs/*` into the settings, so everything follows.) Compare:

| | Bundle | Mirror |
| --- | --- | --- |
| Form | One file, easy to store, to encrypt, to send | A folder |
| Each run | Complete, or with `--since` only the new | Only the difference |
| Somebody deletes a branch | Is still in yesterday's file | **Is deleted, too**, with `--prune` |
| Good for | A real backup with several states | A second server that can take over quickly |

Simply copying the folder (`cp -r`, `rsync`) can go wrong if somebody is pushing at the same moment: signs that point to objects that have not been copied yet. A snapshot of the file system is all right.

What a Git backup does **not** contain:

- hooks, `config`, and descriptions of the repository (only a copy of the folder has them)
- LFS files, wikis (these are own repositories), releases with their files
- pull requests, issues, comments, rights: only over the interface of the platform, or with special tools
- with an own GitLab: the file `gitlab-secrets.json` and the settings. Its backup command leaves them out on purpose. Without them, stored variables of the pipelines cannot be read any more. Keep them separately

The rule for the storage place is **3-2-1**: three copies, on two kinds of storage, one of them in another building. The USB stick in the same box is none of these.

### A script that notices when it fails

```bash
cat > backup.sh <<'EOT'
#!/usr/bin/env bash
# backup.sh SOURCE TARGET : one checked bundle per repository, keeps the last 14.
set -euo pipefail
shopt -s nullglob
source="$1" target="$(realpath "$2")"
count=0
for repo in "$source"/*.git; do
  name="$(basename "$repo" .git)"
  file="$target/$name-$(date +%Y%m%d-%H%M%S).bundle"
  git -C "$repo" bundle create -q "$file.part" --all
  git -C "$repo" bundle verify -q "$file.part"
  mv "$file.part" "$file"
  ls -t "$target/$name"-????????-??????.bundle | tail -n +15 | xargs -r rm --
  count=$((count + 1))
done
[ "$count" -gt 0 ] || { echo "No repository found in $source"; exit 1; }
echo "$count repositories saved"
EOT
bash backup.sh old backup
ls backup
bash backup.sh empty backup; echo "exit code: $?"
```

```text title="Example run"
/home/you/server-lab/backup/menu-20261224-110433.bundle.part is okay
/home/you/server-lab/backup/till-20261224-110433.bundle.part is okay
/home/you/server-lab/backup/website-20261224-110433.bundle.part is okay
3 repositories saved
menu-20261224-110433.bundle  till-20261224-110433.bundle
menu.bundle		     website-20261224-110433.bundle
No repository found in empty
exit code: 1
```

From top to bottom:

- `nullglob` lets the loop run zero times if `*.git` finds nothing. And no repository found is an **error** at the end, not "0 saved, everything fine".
- `realpath` makes a full path out of a relative one, `basename` cuts off the folder and the ending `.git`.
- First it writes `.part`. Only a **checked** file gets its real name.
- It deletes old ones only after a new one is there.

The line that deletes backups, step by step:

```boxes
title ls -t ... | tail -n +15 | xargs -r rm --
row ls -t
seg newest | 1 | green
seg ... | 2 to 13 | green
seg 14 | the last one to keep | green
seg 15 | old | red
seg 16 | older | red
row tail -n +15
seg 15 | from line 15 on | red
seg 16 | | red
row xargs -r rm --
seg deleted | -r: no name, do nothing | gray
```

Each `?` stands for exactly one character. Why not simply `*`? Because `menu-*.bundle` would also find `menu-old-20261224-110433.bundle`, and then the backup of `menu` would delete the backups of `menu-old`.

How to run it every night, with a message if it fails, is in [systemd timers](/linux/07-systemd/) and in [Bash: running unattended](/programming/bash/25-unattended/). A larger version of this script is built in [Bash: a backup project](/programming/bash/26-project-backup/).

### Move to a new server

It is the same with GitHub, GitLab or an own server. Everything is in the objects and the signs:

```bash
mkdir new
for name in menu till website; do
  git clone -q --mirror old/$name.git tmp.git
  git init -q --bare new/$name.git
  git -C tmp.git push -q --mirror ~/server-lab/new/$name.git
  rm -rf tmp.git
done
diff <(git -C old/menu.git for-each-ref) <(git -C new/menu.git for-each-ref) && echo "the same"
```

```text
the same
```

`push --mirror` makes the target exactly like the source, also by deleting. So use it only with an **empty** target. (From GitHub, a mirror brings `refs/pull/...` along. The new server may refuse them. Then push only `refs/heads/*` and `refs/tags/*`.)

:::danger[With LFS, this is only half of it]
A mirror contains only the pointers. The films stay behind, and are lost when the old server is switched off. Nobody notices it on the day of the move. For each repository with LFS:

```bash norun
git clone --mirror OLD tmp.git
cd tmp.git
git lfs fetch --all
git lfs push --all NEW
git push --mirror NEW
```

Then test it with a **fresh** clone from the new server, on another computer: the old one still has the films in its own store.
:::

The technical part takes minutes. A good move has a plan around it:

1. **Before:** list of the repositories, of all people, and of all **machines**: builds, deploy keys, webhooks, submodules, LFS. And think of the **SSH host key**: if the new server has another one, every computer reports `REMOTE HOST IDENTIFICATION HAS CHANGED`. Take the old host keys along, or announce the new fingerprint before. Then each person removes only this one line, `ssh-keygen -R HOST`, and never the whole `known_hosts`.
2. **Rehearse** with one repository.
3. **On the day:** lock the old one for writing. Otherwise, somebody will push there, and this commit is lost.
4. **Copy and compare:** the same signs with the same hashes. More proof is not needed, because the hash vouches for the content.
5. **Change the addresses.** The old one stays readable for some weeks.
6. **The way back** is known, until the first person has pushed to the new one.

For the time in between, one push can go to both: `git remote set-url --add --push origin OLD`, and the same with `NEW`. Name both, because the first line replaces the normal address. But these are two pushes, one after the other. If the second one fails, the servers are different. So this is a help for a few days, not a backup.

Locking an own server takes one hook:

```bash
for name in menu till website; do
  printf '#!/bin/sh\necho "This server has moved to new/. Nothing can be pushed here."\nexit 1\n' > old/$name.git/hooks/pre-receive
  chmod +x old/$name.git/hooks/pre-receive
done
```

And for the people, there is a setting that rewrites addresses. So nobody has to touch each clone by hand:

```bash
cd ~/server-lab/menu
git remote -v
git config --global url."$HOME/server-lab/new/".insteadOf "$HOME/server-lab/old/"
git remote -v
echo "Water 2.00" >> menu.txt
git commit -q -am "Sell water"
git push
```

```text
origin	/home/you/server-lab/old/menu.git (fetch)
origin	/home/you/server-lab/old/menu.git (push)
origin	/home/you/server-lab/new/menu.git (fetch)
origin	/home/you/server-lab/new/menu.git (push)
Enumerating objects: 5, done.
Counting objects: 100% (5/5), done.
Writing objects: 100% (3/3), 259 bytes | 259.00 KiB/s, done.
Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
To /home/you/server-lab/new/menu.git
   ed961f6..2658588  main -> main
```

`insteadOf` is a good bridge for old scripts and submodules. In the long run, use `git remote set-url origin ADDRESS`, so that the configuration shows the truth. (If several `insteadOf` rules fit, the longest one wins.) GitHub redirects the old address by itself after a renaming. But this ends as soon as somebody makes a **new** repository with the old name, and then your old builds talk to a strange project. So do not rely on it, and never give the old name away.

## Worked example

**Problem:** the box under the desk. One hour.

1. **Do not switch it off, change nothing.** And one question first: **can I log in?**

   | | Yes | No, nobody knows the password |
   | --- | --- | --- |
   | What you do | Copy the whole folder to your laptop, with `hooks` and `config`: `rsync -a SERVER:FOLDER .` (it copies folders, also over SSH, and `-a` keeps rights and times) | Priya has a key and can fetch: `git clone --mirror` for each repository |
   | What you have | Everything. Perhaps not quite clean, but better than nothing | The whole history. Only `hooks` and `config` are missing, write them on your list. Somebody takes the disk out of the box later, in peace |

   In our case, it is the right column.
2. **Then clean:** a bundle for each repository, checked. Now there are two copies on two devices.
3. **Is the content good?** `git fsck` in each clone. With nine-year-old disks, this is no formality.
4. **Off the premises:** a copy into another building or an object store, encrypted. Now 3-2-1 is fulfilled.
5. **Now breathe.** 40 minutes. Everything from here on has time: who uses it, which rights, where should it go, with an appointment.

The order is the point: first safe, then clean, then better.

## Demo lab

The files are in [`labs/programming/git/31-server`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/31-server). If you have followed the page, only two steps are missing. In `~/server-lab`:

1. `backup/` contains a good bundle for each of the three repositories.
2. `new/` contains all three as bare repositories, with all branches and tags. The old ones refuse every push.
3. Your clone `menu` has the new address **itself** (without `insteadOf`), and has pushed a commit there.
4. Run `check.sh`. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

```bash
git config --global --unset url."$HOME/server-lab/new/".insteadOf
cd ~/server-lab/menu
git remote set-url origin ~/server-lab/new/menu.git
git fetch
git status -sb
bash ~/learn/labs/programming/git/31-server/check.sh
```

```text
## main...origin/main
ok     each repository has a good bundle in backup
ok     the bundles contain all branches and tags
ok     new has three bare repositories
ok     with all branches and tags
ok     your clone uses the new server
ok     your new commit is on the new server
ok     nobody can push to the old one any more
7 of 7 correct
```

</details>

## Exercises

**Recall**

1. Which programs run on the server during a push and during a fetch over SSH?
2. What does `git-shell` do?
3. What is missing in a mirror of a GitHub repository?

**Apply**

4. Make a bundle that contains only the commits since the tag `v1.0.0` on `main`.
5. Update an existing mirror, without taking over deletions.
6. Forbid on your server that anybody deletes branches, for all repositories.

**Troubleshoot**

7. `insufficient permission for adding an object to repository database`. What is the cause, and what is the repair?
8. After the move, a build still uses the old state, without an error. Why, and how would you have noticed it earlier?
9. `fatal: detected dubious ownership` appears on the server since you changed the owner of the folder. Why?

**Design**

10. 8 people, 20 repositories, the code must stay in the house, pull requests are wanted. What do you choose?
11. Describe a restore test that runs by itself.
12. GitHub is down for four hours, and you have to deliver an urgent correction. What must have been prepared?

<details>
<summary>Solutions</summary>

1. Push: `git-receive-pack`. Fetch: `git-upload-pack`. Started by `sshd`, one per connection.
2. As a login shell, it allows only Git commands.
3. Pull requests as discussions, issues, settings, rights, releases with files, LFS contents, wiki.
4. `git bundle create new.bundle v1.0.0..main`. Whoever receives it must already have `v1.0.0`.
5. `git fetch` without `--prune`. (`git remote update` deletes only if pruning is turned on.) Even better: several states with bundles.
6. As the user `git`: `git config --global receive.denyDeletes true`.
7. Files of other users in `objects`, often because somebody worked there with `sudo`. Set the owner right again (`chown -R git:git`), and never use `root` there.
8. It reads from the old server, which still answers. Look at the log of the old one: who is still fetching? Only when it is quiet for some days, switch it off.
9. Git runs as another user than the owner. Use the same user, or enter this one folder in `safe.directory`.
10. Forgejo or Gitea: one program, little care, pull requests and rights. GitLab if builds and more are to come along. In any case: plan the backup and updates.
11. Each week: take the newest bundle, clone it into an empty folder, `git fsck`, compare the hash of `main` with the server, and send a message if something is not right **or** if the test did not run at all.
12. A second remote or a current mirror, a build and a delivery that also work without GitHub, access data for it, and somebody who has practised it.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/31-server/break.sh
```

```text
Broken. Ben's clone is /home/you/broken-server/ben, the server is /home/you/broken-server/menu.git
```

**What Ben reports:** "I can fetch, but not push. Since the server crashed three days ago."

```bash
cd ~/broken-server/ben
git push 2>&1 | tail -4
```

```text
error: remote unpack failed: unable to create temporary object directory
To /home/you/broken-server/menu.git
 ! [remote rejected] main -> main (unpacker error)
error: failed to push some refs to '/home/you/broken-server/menu.git'
```

Repair the server. There are two faults, one behind the other. Before you delete anything: how do you make sure that it is not needed any more?

<details>
<summary>Solution</summary>

`unable to create temporary object directory`: the server cannot write. Two usual causes: the disk is full, or the rights are wrong.

```bash
cd ~/broken-server/menu.git
df -h --output=pcent,avail .
ls -ld objects | cut -c1-10
chmod -R u+w objects
cd ../ben
git push 2>&1 | tail -6
```

```text title="Example run"
Use% Avail
 18%   57G
dr-xr-xr-x
To /home/you/broken-server/menu.git
 ! [remote rejected] main -> main (reference already exists)
error: failed to push some refs to '/home/you/broken-server/menu.git'
```

The disk has enough room, but in `dr-xr-xr-x`, there is no `w`: nobody may write. (`--output=pcent,avail` shows only two columns of `df`: how much is used, and how much is free.) So the first one is repaired, and now another message appears: `reference already exists`. This sounds like a branch, but it means a file: Git makes `main.lock` while it changes the sign `main`, and deletes it afterwards. If it stays, a program has crashed, **or is still running**. So check first whether anybody still needs it. This command should print nothing:

```bash norun
pgrep -a git
```

```bash
cd ../menu.git
find . -name '*.lock' -mtime +1
rm refs/heads/main.lock
git fsck
cd ../ben
git push 2>&1 | tail -1
```

```text title="Example run"
./refs/heads/main.lock
Checking ref database: 100% (1/1), done.
Checking object directories: 100% (256/256), done.
dangling commit 7c072296c31de8ff23070a38aabfad23ecdd6d3d
   ab3e846..7c07229  main -> main
```

`-mtime +1` finds only files that are older than a day. No program, and the file is three days old: only now is it safe to delete it. `git fsck` checks that nothing else was damaged in the crash. The *dangling commit* that it names is Ben's own one, from the attempt that failed halfway. The next push puts the sign on it.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What is a Git server at its core?
- A database
+ A folder with a bare repository, reachable over SSH or HTTPS
- A web page
! Everything else is comfort on top.

? Which program does SSH start on the server at a push?
= git-receive-pack
! At a fetch, it is `git-upload-pack`.

? What is `git-shell` for?
- It is a faster Bash
+ It allows only Git commands at login
- It makes backups
! So a Git key gives no access to the rest of the server.

? Somebody deletes a branch. Every night, a mirror runs with `--prune`. Where is the branch the next day?
- In the mirror
+ Nowhere, the mirror has deleted it, too
- In the bin
! A mirror is not a backup with several states.

? Type the command that puts all branches and tags into the file `x.bundle`.
= git bundle create x.bundle --all
! Then `git bundle verify x.bundle`.

? When is a backup good?
- When the script ended without an error
- When the file is large
+ When it has been restored successfully
! Test it regularly.

? What does `git push --mirror` do that is dangerous?
- It is slow
+ It also deletes in the target what is missing in the source
- It changes hashes
! Only use it with an empty target, or for a true mirror.

? How do you prove after a move that everything has arrived?
+ Compare the signs and their hashes
- Compare the sizes of the folders
- Look at the web page
! The hash vouches for the whole content.

? With which setting do you rewrite old addresses for all your clones?
~ insteadOf
! `git config --global url."NEW".insteadOf "OLD"`

? There is an old `main.lock`. What do you do first?
- Delete it
+ Check whether a Git program is still running
- Restart the server
! Only when nobody holds it any more may it go.
```

## Common mistakes

- **Working in the server's repository with `sudo`.** Afterwards, files belong to `root`, and nobody can push.
- **A backup on the same machine,** or in the same account at the same provider.
- **Moving without locking.** The one commit that is lost is always the important one.
- **Forgetting the machines.** People complain. A build with an old address says nothing.

## In production

- **High availability:** large platforms keep each repository on three machines. For a small company, a mirror and a practised plan are usually sufficient: "30 minutes without a server" is annoying, but not dangerous, because everybody can go on committing.
- **Watch:** free disk space, duration of a test clone, age of the newest backup, failed logins.
- **Updates:** a Git server is open to many people. Watch the safety notices of Git, SSH and your platform, and install them quickly. For a whole platform: read the notes of the version (some steps must not be left out), make a backup that you have restored once, try it on a copy, announce a pause, update. Then test login, clone, push and one pipeline.
- **Air-gapped networks:** bundles are carried on a data carrier over the border, checked, and fetched on the other side with `git fetch file.bundle`.

## Oral questions

1. *What does it take to run an own Git server?* Strong answer: bare repository, user with `git-shell`, keys; layers above it; backup and care. ([Mental model](#mental-model))
2. *How do you back up Git repositories?* Strong answer: bundle or mirror, difference, 3-2-1, what is missing, restore test. ([Backups](#backups-that-can-be-restored))
3. *"Git is distributed, so we need no backup." True?* Strong answer: clones help, but are incomplete, not up to date, follow deletions. ([Why this matters](#why-this-matters))
4. *How do you move 60 repositories to another platform?* Strong answer: inventory with machines, rehearsal, lock, mirror, compare, addresses, way back. ([Move to a new server](#move-to-a-new-server))
5. *Which rights problems occur on a simple server?* Strong answer: different owners, `sudo`, `--shared`, one user `git`, `safe.directory`. ([Several people, one folder](#several-people-one-folder))

## Cheat sheet

| Task | Command |
| --- | --- |
| New repository on the server | `git init --bare /srv/git/NAME.git` |
| All into one file | `git bundle create FILE --all` |
| Check, restore | `git bundle verify FILE`, `git clone --mirror FILE NAME.git` |
| Mirror and update | `git clone --mirror ADDRESS`, `git remote update` |
| Copy completely | `git push --mirror NEW` |
| New address | `git remote set-url origin NEW` |
| Rewrite addresses | `git config --global url."NEW".insteadOf "OLD"` |
| Check the archive | `git fsck` |
| Protect | `receive.denyDeletes`, `receive.denyNonFastForwards`, `receive.fsckObjects` |

## Primary sources

- [Pro Git: Git on the server](https://git-scm.com/book/en/v2/Git-on-the-Server-The-Protocols)
- [git-bundle](https://git-scm.com/docs/git-bundle), [git-shell](https://git-scm.com/docs/git-shell), [git-receive-pack](https://git-scm.com/docs/git-receive-pack)
- [Gitolite](https://gitolite.com/gitolite/), [Forgejo](https://forgejo.org/docs/latest/)
- [GitHub: Backing up a repository](https://docs.github.com/en/repositories/archiving-a-github-repository/backing-up-a-repository)

```next
You run a Git server, restore its backup, and move it without losing a commit.
Three days later, the box goes quiet for good. Nobody notices it, and this is the greatest praise that you can get in this job. On the same day, a letter arrives for Mira. The sender is Tom. She reads it standing, then she sits down. "He is asking whether he can come by", she says. "He has heard that we sell the buns again. And that it says on the sign what is in them." And you have one last thing to do. If Git can bring back every state of a **text**: can it also bring back every state of a **server**?
/programming/git/32-infrastructure/ | Git for infrastructure
```
