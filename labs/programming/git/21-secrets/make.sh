# Shared by setup.sh and break.sh: a repository with a secret in its history.
make_repo() {
  git init -q --bare -b main server.git
  git clone -q server.git you 2> /dev/null
  cd you
  git switch -q -C main
  git config user.name "You"
  git config user.email "you@example.com"
  printf 'Coffee 3.70\n' > menu.txt
  git add .
  git commit -q -m "Add the menu"
  mkdir config
  printf 'server=pay.example.com\npassword=winter-harbour-4711\n' > config/payment.conf
  git add .
  git commit -q -m "Connect the payment service"
  printf 'Tea 3.10\n' >> menu.txt
  git commit -q -am "Sell tea"
  printf '#!/usr/bin/env bash\ncurl --user till:winter-harbour-4711 https://pay.example.com/test\n' > test-payment.sh
  git add .
  git commit -q -m "Test the payment service"
  git rm -q config/payment.conf
  printf 'config/payment.conf\n' > .gitignore
  sed -i 's/winter-harbour-4711/$PAY_PASSWORD/' test-payment.sh
  git add .
  git commit -q -m "Remove the password"
  printf 'Cocoa 3.90\n' >> menu.txt
  git commit -q -am "Sell cocoa"
  git push -q -u origin main
  cd ..
}
