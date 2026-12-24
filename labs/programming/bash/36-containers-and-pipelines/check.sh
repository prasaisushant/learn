#!/usr/bin/env bash
# Use: bash check.sh ~/bash/entrypoint.sh     (needs no Docker)
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")
workdir
mkdir path
cat > path/cup-server <<'E2'
#!/usr/bin/env bash
echo "server port=$PORT password=${DB_PASSWORD-none} file=${DB_PASSWORD_FILE-none} args=$*"
E2
printf '#!/usr/bin/env bash\necho "$$"\n' > path/my-pid
chmod +x path/*
PATH=$PWD/path:$PATH
unset PORT DB_PASSWORD DB_PASSWORD_FILE WAIT_FOR WAIT_SECONDS
check "defaults, the server is started" "server port=8080 password=none file=none args=" "$(bash "$s" 2>/dev/null)"
check "options go to the server" "server port=9000 password=none file=none args=--verbose a b" "$(PORT=9000 bash "$s" --verbose "a b" 2>/dev/null)"
check "another command" "hello  you" "$(bash "$s" echo "hello  you" 2>/dev/null)"
printf 'top secret\n' > pw
check "password from a file" "server port=8080 password=top secret file=none args=" "$(DB_PASSWORD_FILE=pw bash "$s" 2>/dev/null)"
codes=
for e in PORT=0 PORT=70000 PORT=abc 'PORT=a[$(touch HACKED)]' DB_PASSWORD_FILE=/none "DB_PASSWORD_FILE=pw|DB_PASSWORD=x"; do
  IFS="|" read -r -a set <<< "$e"
  env "${set[@]}" bash "$s" > /dev/null 2> err; codes+="$?/$(wc -l < err) "
done
check "wrong settings: code 2 and one line" "2/1 2/1 2/1 2/1 2/1 2/1 no" "$codes$([[ -e HACKED ]] && echo yes || echo no)"
bash "$s" my-pid > pid 2>/dev/null & wait $!
check "exec: the program has the number of the script" "$!" "$(cat pid)"
from=$SECONDS
WAIT_FOR=127.0.0.1:1 WAIT_SECONDS=2 bash "$s" > out 2>/dev/null; code=$?
(( SECONDS - from <= 5 )) && short=yes || short=no
check "waiting has an end" "code 1, 0 bytes, yes" "code $code, $(wc -c < out) bytes, $short"
{ sleep 1; exec python3 -m http.server 8097 --bind 127.0.0.1; } > /dev/null 2>&1 & web=$!
WAIT_FOR=127.0.0.1:8097 WAIT_SECONDS=10 bash "$s" > out 2>/dev/null
check "waits until the other side is there" "server port=8080 password=none file=none args=" "$(cat out)"
kill "$web" 2>/dev/null
finish
