#!/bin/bash
# check.sh N   Tests your solution of task N in work/N.
cd "$(dirname "$0")/work/$1" 2> /dev/null && [ -n "$1" ] || { echo "Run ./setup.sh $1 first."; exit 1; }
BAD=0
is() { # is "what" CONDITION...
  local what=$1; shift
  if "$@" > /dev/null 2>&1; then echo "good  $what"; else echo "BAD   $what"; BAD=1; fi
}
get() { curl -s -m 10 "$@"; }

case $1 in
1)
  docker rm -f task1 > /dev/null 2>&1
  is "the image is built" docker build -q -t task1 .
  [ $BAD = 1 ] && { echo "Task 1: not yet."; exit 1; }
  docker run -d --name task1 -p 8201:3000 -e CAFE=Harbour task1 > /dev/null
  sleep 2
  is "it answers" grep -q Harbour <(get http://localhost:8201/)
  is "it does not run as root" test "$(docker exec task1 id -u)" != 0
  FILES=$(docker export task1 | tar t)
  is "no .env in the image" test -z "$(grep -E '(^|/)\.env$' <<< "$FILES")"
  is "no tests in the image" test -z "$(grep 'server.test.js' <<< "$FILES")"
  is "no development packages" test -z "$(grep 'node_modules/typescript/package.json' <<< "$FILES")"
  START=$(date +%s); docker stop task1 > /dev/null
  is "it stops within 3 seconds" test $(($(date +%s) - START)) -le 3
  is "exit code 0" test "$(docker inspect -f '{{.State.ExitCode}}' task1)" = 0
  echo "// changed" >> server.js
  is "a change in server.js keeps the packages in the cache" bash -c "docker build --progress plain . 2>&1 | grep -A1 'RUN.*npm ci' | grep -q CACHED"
  sed -i '$d' server.js ;;
3)
  U=http://localhost:8203
  is "the start page" grep -q 'id="app"' <(get $U/)
  is "/menu/cakes gives the start page" grep -q 'id="app"' <(get $U/menu/cakes)
  is "/menu/cakes has the code 200" test "$(get -o /dev/null -w '%{http_code}' $U/menu/cakes)" = 200
  is "a missing file in /assets has the code 404" test "$(get -o /dev/null -w '%{http_code}' $U/assets/old.js)" = 404
  is "/assets is cached for a year" grep -qi 'cache-control:.*max-age=31536000' <(get -I $U/assets/index-9f3a1c.js)
  is "the start page is always checked again" grep -qi 'cache-control:.*no-cache' <(get -I $U/)
  is "also under /menu/cakes" grep -qi 'cache-control:.*no-cache' <(get -I $U/menu/cakes) ;;
4)
  is "the page works" grep -q 'Tables free: 7' <(get http://localhost:8204/)
  is "a missing address also goes to index.php" grep -q 'Tables free' <(get http://localhost:8204/tomorrow) ;;
5)
  is "the memory limit is still 512 MB" test "$(docker inspect -f '{{.HostConfig.Memory}}' task5)" = 536870912
  seq 300 | xargs -P 16 -I{} curl -s -o /dev/null -m 10 http://localhost:8205/order
  is "it lives after 300 orders" test "$(docker inspect -f '{{.State.Running}}' task5)" = true
  HEAP=$(get http://localhost:8205/heap)
  is "the heap uses 50 to 80 percent of the limit (it has ${HEAP:-no} MB)" test "${HEAP:-0}" -ge 256 -a "${HEAP:-0}" -le 410 
  is "the size is not written as a fixed number" test -z "$(docker exec task5 cat /proc/1/cmdline | tr '\0' '\n' | grep Xmx)" ;;
6)
  docker rm -f task6 > /dev/null 2>&1
  is "the image is built" docker build -q -t task6 .
  docker run -d --name task6 -p 8206:3000 task6 > /dev/null
  sleep 1
  curl -s -m 15 http://localhost:8206/ > answer.txt &
  sleep 1
  START=$(date +%s); docker stop task6 > /dev/null; TIME=$(($(date +%s) - START))
  wait
  is "the guest has paid" grep -q paid answer.txt
  is "it stops within 5 seconds (needed $TIME)" test $TIME -le 5
  is "exit code 0" test "$(docker inspect -f '{{.State.ExitCode}}' task6)" = 0
  is "start.sh still sets the time zone" grep -q TZ=Europe/Oslo start.sh
  rm -f answer.txt ;;
8)
  START=$(date +%s%N)
  seq 12 | xargs -P 12 -I{} curl -s -m 10 -o /dev/null -w '%{http_code}\n' http://localhost:8208/ > codes.txt
  TIME=$((($(date +%s%N) - START) / 1000000))
  is "12 orders at once in less than 1 second (needed $TIME ms)" test $TIME -lt 1000
  is "all have the code 200" test "$(grep -c 200 codes.txt)" = 12
  rm -f codes.txt ;;
*) echo "Task $1 has no test. Compare with the solution." ;;
esac
[ $BAD = 0 ] && echo "Task $1: done." || { echo "Task $1: not yet."; exit 1; }
