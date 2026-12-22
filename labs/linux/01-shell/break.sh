#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/lab-shell"
mkdir -p "$lab/out"
cat > "$lab/errors.sh" <<'EOF'
#!/bin/bash
# Prints the number of status 500 lines in every file under logs/.
cd "$(dirname "$0")"
for f in $(ls logs); do
  n=$(grep -c ' 500 ' logs/$f)
  echo "$f: $n" > out/errors.txt
done
EOF
sed -i 's/$/\r/' "$lab/errors.sh"
chmod +x "$lab/errors.sh"
echo "Broken. Run: ~/lab-shell/errors.sh"
