---
title: Interview questions
description: Linux interview questions from basic to advanced, each with a short answer, the details, and the question that often comes next.
sidebar:
  label: Interview questions
  order: 100
---

*For Ubuntu 26.04 LTS, with the differences of Red Hat where they matter. Everything here is taught on the lesson pages, and each answer has a link to its lesson.*

These are 118 questions that people ask in interviews for work with Linux servers. The answers are closed, so that you can try first.

```cards
person | 1. Say it aloud | Read the question, and answer as if somebody sat in front of you. Knowing it and saying it are two different things
eye | 2. Compare | Open the block. "Short answer" is what you can say in 30 seconds
book | 3. Go deeper | Read the details, and open the lesson if something is new
clock | 4. Come back | Mark the questions that you missed, and try them again after some days
```

**What does a good answer look like?** First one clear sentence that answers the question. Then how you would check it, with the command. Then one trap or one experience. And then stop talking, and let the other person ask.

```story
"The load is 50 and the CPU is idle. What is going on?" asks the woman at the table.
One person says: "I would restart the server."
The next one says: "Then many processes wait, probably for a disk. I would look for state D with `ps`, and ask what they wait for."
Both know Linux. Only one of them has shown it.
```

| Topic | Questions | Basic | Intermediate | Advanced |
| --- | --- | --- | --- | --- |
| [Command line and shell](#command-line-and-shell) | 12 | 5 | 6 | 1 |
| [Files, users and permissions](#files-users-and-permissions) | 12 | 5 | 5 | 2 |
| [Packages](#packages) | 7 | 2 | 4 | 1 |
| [Processes and signals](#processes-and-signals) | 11 | 3 | 6 | 2 |
| [systemd, logs and jobs](#systemd-logs-and-jobs) | 9 | 2 | 6 | 1 |
| [Storage and boot](#storage-and-boot) | 12 | 2 | 7 | 3 |
| [Networking and SSH](#networking-and-ssh) | 12 | 3 | 7 | 2 |
| [Security](#security) | 9 | 2 | 5 | 2 |
| [Memory, containers and internals](#memory-containers-and-internals) | 10 | 3 | 5 | 2 |
| [Performance and tracing](#performance-and-tracing) | 7 | 1 | 4 | 2 |
| [Scenarios: what do you do?](#scenarios-what-do-you-do) | 12 | 2 | 6 | 4 |
| [How you work](#how-you-work) | 5 | 0 | 4 | 1 |

After the questions, go on with the [interview tasks](/linux/96-interview-tasks/). There, you repair and build things yourself.

## Command line and shell

<details>
<summary><strong>Basic</strong> · What is the difference between the kernel, an operating system and a distribution?</summary>

**Short answer.** The kernel is the one program that controls the hardware and shares it between all other programs. An operating system is the kernel plus the basic tools that make the machine usable. A distribution, such as Ubuntu or Red Hat, is a complete operating system that somebody has put together, tested, and supplies with updates.

**Go deeper.** Only the kernel may touch the hardware. All other programs ask it through system calls. Two distributions can use nearly the same kernel and still differ in the package manager, the default settings and the length of the support. See [What is the kernel?](/linux/28-what-is-linux/#what-is-the-kernel).

**They may ask next.** *Which version do you put on a server?* An LTS version, because it gets security updates for years and changes little.

</details>

<details>
<summary><strong>Basic</strong> · What happens when you type <code>ls -l</code> and press Enter?</summary>

**Short answer.** The shell splits the line into words, replaces variables and wildcards, and looks for the program `ls` in the directories of `PATH`. Then it starts a copy of itself (`fork`), and the copy turns into `ls` (`exec`). The shell waits until `ls` ends, and keeps its exit code in `$?`.

**Go deeper.** `ls` asks the kernel for the entries of the directory and for the data of each file (`stat`), and writes the text to its standard output. Before the search in `PATH`, the shell looks for aliases, functions and built-in commands. `type ls` shows what it has found. See [The whole way of one command](/linux/21-how-linux-works/#the-whole-way-of-one-command).

**They may ask next.** *Why is `cd` built into the shell?* A child process can change only its own directory. So a separate program `cd` would change nothing for the shell.

</details>

<details>
<summary><strong>Basic</strong> · Explain <code>&gt;</code>, <code>&gt;&gt;</code>, <code>2&gt;</code> and <code>2&gt;&amp;1</code>.</summary>

**Short answer.** Each program has three streams: input (0), output (1) and errors (2). `>` writes the output into a file and replaces the old content. `>>` appends. `2>` does this with the errors. `2>&1` sends the errors to the same place where the output goes at this moment.

**Go deeper.** The order matters. `cmd > all.log 2>&1` puts both into the file. `cmd 2>&1 > out.log` sends the errors to the terminal, because at that moment the output still went there. See [Streams](/linux/01-shell/#streams-redirection-and-pipes).

**They may ask next.** *Why does `sudo echo x > /etc/file` fail?* The redirection is done by your own shell, without the rights of root. Use `echo x | sudo tee /etc/file`.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between single and double quotes?</summary>

**Short answer.** In single quotes, everything is plain text. In double quotes, the shell still replaces `$variables` and `$(commands)`, but it does not split the result into words and does not use wildcards.

**Go deeper.** The rule for daily work: always write `"$file"` with double quotes. Without them, a name such as `my photo.jpg` becomes two words, and `rm $file` deletes the wrong things. See [Quoting](/linux/01-shell/#quoting).

**They may ask next.** *What does an empty variable do in `rm -rf $DIR/`?* It becomes `rm -rf /`. Use `"${DIR:?}/"`: the shell stops if the variable is empty.

</details>

<details>
<summary><strong>Basic</strong> · What does an exit code tell you?</summary>

**Short answer.** It is a number from 0 to 255 that a program leaves behind when it ends. 0 means success, everything else is a kind of failure. `echo $?` shows the last one.

**Go deeper.** Two numbers come from the shell: 127 is "command not found", and 126 "found, but I may not execute it". Numbers above 128 usually mean a signal: 130 is Ctrl+C (128 + 2), 137 is SIGKILL (128 + 9), and 143 is SIGTERM (128 + 15). See [Exit codes](/linux/01-shell/#exit-codes).

**They may ask next.** *What is the exit code of a pipe?* That of the last command, unless `set -o pipefail` is on.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>set -euo pipefail</code> do, and where are its limits?</summary>

**Short answer.** `-e` ends the script at the first command that fails. `-u` makes an unknown variable an error. `pipefail` makes a pipe fail when any part of it fails. Together, they stop a script before it works on with wrong data.

**Go deeper.** The limits: `-e` does not count for commands in a condition (`if cmd`, `cmd || ...`). A failure inside `$(...)` can also be hidden, for example in `local x=$(cmd)`. So a good script still checks its important steps itself, and cleans up with `trap`. See [A safe start for scripts](/linux/01-shell/#a-safe-start-for-scripts).

**They may ask next.** *How do you find a fault in a script that you did not write?* `bash -n` checks the grammar, `bash -x` shows each line with the real values, and `shellcheck` finds typical mistakes.

</details>

<details>
<summary><strong>Intermediate</strong> · A script works in your terminal, but not in cron. Why?</summary>

**Short answer.** The environment is different. cron does not read your `~/.bashrc`, has a very short `PATH`, starts in your home directory, and has no terminal. It may also run as another user.

**Go deeper.** Write full paths, set `PATH` at the top of the script, and collect the output: `cmd >> /var/log/x.log 2>&1`. To test it as cron sees it: `env -i HOME=$HOME PATH=/usr/bin:/bin sh -c 'your command'`. In a crontab, a `%` has a special meaning and needs a backslash. See [cron](/linux/08-logs/#cron).

**They may ask next.** *How do you know that a job did not run at all?* Not from its own log. Something outside must miss it, for example a monitoring that waits for a sign of life after each success.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you find the ten largest files below <code>/var</code>?</summary>

**Short answer.** `sudo find /var -xdev -type f -printf '%s %p\n' | sort -rn | head`. `find` prints the size and the name of each file, `sort -rn` puts the largest numbers first, and `head` shows ten lines.

**Go deeper.** `-xdev` stays on one filesystem. For directories instead of files: `sudo du -xh --max-depth=2 /var | sort -rh | head`. The option `-h` of `sort` understands sizes such as `2G`. See [find](/linux/19-text-tools/#find-which-files).

**They may ask next.** *And if `df` shows much more than `du`?* Then a deleted file is probably still open: `sudo lsof +L1`.

</details>

<details>
<summary><strong>Intermediate</strong> · From an access log, print the five addresses with the most requests.</summary>

**Short answer.** `awk '{print $1}' access.log | sort | uniq -c | sort -rn | head -5`. `awk` takes the first column, `sort` brings equal lines together, `uniq -c` counts them, and the second `sort` puts the largest count first.

**Go deeper.** `uniq` compares only lines that are next to each other. That is why the first `sort` is needed. `awk` can also do all of it: `awk '{n[$1]++} END {for (a in n) print n[a], a}'`. See [sort, uniq, cut](/linux/19-text-tools/#sort-uniq-cut-tr-wc).

**They may ask next.** *Only the requests with status 500?* `awk '$9 == 500 {print $1}'` in the usual format of nginx.

</details>

<details>
<summary><strong>Intermediate</strong> · Why do you write <code>find ... -print0 | xargs -0</code>?</summary>

**Short answer.** A file name may contain spaces and even a line break. Normally, `xargs` splits its input there and gets wrong names. `-print0` ends each name with a zero byte, and `-0` splits only at this byte. A zero byte can never be part of a name.

**Go deeper.** `find ... -exec cmd {} +` does the same without `xargs`. With `rm`, wrong names are not a small problem, so run the command with `echo` in front first. See [xargs](/linux/19-text-tools/#xargs-from-a-list-to-a-command).

**They may ask next.** *What does `+` change against `\;`?* `+` gives many names to one start of the command. `\;` starts it once for each file, which is much slower.

</details>

<details>
<summary><strong>Intermediate</strong> · Your SSH connection breaks during a long update. What happens to it?</summary>

**Short answer.** The terminal disappears, and the programs in it get the signal SIGHUP, which ends most of them. A package update that is cut off can leave packages half installed. So start long work in `tmux`, where it lives on without your connection.

**Go deeper.** After the new login, `tmux attach` brings you back. If it has already happened: look whether `apt` or `dpkg` still runs, and then repair with `sudo dpkg --configure -a`. `apt` on Ubuntu protects itself partly, but do not count on it. See [Keep work alive](/linux/22-terminal/#keep-work-alive-without-the-connection).

**They may ask next.** *And with a command that already runs?* Ctrl+Z, `bg`, and then `disown -h`: now the shell does not pass SIGHUP on to it. But its terminal disappears. The output is lost, and many programs end at their next output, because it gives an error.

</details>

<details>
<summary><strong>Advanced</strong> · When do you stop using a shell script and take a real programming language?</summary>

**Short answer.** When it needs data structures, real error handling, tests, or more than about a hundred lines. The shell is excellent for connecting programs. It is weak at everything that needs more than text and exit codes.

**Go deeper.** Typical signs: you parse JSON with `sed`, you need arrays inside arrays, you must repeat failed network requests, or nobody dares to change the script any more. A script that only starts five commands in a row stays a shell script.

**They may ask next.** *How do you make a shell script safe to run twice?* Check the state before each step, for example `mkdir -p`, `grep -q ... || echo ... >>`, and write files completely before you move them to their place.

</details>


## Files, users and permissions

<details>
<summary><strong>Basic</strong> · What is an inode?</summary>

**Short answer.** The record that the filesystem keeps for each file: type, owner, permissions, size, times, and where the data lies. The name is **not** in it. The name is an entry in a directory that points to the number of the inode.

**Go deeper.** So one file can have several names (hard links). `ls -i` shows the number, and `stat` shows the whole record. A filesystem can run out of inodes while there is still space, for example with millions of tiny files. `df -i` shows this. See [What an inode is](/linux/02-files/#what-an-inode-is).

**They may ask next.** *What is the error message then?* The same as with a full disk: `No space left on device`.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between a hard link and a symbolic link?</summary>

**Short answer.** A hard link is a second name for the same inode. A symbolic link is a small file of its own that contains a path. If you delete the original name, the hard link still works, and the symbolic link points to nothing.

**Go deeper.** A hard link works only inside one filesystem, and not for directories. A symbolic link can point everywhere. For switching between versions of a program, take a symbolic link, because it can point to a directory and can be replaced in one step. See [Hard links and symbolic links](/linux/02-files/#hard-links-and-symbolic-links).

**They may ask next.** *How do you replace the link without a gap?* Make a new link with another name, then `mv -T new current`. A rename happens completely or not at all.

</details>

<details>
<summary><strong>Basic</strong> · Explain the permissions <code>-rw-r-----  1 root adm</code>.</summary>

**Short answer.** It is a normal file. The owner `root` may read and write. Members of the group `adm` may only read. All others may do nothing. As a number, this is 640.

**Go deeper.** `r` is 4, `w` is 2, `x` is 1, and you add them for each of the three groups of people. The kernel uses only the **first** class that fits: the owner, else the group, else the others. An owner without `r` cannot read, even if the group may. See [Mode bits](/linux/03-permissions/#mode-bits-r-w-x).

**They may ask next.** *What does `x` mean on a directory?* You may go through it and reach the things in it. `r` only lets you list the names.

</details>

<details>
<summary><strong>Basic</strong> · A user cannot read a file. What do you check?</summary>

**Short answer.** First, who the user really is: `id USER`. Then the whole path: `namei -l /path/to/file` shows the permissions of each directory on the way. Each of them needs `x`. Then the file itself, then ACLs with `getfacl`, and at the end SELinux or AppArmor.

**Go deeper.** The quickest test is to do it as the user: `sudo -u USER cat FILE`. A new group membership counts only after a new login. If the modes are right and it still fails, look for denials in the log. See [A user cannot read a file](/linux/03-permissions/#how-linux-decides-in-plain-words).

**They may ask next.** *Why not simply `chmod 777`?* Then everybody and every hacked service may change the file. It also hides the real fault, and some programs, such as SSH, refuse files that are too open.

</details>

<details>
<summary><strong>Basic</strong> · Why can you delete a file that you may not read?</summary>

**Short answer.** Because deleting changes the directory, not the file. You need `w` and `x` on the directory. The permissions of the file itself do not matter.

**Go deeper.** In `/tmp`, everybody may write. So there is the **sticky bit** (the `t` in `drwxrwxrwt`): only the owner of a file, the owner of the directory, or root may delete it. See [Special bits](/linux/03-permissions/#special-bits).

**They may ask next.** *Then why does `rm` sometimes ask?* That is only a kindness of `rm` for files without `w`. The kernel would allow it.

</details>

<details>
<summary><strong>Intermediate</strong> · What does set-UID do, and why is it a risk?</summary>

**Short answer.** A program with this bit runs with the rights of the **owner** of the file, not of the person who starts it. `sudo` needs it, because it must become root. A mistake in such a program is dangerous, because every user can start it and may get root rights.

**Go deeper.** `sudo find / -xdev -perm -4000 -type f` lists those on the root filesystem. Repeat it for each other local filesystem (`findmnt --real` shows them). Compare the list with a fresh system. An editor, an interpreter or `find` itself with this bit gives root to everybody at once. A smaller tool for the same problem is a capability. See [Special bits](/linux/03-permissions/#special-bits).

**They may ask next.** *Does it work for shell scripts?* No. The kernel ignores the bit for scripts, because it could not be done safely.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you give a team a shared directory in which everybody can change everything?</summary>

**Short answer.** Make a group and put the people in it. Give the directory to the group with mode `2770`. The `2` is the set-GID bit, and it makes new files belong to the group of the directory. Then add a default ACL, so that the group may write to new files, whatever the umask of each person is.

**Go deeper.** `sudo chgrp team /srv/team`, `sudo chmod 2770 /srv/team`, `sudo setfacl -d -m g:team:rwX /srv/team`. The default ACL counts only for new files. For what is already there, run once: `sudo chgrp -R team /srv/team`, `sudo setfacl -R -m g:team:rwX /srv/team`, `sudo setfacl -R -d -m g:team:rwX /srv/team` and `sudo find /srv/team -type d -exec chmod g+s {} +`. See [Shared directories](/linux/03-permissions/#shared-directories-and-special-files).

**They may ask next.** *Why does a member still get "Permission denied"?* Usually because they have not logged in again since they came into the group.

</details>

<details>
<summary><strong>Intermediate</strong> · What are capabilities?</summary>

**Short answer.** The power of root, divided into about 40 parts. A program can get one part without the rest. A web server that only needs port 80 gets `CAP_NET_BIND_SERVICE`, and it does not have to run as root.

**Go deeper.** Set it at a file with `setcap cap_net_bind_service=+ep FILE`, or better in the systemd unit with `AmbientCapabilities=`. Some parts, such as `CAP_SYS_ADMIN`, are nearly as strong as root. See [Root and capabilities](/linux/03-permissions/#root-and-capabilities).

**They may ask next.** *How do you see those of a running process?* `getpcaps PID`, or the lines `Cap...` in `/proc/PID/status`.

</details>

<details>
<summary><strong>Intermediate</strong> · <code>umask</code> is 027. Which permissions do new files and directories get?</summary>

**Short answer.** Files get 640, and directories 750. Programs normally ask for 666 for files and 777 for directories, and the umask takes away the bits that are in it.

**Go deeper.** It takes bits away, it does not subtract numbers. That is why a file never gets `x` by itself. The umask belongs to the process. A service gets its own with `UMask=` in the unit. See [umask](/linux/03-permissions/#umask-the-mode-of-new-files).

**They may ask next.** *When does it not count?* When the directory has a default ACL. Then the ACL decides.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you replace a configuration file safely while a service reads it?</summary>

**Short answer.** Write the new content into a temporary file in the **same directory**, set owner and mode, and then rename it over the old one. The rename happens in one step. A reader sees the old file or the new one, never half of one.

**Go deeper.** For data that must survive a power cut, call `fsync` before the rename, or `sync FILE` in the shell. Many editors, such as vim, do the same. `nano`, the default on Ubuntu, writes into the old file directly. A program that keeps the old file open still reads the old inode, so it needs a reload. See [Replace a file safely](/linux/02-files/#replace-a-file-safely).

**They may ask next.** *Why the same directory?* A rename in one step works only inside one filesystem. Between two, `mv` copies and then deletes.

</details>

<details>
<summary><strong>Advanced</strong> · What exactly happens when you run <code>rm</code> on a file that a program still uses?</summary>

**Short answer.** `rm` removes the name from the directory and lowers the count of links in the inode. The data stays until the count is 0 **and** no process has the file open. So the program works on, and the space is not free yet.

**Go deeper.** `sudo lsof +L1` lists such files. The space comes back when the program closes the file, so restart or reload it. If you cannot, empty the file through the kernel: `sudo truncate -s 0 /proc/PID/fd/N`. See [Deleting](/linux/02-files/#deleting-and-why-the-space-does-not-come-back).

**They may ask next.** *Can you get such a file back?* Yes, as long as the process lives: `sudo cp /proc/PID/fd/N /srv/rescued`.

</details>

<details>
<summary><strong>Advanced</strong> · How would you give a colleague the right to restart one service, and nothing else?</summary>

**Short answer.** With one line in a file in `/etc/sudoers.d/`, written with `visudo -f`: `lena ALL=(root) /usr/bin/systemctl restart nginx.service`. The full command stands there, without wildcards.

**Go deeper.** Every word counts. With `systemctl *`, Lena could also start `systemctl edit` and get a root shell. Many programs have such a way out: editors, `less`, `find`, `tar`. `sudo -l -U lena` shows what is allowed in the end. See [More about sudo](/linux/03-permissions/#more-about-sudo).

**They may ask next.** *May Lena also edit the configuration?* Technically yes, with a second rule: `lena ALL=(root) sudoedit /etc/nginx/nginx.conf`. The editor then runs as Lena, and only the finished file is written as root. But name the trap: nginx reads this file as root, and it can load a module of her choice. So whoever may edit it **and** restart nginx is nearly root. It is better if the change goes through Git and a review.

</details>


## Packages

<details>
<summary><strong>Basic</strong> · What is the difference between <code>apt update</code> and <code>apt upgrade</code>?</summary>

**Short answer.** `update` loads the new lists: which packages exist, in which versions. It changes no program. `upgrade` installs the newer versions. Without `update` before it, `upgrade` works with an old list.

**Go deeper.** `apt upgrade` never removes a package. `apt full-upgrade` may do it, if this is needed for the new versions. With `apt list --upgradable`, you can look first. See [Everyday commands](/linux/04-packages/#everyday-commands).

**They may ask next.** *How is it on Red Hat?* `dnf upgrade` loads the lists by itself when they are old. `dnf check-update` only shows.

</details>

<details>
<summary><strong>Basic</strong> · Which package does a file belong to, and which files does a package have?</summary>

**Short answer.** On Ubuntu: `dpkg -S /usr/bin/curl` and `dpkg -L curl`. On Red Hat: `rpm -qf /usr/bin/curl` and `rpm -ql curl`. For a file that is not installed yet: `apt-file search NAME` or `dnf provides '*/NAME'`.

**Go deeper.** This question comes up often in daily work: a program is there, and nobody knows from where. If no package owns it, somebody copied it by hand, for example into `/usr/local/bin`. See [Asking dpkg](/linux/04-packages/#asking-dpkg).

**They may ask next.** *Has somebody changed a file of a package?* `dpkg -V NAME` or `rpm -V NAME`.

</details>

<details>
<summary><strong>Intermediate</strong> · How does the package manager know that a package is genuine?</summary>

**Short answer.** Through signatures. The maker signs the list of the repository, and the list contains the checksum of the next list, down to each single package. Your machine has the public key. If one byte is different, the check fails.

**Go deeper.** On Ubuntu, the signature is on the `InRelease` file, and `Signed-By` says which key counts for which source. On Red Hat, each RPM file is signed itself (`gpgcheck=1`). The connection does not have to be secret for this, but it must not be possible to change something unnoticed. See [Add a source from somebody else](/linux/04-packages/#add-a-source-from-somebody-else).

**They may ask next.** *What do you do with `NO_PUBKEY`?* Get the key from the maker, compare the fingerprint, and never switch the check off.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you keep one package at its version, and how do you go back to an older one?</summary>

**Short answer.** Hold: `sudo apt-mark hold NAME`, or on Red Hat `sudo dnf versionlock add NAME`. Back: `sudo apt install NAME=VERSION`, with a version from `apt list -a NAME`. On Red Hat, `sudo dnf downgrade NAME` or `sudo dnf history undo NUMBER`.

**Go deeper.** A hold also stops security updates for this package. So write down why, and until when. A database often cannot go back, because the new version has already changed its files. See [Go back to an older version](/linux/04-packages/#go-back-to-an-older-version).

**They may ask next.** *Why is a package "kept back"?* Because the new version needs another package installed or removed, or because Ubuntu gives the update to a part of all machines first.

</details>

<details>
<summary><strong>Intermediate</strong> · A security hole in OpenSSL is repaired by an update. Is the server safe after <code>apt upgrade</code>?</summary>

**Short answer.** Not yet. Running programs still have the old library in their memory. They must be started again. `needrestart` shows which ones, and `sudo lsof | grep DEL | grep -E 'libssl|libcrypto'` finds processes with a deleted old library. (Most of OpenSSL is in `libcrypto`, and `sshd` loads only this one.)

**Go deeper.** After an update of the kernel, the machine itself must start again. On Ubuntu, the file `/var/run/reboot-required` says so. Programs with OpenSSL built in (static), and containers, do not get the update at all. They need a new build or a new image. See [Shared libraries](/linux/04-packages/#shared-libraries).

**They may ask next.** *How do you do this on 50 servers?* In groups: first a few, wait and look at the monitoring, and then the others. Take each one out of the load balancer before its restart.

</details>

<details>
<summary><strong>Intermediate</strong> · <code>apt</code> says "Could not get lock". What do you do?</summary>

**Short answer.** I look who holds the lock, and I wait. The message contains the process ID. Mostly it is the automatic update. I do not delete the lock file, because then two programs would write to the same database.

**Go deeper.** `ps -fp PID` and `systemctl status unattended-upgrades` show it. Only if the process is really dead, repair: `sudo dpkg --configure -a`, then `sudo apt install -f`. See [When apt is stuck](/linux/04-packages/#when-apt-is-stuck).

**They may ask next.** *And in a script?* `apt-get -o DPkg::Lock::Timeout=300 install ...` waits up to five minutes by itself.

</details>

<details>
<summary><strong>Advanced</strong> · How do you make sure that 100 servers have the same packages?</summary>

**Short answer.** I do not install by hand. The wanted state stands in a repository, for example as an Ansible playbook, and a tool brings the servers to this state. The packages come from our own copy of the repository, so that all servers see the same versions on the same day.

**Go deeper.** A fixed copy (snapshot) of the repository is tested first and then given to production. An even stronger way is to build one image and replace servers instead of changing them. To compare two machines quickly: `dpkg-query -W -f '${Package} ${Version}\n'` on both, and then `diff`.

**They may ask next.** *What is configuration drift?* Servers that were once equal slowly become different, because somebody repairs something by hand on one of them.

</details>


## Processes and signals

<details>
<summary><strong>Basic</strong> · What is the difference between a program and a process?</summary>

**Short answer.** A program is a file on the disk. A process is a program that runs: with its own memory, a number (PID), an owner and open files. One program can run as many processes at the same time.

**Go deeper.** `ps -ef` shows all processes. Each one has a parent (PPID), so they form a tree, with PID 1 at the top. `/proc/PID` contains everything about one of them. See [Program and process](/linux/05-processes/#program-and-process).

**They may ask next.** *And a thread?* A thread is a second worker inside the same process. Threads share the memory. Processes do not.

</details>

<details>
<summary><strong>Basic</strong> · What does the load average mean?</summary>

**Short answer.** Three numbers: how many tasks were running, waiting for the CPU, or waiting in the uninterruptible state D, as an average of the last 1, 5 and 15 minutes. Compare it with the number of CPUs (`nproc`). A load of 8 is little for 16 CPUs and much for 2.

**Go deeper.** On Linux, tasks that wait for a disk or an NFS server count, too. So a high load does not prove that the CPU is busy. Falling numbers from left to right (12, 6, 3) mean that the trouble has just begun. See [Load average](/linux/05-processes/#load-average-what-it-is).

**They may ask next.** *Load 50, but the CPU is idle?* Then many tasks are in state D. Find them with `ps -eo state,pid,wchan:30,cmd | grep '^D'`, and look at the disk or the network storage.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between SIGTERM and SIGKILL?</summary>

**Short answer.** SIGTERM (15) is a request: "Please end." The program can catch it, finish its work and clean up. SIGKILL (9) goes to the kernel. The process is removed at once and can do nothing any more.

**Go deeper.** So first `kill PID`, wait some seconds, and only then `kill -9 PID`. After a SIGKILL, there may be half-written files, old lock files and lost data. `systemctl stop` does it in exactly this order, with 90 seconds in between by default. See [What systemctl stop does](/linux/06-signals/#what-systemctl-stop-does).

**They may ask next.** *Which two signals can no program catch?* SIGKILL and SIGSTOP.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a zombie process, and is it a problem?</summary>

**Short answer.** A process that has ended, but whose parent has not yet asked for its exit code. It needs no memory and no CPU, only its entry in the process table. One or two are harmless. Thousands use up the process IDs.

**Go deeper.** You cannot kill a zombie, because it is already dead. The parent must call `wait`. So repair or restart the parent. When the parent ends, PID 1 takes over the zombies and clears them away. `ps -eo pid,ppid,state,cmd | awk '$3=="Z"'` shows them. See [Zombies](/linux/05-processes/#zombies).

**They may ask next.** *Where do you see many of them?* In containers whose PID 1 is a normal program that never calls `wait` for others. `docker run --init` helps.

</details>

<details>
<summary><strong>Intermediate</strong> · Why does <code>kill -9</code> not help with some processes?</summary>

**Short answer.** Because they are in state D: they wait inside the kernel, mostly for a disk or a network filesystem. The signal is noted, but the process can only die when it wakes up in the kernel. So I repair what it waits for.

**Go deeper.** `cat /proc/PID/wchan` and `sudo cat /proc/PID/stack` show where it hangs. Typical reasons are a dead NFS server or a dying disk. There is also a "killable" form of this state, which NFS uses in many places. See [State D](/linux/05-processes/#state-d-and-why-kill--9-does-not-help).

**They may ask next.** *What else survives `kill -9`?* A zombie, and in its own namespace the PID 1 of a container, if the signal comes from the inside.

</details>

<details>
<summary><strong>Intermediate</strong> · What happens in the kernel when the shell starts a program?</summary>

**Short answer.** The shell calls `fork`, and there are two nearly equal processes. The child calls `exec`, and the kernel replaces its memory with the new program. The parent calls `wait` and gets the exit code at the end.

**Go deeper.** `fork` does not copy the whole memory. Both processes share the pages, and a page is copied only when one of them writes to it (*copy on write*). Between `fork` and `exec`, the child sets up redirections and pipes. That is why these work for every program. See [fork, exec, wait](/linux/05-processes/#starting-a-program-fork-exec-wait).

**They may ask next.** *What survives an `exec`?* The PID, the open files (if they are not marked "close on exec"), the directory, the user and the environment that is passed on.

</details>

<details>
<summary><strong>Intermediate</strong> · What does <code>nice</code> do?</summary>

**Short answer.** It changes how much CPU time a process gets **when there is not enough for all**. The value goes from -20 (more) to 19 (less). A backup with `nice -n 19` disturbs the others little. On an idle machine, it is as fast as without.

**Go deeper.** Each step changes the weight by about 25%. A normal user can only be nicer, not less nice. For the disk there is `ionice`, but it works only with some I/O schedulers. For services, `CPUWeight=` in the unit is better, because it counts for the whole group. See [Priority: nice](/linux/05-processes/#priority-nice).

**They may ask next.** *And a hard limit?* `CPUQuota=50%` in the unit. That is a control group and not `nice`.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you find out which process listens on port 8080?</summary>

**Short answer.** `sudo ss -tlnp 'sport = :8080'`. `-t` is TCP, `-l` only listening sockets, `-n` numbers instead of names, and `-p` the process.

**Go deeper.** Without `sudo`, you do not see the processes of others. `sudo lsof -i :8080` also works. If there is no process, although the port answers, it may be a port that a firewall rule leads to a container. `sudo nft list ruleset` shows it. See [Listening sockets](/linux/11-networking/#listening-sockets-ss).

**They may ask next.** *A service says "Address already in use" and nobody listens there?* It wants an address that another program already covers, for example `0.0.0.0`, or old connections in `TIME_WAIT` and a program that does not set `SO_REUSEADDR`.

</details>

<details>
<summary><strong>Intermediate</strong> · What does the exit status 137 of a container or a service tell you?</summary>

**Short answer.** 137 is 128 + 9: it was ended with SIGKILL. Shells and Docker show 137. systemd shows the same as `code=killed, status=9/KILL`. The two usual reasons are the OOM killer (too much memory), and a stop that took too long, so that the manager lost patience.

**Go deeper.** `journalctl -k | grep -i oom` shows the first reason, and `docker inspect -f '{{.State.OOMKilled}}' NAME` as well. For the second one, look whether the program handles SIGTERM. 143 is SIGTERM, 139 a crash with SIGSEGV. See [Exit codes: who ended the program?](/linux/06-signals/#exit-codes-who-ended-the-program).

**They may ask next.** *Your handler for SIGTERM never runs. Why?* Often a shell script is PID 1, and it does not pass the signal on. Start the program with `exec`.

</details>

<details>
<summary><strong>Advanced</strong> · How do you design a clean shutdown for a service that works on jobs from a queue?</summary>

**Short answer.** After SIGTERM, it takes no new jobs, finishes the running one or gives it back to the queue, closes its connections, and ends with code 0. All this must be shorter than the time limit of the manager.

**Go deeper.** The handler itself only sets a flag, and the main loop looks at it. Jobs should be safe to run twice, because a SIGKILL or a power cut can always come. In systemd, `TimeoutStopSec=` is the limit, and in Kubernetes `terminationGracePeriodSeconds`. See [Handle signals in a program](/linux/06-signals/#handle-signals-in-a-program).

**They may ask next.** *What must a web server do in addition?* First tell the load balancer that it goes away, wait a moment, and only then stop to accept connections.

</details>

<details>
<summary><strong>Advanced</strong> · What is the difference between the RSS of a process and the memory that it really costs?</summary>

**Short answer.** RSS counts all pages that are in the RAM at the moment, also those that it shares with others, such as libraries. If you add up the RSS of ten processes, you count the shared pages ten times. **PSS** divides each shared page by the number of its users, and so the sum is right.

**Go deeper.** `grep -E 'Rss|Pss' /proc/PID/smaps_rollup` shows both. VSZ is only the reserved address space and says little about the use. For a service, `systemctl status` shows the memory of the whole control group, together with its page cache. See [RSS counts shared memory twice](/linux/23-memory/#rss-counts-shared-memory-twice).

**They may ask next.** *How much is freed when you end the process?* About its USS: the pages that only this process uses.

</details>


## systemd, logs and jobs

<details>
<summary><strong>Basic</strong> · What are the first commands when a service does not start?</summary>

**Short answer.** `systemctl status NAME` shows the state, the exit code and the last lines of the log. `journalctl -u NAME -b` shows the whole log since the start of the machine. `systemctl cat NAME` shows the unit with all changes. In most cases, the reason stands in the log.

**Go deeper.** The next step is to run the program by hand as the user of the service. `status=203/EXEC` means that the program could not be started: a wrong path, no `x`, or a wrong first line in a script. See [Exit codes](/linux/07-systemd/#exit-codes).

**They may ask next.** *It says "Start request repeated too quickly".* It crashed too often in a short time. Repair the reason, and then `systemctl reset-failed NAME`.

</details>

<details>
<summary><strong>Basic</strong> · What is the difference between <code>start</code> and <code>enable</code>?</summary>

**Short answer.** `start` starts the service now. `enable` makes a link, so that it starts at each boot. They have nothing to do with each other. `systemctl enable --now NAME` does both.

**Go deeper.** `disable` does not stop a running service. `mask` goes further: the unit cannot be started at all, not even by another service. See [Start, enable, mask](/linux/07-systemd/#start-enable-mask).

**They may ask next.** *A service runs, but after the restart it does not. Why?* Somebody used only `start`. Check with `systemctl is-enabled NAME`.

</details>

<details>
<summary><strong>Intermediate</strong> · Explain <code>Wants=</code>, <code>Requires=</code> and <code>After=</code>.</summary>

**Short answer.** `Wants` and `Requires` say **what** is started with it. `After` says only **in which order**. With `Wants`, my service also runs if the other one fails. With `Requires` and `After` together, it does not start in this case.

**Go deeper.** The usual mistake is `Requires=` without `After=`. Then both start at the same moment. And `After=` waits only until the other service says that it has started. This does not mean that a database already answers. So the program must be able to try again. See [Dependencies and order](/linux/07-systemd/#dependencies-and-order-are-separate).

**They may ask next.** *What about the network?* `Wants=network-online.target` and `After=network-online.target`, but only if the service really needs an address at the start.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you change a unit that came with a package?</summary>

**Short answer.** With `sudo systemctl edit NAME`. This writes a small file in `/etc/systemd/system/NAME.service.d/` with only my changes. The file of the package stays as it is, and updates do not overwrite my change.

**Go deeper.** For lists such as `ExecStart=`, first write an empty line `ExecStart=` and then the new one. Otherwise there are two. After a change by hand, `sudo systemctl daemon-reload` is needed. `systemd-delta` shows everything that was changed on the machine. See [Changing units](/linux/07-systemd/#changing-units-the-three-directories).

**They may ask next.** *Which directory wins?* `/etc` before `/run` before `/usr/lib`.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you look for errors in the journal of last night?</summary>

**Short answer.** `journalctl -p err --since "2026-12-23 22:00" --until "2026-12-24 06:00"`. A time alone, such as `--until 06:00`, means today. `yesterday` works only alone, without a time behind it. `-p err` shows this priority and everything more serious. With `-u NAME` you see only one service, with `-k` only the kernel, and with `-b -1` the boot before this one.

**Go deeper.** If `-b -1` shows nothing, the journal is only in the memory. It is kept when the directory `/var/log/journal` exists (`Storage=persistent`). For machines: `-o json`. See [Which entries?](/linux/08-logs/#journalctl-which-entries).

**They may ask next.** *Entries are missing in the middle of an incident.* There is a limit for each service. Look for `Suppressed N messages`.

</details>

<details>
<summary><strong>Intermediate</strong> · cron or a systemd timer?</summary>

**Short answer.** cron is short and known everywhere. A timer has more: the output is in the journal, the job runs as a normal service with limits and dependencies, it never runs twice at the same time, and with `Persistent=true` it makes up for a run that was missed because the machine was off.

**Go deeper.** For a new job on a server, I take a timer. `systemctl list-timers` shows the last and the next run of all of them, and `systemd-analyze calendar 'Mon *-*-* 03:00'` checks the time. With cron, `flock -n` must prevent a second run. See [systemd timers](/linux/08-logs/#systemd-timers).

**They may ask next.** *100 servers start their backup at 3:00. What is wrong?* They all hit the storage at the same second. `RandomizedDelaySec=30min` spreads them.

</details>

<details>
<summary><strong>Intermediate</strong> · How does logrotate work, and how can logs get lost?</summary>

**Short answer.** It renames the old file, makes a new one, compresses old ones and deletes the oldest. The program still writes into the old file, because it has it open. So logrotate must tell it to open its log again, with a command in `postrotate`.

**Go deeper.** If this signal is missing, the program writes into the renamed file, and the new one stays empty. The other way is `copytruncate`: copy the file, then empty it. Lines that are written between the two steps are lost. `sudo logrotate -d FILE` tests without changing anything. See [Rotate text files](/linux/08-logs/#rotate-text-files).

**They may ask next.** *The disk is full of logs, although logrotate runs.* Look for logs without a rule, for a size that grows faster than one rotation per day, and for deleted files that are still open.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you make a service safer with systemd alone?</summary>

**Short answer.** Its own user (`User=` or `DynamicUser=yes`), `NoNewPrivileges=yes`, `ProtectSystem=strict` with a few `ReadWritePaths=`, `ProtectHome=yes`, `PrivateTmp=yes`, and only the capabilities that it needs. Then `systemd-analyze security NAME` shows what is still open.

**Go deeper.** I add the lines one by one and test each time, because a line that is too strict often shows itself only later, in a rare function. This protects the rest of the machine if the service is hacked. See [Making a service safer](/linux/07-systemd/#making-a-service-safer).

**They may ask next.** *Which line helps most?* Not running as root.

</details>

<details>
<summary><strong>Advanced</strong> · A service says "active (running)", but it does not answer. How can this be?</summary>

**Short answer.** "Active" says only that the main process lives. It can hang, wait for a database, or listen on the wrong address. systemd knows more only if the service reports it, with `Type=notify` and a watchdog.

**Go deeper.** I check from the inside to the outside: does it listen (`ss -tlnp`), does it answer locally (`curl -v localhost:PORT`), what does the log say, and what does the process do (`strace -f -p PID` for some seconds, and carefully in production)? For the future: a real health check, and `WatchdogSec=`, which restarts a service that no longer gives a sign of life. See [When does "started" mean ready?](/linux/07-systemd/#when-does-started-mean-ready).

**They may ask next.** *What must a good health check not do?* It should not fail because another system is down. Otherwise, all copies are restarted at the same time, and a small problem becomes a large one.

</details>


## Storage and boot

<details>
<summary><strong>Basic</strong> · What is the difference between <code>df</code> and <code>du</code>?</summary>

**Short answer.** `df` asks the filesystem how many blocks are used. `du` goes through the files and adds up their sizes. So `du` sees only files that have a name and that you may read.

**Go deeper.** When `df` shows much more: deleted files that are still open (`sudo lsof +L1`), files that lie under a mount point, or directories without permission. When `du` shows more: you counted over several filesystems, so use `-x`. See [df and du](/linux/02-files/#is-the-disk-full-df-and-du).

**They may ask next.** *How do you see what lies under a mount point?* `sudo mount --bind / /mnt`, and then look into `/mnt/the/path`.

</details>

<details>
<summary><strong>Basic</strong> · How do you add a new disk to a server, step by step?</summary>

**Short answer.** Find it with `lsblk`. Make a partition or an LVM volume, then a filesystem with `mkfs`. Make the directory. Put a line with the UUID into `/etc/fstab`, and test it with `sudo findmnt --verify` and `sudo mount -a`, before the machine starts again.

**Go deeper.** The UUID, because `/dev/sdb` can be another disk tomorrow. `nofail` for disks that are not needed for the start, or the machine stops in emergency mode when the disk is missing. And before `mkfs`, look twice at the name of the disk. See [A new disk](/linux/09-storage/#a-new-disk-from-zero-to-a-file).

**They may ask next.** *What does the last number in the line mean?* The order of the filesystem check at the start: 1 for the root filesystem, 2 for others, 0 for never.

</details>

<details>
<summary><strong>Intermediate</strong> · When is LVM useful?</summary>

**Short answer.** When the sizes will change. LVM puts disks into one pool and cuts volumes out of it. You can make a volume larger while it is in use, add a disk to the pool, or move everything from an old disk to a new one without stopping.

**Go deeper.** The layers are physical volume, volume group and logical volume. `sudo lvextend -r -L +10G /dev/vg/data` also grows the filesystem (`-r`). XFS can only grow, and never shrink. In the cloud, where each disk can grow by itself, LVM is needed less. See [LVM](/linux/09-storage/#lvm-a-pool-of-space).

**They may ask next.** *Is a snapshot of LVM a backup?* No. It lies on the same disks, and it becomes invalid when its space is full.

</details>

<details>
<summary><strong>Intermediate</strong> · The virtual disk was made larger, but <code>df</code> shows the old size. Why?</summary>

**Short answer.** Because there are several layers, and each one must grow: the disk, the partition, perhaps LVM, and at the end the filesystem. `lsblk` shows where it stops.

**Go deeper.** In order: `sudo growpart /dev/sda 3`, with LVM `sudo pvresize /dev/sda3` and `sudo lvextend -r -l +100%FREE /dev/vg/root`, and without LVM `sudo resize2fs /dev/sda3` (ext4) or `sudo xfs_growfs /` (XFS, with the mount point). All of this works while the system runs. See [Partitions](/linux/09-storage/#partitions).

**They may ask next.** *The system does not see the new size of the disk.* `echo 1 | sudo tee /sys/class/block/sda/device/rescan`.

</details>

<details>
<summary><strong>Intermediate</strong> · Compare RAID 1, 5, 6 and 10.</summary>

**Short answer.** RAID 1 is a mirror: half of the space, and one disk may fail. RAID 5 loses the space of one disk, and one may fail. RAID 6 loses two, and two may fail. RAID 10 is a stripe over mirrors: half of the space, fast at writing, and one disk of each mirror may fail.

**Go deeper.** RAID 5 and 6 are slow with many small writes, because each one also changes the parity. With very large disks, a rebuild takes a day or longer, and a second failure in this time destroys RAID 5. So RAID 6 or 10 for large disks. See [RAID in plain words](/linux/25-storage-advanced/#raid-in-plain-words).

**They may ask next.** *Does RAID replace a backup?* No. It protects against a dead disk, not against `rm`, a bad program, fire or an attacker.

</details>

<details>
<summary><strong>Intermediate</strong> · A filesystem has suddenly become read-only. What do you do?</summary>

**Short answer.** The kernel has found an error and protects the data. I look at `journalctl -k` for I/O errors or filesystem errors. I do **not** simply mount it writable again. First a backup of what is still readable, then the reason, then a check of the unmounted filesystem.

**Go deeper.** The reason is often the disk or the connection to the storage, so look at SMART or at the messages of the cloud provider. Then `sudo fsck.ext4 -f DEVICE` or `sudo xfs_repair DEVICE`, only when it is not mounted. For the root filesystem, use a rescue system. See [Read-only filesystems](/linux/09-storage/#read-only-filesystems).

**They may ask next.** *Why does ext4 do this?* Because of `errors=remount-ro`. Writing on with a broken structure would destroy more.

</details>

<details>
<summary><strong>Intermediate</strong> · What happens between the power button and the login?</summary>

**Short answer.** The firmware (UEFI) tests the hardware and loads the boot loader. GRUB loads the kernel and the initramfs. The kernel starts and uses the initramfs to find the real root filesystem. Then it starts systemd as PID 1, and systemd starts everything else, up to the default target.

**Go deeper.** For a fault, first ask how far it got. No GRUB menu: firmware or boot loader. `Kernel panic - unable to mount root fs`: initramfs, driver or a wrong `root=`. Emergency mode: usually `/etc/fstab`. See [Booting in plain words](/linux/10-boot/#booting-in-plain-words).

**They may ask next.** *What takes so long at the start?* `systemd-analyze blame` and `systemd-analyze critical-chain`.

</details>

<details>
<summary><strong>Intermediate</strong> · What is the initramfs for?</summary>

**Short answer.** It is a small temporary system in the memory. It contains the drivers and programs that are needed to reach the real root filesystem, for example for RAID, LVM, encryption or a special disk controller. Without it, there would be a circle: the driver for the disk would lie on that disk.

**Go deeper.** It must be built again when something changes there: `sudo update-initramfs -u` on Ubuntu, `sudo dracut -f` on Red Hat. `lsinitramfs` or `lsinitrd` shows what is in it. See [The initramfs](/linux/10-boot/#the-initramfs).

**They may ask next.** *A server does not start after a move to other hardware.* Probably the driver of the new disk controller is missing in the initramfs. On Red Hat, start the entry with `0-rescue`, which contains all drivers, and build the normal one again with `sudo dracut -f --kver VERSION`. Ubuntu has no such entry, but its initramfs contains most drivers already. There, use a rescue system and `chroot`.

</details>

<details>
<summary><strong>Intermediate</strong> · You have lost the root password. How do you get in?</summary>

**Short answer.** At the console, I open the GRUB entry with `e`, add `init=/bin/bash` to the kernel line, and start with Ctrl+X. Then `mount -o remount,rw /`, `passwd root`, and with SELinux also `touch /.autorelabel`. At the end `sync`, and then `echo b > /proc/sysrq-trigger` to restart, because `reboot` does not work without systemd.

**Go deeper.** On Red Hat, the usual way is `rd.break`, then `mount -o remount,rw /sysroot`, and then `chroot /sysroot`. In the cloud, without a console: hang the disk into another machine. This also shows that whoever can touch the machine has the data, if the disk is not encrypted and GRUB has no password. See [When you get no shell that way](/linux/10-boot/#when-you-get-no-shell-that-way).

**They may ask next.** *Why the label file?* `passwd` ran without SELinux, so `/etc/shadow` has the wrong label, and nobody could log in.

</details>

<details>
<summary><strong>Advanced</strong> · A server does not come back after a restart, and you have only the console of the provider. How do you work?</summary>

**Short answer.** I read the last lines on the screen, because they say in which step it stopped. Then I try the older kernel in the GRUB menu. If it stops in emergency mode, I look at `journalctl -xb` and usually at `/etc/fstab`. If nothing helps, I start a rescue system, mount the disk and use `chroot`.

**Go deeper.** At the same time I think about what was changed since the last good start: kernel, fstab, network, disk. If other servers can do the work, I take this one out first, and then there is time. Afterwards: test every change of the boot with a restart at a quiet time. See [Evidence from a failed boot](/linux/10-boot/#evidence-from-a-failed-boot).

**They may ask next.** *It starts, but it is not reachable.* Then I look at the network over the console: address, route, firewall, and whether the name of the card has changed.

</details>

<details>
<summary><strong>Advanced</strong> · A program calls <code>write</code>, and the power fails one second later. Is the data there?</summary>

**Short answer.** Perhaps not. `write` puts the data into the page cache in the memory, and the kernel writes it to the disk later, up to about 30 seconds. Only after `fsync` has come back without an error, the data is on the disk.

**Go deeper.** That is why databases call `fsync` at each commit, and why a disk with a slow `fsync` makes a database slow. For a **new** file, the directory needs an `fsync`, too. The journal of ext4 protects the structure of the filesystem, not the last data. See [What happens when you write](/linux/23-memory/#what-happens-when-you-write).

**They may ask next.** *How do you measure it?* `fio` with `--fsync=1`, or watch `w_await` and `f_await` in `iostat -x`.

</details>

<details>
<summary><strong>Advanced</strong> · Describe a backup plan that you trust.</summary>

**Short answer.** Three copies, on two kinds of storage, one of them in another place. One copy that an attacker with root on the server cannot delete. Automatic, with an alarm if a run is missing. And the most important part: a restore that we really practise.

**Go deeper.** Two numbers come from the business: how much data may be lost (RPO), and how long the restore may take (RTO). A database needs its own tool or a consistent snapshot, not a copy of files that are changing. See [Backups](/linux/25-storage-advanced/#backups-the-copy-that-saves-you).

**They may ask next.** *Why is a replica no backup?* It copies the `DROP TABLE` in the same second.

</details>


## Networking and SSH

<details>
<summary><strong>Basic</strong> · A client cannot reach a server. How do you look for the fault?</summary>

**Short answer.** From the inside to the outside. On the server: does the program run, does it listen on the right address (`ss -tlnp`), does it answer locally (`curl localhost:PORT`)? Then the firewall. Then from the client: does the name give the right address, is there a route, does the port answer (`nc -vz HOST PORT`)?

**Go deeper.** The kind of error helps. "Connection refused" means that a machine answered "nobody here". A timeout means that packets get lost, mostly at a firewall. "Name or service not known" is DNS. See [What the error tells you](/linux/11-networking/#what-the-error-tells-you).

**They may ask next.** *It works with `localhost` but not from outside.* The program listens only on `127.0.0.1`, or a firewall is in the way.

</details>

<details>
<summary><strong>Basic</strong> · What does <code>/24</code> mean in <code>10.0.5.17/24</code>?</summary>

**Short answer.** The first 24 bits are the network, and the remaining 8 bits the machine. So the network is `10.0.5.0`, with addresses from `.0` to `.255`. `.0` is the network itself and `.255` the broadcast, so there are 254 addresses for machines.

**Go deeper.** A smaller number is a larger network: `/16` has 65,534 addresses for machines, and `/30` only two. Machines in the same network talk directly, and all others go through the router. See [Addresses and subnets](/linux/11-networking/#addresses-and-subnets-what-does-24-mean).

**They may ask next.** *Are `10.0.5.17/24` and `10.0.6.17/24` in the same network?* No. With `/16`, they would be.

</details>

<details>
<summary><strong>Basic</strong> · How do you see the addresses, the routes and the DNS server of a machine?</summary>

**Short answer.** `ip -br addr`, `ip route`, and `resolvectl status` on Ubuntu. The old commands `ifconfig`, `route` and `netstat` are often not installed any more.

**Go deeper.** `ip route get 8.8.8.8` shows which way the kernel would really take, and with which sender address. `/etc/resolv.conf` often shows only `127.0.0.53`. This is the small resolver on the machine itself. See [Your routes](/linux/11-networking/#your-routes-ip-route).

**They may ask next.** *Is a change with `ip addr add` still there after a restart?* No. Write it into Netplan, or use `nmcli`.

</details>

<details>
<summary><strong>Intermediate</strong> · What happens when a program looks up <code>www.example.com</code>?</summary>

**Short answer.** The C library reads `/etc/nsswitch.conf`. Usually, it first looks into `/etc/hosts`, and then it asks the DNS server from `/etc/resolv.conf`. On Ubuntu, this is `systemd-resolved`, which has a cache and asks the real server.

**Go deeper.** `getent ahosts NAME` goes the same way as a program. `dig` does **not**: it asks DNS directly and ignores `/etc/hosts`. So if `dig` is right and the program is wrong, look into `/etc/hosts` and `nsswitch.conf`. See [Name resolution](/linux/11-networking/#name-resolution-from-a-name-to-an-address).

**They may ask next.** *Each lookup takes exactly 5 seconds.* The first DNS server in the list does not answer, and the library waits for its timeout.

</details>

<details>
<summary><strong>Intermediate</strong> · "Connection refused" or a timeout: what is the difference on the wire?</summary>

**Short answer.** Refused: the client sends a SYN, and a RST comes back. The machine is there, but nobody listens on this port, or a firewall rejects it. Timeout: the client sends SYN again and again, and nothing comes back. Something throws the packets away, or there is no such machine.

**Go deeper.** `sudo tcpdump -nn -i any port 8080` on the server decides it. If the SYN arrives and no answer leaves, it is the server or its firewall. If nothing arrives, the fault is before it. See [Reading packets with tcpdump](/linux/11-networking/#reading-packets-with-tcpdump).

**They may ask next.** *`REJECT` or `DROP` in your own network?* `REJECT`, because then people see the fault at once and do not wait.

</details>

<details>
<summary><strong>Intermediate</strong> · What are <code>TIME_WAIT</code> and <code>CLOSE_WAIT</code>, and which one worries you?</summary>

**Short answer.** `TIME_WAIT` is on the side that closed the connection first. It waits a minute, so that late packets do not disturb a new connection. Many of them are normal. `CLOSE_WAIT` means that the other side has closed, but **our program** has not. If their number grows, the program has a mistake.

**Go deeper.** `ss -tan | awk 'NR>1 {print $1}' | sort | uniq -c` counts the states. Sockets in `CLOSE_WAIT` stay until the program closes them, and in the end it has no more file descriptors. See [The states of a TCP connection](/linux/11-networking/#the-states-of-a-tcp-connection).

**They may ask next.** *A client runs out of ports because of `TIME_WAIT`. What helps?* Keep connections open and use them again.

</details>

<details>
<summary><strong>Intermediate</strong> · Small requests work, but large answers hang. What do you suspect?</summary>

**Short answer.** The size of the packets (MTU). Somewhere on the way, for example in a VPN, only smaller packets fit. The router should answer with an ICMP message, but a firewall blocks ICMP, and so the sender never learns it.

**Go deeper.** Test: `ping -M do -s 1472 HOST`. 1472 + 28 bytes of headers = 1500. If this fails and a smaller number works, you have found it. Repair: allow the ICMP messages, set the right MTU, or limit the segment size at the router (*MSS clamping*). See [Where is the time lost?](/linux/11-networking/#where-is-the-time-lost).

**They may ask next.** *Why does SSH log in and then freeze?* The login has small packets. The first large output does not fit.

</details>

<details>
<summary><strong>Intermediate</strong> · What happens during an SSH login with a key?</summary>

**Short answer.** Both sides agree on a secret with a key exchange, and the server proves with its host key who it is. From then on, everything is encrypted. Then the client signs some data with its private key, and the server checks the signature with the public key in `authorized_keys`. The private key never leaves the client.

**Go deeper.** The client compares the host key with `~/.ssh/known_hosts`. The warning `REMOTE HOST IDENTIFICATION HAS CHANGED` means that the server was installed again, or that somebody is in the middle. Ask before you delete the line. See [The protocol, step by step](/linux/12-ssh/#the-protocol-step-by-step).

**They may ask next.** *Where do you look when a key is refused?* `ssh -v` on the client, and the log of `sshd` on the server. Mostly it is a wrong user, or permissions of `~/.ssh` that are too open.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you make SSH safer without locking yourself out?</summary>

**Short answer.** No passwords, only keys. No login for root. Only certain users or groups. Updates. Access only from the VPN or over a jump host. While I change it, I keep a second session open, check with `sudo sshd -t`, reload, and test a **new** login before I close the old one.

**Go deeper.** `sudo sshd -T` shows the settings that really count. In the directory `sshd_config.d`, the first value wins, and an image of a cloud often brings a file there. See [The server configuration](/linux/12-ssh/#the-server-configuration).

**They may ask next.** *Does another port help?* It makes the logs quieter, but it is no protection.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you reach a server that has no public address?</summary>

**Short answer.** Over a jump host: `ssh -J jump@bastion mia@10.0.5.17`. The connection to the server is encrypted from my machine to its end. The jump host only passes it on, and it does not need my key.

**Go deeper.** In `~/.ssh/config`, `ProxyJump bastion` does it permanently, also for `scp` and `rsync`. This is better than agent forwarding (`-A`), because root on the jump host could use my agent. See [Jump hosts](/linux/12-ssh/#jump-hosts).

**They may ask next.** *You need the web page of a database behind it.* `ssh -L 8080:10.0.5.17:80 bastion`, and then open `localhost:8080`.

</details>

<details>
<summary><strong>Advanced</strong> · The network is slow between two servers. How do you prove where the problem is?</summary>

**Short answer.** I measure each part alone. `ping` and `mtr` for delay and loss, `iperf3` for the speed without disks and programs, and `ethtool` and `ip -s link` for errors at the card. Only when all this is good, I look at the program itself.

**Go deeper.** One stream of TCP is limited by the window divided by the delay. So over a long distance one stream is slow, and eight streams together are fast. Look at `ss -ti` for retransmissions and `rtt`. Loss at a hop in the middle of `mtr`, but not at the end, is harmless, because routers answer pings with low priority. See [Where is the time lost?](/linux/11-networking/#where-is-the-time-lost).

**They may ask next.** *`iperf3` reaches 9 Gbit/s, and `scp` only 1.* Then it is the encryption on one CPU, or the disk, and not the network.

</details>

<details>
<summary><strong>Advanced</strong> · What is a network namespace, and where do you meet it?</summary>

**Short answer.** It is a complete second network inside the same kernel: its own cards, addresses, routes, firewall rules and ports. Every container has one. That is why two containers can both use port 80.

**Go deeper.** A pair of virtual cards (*veth*) connects it with a bridge on the host. To look into it with the tools of the host: `sudo nsenter -t PID -n ss -tlnp`. This works even when the container has no tools at all. See [Network namespaces](/linux/11-networking/#network-namespaces).

**They may ask next.** *How do you build one by hand?* `sudo ip netns add t1`, make a veth pair, move one end into it, and give both ends addresses.

</details>


## Security

<details>
<summary><strong>Basic</strong> · How do you make a new server safe?</summary>

**Short answer.** Install only what is needed and close all ports except the necessary ones. Automatic security updates. Personal accounts with SSH keys, no root login, `sudo` with a log. A firewall that forbids by default. Logs sent to another machine. Backups. And then I check it from outside with a port scan.

**Go deeper.** The order follows the danger: what can be reached from the internet comes first. All of this belongs into a script or an image, so that the next server gets it, too. The CIS Benchmark is a good list. See [Hardening](/linux/26-hardening/#security-in-plain-words).

**They may ask next.** *What is the first command on the finished machine?* `sudo ss -tulpn`. Each line there needs a reason.

</details>

<details>
<summary><strong>Basic</strong> · What does "stateful" mean for a firewall?</summary>

**Short answer.** It remembers the connections. When a machine inside opens a connection, the answers may come in, without a rule of their own. A stateless filter looks at each packet alone and would need rules for both directions.

**Go deeper.** In `iptables` this is the rule with `--ctstate ESTABLISHED,RELATED`, and it stands at the top. The table of connections has a limit. When it is full (`nf_conntrack: table full, dropping packet`), new connections fail. See [Stateful filtering](/linux/13-firewalls/#stateful-filtering).

**They may ask next.** *How do you see the table?* `sudo conntrack -L`, and the count is in `/proc/sys/net/netfilter/nf_conntrack_count`.

</details>

<details>
<summary><strong>Intermediate</strong> · iptables, nftables, ufw, firewalld: how do they belong together?</summary>

**Short answer.** The filter itself is in the kernel (netfilter). nftables is its present interface, and `iptables` is today mostly a translator to it. `ufw` on Ubuntu and `firewalld` on Red Hat are easier front ends that write the rules for you.

**Go deeper.** Use one of them, not two at the same time. To see everything that really counts, use `sudo nft list ruleset`. See [Which tool should I use?](/linux/13-firewalls/#which-tool-should-i-use).

**They may ask next.** *`ufw` forbids port 8080, but the container is reachable.* Docker writes its own NAT rules, and the packet goes through `FORWARD` and not through `INPUT`. Publish it as `127.0.0.1:8080:80`, or use the chain `DOCKER-USER`.

</details>

<details>
<summary><strong>Intermediate</strong> · What do SELinux and AppArmor add to normal permissions?</summary>

**Short answer.** With normal permissions, the owner of a file decides, and root may do everything. SELinux and AppArmor add rules of the system that also count for root. A hacked web server that runs as root still cannot read the home directories, if the rules do not allow it.

**Go deeper.** SELinux works with labels on files and processes, and AppArmor with paths. Both are asked **after** the normal permissions. They can only forbid more, and never allow more. See [Mandatory access control](/linux/14-mandatory-access/).

**They may ask next.** *How do you find out whether it is the reason?* Look for the denial in the log: `sudo ausearch -m AVC -ts recent`, or `journalctl -k | grep DENIED`. For one test, `setenforce 0`, and then switch it on again at once.

</details>

<details>
<summary><strong>Intermediate</strong> · On Red Hat, nginx cannot read files in <code>/srv/site</code>, although the modes are right. What do you do?</summary>

**Short answer.** I look at the label with `ls -Z`. The files need `httpd_sys_content_t`. I write the rule down with `sudo semanage fcontext -a -t httpd_sys_content_t '/srv/site(/.*)?'` and set it with `sudo restorecon -Rv /srv/site`.

**Go deeper.** `chcon` would also change the label, but the next `restorecon` takes it away again. If nginx must connect to another server, a switch is the right way: `sudo setsebool -P httpd_can_network_connect on`. Switching SELinux off is not a repair. See [The four usual problems](/linux/14-mandatory-access/#the-four-usual-problems).

**They may ask next.** *Why does `mv` cause this so often, and `cp` not?* `mv` keeps the old label. `cp` makes a new file, which gets the label of the target directory.

</details>

<details>
<summary><strong>Intermediate</strong> · How are passwords stored on Linux?</summary>

**Short answer.** As a hash with a salt in `/etc/shadow`, which only root may read. The hash cannot be calculated back. The salt is a random text for each user, so that two equal passwords look different.

**Go deeper.** The beginning says the method: `$y$` is yescrypt, the default on Ubuntu and Red Hat 10, and `$6$` is SHA-512, the default on Red Hat 9. A good method is slow on purpose, so that trying out many passwords takes long. `!` in front of the hash means that the password is locked. SSH keys still work then. See [Accounts and passwords](/linux/26-hardening/#3-accounts-and-passwords).

**They may ask next.** *How do you lock an account completely?* `sudo usermod -L -e 1 NAME`, and look for running processes, cron jobs and keys of this person.

</details>

<details>
<summary><strong>Intermediate</strong> · How could a normal user become root on a badly configured machine?</summary>

**Short answer.** The usual ways: a `sudo` rule that is too wide, a program with set-UID that can start a shell, a script that root runs and the user may write, membership in the group `docker`, and an old kernel with a known hole.

**Go deeper.** So I look at exactly these: `sudo -l`, `find / -perm -4000`, the permissions of all scripts in cron jobs and units, `getent group docker`, and the updates. See [From user to root](/linux/26-hardening/#6-from-user-to-root-the-usual-ways).

**They may ask next.** *Why is the group `docker` like root?* Its members can start a container that mounts the whole disk of the host.

</details>

<details>
<summary><strong>Advanced</strong> · You believe that a server has been attacked. What are your first steps?</summary>

**Short answer.** I do not switch it off and do not clean up. I separate it from the network, tell the people who are responsible, and save the traces: memory if possible, running processes, connections, and an image of the disk. Then I investigate the copy. The server itself is built new from a clean source.

**Go deeper.** The programs on the machine may be lying, so I do not trust its `ps` and `ls`. All passwords and keys that were there count as stolen and must be replaced, also those for other systems. Logs on another machine are now worth gold. See [When it has already happened](/linux/26-hardening/#11-when-it-has-already-happened).

**They may ask next.** *Why not simply remove the bad program?* You do not know what else was changed. One forgotten back door is enough.

</details>

<details>
<summary><strong>Advanced</strong> · How do you handle secrets, such as a database password, for a service?</summary>

**Short answer.** Not in the code, not in the image, not on the command line, because `ps` shows it to all. Best in a store for secrets that gives short-lived access. On a single server: a file with mode 600 for the service, or `LoadCredential=` in the systemd unit.

**Go deeper.** Variables of the environment are common, but they are passed on to child processes and appear in crash reports. Whatever you choose, plan how to change the secret without an interruption, and practise it. A secret that was once in Git counts as public. See [Hardening](/linux/26-hardening/).

**They may ask next.** *A password was committed to Git yesterday.* Change the password first. Cleaning the history comes second, because copies already exist.

</details>


## Memory, containers and internals

<details>
<summary><strong>Basic</strong> · A server shows 95% used memory. Is this a problem?</summary>

**Short answer.** Not by itself. Linux uses free memory as a cache for files, and gives it back when programs need it. The important number is `available` in `free -h`, not `free`.

**Go deeper.** It is a problem if `available` is small, if the machine swaps all the time (`si` and `so` in `vmstat 1`), if the pressure is high (`/proc/pressure/memory`), or if the OOM killer was there. See [Is this server short of memory?](/linux/23-memory/#is-this-server-short-of-memory).

**They may ask next.** *Should you empty the cache to help?* No. It only makes the next reads slower.

</details>

<details>
<summary><strong>Basic</strong> · What is swap for?</summary>

**Short answer.** It is space on a disk for memory pages that nobody has used for a long time. So there is more room in the RAM for things that are needed. It does not replace RAM, because a disk is very much slower.

**Go deeper.** Some used swap is harmless. **Constant** movement in and out is the problem. `vm.swappiness` changes how willingly the kernel swaps. On many Kubernetes machines it is switched off, so that the memory limits stay easy to understand. See [Swap](/linux/23-memory/#swap).

**They may ask next.** *What happens without any swap?* When the memory is full, the kernel can only throw away caches, and then the OOM killer comes earlier.

</details>

<details>
<summary><strong>Intermediate</strong> · What is the OOM killer, and how does it choose?</summary>

**Short answer.** When the kernel cannot free any more memory, it ends a process to save the rest. It gives each process points, mainly for the amount of memory it uses. `oom_score_adj` moves the points, from -1000 (never) to 1000.

**Go deeper.** It does not look for the guilty one. A small leak can kill the large database. With a control group and `MemoryMax=`, only processes **inside** the group are chosen, so the damage stays with the one who caused it. The message is in `journalctl -k`. See [The OOM killer](/linux/15-cgroups/#the-oom-killer).

**They may ask next.** *Where do you see whether it was the limit of a container or the whole machine?* The line contains `CONSTRAINT_MEMCG` for a group, and `CONSTRAINT_NONE` for the whole machine.

</details>

<details>
<summary><strong>Basic</strong> · What is a container, technically?</summary>

**Short answer.** A normal process on the host, with a limited view and limited resources. **Namespaces** limit what it sees: processes, network, files, users. **Control groups** limit what it uses: CPU, memory. Its files come from an image with layers. There is no second kernel.

**Go deeper.** That is why it starts in less than a second, and why it is less separated than a virtual machine: a hole in the kernel concerns all containers. On the host, you see its processes with `ps`. See [Containers in plain words](/linux/24-containers/#containers-in-plain-words).

**They may ask next.** *Can an Ubuntu container run on a Red Hat host?* Yes. Only the files are from Ubuntu. The kernel is that of the host.

</details>

<details>
<summary><strong>Intermediate</strong> · What is the difference between a container and a virtual machine?</summary>

**Short answer.** A virtual machine has its own kernel on virtual hardware. A container shares the kernel of the host. So a virtual machine is separated better and can run another operating system, and a container is smaller and starts faster.

**Go deeper.** In practice, both are used together: containers inside of virtual machines, which separate the customers. For code from strangers, a container alone is not enough. See [Virtual machines on Linux](/linux/24-containers/#virtual-machines-on-linux-kvm-qemu-and-libvirt).

**They may ask next.** *Which one for a program that needs its own kernel module?* A virtual machine.

</details>

<details>
<summary><strong>Intermediate</strong> · Why is PID 1 in a container special?</summary>

**Short answer.** The kernel protects PID 1 of a namespace: a signal without a handler is ignored. So a program that does not handle SIGTERM is not stopped, and after ten seconds Docker sends SIGKILL. PID 1 must also collect the exit codes of orphaned processes, or zombies remain.

**Go deeper.** The usual mistake is `CMD myapp` in the shell form: a shell becomes PID 1 and does not pass the signal on. Write `CMD ["myapp"]`, or use `docker run --init`. See [PID 1 has special duties](/linux/24-containers/#pid-1-has-special-duties).

**They may ask next.** *How do you see it?* `docker stop` takes exactly ten seconds, each time.

</details>

<details>
<summary><strong>Intermediate</strong> · A container is slow, although the CPU of the host is half free. Why?</summary>

**Short answer.** Probably its CPU limit. With a limit of one CPU, it gets 100 ms of CPU time in each period of 100 ms. A program with eight threads uses this up in 12 ms and then has to wait for the rest of the period.

**Go deeper.** `cat /sys/fs/cgroup/.../cpu.stat` shows `nr_throttled` and `throttled_usec`. If they grow, raise the limit, lower the number of threads, or use only a weight instead of a limit. See [CPU: weight and quota](/linux/15-cgroups/#cpu-weight-and-quota).

**They may ask next.** *Why does the program start so many threads?* It sees all CPUs of the host, not its limit.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a system call?</summary>

**Short answer.** The way in which a program asks the kernel for something: open a file, send a packet, start a process. The CPU changes from user mode to kernel mode, the kernel checks the rights, does the work and returns a result or an error number.

**Go deeper.** `strace` shows the calls. Most programs do not call them directly but use a function of the C library. The change costs time, so programs collect small writes in a buffer. See [System calls in plain words](/linux/17-tracing/#system-calls-in-plain-words).

**They may ask next.** *What does `ENOENT` mean?* No such file or directory. `man errno` lists the others.

</details>

<details>
<summary><strong>Advanced</strong> · How would you build a container by hand?</summary>

**Short answer.** Unpack the files of a small system into a directory. Then `unshare` starts a shell with new namespaces for processes, mounts, network and host name. `pivot_root` or `chroot` makes the directory its root. Mount a new `/proc`. A control group sets the limits, and a veth pair gives it a network.

**Go deeper.** A runtime such as `runc` does exactly this, and in addition takes away capabilities and sets a filter for system calls (seccomp). The layers of the image are put on top of each other with overlayfs. See [Build a container by hand](/linux/24-containers/#build-a-container-by-hand).

**They may ask next.** *Why is `chroot` alone no protection?* It changes only the path of the root. Processes, network and users are still those of the host, and root can get out.

</details>

<details>
<summary><strong>Advanced</strong> · A program was killed because it used too much memory, but your graphs show no peak. How is this possible?</summary>

**Short answer.** The graphs have one value each minute or so, and the peak was shorter. Or the graphs show the machine, and it was the limit of a control group. In both cases, the log of the kernel has the truth: time, group, limit and memory of each process.

**Go deeper.** `memory.events` in the group counts `oom_kill`, and `memory.peak` remembers the highest value, however short it was. For the future, look at the pressure (PSI) and at `memory.events`, not only at the used memory. See [Files that matter](/linux/15-cgroups/#files-that-matter).

**They may ask next.** *Does the page cache count for the limit?* Yes, but the kernel throws it away first. Files in a `tmpfs` also count, and they cannot be thrown away.

</details>


## Performance and tracing

<details>
<summary><strong>Basic</strong> · A server is slow. What do you look at in the first five minutes?</summary>

**Short answer.** First I ask what "slow" means: which function, since when, for whom. Then a look at the whole machine: `uptime`, `sudo dmesg -T | tail`, `vmstat 1`, `free -h`, `iostat -xz 1`, `ss -s`, `top`. For each resource, I ask three things: how busy is it, does something wait for it, and are there errors?

**Go deeper.** The four resources are CPU, memory, disk and network. If none of them is busy, the program waits for something else: a lock, a database, DNS. At the same time I ask what was changed last. See [Where to begin](/linux/16-performance/#where-to-begin).

**They may ask next.** *What do you not do?* Restart at once. This removes the traces. But if customers suffer, I collect the facts for two minutes and then restart.

</details>

<details>
<summary><strong>Intermediate</strong> · What is the difference between utilisation and saturation?</summary>

**Short answer.** Utilisation says how much of the time a resource is busy. Saturation says how much work has to **wait** for it. A disk with 100% use and no queue is all right. A CPU with 80% and a long queue is a problem.

**Go deeper.** The waiting time grows very fast near the limit: at 50% it is short, and at 95% about twenty times the time of the work itself. So nobody plans for 100%. The pressure files in `/proc/pressure/` measure the waiting directly. See [Latency, throughput and the queue](/linux/16-performance/#latency-throughput-and-the-queue).

**They may ask next.** *Name one number for the saturation of each resource.* CPU: `r` in `vmstat`. Memory: `si`, `so` or PSI. Disk: `aqu-sz` in `iostat`. Network: drops and retransmissions.

</details>

<details>
<summary><strong>Intermediate</strong> · How do you recognize that the disk is the bottleneck?</summary>

**Short answer.** Many tasks are in state D, `wa` is high in `vmstat`, and in `iostat -xz 1` the waiting time (`r_await`, `w_await`) and the queue (`aqu-sz`) are much higher than normal. `sudo iotop` or `pidstat -d 1` shows who causes it.

**Go deeper.** `%util` near 100 does **not** prove it for SSDs and RAID, because they do many things at the same time. In the cloud, look at the limits of the volume: the provider slows it down at a fixed number of operations. See [Disk: iostat](/linux/16-performance/#disk-iostat).

**They may ask next.** *And if `wa` is low?* `wa` is only counted when the CPU has nothing else to do. A busy CPU can hide it.

</details>

<details>
<summary><strong>Intermediate</strong> · What does "steal" mean in <code>top</code>?</summary>

**Short answer.** `st` is time in which the virtual machine wanted to run, but the host gave the CPU to somebody else. Above a few percent for a long time, the host is too full, or the credits of a small cloud machine are used up.

**Go deeper.** You cannot repair this inside of the machine. Move to another host, or take a larger or a fixed type of machine. See [CPU: which one, and who?](/linux/16-performance/#cpu-which-one-and-who).

**They may ask next.** *What are `us` and `sy`?* Time in programs and time in the kernel. Much `sy` means many system calls, or much work with memory or the network.

</details>

<details>
<summary><strong>Intermediate</strong> · A program ends with an unclear message. How do you find out what it wants?</summary>

**Short answer.** With `strace -f -o /tmp/t PROGRAM`, and then I read the file from the end. The last failed calls before the message are interesting: a file that is not there (`ENOENT`), or one that it may not open (`EACCES`).

**Go deeper.** `-f` follows the child processes, `-e trace=%file` shows only calls with files, and `-p PID` looks at a running process. `strace` makes a program much slower, so use it with care in production, or take tools with eBPF. Not each failed call is a fault: programs look for a library in many places. See [strace](/linux/17-tracing/#strace-read-your-first-trace).

**They may ask next.** *And a process that hangs?* `sudo strace -p PID` shows the call in which it waits, for example `read(7`. `ls -l /proc/PID/fd/7` says what number 7 is.

</details>

<details>
<summary><strong>Advanced</strong> · "Too many open files". Explain what you do.</summary>

**Short answer.** I look at which limit it is: `grep files /proc/PID/limits`. Then how many are open: `sudo ls /proc/PID/fd | wc -l`. And what they are: `sudo ls -l /proc/PID/fd`. If the number only grows, the program forgets to close them, and a higher limit only moves the crash.

**Go deeper.** For a service, the limit is `LimitNOFILE=` in the unit. `/etc/security/limits.conf` does not count for services, only for logins. A busy proxy needs many files in a normal way, two for each connection. See [Open file limits](/linux/17-tracing/#open-file-limits).

**They may ask next.** *Which system-wide limit is there, too?* `fs.file-max`, with the present use in `/proc/sys/fs/file-nr`.

</details>

<details>
<summary><strong>Advanced</strong> · When do you change a kernel parameter with <code>sysctl</code>?</summary>

**Short answer.** Only when I have measured a problem, and I understand which parameter belongs to it. I measure before and after, change one at a time, and write the reason into the file in `/etc/sysctl.d/`. I do not copy lists from the internet.

**Go deeper.** Many of these lists are for old kernels, and today the defaults are good. A typical justified change: `net.core.somaxconn` for a program with a very long queue of new connections, where `ss -lnt` shows a full queue. See [sysctl](/linux/17-tracing/#sysctl-settings-of-the-kernel).

**They may ask next.** *Your value is not there after the restart. Why?* Another file with a later name sets it again, or the module it belongs to is loaded later. `systemd-analyze cat-config sysctl.d` shows all of them in order.

</details>


## Scenarios: what do you do?

<details>
<summary><strong>Basic</strong> · "The disk is full." Go.</summary>

**Short answer.** `df -h` shows which filesystem, and `df -i` whether it is the inodes. `sudo du -xh --max-depth=1 / | sort -rh | head` leads me to the large directory. If `du` finds much less than `df`, I look for deleted open files with `sudo lsof +L1`.

**Go deeper.** For quick help, delete what is certainly not needed: `sudo apt clean`, `sudo journalctl --vacuum-size=500M`, old rotated logs. Never delete files of a database, not even those with "log" in their name. Then the reason: what grew, and why did nobody notice it? See [Is the disk full?](/linux/02-files/#is-the-disk-full-df-and-du).

**They may ask next.** *You must win space at once, and the log file is still open.* `sudo truncate -s 0 FILE`, not `rm`.

</details>

<details>
<summary><strong>Basic</strong> · "The website is down." Go.</summary>

**Short answer.** I test it myself, from outside: which error do I see? A timeout, "refused", a certificate, or a 502? This decides the way. Then on the server: is the service running, does it listen, what do its logs say, is the disk full, and what was changed last?

**Go deeper.** A 502 or 504 comes from the proxy: it works, but the program behind it does not. A 500 comes from the program itself. If the last change was a new version, I first go back to the old one, and I look for the reason after that. See [Paths for the most common reports](/linux/18-troubleshooting/#paths-for-the-most-common-reports).

**They may ask next.** *What do you tell the others meanwhile?* Short and regular: what is broken, what we know, what we do, and when the next message comes.

</details>

<details>
<summary><strong>Intermediate</strong> · "The website is slow, but only for some users."</summary>

**Short answer.** I look for what these users have in common: a place, a provider, a browser, IPv6, a certain account, one of our servers behind the load balancer. The access log with the time of each request, divided by server, often shows it at once.

**Go deeper.** One bad server among four makes a quarter of the requests slow. A large customer with much data is slow in the database. A region points to the network or to DNS. Look at the slowest 1% (*p99*), because the average hides these users. See [Faults that come and go](/linux/18-troubleshooting/#faults-that-come-and-go).

**They may ask next.** *How do you measure where the time goes for one request?* `curl -w` with `time_namelookup`, `time_connect`, `time_appconnect` and `time_starttransfer`.

</details>

<details>
<summary><strong>Intermediate</strong> · "You cannot log in with SSH any more, but the server answers to ping."</summary>

**Short answer.** I try `ssh -v` to see how far it gets. A timeout: firewall, or `sshd` listens elsewhere. Refused: `sshd` does not run. It hangs after the connection: the machine has no memory or its disk hangs. "Permission denied": key, user, or a locked account.

**Go deeper.** Then I go in by another way: the console of the provider, or a management card. There: `systemctl status ssh`, `df -h`, `free -h`, `journalctl -u ssh`. The answer to a ping comes from the kernel itself, so it says nothing about the programs. See [Read the error message](/linux/12-ssh/#read-the-error-message).

**They may ask next.** *It asks for a password, although you use a key.* The key was refused. Often the home directory or `~/.ssh` may be written by others.

</details>

<details>
<summary><strong>Intermediate</strong> · "Since the update last night, the service does not start."</summary>

**Short answer.** `systemctl status` and the log tell me the reason. The history (`/var/log/apt/history.log` or `dnf history`) tells me what was changed. If the service is urgent, I go back to the old version and hold it. Then I look for the reason on a test machine.

**Go deeper.** Typical reasons: an option in the configuration has a new name, a new default, a file `*.dpkg-dist` or `*.rpmnew` with changes that nobody took over, or a library with a new version. Most services have a test: `nginx -t`, `sshd -t`, `named-checkconf`. See [Configuration files](/linux/04-packages/#configuration-files).

**They may ask next.** *How do you prevent this?* Updates go first to a test group, and there is an automatic test after them.

</details>

<details>
<summary><strong>Intermediate</strong> · "The certificate has expired." What do you do now, and what after that?</summary>

**Short answer.** Now: check with `openssl s_client -connect HOST:443 -servername HOST </dev/null | openssl x509 -noout -dates`, then renew, reload the service, and check again **from outside**. After that: find out why the automatic renewal did not work, and add an alarm 14 days before the end.

**Go deeper.** The usual reasons: the renewal ran, but nobody reloaded the web server, so it still uses the old one in its memory. Or the port 80 for the check was closed. Or a second server was forgotten. See [Certificates](/linux/11-networking/#certificates-who-is-on-the-other-side).

**They may ask next.** *The new certificate works in the browser, but not in `curl`.* The certificate in the middle (intermediate) is missing. Browsers often find it by themselves.

</details>

<details>
<summary><strong>Intermediate</strong> · "The clock of the server is wrong." Why does this matter?</summary>

**Short answer.** Many things break in a strange way: certificates are "not yet valid", logins with Kerberos and codes from the phone fail, logs of several servers do not fit together, and clusters choose the wrong leader.

**Go deeper.** `timedatectl` shows whether the clock is synchronized, and `chronyc tracking` how large the difference is. If port 123 (UDP) to the outside is closed, it cannot work. Do not jump by an hour on a running database: let `chrony` correct it slowly. See [Is the clock right?](/linux/08-logs/#is-the-clock-right).

**They may ask next.** *Which time zone do you set on servers?* UTC everywhere. The person who reads can convert it.

</details>

<details>
<summary><strong>Intermediate</strong> · "A cron job has not run for three weeks, and nobody noticed it."</summary>

**Short answer.** First I repair the job and look at what is missing now. Then the real question: why did nobody notice? The success must be reported, not only the failure. A job that does not run cannot report a failure.

**Go deeper.** After each success, the job writes a time or calls an address. The monitoring gives an alarm when this sign is older than, for example, 26 hours. For backups, also check the size, and restore one from time to time. See [Logs and scheduled jobs](/linux/08-logs/).

**They may ask next.** *Where do you look for the reason of the missing run?* `journalctl -u cron`, the crontab itself, a locked or expired account, and an old lock file.

</details>

<details>
<summary><strong>Advanced</strong> · "The server starts to swap every afternoon, and then everything stands still."</summary>

**Short answer.** I look at what happens in the afternoon: `sar -r` and `sar -W` for the last days, then `ps aux --sort=-rss | head` or `atop` in that hour. Something grows, or something large starts. As quick help, I limit this one service with `MemoryMax=` and `MemorySwapMax=0`, so that it cannot push the machine into the swap. It may be killed then, but the others can live.

**Go deeper.** If a process grows day by day and never shrinks, it is a leak: a restart each night is a plaster, and the developers get the proof with numbers over time. If it is a report that starts at three o'clock, it needs less memory or another machine. See [Is this server short of memory?](/linux/23-memory/#is-this-server-short-of-memory).

**They may ask next.** *Would more swap help?* No, it would only take longer. Often it is better that one process is killed early.

</details>

<details>
<summary><strong>Advanced</strong> · "The load is 200, and nobody can log in any more."</summary>

**Short answer.** I use a session that is still open, or the console. Programs that do not need new processes help: the shell can read `/proc/loadavg` with `read`, and `echo` and `kill` are built in. Then I decide: too many processes (a fork bomb or a crash that repeats), or everything waits for a disk?

**Go deeper.** With many tasks in D, I repair the storage. If an NFS server is gone, `sudo umount -f /mnt/nfs` ends the waiting requests with an error (if it says "busy", `sudo umount -l`). With thousands of processes, I first stop the parent with SIGSTOP and then end the children, because otherwise new ones appear. `systemctl kill SLICE` or `loginctl terminate-user` ends a whole group. For the future: `TasksMax=`. See [No new process is possible](/linux/05-processes/#no-new-process-is-possible).

**They may ask next.** *Nothing helps.* Then restart with the magic keys (`s`, `u`, `b` in `/proc/sysrq-trigger`), so that the disks are at least written.

</details>

<details>
<summary><strong>Advanced</strong> · "Two servers are equal, but one has twice the response time."</summary>

**Short answer.** I do not believe "equal", I compare: packages, kernel, `sysctl -a`, limits, CPU model, `lscpu`, mount options, and the amount of work. `diff <(ssh a sysctl -a) <(ssh b sysctl -a)` finds much. Then I give both the same request and measure where the time goes.

**Go deeper.** Often it is one of these: another host with much steal, a RAID that is being rebuilt, a power profile of the CPU, a cold cache after a restart, or a DNS server that is not reachable. If I can, I swap the roles: does the fault stay with the machine, or go with the work? See [A load test that you can trust](/linux/16-performance/#a-load-test-that-you-can-trust).

**They may ask next.** *What if you find nothing?* Build this server new. That is allowed, but then write down that the reason is not known.

</details>

<details>
<summary><strong>Advanced</strong> · "Somebody ran <code>chmod -R 777 /etc</code>." How do you save the machine?</summary>

**Short answer.** I keep my open **root** session, because SSH and `sudo` may refuse now. (Without one, I need the console with the password of root, or a rescue system.) First the most important files by hand: `/etc/shadow` to 640, `/etc/sudoers` to 440, and the private host keys to 600. Then the rest from the package database or from a backup.

**Go deeper.** On Red Hat, `rpm --restore -a` sets the owners and modes of all packages again (older versions: `--setperms`). dpkg has no such command. There, compare with an equal machine: save `sudo getfacl -R /etc > modes.txt` there, copy it, and load it with `cd / && sudo setfacl --restore=/root/modes.txt`. (The names are stored without the first `/`, so it works only from `/`.) The clean way is a new server, because secrets were readable for all in the meantime. See [Mode bits](/linux/03-permissions/#mode-bits-r-w-x).

**They may ask next.** *How do you prevent this?* No daily work as root, changes only with a tool from Git, and a second person who reads them.

</details>


## How you work

<details>
<summary><strong>Intermediate</strong> · How do you make a risky change on a production server?</summary>

**Short answer.** I write a small plan before: what I change, how I see that it worked, how I go back, and at which point I go back. I try it on a test machine. Then one server first, I wait and look, and then the others. Somebody knows about it, and it happens at a time when people are there to help.

**Go deeper.** The way back must be tested, too. For changes that could lock me out, I start a timer that undoes them if I do not stop it. See [Before a change: write a plan](/linux/18-troubleshooting/#before-a-change-write-a-plan).

**They may ask next.** *Friday afternoon?* Only if waiting is more dangerous.

</details>

<details>
<summary><strong>Intermediate</strong> · Tell me about a hard fault that you solved.</summary>

**Short answer.** Take a real one, and tell it in five sentences: what the users saw, what you measured, which wrong idea you had first, what the reason was, and what you changed so that it does not come back. Two minutes are enough.

**Go deeper.** They do not want to hear about a hero. They want to see whether you check your ideas with facts, whether you talk to others, and whether you learn from it. If you have no job experience yet, tell a fault from your own lab, and say so. The [tasks page](/linux/96-interview-tasks/) gives you some. See also [A five-line incident review](/linux/18-troubleshooting/#8-a-five-line-incident-review).

**They may ask next.** *What would you do differently today?* Always prepare an answer to this.

</details>

<details>
<summary><strong>Intermediate</strong> · What do you say when you do not know the answer?</summary>

**Short answer.** I say it, and then I show how I would find out: "I do not know this option by heart. I would look into the man page of `ss`, and I would expect a filter for ports there." Guessing with great confidence is the worst answer.

**Go deeper.** Nobody knows everything. The question behind the question is: what do you do at night, alone, with a system that you do not know? A clear way of searching is worth more than a learned answer. See [Finding help offline](/linux/01-shell/#finding-help-offline).

**They may ask next.** *Think aloud.* The other person can only judge what they hear, and often gives a small hint.

</details>

<details>
<summary><strong>Intermediate</strong> · What is a good incident review?</summary>

**Short answer.** It describes what happened, with times, why it was possible, and what we change. It does not look for a guilty person. If one wrong command can stop everything, the system is the problem, not the person.

**Go deeper.** Each measure has a name and a date, or it will not happen. Good measures make the fault impossible or visible earlier. "We will be more careful" is not a measure. See [A five-line incident review](/linux/18-troubleshooting/#8-a-five-line-incident-review).

**They may ask next.** *What if a colleague made the mistake?* They tell it themselves, without fear, because otherwise the next one will be hidden.

</details>

<details>
<summary><strong>Advanced</strong> · What do you automate first, and what not?</summary>

**Short answer.** First, what is done often, what is dangerous when somebody forgets a step, and what must work at night. Not something that happens once a year and changes each time. There, a good written guide is enough.

**Go deeper.** The way is: do it by hand and write it down, then make a script with the same steps, then let it run by itself with a check at the end. An automatic process without monitoring makes the same mistake a hundred times, very quickly. See [Troubleshooting method](/linux/18-troubleshooting/).

**They may ask next.** *How do you know that it was worth it?* Compare the time that it saves in a year with the time for building and maintaining it.

</details>
