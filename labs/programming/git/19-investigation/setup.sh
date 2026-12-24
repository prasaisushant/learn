#!/usr/bin/env bash
# Creates ~/detective-lab, a till with 80 commits and a hidden mistake.
set -euo pipefail
lab="$HOME/detective-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Ben
git config user.email ben@example.com
names=(Lena Ben Asha)
save() {
  who="${names[$(($1 % 3))]}"
  # one commit every three days, from 2 June 2025 on
  when="$((1748854800 + $1 * 3 * 86400)) +0000"
  GIT_AUTHOR_NAME="$who" GIT_AUTHOR_EMAIL="${who,,}@example.com" GIT_AUTHOR_DATE="$when" GIT_COMMITTER_DATE="$when" git commit -q -m "$2"
}
cat > till.sh <<'TILL'
#!/usr/bin/env bash
# till.sh CENTS ...   prints the sum and the tax that is in it (7 of 107)
sum=0
for price in "$@"; do
  sum=$((sum + price))
done
tax=$((sum * 7 / 107))
echo "Total: $sum"
echo "Tax: $tax"
TILL
echo "receipt=long" > till.conf
git add .
save 0 "Add the till"
for i in $(seq 1 78); do
  case "$i" in
  20) echo "sound=on" >> till.conf; m="Beep after each article" ;;
  33) sed -i 's/^tax=.*/tax=$((sum * 7 \/ 100))/' till.sh; m="Simplify the calculation" ;;
  47) sed -i '/sound/d' till.conf; m="Clean up the settings" ;;
  60) sed -i 's/^  sum=/    sum=/; s/^for price/for price/' till.sh; m="Format the code" ;;
  *) echo "Note $i" >> notes.txt; m="Add note $i" ;;
  esac
  git add .
  save "$i" "$m"
done
git tag -a v1.0.0 -m "Version 1.0.0" "$(git log --format=%h --reverse | sed -n 11p)"
echo "Created $lab. In v1.0.0, the tax was right."
