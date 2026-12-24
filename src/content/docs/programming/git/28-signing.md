---
title: Signed commits and supply chain
description: Why the author of a commit is only a text, how SSH and GPG signatures prove who made it, how to check them, and what they do not prove.
sidebar:
  label: Signing, supply chain
  order: 28
---

*Tested with Git 2.53.0, OpenSSH and GnuPG on Ubuntu 26.04. What GitHub shows comes from its documentation. Time: about 75 minutes with the lab.*

```story
"Change the bank account for suppliers". Author: Mira. Tuesday, 14:07.
At 14:07, Mira was at the dentist. Without a laptop, with her mouth open.
You look for a break-in. No strange login, no lost password. Then Asha says quietly: "Look, I will show you something." She types one line. Five seconds later, there is a new commit in her own repository. Author: Linus Torvalds.
"It was never locked", she says. "That is only a text field."
```

```guess
? What does Git check when you enter `user.email = mira@example.com`?
- Whether the address exists
- Whether the address belongs to you
+ Nothing
! The author is a text, like the sender on a letter. Anybody can write anything there.
```

## The basics first

### The sender on the envelope

Try it out yourself:

```bash
mkdir ~/sender && cd ~/sender
git init -q
echo "IBAN: XX00 0000 1111" > payment.txt
git add .
git -c user.name="Mira" -c user.email="mira@example.com" commit -q -m "Change the bank account"
git log
```

```text
commit 38244e0e327d04ec2b22aa51d037dedeb94fc825 (HEAD -> main)
Author: Mira <mira@example.com>
Date:   Mon Mar 2 09:06:00 2026 +0000

    Change the bank account
```

No trick, no attack, only two settings. This is on purpose: Git was made for projects in which one person takes over the patches of others, by e-mail, and enters the **real** author. The field says who wrote it. It does not prove it.

"But only people with an account can push!" Right. The server knows **who has pushed**. But whoever may push can bring commits with any names.

### A seal

For a proof, there is a **signature**. It works with a pair of keys, as in [Authentication](/programming/git/14-authentication/):

```scene
title What a signature does
c letter 8,0.6 "Commit" "tree, author, message"
k key 40,0.6 "Private key" "only Mira has it"
s passport 72,0.6 "Signature" "goes into the commit"
p lock 40,2.1 "Public key" "everybody has it"
y yes 72,2.1 "Good or bad" "for exactly this text"
step Mira's computer calculates from the text of the commit and her **private** key a signature. | c>k "" blue ; k>s "sign" green | hi c,k,s
step Everybody can check with the **public** key: was this made with the key that belongs to it, and for exactly this text? | s>p "" orange ; p>y "check" green | hi p,y
step If one letter changes, the signature is bad. Nobody can make a new one without the private key. | p>y "check" green | hi s,y
```

It is a seal on the envelope. Anybody can write a sender. Only one person has the stamp.

Since 2021, Git can sign with **SSH keys**. You already have one, or you make one in ten seconds. Before, it needed GPG, a powerful but awkward program.

:::tip[First visit?]
Three sentences are enough: *The author is only a text. A signature proves with which key a commit was made. Then somebody must still say which key belongs to whom.*
:::

## Why this matters

Your programs consist to a small part of your own code. The rest are packages, images, actions and scripts of strangers. The way from their desk to your server is called the **supply chain**. In 2024, somebody hid a back door in `xz`, a small program for compressing that is on nearly every Linux. The person had helped in the project for two years and had earned the trust of the maintainer. It was found by chance, because a login took half a second longer.

In this case, a signature would **not** have helped: the attacker was allowed to sign. So this page also shows the limits. A seal says **who**. It does not say whether what is in the letter is good.

## Objectives

After this page you can:

- show that author and committer are not a proof
- set up signatures with your SSH key, and sign commits and tags
- keep a list of trusted keys, and check a whole history
- explain what "Verified" on GitHub means, and what gets lost in a rebase
- say which other measures protect the way from code to production

## Prerequisites

- [Authentication](/programming/git/14-authentication/), with the pair of keys
- [Blobs, trees and commits](/programming/git/22-objects/), [Tags and releases](/programming/git/17-tags-and-releases/)

## Mental model

There are always three questions, and people often mix them up:

| Question | Answer by | If it is missing |
| --- | --- | --- |
| Who **may push**? | Login at the server | Strangers change your code |
| Who **has made** this commit? | Signature | People can pretend to be somebody else |
| Is the content **good**? | Review and tests | A real person with a real key brings a real mistake |

```mermaid
flowchart LR
  A["Commit"] --> B{"Signed?"}
  B -->|"no"| U["unverified"]
  B -->|"yes"| C{"Does it fit the text?"}
  C -->|"no"| X["BAD: changed or damaged"]
  C -->|"yes"| D{"Do I know this key?"}
  D -->|"no"| Q["good signature,<br/>unknown person"]
  D -->|"yes"| E{"Does the key belong<br/>to the author?"}
  E -->|"no"| W["careful!"]
  E -->|"yes"| G["good"]
```

## In depth

### Set up with SSH

Three settings, once. The key can be the one with which you log in, or better a separate one:

```bash
mkdir -p ~/.ssh
ssh-keygen -q -t ed25519 -N "" -C "lena signing" -f ~/.ssh/id_signing
git config --global gpg.format ssh
git config --global user.signingKey ~/.ssh/id_signing.pub
git config --global commit.gpgSign true
git config --global tag.gpgSign true
echo "IBAN: XX00 0000 9999" > payment.txt
git commit -q -am "Correct the bank account"
git cat-file -p HEAD
```

```text title="Example run"
tree b7da707b4064d2739ae9cd5c77ea3fc2eea2f0d7
parent 38244e0e327d04ec2b22aa51d037dedeb94fc825
author Lena <lena@example.com> 1772442720 +0000
committer Lena <lena@example.com> 1772442720 +0000
gpgsig -----BEGIN SSH SIGNATURE-----
 U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAggkC8jOWOlwUlbqbjc3gItZVq4E
 skdCPIQySH37WVk00AAAADZ2l0AAAAAAAAAAZzaGE1MTIAAABTAAAAC3NzaC1lZDI1NTE5
 AAAAQJRFXCqFh+xT0gTQ7j4XNfkvI/Quxe6b0MsTLoax7hgbv3BrflM/odkVs4FkCj6epq
 NhvrNf4kh31ETuwQXjagc=
 -----END SSH SIGNATURE-----

Correct the bank account
```

(The empty passphrase, `-N ""`, is only for practising.) `gpg.format ssh` sounds odd: all settings for signing begin with `gpg`, for historical reasons. `user.signingKey` is the **public** file. Git finds the private one beside it, or in the `ssh-agent`.

The signature is **in** the commit, as its own field `gpgsig`. So it also counts for the hash: you cannot add it afterwards without a new commit.

:::caution[Small s, capital S]
`git commit -S` signs with a key. `git commit -s` only adds a line of text to the message: `Signed-off-by: Lena <lena@example.com>`. With it, some projects ask you to confirm that you may give them this code. Anybody can type such a line. It proves nothing.
:::

### Who belongs to which key?

```bash
git log --show-signature -1 | head -3
```

```text title="Example run"
error: gpg.ssh.allowedSignersFile needs to be configured and exist for ssh signature verification
commit 57c1c9dd4618120ef77f2059c1eb87b7edc8a0eb
No signature
Author: Lena <lena@example.com>
```

The error at the top is important, and `No signature` below it is misleading: there **is** one, but Git does not check it without a list. It can calculate, but it does not know whose key this is. This is your job. You keep a list, *allowed signers*, with one line per person: address, then the public key.

```bash
echo "lena@example.com namespaces=\"git\" $(cut -d' ' -f1,2 ~/.ssh/id_signing.pub)" > .allowed_signers
git config gpg.ssh.allowedSignersFile .allowed_signers
git add . && git commit -q -m "Add the list of keys"
git log --show-signature -1 | head -2
git log --format='%h %G? %GS | %an | %s'
```

```text title="Example run"
commit af6db54d7baf7fd979d8351fe4e673e4d9f4068e
Good "git" signature for lena@example.com with ED25519 key SHA256:2HMyyspXSBinX5C6lgEQvp+VSsLseLRP1LlU1gVv8qc
af6db54 G lena@example.com | Lena | Add the list of keys
57c1c9d G lena@example.com | Lena | Correct the bank account
38244e0 N  | Mira | Change the bank account
```

`Good "git" signature for lena@example.com`. The formats for `git log` are made for scripts: `%G?` is one letter, `%GS` the signer from the list.

| `%G?` | Meaning |
| --- | --- |
| `G` | Good, and the key is in the list |
| `B` | Bad: text and signature do not fit |
| `U` | Good, but the key is not trusted |
| `X`, `Y`, `R` | Good, but the signature or the key is expired, or the key was withdrawn |
| `E` | Cannot be checked, for example because the public key is missing (GPG) |
| `N` | No signature. With SSH also if `allowedSignersFile` is not set |

There are Mira's "changes" with `N`. And if a signature is right, but the key is not in the list? Try it with an empty list:

```bash
git -c gpg.ssh.allowedSignersFile=/dev/null log -1 --format='%G? %GS| %s'
git -c gpg.ssh.allowedSignersFile=/dev/null verify-commit HEAD 2>&1 | tail -1
```

```text
U | Add the list of keys
No principal matched.
```

`U`, and *No principal matched*. The *principal* is the address at the beginning of a line in the list. So the message says: "The seal is unbroken, but I do not know this stamp."

In the list, `namespaces="git"` says for which purpose the key counts, and `valid-before="20270101"` ends its time:

```text title="Example"
ben@example.com namespaces="git",valid-before="20270101" ssh-ed25519 AAAA...
```

This is better than deleting the line when somebody leaves on good terms: old signatures stay good, new ones do not count. But know the limit: Git compares with the date **in the commit**, and whoever signs can write any date there. So an end date does not stop a stolen key. Then the line must go, and somebody has to look through the old commits.

If the list is in the repository, everybody has it. But then whoever may change the list decides who is trusted. So protect this file with a required review: [CODEOWNERS](/programming/git/15-pull-requests/).

### Signed tags

For a release, one signature is enough. Through the chain of hashes, it covers the commit, all files and the whole history before it:

```bash
git tag -s v1.0.0 -m "Version 1.0.0"
git verify-tag v1.0.0
git cat-file -p v1.0.0 | head -7
```

```text title="Example run"
Good "git" signature for lena@example.com with ED25519 key SHA256:2HMyyspXSBinX5C6lgEQvp+VSsLseLRP1LlU1gVv8qc
object af6db54d7baf7fd979d8351fe4e673e4d9f4068e
type commit
tag v1.0.0
tagger Lena <lena@example.com> 1772443200 +0000

Version 1.0.0
-----BEGIN SSH SIGNATURE-----
```

`git verify-tag` and `git verify-commit` end with 0 only if everything is good. So they can be used in a script before a delivery:

```bash
if git verify-tag v1.0.0 2> /dev/null; then echo "deliver"; else echo "stop"; fi
```

```text
deliver
```

### A whole history

Which commits are not in order? This line is worth a place in your pipeline:

```bash
git log --format='%G? %h %an <%ae> signed by: %GS | %s' | grep -v '^G'
```

```text title="Example run"
N 38244e0 Mira <mira@example.com> signed by:  | Change the bank account
```

Git can also refuse on its own: `git merge --verify-signatures BRANCH` only merges if the **newest** commit of the branch has a good signature. It does not look at the ones before. For all of them: `git log --format='%G? %h' main..BRANCH`.

And one more question, which `G` does **not** answer: is the signer also the author? Ben can sign with his real key and enter Mira as the author. The signature is good, for Ben. So compare `%ae` with `%GS`. You will need this in the break-fix scenario.

### GPG, the older way

You will meet it in older projects and in Linux distributions:

```bash
export GNUPGHOME=~/gnupg-demo; mkdir -m 700 $GNUPGHOME
gpg --batch --quiet --passphrase '' --quick-gen-key "Lena <lena@example.com>" ed25519 sign 1y 2> /dev/null
gpg --list-keys --keyid-format long 2> /dev/null | grep -A1 '^pub'
git -c gpg.format=openpgp -c user.signingKey=lena@example.com commit -q --allow-empty -S -m "Signed with GPG"
git -c gpg.format=openpgp log --format='%h %G? %GS | %s' -1
```

```text title="Example run"
pub   ed25519/E7675B6F7E951923 2026-12-24 [SC] [expires: 2027-12-24]
      FD87859F5DDE5F8FE192EB0FE7675B6F7E951923
9d74cb8 G Lena <lena@example.com> | Signed with GPG
```

What you see here:

- `GNUPGHOME` is the folder in which GPG keeps its keys. Here it is an extra one, only for this demo. `mkdir -m 700` makes it so that only you can look into it.
- `--quick-gen-key` makes a key, without questions because of `--batch`. After it come: for whom, which kind (`ed25519`), for what (`sign`), and how long it is valid (`1y`, one year).
- In the list, `[SC]` means that the key may **s**ign and **c**ertify, so also confirm other keys. The 40 characters below are the *fingerprint*, the full name of the key. The part after `ed25519/` is its end, used as a short name. `--keyid-format long` shows it.
- `-S` signs this one commit, and `gpg.format=openpgp` switches back from SSH to GPG for this one call.

```bash
unset GNUPGHOME
```

Three messages that you will meet with GPG:

- `Inappropriate ioctl for device`: `gpg` wants to ask for the passphrase and does not know in which terminal. This happens over SSH. Put `export GPG_TTY=$(tty)` into your `~/.bashrc`.
- `No secret key`: `user.signingKey` names a key whose private half is not here. Often it is on the old computer. `gpg --list-secret-keys --keyid-format long` shows what you have. (`--list-keys` only shows public ones, so it does not help.)
- `No public key`: this does **not** mean "forged", but "not checked". Get the key of the person (`gpg --import FILE`), and compare the whole fingerprint with a **second** source, for example a phone call.

The end date of your own key can be moved, without a new key: `gpg --quick-set-expire FINGERPRINT 1y`. Then give the public key to all the others once more. (On GitHub, first delete the old one in the settings, then upload it again.)

And there is a third way, **Sigstore**, with the program `gitsign`. It needs no key that you must guard:

```scene
title Sign without a key of your own
p person 8,0.7 "You" "git commit"
l key 40,0 "Login" "GitHub, Google ..."
c passport 40,1.6 "Certificate" "valid for 10 minutes"
g book 86,0.8 "Public log" "everybody can read it"
step You log in with your normal account, in the browser. | p>l "it is me" blue | hi p,l
step You get a certificate that is valid for only ten minutes. | l>c "" green | hi c
step With it, `gitsign` signs the commit. | c>p "signed" green | hi p
step Signature, certificate and time are written into a public log. Nobody can change it later. | p>g "" orange | hi g
```

On GitHub, such commits are shown as "Unverified", because GitHub does not know the issuer of these certificates. You check them with `gitsign verify`.

The three ways side by side. (A *sub-key* is a second key that the main one has confirmed. It can be replaced alone. *Web of trust* means: people confirm each other's keys.)

| | SSH | GPG | Sigstore (`gitsign`) |
| --- | --- | --- | --- |
| Key | The one you know | Its own, with sub-keys and an expiry date | None that stays: a short certificate for your login |
| Who belongs to it? | List `allowed_signers`, or the platform | *Web of trust*, or the platform | The login at Google, GitHub, Microsoft |
| Expiry, withdrawal | Only in the list | Built in | Not necessary, valid for ten minutes, with a public log |
| Good for | Most teams | Distributions, old projects | Automatic builds, open source |

Why does Sigstore need a public log, if its certificate only lives for ten minutes? The log records signature, certificate and **time**. So also in a year, one can check that the certificate was valid when the signature was made. And if somebody signs in your name, you can see it there.

If you have no reason for anything else: SSH.

### What "Verified" on GitHub means

You store your public key there a second time, as a **signing key** (separate from the login key). Then GitHub shows a label at each commit:

| Label | Meaning |
| --- | --- |
| **Verified** | The signature is good, and the key belongs to the account with this address |
| **Unverified** | There is a signature, but it cannot be confirmed. With *vigilant mode*, also every commit in your name without a signature |
| Partially verified | Signed, but the author is somebody else who uses vigilant mode |
| No label | Not signed |

Turn on *vigilant mode* in the settings: then a forged commit in your name gets a clear "Unverified", and not just nothing.

- Commits that you make on the **website** are signed by GitHub with its own key.
- **"Rebase and merge"** makes new commits, and GitHub cannot sign them in your name. They lose the label.
- A verification that has once succeeded is kept, also if you withdraw the key later.
- A ruleset can demand signatures: *Require signed commits*. Try it out before with your way of merging, and with your bots.

### Signatures get lost

A signature belongs to exactly one commit. All that makes **new** commits throws it away: `rebase`, `cherry-pick`, `--amend`, `filter-repo`. If it is your own commit and signing is turned on, it is simply signed again, by you. With strange commits, **you** sign them now, not the author. This is right: you have made this copy.

### The rest of the supply chain

A signature on the commit is one link. The chain is longer:

```mermaid
flowchart LR
  A["Desk"] --> B["Git"] --> C["Build"] --> D["Package,<br/>image"] --> E["Production"]
  X["packages of<br/>strangers"] --> C
```

| Link | Danger | Measure |
| --- | --- | --- |
| Account | A stolen password | Two factors, passkeys (a pair of keys in the phone or computer instead of a password, as with SSH), short-lived tokens |
| Git | A single person changes `main` | Pull request with review, no exceptions for admins |
| Build | A tag of a strange action is moved | Write the full hash: `uses: actions/checkout@<40 characters>` |
| Strange packages | A new version contains malware | Lock files with checksums, wait some days before updating |
| Names | `gitleeks` instead of `gitleaks`. Or a public package with the name of your **internal** one and a higher number, and the package manager takes the higher one (*dependency confusion*) | Take addresses from the official page. Tie internal names to the internal store |
| Result | Somebody swaps the image | Sign it (*cosign*), proof of origin (*provenance*, SLSA) |
| Production | Something else runs than was built | Deliver only by digest (`@sha256:...`), check the signature |

A *digest* is the hash of a finished image or package, as the hash of a commit is for a state of your files. A name such as `menu:1.4` can point to something else tomorrow, like a branch. A digest cannot.

How to check strange packages in one language is in [Python: security](/programming/python/39-security/) and [Rust: tools](/programming/rust/25-tools/).

Notice that you find **one** idea everywhere: name things by the hash of their content, and sign the hash. You know this from Git.

## Worked example

**Problem:** before a delivery, a script should check whether `v1.2.0` really comes from Lena or Mira, and is part of `main`.

1. **Which questions?** Is the tag signed by somebody from our list? Does it lie on `main`? Both must be true.
2. **Where does the list come from?** Not from the tag that is to be checked! An attacker would bring their own list along. So take it from the protected `main` of the server:

   ```bash
   cat > ~/may-deliver.sh <<'EOT'
   #!/usr/bin/env bash
   # may-deliver.sh TAG : ends with 0 only if the tag is signed and on main.
   set -euo pipefail
   tag="$1"
   list="$(mktemp)"
   trap 'rm -f "$list"' EXIT
   git show main:.allowed_signers > "$list"
   git -c gpg.ssh.allowedSignersFile="$list" verify-tag "$tag" 2> /dev/null || { echo "$tag: no good signature"; exit 1; }
   git merge-base --is-ancestor "$tag^{commit}" main || { echo "$tag: not on main"; exit 1; }
   echo "$tag: ready for delivery"
   EOT
   chmod +x ~/may-deliver.sh
   ```

3. **Test all cases,** above all the bad ones:

   ```bash
   git -c tag.gpgSign=false tag -a v1.0.1 -m "Not signed"
   git switch -q -c experiment
   git commit -q --allow-empty -m "Not ready yet"
   git tag -s v1.1.0 -m "Too early"
   for t in v1.0.0 v1.0.1 v1.1.0; do ~/may-deliver.sh $t; done
   git switch -q main
   ```

   ```text
   v1.0.0: ready for delivery
   v1.0.1: no good signature
   v1.1.0: not on main
   ```

In your pipeline, `main` is then `origin/main`, freshly fetched.

## Demo lab

The files are in [`labs/programming/git/28-signing`](https://github.com/prasaisushant/learn/tree/main/labs/programming/git/28-signing). The script creates `~/signing-lab/shop`:

```bash
bash ~/learn/labs/programming/git/28-signing/setup.sh
cd ~/signing-lab/shop
```

```text
Created /home/you/signing-lab/shop
```

In this repository, you are `you@example.com`.

1. Make a new key for this lab, **outside** the repository.
2. Set up signing with SSH, automatically for each commit (only here, so without `--global`).
3. Commit a list `.allowed_signers` with your key, signed, and tell Git to use it.
4. Make a signed tag `v1.0.0`.
5. Run `check.sh`. Expected: `7 of 7 correct`.

<details>
<summary>Solution</summary>

```bash
ssh-keygen -q -t ed25519 -N "" -C "lab" -f ~/signing-lab/key
git config gpg.format ssh
git config user.signingKey ~/signing-lab/key.pub
git config commit.gpgSign true
git config gpg.ssh.allowedSignersFile .allowed_signers
echo "you@example.com namespaces=\"git\" $(cut -d' ' -f1,2 ~/signing-lab/key.pub)" > .allowed_signers
git add .allowed_signers
git commit -q -m "Add the list of keys"
git tag -s v1.0.0 -m "Version 1.0.0"
git log --format='%G? %GS | %s'
bash ~/learn/labs/programming/git/28-signing/check.sh
```

```text
G you@example.com | Add the list of keys
N  | Add the menu
ok     signatures are made with SSH
ok     every commit is signed automatically
ok     .allowed_signers is in the commit
ok     Git knows the list
ok     the newest commit has a good signature
ok     the tag v1.0.0 is signed and good
ok     no private key in the repository
7 of 7 correct
```

The first commit stays `N`. Would you sign it afterwards? No: that would change its hash and everything after it. The signed tag covers it anyway.

</details>

## Exercises

**Recall**

1. What does the field "Author" prove?
2. What do you need to **make** a signature, and what to **check** one?
3. What does the letter `B` mean in `%G?`

**Apply**

4. Show the last ten commits, each with letter, signer and author.
5. Ben leaves on 31 March 2027. Change his line in the list so that his old signatures stay good.
6. Sign only one single commit, without turning on the setting.

**Troubleshoot**

7. `error: gpg failed to sign the data`, although you use SSH. Where do you look?
8. After "Rebase and merge" on GitHub, the label "Verified" is gone. Is this an attack?
9. `git log --show-signature` says `No principal matched`. What is missing?

**Design**

10. Your boss wants "signed commits, so that no malware gets in". What do you answer?
11. A bot makes commits with version numbers. The rule demands signatures. Which ways are there?
12. Somebody has stolen a signing key. List the steps.

<details>
<summary>Solutions</summary>

1. Nothing. It is a text that anybody can set.
2. The private key; the public key and the knowledge whose it is.
3. Text and signature do not fit together: changed, or damaged.
4. `git log -10 --format='%h %G? %GS | %ae | %s'`
5. `ben@example.com namespaces="git",valid-before="20270401" ssh-ed25519 ...`
6. `git commit -S -m "..."`
7. The message is always called "gpg". Check `gpg.format`, `user.signingKey` (does the file exist?), and whether the agent has the key: `ssh-add -l`. Then `GIT_TRACE=1 git commit ...` shows the command that was run.
8. No. GitHub has made new commits and cannot sign them in your name. If the label is important: merge commit, or rebase locally.
9. The key is not in the list, or its line does not count at this date (`valid-before`). The signature itself is right. Another address would not cause this, because Git searches by the key.
10. It protects against forged senders, not against bad content. In addition, one needs reviews, two factors, fixed versions of packages, and signed results. For the start, two factors and required reviews bring more.
11. The bot commits through the programming interface of the platform, which signs for it (for GitHub Apps). Or it gets its own key in the list. Or it does not commit at all, and only makes tags or releases.
12. Withdraw the key at the platform, and **remove** its line from the list. (An end date is not enough, because the thief can write an old date into the commit.) From when on was it stolen? Check all commits and tags since then, together with the person. New key. If the same key was also for login: check the accesses as well. This is why separate keys are better.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run the script:

```bash
bash ~/learn/labs/programming/git/28-signing/break.sh
```

```text
Broken. The repository is /home/you/broken-signatures/shop
```

**What Mira says:** "There are seven commits in `~/broken-signatures/shop`. In three of them, something is wrong. Which ones, and what exactly?"

The list `.allowed_signers` is right. Name the three, and say for each what you know, and what you only suspect.

<details>
<summary>Solution</summary>

```bash
cd ~/broken-signatures/shop
git log --reverse --format='%G? | %ae | %GS | %s'
```

```text
G | mira@example.com | mira@example.com | Add the list of keys
G | lena@example.com | lena@example.com | Add the menu
G | mira@example.com | mira@example.com | Sell tea
N | mira@example.com |  | Change the bank account
G | lena@example.com | lena@example.com | Sell cocoa
U | lena@example.com |  | Sell juice
G | mira@example.com | lena@example.com | Free coffee for the staff
```

1. **"Change the bank account"**: `N`, no signature, although Mira always signs. Known: it was not made with her signing key. Suspected: forged. Ask Mira, on another way than the chat.
2. **"Sell juice"**: `U`, a good signature with a key that is **not** in the list. Perhaps Lena has a new computer. Perhaps not. Compare the key with her: `git log -1 --format=%GK` shows its fingerprint.
3. **"Free coffee for the staff"**: `G`, and this is the clever one. The signature is good, but it is **Lena's**, and the author is Mira. Lena may have taken over a commit of Mira's (`cherry-pick`), then this is quite normal. Or she made herself a present.

A check that only looks for `G` would have let the third one pass:

```bash
git log --format='%G?|%ae|%GS|%s' | while IFS='|' read -r state author signer text; do
  [ "$state" = G ] && [ "$author" = "$signer" ] || echo "check: $text"
done
```

```text
check: Free coffee for the staff
check: Sell juice
check: Change the bank account
```

`IFS='|'` tells `read` to split at the bar. So an empty signer stays an empty column.

</details>

**Clean up.** This page has set a practice key without a passphrase, and it is set `--global`. So it would sign your real commits, too. Take the settings back:

```bash
git config --global --unset gpg.format
git config --global --unset user.signingKey
git config --global --unset commit.gpgSign
git config --global --unset tag.gpgSign
```

If you want to sign from now on, make a real key **with** a passphrase, and set the same four values again.

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What does the author of a commit prove?
+ Nothing, it is a text
- Who has pushed
- Who has the password
! Anybody can set `user.name` and `user.email`.

? With what is a signature made?
- With the public key
+ With the private key
- With the password of GitHub
! It is checked with the public one.

? Type the value for `gpg.format` to sign with an SSH key.
= ssh
! In addition, `user.signingKey` with the path of the public key.

? What does `%G?` with the value `G` mean?
- The content is free of mistakes
+ The signature is good, and the key is known
- The author is the signer
! You must still compare author and signer.

? What happens to the signature in a rebase by somebody else?
- It stays
+ It is lost, because new commits are made
- It becomes bad
! A signature belongs to exactly one commit.

? What does a signed tag cover?
- Only the name of the version
- Only the last change
+ The commit, all files, and the whole history before it
! Through the chain of hashes.

? Type the command that checks the signature of the tag `v1.0.0`.
= git verify-tag v1.0.0
~ git tag -v v1.0.0
! It ends with 0 only if everything is good.

? Where should a check of a release take the list of trusted keys from?
- From the tag that is being checked
+ From the protected `main`
- From the person who made the release
! Otherwise, an attacker brings their own list.

? Why would a signature not have helped in the case of `xz`?
+ The attacker was a trusted maintainer and was allowed to sign
- Signatures did not exist yet
- The program was not in Git
! Who made it is not the same as whether it is good.

? How do you fix the version of a strange GitHub action safely?
- `@main`
- `@v4`
+ `@` with the full hash of the commit
! Tags can be moved, a hash cannot.
```

## Common mistakes

- **Believing in "Verified" blindly.** It says who, not whether it is good.
- **Committing the private key** to the repository together with the list. The list needs only the `.pub`.
- **Demanding signatures without a trial.** The first bot and the first "Rebase and merge" bring everything to a stop.
- **Using one key for everything.** Separate login and signature. Then a loss is smaller.

## In production

- **Distributions** such as Debian and Ubuntu sign the lists of their packages. This is why `apt` can use an unencrypted server: [Packages in Linux](/linux/04-packages/). It is the same idea: sign a list of hashes.
- **Container images:** `cosign` signs the digest, and the cluster can refuse what is not signed.
- **SLSA** describes in levels how well the way from source code to product is protected. *Provenance* is a signed paper that says: this package was made by this build from this commit.
- **An SBOM** (*software bill of materials*) is the list of all parts of a program with their versions. If a hole in a library becomes known, you see in a minute which of your products contain it.
- **Hardware keys:** `ssh-keygen -t ed25519-sk` puts the private key into a small device. You must touch it for each signature. So it cannot be stolen over the network.

## Oral questions

1. *Can I trust the author of a commit?* Strong answer: no, a text; show with `-c`; the server only knows who pushes; signature. ([The sender on the envelope](#the-sender-on-the-envelope))
2. *How does a signature on a commit work?* Strong answer: private key over the text of the commit, field in the commit, public key, list of whose it is. ([A seal](#a-seal))
3. *What does "Verified" on GitHub say, and what not?* Strong answer: key belongs to the account; not the quality; lost at rebase; vigilant mode. ([What "Verified" on GitHub means](#what-verified-on-github-means))
4. *How do you protect the way from commit to production?* Strong answer: links of the chain with a measure each; fix by hash; signed results. ([The rest of the supply chain](#the-rest-of-the-supply-chain))
5. *SSH or GPG?* Strong answer: SSH simple and present; GPG with expiry, for distributions; Sigstore without keys that stay. ([GPG, the older way](#gpg-the-older-way))

## Cheat sheet

| Task | Command |
| --- | --- |
| Turn on SSH signatures | `git config --global gpg.format ssh`, `user.signingKey ~/.ssh/KEY.pub` |
| Sign everything | `git config --global commit.gpgSign true`, `tag.gpgSign true` |
| Sign once | `git commit -S`, `git tag -s v1.0.0` |
| List of known keys | `git config gpg.ssh.allowedSignersFile .allowed_signers` |
| Check | `git verify-commit HASH`, `git verify-tag TAG` |
| Look at it in the log | `git log --show-signature`, `--format='%G? %GS %ae %s'` |
| Everything that is not good | `git log --format='%G? %h %an %s' \| grep -v '^G'` |

## Primary sources

- [Pro Git: Signing your work](https://git-scm.com/book/en/v2/Git-Tools-Signing-Your-Work)
- [git-config: gpg.format and gpg.ssh](https://git-scm.com/docs/git-config), [ssh-keygen: allowed signers](https://man.openbsd.org/ssh-keygen.1#ALLOWED_SIGNERS)
- [GitHub: About commit signature verification](https://docs.github.com/en/authentication/managing-commit-signature-verification/about-commit-signature-verification)
- [SLSA](https://slsa.dev/), [Sigstore](https://www.sigstore.dev/)

```next
You sign commits and tags, and recognise a signature that is good and still suspicious.
The bank account was changed back within the hour. No money was lost. It was somebody from the old company who still had an access, and who thought that nobody would look. From now on, every commit has a seal. And because the two companies now build **one** website, a new question arises: the colours and the logo are needed in 14 repositories. Copy them 14 times?
/programming/git/29-submodules/ | Submodules and subtrees
```
