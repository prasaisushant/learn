#!/usr/bin/env bash
# servers.sh start|stop: four small practice "servers" on your own computer.
# They listen only on 127.0.0.1. Nothing outside of ~/servers is changed, and no root is needed.
set -euo pipefail
umask 077
root=${SERVERS:-$HOME/servers}
names=(web1 web2 web3 till1)
first_port=${FIRST_PORT:-2201}

stop() {
  local f
  for f in "$root"/*/sshd.pid; do
    [[ -e $f ]] || continue
    # after a restart of the computer, the number may belong to another program
    if grep -qa sshd "/proc/$(< "$f")/cmdline" 2> /dev/null; then kill "$(< "$f")" 2> /dev/null || true; fi
    rm -f "$f"
  done
  return 0
}

start() {
  local i name dir
  command -v sshd > /dev/null || PATH=$PATH:/usr/sbin
  command -v sshd > /dev/null || { echo "needs: sudo apt install openssh-server" >&2; exit 1; }
  mkdir -p "$root"
  chmod 700 "$root"
  [[ -e $root/key ]] || ssh-keygen -q -t ed25519 -N '' -f "$root/key" -C practice
  : > "$root/ssh_config"
  : > "$root/known_hosts"
  for i in "${!names[@]}"; do
    name=${names[i]}
    dir=$root/$name
    mkdir -p "$dir/bin" "$dir/app"
    [[ -e $dir/hostkey ]] || ssh-keygen -q -t ed25519 -N '' -f "$dir/hostkey"
    printf '#!/bin/sh\necho %s\n' "$name" > "$dir/bin/hostname"
    # each "server" is a directory: commands run in there
    cat > "$dir/bin/enter" <<END
#!/bin/sh
export HOME='$dir' PATH='$dir/bin':\$PATH
cd "\$HOME" || exit 1
if [ -n "\${SSH_ORIGINAL_COMMAND:-}" ]; then exec bash -c "\$SSH_ORIGINAL_COMMAND"; fi
exec bash
END
    chmod +x "$dir/bin/hostname" "$dir/bin/enter"
    [[ -e $dir/app/version ]] || echo "1.2.0" > "$dir/app/version"
    cat > "$dir/sshd_config" <<END
ListenAddress 127.0.0.1
Port $((first_port + i))
HostKey $dir/hostkey
PidFile $dir/sshd.pid
AuthorizedKeysFile $root/key.pub
PasswordAuthentication no
KbdInteractiveAuthentication no
UsePAM no
StrictModes no
MaxSessions 20
Subsystem sftp /usr/lib/openssh/sftp-server
ForceCommand $dir/bin/enter
END
    "$(command -v sshd)" -f "$dir/sshd_config" -E "$dir/sshd.log"
    cat >> "$root/ssh_config" <<END
Host $name
  HostName 127.0.0.1
  Port $((first_port + i))
END
    printf '[127.0.0.1]:%s %s\n' "$((first_port + i))" "$(cut -d' ' -f1,2 "$dir/hostkey.pub")" >> "$root/known_hosts"
  done
  cat >> "$root/ssh_config" <<END
Host broken1
  HostName 127.0.0.1
  Port 1
Host ${names[*]} broken1
  IdentityFile $root/key
  IdentitiesOnly yes
  UserKnownHostsFile $root/known_hosts
  BatchMode yes
  ConnectTimeout 5
END
  echo "running: ${names[*]}"
}

case ${1:-} in
  start) stop; start ;;
  stop) stop; echo "stopped" ;;
  *) echo "usage: servers.sh start|stop" >&2; exit 2 ;;
esac
