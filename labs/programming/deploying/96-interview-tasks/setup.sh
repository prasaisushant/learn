#!/bin/bash
# setup.sh N   Copies task N into the folder work/N and starts it, if there is something to start.
cd "$(dirname "$0")"
docker version > /dev/null || { echo "Docker does not answer. Is it installed and running?"; exit 1; }
[ -d "start/$1" ] && [ -n "$1" ] || { echo "Use: ./setup.sh N, with N = 1, 3, 4, 5, 6 or 8"; exit 1; }
mkdir -p work
[ -d "work/$1" ] && { echo "work/$1 is already there. Run ./teardown.sh to start again."; exit 1; }
cp -r "start/$1" "work/$1"
cd "work/$1"
if [ "$1" = 1 ]; then printf 'CAFE=laptop\nDB_PASSWORD=swordfish\n' > .env; fi
if [ -x run.sh ]; then ./run.sh; fi
if [ -f compose.yaml ]; then docker compose -p task4 up -d; fi
echo "Task $1 is in work/$1"
