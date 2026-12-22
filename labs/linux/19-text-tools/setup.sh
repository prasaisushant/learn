#!/usr/bin/env bash
# Creates sample files for the text tools lab in ~/lab-text.
set -euo pipefail
lab="$HOME/lab-text"
mkdir -p "$lab"/{etc,logs,data,scripts}
cd "$lab"

cat > logs/app.log <<'EOF'
2026-03-01 10:00:01 INFO web started
2026-03-01 10:00:05 ERROR db connection refused
2026-03-01 10:00:09 INFO web GET /login 200
2026-03-01 10:01:12 WARN db slow query 950ms
2026-03-01 10:02:30 ERROR web GET /orders 500
2026-03-01 10:02:31 INFO db connected
2026-03-01 10:03:44 error cache timeout
2026-03-01 10:04:00 INFO web GET / 200
EOF

cat > data/servers.csv <<'EOF'
name,role,cpu,city
web1,web,4,berlin
web2,web,8,paris
db1,db,16,berlin
db2,db,16,paris
cache1,cache,2,berlin
EOF

cat > data/users.json <<'EOF'
[
  {"name": "mia", "role": "admin", "active": true},
  {"name": "leo", "role": "user", "active": false},
  {"name": "sam", "role": "user", "active": true}
]
EOF

cat > etc/app.conf <<'EOF'
# Web application
port = 8080
host = 127.0.0.1

# Database
db_host = db1
db_port = 5432
EOF
sed 's/8080/9090/' etc/app.conf > etc/app.conf.bak

printf '#!/usr/bin/env bash\necho hello\n' > scripts/run.sh
chmod 755 scripts/run.sh
printf 'old notes\n' > "logs/old report.txt"
: > data/empty.txt
head -c 3000000 /dev/zero > logs/debug.log
touch -d '30 days ago' "logs/old report.txt" logs/debug.log
echo "Lab ready in $lab"
