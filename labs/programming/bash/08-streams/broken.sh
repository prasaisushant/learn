#!/usr/bin/env bash
printf 'espresso;250\nlatte;420\ncake;390\n' > prices.txt
echo "Searching..."
while IFS=';' read -r name price; do
  if [[ $price > 300 ]]; then
    echo "$name" > expensive.txt
  fi
done < prices.txt | sort
echo "$(cat expensive.txt | wc -l) drinks found" >> expensive.txt
cat missing.txt 2>&1 >> expensive.txt
