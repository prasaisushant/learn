#!/usr/bin/env bash
# Creates sample files for the shell lab in ~/lab-shell.
set -euo pipefail
lab="$HOME/lab-shell"
mkdir -p "$lab/logs"
cd "$lab"

# 600 predictable web log lines: address, time, method, path, status, bytes
awk 'BEGIN {
  split("/ /login /api/orders /api/users /static/app.js", p, " ")
  for (i = 1; i <= 600; i++) {
    ip = "192.0.2." (i % 7 + 10)
    s = 200
    if (i % 11 == 0) s = 404
    if (i % 25 == 0) s = 500
    printf "%s 10:%02d:%02d GET %s %d %d\n", ip, int(i/60), i%60, p[i % 5 + 1], s, 300 + (i * 37) % 900
  }
}' > logs/access.log

printf 'one\n' > "logs/old report.txt"
printf 'two\n' > logs/notes.txt
echo "Lab ready in $lab"
