#!/usr/bin/env bash
branch= "market"
dir=~/bash/orders
Date=$(date +%Y)
mkdir -p $dir
file="$dir/$branch_$date.txt"
echo "Order for $Branch" > "$file"
echo 'Created: $file'
