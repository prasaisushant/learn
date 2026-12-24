---
title: SSH and remote access
description: How SSH proves who both sides are, how to configure keys and jump hosts, and how to fix a login that fails.
sidebar:
  order: 12
---

*Tested on Ubuntu 26.04.1 LTS, OpenSSH 10.2p1.*

```story
The Wi-Fi of the hotel is called "FREE". You type `ssh cafe2`, the server of the second café.
`WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!` `IT IS POSSIBLE THAT SOMEONE IS DOING SOMETHING NASTY!`
Your friend next to you says: "Oh, that. You just delete the line, then it goes." You take your hands off the keyboard. Either the server was installed again, or somebody else is **pretending to be your server**, and waits for your password. How do you find out which one it is?
```

```guess
? You log in with an SSH key. Does your private key travel over the network?
- Yes, but encrypted
- Only the first time
+ No, never
! Your laptop proves that it **has** the key, without showing it. How can you prove that you know a secret without telling it? This is the most beautiful trick on this page.
```

## The basics first

SSH solves two problems at the same time. Nobody can listen, and **both** sides prove who they are. The second one is often forgotten:

```scene
title Two checks, one after the other
y laptop 0,0.6 "Your laptop" "private key"
b server 100,0.6 "beans" "host key"
y -- b
step First, both agree on a secret. A listener in the hotel hears every word of it, and still does not know the secret. | y>b "let us agree" gray ; b>y gray | hi y,b
step **Check 1: is this really beans?** The server proves it with its host key. Your laptop compares it with its notes. From now on, everything is encrypted. | b>y "I am beans" green | hi b
step **Check 2: is this really you?** The server asks for a proof. | b>y "and you?" orange | hi y
step Your laptop signs with the private key. The server checks the signature with the **public** key. | y>b "signature" green | hi y
step Both are sure. The prompt appears. | y>b "welcome" blue | hi y,b
```

### A key pair is a lock and its key

```cards
lock | The public key is a lock | You may give it to everybody. Put it on every server
key | The private key is the key | It stays on your laptop, for ever. Nobody ever gets it, not even a colleague
```

Three commands **on your laptop**, and you never type a password for this server again. In place of `you@server`, write your user name there and the address of the machine:

```bash
ssh-keygen -t ed25519
ssh-copy-id you@server
ssh you@server
```

1. Make a pair: a lock and a key.
2. Put the lock on the server. For this one time, you need the password.
3. Go in with the key.

:::tip[First visit?]
Do the three commands above, and read [Your keys](#your-keys) and [known_hosts](#is-it-the-right-server-known_hosts). The protocol in eight steps is wonderful, but it can wait for a rainy day.
:::

## Why this matters

An engineer hardens a server: password login off, root login off, one allowed
group. They restart SSH and close the terminal. Nobody is in the allowed group,
and the server has no console. A syntax check and one open session would have saved
the machine.

## Objectives

After this page you can:

- explain each step of the SSH protocol, from the TCP connection to the shell
- explain what host keys and user keys each prove
- read and write the client and the server configuration, and say which value wins
- set up key login and a client configuration from memory
- use a jump host and port forwarding
- harden an SSH server without locking yourself out
- find the reason for "Permission denied (publickey)" from the server log

## Prerequisites

- [Users and permissions](/linux/03-permissions/)
- [Networking on a Linux host](/linux/11-networking/)

## Mental model

Two different proofs happen, one after the other. First the server proves who it
is. Then you prove who you are.

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: TCP connection, versions
  C->>S: Key exchange
  S-->>C: Host key and a signature
  Note over C: Compare with known_hosts
  Note over C,S: Everything from here is encrypted
  C->>S: I am deploy, here is my public key
  Note over S: Is it in authorized_keys?
  C->>S: Signature made with the private key
  S-->>C: Session opened
```

The private key never leaves the client. The server only sees a signature.

## In depth

### What SSH solves, in plain words

You want to give orders to a computer far away, over a network that you do not trust. Three things can go wrong:

1. Someone **listens** and reads your password.
2. Someone **pretends** to be your server, and you type your secrets into a false one.
3. Someone **pretends to be you**, and gets into your server.

SSH is like a phone call with a scrambler and two identity checks. First both phones agree on a secret code, so nobody else understands the call. Then the server shows its identity card. Then you show yours.
Only after that does the conversation begin.

### Two words you need: key pair and signature

A **key pair** is two long numbers that belong together. One is **private** and stays with you. The other is **public**, and everybody may have it.

A **signature** is a number that only the private key can produce for a certain message. Everybody with the public key can check it. Think of a seal ring: only you can press the seal, and everybody can compare it with the picture of the seal.

So the server can ask "prove that you own this key", and you can prove it **without ever sending the private key**.

SSH uses two different key pairs. Many people mix them up:

| | Host key | User key |
| --- | --- | --- |
| Belongs to | The server | You |
| Proves | "I am the real server" | "I am mia" |
| Private part | `/etc/ssh/ssh_host_ed25519_key` on the server | `~/.ssh/id_ed25519` on your laptop |
| The other side remembers it in | `~/.ssh/known_hosts` on your laptop | `~/.ssh/authorized_keys` on the server |

### The protocol, step by step

```boxes
title Eight steps between Enter and the prompt
row Nobody knows anybody yet
seg 1 | call | gray
seg 2 | versions | gray
seg 3 | methods | gray
row The secret
seg 4 | mix the colours | orange
seg 5 | server proves itself | orange
seg 6 | encrypt | green
row You
seg 7 | you prove yourself | blue
seg 8 | the prompt | blue
```

This is what happens between Enter and the prompt. We show the lines that `ssh -v` prints. `-v` means "tell me what you do". `-vv` and `-vvv` tell more.

**Step 1: TCP connection.** The client opens a normal connection to port 22.

```text
debug1: Connecting to 127.0.0.1 [127.0.0.1] port 22.
debug1: Connection established.
```

If it stops here, the problem is the network, a firewall, or a server that is not running. It has nothing to do with keys.

**Step 2: Versions.** Both sides send one line of plain text. You can see it without SSH:

```console
$ nc 127.0.0.1 22
SSH-2.0-OpenSSH_10.2p1 Ubuntu-2ubuntu3.8
```

`2.0` is the version of the protocol. Version 1 is unsafe, and nobody uses it now. The rest is the program.

**Step 3: Agree on methods.** Each side sends a list of the methods that it knows, best first. This message is called `KEXINIT`. For each kind, they take the first entry of the client's list that the server also has:

```text
debug1: kex: algorithm: mlkem768x25519-sha256
debug1: kex: host key algorithm: ssh-ed25519
debug1: kex: server->client cipher: chacha20-poly1305@openssh.com MAC: <implicit> compression: none
debug1: kex: client->server cipher: chacha20-poly1305@openssh.com MAC: <implicit> compression: none
```

| Kind | Used for | Here |
| --- | --- | --- |
| Key exchange (`kex`) | Agreeing on the secret | `mlkem768x25519-sha256`. It combines a classic method with one that should also resist quantum computers |
| Host key algorithm | The server's signature | `ssh-ed25519` |
| Cipher | Encrypting the data | `chacha20-poly1305` |
| MAC | Detecting changed data | `<implicit>`: this cipher already does it |
| Compression | Making data smaller | `none` |

If there is no common method, you see `no matching key exchange method found`. This happens with very old switches and servers.

**Step 4: Key exchange.** Now both sides need the same secret number, but everybody can listen. The trick is called **Diffie-Hellman**. In plain words, with paint:

1. Both agree openly on a common colour, for example yellow.
2. Each side adds a secret colour of its own and sends the **mixture**.
3. Each side adds its own secret colour to the mixture that it received.
4. Both now have the same final colour: yellow plus both secrets. A listener saw only the mixtures and cannot separate them again.

SSH does this with numbers. The result is the **shared secret**, and the keys for encryption are made from it. The secret is new for each connection. So if someone steals the server's host key next year, they still cannot
read a connection that they recorded today. This property is called **forward secrecy**.

```scene
title Everybody may listen, and still nobody learns the secret
a person 0,0.7 "You" "secret: red"
b server 100,0.7 "beans" "secret: blue"
e bad 50,1.8 "Listener" "hears all of it"
a -- b
step Both say loudly: "We start with **yellow**." The listener hears it. | a>b "yellow" gray ; b>a gray | hi e
step You mix in your secret red and send only the mixture: orange. The listener sees orange and cannot take the red out of it. | a>b "orange" orange | hi a
step beans mixes in its secret blue and sends the mixture: green. | b>a "green" green | hi b
step Each one adds the **own** secret colour to the mixture of the other one. Both have yellow, red and blue now: the same brown. The listener does not. | | hi a,b
```

**Step 5: The server proves its identity.** Together with its mixture, the server sends its public host key and a signature over everything exchanged so far.

```text
debug1: Server host key: ssh-ed25519 SHA256:ObnZP79P7swznxwQ4p2yTShmRoahMPB4IXpmKlJHt9s
```

The client checks two things. Is the signature right? Then the other side really owns this key. And is this the key that `known_hosts` has for this server? Then it is the right server.
Because the signature covers the key exchange, nobody can sit in the middle and make two separate exchanges.

**Step 6: Encryption starts.** Both sides send `NEWKEYS`. From now on everything is encrypted. After a certain amount of data, they repeat the exchange and get new keys.

```text
debug1: SSH2_MSG_NEWKEYS sent
debug1: SSH2_MSG_NEWKEYS received
```

Your user name and your password are sent **after** this point. So nobody on the network sees them.

**Step 7: You prove who you are.** The client asks which methods are allowed, and then tries them:

```text
debug1: Authentications that can continue: publickey
debug1: Offering public key: t/k ED25519 SHA256:Dzl8ybqC9vxwdHkFBhSOS2YfYnL81EEv9Xg0OaXiZPc explicit
debug1: Server accepts key: t/k ED25519 SHA256:Dzl8ybqC9vxwdHkFBhSOS2YfYnL81EEv9Xg0OaXiZPc explicit
Authenticated to 127.0.0.1 ([127.0.0.1]:22) using "publickey".
```

1. `Authentications that can continue`: the methods that this server allows. Here only keys, no passwords.
2. `Offering`: "I have this public key. Would you take it?" This is only a question.
3. `Server accepts key`: "Yes, it is in `authorized_keys`. Now prove it."
4. The client signs data that belongs to this connection only. The server checks the signature.
5. `Authenticated`: done.

| Method | What it is |
| --- | --- |
| `publickey` | A key or a certificate |
| `password` | The password is sent through the encrypted connection |
| `keyboard-interactive` | The server asks questions: a password, or a code from your phone |
| `hostbased`, `gssapi-with-mic` | Trust between machines, and Kerberos in company networks |

**Step 8: Channels.** One SSH connection can carry many things at the same time. Each one is a **channel**, like the lanes of a road.

```text
debug1: channel 0: new session [client-session] (inactive timeout: 0)
debug1: Sending command: echo hello; exit 3
hello
debug1: client_input_channel_req: channel 0 rtype exit-status reply 0
debug1: Exit status 3
```

A channel can be a terminal, a single command, a file transfer (SFTP) or a forwarded port. At the end, the server sends the exit code. So `ssh host 'command'; echo $?` shows the exit code of the **remote** command. 255 means that `ssh` itself failed.

On the server, one process listens, and each connection gets its own:

```console
$ ps -o pid,ppid,user,cmd -C sshd,sshd-session
    PID    PPID USER     CMD
   1207       1 root     sshd: /usr/sbin/sshd -D [listener] 0 of 10-100 startups
   4115    1207 root     sshd-session: student [priv]
   4173    4115 student  sshd-session: student@notty
```

The first is the listener. `[priv]` still runs as root and does only the few things that need it. The last one runs as you and handles your data. This split is called **privilege separation**: an error in the big part does not give root. `notty` means that there is no terminal, because we ran a command. `0 of 10-100 startups` counts connections that have not logged in yet.

**"Store now, decrypt later."** Somebody can record encrypted traffic today and keep it, in the hope that a quantum computer can open it in many years. So new versions of OpenSSH use an exchange of keys that is made against this, called **post-quantum**. They warn you if a server cannot do it yet. The answer is to update the server. Your own login key needs no replacement for this reason: it only proves who you are, and an old recording of that is useless.

### Your keys

```bash
ssh-keygen -t ed25519 -C "mia@laptop"
```

| Part | Meaning |
| --- | --- |
| `-t ed25519` | The type. Short, fast and safe. Use `-t rsa -b 4096` only for old systems that do not know it. `ed25519-sk` needs a security stick such as a YubiKey |
| `-C "mia@laptop"` | A comment, so that you recognise the key later |
| `-f FILE` | Where to save it. The default is `~/.ssh/id_ed25519` |

It then asks for a **passphrase**. This password protects the key file. If someone steals the file, they still cannot use it. `ssh-keygen -p -f FILE` changes the passphrase later.

The public key is one line with three parts:

```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIGVw2LtHcE/ZUlvBVYHJiOUMCKruGrx4EbmJYXXmT0SM mia@laptop
```

The type, the key itself, and the comment. Its short form for comparing is the **fingerprint**:

```console
$ ssh-keygen -lf ~/.ssh/id_ed25519.pub
256 SHA256:Dzl8ybqC9vxwdHkFBhSOS2YfYnL81EEv9Xg0OaXiZPc mia@laptop (ED25519)
```

The length in bits, the fingerprint, the comment, and the type.

**Bring the public key to the server:**

```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub user@host
```

It logs in once with your password and adds the line to `~/.ssh/authorized_keys`. By hand, you add the line yourself and set the modes:

| Path | Mode | Why |
| --- | --- | --- |
| Your home directory | Not writable for others | Someone who can write there can replace `.ssh` |
| `~/.ssh` | 700 | |
| `~/.ssh/authorized_keys` | 600 | |
| Private key | 600 | Otherwise the client refuses it |

```console
$ ssh -i kopen student@127.0.0.1
@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @
Permissions 0644 for 'kopen' are too open.
It is required that your private key files are NOT accessible by others.
This private key will be ignored.
Load key "kopen": bad permissions
student@127.0.0.1: Permission denied (publickey).
```

**You lost the `.pub` file?** The public key can be calculated from the private one:

```bash
ssh-keygen -y -f ~/.ssh/id_ed25519 > ~/.ssh/id_ed25519.pub
```

**A passphrase, or not?** `ssh-keygen` asks for one. It encrypts the file with your key. If somebody steals your laptop, the key alone is then worthless. Choose one. The agent in the next part remembers it for you.

**`ssh-copy-id` cannot log in.** On many machines the login by password is off, for example on cloud images and with Multipass. Then you need another door for the first key:

1. On your computer: `cat ~/.ssh/id_ed25519.pub`. Copy this one line.
2. Open the machine another way, for example with `multipass shell NAME` or the console of the cloud.
3. There: `mkdir -p ~/.ssh && chmod 700 ~/.ssh`, then paste the line at the end of `~/.ssh/authorized_keys` with an editor.
4. `chmod 600 ~/.ssh/authorized_keys`

### The agent: type the passphrase once

The **agent** is a small program on your laptop that holds your unlocked keys in memory. `ssh` asks it to sign. It never gives a key away.

```console
$ eval "$(ssh-agent -s)"
Agent pid 3984
$ ssh-add ~/.ssh/id_ed25519
Identity added: /home/mia/.ssh/id_ed25519 (mia@laptop)
$ ssh-add -l
256 SHA256:Dzl8ybqC9vxwdHkFBhSOS2YfYnL81EEv9Xg0OaXiZPc mia@laptop (ED25519)
```

| Command | Effect |
| --- | --- |
| `eval "$(ssh-agent -s)"` | Start an agent. It prints two variables, and `eval` sets them in your shell: `SSH_AUTH_SOCK` (the socket) and `SSH_AGENT_PID`. A desktop usually did this already |
| `ssh-add FILE` | Add a key |
| `ssh-add -t 1h FILE` | Add it, and forget it after one hour |
| `ssh-add -c FILE` | Ask me each time the key is used |
| `ssh-add -l` | List the keys |
| `ssh-add -d FILE`, `ssh-add -D` | Remove one, remove all |

**Agent forwarding** (`ssh -A`) lets the server use the agent on your laptop, so that you can go on from there to a third machine. The danger: while you are connected, **root on that server can use your keys too**. Use a jump host instead (see below).

**The agent is gone in tmux.** You log in with agent forwarding, and work in tmux. Tomorrow, you log in again and go back to the old session. There, `SSH_AUTH_SOCK` still points to the door of yesterday, which no longer exists. Open a new window in tmux: new windows get the new value.

### Is it the right server? known_hosts

```scene
title Three possible reasons for the large warning
y laptop 0,1 "You" "old note"
a tool 100,0 "Reinstalled" "harmless"
b server 100,1 "Other machine" "same address"
c bad 100,2 "Attacker" "in the middle"
y>a "?" green
y>b "?" orange
y>c "?" red
```

You called the second café from the hotel. "Did anybody do something with the server?" "Oh yes, the supplier was here yesterday. They installed it again." That explains a new key. But is it **this** key? You let them read out the fingerprint on the console, and compare it with yours. It is the same. Only now do you delete the old line. This is the whole difference.

At the first connection, SSH cannot know the server. It asks:

```console
$ ssh student@127.0.0.3
The authenticity of host '127.0.0.3 (127.0.0.3)' can't be established.
ED25519 key fingerprint is: SHA256:ObnZP79P7swznxwQ4p2yTShmRoahMPB4IXpmKlJHt9s
This key is not known by any other names.
Are you sure you want to continue connecting (yes/no/[fingerprint])?
```

Most people type `yes` without looking. Do it properly: get the fingerprint another way, for example from the console of the machine:

```bash
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Compare, or paste the correct fingerprint in place of `yes`. Then `ssh` compares for you.

The key is saved in `~/.ssh/known_hosts`. On Ubuntu the host names are hashed:

```text
|1|25FP1ZCJoAs1mnrqwjAC725wSUY=|KUD5/DQOUbpD38xOpMD/Kb++PsU= ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAA...
```

`|1|` means "hashed", then come a random value and the hash of the name, and then the key. A thief of this file does not see which servers you use. To find or remove an entry, use the tool:

```bash
ssh-keygen -F HOST       # find
ssh-keygen -R HOST       # remove
```

**If the key changed later**, SSH refuses with `REMOTE HOST IDENTIFICATION HAS CHANGED!` and `Host key verification failed.` There are three possible reasons:

1. The server was installed again.
2. Another machine now has this address.
3. Someone is in the middle and catches your connection.

Find out which one it is **before** you run `ssh-keygen -R`.

For many servers, `ssh-keyscan HOST` prints the host keys, and you can put them into `/etc/ssh/ssh_known_hosts` for all users. But `ssh-keyscan` does not check anything. Compare the fingerprints first, or use certificates.

**Who may read the host keys?** The private ones, `/etc/ssh/ssh_host_*_key`, belong to root and have mode 600. (Some versions of Red Hat use 640 with a special group.) The `.pub` files are for everybody.

**Copied machines have the same identity.** If you copy a virtual machine, the copy has the same host keys. Nobody can tell the two apart, and a key stolen from one is good for the other. In the copy:

```bash
sudo rm /etc/ssh/ssh_host_*
sudo ssh-keygen -A              # creates all missing host keys
sudo systemctl restart ssh
```

Better: delete them in the template, before you copy. On Ubuntu, `sudo dpkg-reconfigure openssh-server` creates new ones too.

**Change a host key without frightening everybody.** Add the new key as a second `HostKey` beside the old one. Clients with `UpdateHostKeys yes` learn it at their next login. After some weeks, remove the old one.

**Two ports of one address are two servers.** For another port, the entry looks like this: `[web1.example.com]:2222`. So both have their own key, and there is no warning.

### The client configuration

Without a configuration, you type `ssh -i ~/.ssh/work -p 2222 -J bastion.example.com deploy@10.0.5.7`. With one, you type `ssh app-1`.

`ssh` takes each setting from the first of these places that has it:

1. Options on the command line, also in the form `-o Name=value`
2. `~/.ssh/config`
3. `/etc/ssh/ssh_config`, with the files in `ssh_config.d`

```text
# ~/.ssh/config
Host bastion
    HostName bastion.example.com
    User mia

Host app-*
    User deploy
    ProxyJump bastion
    IdentityFile ~/.ssh/work
    IdentitiesOnly yes

Host app-1
    HostName 10.0.5.7

Host *
    ServerAliveInterval 30
    AddKeysToAgent yes
```

1. `Host` begins a block. It holds for the names **that you type**, and `*` stands for any text.
2. `ssh app-1` matches three blocks: `app-*`, `app-1` and `*`. All of them apply.
3. If two blocks set the same thing, **the first one wins**. So write special blocks first and `Host *` last. This is the opposite of what most people expect. One important exception is `IdentityFile`: the keys of **all** fitting blocks are collected and tried one after the other. With `IdentitiesOnly yes`, ssh offers only these and not everything from the agent. `ssh -G app-1` shows what remains in the end.

| Setting | Meaning |
| --- | --- |
| `HostName` | The real name or address |
| `User`, `Port` | |
| `IdentityFile` | Which private key |
| `IdentitiesOnly yes` | Offer only this key, and not all keys of the agent |
| `ProxyJump` | Go through this host |
| `ForwardAgent` | Agent forwarding. Leave it at `no` |
| `LocalForward 5432 db:5432` | The same as `-L`, see below. Also `RemoteForward` and `DynamicForward` |
| `ServerAliveInterval 30` | Send a small sign of life after 30 quiet seconds. This helps when a firewall ends quiet connections |
| `ServerAliveCountMax 3` | Give up after this many without an answer |
| `ConnectTimeout 5` | Seconds to wait for the connection |
| `StrictHostKeyChecking` | `ask`: ask for new hosts (default). `accept-new`: save new keys without a question, and refuse changed ones. `yes`: only known hosts. `no`: no protection |
| `UserKnownHostsFile` | Another file for the host keys |
| `BatchMode yes` | Never ask anything. For scripts, so that they do not hang |
| `RequestTTY` | Whether you get a terminal. The same as `-t` and `-T` |
| `SendEnv`, `SetEnv` | Send variables. The server must allow them |
| `ControlMaster`, `ControlPath`, `ControlPersist` | Reuse one connection, see below |
| `LogLevel` | `VERBOSE`, `DEBUG`: like `-v` |
| `Include FILE` | Read another file |

Which settings are really used for a host? Ask. Nothing is connected:

```bash
ssh -G app-1 | grep -E '^(user|hostname|port|identityfile|proxyjump) '
```

**A very old device.** A switch from 2012 says `no matching host key type found. Their offer: ssh-rsa`. The old signature is switched off today, because it is weak. Allow it for this **one** device, never for all:

```text
Host oldswitch
    HostName 10.0.5.9
    HostKeyAlgorithms +ssh-rsa
    PubkeyAcceptedAlgorithms +ssh-rsa
```

`+` means "in addition to the normal list". The second line is needed when you log in with an RSA key, and the old server knows only signatures with SHA-1. (`ssh-rsa` is the name of this old **signature**, not of the kind of the key. RSA keys themselves still work everywhere, with the newer signatures `rsa-sha2-256` and `rsa-sha2-512`. The best way out is always an update of the old side.)

**Which user name?** If you type only `ssh app-1`, `ssh` takes the name that you have on **your own** machine. You are `anna` at home, and the server knows only `deploy`? Then you get `Permission denied`, although the key is right. There are three ways to say another name: `ssh deploy@app-1`, `ssh -l deploy app-1`, or `User deploy` in `~/.ssh/config`. `ssh -G app-1 | grep '^user '` shows which one it would use.

### The server configuration

The server reads `/etc/ssh/sshd_config`. On Ubuntu its first active line is `Include /etc/ssh/sshd_config.d/*.conf`. Here, too, **the first value wins**. So your own files win over the main file, and among your files the one with the lowest name wins.

A cloud image already contains one, and many people are surprised by it:

```console
$ sudo cat /etc/ssh/sshd_config.d/60-cloudimg-settings.conf
PasswordAuthentication no
```

A file `99-mine.conf` with `PasswordAuthentication yes` therefore has no effect. Name yours `10-mine.conf`.

```text
# /etc/ssh/sshd_config.d/10-hardening.conf
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
AllowGroups ssh-users
MaxAuthTries 3
X11Forwarding no
```

Four tables follow, to look things up. For the beginning, five settings are enough: `PermitRootLogin`, `PasswordAuthentication`, `AllowGroups`, `MaxAuthTries` and `LogLevel`. If you know them, jump to the [next part](#limit-a-single-key).

**Who may log in, and how:**

| Setting | Default on Ubuntu | Meaning |
| --- | --- | --- |
| `PermitRootLogin` | `prohibit-password` | Root may log in with a key only. `no` is better: log in as yourself and use `sudo` |
| `PasswordAuthentication` | `yes`, but `no` in cloud images | Switch it off when all users have keys |
| `KbdInteractiveAuthentication` | `no` | The second way to ask for a password. Needed for codes from a phone |
| `PubkeyAuthentication` | `yes` | |
| `AuthenticationMethods` | `any` | Ask for several: `publickey,keyboard-interactive` needs a key **and** a code. See [the steps](#a-key-and-a-code-from-the-phone) |
| `AllowUsers`, `AllowGroups` | Everybody | Only these. Then nobody else can log in |
| `DenyUsers`, `DenyGroups` | Nobody | They are checked first |
| `AuthorizedKeysFile` | `.ssh/authorized_keys` | Where the keys are |
| `TrustedUserCAKeys`, `RevokedKeys` | None | For certificates, see below |
| `StrictModes` | `yes` | Refuse key files that others could change |
| `UsePAM` | `yes` | Use PAM for accounts and sessions. PAM is the part of Linux that checks passwords and opens sessions for all programs. The [hardening page](/linux/26-hardening/) explains it |

**Limits against attackers and dead connections:**

| Setting | Default | Meaning |
| --- | --- | --- |
| `MaxAuthTries` | 6 | Failed tries for one connection. Each offered key counts |
| `LoginGraceTime` | 120 | Seconds until the login must be complete |
| `MaxStartups` | `10:30:100` | Connections that are not logged in yet. From 10 on, refuse 30% of new ones, rising to all at 100 |
| `MaxSessions` | 10 | Sessions in one connection |
| `PerSourcePenalties` | On | Addresses that fail again and again must wait. This is built in since OpenSSH 9.8 |
| `ClientAliveInterval` | 0 | Ask a quiet client for a sign of life after so many seconds. 0 is never |
| `ClientAliveCountMax` | 3 | End the connection after this many without an answer |

**What is allowed after the login:**

| Setting | Default | Meaning |
| --- | --- | --- |
| `AllowTcpForwarding` | `yes` | `-L`, `-R` and `-D` |
| `PermitOpen` | `any` | Which targets `-L` may reach |
| `GatewayPorts` | `no` | `-R` listens only on localhost |
| `AllowAgentForwarding` | `yes` | |
| `X11Forwarding` | `yes` on Ubuntu | Windows of graphical programs. Not needed on a server |
| `DisableForwarding` | `no` | `yes` switches off all kinds of forwarding |
| `ForceCommand` | None | Always run this command |
| `ChrootDirectory` | None | Lock the user into a directory |
| `AcceptEnv` | `LANG LC_* COLORTERM NO_COLOR` | Which variables the client may send |
| `Subsystem sftp` | `sftp-server` | The program for file transfer |

**The service:**

| Setting | Default | Meaning |
| --- | --- | --- |
| `Port`, `ListenAddress` | 22, all addresses | Where it listens. See the note about `ssh.socket` |
| `HostKey` | Three files | RSA, ECDSA and Ed25519 |
| `Ciphers`, `MACs`, `KexAlgorithms` | Modern lists | Change them only if a rule forces you. `-NAME` removes one, `+NAME` adds one |
| `LogLevel` | `INFO` | `VERBOSE` also logs the fingerprints of refused keys |
| `UseDNS` | `no` | Look up the name of the client. Can make the login slow |
| `Banner` | None | A text before the login |

**`Match` blocks** change settings for some connections. Everything after `Match` belongs to it, up to the next `Match` or the end of the file. So put them last:

```text
Match User backup Address 192.0.2.0/24
    PermitTTY no
    ForceCommand /usr/local/bin/backup
```

**Check and apply:**

```bash
sudo sshd -t                                                   # errors? No output means correct
sudo sshd -T | grep -iE 'permitroot|passwordauth|allowgroups'  # the settings in use
sudo sshd -T -C user=backup,host=x,addr=192.0.2.7              # the same, with the Match blocks for this client
sudo systemctl reload ssh
```

**The safe order for each change:**

1. Keep your session open. A reload does not end it.
2. `sudo sshd -t`.
3. Reload.
4. Test a **new** login in a second terminal.
5. Only then close the first.

**Changing the port on Ubuntu.** Here systemd opens the port in `ssh.socket`, and `sshd` gets it from there:

```console
$ systemctl status ssh.socket
     Active: active (running) since Wed 2026-12-23 02:02:05 UTC; 15min ago
   Triggers: ● ssh.service
     Listen: 0.0.0.0:22 (Stream)
             [::]:22 (Stream)
```

systemd creates these `Listen` lines from `Port` in `sshd_config`. After a change you need `sudo systemctl daemon-reload` and `sudo systemctl restart ssh.socket`. A reload of `ssh` alone is not enough. Remember the firewall. On Red Hat, SELinux also has a list of ports for SSH. With another port, `sshd` cannot start and says `Permission denied`, although it is root. Add your port to the list first: `sudo semanage port -a -t ssh_port_t -p tcp 2222`. The [SELinux page](/linux/14-mandatory-access/) explains the command.

**The name of the service.** On Ubuntu and Debian it is `ssh`, and on Red Hat it is `sshd`. So there, type `sudo systemctl reload sshd` and `journalctl -u sshd`.

**`PermitRootLogin` has three common values:**

| Value | Root may log in |
| --- | --- |
| `yes` | With everything, also with a password. Never do this |
| `prohibit-password` | Only without a password, so with a key |
| `no` | Not at all |

**Comma or space?** In `AuthenticationMethods`, a comma means **and**, and a space means **or**. `publickey,password publickey,keyboard-interactive` is: a key and a password, **or** a key and a code.

**Keys from one central place.** With many servers, nobody wants to edit `authorized_keys` on each. `AuthorizedKeysCommand` names a program that prints the keys of a user, for example from the directory of the company. If somebody leaves, you remove the key in one place. The program must belong to root, nobody else may write to it, and it runs as the user in `AuthorizedKeysCommandUser`.

**`AllowTcpForwarding no` is no wall.** It only stops the forwarding of `sshd` itself. Whoever has a shell can start another program that does the same. To really stop tunnels, take away the shell and filter outgoing connections in the firewall.

**The algorithms on Red Hat** are set for the whole system, for SSH, TLS and others together:

```bash
update-crypto-policies --show
sudo update-crypto-policies --set DEFAULT:NO-SHA1   # useful on version 8. From 9 on, DEFAULT already refuses SHA-1 signatures. Restart the machine after it
```

Change them here, and not with `Ciphers` in `sshd_config`.

**Watch one login very closely.** Start a second server in the foreground, on another port:

```bash
sudo /usr/sbin/sshd -d -p 2222
```

Now connect with `ssh -p 2222`. The server prints every step, serves this one connection, and ends. (It runs without the limits of the real service, so an error of SELinux can be missing here.)

**Windows of a remote program: X11.** If the server has `X11Forwarding yes`, `ssh -X HOST` shows the window of a graphical program on your own screen.

**The lines with `#` are not useless.** In the original `sshd_config` you find lines such as:

```text
#Port 22
#PermitRootLogin prohibit-password
#PasswordAuthentication yes
```

They show the **built-in** values. These are in force as long as nobody sets something else. Remove the `#` only when you want to change the value. A file in `sshd_config.d` may already have set it, so ask `sudo sshd -T`.

**A text before or after the login?** `Banner /etc/issue.net` shows a text **before** the user has proved who they are. Here you put the legal notice. The *message of the day* (motd) comes **after** a good login.

**The three texts at a login:**

| File | Who sees it, and when |
| --- | --- |
| `/etc/issue` | Everybody at the local console, before the login. `\n` becomes the name of the machine, and `\l` the terminal |
| `/etc/issue.net` | People who come over SSH, before the login. Only if `Banner /etc/issue.net` is set |
| `/etc/motd` | After the login. Ubuntu also runs the scripts in `/etc/update-motd.d` and shows their output. `sudo chmod -x` on one of them switches it off |

A typical notice for the first two: `Only for authorized users. All access is logged.` Do not write the version of the system there. This helps only attackers.

**Windows from far away: three words about X11.** With `ssh -X`, the program runs on the server and draws on **your** screen. The variable `DISPLAY` tells it where: `:0` is the first screen of this machine, and `localhost:10.0` is the tunnel that SSH made. `cannot open display` usually means that `DISPLAY` is empty: you connected without `-X`, the server has `X11Forwarding no` (as in our example of a safe configuration above), or the package `xauth` is missing on the server. `xauth` keeps the secret word for the screen, in `~/.Xauthority`. An old guide says `xhost +`? Do not do it: this lets **everybody** draw on your screen and read your keys. (An even older way was XDMCP, a login screen over the network without encryption.)

**Keys in one central place.** `AuthorizedKeysFile /etc/ssh/keys/%u` means: one file for each user, in a directory that belongs to root. (`%u` is the name of the user.) Then nobody can add a key secretly, also not an attacker who has taken over the account. `~/.ssh/authorized_keys` no longer counts, and `ssh-copy-id` has no effect.

**So copy the keys first, or you lock yourself out.** For each user:

```bash
sudo install -d -m 755 /etc/ssh/keys
sudo install -m 644 ~anna/.ssh/authorized_keys /etc/ssh/keys/anna
```

`install` copies a file and sets its mode in one step, and `-d` makes a directory. The mode must be 644, because sshd reads the file with the rights of the user. Then `sudo sshd -t`, reload, and test a **new** login while the old one stays open.

This also solves another problem. If a home directory is **encrypted** and opens only at the login, sshd cannot read the keys in it before the login. So logging in with a key fails, except when you are already logged in somewhere else.

**One more value for `PermitRootLogin`:** `forced-commands-only`. root may then log in only with a key that has a fixed command (`command="..."`), for example for a backup.

**An old client needs SHA-1?** Do not switch it on for everybody. Write `PubkeyAcceptedAlgorithms +ssh-rsa` into a `Match` block for this one user or address.

### Limit a single key

In `authorized_keys`, options can stand in front of a key:

```text
restrict,command="/usr/local/bin/backup",from="192.0.2.0/24" ssh-ed25519 AAAA... backup
```

| Option | Effect |
| --- | --- |
| `restrict` | Switch off everything extra: terminal and all kinds of forwarding |
| `command="..."` | Run only this, whatever the client asks for |
| `from="..."` | Accept the key only from these addresses |
| `expiry-time="20270101"` | The key ends on this date |
| `pty`, `port-forwarding` | After `restrict`: allow this one again |

What the client wanted is in the variable `SSH_ORIGINAL_COMMAND`. Here is a key with `command="echo you asked for: $SSH_ORIGINAL_COMMAND"`:

```console
$ ssh -i b student@127.0.0.1 rm -rf something
you asked for: rm -rf something
```

Nothing was deleted. The command of the client was only text.

**A key only for a tunnel.** `permitopen` limits the targets of `-L` for this key:

```text
restrict,port-forwarding,permitopen="db.internal:5432",command="/usr/sbin/nologin" ssh-ed25519 AAAA... reports
```

With this key, `-L` reaches only the database, and there is no shell. But `port-forwarding` allows `-R` too. To forbid that, write `AllowTcpForwarding local` for this user in a `Match` block of `sshd_config` (or limit it with `permitlisten=`).

### Jump hosts

```scene
title One visible door for a whole house
l laptop 0,0.6 "Laptop" "has the key"
b shield 45,0.6 "Bastion" "public"
s server 100,0 "Server 1" "hidden"
t server 100,1.3 "Server 2" "hidden"
l -- b
b -- s
b -- t
l>b>s "encrypted all the way" green
```

Most servers have no public address. You reach them through one machine, the **bastion** or jump host.

```bash
ssh -J mia@bastion.example.com deploy@10.0.5.7
```

1. Your laptop connects to the bastion.
2. The bastion opens a plain TCP connection to `10.0.5.7`, port 22.
3. Through this pipe, your laptop makes a **second, complete SSH connection** to the target.

The bastion sees only encrypted data, and your key stays on the laptop. That is why it is safer than `ssh -A`. Several hosts are possible: `-J first,second`.

### Port forwarding

```scene
title -L: a tunnel to the database that nobody can see
l laptop 0,0.6 "Laptop" "localhost:9000"
s server 55,0.6 "beans" "SSH"
d db 100,0.6 "Database" "127.0.0.1:5432"
l == s
s -- d
step The database listens only inside beans. From outside, you cannot reach it. | | hi d
step You open a tunnel: `ssh -L 9000:localhost:5432 beans`. | l>s "tunnel" green | hi l,s
step Your program talks to port 9000 on your **own** laptop. SSH carries it to the other end. | l>s>d "query" blue | hi d
```

A forwarded port is a tunnel. You put something in at one end, and it comes out at the other.

**`-L`, local: reach something over there.** A database listens only inside the company network:

```bash
ssh -N -L 9000:db.internal:5432 bastion
```

| Part | Meaning |
| --- | --- |
| `-L` | The entrance is on **my** side |
| `9000` | Port on my laptop |
| `db.internal:5432` | The target, **as the bastion sees it**. So `localhost` here would mean the bastion itself |
| `-N` | No remote command, only the tunnel |

Now `psql -h localhost -p 9000` talks to the database.

**`-R`, remote: let them reach something here.** `ssh -N -R 8080:localhost:3000 host` opens port 8080 **on the server**, and it leads to port 3000 on your laptop. It listens only on the server's localhost, unless `GatewayPorts` allows more.

**`-D`, dynamic.** `ssh -N -D 1080 host` starts a **SOCKS proxy** on your laptop: a helper that takes the requests of your browser and sends them on through SSH. A browser that uses it reaches everything that `host` can reach.

`-f` sends `ssh` to the background after the login. `-o ExitOnForwardFailure=yes` ends it if the port is already in use. Without it, you get a connection with no tunnel.

Forwarding goes around firewalls. This is useful for you, and also for attackers. So switch it off on servers that do not need it.

**Who looks up the name?** With `ssh -D 1080 HOST` you have a proxy. `curl --socks5 localhost:1080 http://intranet/` asks **your own** name server for `intranet`. It does not know the name, and now it knows what you were looking for. With `--socks5-hostname`, the far end looks it up.

**To a socket file instead of a port.** A database often listens only on a Unix socket. `ssh -N -L 3307:/run/mysqld/mysqld.sock db2` connects your port 3307 to it. Your user on `db2` needs the right to write to the socket.

### Copying files

| Tool | Good for |
| --- | --- |
| `scp file host:/path/` | One file, quickly. `-r` for directories, `-P` (capital letter) for the port |
| `sftp host` | Looking around and copying: `ls`, `cd`, `get`, `put`, `bye` |
| `rsync -av dir/ host:/path/` | Many files. It sends only differences and can continue later |

For `rsync`: `-a` keeps modes, times and links, `-v` prints names, `-n` only shows what it would do, and `--delete` removes files at the target that no longer exist here. **The slash matters:** `dir/` copies the contents, and `dir` copies the directory itself. Always try `--delete` with `-n` first.

**`cd` or `lcd`?** In `sftp`, `cd`, `pwd` and `ls` work on the server. With an `l` in front (*local*), `lcd`, `lpwd` and `lls` work on your side.

**`subsystem request failed on channel 0`.** Modern `scp` uses the protocol of `sftp`. If the line `Subsystem sftp ...` is missing in `sshd_config`, it fails. `scp -O` uses the old protocol.

**`rsync` with another port or key** gets its SSH options as one text: `rsync -a -e 'ssh -p 2222 -i /root/.ssh/bk_key' /srv/data/ bk@backup1:/srv/data/`.

**`ssh` in a loop** eats the list that the loop reads. Use `ssh -n`: [here is why](/linux/01-shell/#read-a-file-line-by-line).

**A colon in the file name.** `scp report-10:30.txt host:` thinks that `report-10` is a machine. Everything before the first colon is a host name for `scp`. Put a slash before it: `scp ./report-10:30.txt host:`.

**And the old FTP?** FTP and SFTP have only the letters in common. Classic FTP sends the password and the data as readable text. It uses port 21, and more connections for the data. SFTP runs inside SSH, over port 22, and everything is encrypted.

**A command in the background, and `ssh` does not come back.** `ssh web1 'prog &'` waits, because the program still holds the output of the connection. Redirect all three channels:

```bash
ssh web1 'nohup prog > prog.log 2>&1 < /dev/null &'
```

A systemd service is better for everything that must run longer.

**FTP hangs at the list, although the login works.** You still meet FTP, the old way to copy files. The login goes over port 21. But for each list and each file, the server names a second, random port (*passive mode*), and the firewall blocks it. If the connection is encrypted (FTPS), the firewall cannot read along and help. So set a fixed range in the server, for example `pasv_min_port=40000` and `pasv_max_port=40100` in vsftpd, and open it. Or use SFTP, which needs only port 22.

### Certificates for many people and servers

```bars
title 30 people and 300 servers. How many lines must somebody look after?
With plain keys | 100 | 9000 | red
With a certificate authority | 4 | 300, one per server | green
```

With plain keys, 30 people and 300 servers mean 9000 entries, and each must be removed when somebody leaves. It is like giving everybody a copy of 300 keys.

A **certificate** is like a visitor badge with an end time, signed by the reception. The doors do not know the visitors. They only know the signature of the reception:

1. You create one more key pair, the **certificate authority** (CA).
2. The CA signs a person's public key, with the allowed user name and an end time.
3. Each server trusts the CA with one line in its configuration. Then it lets in everybody who shows a valid badge.

```console
$ ssh-keygen -t ed25519 -f ca
$ ssh-keygen -s ca -I mia -n student -V +8h k.pub
Signed user key k-cert.pub: id "mia" serial 0 for student valid from 2026-12-23T02:17:00 to 2026-12-23T10:18:06
$ ssh-keygen -L -f k-cert.pub
        Type: ssh-ed25519-cert-v01@openssh.com user certificate
        Public key: ED25519-CERT SHA256:Dzl8ybqC9vxwdHkFBhSOS2YfYnL81EEv9Xg0OaXiZPc
        Signing CA: ED25519 SHA256:DRukm0twn7O7NtPgHv1uO/wO39g9Aicq60HailnRQLU (using ssh-ed25519)
        Key ID: "mia"
        Serial: 0
        Valid: from 2026-12-23T02:17:00 to 2026-12-23T10:18:06
        Principals:
                student
        Critical Options: (none)
        Extensions:
                permit-X11-forwarding
                permit-agent-forwarding
                permit-port-forwarding
                permit-pty
                permit-user-rc
```

| Option or line | Meaning |
| --- | --- |
| `-s ca` | Sign with this CA key |
| `-I mia`, `Key ID` | A name for the server's log, so you know who logged in |
| `-n student`, `Principals` | The user names on the server that this certificate is good for |
| `-V +8h`, `Valid` | From when until when. It ends by itself |
| `Serial` | A number (`-z`), for blocking a single certificate |
| `Critical Options` | Limits such as `force-command` or `source-address` |
| `Extensions` | What is allowed after the login |

**Now use it.** On each server, copy the **public** key of the CA (never the private one), and name it in the configuration:

```bash
sudo cp ca.pub /etc/ssh/user_ca.pub
echo 'TrustedUserCAKeys /etc/ssh/user_ca.pub' | sudo tee /etc/ssh/sshd_config.d/60-ca.conf
sudo sshd -t && sudo systemctl reload ssh
```

On your own machine, `k-cert.pub` must lie beside the private key `k`. ssh finds it by its name: the name of the key plus `-cert.pub`. We logged in to a server that had never seen this key, and its log says:

```console
$ ssh -i k student@localhost 'echo logged in'
logged in
$ sudo journalctl _COMM=sshd-session -g 'Accepted.*CERT' -n 1 -o cat
Accepted publickey for student from 127.0.0.1 port 60348 ssh2: ED25519-CERT SHA256:hwTZXS9Wk0lN... ID mia (serial 1) CA ED25519 SHA256:up2SfK4kIsEx...
```

`ID mia` is the name that you gave with `-I`. (`serial 1` is there because we added `-z 1` when we signed.) So the log shows **who** it was, although many people use the same account. This also shows why the ID should be the name of a person.

**Block a certificate before its end,** for example because a laptop was stolen. The server needs a file with blocked certificates, a **KRL** (key revocation list):

```bash
sudo ssh-keygen -k -f /etc/ssh/revoked -s ca.pub k-cert.pub       # create the list with this certificate
echo 'RevokedKeys /etc/ssh/revoked' | sudo tee -a /etc/ssh/sshd_config.d/60-ca.conf
sudo sshd -t && sudo systemctl reload ssh
```

`-k` writes such a list, and `-u` in addition adds to an existing one. `-s ca.pub` names the CA of the certificate. Now the login fails with `Permission denied (publickey)`, and the log of the server says `Authentication key ED25519-CERT ... revoked by file /etc/ssh/revoked`. Test a file with `sudo ssh-keygen -Q -f /etc/ssh/revoked k-cert.pub`. It answers `REVOKED`.

:::caution
If the file in `RevokedKeys` does not exist or cannot be read, sshd refuses **all** keys. So create the file first.
:::

**Certificates for servers.** The same trick works in the other direction. The CA signs the host key of each server, and the client trusts the CA. Then nobody has to answer the question about an unknown fingerprint again:

```bash
# with the CA: -h means a host certificate, -n are the names of the server
ssh-keygen -s ca -h -I web1 -n web1.example.com -V +52w ssh_host_ed25519_key.pub
# on the server: put the new file beside the host key, and name it
echo 'HostCertificate /etc/ssh/ssh_host_ed25519_key-cert.pub' | sudo tee /etc/ssh/sshd_config.d/61-hostcert.conf
# on each client: one line in ~/.ssh/known_hosts or /etc/ssh/ssh_known_hosts
@cert-authority *.example.com ssh-ed25519 AAAAC3Nza...
```

The last line contains `@cert-authority`, the names for which this CA counts, and the content of `ca.pub`. `ssh -v` then says `Host 'web1.example.com' is known and matches the ED25519-CERT host certificate`. Use a separate CA for servers and for people, so that a stolen one does less harm.

**Another name in the certificate.** Normally, the name in the certificate (the *principal*) must be the name of the account. With `AuthorizedPrincipalsFile /etc/ssh/auth_principals/%u`, each account has its own list. If the file `auth_principals/deploy` holds the line `web-team`, everybody whose certificate says `web-team` may log in as `deploy`.

### A key and a code from the phone

A stolen laptop with a key is not enough if the server also asks for a code. An app on your phone shows a new code every 30 seconds. The phone and the server know the same secret and the time, so both can calculate the code. No network is needed for this. (Any app for "TOTP" works.) We set it up like this:

**1. Install the module, and create the secret** as the user who will log in, without `sudo`:

```bash
sudo apt install libpam-google-authenticator
google-authenticator -t -d -f -r 3 -R 30 -w 3
```

It shows a square picture (QR code). Scan it with the app. It also prints some **emergency codes**. Each works once. Write them down on paper. `-t` means codes by time, `-d` that no code works twice, `-f` writes the file `~/.google_authenticator` without a question, `-r 3 -R 30` allows 3 attempts in 30 seconds, and `-w 3` accepts the code before and after the current one, in case a clock is a little wrong.

**2. Let PAM ask for the code.** In `/etc/pam.d/sshd`, put a `#` before `@include common-auth`, and add one line. Without the `#`, it would ask for the password as well:

```text
#@include common-auth
auth required pam_google_authenticator.so
```

**3. Tell sshd to ask for both:**

```text
# /etc/ssh/sshd_config.d/10-2fa.conf
KbdInteractiveAuthentication yes
AuthenticationMethods publickey,keyboard-interactive
```

**4. Test it in a second window.** Keep the first session open, or you may lock yourself out. `sudo sshd -t && sudo systemctl reload ssh`, then log in with `-v`:

```text
Authenticated using "publickey" with partial success.
(student@127.0.0.1) Verification code:
Authenticated to 127.0.0.1 ([127.0.0.1]:22) using "keyboard-interactive".
```

"Partial success" means: the key was right, but this is only the first half. Users without the file `~/.google_authenticator` can no longer log in, so every user must do step 1 first. Programs such as backups cannot type a code. Give them an exception with a `Match User backup` block and `AuthenticationMethods publickey`.

### One connection for many commands

Steps 3 to 7 cost time at each login. With **multiplexing**, the first connection stays open, and the next ones are only new channels in it:

```text
Host *.example.com
    ControlMaster auto
    ControlPath ~/.ssh/cm-%C
    ControlPersist 10m
```

| Setting | Meaning |
| --- | --- |
| `ControlMaster auto` | Use an open connection, or make this one the first |
| `ControlPath` | The socket file for it. `%C` is a short unique name for each target |
| `ControlPersist 10m` | Keep it open for 10 minutes after the last use |

On our slow test machine, the first login took 6.8 seconds and the second 0.3. Ansible and Git become much faster. `ssh -O check HOST` shows if a connection is open, and `ssh -O exit HOST` closes it. Close it after you were added to a group on the server, because the old login does not know the new group.

### Users who may only copy files

```story
The bakery wants to send its price list every morning. Automatically, onto beans.
"We only need an account," writes the baker in a mail. "With root, please, then there are no problems."
You give them a room with one single door, one single shelf, and no window. They can put files on the shelf. That is all. They have not noticed until today.
```

A partner must send you files, but must not get a shell:

```text
# /etc/ssh/sshd_config.d/50-sftp.conf
Match Group sftp-only
    ChrootDirectory /srv/sftp/%u
    ForceCommand internal-sftp
    AllowTcpForwarding no
    X11Forwarding no
```

1. `Match Group` applies the lines below only to this group.
2. `ChrootDirectory` locks the user into this directory. `%u` is the user name.
3. `ForceCommand internal-sftp` starts only the file transfer, whatever the client asks for. It is a part of sshd, so the locked directory needs no programs.

The directory `/srv/sftp/NAME` and all directories above it must belong to root, and nobody else may write there. Otherwise, the
login ends at once, and the log says `bad ownership or modes for chroot directory`. Create a directory below it, for example
`upload`, that belongs to the user.

**All steps in order,** for a user `partner`. They worked like this on our machine:

```bash
sudo groupadd sftp-only
sudo useradd -m -G sftp-only -s /usr/sbin/nologin partner
sudo install -d -o root    -g root    -m 755 /srv/sftp/partner          # the locked directory
sudo install -d -o partner -g partner -m 750 /srv/sftp/partner/upload   # the place to write
sudo install -d -o partner -g partner -m 700 /home/partner/.ssh
sudo install -o partner -g partner -m 600 partner.pub /home/partner/.ssh/authorized_keys
sudo sshd -t && sudo systemctl reload ssh
```

`install -d` creates a directory with owner, group and mode in one step. Without `-d`, it copies a file in the same way. The key stays in the normal home directory, because sshd reads it **before** it locks the user in.

Test both sides, what must work and what must not:

```console
$ ssh partner@localhost id
This service allows sftp connections only.
$ sftp partner@localhost
sftp> put /etc/hostname upload/x
sftp> ls /
/upload
```

The partner sees `/upload` directly below `/`. The rest of the server does not exist for this user.

**Why must root own the jail?** In the `chroot`, the directory looks like `/`. If the user could write there, they could create their own `etc` and `lib` in it. A program with more rights could then trust these files, and the user would be out. So sshd refuses the login if anybody except root may write to the top directory.

**Two useful options of the SFTP server.** Write them on the line `Subsystem sftp ...` or behind `ForceCommand internal-sftp`:

| Option | Meaning |
| --- | --- |
| `-l INFO` | Write each opened, renamed and deleted file into the log. (`VERBOSE` says more) |
| `-u 0002` | The umask for uploaded files. It only stops the server from taking away the write right of the group. It **adds** nothing |

Most clients send the mode of the local file. We uploaded a file with 644 with this option, and it still had 644. So for a shared directory, run `chmod 664 FILE` before the upload, or `chmod` in `sftp` after it.

**Nothing in the log from a locked directory?** With `ChrootDirectory`, the server cannot reach the socket `/dev/log` of the system. It needs one of its own inside: make the directory `dev` there as root, and let rsyslog open a socket in it: `input(type="imuxsock" Socket="/srv/sftp/partner/dev/log")`. *We did not run this.*

Then test with `sudo sshd -t`, and reload the service.

### A session that hangs

If the network breaks, the terminal freezes. `ssh` itself listens for keys that follow Enter and `~`:

| Keys | Effect |
| --- | --- |
| Enter `~` `.` | End the connection now |
| Enter `~` `#` | List forwarded ports |
| Enter `~` `?` | Help |

**Why does Ctrl+C not help?** Your client does not handle it. It sends it to the other side as a normal sign, and nothing gets there any more. Only Enter, `~`, `.` is read on your own side.

### Read the error message

| Message | How far did it get? | Look at |
| --- | --- | --- |
| `Could not resolve hostname` | Before step 1 | The name, DNS, `HostName` |
| `Connection timed out` | Step 1 | Firewall, wrong address, machine is off |
| `Connection refused` | Step 1 | The machine answers, but nothing listens: sshd is not running, or the port is wrong |
| `kex_exchange_identification: Connection closed` or `reset by peer` | Step 2 | `MaxStartups`, `PerSourcePenalties`, fail2ban, or not an SSH server |
| `no matching ... method found` | Step 3 | Very old software on one side |
| `Host key verification failed` | Step 5 | `known_hosts` |
| `Permission denied (publickey)` | Step 7 | Key, user name, modes, access rules. The words in brackets are the methods that the server allows |
| `Too many authentication failures` | Step 7 | The agent offered too many keys |
| Login works, then the connection closes at once | Step 8 | The user's shell is `nologin`, `ForceCommand`, a full disk, or a chroot with wrong modes |

**Too many authentication failures.** We put seven keys into the agent, and none of them was the right one:

```console
$ ssh student@127.0.0.1
Received disconnect from 127.0.0.1 port 22:2: Too many authentication failures
$ sudo journalctl -u ssh -n 2
sshd-session[4012]: error: maximum authentication attempts exceeded for student from 127.0.0.1 port 48908 ssh2 [preauth]
sshd-session[4012]: Disconnecting authenticating user student 127.0.0.1 port 48908: Too many authentication failures [preauth]
```

The server stops at `MaxAuthTries`, here 6, before it sees the right key. The cure is `IdentitiesOnly yes` together with `IdentityFile`. `[preauth]` in the log means "before the login was complete".

**The login takes 20 seconds.** Run `ssh -vvv host` and look after which line it waits. Usual causes are a slow name lookup on the server, a slow PAM module, for example a company directory that does not answer, or a slow `~/.bashrc`.

A good login looks like this in the server's log. Note the fingerprint: it tells you **which** key was used.

```text
sshd-session[4115]: Accepted publickey for student from 127.0.0.1 port 51676 ssh2: ED25519 SHA256:Dzl8ybqC9vxwdHkFBhSOS2YfYnL81EEv9Xg0OaXiZPc
```

## Worked example

**Problem:** `Permission denied (publickey)`.

The client is told very little, on purpose, because it could be an attacker. Work through the steps.

1. **How far did it get?** To step 7. So network, server and host key are fine.
2. **What did the client offer?**

   ```bash
   ssh -v deploy@host 2>&1 | grep -E 'Offering|accepts|continue'
   ```

   - No `Offering` line: the client has no key to show. Check `IdentityFile`, and the mode of the key.
   - `Offering`, but no `Server accepts key`: the server refuses it. Go to 3.
   - `Server accepts key`, and then an error: the client cannot sign. Often the passphrase is wrong, or the private and public files do not belong together.

3. **Only the server knows why.** On the server, through another way in:

   ```bash
   sudo journalctl -u ssh -n 20
   ```

   | Log text | Cause |
   | --- | --- |
   | `bad ownership or modes for directory /home/deploy` | Someone else could write to the home directory |
   | `not allowed because not listed in AllowUsers` | A rule in the server configuration |
   | `Invalid user` | No such account. A spelling mistake? |
   | Nothing about the key | It is not in `authorized_keys`, or that file belongs to another user |

4. **Compare the key itself.** `ssh-keygen -lf` on the client's `.pub` file and `sudo ssh-keygen -lf /home/deploy/.ssh/authorized_keys` on the server print fingerprints. One of the lines on the server must be the same.
5. **Compare the settings in use:** `sudo sshd -T -C user=deploy,host=x,addr=CLIENT-IP | grep -iE 'allow|pubkey|authorizedkeysfile'`.

## Demo lab

Files are in
[`labs/linux/12-ssh`](https://github.com/prasaisushant/learn/tree/main/labs/linux/12-ssh).
A second SSH server on port 2200 is used, so you cannot lock yourself out.

1. `sudo ./setup.sh`.
2. `ssh -i ~/.ssh/lab_ed25519 -p 2200 deploy@127.0.0.1 'whoami; hostname'`. Expected: `deploy` and your host name.
3. Repeat with `-v`. Find one line for each of the steps 1 to 8 above: the connection, the remote version, the chosen `kex` methods, the server host key, `NEWKEYS`, the offered key, the line that begins with "Authenticated to", and the exit status.
4. Forward a port, then check it:

   ```console
   $ ssh -i ~/.ssh/lab_ed25519 -p 2200 -f -N -L 9000:127.0.0.1:22 deploy@127.0.0.1
   $ ss -tln | grep 9000
   ```

   Expected: a listener on `127.0.0.1:9000`. Stop it with `pkill -f 9000:127`.
5. Write a `Host lab` block in `~/.ssh/config`, and log in with `ssh lab`.
6. See which value wins: `ssh -G lab | grep -E '^(user|port|hostname) '`. Then add `Host *` with `User nobody` **above** your block and run it again. Expected: `user nobody`, because the first value wins. Move it below, and `user deploy` is back.
7. `sudo ./teardown.sh`, and remove your `Host lab` block.

## Exercises

**Recall**

1. What does the host key prove, and what does your key prove?
2. Which mode must a private key have?
3. In `ssh_config`, does the first or the last matching value win?

**Apply**

4. Reach a database on `db.internal:5432`, visible only from `bastion`, from your laptop.
5. Create a key that can only run one backup command.
6. Print the settings that sshd really uses.

**Troubleshoot**

7. "Too many authentication failures", although your key is correct. Why?
8. Login works but takes 20 seconds. What do you check?
9. After you rebuilt a server, SSH shows a scary warning. What do you do?

**Design**

10. How would you give 30 engineers access to 300 servers?
11. How do you remove access quickly when a laptop is stolen?
12. Is moving SSH to another port a security measure?

<details>
<summary>Solutions</summary>

1. The host key proves the server's identity. Your key proves yours.
2. 600. SSH refuses a private key that others can read.
3. The first.
4. `ssh -N -L 5432:db.internal:5432 bastion`, then connect to `localhost:5432`.
5. An `authorized_keys` line with `restrict,command="..."`.
6. `sudo sshd -T`. Add `-C user=NAME,host=HOST,addr=ADDR` to test `Match` blocks.
7. The agent offers many keys, and the server stops at `MaxAuthTries`. Set `IdentitiesOnly yes` with the right `IdentityFile`.
8. Slow name lookups on the server, a slow PAM module or an unreachable directory service, or a slow profile script. `ssh -vvv` shows where it waits.
9. Check that the rebuild explains it, compare the new fingerprint through the console, then `ssh-keygen -R HOST`.
10. Short-lived SSH certificates signed by a certificate authority and tied to single sign-on, through a bastion that keeps logs. Copying 30 keys to 300 servers does not scale.
11. With certificates: block the account and let them expire, or publish a revocation list. With plain keys: remove the key everywhere through configuration management.
12. It reduces noise in the logs. It does not stop a targeted attacker. Keys, limited exposure and updates do the real work.

</details>

## Break-fix scenario

Time limit: 15 minutes. Run `sudo ./break.sh` after `sudo ./setup.sh`.

**What the user reports:** "I can't log in as deploy on port 2200 any more.
Permission denied (publickey). My key hasn't changed."

There are two faults. The log is in `sudo journalctl -u lab-sshd`, and the
configuration is `/etc/ssh/lab_sshd_config`. The command that starts the server
again is at the end of `setup.sh`.

<details>
<summary>Solution</summary>

1. The log says that user deploy is not allowed because it is not listed in `AllowUsers`. The configuration ends with `AllowUsers admin`. Add `deploy` or remove the line, check with `sudo sshd -t -f /etc/ssh/lab_sshd_config`, and start the server again with `sudo systemctl restart lab-sshd`.
2. The next attempt logs `bad ownership or modes for directory /home/deploy`. The home directory is group-writable (775). Fix it with `sudo chmod 750 /home/deploy`. sshd reads this at each login, so no restart is needed.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? In which order do these happen?
- You log in, encryption starts, the server shows its key
+ The server shows its key, encryption starts, you log in
- Encryption starts, you log in, the server shows its key
! So your password never travels unencrypted, and never goes to an unknown server.

? Is your private key sent to the server when you log in?
- Yes, encrypted
+ No
! The client sends the public key and a signature.

? Type the command that checks the server configuration for errors.
= sshd -t
! Always run it before you restart the SSH server.

? What does `ssh -L 8080:web:80 server` do?
+ Your local port 8080 leads to `web:80` through the server
- Port 8080 on the server leads to your port 80
- It logs in to `web` on port 8080
! `-R` is the other direction.

? A home directory is writable for its group, and the key login fails. Why?
- The key is too short
+ sshd refuses it, because others could replace `authorized_keys`
- The group has no shell
! This check is called `StrictModes`.

? What is the safest way through a bastion host?
- `ssh -A`
+ `ProxyJump`
- Copying your private key to the bastion
! The bastion never gets access to your agent or your key.

? What happens to open sessions when you reload sshd?
- They end
+ They stay open
! Keep one open while you test a change, as a way back.

? A key is refused. Where is the real reason?
- In the output of the client
+ In the log of the server
- In `known_hosts`
! `sudo journalctl -u ssh`. The client only learns "Permission denied".

? `sshd_config.d/10-a.conf` says `PasswordAuthentication no`, and `99-b.conf` says `yes`. What applies?
+ `no`, because the first value wins
- `yes`, because the last value wins
- The server does not start
! `sudo sshd -T` shows the result.

? Which key type is a good default today? Type its name.
~ ed25519
~ ssh-ed25519
! The keys are short, fast and secure.
```

## Common mistakes

- **Testing a new configuration by closing the only session.**
- **`StrictHostKeyChecking no` everywhere.** It turns off the protection against a fake server.
- **One shared key for a whole team.** You cannot see who logged in, or remove one person.
- **Editing the main file while a drop-in overrides it.**

## In production

- **Containers:** do not run sshd inside. Use `docker exec` or `kubectl exec`.
- **Kubernetes:** `kubectl debug node/NAME` often replaces SSH to nodes.
- **Cloud:** session managers (AWS Systems Manager, Azure Bastion, Google IAP) give access without opening port 22.

## Oral questions

1. *What happens during an SSH login?* Strong answer: versions and methods, key exchange, host key check, encryption, user authentication, channels. ([The protocol, step by step](#the-protocol-step-by-step))
2. *How do you harden sshd without locking yourself out?* Strong answer: open session, syntax check, effective configuration, second login, console as a fallback. ([The server configuration](#the-server-configuration))
3. *Explain agent forwarding and its risk.* Strong answer: the socket on the remote host, root can use it, ProxyJump instead. ([The agent](#the-agent-type-the-passphrase-once), [Jump hosts](#jump-hosts))
4. *Your key is refused. Go.* Strong answer: client `-v`, server log, permissions, access lists, right user. ([Worked example](#worked-example))
5. *Keys or certificates?* Strong answer: distribution, expiry, revocation, audit. ([Certificates](#certificates-for-many-people-and-servers))

## Cheat sheet

| Task | Command |
| --- | --- |
| Debug the client | `ssh -v HOST` |
| The three levels of detail | `ssh -v`, `-vv`, `-vvv` |
| Final client settings | `ssh -G HOST` |
| Final server settings | `sudo sshd -T` |
| Check, then apply | `sudo sshd -t && sudo systemctl reload ssh` |
| Settings for one client, with `Match` | `sudo sshd -T -C user=U,host=H,addr=IP` |
| Fingerprint of a key | `ssh-keygen -lf FILE` |
| Through a jump host | `ssh -J bastion user@target` |
| Forward a port | `ssh -N -L 9000:target:80 host` |
| Forget an old host key | `ssh-keygen -R HOST` |
| End a frozen session | Enter, then `~.` |
| Keys in the agent | `ssh-add -l` |

Modes: `~/.ssh` 700, private key 600, `authorized_keys` 600, home not writable by others.

## Primary sources

- [`ssh(1)`](https://man.openbsd.org/ssh), [`ssh_config(5)`](https://man.openbsd.org/ssh_config), [`sshd_config(5)`](https://man.openbsd.org/sshd_config), [`sshd(8)`](https://man.openbsd.org/sshd): includes the `authorized_keys` format
- [RFC 4251: SSH architecture](https://www.rfc-editor.org/rfc/rfc4251), [RFC 4254: channels](https://www.rfc-editor.org/rfc/rfc4254)
- [RFC 4252: SSH authentication protocol](https://www.rfc-editor.org/rfc/rfc4252), [RFC 4253: transport layer](https://www.rfc-editor.org/rfc/rfc4253)
- [Ubuntu Server documentation: OpenSSH](https://documentation.ubuntu.com/server/how-to/security/openssh-server/)

```next
You prove who you are without ever showing your secret, and you no longer click away a warning in capital letters.
You are so happy with your safe door that you also want to lock the others. From the hotel, you type one line for the firewall. Enter. The window freezes. **You have locked yourself out.** 900 kilometres from the café.
/linux/13-firewalls/ | Firewalls
```
