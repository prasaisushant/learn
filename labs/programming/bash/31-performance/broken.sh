#!/usr/bin/env bash
for i in $(seq 1 $(ls *.JPG | wc -l)); do
  f=$(ls *.JPG | head -n 1)
  new=$(echo $f | sed 's/.JPG/.jpg/' | tr ' ' '_')
  mv "$f" "$new"
  echo "$(date +%H:%M) $new" >> rename.log
done
