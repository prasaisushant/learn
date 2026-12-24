#!/usr/bin/env bash
n=$1
ending=$2
for i in {1..$n}; do
  line="$line*"
done
echo $line
pattern="*.$ending"
for f in "$pattern"; do
  echo "file: $f"
done
cmd="ls -l | wc -l"
$cmd
