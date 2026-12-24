#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
source "$(dirname "$0")/server.sh"
lab="$HOME/broken-pr"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
make_server server.git
git clone -q server.git lena 2> /dev/null
cd lena
git switch -q -C main
git config user.name Lena
git config user.email lena@example.com
export PR_BUTTON=yes
printf 'Coffee 3.70\nTea 3.10\n' > menu.txt
git add .
git commit -q -m "Add the menu"
git push -q -u origin main
git switch -q -c online-orders
printf 'Orders: open\n' > orders.txt
git add .
git commit -q -m "Accept orders"
printf 'Orders: open\nPay at the counter\n' > orders.txt
git commit -q -am "Pay at the counter"
git push -q -u origin online-orders 2> /dev/null
git switch -q -c order-mail
printf 'Thank you for your order!\n' > mail.txt
git add .
git commit -q -m "Send a mail after each order"
git push -q -u origin order-mail 2> /dev/null
git switch -q main
git merge -q --squash online-orders > /dev/null
git commit -q -m "Accept orders" -m "* Accept orders
* Pay at the counter"
printf 'Orders: open\nPay at the counter or by card\n' > orders.txt
git commit -q -am "Pay by card, too"
git push -q origin main
git push -q origin --delete online-orders
git switch -q order-mail
git branch -q -f main HEAD~3
git branch -q -D online-orders
echo "Broken. Lena's clone is $lab/lena, she is on the branch order-mail."
