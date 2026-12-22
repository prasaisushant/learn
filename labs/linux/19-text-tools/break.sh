#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/lab-text"
[ -d "$lab" ] || { echo "Run setup.sh first" >&2; exit 1; }
cd "$lab"
mkdir -p cache
cat > logs/errors.log <<'EOF'
2026-03-01 10:00:05 ERROR db connection refused
2026-03-01 10:02:30 ERROR web GET /orders 500
2026-03-01 10:02:55 ERROR db connection refused
2026-03-01 10:03:44 error cache timeout
2026-03-01 10:05:10 ERROR db connection refused
2026-03-01 10:06:00 INFO web started
EOF
touch session.tmp
touch -d '20 days ago' "cache/old data.tmp" cache/upload.tmp
cat > scripts/report.sh <<'EOF'
#!/usr/bin/env bash
cd ~/lab-text || exit 1
echo "Errors per component:"
grep 'ERROR' logs/errors.log | awk '{print $4}' | uniq -c
echo "Temporary files older than 7 days:"
find . -name *.tmp -mtime +7 | xargs ls
EOF
chmod 755 scripts/report.sh
echo "Broken. Run: ~/lab-text/scripts/report.sh"
