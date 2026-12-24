#!/usr/bin/env bash
# A tiny private Git server over SSH, only for your own computer (127.0.0.1).
# Usage: server.sh start|stop DIRECTORY PORT
#        server.sh add-key DIRECTORY NAME read|write PUBLIC-KEY-FILE
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
action="$1"; dir="$2"
case "$action" in
start)
  port="$3"
  [ -x /usr/sbin/sshd ] || { echo "Please install the SSH server first: sudo apt install openssh-server"; exit 1; }
  mkdir -p "$dir/repos"
  touch "$dir/authorized_keys"
  chmod 600 "$dir/authorized_keys"
  [ -f "$dir/host_key" ] || ssh-keygen -q -t ed25519 -N '' -C 'lab server' -f "$dir/host_key"
  cat > "$dir/sshd_config" <<CONFIG
ListenAddress 127.0.0.1
Port $port
HostKey $dir/host_key
PidFile $dir/sshd.pid
AuthorizedKeysFile $dir/authorized_keys
PasswordAuthentication no
KbdInteractiveAuthentication no
UsePAM no
StrictModes no
CONFIG
  /usr/sbin/sshd -f "$dir/sshd_config" -E "$dir/sshd.log"
  echo "The server is listening on 127.0.0.1, port $port."
  ;;
stop)
  if [ -f "$dir/sshd.pid" ]; then kill "$(cat "$dir/sshd.pid")" 2> /dev/null || true; fi
  ;;
add-key)
  name="$3"; right="$4"; file="$5"
  case "$(cat "$file")" in
    ssh-*) ;;
    *) echo "This is not a public key. Give me the file that ends with .pub, never the other one."; exit 1 ;;
  esac
  # restrict: no shell, no forwarding. command: whatever the client asks for, only serve.sh runs.
  echo "restrict,command=\"bash $here/serve.sh $dir/repos $name $right\" $(cat "$file")" >> "$dir/authorized_keys"
  echo "Added: this key belongs to $name ($right)."
  ;;
esac
