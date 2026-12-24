#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-signatures"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
for who in mira lena stranger; do ssh-keygen -q -t ed25519 -N "" -C "$who" -f "$who"; done
git init -q -b main shop
cd shop
git config gpg.format ssh
git config gpg.ssh.allowedSignersFile .allowed_signers
{ printf 'mira@example.com namespaces="git" %s\n' "$(cut -d' ' -f1,2 ../mira.pub)"
  printf 'lena@example.com namespaces="git" %s\n' "$(cut -d' ' -f1,2 ../lena.pub)"; } > .allowed_signers
save() { # name key or "-" message
  local sign=(--no-gpg-sign)
  [ "$2" = - ] || sign=(-S"../$2")
  git add .
  git -c user.name="${1^}" -c user.email="$1@example.com" commit -q "${sign[@]}" -m "$3"
}
save mira mira "Add the list of keys"
echo "Coffee 3.70" > menu.txt; save lena lena "Add the menu"
echo "Tea 3.10" >> menu.txt; save mira mira "Sell tea"
echo "IBAN: XX00 0000 1111" > payment.txt; save mira - "Change the bank account"
echo "Cocoa 3.90" >> menu.txt; save lena lena "Sell cocoa"
echo "Juice 3.30" >> menu.txt; save lena stranger "Sell juice"
echo "Staff: free" >> menu.txt; save mira lena "Free coffee for the staff"
rm ../mira ../lena ../stranger
echo "Broken. The repository is $lab/shop"
