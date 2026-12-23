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
# Small files for the short examples on the page
small="${HOME:?}/lab-text-small"
mkdir -p "$small"
printf 'id=42 time=350ms\nid=7 time=1200ms\n' > "$small"/lg
printf 'user="amy" role="admin"\n' > "$small"/g
printf -- '-----BEGIN CERT-----\nAAA\n-----END CERT-----\nsome text\n-----BEGIN CERT-----\nBBB\n-----END CERT-----\n' > "$small"/b.pem
printf 'Port 22\nPermitRootLogin yes\n' > "$small"/s.conf
printf 'web 10\ndb 5\nweb 7\n' > "$small"/c
printf 'web1,web,4\nweb2,web,2\ndb1,db,16\ncache1,cache,8\ncache2,cache,2\n' > "$small"/s.csv
printf 'web1 10.0.0.1 up\ndatabase2 10.0.0.22 down\n' > "$small"/t
printf 'a\nb\nc\n' > "$small"/l1
printf 'b\nc\nd\n' > "$small"/l2
printf 'port = 80\nhost = a\nuser = x\n' > "$small"/o1
printf 'port = 8080\nhost = a\nuser = x\nmode = b\n' > "$small"/o2
printf '{"items":[{"name":"web1","state":"running","ip":"10.0.0.4"},{"name":"web2","state":"stopped","ip":"10.0.0.5"}]}\n' > "$small"/j
echo "Lab ready in $lab and $small"
