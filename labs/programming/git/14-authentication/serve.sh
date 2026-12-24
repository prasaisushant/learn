#!/usr/bin/env bash
# Runs on the "server" for every login: serve.sh REPOS NAME read|write
# It does what GitHub does: the key says who you are, then the right is checked.
repos="$1"; name="$2"; right="$3"
wanted="${SSH_ORIGINAL_COMMAND:-}"
if [ -z "$wanted" ]; then
  echo "Hi $name! You've successfully authenticated, but this server does not provide shell access."
  exit 1
fi
if [[ "$wanted" =~ ^git-(upload|receive)-pack\ \'/?([a-z0-9-]+\.git)\'$ ]]; then
  what="${BASH_REMATCH[1]}"; repo="${BASH_REMATCH[2]}"
else
  echo "ERROR: Command not allowed." >&2
  exit 1
fi
[ -d "$repos/$repo" ] || { echo "ERROR: Repository not found." >&2; exit 1; }
if [ "$what" = receive ] && [ "$right" != write ]; then
  echo "ERROR: Permission to $repo denied to $name." >&2
  exit 1
fi
exec git "$what-pack" "$repos/$repo"
