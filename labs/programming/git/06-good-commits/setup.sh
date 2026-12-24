#!/usr/bin/env bash
# Creates ~/one-hour: three different changes in two files, none of them committed.
set -euo pipefail
lab="$HOME/one-hour"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name "You"
git config user.email "you@example.com"
cat > report.sh <<'S'
#!/bin/bash
# Prints the sales of one brnch
file="$1"

if [ -z "$file" ]; then
  echo "Usage: report.sh FILE"
fi

total=0
while IFS=';' read -r day amount; do
  total=$((total + amount))
done < "$file"

echo "Total: $total"
S
printf '# Reports\n\nRun report.sh with one file.\n' > README.md
git add .
git commit -q -m "Add the sales report"
sed -i -e 's/brnch/branch/' -e 's/^  echo "Usage: report.sh FILE"$/  echo "Usage: report.sh FILE" >\&2\n  exit 2/' -e 's/^echo "Total: \$total"$/echo "Total: $total"\necho "Average: $((total \/ 7))"/' report.sh
printf '\nThe last line is the average of a week.\n' >> README.md
echo "Created $lab with changes in report.sh and README.md"
