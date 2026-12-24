#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-search"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
git init -q -b main
git config user.name Lena
git config user.email lena@example.com
save() { git add -A; git commit -q -m "$1"; }
printf '#!/usr/bin/env bash\necho "Hello $1"\n' > greet.sh
save "Greet the guest"
git tag good
echo a > a.txt; save "Add a"
echo b > b.txt; save "Add b"
printf '#!/usr/bin/env bash\nif [ "$1" ; then\necho "Hello $1"\nfi\n' > greet.sh
save "Check the name (does not run)"
echo c > c.txt; save "Add c"
echo d > d.txt; save "Add d"
printf '#!/usr/bin/env bash\nif [ "$1" ]; then\necho "Hello $1"\nfi\n' > greet.sh
save "Repair the check"
echo e > e.txt; save "Add e"
printf '#!/usr/bin/env bash\nif [ "$1" ]; then\necho "Helo $1"\nfi\n' > greet.sh
save "Tidy up the texts"
echo f > f.txt; save "Add f"
cat > ../broken-search-test.sh 2> /dev/null <<'TEST' || true
#!/usr/bin/env bash
bash greet.sh Mira | grep -q "Hello Mira"
TEST
mv ../broken-search-test.sh .git/test.sh
echo "Broken. The repository is $lab, Lena's test is .git/test.sh"
