---
title: SSH and remote access
description: How SSH proves who both sides are, how to configure keys and jump hosts, and how to fix a login that fails.
sidebar:
  order: 12
---

*Tested on Ubuntu 26.04.1 LTS, OpenSSH 10.2p1.*

## Why this matters

An engineer hardens a server: password login off, root login off, one allowed
group. They restart SSH and close the terminal. Nobody is in the allowed group,
and the server has no console. A syntax check and one open session would have saved
the machine.

## Objectives

After this page you can:

- explain what host keys and user keys each prove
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

### Files

| File | Side | Purpose |
| --- | --- | --- |
| `~/.ssh/id_ed25519` | Client | Your private key. Mode 600 |
| `~/.ssh/id_ed25519.pub` | Client | Your public key. Safe to share |
| `~/.ssh/known_hosts` | Client | Host keys you have accepted |
| `~/.ssh/config` | Client | Settings for each host |
| `~/.ssh/authorized_keys` | Server | Public keys that may log in as this user |
| `/etc/ssh/ssh_host_*_key` | Server | The server's identity |
| `/etc/ssh/sshd_config`, `sshd_config.d/*.conf` | Server | Server settings |

### Keys

```bash
ssh-keygen -t ed25519 -C "you@laptop"        # create, with a passphrase
ssh-copy-id -i ~/.ssh/id_ed25519.pub user@host
ssh-keygen -lf ~/.ssh/id_ed25519.pub         # show the fingerprint
```

`-t` is the type and `-C` a comment. Use a passphrase, and let `ssh-agent` hold the
unlocked key: `ssh-add ~/.ssh/id_ed25519`.

An entry in `authorized_keys` can be limited:

```text
restrict,command="/usr/local/bin/backup",from="192.0.2.0/24" ssh-ed25519 AAAA... backup
```

`restrict` turns off forwarding and terminals. `command` is the only thing that
this key can run.

### Host keys and the warning

On the first connection you see a fingerprint. Compare it with one you got another
way, such as the console, where `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`
prints it.

If the key changes later, SSH refuses with "REMOTE HOST IDENTIFICATION HAS
CHANGED". The server was reinstalled, the address was reused, or someone is in the
middle. Find out which before you run `ssh-keygen -R HOST` to forget the old key.

### Client configuration

```text
Host bastion
    HostName bastion.example.com
    User student
    IdentityFile ~/.ssh/id_ed25519

Host app-*
    User deploy
    ProxyJump bastion
    IdentitiesOnly yes
```

`ssh app-1` now goes through the bastion. For each setting the **first** match wins,
so put special hosts above general ones. `ssh -G app-1` prints the result.

`ProxyJump` is safer than agent forwarding (`-A`). With `-A`, root on the jump host
can use your keys while you are connected.

### Port forwarding

| Option | Effect |
| --- | --- |
| `-L 9000:db:5432 host` | Port 9000 here leads to `db:5432` as seen from `host` |
| `-R 8080:localhost:3000 host` | Port 8080 on `host` leads to port 3000 here |
| `-D 1080 host` | A SOCKS proxy through `host` |

Add `-N` for no remote command and `-f` for the background. Forwarded ports listen
on localhost unless you ask for more.

### Server settings that matter

```text
# /etc/ssh/sshd_config.d/10-hardening.conf
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
AllowGroups ssh-users
MaxAuthTries 3
```

In `sshd_config` the first value found wins too. Ubuntu includes `sshd_config.d` at
the top of the file, so a drop-in beats the main file, and among drop-ins the lowest
name wins. A cloud image can already contain a file there, so check the final
result:

```bash
sudo sshd -t                     # syntax check, silent when correct
sudo sshd -T | grep -iE 'permitroot|passwordauth|allowgroups'
```

On Ubuntu the service may be started by `ssh.socket`. Then a changed `Port` also
needs `sudo systemctl daemon-reload` and `sudo systemctl restart ssh.socket`.

**Safe order for any change:** keep a session open, run `sshd -t`, reload, test a new
login in a second terminal, and only then close the first. A reload does not end
existing sessions.

### Copying files

`scp file host:/path/` and `rsync -av dir/ host:/path/` both use SSH. `rsync` sends
only differences. A trailing `/` on the source copies the contents and not the
directory itself.

### Slow logins, too many keys

- **"Too many authentication failures".** The agent offers all its keys, one after the other. The server counts each as a try and stops at `MaxAuthTries`. Tell the client to use only one: `IdentitiesOnly yes` together with `IdentityFile`.
- **The login takes 20 seconds.** `ssh -vvv host` prints each step, and you see where it waits. Usual causes are a slow name lookup on the server, a slow PAM module (PAM is the part of Linux that checks logins), or a slow profile script.
- **Settings for one user.** `sudo sshd -T` prints the settings in use. With `-C user=NAME,host=HOST,addr=ADDR`, it also applies the `Match` blocks for that connection.

### Certificates for many people and servers

With plain keys, 30 people and 300 servers mean 9000 entries, and each must be removed when somebody
leaves. An SSH **certificate** solves this:

1. You create one extra key pair, the certificate authority (CA).
2. The CA signs a person's public key, with the allowed user name and an expiry time.
3. Each server trusts the CA with one line, `TrustedUserCAKeys`, and needs no list of people.

```bash
ssh-keygen -t ed25519 -f ca                               # the CA
ssh-keygen -s ca -I mia -n deploy -V +8h id_ed25519.pub   # sign for 8 hours
ssh-keygen -L -f id_ed25519-cert.pub                      # show the certificate
```

`-I` is a name for the logs, `-n` the user name on the server, and `-V` how long it is valid. After 8
hours the access ends by itself. To block one earlier, list it in a file and point the server to it
with `RevokedKeys`.

### One connection for many commands

Each `ssh` needs a new login. With **multiplexing**, the first connection stays open, and the others use it:

```text
Host *.example.com
    ControlMaster auto
    ControlPath ~/.ssh/cm-%C
    ControlPersist 10m
```

`%C` is a short unique name for each target. `ssh -O check HOST` shows if a master runs, and `ssh -O exit HOST` ends it. On our slow
test machine, the first login took 6.8 seconds, and the second one 0.3. This makes Ansible and Git much faster. After you were added to a new group on the server, end the master first, because the old login does not
know the group.

### Users who may only copy files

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
3. `ForceCommand` starts only the file transfer, whatever the client asks for.

The directory `/srv/sftp/NAME` and all directories above it must belong to root, and nobody else may write there. Otherwise, the
login ends at once, and the log says `bad ownership or modes for chroot directory`. Create a directory below it, for example
`upload`, that belongs to the user.

## Worked example

**Problem:** `Permission denied (publickey)`.

The client is told very little, on purpose. Start with what it offered:

```bash
ssh -v deploy@host
```

Look for "Offering public key" and "Server accepts key". If your key is not
offered, the client is the problem: wrong `IdentityFile`, or no key at all.

If it is offered and refused, only the server knows why:

```bash
sudo journalctl -u ssh -n 20
```

Typical reasons there:

| Log text | Cause |
| --- | --- |
| `bad ownership or modes for directory /home/deploy` | Someone else could write to the home directory, so the key file is not trusted |
| `not allowed because not listed in AllowUsers` | A server access rule |
| `Invalid user` | No such account |
| Nothing about the key | It is not in `authorized_keys`, or that is another user's file |

## Demo lab

Files are in
[`labs/linux/12-ssh`](https://github.com/prasaisushant/learn/tree/main/labs/linux/12-ssh).
A second SSH server on port 2200 is used, so you cannot lock yourself out.

1. `sudo ./setup.sh`.
2. `ssh -i ~/.ssh/lab_ed25519 -p 2200 deploy@127.0.0.1 'whoami; hostname'`. Expected: `deploy` and your host name.
3. Repeat with `-v`. Find the offered key and the line that begins with "Authenticated to".
4. Forward a port, then check it:

   ```console
   $ ssh -i ~/.ssh/lab_ed25519 -p 2200 -f -N -L 9000:127.0.0.1:22 deploy@127.0.0.1
   $ ss -tln | grep 9000
   ```

   Expected: a listener on `127.0.0.1:9000`. Stop it with `pkill -f 9000:127`.
5. Write a `Host lab` block in `~/.ssh/config`, and log in with `ssh lab`.
6. `sudo ./teardown.sh`, and remove your `Host lab` block.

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

1. The log says that user deploy is not allowed because it is not listed in `AllowUsers`. The configuration ends with `AllowUsers admin`. Add `deploy` or remove the line, check with `sudo sshd -t -f /etc/ssh/lab_sshd_config`, and restart `lab-sshd`.
2. The next attempt logs `bad ownership or modes for directory /home/deploy`. The home directory is group-writable (775). Fix it with `sudo chmod 750 /home/deploy`. sshd reads this at each login, so no restart is needed.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? Which file on the server lists the keys that may log in as a user?
- `~/.ssh/known_hosts`
+ `~/.ssh/authorized_keys`
- `~/.ssh/id_ed25519`
- `/etc/ssh/ssh_config`
! It is in the home directory of the user on the server.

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

? What does `ssh-keygen -R host` do?
- Creates a new key for the host
- Deletes your key on the host
+ Removes the host's key from `known_hosts`
! Use it when a server was really rebuilt.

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

1. *What happens during an SSH login?* Strong answer: key exchange, host key check, encryption, user authentication, session.
2. *How do you harden sshd without locking yourself out?* Strong answer: open session, syntax check, effective configuration, second login, console as a fallback.
3. *Explain agent forwarding and its risk.* Strong answer: the socket on the remote host, root can use it, ProxyJump instead.
4. *Your key is refused. Go.* Strong answer: client `-v`, server log, permissions, access lists, right user.
5. *Keys or certificates?* Strong answer: distribution, expiry, revocation, audit.

## Cheat sheet

| Task | Command |
| --- | --- |
| Debug the client | `ssh -v HOST` |
| Final client settings | `ssh -G HOST` |
| Final server settings | `sudo sshd -T` |
| Check, then apply | `sudo sshd -t && sudo systemctl reload ssh` |
| Fingerprint of a key | `ssh-keygen -lf FILE` |
| Through a jump host | `ssh -J bastion user@target` |
| Forward a port | `ssh -N -L 9000:target:80 host` |
| Keys in the agent | `ssh-add -l` |

Modes: `~/.ssh` 700, private key 600, `authorized_keys` 600, home not writable by others.

## Primary sources

- [`ssh(1)`](https://man.openbsd.org/ssh), [`ssh_config(5)`](https://man.openbsd.org/ssh_config), [`sshd_config(5)`](https://man.openbsd.org/sshd_config), [`sshd(8)`](https://man.openbsd.org/sshd): includes the `authorized_keys` format
- [RFC 4252: SSH authentication protocol](https://www.rfc-editor.org/rfc/rfc4252), [RFC 4253: transport layer](https://www.rfc-editor.org/rfc/rfc4253)
- [Ubuntu Server documentation: OpenSSH](https://documentation.ubuntu.com/server/how-to/security/openssh-server/)
