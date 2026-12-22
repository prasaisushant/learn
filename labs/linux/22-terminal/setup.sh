#!/usr/bin/env bash
# Creates files for the terminal lab in ~/lab-term. Needs tmux, vim and python3.
set -euo pipefail
lab="$HOME/lab-term"
mkdir -p "$lab/www"
{
  echo "# servers"
  for i in 1 2 3 4 5; do echo "server$i = 10.0.0.$i port 80"; done
  echo "# end"
} > "$lab/servers.conf"
echo "Hello World" > "$lab/www/index.html"
echo "Lab ready in $lab"
