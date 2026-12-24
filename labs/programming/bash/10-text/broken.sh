#!/usr/bin/env bash
printf 'greeting=Hello = welcome\nlogo=/srv/img/cup.old.png\n' > shop.conf
while read -r line; do
  key=${line%=*}
  value=${line##*=}
  echo "${key^}: $value"
done < shop.conf
logo=${value%%.*}
echo "logo without extension: $logo"
echo "extension: ${value#*.}"
