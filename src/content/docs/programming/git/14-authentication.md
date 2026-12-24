---
title: SSH keys, tokens and access
description: Prove who you are to a Git server with SSH keys or tokens, use several accounts on one computer, and give machines only the access they need.
sidebar:
  label: SSH keys, tokens, access
  order: 14
---

*Tested with Git 2.53.0 and OpenSSH 10.2 on Ubuntu 26.04. The parts about GitHub follow its documentation and were not run here. Time: about 90 minutes with the lab.*

```story
Asha sends you the address. `git clone`, user name, password. The password is correct, you use it every day in the browser. The answer: `Password authentication is not supported`.
"Of course not", says Asha. "And that is good. How many computers know your password by now?" You count: the laptop, the build server, the old machine in the harbour branch ...
Then she shows you a trick that sounds impossible: proving that you know a secret, without ever saying it.
```

```guess
? You put your key on GitHub, so that it recognises you. Which part do you give away?
- The private key
+ The public key
- Both, otherwise it cannot compare
! The private key is like a personal stamp, and the public key is a sample of its print. With the sample, everybody can check a print, but nobody can make one. So you may give the sample to anybody.
```

## The basics first

### Two questions that are often mixed up

1. **Who are you?** (Authentication.) The server wants a proof.
2. **What are you allowed to do?** (Authorisation.) Read? Write? In which repository? (Anybody may read a public repository over HTTPS, without a login. Writing always needs one.)

And a third thing that has nothing to do with either: `user.name` and `user.email`. This is only the text on the commit. You could write "Father Christmas" there. The server does not use it to check who is pushing.

### The stamp and its print

```scene
title Prove it without saying it
you laptop 8,0.6 "You" "with the private key"
srv server 90,0.6 "Server" "with your public key"
step Once, at the beginning, you give the server your **public** key, the sample of your print. | you>srv "sample" blue | hi srv
step Later, you want to come in. The server sends something that changes every time, so that nobody can use an old answer again. | srv>you "a new task" purple | hi you
step Your computer signs it with the **private** key, as with a stamp that only you have. This key never leaves your computer. | you>srv "signature" green | hi you
step The server checks the signature with your public key. It fits, so it can only be you. | srv>you "come in" green | hi srv
```

(A *signature* is a number that is calculated from the message and the private key. With the public key, one can check it, but not make it.)

A password is a secret that you **tell** each time. A key is a secret that you only **use**. Even if somebody listens, or if the server is stolen: your private key is not there.

### Make your key

```bash norun
ssh-keygen -t ed25519 -C "you@laptop"
```

- `-t ed25519` is the type, the usual one today: short, fast and safe.
- `-C` is a comment. Write the computer into it. In two years, you will want to know which key to delete.
- It asks for a file. Press Enter for the usual place, `~/.ssh/id_ed25519`.
- It asks for a **passphrase**. Take one. It locks the key file itself, so a stolen laptop is not yet a stolen key. Left it empty, or want another one? `ssh-keygen -p -f ~/.ssh/id_ed25519` changes it later. The public key stays the same, so nothing has to be registered again.

You get two files:

| File | What it is | Who may see it |
| --- | --- | --- |
| `id_ed25519` | The private key | Only you. Never copy it, never send it, never commit it |
| `id_ed25519.pub` | The public key, one line of text | Everybody |

Then you give the public one to the server. On GitHub: your picture, **Settings**, **SSH and GPG keys**, **New SSH key**, and paste the line from `cat ~/.ssh/id_ed25519.pub`. Test it with:

```bash norun
ssh -T git@github.com
```

It answers `Hi NAME! You've successfully authenticated, but GitHub does not provide shell access.` This sounds like an error, but it is the success message. `-T` means: do not open a terminal, we only want to say hello.

:::tip[First visit?]
Make the key, put the `.pub` file on GitHub, use addresses that begin with `git@`. That is all that most people need. Come back for the rest when you have a second account, or a machine that must read your code.
:::

## Why this matters

A developer needs a build server to read one repository. They make a token of their own account, with all rights and without an end date, and write it into the address: `https://TOKEN@github.com/...`. It works.

The address stands in `.git/config`, so it is also in the backup, in the container image and in the log of the build, which can be read by the whole company. Three years later, the developer has left. The image is published by mistake. Within minutes, somebody has write access to **all 140 repositories** in which the developer once worked.

A key that could only read this one repository would have been an unpleasant afternoon, and not a catastrophe. The rule of the whole page: **as little access as possible, for as short a time as possible.**

## Objectives

After this page you can:

- explain how a key pair proves who you are
- make keys, use the agent, and write a clean `~/.ssh/config`
- recognise the right server by its fingerprint
- choose between SSH keys and tokens, and store tokens safely
- use a private and a work account on the same computer
- give machines access with a deploy key or a short-lived token
- find the cause of `Permission denied (publickey)`

## Prerequisites

- [Remote repositories](/programming/git/13-remotes/)
- For the details of SSH itself: [SSH](/linux/12-ssh/) in the Linux notes. This page explains everything that Git needs.

## Mental model

```mermaid
flowchart LR
  U["You, or a machine"] --> A{"How do you<br/>prove it?"}
  A -->|"git@..."| K["SSH key"]
  A -->|"https://..."| T["Token"]
  K --> W["Who is it?<br/>the account that owns<br/>the key or token"]
  T --> W
  W --> R{"What may it do<br/>in this repository?"}
  R -->|"read"| P["clone, fetch"]
  R -->|"write"| Q["push"]
```

With both ways, the server first finds the **owner**, and then looks up the rights. So "access denied" has two very different causes: it does not know you, or it knows you and says no.

## In depth

### A server to practise with

The lab has a tiny SSH server that behaves like GitHub, only on your own computer. It needs the package `openssh-server`:

```bash norun
sudo apt install openssh-server
```

:::caution[This package also opens a real door]
On Ubuntu, it also starts the normal SSH service of your computer, on port 22, and others in your network can reach it. The lab does not need this service. If you do not need it either, switch it off:

```bash norun
sudo systemctl disable --now ssh.socket ssh.service
```

`disable` means "do not start it at the next boot", and `--now` also stops it at once. Do **not** do this on a machine that you reach over SSH yourself.
:::

Start it:

```bash
bash ~/learn/labs/programming/git/14-authentication/setup.sh
```

```text
The server is listening on 127.0.0.1, port 2222.
Repository: menu.git
```

`127.0.0.1` is always your own computer. A port is the number of a door. SSH normally uses 22, our server uses 2222.

Try to come in without a key:

```bash norun
git clone ssh://127.0.0.1:2222/menu.git ~/try
```

```text title="Example run"
The authenticity of host '[127.0.0.1]:2222 ([127.0.0.1]:2222)' can't be established.
ED25519 key fingerprint is: SHA256:0lv/FgvnTmTEkVJFwqYx8O9y7ec5sd/CPZHc093lri4
This key is not known by any other names.
Are you sure you want to continue connecting (yes/no/[fingerprint])?
```

Type `yes` for the moment. (What the question means comes next.) Then you see:

```text title="Example run"
Warning: Permanently added '[127.0.0.1]:2222' (ED25519) to the list of known hosts.
you@127.0.0.1: Permission denied (publickey).
fatal: Could not read from remote repository.

Please make sure you have the correct access rights
and the repository exists.
```

This refusal is right. The server does not know you yet, because it has no public key of yours.

:::note[The practice server after a restart of your computer]
Then it no longer runs, and you read `Connection refused`. Start it again: `bash ~/learn/labs/programming/git/14-authentication/server.sh start ~/ssh-lab/server 2222`. Your keys stay registered.
:::

:::note[If you do the lab a second time]
`teardown.sh` deletes the practice server, and `setup.sh` makes a new one with a **new** key, which knows nobody yet. Your own keys and the nicknames in `~/.ssh/config` can stay: answer **no** if `ssh-keygen` asks whether to overwrite, and do not write the `Host` blocks a second time. Do these three things:

```bash norun
ssh-keygen -R '[127.0.0.1]:2222'
rm -rf ~/screen
```

1. The first line removes the old key of the server from `~/.ssh/known_hosts`. Otherwise you get the warning `REMOTE HOST IDENTIFICATION HAS CHANGED`, which the next section explains. Here, it is expected.
2. The second line deletes the clone of the menu screen, so that it can be made again.
3. Run the two lines with `server.sh add-key` again, further down on this page, so that the new server knows your keys.
:::

### Is this the right server?

This question is about the **other** direction: not who you are, but who the server is. It also has a key pair. The **fingerprint** is the short form of its public key.

If you type `yes` without looking, you might give your work to a stranger who sits in between. For GitHub, compare with [the published list](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints). For the type Ed25519, it is:

```text title="GitHub, Ed25519"
SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU
```

Instead of `yes`, you can paste the expected fingerprint. Then SSH compares it for you. On our own server, we can ask directly:

```bash
ssh-keygen -lf ~/ssh-lab/server/host_key.pub
```

```text title="Example run"
256 SHA256:0lv/FgvnTmTEkVJFwqYx8O9y7ec5sd/CPZHc093lri4 lab server (ED25519)
```

`-l` shows the fingerprint, `-f` names the file. The parts are: length in bits, fingerprint, comment, type. After `yes`, SSH writes the key into `~/.ssh/known_hosts` and does not ask again. If the server ever has **another** key, SSH refuses loudly, with `REMOTE HOST IDENTIFICATION HAS CHANGED`. Then find out why before you delete the old line: a new server, or somebody in between?

### One key for each purpose, and a clean config

Make a key for this server. For the exercise only, we leave the passphrase empty (`-N ''`), and `-f` gives it a name of its own:

```bash
ssh-keygen -t ed25519 -N '' -C "you@laptop" -f ~/.ssh/lab_you
```

```text title="Example run"
Generating public/private ed25519 key pair.
Your identification has been saved in /home/you/.ssh/lab_you
Your public key has been saved in /home/you/.ssh/lab_you.pub
The key fingerprint is:
SHA256:bSofY4ye9oDubSFYKNNUoT+q8h6I8T8QU2GZdHnAQG8 you@laptop
The key's randomart image is:
+--[ED25519 256]--+
|   +OBoo         |
|  .o+oo .        |
| o.o  E.         |
|o =...   .       |
|.o =o   S o      |
|.+o..o.o o       |
|o +...+.*        |
|.. +.oo* o       |
|ooo.+++.o        |
+----[SHA256]-----+
```

The picture is the fingerprint for the eye: people notice a different picture more easily than a different letter. You do not need it.

```bash
ls -l ~/.ssh
cat ~/.ssh/lab_you.pub
```

```text title="Example run"
total 8
-rw------- 1 you you 399 Dec 24 10:27 lab_you
-rw-r--r-- 1 you you  92 Dec 24 10:27 lab_you.pub
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIHtHeASgdj8CF9aC/p/3regXhwkhpOPUDSG6wqpK8EQL you@laptop
```

(If you have made a key or connected to a server before, there are more files: `id_ed25519`, `id_ed25519.pub`, `known_hosts`.) `-rw-------` means: only you can read and write it. SSH insists on this for private keys. The public line has three parts: type, key, comment.

Give the public key to the server. On GitHub, you paste it into a form. Here, a script plays the form:

```bash
cd ~/learn/labs/programming/git/14-authentication
bash server.sh add-key ~/ssh-lab/server you write ~/.ssh/lab_you.pub
```

```text
Added: this key belongs to you (write).
```

The four words after `add-key` are: the directory of the server, a name for the owner of the key, what it may do (`read` or `write`), and the file with the public key.

Now tell SSH which key belongs to which server. This is what the file `~/.ssh/config` is for:

```bash
cat >> ~/.ssh/config <<'EOT'
Host lab-git
    HostName 127.0.0.1
    Port 2222
    IdentityFile ~/.ssh/lab_you
    IdentitiesOnly yes
EOT
```

| Line | Meaning |
| --- | --- |
| `Host lab-git` | A nickname. The lines below are used when you write this name |
| `HostName` | The real address |
| `Port` | The door |
| `IdentityFile` | Which private key to use |
| `IdentitiesOnly yes` | **Only** this key. Otherwise, SSH may offer all others that it finds first |

In this file, the **first** value that SSH finds counts. This is the opposite of Git's settings, where the last one wins. So put special blocks at the top, and `Host *`, for everybody else, at the bottom.

(Lost the `.pub` file? It can be calculated from the private key: `ssh-keygen -y -f ~/.ssh/lab_you`. The other way round is impossible.)

```bash
ssh -T lab-git
cd ~/ssh-lab
git clone lab-git:menu.git you
```

```text
Hi you! You've successfully authenticated, but this server does not provide shell access.
Cloning into 'you'...
remote: Enumerating objects: 3, done.
remote: Counting objects: 100% (3/3), done.
remote: Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
Receiving objects: 100% (3/3), done.
```

The nickname stands in front of the colon, where GitHub has `git@github.com`. In our server, you log in under your own name, so there is no `git@`.

### How does `git@github.com` know that it is you?

Millions of people log in there with the same user name, `git`. The name says nothing. The **key** decides. Our server does it in the same way. Look at its list. (`cut -c1-150` prints only the first 150 characters of each line, because a key is long):

```bash
cut -c1-150 ~/ssh-lab/server/authorized_keys
```

```text title="Example run"
restrict,command="bash /home/you/learn/labs/programming/git/14-authentication/serve.sh /home/you/ssh-lab/server/repos you write" ssh-ed25519 AAAAC3Nza
```

Each key has its own line. `command="..."` means: whoever comes with this key gets exactly this program, whatever they ask for. The program is told the name that belongs to the key (`you`) and the right (`write`). `restrict` forbids everything else, such as a terminal.

This explains two things:

- Each public key can belong to only **one** account on GitHub. If two accounts had the same, it could not know who is there. The message is `Key is already in use`.
- The commit author can be Lena, although you push. The key says who **pushes**, the commit says who **wrote** it.

### The agent: type the passphrase only once

A passphrase for every push is annoying, so people leave it out. The **agent** is a program that keeps the unlocked key in memory until you log out:

```bash
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/lab_you
ssh-add -l
ssh-agent -k
```

```text title="Example run"
Agent pid 30276
Identity added: /home/you/.ssh/lab_you (you@laptop)
256 SHA256:bSofY4ye9oDubSFYKNNUoT+q8h6I8T8QU2GZdHnAQG8 you@laptop (ED25519)
unset SSH_AUTH_SOCK;
unset SSH_AGENT_PID;
echo Agent pid 30276 killed;
```

`ssh-agent -s` prints a few settings, and `eval` runs them in your shell, so that SSH finds the agent. `ssh-add` gives it a key, `ssh-add -l` lists them, `ssh-agent -k` ends it. On a desktop, an agent usually runs already, and `ssh-add` is enough. `ssh-add -t 8h` forgets the key after eight hours.

Our practice key has no passphrase, so nothing was asked. With one, `ssh-add` asks `Enter passphrase for /home/you/.ssh/lab_you:`, and then never again until you log out. This is what the agent saves you.

The last three lines come from `ssh-agent -k`. They are shell settings again, only printed this time. You need not type them. `SSH_AUTH_SOCK` says where the agent can be reached, `SSH_AGENT_PID` is its process number.

Many keys in the agent can lock you out: SSH offers one after the other, each one counts as an attempt, and after a few the server says `Too many authentication failures`. The right key was perhaps number seven. `IdentityFile` together with `IdentitiesOnly yes` for this server solves it.

:::caution
`ForwardAgent yes` lends your agent to the server on which you log in. Whoever is the administrator there can use your key while you are connected. Never put it under `Host *`.
:::

### HTTPS and tokens

The other way: addresses with `https://`. Instead of a password, you use a **token**, a long random text that the server has made for you. It is still a secret that you tell. But it is better than a password:

- It is only for one purpose, and you can delete it alone.
- It can have an end date. Always set one: GitHub also allows tokens without it.
- It can have fewer rights than you.

GitHub has two kinds of personal tokens:

| | Fine-grained | Classic |
| --- | --- | --- |
| Begins with | `github_pat_` | `ghp_` |
| Repositories | The ones you choose | All that you can reach |
| Rights | Separately, read or write | Large groups, such as `repo` |
| Owner | One person or one organisation | Everything of yours |
| When? | The normal case | Only if the other kind cannot do it, for example for some package registries |

You make one under **Settings**, **Developer settings**, **Personal access tokens**. For cloning and pushing, it needs the right **Contents**: read, or read and write. GitHub shows the token **once**. It deletes tokens that nobody has used for a year.

The beginning is not decoration. Search programs recognise `ghp_` or `github_pat_`, and warn if somebody publishes such a text by mistake.

When Git asks, type your user name, and as the password, the token.

So that you do not have to type it each time, a *credential helper* keeps it for you. Which one do you take?

- **For GitHub, on your own computer:** GitHub's own command line program is the most comfortable. On Ubuntu:

  ```bash norun
  sudo apt install gh
  gh auth login
  ```

  Choose "GitHub.com" and "HTTPS", and answer yes to "Authenticate Git with your GitHub credentials?". It opens the browser, gets a token and enters itself as the helper for `github.com`.
- **On a server without a desktop:** `git config --global credential.helper 'cache --timeout=3600'`. After one hour, it has forgotten everything.
- **On Windows and macOS**, the usual installations of Git bring the right helper along.

```scene
title Who asks whom when you push through HTTPS?
g terminal 8,0.6 "Git" "git push"
h key 45,1.4 "Helper" "keeps the token"
s server 88,0.6 "Server" "GitHub, GitLab ..."
step Git tries without a name. The server says: "Who are you?" | g>s "push" blue ; s>g "401" red | hi g,s
step Git asks the helper for this server. | g>h "github.com?" blue ; h>g "name, token" green | hi h
step Git shows the token to the server. | g>s "token" blue | hi g,s
step It fits: the push goes through, and Git tells the helper "remember it". | s>g "200" green ; g>h "approve" green | hi s,h
step **401** again? The server does not know this token. Git tells the helper "forget it", and asks **you** next time. | s>g "401" red ; g>h "erase" red | hi s,h
step **403**? The server knows you, but you may not do this. | s>g "403" red | hi s
```

### Where does Git keep the token?

There are several helpers, and one of them is a trap. Look at it with an invented token. Git and its helpers talk in simple lines, `NAME=VALUE`, so we write such a message ourselves:

```bash
printf '%s\n' protocol=https host=git.example.com username=you password=not-a-real-token > /tmp/login
git -c credential.helper= -c credential.helper='store --file /tmp/demo-credentials' credential approve < /tmp/login
cat /tmp/demo-credentials
```

```text
https://you:not-a-real-token@git.example.com
```

(`-c NAME=VALUE` changes a setting for this one call only. The first, empty one switches off the helpers that you may have already. The second one chooses `store`, with a file of our own. Without `--file`, it is `~/.git-credentials`.)

`git credential approve` says: "this worked, remember it". Git does the same by itself after each successful login. And there it is, **readable for every program** that runs under your name.

| Helper | Where | For |
| --- | --- | --- |
| `store` | A text file, unprotected | Better never |
| `cache --timeout=3600` | Only in memory, for one hour (without the option: 15 minutes) | Servers without a desktop |
| `libsecret`, `osxkeychain`, `manager` | The password store of Linux, macOS, Windows | Your own computer |

On an Ubuntu desktop, `libsecret` must be built once, because the package only contains its source. After that, it works for every server:

```bash norun
sudo apt install build-essential libsecret-1-0 libsecret-1-dev
sudo make -C /usr/share/doc/git/contrib/credential/libsecret
git config --global credential.helper /usr/share/doc/git/contrib/credential/libsecret/git-credential-libsecret
```

Clean up:

```bash
rm /tmp/demo-credentials /tmp/login
```

<details>
<summary>It does not work: 401, 403, two tokens, several helpers</summary>

- **401 or 403?** With 401, the server does not know you. Git then makes the helper forget the token and asks again next time. With 403, it knows you, but you may not do this. The token stays stored.
- **`Authentication failed` again and again?** An old token is stored somewhere. First look at `git remote -v`: does it stand in the address? If not, make the helper forget it by hand, and Git asks you next time: `printf 'protocol=https\nhost=github.com\n\n' | git credential reject`.
- **403, although the browser works?** Some companies on GitHub demand their own login (*single sign-on*). A classic token or an SSH key must then be released once for this company, in your settings, beside the key or token: **Configure SSO**.
- **Two tokens for the same server?** Git remembers them only by the name of the server. `git config --global credential.useHttpPath true` keeps them apart by the path, too.
- **Several helpers** are asked one after the other. An empty line `helper =` forgets all that were named before it. This is what `-c credential.helper=` did above.
- **In a script, nobody can type.** With `GIT_TERMINAL_PROMPT=0`, Git does not wait for a password until the end of time, but stops at once with an error.

</details>

<details>
<summary>For scripts: a helper of your own</summary>

A helper can also be a line of your own, with `!` in front. This is a clean way for machines, because the settings contain only the **name** of the variable, and never the token:

```bash norun
git config credential.helper '!f() { echo username=ci; echo "password=$TOKEN"; }; f'
```

`f` is a small function that prints two lines, and Git reads them. Do not write the token into the command itself, as in `git -c http.extraHeader="..."`: other users of the machine can see it in the list of processes.

</details>

### SSH or HTTPS?

A *pipeline* is a list of commands, such as test and build, that a machine runs after each push. Another word for it is *CI*. At GitHub, the service is called *GitHub Actions*.

| Situation | Choice |
| --- | --- |
| Your own computer | SSH key with a passphrase, or `gh auth login` |
| The network lets only web traffic through | HTTPS. Or SSH through port 443: GitHub offers `ssh.github.com` for this |
| A pipeline | The built-in token: `GITHUB_TOKEN` at GitHub, `CI_JOB_TOKEN` at GitLab. It ends with the job |
| Another machine that needs one repository | A deploy key |
| A machine or a bot that needs several | A GitHub App |

- **The token of a pipeline** is made for its own repository. At GitLab, a second project must allow it in its list before it can be read.
- **A GitHub App** is an entry that you register at GitHub for a program, instead of a person's account. It has separate rights for each repository, and its tokens live for one hour. What it does appears under the name `NAME[bot]`, so you can tell it from a person.
- **The older way is a *machine user***, an account without a person. It also needs somebody who is responsible, few rights, and an end.

### Two accounts on one computer

You have a private and a work account. Two keys, two nicknames:

```text title="~/.ssh/config"
Host github.com
    User git
    IdentityFile ~/.ssh/id_private
    IdentitiesOnly yes

Host github-work
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_work
    IdentitiesOnly yes
```

You clone work projects with `git clone github-work:COMPANY/REPO.git`. `IdentitiesOnly yes` is important: SSH offers keys one after the other, and GitHub takes the **first** that it knows. Without this line, you are suddenly the wrong person and read: `Permission to COMPANY/REPO.git denied to PRIVATE-NAME`.

The name and e-mail on the commit are changed separately. [Configuration](/programming/git/26-configuration/) shows how Git does it by itself for each folder.

### Machines: deploy keys

A **deploy key** is an SSH key that belongs to **one repository**, not to a person. It can read, and only if you explicitly allow it, also write. It has no end date: it works until somebody deletes it. Let us make one for the harbour's menu screen, which only has to read:

```bash
ssh-keygen -q -t ed25519 -N '' -C "screen@harbour" -f ~/.ssh/lab_deploy
cd ~/learn/labs/programming/git/14-authentication
bash server.sh add-key ~/ssh-lab/server screen-harbour read ~/.ssh/lab_deploy.pub
GIT_SSH_COMMAND='ssh -i ~/.ssh/lab_deploy -o IdentitiesOnly=yes -p 2222' git clone -q 127.0.0.1:menu.git ~/screen
cd ~/screen
echo "Free coffee!" >> menu.txt
git commit -q -am "Free coffee for all"
GIT_SSH_COMMAND='ssh -i ~/.ssh/lab_deploy -o IdentitiesOnly=yes -p 2222' git push
```

```text
Added: this key belongs to screen-harbour (read).
ERROR: Permission to menu.git denied to screen-harbour.
fatal: Could not read from remote repository.

Please make sure you have the correct access rights
and the repository exists.
```

`-q` makes `ssh-keygen` quiet. `GIT_SSH_COMMAND` tells Git which SSH command to use, just for this one call. That is practical in scripts, without a change in `~/.ssh/config`. `-i` names the key, `-p 2222` the port, and `-o NAME=VALUE` sets one line of `~/.ssh/config` for this call only. (With `IdentitiesOnly=yes`, SSH offers only this key.)

Reading works, writing does not. If the screen is stolen, somebody has a menu. A key for a machine has no passphrase, because nobody is there to type it. That is exactly why it may only do so little.

### `Permission denied (publickey)`: search in order

`-v` makes SSH talk. The important lines:

```bash
ssh -vT lab-git 2>&1 | grep -E 'Offering|accepts|Authenticated|Hi '
```

```text title="Example run"
debug1: Offering public key: /home/you/.ssh/lab_you ED25519 SHA256:bSofY4ye9oDubSFYKNNUoT+q8h6I8T8QU2GZdHnAQG8 explicit
debug1: Server accepts key: /home/you/.ssh/lab_you ED25519 SHA256:bSofY4ye9oDubSFYKNNUoT+q8h6I8T8QU2GZdHnAQG8 explicit
Authenticated to 127.0.0.1 ([127.0.0.1]:2222) using "publickey".
Hi you! You've successfully authenticated, but this server does not provide shell access.
```

`debug1:` marks the messages of `-v`. "Offering" is what your computer suggests, "Server accepts" is the answer. `explicit` means that the key stands in your config. If there is no "accepts" line, the server does not know the key.

| Question | Command | Typical cause |
| --- | --- | --- |
| Is the address right? | `git remote -v` | A typing mistake, or HTTPS instead of SSH |
| Which settings are used? | `ssh -G lab-git` | The nickname fits another block |
| Which key is offered? | `ssh -vT HOST` | None, or the wrong one |
| May SSH read the file? | `ls -l ~/.ssh` | `UNPROTECTED PRIVATE KEY FILE`: do `chmod 600 FILE`. The three digits are owner, group, others: 6 is read and write, 0 is nothing |
| Is the key file whole? | `ssh-keygen -y -f KEY > /dev/null && echo ok` | `error in libcrypto` or `invalid format`: the file was damaged when it was stored, often in a pipeline. The line breaks or the last empty line are missing, or it has the line endings of Windows |
| Who am I for the server? | `ssh -T HOST` | Another account than you thought |

Read the message exactly:

- `Permission denied (publickey)`: the server **does not know you**. Search at the key.
- `Permission to X denied to NAME`: it **knows you**, as NAME, but NAME may not do this. Search at the account and its rights.
- `Repository not found`: a typing mistake, **or** you may not see it. GitHub does not say which, on purpose: even the information "this private repository exists" is a secret.

## Worked example

**Problem:** Rosa from the web team leaves the Blue Cup and moves to the sea. There is cake. What has to be done with Git on the same afternoon?

First, collect all ways in. The account is only one of them:

| Way in | Gone with the account? | What to do |
| --- | --- | --- |
| Her account, with its SSH keys and tokens | Yes | Take it out of the organisation. All its keys and tokens lose access to the private repositories at once |
| Pipelines, bots and servers that secretly used **her** token | They stop working | This is the painful moment. Give each machine an access of its own |
| Shared secrets that she has **seen**: deploy keys, passwords in the CI settings | No | Replace them. You can take back an account, but not knowledge |
| A deploy key that nobody can explain | No | Find out whose it is. The comment (`-C`) decides whether this takes one minute or one day |
| Clones on private computers | No | Cannot be taken back by technical means. A matter for the contract |

The result for the next time: people log in as people, machines as machines, and both can be removed separately.

## Demo lab

The files are in [`labs/programming/git/14-authentication`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/14-authentication). If you have followed the page, the server is running, and `lab_you`, `lab_deploy` and `lab-git` are ready. Otherwise do these steps first.

1. In `~/ssh-lab/you`, add a line `Tea 2.90` to the menu, commit and push it.
2. Add a second nickname `lab-deploy` to `~/.ssh/config`, which uses `lab_deploy`.
3. Clone with it into `~/ssh-lab/deploy`. Try to push something. It must be refused.
4. Run `check.sh`. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

```bash
cd ~/ssh-lab/you
echo "Tea 2.90" >> menu.txt
git commit -q -am "Sell tea"
git push -q
cat >> ~/.ssh/config <<'EOT'
Host lab-deploy
    HostName 127.0.0.1
    Port 2222
    IdentityFile ~/.ssh/lab_deploy
    IdentitiesOnly yes
EOT
git clone -q lab-deploy:menu.git ~/ssh-lab/deploy
cd ~/ssh-lab/deploy
git push origin main:experiment
bash ~/learn/labs/programming/git/14-authentication/check.sh
```

```text
ERROR: Permission to menu.git denied to screen-harbour.
fatal: Could not read from remote repository.

Please make sure you have the correct access rights
and the repository exists.
ok     there is a key lab_you, and only you can read it
ok     there is a key lab_deploy, and only you can read it
ok     lab-git is in your SSH settings
ok     the server knows two different keys
ok     your commit has arrived on the server
ok     the deploy key can read
ok     the deploy key cannot write
7 of 7 correct
```

</details>

At the end, `teardown.sh` stops the server. If you installed `openssh-server` only for this, remove it again with `sudo apt remove openssh-server`.

## Exercises

**Recall**

1. Which of the two files do you give to the server, and what does the other one do?
2. What is the difference between authentication and authorisation?
3. Why can the same public key not be in two GitHub accounts?

**Apply**

4. Show the fingerprint of the key `~/.ssh/lab_you.pub`.
5. Write a config block for `git.example.com`, port 7999, user `git`, with the key `~/.ssh/example`.
6. Change the remote of a repository from `https://github.com/bluecup/menu.git` to SSH.

**Troubleshoot**

7. `Permission to bluecup/menu.git denied to lena-private`. Is the key broken?
8. `WARNING: UNPROTECTED PRIVATE KEY FILE!` What does SSH want, and what is the command?
9. You can clone, but not push. Name two causes.

**Design**

10. Twenty menu screens fetch the menu from Git. One key for all, or one for each? Decide and give reasons.
11. A pipeline outside of GitHub has to read five repositories and write comments. What do you use?
12. Write three rules for tokens for your team.

<details>
<summary>Solutions</summary>

1. The one with `.pub`. The private one signs on your computer, and stays there.
2. Who are you? What may you do?
3. The key is the only thing that tells the server who is there.
4. `ssh-keygen -lf ~/.ssh/lab_you.pub`
5. `Host git.example.com`, `Port 7999`, `User git`, `IdentityFile ~/.ssh/example`, `IdentitiesOnly yes`.
6. `git remote set-url origin git@github.com:bluecup/menu.git`
7. No, it works: the server has recognised `lena-private`. It is the wrong account for this repository. Set `IdentityFile` and `IdentitiesOnly`.
8. That only you can read the file: `chmod 600 FILE`.
9. The key or token has only read access (deploy key, token with Contents: read), or the account has only the role "read". A protected branch is also possible: the next lesson.
10. One for each: a stolen screen is blocked alone, and the log shows who it was. If it is too much work, automate it. One key for all means visiting twenty screens after one theft.
11. A GitHub App: rights only for these five repositories, contents read, pull requests write, tokens that live for one hour. No personal account.
12. For example: fine-grained and only for the repositories needed; always with an end date; never in addresses, code or chats, only in a password store or the secrets of the CI system.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/14-authentication/break.sh
```

```text
Broken. Lena's repository is /home/you/broken-ssh/lena, her SSH settings are in /home/you/broken-ssh/ssh_config
```

**What Lena reports:** "On Monday, I got my key for the company account. I can clone everything, but when I push, it says that somebody called `lena-private` is not allowed. That's my private account! I don't use it here at all."

Work in `~/broken-ssh/lena` until `git push -u origin main` succeeds. There are two faults, one behind the other. (This repository uses its own SSH settings, `../ssh_config`, and not `~/.ssh/config`. The setting `core.sshCommand` in its `.git/config` says so.)

<details>
<summary>Hint</summary>

The server says a name. So it knows a key. Which key do the SSH settings offer? And after the first repair, read the new message from the top.

</details>

<details>
<summary>Solution</summary>

```bash
cd ~/broken-ssh/lena
git push -u origin main
cat ../ssh_config
ls -l ../keys
```

```text title="Example run"
ERROR: Permission to menu.git denied to lena-private.
fatal: Could not read from remote repository.

Please make sure you have the correct access rights
and the repository exists.
Host shop
    HostName 127.0.0.1
    Port 2223
    IdentityFile /home/you/broken-ssh/keys/lena_private
    IdentitiesOnly yes
    UserKnownHostsFile /home/you/broken-ssh/known_hosts
    StrictHostKeyChecking accept-new
    LogLevel ERROR
total 16
-rw------- 1 you you 399 Dec 24 10:27 lena_private
-rw-r--r-- 1 you you  94 Dec 24 10:27 lena_private.pub
-rw-r--r-- 1 you you 399 Dec 24 10:27 lena_work
-rw-r--r-- 1 you you  91 Dec 24 10:27 lena_work.pub
```

(Three lines are new. `UserKnownHostsFile` is another place for the list of known servers. `StrictHostKeyChecking accept-new` takes a new server without a question, and still refuses one whose key has changed. `LogLevel ERROR` shows only errors. They are there so that this scenario does not touch your own files.)

The server knows her, but as the wrong person. The settings name the key of her **private account**, `lena_private`. She needs the one for work, `lena_work`:

```bash
sed -i 's/lena_private/lena_work/' ../ssh_config
git push -u origin main
```

```text title="Example run"
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @
@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
Permissions 0644 for '/home/you/broken-ssh/keys/lena_work' are too open.
It is required that your private key files are NOT accessible by others.
This private key will be ignored.
Load key "/home/you/broken-ssh/keys/lena_work": bad permissions
you@127.0.0.1: Permission denied (publickey).
fatal: Could not read from remote repository.

Please make sure you have the correct access rights
and the repository exists.
```

Another message: this is progress. Now SSH ignores the right key, because others could read it (`-rw-r--r--`). And then it has nothing left to offer, so `Permission denied (publickey)`.

```bash
chmod 600 ../keys/lena_work
git push -u origin main
bash ~/learn/labs/programming/git/14-authentication/teardown.sh
```

```text title="Example run"
Enumerating objects: 3, done.
Counting objects: 100% (3/3), done.
Writing objects: 100% (3/3), 217 bytes | 217.00 KiB/s, done.
Total 3 (delta 0), reused 0 (delta 0), pack-reused 0 (from 0)
To shop:menu.git
 * [new branch]      main -> main
branch 'main' set up to track 'origin/main'.
Stopped the servers and removed ~/ssh-lab and ~/broken-ssh
Your keys lab_you and lab_deploy and the two entries in ~/.ssh/config are still there. Delete them yourself.
Next time, the practice server has a new key. Remove the old one with: ssh-keygen -R '[127.0.0.1]:2222'
```

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which file do you upload to GitHub?
- `id_ed25519`
+ `id_ed25519.pub`
- `known_hosts`
! The private key never leaves your computer.

? What does the server store about you if you use a key?
- Your private key, encrypted
- Your passphrase
+ Your public key
! Even if the server is stolen, nobody can log in as you with it.

? `Hi you! You've successfully authenticated, but GitHub does not provide shell access.` What does this mean?
+ Everything is fine
- You have no rights
- The key is wrong
! It is the test message for success.

? How does the server know who comes, if everybody uses `git@github.com`?
- By `user.email`
- By the IP address
+ By the key
! `user.name` and `user.email` are only text on the commits.

? What does the question about the "authenticity of host" protect you from?
- A wrong password
+ A stranger who pretends to be the server
- A full disk
! Compare the fingerprint with the published one.

? Type the line for `~/.ssh/config` that makes SSH offer only the key named there.
~ IdentitiesOnly yes
~ IdentitiesOnly=yes
! Important with several accounts.

? `Permission to X denied to NAME`. What is true?
+ The server knows you, but this account may not do it
- The server does not know your key
- The repository does not exist
! Search at the account and its rights, not at the key.

? Where does the credential helper `store` write your token?
- Into the password store of the system
+ Unprotected into a text file
- Only into memory
! `cache` keeps it in memory.

? One server must read one repository. What is the smallest suitable access?
- Your personal token
+ A deploy key that can only read
- A classic token with `repo`
! It belongs to the repository, not to a person.

? Type the command that gives a private key file the right permissions. The file is `key`.
= chmod 600 key
= chmod u=rw,go= key
~ chmod 400 key
! Only the owner can read it.
```

## Common mistakes

- **Copying the private key to a second computer.** Make a new key there. If one computer is lost, you delete only its key.
- **A token in the address.** `https://TOKEN@github.com/...` stands in `.git/config`, in the shell history and in logs.
- **A deploy key with write access "just in case".** If one really must write: look whether it stands in the list of exceptions for `main`, and whether it can push a branch or a tag that starts a delivery. Then it can do much more than you think.
- **Deleting the `known_hosts` file at every warning.** Ask first why the server has another key.
- **`StrictHostKeyChecking no` in pipelines.** It switches off exactly the check that protects you. Put the known key of the server into the pipeline instead. `ssh-keyscan HOST >> known_hosts` in every run is no better: it asks whoever answers "who are you?", and believes it. Run it **once**, compare the fingerprint, and store this line.

## In production

- **Two-factor login** protects your account in the browser, but not a stolen key or token. So look through your lists once a year, and delete what you do not know. GitHub shows for each key when it was last used.
- **SSH certificates:** larger companies do not upload keys at all. An internal office signs each key for a few hours. OpenSSH can do this, and GitHub Enterprise Cloud supports it.
- **Keys in hardware:** `ssh-keygen -t ed25519-sk` makes a key that only works together with a security key in the USB port.
- **OIDC instead of stored secrets:** a pipeline can prove itself to a cloud, without any stored password. See the picture below the list.
- **Stars in the log are only a small protection.** The pipeline replaces a secret by `***` only where exactly the same text appears. Written in another form, cut into pieces, or in a file that is stored, it gets through. (Another form is for example *base64*: it writes any data with 64 simple characters, and everybody can turn it back.)
- **Your own build machines** (*self-hosted runners*) keep files, tokens and programs of the last job, if you do not make them new each time. Never share one between a public and a private project: otherwise, a pull request of a stranger runs on a machine where your secrets lie.
- **The checkout can leave its token behind.** The step that fetches the code in a pipeline may store the token of the job in the working folder, in `.git/config` or in a file to which it leads. So never keep the whole folder with `.git` as an *artifact* (a package of files that the job stores for download), but only the result of the build. In GitHub's `actions/checkout`, `persist-credentials: false` switches the storing off.
- **If a secret has been published,** first make it invalid, then clean up. The order is important: [Secrets in the history](/programming/git/21-secrets/).

```scene
title OIDC: a pipeline shows its passport
p gear 8,1.4 "Pipeline" "workflow X, repository Y"
g passport 45,0 "GitHub" "signs who it is"
c cloud 88,1.4 "Cloud" "has a rule"
step The pipeline asks GitHub for a signed statement: "This is the workflow X in the repository Y." | p>g "who am I?" blue ; g>p "signed" green | hi g
step It shows this statement to the cloud. | p>c "statement" blue | hi p,c
step The cloud checks the signature, **who** is speaking (which repository, which branch), and **for whom** the statement was made. | c>g "real?" orange | hi c
step It gives access for some minutes. Nothing is stored, so nothing can be stolen from the settings. | c>p "for 10 minutes" green | hi p
```

If the rule in the cloud only says "somebody from GitHub", strangers get in. More about it in the DevOps section.

## Oral questions

1. *How does the login with an SSH key work?* Strong answer: key pair, a task that is new each time, signature; the private key stays. ([The stamp and its print](#the-stamp-and-its-print))
2. *How do millions of users log in as `git`?* Strong answer: the key finds the account; forced command; one key, one account. ([How does it know](#how-does-gitgithubcom-know-that-it-is-you))
3. *SSH or HTTPS with a token?* Strong answer: both are fine; network, storage, end date, rights; helpers. ([SSH or HTTPS?](#ssh-or-https))
4. *How do you give a build server access?* Strong answer: built-in token, deploy key for one repository, App for several; never a personal token. ([Machines: deploy keys](#machines-deploy-keys))
5. *`Permission denied (publickey)`. How do you proceed?* Strong answer: address, settings, offered key, file permissions, account; difference to "denied to NAME". ([Search in order](#permission-denied-publickey-search-in-order))

## Cheat sheet

| Task | Command |
| --- | --- |
| Make a key | `ssh-keygen -t ed25519 -C "you@laptop"` |
| Fingerprint of a key | `ssh-keygen -lf FILE.pub` |
| Who am I on GitHub? | `ssh -T git@github.com` |
| Settings that are really used | `ssh -G HOST` |
| What is SSH doing? | `ssh -vT HOST` |
| Key into the agent | `ssh-add FILE`, list: `ssh-add -l` |
| Another key for one call | `GIT_SSH_COMMAND='ssh -i KEY -o IdentitiesOnly=yes' git fetch` |
| From HTTPS to SSH | `git remote set-url origin git@github.com:OWNER/REPO.git` |
| Token only in memory | `git config --global credential.helper 'cache --timeout=3600'` |

## Primary sources

- [GitHub: Connecting with SSH](https://docs.github.com/en/authentication/connecting-to-github-with-ssh)
- [GitHub: Personal access tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) and [credential types](https://docs.github.com/en/organizations/managing-programmatic-access-to-your-organization/github-credential-types)
- [gitcredentials](https://git-scm.com/docs/gitcredentials), [ssh_config](https://man.openbsd.org/ssh_config), [ssh-keygen](https://man.openbsd.org/ssh-keygen)

```next
The door is open for you, and only for you. You push your first branch to Asha's repository, straight to `main`, as at home.
`! [remote rejected] main -> main (protected branch hook declined)`. You have the right key. You have write access. And still no. Somebody has decided that nobody may do this alone, not even Asha.
/programming/git/15-pull-requests/ | Pull requests and reviews
```
