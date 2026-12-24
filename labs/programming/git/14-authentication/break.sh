#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
lab="$HOME/broken-ssh"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
[ -x /usr/sbin/sshd ] || { echo "Please install the SSH server first: sudo apt install openssh-server"; exit 1; }
mkdir -p "$lab/server/repos" "$lab/keys"
cd "$lab"
git init -q --bare -b main server/repos/menu.git
bash "$here/server.sh" start "$lab/server" 2223 > /dev/null
ssh-keygen -q -t ed25519 -N '' -C 'lena private' -f keys/lena_private
ssh-keygen -q -t ed25519 -N '' -C 'lena work' -f keys/lena_work
bash "$here/server.sh" add-key "$lab/server" lena-private read keys/lena_private.pub > /dev/null
bash "$here/server.sh" add-key "$lab/server" lena-bluecup write keys/lena_work.pub > /dev/null
cat > ssh_config <<CONFIG
Host shop
    HostName 127.0.0.1
    Port 2223
    IdentityFile $lab/keys/lena_private
    IdentitiesOnly yes
    UserKnownHostsFile $lab/known_hosts
    StrictHostKeyChecking accept-new
    LogLevel ERROR
CONFIG
git init -q -b main lena
cd lena
git config user.name Lena
git config user.email lena@example.com
git config core.sshCommand "ssh -F $lab/ssh_config"
git remote add origin shop:menu.git
echo 'Coffee 3.50' > menu.txt
git add .
git commit -q -m "Add the menu"
chmod 644 "$lab/keys/lena_work"
echo "Broken. Lena's repository is $lab/lena, her SSH settings are in $lab/ssh_config"
