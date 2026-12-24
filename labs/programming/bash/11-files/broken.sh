#!/usr/bin/env bash
dir=$1
count=0
for f in $(find $dir -name *.png); do
  count=$(( count + 1 ))
done
echo "$count photos"
echo "In all directories:" $dir/**/*.png
for f in $dir/*.jpg; do
  echo "Size of $f: $(ls -l $f | cut -d' ' -f5)"
done
