#!/usr/bin/env bash
# Creates ~/config-lab with two folders for repositories and a file with mixed line endings.
set -euo pipefail
lab="$HOME/config-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
mkdir work private
git init -q -b main work/website
git init -q -b main private/blog
cd work/website
printf '<h1>Blue Cup</h1>\r\n<p>Coffee 3.70</p>\r\n' > index.html
printf '#!/bin/sh\r\necho "delivered"\r\n' > deliver.sh
chmod +x deliver.sh
printf 'Coffee 3.70\nTea 3.10\n' > menu.txt
printf '\211PNG\r\n\032\n\000\000\000\rIHDR invented picture\r\n' > logo.png
git -c core.autocrlf=false add .
git -c user.name=Setup -c user.email=setup@example.com commit -q -m "Add the website"
echo "Created $lab"
