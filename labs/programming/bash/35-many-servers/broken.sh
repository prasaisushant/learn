#!/usr/bin/env bash
file="site/old page.html"
cat hosts | while read host; do
  ssh $host "rm -f $file"
  if [ $? = 0 ]; then
    echo "$host: deleted"
  fi
done
echo "done"
