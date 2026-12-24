#!/bin/bash
# Removes everything that the tasks have made.
cd "$(dirname "$0")"
[ -f work/4/compose.yaml ] && docker compose -p task4 -f work/4/compose.yaml down > /dev/null 2>&1
docker rm -f task1 task3 task5 task6 task8-orders task8-stock > /dev/null 2>&1
docker network rm task8 > /dev/null 2>&1
docker rmi -f task1 task5 task6 > /dev/null 2>&1
rm -rf work
echo "Clean."
