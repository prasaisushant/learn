#!/usr/bin/env bash
sleep 1   # the database needs a moment
echo "Password is $DB_PASSWORD"
CMD="./server.sh $@"
$CMD | tee -a server.log
