#!/usr/bin/env bash
# Tests your solution: sudo ./96-interview-tasks/check.sh NUMBER
. "$(dirname "$0")/../lib.sh"
good=0
bad=0
on() { ip netns exec "$@"; }
get() { on "$1" curl -s -m 2 "$2"; }
result() { if [ "$1" = 0 ]; then echo "OK       $2"; good=$((good + 1)); else echo "NOT YET  $2"; bad=$((bad + 1)); fi; }
works() { local text=$1; shift; "$@" >/dev/null 2>&1; result $? "$text"; }
fails() { local text=$1; shift; if "$@" >/dev/null 2>&1; then result 1 "$text"; else result 0 "$text"; fi; }
says() { [ "$(get "$1" "$2")" = "$3" ]; }

case "${1:-}" in
1)
  works "pc opens the web page of the server" says pc http://10.2.0.10/ "hello from server"
  ;;
2)
  works "r1 has the first address of the /25 on lan" sh -c 'ip -n r1 -4 addr show lan | grep -q "inet 192\.168\.50\.1/25 "'
  works "r1 has the first address of the /26 on dmz" sh -c 'ip -n r1 -4 addr show dmz | grep -q "inet 192\.168\.50\.129/26 "'
  works "pc has a /25 address" sh -c 'ip -n pc -4 addr show eth0 | grep -q "inet 192\.168\.50\..*/25"'
  works "server has a /26 address" sh -c 'ip -n server -4 addr show eth0 | grep -q "inet 192\.168\.50\..*/26"'
  target=$(ip -n server -4 -o addr show eth0 | awk '{sub("/.*", "", $4); print $4}')
  works "pc reaches the server" on pc ping -c 1 -W 1 "${target:-0.0.0.1}"
  ;;
3)
  works "staff1 reaches staff2" on staff1 ping -c 1 -W 1 10.0.10.12
  fails "guest does not reach staff1" on guest ping -c 1 -W 1 10.0.10.11
  fails "guest does not reach staff2" on guest ping -c 1 -W 1 10.0.10.12
  ;;
4)
  works "pc opens the page of server1" says pc http://10.2.0.10/ "hello from server1"
  works "pc opens the page of server2" says pc http://10.2.0.200/ "hello from server2"
  ;;
5)
  works "pc opens port 80" says pc http://10.2.0.10/ "hello from server"
  works "admin opens port 80" says admin http://10.2.0.10/ "hello from server"
  works "admin opens port 8080" says admin http://10.2.0.10:8080/ "hello from server"
  fails "pc does not open port 8080" get pc http://10.2.0.10:8080/
  works "admin can ping the server" on admin ping -c 1 -W 1 10.2.0.10
  fails "pc cannot ping the server" on pc ping -c 1 -W 1 10.2.0.10
  fails "the server cannot open a connection to pc" get server http://10.1.0.10/
  ;;
6)
  works "pc opens the page outside" says pc http://203.0.113.80/ "hello from outside"
  works "outside opens the page of pc through 203.0.113.1:8080" says outside http://203.0.113.1:8080/ "hello from pc"
  ;;
7)
  works "small page" says pc http://10.2.0.10/ "hello from server"
  works "large file, 2,000,000 bytes" sh -c '[ "$(ip netns exec pc curl -s -m 5 http://10.2.0.10/big.bin | wc -c)" = 2000000 ]'
  ;;
*)
  echo "Give a number from 1 to 7." >&2
  exit 1
  ;;
esac
echo "$good OK, $bad not yet"
[ "$bad" = 0 ]
