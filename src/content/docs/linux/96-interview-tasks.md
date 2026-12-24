---
title: Interview tasks
description: Practical Linux tasks as in an interview, each with a setup, a way to check the result, and a full solution.
sidebar:
  label: Interview tasks
  order: 101
---

*For Ubuntu 26.04 LTS. We ran the setup, the solution and the check of every task on such a machine.*

In many interviews, you get a terminal and a sentence such as "The service does not start. Please repair it." People then watch **how** you work. These tasks are made in the same way. Each one has five parts: the goal, a setup that prepares (or breaks) something, your task, a way to check the result, and a closed solution.

```cards
shield | Use a practice machine | The tasks use `sudo`, make users and break services. Take a virtual machine that you can delete. [How to get one](/linux/28-what-is-linux/#get-a-machine-for-practice)
clock | Set a clock | 10 minutes for a basic task, 20 for an intermediate one, 30 for an advanced one
eye | Look before you repair | Do not read the setup of a repair task too closely. It tells you the faults
folder | Names of its own | The tasks work only in directories such as `/srv/task3`, so that the clean-up cannot hit your own data
person | Speak aloud | Say what you expect before each command. This is what the other person wants to hear
```

Install once what the tasks need:

```bash
sudo apt update
sudo apt install -y acl strace lsof lvm2 mdadm curl python3 iptables openssh-server
```

| Task | Level | Topic |
| --- | --- | --- |
| [1. Read an access log](#1-read-an-access-log) | Basic | find, grep, awk |
| [2. Rename files safely](#2-rename-files-safely) | Basic | Shell |
| [3. A directory for a team](#3-a-directory-for-a-team) | Basic | Users and permissions |
| [4. The disk is full, but there is no large file](#4-the-disk-is-full-but-there-is-no-large-file) | Intermediate | Files, processes |
| [5. Make a service from a program](#5-make-a-service-from-a-program) | Intermediate | systemd |
| [6. A service that does not start](#6-a-service-that-does-not-start) | Intermediate | systemd, permissions |
| [7. A backup that runs by itself](#7-a-backup-that-runs-by-itself) | Intermediate | Shell, timers |
| [8. A new disk that can grow](#8-a-new-disk-that-can-grow) | Intermediate | Storage |
| [9. The client cannot reach the server](#9-the-client-cannot-reach-the-server) | Intermediate | Networking |
| [10. The key is refused](#10-the-key-is-refused) | Intermediate | SSH |
| [11. A firewall for a web server](#11-a-firewall-for-a-web-server) | Advanced | Firewalls |
| [12. A program that hangs](#12-a-program-that-hangs) | Advanced | Tracing |
| [13. Who killed my program?](#13-who-killed-my-program) | Advanced | Memory, control groups |
| [14. A disk of the mirror dies](#14-a-disk-of-the-mirror-dies) | Advanced | RAID |
| [15. Build a small container by hand](#15-build-a-small-container-by-hand) | Advanced | Containers |

## 1. Read an access log

**Basic** · find, grep, awk

**Goal.** You can answer questions about a log with a pipeline.

**Setup.** This makes a log with 5,000 lines in `/tmp/task1/access.log`:

```bash
mkdir -p /tmp/task1 && cd /tmp/task1
awk 'BEGIN { srand(7)
  split("/ /menu /login /cart /img/logo.png", p, " ")
  for (i = 0; i < 5000; i++) {
    ip = (rand() < 0.2) ? "203.0.113.9" : "10.0.5." int(rand() * 40 + 1)
    s = (rand() < 0.05 || (i > 3000 && i < 3300 && rand() < 0.6)) ? 500 : 200
    printf "%s - - [24/Dec/2026:%02d:%02d:%02d +0000] \"GET %s HTTP/1.1\" %d %d\n",
      ip, int(i/300), int(i/5)%60, (i*12)%60, p[int(rand()*5)+1], s, int(rand()*9000)
  } }' > access.log
head -2 access.log
```

**Your task.** Answer with one command each: (a) Which five addresses sent the most requests? (b) How many requests had the status 500? (c) In which hour were the most errors? (d) How many bytes did the server send in total? The last column has the bytes.

**How to check.** One address is far above all others, and one hour has about ten times as many errors as the rest.

<details>
<summary>Show the solution</summary>

```bash
cd /tmp/task1
awk '{print $1}' access.log | sort | uniq -c | sort -rn | head -5
awk '$9 == 500' access.log | wc -l
awk '$9 == 500 {split($4, t, ":"); print t[2]}' access.log | sort | uniq -c | sort -rn | head -3
awk '{sum += $10} END {print sum}' access.log
```

- (a) `awk` prints the first column, `sort` brings equal lines together, `uniq -c` counts them, `sort -rn` puts the largest number first.
- (b) Column 9 is the status. Do not simply use `grep 500`, because a size such as 1500 would also fit.
- (c) `$4` is `[24/Dec/2026:10:05:12`. `split` cuts it at each colon, and the second piece is the hour.
- (d) `awk` adds column 10 of each line, and prints the sum at the end (`END`).

**What they look for:** you look at one line first and count the columns, before you write the pipeline. More in [awk](/linux/19-text-tools/#awk-columns-and-sums).

**Clean up.** `cd; rm -r /tmp/task1`

</details>

## 2. Rename files safely

**Basic** · Shell

**Goal.** You can work with many files, also when their names have spaces.

**Setup.**

```bash
mkdir -p /tmp/task2 && cd /tmp/task2
touch -- "menu of monday.txt" "menu of tuesday.txt" prices.txt "-odd.txt" notes.md
echo old > prices.md
ls
```

**Your task.** Rename every `.txt` file to `.md`. No file may be lost, and a file that already exists must not be overwritten.

**How to check.** `ls /tmp/task2` shows six files. All end with `.md` except `prices.txt`, which had to stay, because `prices.md` already existed. `cat prices.md` still says `old`.

<details>
<summary>Show the solution</summary>

```bash
cd /tmp/task2
for f in ./*.txt; do
  mv -nv -- "$f" "${f%.txt}.md"
done
ls
```

- `./*.txt` finds the files. The `./` in front helps with the name `-odd.txt`, which would otherwise look like an option.
- `"$f"` in double quotes keeps a name with spaces together.
- `${f%.txt}` is the name without `.txt` at the end.
- `-n` never overwrites, `-v` shows each step, and `--` says "no more options from here".
- `prices.txt` keeps its name. Tell the person about it, because now somebody must decide which of the two files is the right one.

**What they look for:** the quotes, that you try it with `echo mv ...` first, and that you notice the file that stayed. More in [Wildcards](/linux/01-shell/#wildcards-and-braces-many-names-at-once).

**Clean up.** `cd; rm -r /tmp/task2`

</details>

## 3. A directory for a team

**Basic** · Users and permissions

**Goal.** Several people work on the same files, and nobody else can read them.

**Setup.**

```bash
sudo useradd -m tina && sudo useradd -m raj && sudo useradd -m guest1
sudo mkdir -p /srv/task3
```

**Your task.** Make a group `team` with Tina and Raj. Both may create, read and change **all** files in `/srv/task3`, also the files that the other one makes later. `guest1` may see nothing.

**How to check.** The first two commands work, and the last one ends with `Permission denied`:

```bash
sudo -u tina sh -c 'echo soup > /srv/task3/plan.txt'
sudo -u raj sh -c 'echo bread >> /srv/task3/plan.txt && cat /srv/task3/plan.txt'
sudo -u guest1 ls /srv/task3
```

<details>
<summary>Show the solution</summary>

```bash
sudo groupadd team
sudo gpasswd -a tina team
sudo gpasswd -a raj team
sudo chgrp team /srv/task3
sudo chmod 2770 /srv/task3
sudo setfacl -d -m g:team:rwX /srv/task3
getfacl /srv/task3
```

- `2770`: everything for the owner and the group, nothing for others. The `2` is set-GID, so new files belong to the group `team`.
- `setfacl -d` sets the **default** ACL. Without it, Tina's file would have the mode 644 with a usual umask of 022, and Raj could not change it.
- `X` (large) gives `x` only to directories.
- `sudo -u` reads the groups fresh. In real life, Tina and Raj must log in again.

**What they look for:** you think about files that are made **later**. More in [Shared directories](/linux/03-permissions/#shared-directories-and-special-files).

**Clean up.** `sudo userdel -r tina; sudo userdel -r raj; sudo userdel -r guest1; sudo groupdel team; sudo rm -r /srv/task3`

</details>

## 4. The disk is full, but there is no large file

**Intermediate** · Files, processes

**Goal.** You find lost disk space without a restart of the machine.

**Setup.** This makes a small filesystem of 200 MB and fills it:

```bash
sudo truncate -s 200M /var/tmp/task4.img
sudo mkfs.ext4 -q /var/tmp/task4.img
sudo mkdir -p /mnt/task4 && sudo mount -o loop /var/tmp/task4.img /mnt/task4
sudo systemd-run -q --unit=task4 bash -c 'exec 7> /mnt/task4/app.log; head -c 150M /dev/zero >&7; rm /mnt/task4/app.log; sleep infinity'
sleep 5; df -h /mnt/task4
```

**Your task.** `df` says that more than 150 MB are used. Find out who uses them, and free the space **without** ending the program.

**How to check.** `df -h /mnt/task4` shows only a few KB as used, and `systemctl is-active task4` still says `active`.

<details>
<summary>Show the solution</summary>

```bash
sudo du -sh /mnt/task4
sudo lsof -a +L1 /mnt/task4
PID=$(sudo lsof -t -a +L1 /mnt/task4 | head -1)
sudo ls -l /proc/$PID/fd/7
sudo truncate -s 0 /proc/$PID/fd/7
df -h /mnt/task4
```

- `du` finds nearly nothing, but `df` shows much. This difference is typical for a file that was deleted but is still open.
- `lsof +L1` lists open files with fewer than one name, so deleted ones. `-a` means "and": only those that are also on this filesystem. Without it, you see the files of the whole machine. The column `FD` shows the number, here `7w`, and `SIZE/OFF` the size.
- `/proc/PID/fd/7` leads to the file, although it has no name any more. `truncate -s 0` makes it empty, and the program works on.

**What they look for:** you know why `df` and `du` differ. And you add: "The real repair is that the program opens its log again after a rotation." More in [Deleting](/linux/02-files/#deleting-and-why-the-space-does-not-come-back).

**Clean up.** `sudo systemctl stop task4; sudo umount /mnt/task4; sudo rm /var/tmp/task4.img; sudo rmdir /mnt/task4`

</details>

## 5. Make a service from a program

**Intermediate** · systemd

**Goal.** A program runs as a proper service: it starts at the boot, comes back after a crash, and does not run as root.

**Setup.** A small web server, which today somebody starts by hand:

```bash
sudo mkdir -p /opt/task5 /srv/task5
echo 'Welcome to the shop' | sudo tee /srv/task5/index.html
sudo tee /opt/task5/run.sh > /dev/null <<'EOF'
#!/bin/bash
cd /srv/task5
exec python3 -m http.server "${PORT:-8000}"
EOF
sudo chmod 755 /opt/task5/run.sh
```

**Your task.** Write `shop.service`. It listens on port 8085, has a user of its own, starts at the boot, and comes back two seconds after a crash. It may write nowhere on the disk.

**How to check.**

```bash
curl -s localhost:8085
systemctl is-enabled shop
ps -o user= -p "$(systemctl show -p MainPID --value shop)"
sudo systemctl kill -s SIGKILL shop; sleep 5; curl -s localhost:8085
systemctl show shop -p ProtectSystem -p PrivateTmpEx
```

You see the text, `enabled`, a user that is **not** root, after the kill the text again, and then `strict` and `disconnected`.

<details>
<summary>Show the solution</summary>

```bash
sudo tee /etc/systemd/system/shop.service > /dev/null <<'EOF'
[Unit]
Description=Shop web page
After=network.target

[Service]
ExecStart=/opt/task5/run.sh
Environment=PORT=8085
DynamicUser=yes
Restart=on-failure
RestartSec=2
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=disconnected

[Install]
WantedBy=multi-user.target
EOF
sudo systemd-analyze verify /etc/systemd/system/shop.service
sudo systemctl daemon-reload
sudo systemctl enable --now shop
sleep 3
systemctl status shop --no-pager | head -5
```

- `DynamicUser=yes` makes a user while the service runs. A fixed user with `User=` is also right.
- `Restart=on-failure` starts it again after a crash or a kill, but not after a normal `stop`.
- `ProtectSystem=strict` makes the whole system read-only for this service. If it needs one directory, add `StateDirectory=` or `ReadWritePaths=`.
- `PrivateTmp=disconnected` gives it an own `/tmp` and `/var/tmp`, only in the memory. With `PrivateTmp=yes`, they would be directories on the disk. (Older systems know only `yes`.)
- The `exec` in the script is important: Python takes the place of the shell and gets SIGTERM directly.

**What they look for:** `daemon-reload`, `enable` **and** `start`, not root, and that you test the crash. More in [A complete service](/linux/07-systemd/#a-complete-service).

**Clean up.** `sudo systemctl disable --now shop; sudo rm -r /etc/systemd/system/shop.service /opt/task5 /srv/task5; sudo systemctl daemon-reload`

</details>

## 6. A service that does not start

**Intermediate** · systemd, permissions

**Goal.** You read the messages and repair one fault after the other.

**Setup.** Run it without reading it too closely:

```bash
sudo useradd -r -s /usr/sbin/nologin kitchen
sudo mkdir -p /opt/kitchen /var/lib/kitchen
printf '#!/usr/bin/pyton3\nimport time\nopen("/var/lib/kitchen/state", "a").write("start\\n")\nprint("kitchen is open", flush=True)\ntime.sleep(10**6)\n' | sudo tee /opt/kitchen/app > /dev/null
printf '[Unit]\nDescription=Kitchen\n[Service]\nUser=kitchen\nExecStart=/opt/kitchen/app\n[Install]\nWantedBy=multi-user.target\n' | sudo tee /etc/systemd/system/kitchen.service > /dev/null
sudo chmod 644 /opt/kitchen/app
sudo systemctl daemon-reload; sudo systemctl start kitchen; sleep 1; systemctl is-active kitchen
```

**Your task.** Make the service run, still as the user `kitchen`. There are three faults.

**How to check.** `systemctl is-active kitchen` says `active`, and `journalctl -u kitchen -n 3` shows `kitchen is open`.

<details>
<summary>Show the solution</summary>

**First fault.** `systemctl status kitchen` shows `status=203/EXEC`, and the journal says `Permission denied`. So systemd could not start the file at all. `ls -l` shows that the `x` is missing:

```bash
ls -l /opt/kitchen/app
sudo chmod 755 /opt/kitchen/app
sudo systemctl restart kitchen; sleep 1
journalctl -u kitchen -n 5 --no-pager
```

**Second fault.** It is 203 again, but now with `No such file or directory`. The file is there, so the message is about the program in its **first line**. It says `pyton3`:

```bash
head -1 /opt/kitchen/app
sudo sed -i '1s/pyton3/python3/' /opt/kitchen/app
sudo systemctl restart kitchen; sleep 1
journalctl -u kitchen -n 8 --no-pager
```

**Third fault.** Now Python runs, and it says `PermissionError: ... '/var/lib/kitchen/state'`. The directory belongs to root:

```bash
sudo chown kitchen:kitchen /var/lib/kitchen
sudo systemctl restart kitchen; sleep 1
systemctl is-active kitchen
```

**What they look for:** you read the message each time and change **one** thing. You do not run it as root "to make it work". An even better way for the third one is `StateDirectory=kitchen` in the unit, which makes the directory with the right owner. More in [Exit codes](/linux/07-systemd/#exit-codes).

**Clean up.** `sudo systemctl stop kitchen; sudo rm -r /etc/systemd/system/kitchen.service /opt/kitchen /var/lib/kitchen; sudo userdel kitchen; sudo systemctl daemon-reload`

</details>

## 7. A backup that runs by itself

**Intermediate** · Shell, timers

**Goal.** You write a small script that others can trust.

**Setup.**

```bash
sudo mkdir -p /srv/task7/data /srv/task7/backup
echo 'orders' | sudo tee /srv/task7/data/orders.txt
```

**Your task.** Write `/usr/local/sbin/backup-data`. It packs `/srv/task7/data` into `/srv/task7/backup/data-DATE.tar.gz`, keeps only the three newest archives, never runs twice at the same time, and leaves no half archive under the final name. It must fail loudly. Then let it run every night at 02:30, also when the machine was off at that time.

**How to check.** Start it five times. There are three archives, and the newest can be read:

```bash
for i in 1 2 3 4 5; do sudo /usr/local/sbin/backup-data; sleep 1; done
ls /srv/task7/backup
sudo tar -tzf "$(ls -t /srv/task7/backup/data-*.tar.gz | head -1)"
systemctl list-timers backup-data.timer --no-pager
```

Now test the hard parts. First, somebody else holds the lock (this fits a script that uses the lock file `/run/lock/backup-data.lock`). Then the data is missing:

```bash
sudo flock /run/lock/backup-data.lock sleep 5 & sleep 1
sudo /usr/local/sbin/backup-data; echo "ended with $?"; wait
sudo mv /srv/task7/data /srv/task7/data.off
sudo /usr/local/sbin/backup-data; echo "ended with $?"
sudo mv /srv/task7/data.off /srv/task7/data
ls -A /srv/task7/backup
```

Both times, you see a message and a number that is not 0. In the directory, there is no new and no hidden file.

<details>
<summary>Show the solution</summary>

```bash
sudo tee /usr/local/sbin/backup-data > /dev/null <<'EOF'
#!/bin/bash
set -euo pipefail
src=/srv/task7/data
dst=/srv/task7/backup
keep=3

exec 9> /run/lock/backup-data.lock
flock -n 9 || { echo "another backup is running" >&2; exit 1; }

tmp=$(mktemp "$dst/.tmp.XXXXXX")
trap 'rm -f "$tmp"' EXIT

tar -czf "$tmp" -C "$(dirname "$src")" "$(basename "$src")"
gzip -t "$tmp"
sync "$tmp"
mv "$tmp" "$dst/data-$(date +%Y%m%d-%H%M%S).tar.gz"

ls -1 "$dst"/data-*.tar.gz | sort -r | tail -n +$((keep + 1)) | xargs -r rm --
echo "backup ok"
EOF
sudo chmod 755 /usr/local/sbin/backup-data
sudo tee /etc/systemd/system/backup-data.service > /dev/null <<'EOF'
[Unit]
Description=Backup of /srv/task7/data

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/backup-data
EOF
sudo tee /etc/systemd/system/backup-data.timer > /dev/null <<'EOF'
[Unit]
Description=Backup of /srv/task7/data every night

[Timer]
OnCalendar=*-*-* 02:30:00
Persistent=true

[Install]
WantedBy=timers.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now backup-data.timer
sudo systemctl start backup-data.service
journalctl -u backup-data -n 3 --no-pager
```

- `flock -n 9` takes a lock on the open file number 9. If somebody else has it, the script ends. The kernel releases the lock by itself when the script ends, also after a crash.
- The archive is made under a hidden name in the same directory, and gets its final name only when it is complete. `gzip -t` tests it before.
- `trap ... EXIT` removes the half file after a failure.
- The names contain the date, so sorting by name is sorting by time. `tail -n +4` shows everything from the fourth line on, and `xargs -r` does nothing if the list is empty.
- `Persistent=true` makes up for a missed run.

**What they look for:** you say by yourself what is still missing: a copy on **another** machine, an alarm when no backup came, and a test of the restore. More in [Backups](/linux/25-storage-advanced/#backups-the-copy-that-saves-you).

**Clean up.** `sudo systemctl disable --now backup-data.timer; sudo rm -r /etc/systemd/system/backup-data.* /usr/local/sbin/backup-data /srv/task7; sudo systemctl daemon-reload`

</details>

## 8. A new disk that can grow

**Intermediate** · Storage

**Goal.** You bring a disk into use, and you make the filesystem larger while it is in use.

**Setup.** Two files play two disks:

```bash
sudo truncate -s 600M /var/tmp/d1.img /var/tmp/d2.img
D1=$(sudo losetup -f --show /var/tmp/d1.img); D2=$(sudo losetup -f --show /var/tmp/d2.img)
echo "Your disks: $D1 $D2"
```

**Your task.** Make a volume of 400 MB with LVM on the first disk, with ext4, mounted at `/srv/task8`. Write the line for `/etc/fstab`. Then the 400 MB are not enough: add the second disk, and grow the volume to 1 GB **without unmounting it**.

**How to check.** `findmnt /srv/task8` shows the mount, `df -h /srv/task8` about 1 GB, and `sudo findmnt --verify` reports no error for your line.

<details>
<summary>Show the solution</summary>

```bash
sudo pvcreate $D1
sudo vgcreate vgphotos $D1
sudo lvcreate -y -n photos -L 400M vgphotos
sudo mkfs.ext4 -q /dev/vgphotos/photos
sudo mkdir -p /srv/task8
UUID=$(sudo blkid -s UUID -o value /dev/vgphotos/photos)
echo "UUID=$UUID  /srv/task8  ext4  defaults,nofail  0  2" | sudo tee -a /etc/fstab
sudo systemctl daemon-reload
sudo findmnt --verify
sudo mount /srv/task8
df -h /srv/task8
```

Then grow it:

```bash
sudo pvcreate $D2
sudo vgextend vgphotos $D2
sudo lvextend -r -L 1G /dev/vgphotos/photos
df -h /srv/task8
sudo vgs vgphotos
```

- `pvcreate` prepares the disk, `vgcreate` makes the pool, and `lvcreate` cuts a volume out of it.
- The line in `/etc/fstab` uses the UUID, and `nofail`, so that the machine also starts without this disk.
- `mount /srv/task8` with only one word reads the line from `/etc/fstab`. So this is a test of your line.
- `lvextend -r` grows the volume and then the filesystem in it.

**What they look for:** you check with `lsblk` before each command that writes, and you test the line in `fstab` before a restart. More in [LVM](/linux/09-storage/#lvm-a-pool-of-space).

**Clean up.** `sudo umount /srv/task8; sudo sed -i '\#/srv/task8#d' /etc/fstab; sudo vgremove -y vgphotos; for f in d1 d2; do sudo losetup -j /var/tmp/$f.img | cut -d: -f1 | xargs -r sudo losetup -d; done; sudo rm /var/tmp/d1.img /var/tmp/d2.img; sudo rmdir /srv/task8; sudo systemctl daemon-reload`

</details>

## 9. The client cannot reach the server

**Intermediate** · Networking

**Goal.** You find a network fault layer by layer.

**Setup.** Two network namespaces play two machines, `client` and `server`. Your own network is not touched:

```bash
sudo ip netns add client; sudo ip netns add server
sudo ip link add c0 netns client type veth peer name s0 netns server
sudo ip -n client addr add 10.9.0.2/24 dev c0; sudo ip -n client link set c0 up
sudo ip -n server addr add 10.9.1.1/24 dev s0; sudo ip -n server link set s0 up; sudo ip -n server link set lo up
sudo ip netns exec server iptables -A INPUT -p tcp --dport 8080 -j DROP
sudo systemd-run -q --unit=task9 -p NetworkNamespacePath=/run/netns/server python3 -m http.server 8080 --bind 127.0.0.1 --directory /etc/alternatives
```

**Your task.** The server should have the address `10.9.0.1/24`. The client must get an answer from port 8080. There are three faults. You can start commands "on" a machine with `sudo ip netns exec client COMMAND`.

**How to check.** This prints `200`:

```bash
sudo ip netns exec client curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://10.9.0.1:8080/
```

<details>
<summary>Show the solution</summary>

**First fault: the address.** The client cannot even ping the server. The two addresses are in different networks:

```bash
sudo ip netns exec client ping -c 1 -W 1 10.9.0.1
sudo ip -n client -br addr; sudo ip -n server -br addr
sudo ip -n server addr del 10.9.1.1/24 dev s0
sudo ip -n server addr add 10.9.0.1/24 dev s0
sudo ip netns exec client ping -c 4 10.9.0.1
```

**Second fault: the firewall.** Ping works, but `curl` ends with a timeout. So something throws the packets away:

```bash
sudo ip netns exec client curl -s -m 3 http://10.9.0.1:8080/; echo "curl ended with $?"
sudo ip netns exec server iptables -L INPUT -n -v --line-numbers
sudo ip netns exec server iptables -D INPUT -p tcp --dport 8080 -j DROP
```

`curl` ends with 28, which means "timeout". The counter of the rule shows that packets really reached it.

**Third fault: the program.** Now it is "connection refused" (code 7). So the packet arrives, and nobody listens on this address:

```bash
sudo ip netns exec client curl -s -m 3 http://10.9.0.1:8080/; echo "curl ended with $?"
sudo ip netns exec server ss -tln
sudo systemctl stop task9
sudo systemd-run -q --unit=task9b -p NetworkNamespacePath=/run/netns/server python3 -m http.server 8080 --bind 10.9.0.1 --directory /etc/alternatives
sleep 3
```

`ss` shows `127.0.0.1:8080`. The program listens only for its own machine. We start it again with the right address.

**What they look for:** you use the kind of the error (no answer, timeout, refused) to know the layer, and you do not switch off the whole firewall. More in [What the error tells you](/linux/11-networking/#what-the-error-tells-you).

**Clean up.** `sudo systemctl stop task9 task9b; sudo ip netns del client; sudo ip netns del server`. A message that a unit is not loaded is fine.

</details>

## 10. The key is refused

**Intermediate** · SSH

**Goal.** You find out why a login with a key does not work.

**Setup.** A second SSH server on port 2299, so that your own login is safe:

```bash
sudo useradd -m -s /bin/bash cook
mkdir -p /tmp/task10 && ssh-keygen -q -t ed25519 -N '' -f /tmp/task10/key
sudo install -d -o cook -g cook -m 700 /home/cook/.ssh
sudo install -o root -g root -m 600 /tmp/task10/key.pub /home/cook/.ssh/authorized_keys
sudo chmod 777 /home/cook
printf 'Port 2299\nListenAddress 127.0.0.1\nPidFile none\nPasswordAuthentication no\nKbdInteractiveAuthentication no\nUsePAM yes\nAllowUsers waiter\n' | sudo tee /etc/ssh/task10.conf > /dev/null
sudo mkdir -p /run/sshd
sudo systemd-run -q --unit=task10 /usr/sbin/sshd -D -e -f /etc/ssh/task10.conf; sleep 1
```

**Your task.** Make this login work, without a password and without making anything less safe than needed. There are three faults:

```bash
ssh -i /tmp/task10/key -p 2299 -o StrictHostKeyChecking=accept-new cook@127.0.0.1 id
```

**How to check.** The command prints a line with `uid=...(cook)`.

<details>
<summary>Show the solution</summary>

The client says only `Permission denied (publickey)`. This is on purpose, so that strangers learn nothing. The reason stands in the log of the **server**:

```bash
sudo journalctl -u task10 -n 5 --no-pager
```

**First fault:** `User cook from 127.0.0.1 not allowed because not listed in AllowUsers`. We add the user, test the file, and start the server again:

```bash
sudo sed -i 's/^AllowUsers.*/AllowUsers waiter cook/' /etc/ssh/task10.conf
sudo sshd -t -f /etc/ssh/task10.conf
sudo systemctl stop task10
sudo systemd-run -q --unit=task10b /usr/sbin/sshd -D -e -f /etc/ssh/task10.conf
sleep 1
ssh -i /tmp/task10/key -p 2299 -o StrictHostKeyChecking=accept-new cook@127.0.0.1 id
sudo journalctl -u task10b -n 5 --no-pager
```

**Second fault:** `Could not open user 'cook' authorized keys '/home/cook/.ssh/authorized_keys': Permission denied`. The file belongs to root and has mode 600. So the user `cook` cannot read their own file:

```bash
sudo ls -l /home/cook/.ssh/authorized_keys
sudo chown cook:cook /home/cook/.ssh/authorized_keys
ssh -i /tmp/task10/key -p 2299 cook@127.0.0.1 id
sudo journalctl -u task10b -n 3 --no-pager
```

**Third fault:** `Authentication refused: bad ownership or modes for directory /home/cook`. With mode 777, everybody could put their own key there, so `sshd` refuses it:

```bash
sudo ls -ld /home/cook
sudo chmod 750 /home/cook
ssh -i /tmp/task10/key -p 2299 cook@127.0.0.1 id
```

**What they look for:** you look into the log of the server at once, and you do not switch on passwords or set `StrictModes no`. More in [Read the error message](/linux/12-ssh/#read-the-error-message).

**Clean up.** `sudo systemctl stop task10 task10b; sudo pkill -u cook; sleep 1; sudo userdel -r cook; sudo rm /etc/ssh/task10.conf; ssh-keygen -R '[127.0.0.1]:2299'; rm -r /tmp/task10`

</details>

## 11. A firewall for a web server

**Advanced** · Firewalls

**Goal.** You write a short set of rules that forbids by default, and you can explain each line.

**Setup.** Again two namespaces, so that you cannot lock yourself out. The "server" offers three ports:

```bash
sudo ip netns add client; sudo ip netns add server
sudo ip link add c0 netns client type veth peer name s0 netns server
sudo ip -n client addr add 10.9.0.2/24 dev c0; sudo ip -n client link set c0 up
sudo ip -n server addr add 10.9.0.1/24 dev s0; sudo ip -n server link set s0 up; sudo ip -n server link set lo up
for p in 22 443 5432; do
  sudo systemd-run -q --unit=task11-$p -p NetworkNamespacePath=/run/netns/server python3 -m http.server $p --directory /etc/alternatives
done
sudo systemd-run -q --unit=task11-c -p NetworkNamespacePath=/run/netns/client python3 -m http.server 9000 --directory /etc/alternatives
```

**Your task.** On the server: 443 is open for all, 22 only for `10.9.0.2`, and everything else is closed. The server itself may open connections to the outside. Ping works. Use `nft`.

**How to check.** From the client, 22 and 443 give `200`, and 5432 gives `000` after a timeout. From the server, port 9000 of the client gives `200`:

```bash
for p in 22 443 5432; do sudo ip netns exec client curl -s -m 2 -o /dev/null -w "$p %{http_code}\n" http://10.9.0.1:$p/; done
sudo ip netns exec server curl -s -m 2 -o /dev/null -w "out %{http_code}\n" http://10.9.0.2:9000/
sudo ip netns exec client ping -c 1 -W 1 10.9.0.1 | grep received
```

Is 22 really closed for **others**? The client gets a second address and tries again. Now 22 gives `000`, and 443 still gives `200`:

```bash
sudo ip -n client addr add 10.9.0.3/24 dev c0
for p in 22 443; do sudo ip netns exec client curl --interface 10.9.0.3 -s -m 2 -o /dev/null -w "$p from .3: %{http_code}\n" http://10.9.0.1:$p/; done
```

<details>
<summary>Show the solution</summary>

```bash
sudo tee /tmp/task11.nft > /dev/null <<'EOF'
flush ruleset
table inet filter {
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    ct state invalid drop
    iif "lo" accept
    meta l4proto { icmp, ipv6-icmp } accept
    tcp dport 443 accept
    ip saddr 10.9.0.2 tcp dport 22 accept
  }
  chain forward {
    type filter hook forward priority filter; policy drop;
  }
}
EOF
sudo ip netns exec server nft -c -f /tmp/task11.nft
sudo ip netns exec server nft -f /tmp/task11.nft
sudo ip netns exec server nft list ruleset
```

- `policy drop`: what no rule allows is thrown away.
- `established,related` lets the answers come back for connections that already exist. Without this line, the server could ask others but would never hear the answer.
- `iif "lo"`: programs on the server may talk to each other.
- ICMP carries important messages, and IPv6 does not work without it.
- There is no chain for `output`, so everything may go out.
- `nft -c` only checks the file. `flush ruleset` in the same file makes the change happen in one step.

On a real machine, the file is `/etc/nftables.conf`, and you do not flush the rules of Docker or `ufw` without thinking.

**What they look for:** the order of the lines, the stateful rule, and the question "How do I get back in if I make a mistake?" More in [nftables](/linux/13-firewalls/#nftables).

**Clean up.** `sudo systemctl stop 'task11-*'; sudo ip netns del client; sudo ip netns del server; sudo rm /tmp/task11.nft`

</details>

## 12. A program that hangs

**Advanced** · Tracing

**Goal.** You find out what a silent process waits for, without its source.

**Setup.**

```bash
mkdir -p /tmp/task12 && mkfifo /tmp/task12/orders
sudo systemd-run -q --unit=task12 python3 -c 'print("reading the settings", flush=True); s = open("/tmp/task12/orders").read(); print("got:", s, flush=True)'
sleep 2; systemctl is-active task12
```

**Your task.** The program runs, uses no CPU and writes nothing more. In which system call does it wait, and for which file? Then help it to finish, without killing it.

**How to check.** `journalctl -u task12 -n 3` contains a line that begins with `got:`.

<details>
<summary>Show the solution</summary>

```bash
PID=$(systemctl show -p MainPID --value task12)
sudo ps -o pid,stat,wchan:20,cmd -p $PID
sudo ls -l /proc/$PID/fd
sudo timeout 3 strace -p $PID
file /tmp/task12/orders
```

- `ps` shows the state `S`: it sleeps and waits. So it is not a CPU problem. `WCHAN` is the place in the kernel, here `wait_for_partner`: it waits for somebody at the other end.
- `strace` shows the call that has not come back yet: `openat(AT_FDCWD, "/tmp/task12/orders", O_RDONLY|O_CLOEXEC`. There is no result behind it.
- `file` says `fifo (named pipe)`. Opening such a pipe for reading waits until somebody opens it for writing.

So somebody must write into it:

```bash
echo 'two coffees' > /tmp/task12/orders
sleep 2; journalctl -u task12 -n 3 --no-pager
```

**What they look for:** you go from the state to the system call to the file, and you do not guess. In real life, the "pipe" is often a database, a lock or a DNS server. More in [A process that hangs](/linux/17-tracing/#a-process-that-hangs).

**Clean up.** `sudo systemctl stop task12; rm -r /tmp/task12`. A message that the unit is not loaded is fine.

</details>

## 13. Who killed my program?

**Advanced** · Memory, control groups

**Goal.** You prove why a process was ended, and you limit the damage.

**Setup.** A report needs more and more memory:

```bash
sudo tee /etc/systemd/system/report.service > /dev/null <<'EOF'
[Unit]
Description=Evening report
[Service]
MemoryMax=80M
MemorySwapMax=0
ExecStart=/usr/bin/python3 -c "import time; time.sleep(1); x = [bytearray(1024*1024) for i in range(300)]; print('report ready', flush=True)"
EOF
sudo systemctl daemon-reload; sudo systemctl start report; sleep 6; systemctl is-active report
```

**Your task.** (a) Prove from two places who ended the program and why. (b) Was the whole machine short of memory? (c) Give it as much as it needs, but not without a limit.

**How to check.** After `sudo systemctl start report`, the journal shows `report ready`.

<details>
<summary>Show the solution</summary>

```bash
systemctl status report --no-pager | head -8
systemctl show report -p Result -p ExecMainStatus -p MemoryMax
sudo journalctl -k --no-pager | grep -E 'oom-kill|Memory cgroup out of memory' | tail -2
free -h
```

(a) systemd says `Result=oom-kill` and the status 9 (SIGKILL). The kernel says `Memory cgroup out of memory: Killed process ... (python3)`. These are two independent proofs.

(b) No. The line of the kernel contains `CONSTRAINT_MEMCG`. So it was the limit of the group, 80 MB, and `free` shows enough `available`.

(c) The program needs about 300 MB for its data, and a bit for Python itself:

```bash
sudo mkdir -p /etc/systemd/system/report.service.d
printf '[Service]\nMemoryMax=400M\n' | sudo tee /etc/systemd/system/report.service.d/memory.conf
sudo systemctl daemon-reload
sudo systemctl reset-failed report
sudo systemctl start report; sleep 8
journalctl -u report -n 4 --no-pager
```

**What they look for:** you do not say "not enough RAM" before you have looked at whose limit it was. And you ask whether the report really must keep everything in memory. More in [The OOM killer](/linux/15-cgroups/#the-oom-killer).

**Clean up.** `sudo rm -r /etc/systemd/system/report.service /etc/systemd/system/report.service.d; sudo systemctl daemon-reload`

</details>

## 14. A disk of the mirror dies

**Advanced** · RAID

**Goal.** You replace a broken disk while the data stays in use.

**Setup.** Three files play three disks. The third one is the new disk:

```bash
sudo truncate -s 200M /var/tmp/r1.img /var/tmp/r2.img /var/tmp/r3.img
R1=$(sudo losetup -f --show /var/tmp/r1.img); R2=$(sudo losetup -f --show /var/tmp/r2.img); R3=$(sudo losetup -f --show /var/tmp/r3.img)
sudo mdadm --create /dev/md77 --run --level=1 --raid-devices=2 --metadata=1.2 $R1 $R2
sudo mkfs.ext4 -q /dev/md77; sudo mkdir -p /mnt/task14; sudo mount /dev/md77 /mnt/task14
echo 'important' | sudo tee /mnt/task14/file; sync
sudo mdadm /dev/md77 --fail $R2
echo "The new disk is $R3"
```

**Your task.** See which disk is broken, replace it with the new one, and wait until the mirror is complete. The filesystem stays mounted.

**How to check.** `cat /proc/mdstat` shows `[2/2] [UU]`, and `cat /mnt/task14/file` still says `important`.

<details>
<summary>Show the solution</summary>

```bash
cat /proc/mdstat
sudo mdadm --detail /dev/md77 | grep -E 'State|faulty|active'
sudo mdadm /dev/md77 --remove $R2
sudo mdadm /dev/md77 --add $R3
sudo mdadm --wait /dev/md77
cat /proc/mdstat
cat /mnt/task14/file
```

- `[2/1] [U_]` means: two disks wanted, one there. `(F)` stands behind the broken one.
- `--remove` takes it out of the array, and `--add` brings in the new one. The rebuild begins by itself.
- `--wait` returns when it has finished. With real disks, this takes hours.

**What they look for:** you check the **serial number** of the broken disk before somebody pulls it out (`lsblk -o NAME,SERIAL`), because pulling the wrong one takes away the last good copy, and the filesystem stops at once. And you ask how old the last backup is **before** the rebuild. More in [A disk dies](/linux/25-storage-advanced/#raid-a-disk-dies).

**Clean up.** `sudo umount /mnt/task14; sudo mdadm --stop /dev/md77; for f in r1 r2 r3; do sudo losetup -j /var/tmp/$f.img | cut -d: -f1 | xargs -r sudo losetup -d; done; sudo rm /var/tmp/r1.img /var/tmp/r2.img /var/tmp/r3.img; sudo rmdir /mnt/task14`

</details>

## 15. Build a small container by hand

**Advanced** · Containers

**Goal.** You show that a container is a normal process with a limited view.

**Setup.**

```bash
sudo apt install -y busybox-static
mkdir -p /tmp/task15/root/bin /tmp/task15/root/proc
cp "$(command -v busybox)" /tmp/task15/root/bin/busybox
for c in sh ps ls hostname; do ln -sf busybox /tmp/task15/root/bin/$c; done
```

**Your task.** Without Docker: start a process that has `/tmp/task15/root` as its root, its own host name `box`, its own process numbers and its own network. It may use at most 50 MB of memory.

**How to check.** Inside, `ps` shows only a few processes, beginning with PID 1, `hostname` prints `box`, `ls /` shows only `bin` and `proc`, and `busybox ip addr` shows only the card `lo`. For the limit: `systemctl show -p MemoryMax UNIT` in a second terminal prints `MemoryMax=52428800`. That is 50 times 1024 times 1024 bytes.

<details>
<summary>Show the solution</summary>

```bash
sudo systemd-run --pipe --wait -q -p MemoryMax=50M \
  unshare --pid --fork --uts --net --mount-proc=/tmp/task15/root/proc \
  chroot /tmp/task15/root /bin/sh -c 'hostname box; hostname; ls /; ps; busybox ip addr'
```

For the look from outside, give it a name (`--unit`), and let it live for a minute:

```bash
sudo systemd-run -q --unit=task15 -p MemoryMax=50M \
  unshare --pid --fork --uts --net --mount-proc=/tmp/task15/root/proc \
  chroot /tmp/task15/root /bin/sh -c 'hostname box; busybox sleep 60'
systemctl show -p MemoryMax task15
```

- `systemd-run -p MemoryMax=50M` puts everything into a control group with a limit.
- `unshare` makes new namespaces: `--pid` for the process numbers, `--uts` for the host name, and `--net` for the network. `--fork` is needed, because only a **child** gets the new process numbers.
- `--mount-proc=DIR` makes a namespace for mounts, too, and mounts a new `/proc` in this directory.
- `chroot` changes the root directory.
- `ps` reads `/proc`. Without a new `/proc` inside, it would show nothing. We saw two lines: the shell with PID 1, and `ps` itself.

What is missing for a real container: `pivot_root` in place of `chroot`, fewer capabilities, a filter for system calls, a user namespace, and image layers.

**What they look for:** you can say which part gives the **view** (namespaces) and which the **limit** (control group). More in [Build a container by hand](/linux/24-containers/#build-a-container-by-hand).

**Clean up.** `sudo systemctl stop task15; rm -r /tmp/task15`

</details>

## What to do after the tasks

Do a task again after a week, without the solution, and explain it to somebody. If nobody is there, explain it to an empty chair. And invent your own: break something on your practice machine, wait a day, and repair it. You will learn more from this than from reading.

```next
You have repaired services, disks, networks and logins, on a machine and not on paper.
Can you also explain it, in 30 seconds and without a terminal?
/linux/95-interview-questions/ | Interview questions
```
