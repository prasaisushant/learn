#!/usr/bin/env bash
set -e
trap 'rm -rf /tmp/sort.$$; rm -rf sort.lock; echo tidied up' EXIT
trap 'echo stop' INT TERM
mkdir sort.lock
mkdir /tmp/sort.$$
sort "$1" > /tmp/sort.$$/out
sleep 2
mv /tmp/sort.$$/out "$1"
